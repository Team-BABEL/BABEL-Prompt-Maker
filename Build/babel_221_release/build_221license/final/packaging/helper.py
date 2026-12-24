import sys,tempfile,zipfile,shutil,hashlib
from pathlib import Path,PurePosixPath
from BABEL_update_110 import update,UpdateError,digest
from trusted_110 import BASELINES,PAYLOAD_HASH,PAYLOAD_FILES
if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8',errors='replace')

def run(target,payload,cancel):
 if digest(payload)!=PAYLOAD_HASH:raise UpdateError('페이로드 무결성 확인에 실패했습니다.')
 exe=Path(target)/'BPM.exe'
 if not exe.is_file():raise UpdateError('지원되는 BABEL 설치 경로가 아닙니다.')
 baseline_hash=digest(exe);baseline=BASELINES.get(baseline_hash)
 if not baseline:raise UpdateError('지원되는 BABEL 설치본이 아닙니다.')
 print('BABEL_STATUS:CHECK',flush=True)
 with tempfile.TemporaryDirectory(prefix='babel112-') as tmp:
  root=Path(tmp)
  with zipfile.ZipFile(payload) as z:
   names=z.namelist()
   if len(names)!=len(set(names)) or set(names)!=set(PAYLOAD_FILES):raise UpdateError('페이로드 목록 오류')
   for name in names:
    p=PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name:raise UpdateError('파일 경로 오류')
    if cancel.exists():raise UpdateError('취소됨')
    dest=root.joinpath(*p.parts);dest.parent.mkdir(parents=True,exist_ok=True)
    with z.open(name) as src,dest.open('xb') as out:shutil.copyfileobj(src,out)
    if digest(dest)!=PAYLOAD_FILES[name]:raise UpdateError('파일 해시 불일치: '+name)
  def progress(stage,done,total):print('BABEL_STATUS:%s:%d:%d'%(stage,done,total),flush=True)
  backup=update(target,root,baseline_hash,baseline['files'],cancel.exists,progress,baseline['version'])
  print('BABEL_BACKUP:'+str(backup),flush=True)
if __name__=='__main__':
 try:
  if len(sys.argv)!=4:raise ValueError('target payload cancel required')
  run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]));sys.exit(0)
 except Exception as e:print('BABEL_ERROR:'+str(e),flush=True);sys.exit(1)
