"""Patch 02 paths, settings and user-owned profile workspaces."""
import json,os,shutil,tempfile
from pathlib import Path
from babel_phase2.engine import load_profile
from babel_paths import ROOT, DATA, resolve_path, portable_path

class ConfigurationError(ValueError): pass

def data_root():
    return DATA

def defaults(root):
    root=Path(root)
    return {'model_path':'','server_path':str(root/'runtime'/'llama-server.exe'),'server_host':'127.0.0.1','server_port':0,'default_generator':'flux','default_variant':None,'output_dir':str(root/'data')}

def validate_settings(data,root,allow_missing_model=False):
    required=set(defaults(root))
    if not isinstance(data,dict) or set(data)-{'cpu'}!=required:raise ConfigurationError('설정 항목이 누락되었거나 알 수 없습니다.')
    if 'cpu' in data:
        from babel_phase2.cpu_policy import validate_cpu
        try: validate_cpu(data['cpu'])
        except ValueError as exc: raise ConfigurationError(str(exc)) from exc
    for key,ext in [('model_path','.gguf'),('server_path','.exe')]:
        p=resolve_path(data[key],root) if isinstance(data[key],str) and data[key] else Path('')
        if key=='model_path' and allow_missing_model and (not data[key] or not p.is_file()):continue
        if not p.is_absolute() or not p.is_file() or p.suffix.lower()!=ext:raise ConfigurationError('파일을 찾을 수 없습니다: '+str(p)+' — 유효한 '+ext+' 파일을 선택하세요.')
        if key=='server_path' and p.resolve()!=(Path(root)/'runtime'/'llama-server.exe').resolve():raise ConfigurationError('서버는 내부 runtime/llama-server.exe를 사용해야 합니다: '+str(p))
        try:
            with p.open('rb') as file: signature=file.read(4)
        except OSError as exc:raise ConfigurationError('파일을 읽을 수 없습니다: '+str(p)) from exc
        if key=='model_path' and signature!=b'GGUF':raise ConfigurationError('GGUF 형식의 모델 파일이 아닙니다.')
        if key=='server_path' and not signature.startswith(b'MZ'):raise ConfigurationError('Windows 실행 파일이 아닙니다.')
    if data['server_host'] not in ('127.0.0.1','localhost'):raise ConfigurationError('서버 주소는 localhost 또는 127.0.0.1만 지원합니다.')
    if type(data['server_port']) is not int or not 0<=data['server_port']<=65535:raise ConfigurationError('포트는 0~65535 사이의 정수여야 합니다.')
    p=resolve_path(data['output_dir'],root) if isinstance(data['output_dir'],str) else Path('')
    if not p.is_absolute() or not p.is_dir() or not os.access(p,os.W_OK):raise ConfigurationError('쓰기 가능한 기존 결과 폴더를 선택하세요.')
    try:load_profile(Path(root)/'generators',data['default_generator'],data['default_variant'])
    except Exception as exc:raise ConfigurationError('기본 프로파일이 유효하지 않습니다: '+str(exc)) from exc
    result=dict(data);result['model_path']=str(resolve_path(data['model_path'],root)) if data['model_path'] else ''; result['server_path']=str(Path(root)/'runtime'/'llama-server.exe');result['output_dir']=str(resolve_path(data['output_dir'],root))
    return result

def atomic_json(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);temp=None
    try:
        fd,temp=tempfile.mkstemp(prefix='.'+path.name+'.',suffix='.tmp',dir=path.parent)
        with os.fdopen(fd,'w',encoding='utf8',newline='\n') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        os.replace(temp,path);temp=None
    finally:
        if temp:
            try:os.unlink(temp)
            except OSError:pass

def load_settings(root,path=None):
    path=Path(path) if path else data_root()/'settings'/'settings.json'
    if not path.exists():
        data=data_root();data.mkdir(parents=True,exist_ok=True)
        return defaults(root)
    try:
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        if isinstance(data,dict) and 'cpu' in data:
            from babel_phase2.cpu_policy import validate_cpu
            if isinstance(data['cpu'],dict) and 'allocation_percent' in data['cpu']:
                from babel_phase2.cpu_policy import normalize_percent
                data['cpu']['allocation_percent']=normalize_percent(data['cpu']['allocation_percent'])
            try:validate_cpu(data['cpu'])
            except ValueError:
                from session_log import log
                log('WARNING','SETTINGS','잘못된 CPU 설정을 자동 모드로 복구했습니다.')
                data['cpu']={'mode':'auto'}
        return validate_settings(data,root,allow_missing_model=True)
    except (OSError,ValueError,TypeError) as exc:raise ConfigurationError('설정 파일을 읽을 수 없습니다: '+str(exc)) from exc

def save_settings(data,root,path=None):
    validated=validate_settings(data,root);stored=dict(validated)
    for key in ('model_path','server_path','output_dir'):stored[key]=portable_path(stored[key],root)
    atomic_json(Path(path) if path else data_root()/'settings'/'settings.json',stored);return validated

def initialize_profiles(root,workspace=None):
    target=Path(root)/'generators'
    if not target.is_dir():raise ConfigurationError('필수 프로파일 폴더가 없습니다: '+str(target)+' — 설치 파일을 복구하세요.')
    return target

def list_profiles(root):
    rows=[]
    for f in sorted(Path(root).glob('*/profile.json'))+sorted(Path(root).glob('*/variants/*/profile.json')):
        gen=f.parts[-2] if f.parent.parent.name!='variants' else f.parts[-4]
        variant=f.parent.name if f.parent.parent.name=='variants' else None
        try:
            p=load_profile(root,gen,variant)['profile']; rows.append({'generator':gen,'variant':variant,'profile':p,'path':str(f),'error':None})
        except Exception as exc:rows.append({'generator':gen,'variant':variant,'profile':None,'path':str(f),'error':str(exc)})
    return rows

def edit_profile(root,generator,variant,model_version,notes):
    if not isinstance(model_version,str) or not model_version.strip() or not isinstance(notes,str):raise ConfigurationError('표시 이름과 메모를 확인하세요.')
    loaded=load_profile(root,generator,variant);p=dict(loaded['profile']);p['model_version']=model_version.strip();p['user_notes']=notes
    directory=Path(root)/generator
    if variant:directory=directory/'variants'/variant
    atomic_json(directory/'profile.json',p)
    return load_profile(root,generator,variant)['profile']

def list_examples(root):
    rows=[];errors=[]
    for row in list_profiles(root):
        if row['error']:errors.append(row['path']+': '+row['error']);continue
        p=Path(row['path']).parent/'examples.json'
        try:
            data=json.loads(p.read_text(encoding='utf-8-sig'))
            for ex in data.get('examples',[]):
                if isinstance(ex,dict) and isinstance(ex.get('input_ko'),str):rows.append({'generator':row['generator'],'variant':row['variant'],'example':ex})
        except (OSError,ValueError,TypeError) as exc:errors.append(str(p)+': '+str(exc))
    return rows,errors
