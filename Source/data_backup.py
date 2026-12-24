"""Versioned portable user-data export and transactional import."""
import hashlib,json,os,re,sqlite3,stat,tempfile,zipfile,shutil,uuid
from datetime import datetime,timezone
from pathlib import Path,PurePosixPath
from babel_paths import ROOT
from babel_phase2.engine import load_profile

BACKUP_ID='BABEL_PROMPT_MAKER_USER_DATA'
FORMAT=1
NAMES={'profile.json','system.txt','rules.json','examples.json','output.json'}
DATA_FILES={'data/settings/settings.json','data/settings/workspace.json','data/appearance.json','data/beta2_preferences.json','data/trigger_vault.json','data/library/prompt_library.sqlite3','data/library/external_prompt_library.sqlite3'}
MAX_FILE=256*1024*1024
MAX_TOTAL=512*1024*1024
class BackupError(ValueError):pass

def _base(root,name):
    try:
        obj=json.loads((Path(root)/'resources'/name).read_text(encoding='utf-8-sig'))
        if not isinstance(obj.get('files'),dict):raise ValueError('files')
        return obj['files']
    except (OSError,ValueError,TypeError,AttributeError) as exc:raise BackupError('기본 프로파일 기준 파일 오류: '+str(exc)) from exc

def _digest(data):return hashlib.sha256(data).hexdigest()

def _reparse(path):
    try:
        st=Path(path).lstat()
        return stat.S_ISLNK(st.st_mode) or bool(getattr(st,'st_file_attributes',0)&0x400)
    except FileNotFoundError:return False

def _check_parents(path,root):
    path=Path(path);root=Path(root)
    for item in (path,*path.parents):
        if item==root:break
        if _reparse(item):raise BackupError('연결된 파일 또는 폴더는 허용되지 않습니다: '+str(item))

def _profile_path(rel):
    p=PurePosixPath(rel);parts=p.parts
    return ((len(parts)==2 and re.fullmatch(r'[a-z0-9_]+',parts[0])) or (len(parts)==4 and re.fullmatch(r'[a-z0-9_]+',parts[0]) and parts[1]=='variants' and re.fullmatch(r'[a-z0-9_]+',parts[2]))) and parts[-1] in NAMES

def _validate_library(path):
    try:
        db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
        try:
            if db.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise BackupError('보관함 무결성 오류')
            if db.execute('PRAGMA user_version').fetchone()[0]!=1:raise BackupError('지원하지 않는 보관함 버전')
            cols={r[1] for r in db.execute('PRAGMA table_info(prompts)')}
            if not {'id','title','updated_at','generator','modality','korean','english','payload'}<=cols:raise BackupError('보관함 구조 오류')
            from prompt_store import _validate
            for row in db.execute('SELECT id,title,updated_at,generator,modality,korean,english,payload FROM prompts'):
                item=json.loads(row[7]);_validate(item)
                if (item['id'],item['title'],item['updated_at'],item['generator'],item['modality'],item['korean'],item['english'])!=row[:7]:raise BackupError('보관함 레코드 불일치')
        finally:db.close()
    except (sqlite3.Error,ValueError,TypeError,KeyError) as exc:raise BackupError('보관함을 읽을 수 없습니다: '+str(exc)) from exc

def _safe_tree(root):
    pending=[Path(root)]
    while pending:
        parent=pending.pop()
        if _reparse(parent):raise BackupError('연결된 프로파일 폴더는 허용되지 않습니다: '+str(parent))
        for item in parent.iterdir():
            if _reparse(item):raise BackupError('연결된 프로파일 파일은 허용되지 않습니다: '+str(item))
            if item.is_dir():pending.append(item)
            elif item.is_file():yield item

def _read_file(path):
    if path.is_symlink() or not path.is_file():raise BackupError('일반 파일이 아닙니다: '+str(path))
    if path.stat().st_size>MAX_FILE:raise BackupError('파일 크기 제한 초과: '+str(path))
    return path.read_bytes()

def _collect(source,baseline):
    source=Path(source);payload={}
    for name in DATA_FILES:
        p=source/name
        _check_parents(p,source)
        if not p.exists():continue
        if p.name in ('prompt_library.sqlite3','external_prompt_library.sqlite3'):
            wal=Path(str(p)+'-wal')
            if wal.exists() and wal.stat().st_size:raise BackupError('보관함 사용 중: 이전 BPM을 종료한 후 다시 시도하세요.')
            _validate_library(p)
        payload[name]=_read_file(p)
    gen=source/'generators'
    if not gen.is_dir():raise BackupError('프로파일 폴더가 없습니다: '+str(gen))
    for p in _safe_tree(gen):
        _check_parents(p,source)
        rel=p.relative_to(gen).as_posix()
        if not _profile_path(rel):continue
        blob=_read_file(p)
        if baseline.get(rel)!=_digest(blob):payload['generators/'+rel]=blob
    return payload

def _write_zip(payload,dest,version,baseline_version):
    dest=Path(dest)
    if dest.suffix.lower()!='.zip':raise BackupError('백업 파일은 .zip이어야 합니다.')
    if sum(map(len,payload.values()))>MAX_TOTAL:raise BackupError('백업 크기 제한 초과')
    dest.parent.mkdir(parents=True,exist_ok=True)
    manifest={'id':BACKUP_ID,'format_version':FORMAT,'app_version':version,'created_at':datetime.now(timezone.utc).isoformat(),'schema_version':1,'profile_baseline':baseline_version,'files':[{'path':n,'size':len(b),'sha256':_digest(b)} for n,b in sorted(payload.items())]}
    fd,tmp=tempfile.mkstemp(prefix='.bpm-backup-',suffix='.zip',dir=dest.parent);os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
            for n,b in sorted(payload.items()):z.writestr(n,b)
        os.replace(tmp,dest)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return dest

def create_backup(root,dest,version=None):
    if version is None:
        from version import VERSION
        version=VERSION
    root=Path(root);baseline=_base(root,'profile_baseline_current.json')
    target=Path(dest).resolve()
    for protected in (root/'generators',root/'runtime',root/'resources',root/'licenses'):
        if target==protected.resolve() or protected.resolve() in target.parents:raise BackupError('프로그램 구성 폴더에 백업을 저장할 수 없습니다.')
    return _write_zip(_collect(root,baseline),target,version,'0.5 RC')

def _allowed(name):
    if name in DATA_FILES:return True
    if name.startswith('generators/'):return bool(_profile_path(name[len('generators/'):]))
    return False

def _decode(zpath):
    try:
        with zipfile.ZipFile(zpath) as z:
            infos=z.infolist();names=[x.filename for x in infos]
            if len(names)>10001 or len(names)!=len(set(names)) or 'manifest.json' not in names:raise BackupError('백업 파일 목록 오류')
            for i in infos:
                p=PurePosixPath(i.filename)
                if i.is_dir() or p.as_posix()!=i.filename or '\\' in i.filename or ':' in i.filename or p.is_absolute() or any(x in ('.','..') for x in p.parts) or stat.S_ISLNK(i.external_attr>>16) or i.flag_bits&1 or i.file_size>MAX_FILE:raise BackupError('허용되지 않은 ZIP 항목: '+i.filename)
                if i.filename!='manifest.json' and not _allowed(i.filename):raise BackupError('허용되지 않은 파일: '+i.filename)
            if sum(i.file_size for i in infos)>MAX_TOTAL:raise BackupError('압축 해제 크기 제한 초과')
            if z.getinfo('manifest.json').file_size>2*1024*1024:raise BackupError('매니페스트 크기 초과')
            raw=z.read('manifest.json')
            m=json.loads(raw.decode('utf-8-sig'))
            if m.get('id')!=BACKUP_ID or type(m.get('format_version')) is not int or m['format_version']!=FORMAT or m.get('schema_version')!=1 or not isinstance(m.get('files'),list):raise BackupError('지원하지 않는 백업 형식 또는 버전')
            from version import VERSION
            def numeric(value):
                if not isinstance(value,str):raise BackupError('백업 프로그램 버전 오류')
                match=re.fullmatch(r'\s*(?:RC\s*)?(\d+)\.(\d+)(?:\.(\d+))?(?:\s*RC)?\s*',value,flags=re.IGNORECASE)
                if not match:raise BackupError('지원하지 않는 백업 프로그램 버전: '+value)
                return tuple(int(x or 0) for x in match.groups())
            if numeric(m.get('app_version'))>numeric(VERSION):raise BackupError('더 새로운 BPM에서 만든 백업입니다. 최신 버전에서 복원하세요.')
            if not isinstance(m.get('created_at'),str) or not isinstance(m.get('profile_baseline'),str):raise BackupError('백업 메타데이터가 누락됐습니다.')
            records=m['files'];listed=[x['path'] for x in records]
            if len(listed)!=len(set(listed)) or set(listed)!=set(names)-{'manifest.json'}:raise BackupError('매니페스트와 파일 목록 불일치')
            result={}
            for rec in records:
                n=rec['path'];blob=z.read(n)
                if rec.get('size')!=len(blob) or rec.get('sha256')!=_digest(blob):raise BackupError('파일 손상: '+n)
                result[n]=blob
            return result
    except BackupError:raise
    except (OSError,zipfile.BadZipFile,RuntimeError,ValueError,KeyError,TypeError,UnicodeError) as exc:raise BackupError('손상된 백업 또는 매니페스트: '+str(exc)) from exc

def _validate_staged(root,payload,stage):
    # Check all payload JSON and fully merged profiles before touching user data.
    for name,blob in payload.items():
        if name.endswith('.json'):
            try:obj=json.loads(blob.decode('utf-8-sig'))
            except (ValueError,UnicodeError) as exc:raise BackupError('JSON 오류: '+name) from exc
            if not isinstance(obj,dict):raise BackupError('JSON 객체가 아닙니다: '+name)
            if name=='data/trigger_vault.json':
                try:
                    from trigger_vault import TriggerVault
                    TriggerVault.validate(obj)
                except (ValueError,TypeError,KeyError) as exc:raise BackupError('트리거 보관함 오류: '+str(exc)) from exc
    gens=stage/'generators';list(_safe_tree(root/'generators'));shutil.copytree(root/'generators',gens)
    for name,blob in payload.items():
        p=stage/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob)
    for name in payload:
        if name.startswith('generators/'):
            parts=PurePosixPath(name).parts;generator=parts[1];variant=parts[3] if len(parts)==5 else None
            try:load_profile(gens,generator,variant)
            except Exception as exc:raise BackupError('프로파일 검증 실패: '+name+' — '+str(exc)) from exc
    for name in ('prompt_library.sqlite3','external_prompt_library.sqlite3'):
        db=stage/'data/library'/name
        if db.exists():_validate_library(db)
    sp=stage/'data/settings/settings.json'
    if sp.exists():
        from app_data import defaults
        old=json.loads(sp.read_text(encoding='utf-8-sig'));settings=defaults(root)
        allowed=set(settings)
        if set(old)-allowed or any(k in old and not isinstance(old[k],str) for k in ('model_path','server_path','output_dir','default_generator','server_host')) or ('default_variant' in old and old['default_variant'] is not None and not isinstance(old['default_variant'],str)) or ('server_port' in old and (type(old['server_port']) is not int or not 0<=old['server_port']<=65535)) or old.get('server_host','127.0.0.1') not in ('127.0.0.1','localhost'):raise BackupError('설정 구조가 올바르지 않습니다.')
        settings.update(old);settings['server_path']='runtime/llama-server.exe'
        try:load_profile(gens,settings['default_generator'],settings['default_variant'])
        except Exception:settings['default_generator']='flux';settings['default_variant']=None
        # A former installation's default output folder is not portable.
        out=Path(settings['output_dir']);resolved=out if out.is_absolute() else root/out
        if not resolved.is_dir():settings['output_dir']='data'
        sp.write_text(json.dumps(settings,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return stage

def restore_backup(root,zpath):
    root=Path(root).resolve();payload=_decode(zpath)
    if not (root/'generators').is_dir() or not (root/'data').is_dir():raise BackupError('BPM 데이터 또는 프로파일 폴더가 없습니다.')
    with tempfile.TemporaryDirectory(prefix='.bpm-restore-',dir=root) as tmp:
        stage=Path(tmp);_validate_staged(root,payload,stage)
        safe=root/'data'/'restore_backups';safe.mkdir(parents=True,exist_ok=True)
        safety=safe/('BPM_before_restore_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]+'.zip')
        create_backup(root,safety)
        rollback=stage/'rollback';changed=[]
        try:
            for name in sorted(payload):
                target=root/Path(name);staged=stage/Path(name)
                _check_parents(target,root)
                target.parent.mkdir(parents=True,exist_ok=True);before=rollback/Path(name);existed=target.exists()
                if existed:before.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,before)
                os.replace(staged,target);changed.append((target,before,existed))
        except Exception as exc:
            failed=[]
            for target,before,existed in reversed(changed):
                try:
                    if existed:os.replace(before,target)
                    else:target.unlink(missing_ok=True)
                except OSError as rollback_exc:failed.append(str(rollback_exc))
            if failed:raise BackupError('복원 및 롤백 실패. 안전 백업: '+str(safety)+'; '+str(failed)) from exc
            raise BackupError('복원 실패; 기존 파일을 복구했습니다. 안전 백업: '+str(safety)+'; '+str(exc)) from exc
        return safety

def import_legacy(root,source):
    root=Path(root);source=Path(source).resolve()
    if source==root.resolve():raise BackupError('현재 BPM 폴더는 가져올 수 없습니다.')
    readme=source/'README.txt'
    if not readme.is_file() or '0.1 RC' not in readme.read_text(encoding='utf-8-sig')[:2048]:raise BackupError('0.1 RC 프로그램 폴더를 선택하세요.')
    baseline=_base(root,'profile_baseline_rc01.json');payload=_collect(source,baseline)
    with tempfile.TemporaryDirectory(prefix='.bpm-import-',dir=root) as tmp:
        z=Path(tmp)/'legacy.zip';_write_zip(payload,z,'0.1 RC','0.1 RC');return restore_backup(root,z)
