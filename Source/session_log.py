"""Owned session logs; stale cleanup never removes logs of a live process."""
import ctypes,os,re,sys,uuid,threading
from datetime import datetime
from pathlib import Path

PATTERN=re.compile(r'^babel-session-(\d+)-([0-9a-f]{32})\.log$')
_active=None
_context=threading.local()
_lock=threading.RLock()
MAX_BYTES=8*1024*1024
_detail=False
def set_detail(value):
 global _detail
 _detail=bool(value)

def set_request(value):_context.request=value or '-'
def request_id():return getattr(_context,'request','-')
def log(level,stage,message):
 try:
  if level=='DEBUG' and not _detail:return
  text=str(message).replace('\r',' ').replace('\n',' ')
  text=re.sub(r'(?i)(?:[a-z]:[\\/]|\\\\)[^\r\n]*','<path>',text)
  print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]}] [{level}] [{stage}] [request={request_id()}] {text}',flush=True)
 except (OSError,ValueError):pass

def process_alive(pid):
 if pid==os.getpid():return True
 if sys.platform=='win32':
  kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.OpenProcess.restype=ctypes.c_void_p
  handle=kernel.OpenProcess(0x1000,False,pid)
  if not handle:return ctypes.get_last_error()!=87
  try:
   code=ctypes.c_ulong();return not kernel.GetExitCodeProcess(ctypes.c_void_p(handle),ctypes.byref(code)) or code.value==259
  finally:kernel.CloseHandle(ctypes.c_void_p(handle))
 try:os.kill(pid,0);return True
 except ProcessLookupError:return False
 except PermissionError:return True

def clean_stale(directory):
 directory=Path(directory)
 if not directory.is_dir():return
 for path in directory.iterdir():
  match=PATTERN.fullmatch(path.name)
  if not match or not path.is_file() or process_alive(int(match.group(1))):continue
  try:path.unlink()
  except OSError:pass

class Tee:
 def __init__(self,file,original,level):self.file=file;self.original=original;self.level=level;self.pending={};self.full=False
 def write(self,text):
  if not text:return 0
  ident=threading.get_ident()
  with _lock:
   joined=self.pending.get(ident,'')+text
   lines=joined.split('\n');self.pending[ident]=lines.pop()
   for line in lines:
    if not line:continue
    if not re.match(r'^\[\d{4}-\d\d-',line):
     line=re.sub(r'(?i)(?:[a-z]:[\\/]|\\\\)[^\r\n]*','<path>',line)
     line=f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]}] [{self.level}] [APP] [request={request_id()}] '+line
    if self.file.tell()<MAX_BYTES:self.file.write(line+'\n')
    elif not self.full:self.file.write(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]}] [WARNING] [LOG] [request=-] Log limit reached.\n');self.full=True
   if self.original is not None:
    try:self.original.write(text)
    except (OSError,ValueError):pass
  return len(text)
 def flush(self):
  with _lock:
   self.file.flush()
   if self.original is not None:
    try:self.original.flush()
    except (OSError,ValueError):pass
 def isatty(self):return False

class Session:
 def __init__(self,tee=False):
  from babel_paths import ROOT
  self.directory=ROOT/'Logs';self.directory.mkdir(parents=True,exist_ok=True)
  self.path=self.directory/('babel-'+datetime.now().strftime('%Y-%m-%d')+'-'+str(os.getpid())+'-'+uuid.uuid4().hex+'.log')
  self.file=self.path.open('x',encoding='utf8',buffering=1);self.oldout=sys.stdout;self.olderr=sys.stderr
  sys.stdout=Tee(self.file,self.oldout if tee else None,'INFO');sys.stderr=Tee(self.file,self.olderr if tee else None,'ERROR')
 def close(self,remove=True):
  global _active
  sys.stdout=self.oldout;sys.stderr=self.olderr;self.file.flush();self.file.close()
  _active=None

def start(tee=False):
 global _active
 if _active is None:_active=Session(tee)
 return _active
def current_path():return _active.path if _active else None
