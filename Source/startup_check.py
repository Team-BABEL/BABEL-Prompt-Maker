"""Non-interactive startup checks; no inference or model loading."""
import json,os,socket
from pathlib import Path
from babel_paths import validate_installation

def run_checks(root,progress=lambda *_:None):
 from app_data import load_settings,list_profiles
 from benchmark_core import discover_models
 from resource_monitor import _system_memory
 root=Path(root);warnings=[];config={}
 def step(number,fn):
  result=fn();progress(number,8);return result
 step(1,lambda:validate_installation(root))
 def server():
  if not (root/'runtime'/'llama-server.exe').is_file():raise FileNotFoundError('내부 추론 서버가 없습니다.')
 step(2,server)
 def profiles():
  rows=list_profiles(root/'generators')
  if not rows or not any(not row['error'] for row in rows):raise RuntimeError('유효한 프로파일이 없습니다.')
 step(3,profiles)
 def settings():
  nonlocal config
  try:config=load_settings(root)
  except Exception as exc:warnings.append('설정 확인: '+str(exc))
 step(4,settings)
 def models():
  try:
   path=root/'data'/'appearance.json';appearance=json.loads(path.read_text(encoding='utf8')) if path.exists() else {};selected=config.get('model_path','');folder=appearance.get('model_folder') or (str(Path(selected).parent) if selected else str(root/'models'))
   if not Path(folder).is_dir():warnings.append('모델 폴더를 확인하세요.');return
   discover_models(folder)
  except (OSError,ValueError,TypeError) as exc:warnings.append('모델 목록: '+str(exc))
 step(5,models)
 step(6,lambda:warnings.append('선택 모델 경로를 확인하세요.') if not config.get('model_path') or not Path(config['model_path']).is_file() else None)
 def folders():
  for path in (root/'Logs',root/'Benchmarks'/'Single',root/'Benchmarks'/'Multi'):
   try:
    path.mkdir(parents=True,exist_ok=True)
    if not os.access(path,os.W_OK):raise OSError('쓰기 권한 없음')
   except OSError as exc:warnings.append('저장 폴더: '+str(exc))
 step(7,folders)
 def memory():
  try:
   if not _system_memory():warnings.append('메모리 상태를 읽지 못했습니다.')
  except (OSError,AttributeError):warnings.append('메모리 상태를 읽지 못했습니다.')
  host=config.get('server_host');port=config.get('server_port')
  if host in ('127.0.0.1','localhost') and isinstance(port,int) and port>0:
   try:
    with socket.create_connection((host,port),timeout=.2):warnings.append('설정된 로컬 서버 포트에 응답이 있습니다. 소유 서버 상태는 메인 화면에서 확인하세요.')
   except OSError:pass
 step(8,memory);return warnings
