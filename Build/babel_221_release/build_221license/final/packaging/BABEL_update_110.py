"""Transactional BABEL 2.1.0 update, preserving local data and patch notes."""
import re
import hashlib,json,os,shutil,tempfile,uuid,zipfile,subprocess
from pathlib import Path

class UpdateError(RuntimeError):pass
def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def babel_process_running():
 import ctypes
 from ctypes import wintypes
 class PROCESSENTRY32W(ctypes.Structure):
  _fields_=[('dwSize',wintypes.DWORD),('cntUsage',wintypes.DWORD),('th32ProcessID',wintypes.DWORD),('th32DefaultHeapID',ctypes.c_size_t),('th32ModuleID',wintypes.DWORD),('cntThreads',wintypes.DWORD),('th32ParentProcessID',wintypes.DWORD),('pcPriClassBase',ctypes.c_long),('dwFlags',wintypes.DWORD),('szExeFile',wintypes.WCHAR*260)]
 k=ctypes.WinDLL('kernel32',use_last_error=True)
 k.CreateToolhelp32Snapshot.argtypes=[wintypes.DWORD,wintypes.DWORD];k.CreateToolhelp32Snapshot.restype=wintypes.HANDLE
 k.Process32FirstW.argtypes=[wintypes.HANDLE,ctypes.POINTER(PROCESSENTRY32W)];k.Process32FirstW.restype=wintypes.BOOL
 k.Process32NextW.argtypes=[wintypes.HANDLE,ctypes.POINTER(PROCESSENTRY32W)];k.Process32NextW.restype=wintypes.BOOL
 k.CloseHandle.argtypes=[wintypes.HANDLE]
 handle=k.CreateToolhelp32Snapshot(2,0)
 if handle in (None,ctypes.c_void_p(-1).value):raise UpdateError('실행 중인 BABEL 확인에 실패했습니다.')
 try:
  entry=PROCESSENTRY32W();entry.dwSize=ctypes.sizeof(entry)
  if not k.Process32FirstW(handle,ctypes.byref(entry)):raise UpdateError('실행 중인 BABEL 확인에 실패했습니다.')
  while True:
   if entry.szExeFile.casefold()=='bpm.exe':return True
   if not k.Process32NextW(handle,ctypes.byref(entry)):
    if ctypes.get_last_error()!=18:raise UpdateError('실행 중인 BABEL 확인에 실패했습니다.')
    return False
 finally:k.CloseHandle(handle)
def regular_tree(root):
 for path in root.rglob('*'):
  if path.is_symlink() or (path.exists() and path.stat().st_file_attributes & 0x400):raise UpdateError('연결된 파일 또는 폴더는 허용되지 않습니다: '+str(path))
  if path.is_file():yield path
def _write_journal(path,value):
 tmp=path.with_suffix('.tmp')
 with tmp.open('w',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
 os.replace(tmp,path)

def recover(target):
 target=Path(target).resolve();tx=target.parent/('.'+target.name+'.babel112-transaction');journal=tx/'journal.json'
 if not tx.exists():return False
 if not journal.is_file():
  # A journal is written before the first target mutation.
  shutil.rmtree(tx);return False
 data=json.loads(journal.read_text(encoding='utf8'))
 if data.get('target')!=str(target) or data.get('version')!=1:raise UpdateError('복구 정보가 올바르지 않습니다')
 if data['phase']=='complete':shutil.rmtree(tx);return False
 if data['phase']!='applying':raise UpdateError('복구 정보 상태가 올바르지 않습니다')
 for item in reversed(data['files']):
  rel=Path(item['path'])
  if rel.is_absolute() or '..' in rel.parts or not rel.parts:raise UpdateError('복구 경로 오류')
  dest=target/rel;old=tx/'old'/rel
  if item['existed']:
   if not old.is_file() or digest(old)!=item['old_hash']:raise UpdateError('복구 파일이 손상되었습니다: '+str(old))
   dest.parent.mkdir(parents=True,exist_ok=True);tmp=dest.with_name(dest.name+'.babel112-restore');shutil.copy2(old,tmp);os.replace(tmp,dest)
  elif dest.exists():
   if not dest.is_file() or digest(dest)!=item['new_hash']:raise UpdateError('복구 중 변경된 파일을 발견했습니다: '+str(dest))
   dest.unlink()
 shutil.rmtree(tx);return True

def _update(target,payload,baseline_hash,baseline_files,cancel=None,progress=None,source_version='2.2.0'):
 def emit(stage,done=0,total=0):
  if progress:progress(stage,done,total)
 emit("CHECK")
 target=Path(target).resolve();payload=Path(payload).resolve()
 if target==payload or target in payload.parents or payload in target.parents:raise UpdateError('업데이트와 설치 폴더가 겹칩니다')
 if os.name=='nt':
  if babel_process_running():raise UpdateError('실행 중인 BABEL을 종료한 뒤 다시 시도하세요.')
 recover(target)
 exe=target/'BPM.exe';newexe=payload/'BPM.exe'
 if not exe.is_file() or digest(exe)!=baseline_hash:raise UpdateError('지원되는 정식 설치본과 일치하지 않습니다')
 if not newexe.is_file():raise UpdateError('2.2.1 패키지가 불완전합니다')
 if any(target.glob('data/**/*.sqlite3-wal')):raise UpdateError('프롬프트 보관함이 사용 중입니다. 프로그램을 종료하세요')
 roots=['_internal','runtime','resources','licenses','presets','docs','PATCH_NOTES','generators']
 replacements=[(newexe,Path('BPM.exe'))]
 for name in roots:
  folder=payload/name
  if folder.is_dir():replacements.extend((p,p.relative_to(payload)) for p in regular_tree(folder))
 for name in ('README.txt','LICENSE.txt','LICENSE.ko.txt','THIRD_PARTY_NOTICES.txt','WINDOWS_SECURITY_GUIDE_KR.md','BABEL_MANIFEST.json'):
  f=payload/name
  if f.is_file():replacements.append((f,Path(name)))
 # Stage each legacy document with the product files. Never overwrite a local copy.
 notes=target/'PATCH_NOTES'
 if notes.is_symlink() or (notes.exists() and (not notes.is_dir() or notes.stat().st_file_attributes & 0x400)):
  raise UpdateError('패치노트 폴더를 확인하세요.')
 legacy=[]
 reserved={rel for _,rel in replacements}
 for src in target.iterdir():
  if not re.fullmatch(r'PATCH_NOTES_[0-9]+(?:[.][0-9]+){2}(?:[-_][A-Za-z0-9]+)?[.](md|pdf)',src.name,re.I):continue
  if src.is_symlink() or not src.is_file() or src.stat().st_file_attributes & 0x400:continue
  rel=Path('PATCH_NOTES')/src.name
  number=0
  while rel in reserved or (target/rel).exists() or (target/rel).is_symlink():
   number+=1
   rel=Path('PATCH_NOTES')/(src.stem+' ('+str(number)+')'+src.suffix)
  legacy.append((src,rel))
  reserved.add(rel)
 replacements.extend(legacy)
 # Existing user-owned profiles are preserved.
 for _,rel in replacements:
  dest=target/rel
  if dest.exists():
   expected=baseline_files.get(rel.as_posix())
   if not expected or not dest.is_file() or digest(dest)!=expected:raise UpdateError('기존 프로그램 파일이 지원 설치본과 달라 덮어쓰기를 거부합니다: '+str(rel))
  for part in [target/rel,*(target/rel).parents]:
   if part==target.parent:break
   if part.is_symlink() or (part.exists() and part.stat().st_file_attributes & 0x400):raise UpdateError('연결된 설치 경로는 허용되지 않습니다: '+str(part))
 emit('BACKUP')
 backup=target.parent/('BABEL_111_before_112_'+uuid.uuid4().hex+'.zip')
 # Always retain a complete copy of mutable user data and profiles.
 with zipfile.ZipFile(backup,'x',zipfile.ZIP_DEFLATED) as z:
  for name in ('data','generators'):
   folder=target/name
   if folder.is_dir():
    for f in regular_tree(folder):
     if 'tmp' not in f.relative_to(target).parts:z.write(f,f.relative_to(target).as_posix())
  z.writestr('backup_manifest.json',json.dumps({'source_version':source_version,'target_version':'2.2.1'}))
 with zipfile.ZipFile(backup) as z:
  if z.testzip():raise UpdateError('사용자 데이터 백업 검증 실패')
 tx=target.parent/('.'+target.name+'.babel112-transaction')
 if tx.exists():raise UpdateError('다른 업데이트가 진행 중입니다: '+str(tx))
 tx.mkdir();stage=tx/'stage';rollback=tx/'old';items=[]
 try:
  for src,rel in replacements:
   if cancel and cancel():raise UpdateError('업데이트가 취소되었습니다')
   dest=stage/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
   newhash=digest(src)
   if newhash!=digest(dest):raise UpdateError('업데이트 파일 검증 실패: '+str(rel))
   original=target/rel;exists=original.exists();oldhash=None
   if exists:
    old=rollback/rel;old.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original,old);oldhash=digest(original)
    if digest(old)!=oldhash:raise UpdateError('롤백 파일 검증 실패: '+str(rel))
   items.append({'path':rel.as_posix(),'existed':exists,'old_hash':oldhash,'new_hash':newhash})
  for src,rel in legacy:
   saved=rollback/src.name
   shutil.copy2(src,saved)
   checksum=digest(saved)
   if checksum!=digest(stage/rel):raise UpdateError('패치노트 보존 확인 실패')
   items.append(dict(path=src.name,existed=True,old_hash=checksum))
  journal=tx/'journal.json';data={'version':1,'target':str(target),'phase':'applying','files':items};_write_journal(journal,data)
 except Exception:
  shutil.rmtree(tx,ignore_errors=True);raise
 try:
  emit("APPLY",0,len(replacements))
  for index,(_,rel) in enumerate(replacements,1):
   if cancel and cancel():raise UpdateError('업데이트가 취소되었습니다')
   dest=target/rel;dest.parent.mkdir(parents=True,exist_ok=True);os.replace(stage/rel,dest)
   emit("VERIFY",index,len(replacements))
   if digest(dest)!=items[index-1]["new_hash"]:raise UpdateError("적용 파일 무결성 오류: "+str(rel))
   emit("APPLY",index,len(replacements))
  for src,rel in legacy:
   if cancel and cancel():raise UpdateError('업데이트가 취소되었습니다')
   if digest(src)!=digest(target/rel):raise UpdateError('패치노트 이동 확인 실패')
   os.replace(src,tx/src.name)
  data['phase']='complete';_write_journal(journal,data)
 except Exception as exc:
  emit("ROLLBACK")
  try:recover(target)
  except Exception as rollback_error:raise UpdateError('업데이트 및 복구 실패: '+str(rollback_error)+'; 사용자 백업: '+str(backup)) from exc
  raise UpdateError('업데이트 실패; 복구 완료. 사용자 백업: '+str(backup)) from exc
 shutil.rmtree(tx);emit("DONE",len(replacements),len(replacements));return backup

def update(target,payload,baseline_hash,baseline_files,cancel=None,progress=None,source_version='2.2.0'):
 import msvcrt
 target=Path(target).resolve();lock=target.parent/('.'+target.name+'.babel112.lock')
 with lock.open('a+b') as handle:
  handle.seek(0);handle.write(b'0');handle.flush();handle.seek(0)
  try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
  except OSError as exc:raise UpdateError('다른 업데이트가 진행 중입니다') from exc
  try:return _update(target,payload,baseline_hash,baseline_files,cancel,progress,source_version)
  finally:handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
