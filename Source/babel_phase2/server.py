"""Owned, loopback-only llama-server process and bounded HTTP requests."""
import ctypes
import atexit
import weakref
import json
import os
from pathlib import Path
import socket
import threading
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from babel_paths import DATA
from session_log import log
from babel_phase2.model_adapters import adapter_for_model, ModelArchitectureError

class ServerError(RuntimeError): pass

_owned_servers=weakref.WeakSet()
def _close_owned_servers():
    for server in list(_owned_servers):
        try:server.close()
        except Exception:pass
atexit.register(_close_owned_servers)

def _attach_owned_job(process):
    """Best-effort kill-on-close job for this server only; nested-job failure is safe."""
    if os.name != 'nt':return None
    from ctypes import wintypes
    class BasicLimits(ctypes.Structure):
        _fields_=[('PerProcessUserTimeLimit',ctypes.c_longlong),('PerJobUserTimeLimit',ctypes.c_longlong),('LimitFlags',wintypes.DWORD),('MinimumWorkingSetSize',ctypes.c_size_t),('MaximumWorkingSetSize',ctypes.c_size_t),('ActiveProcessLimit',wintypes.DWORD),('Affinity',ctypes.c_size_t),('PriorityClass',wintypes.DWORD),('SchedulingClass',wintypes.DWORD)]
    class IOCounters(ctypes.Structure):
        _fields_=[(name,ctypes.c_ulonglong) for name in ('ReadOperationCount','WriteOperationCount','OtherOperationCount','ReadTransferCount','WriteTransferCount','OtherTransferCount')]
    class ExtendedLimits(ctypes.Structure):
        _fields_=[('BasicLimitInformation',BasicLimits),('IoInfo',IOCounters),('ProcessMemoryLimit',ctypes.c_size_t),('JobMemoryLimit',ctypes.c_size_t),('PeakProcessMemoryUsed',ctypes.c_size_t),('PeakJobMemoryUsed',ctypes.c_size_t)]
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateJobObjectW.argtypes=[ctypes.c_void_p,wintypes.LPCWSTR];k.CreateJobObjectW.restype=wintypes.HANDLE
    k.SetInformationJobObject.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD];k.SetInformationJobObject.restype=wintypes.BOOL
    k.AssignProcessToJobObject.argtypes=[wintypes.HANDLE,wintypes.HANDLE];k.AssignProcessToJobObject.restype=wintypes.BOOL
    k.CloseHandle.argtypes=[wintypes.HANDLE];k.CloseHandle.restype=wintypes.BOOL
    handle=k.CreateJobObjectW(None,None)
    if not handle:return None
    limits=ExtendedLimits();limits.BasicLimitInformation.LimitFlags=0x2000
    if not k.SetInformationJobObject(handle,9,ctypes.byref(limits),ctypes.sizeof(limits)) or not k.AssignProcessToJobObject(handle,wintypes.HANDLE(int(process._handle))):
        k.CloseHandle(handle);return None
    return handle

def _close_job(handle):
    if handle and os.name=='nt':
        from ctypes import wintypes
        k=ctypes.WinDLL('kernel32',use_last_error=True);k.CloseHandle.argtypes=[wintypes.HANDLE];k.CloseHandle.restype=wintypes.BOOL;k.CloseHandle(handle)

def _port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]

def memory_info(pid):
    if os.name != 'nt': return None
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD),('PeakWorkingSetSize',ctypes.c_size_t),('WorkingSetSize',ctypes.c_size_t),('QuotaPeakPagedPoolUsage',ctypes.c_size_t),('QuotaPagedPoolUsage',ctypes.c_size_t),('QuotaPeakNonPagedPoolUsage',ctypes.c_size_t),('QuotaNonPagedPoolUsage',ctypes.c_size_t),('PagefileUsage',ctypes.c_size_t),('PeakPagefileUsage',ctypes.c_size_t)]
    kernel=ctypes.WinDLL('kernel32',use_last_error=True); psapi=ctypes.WinDLL('psapi',use_last_error=True)
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]; kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
    h=kernel.OpenProcess(0x1000|0x10,False,pid)
    if not h: return None
    try:
        c=Counters(); c.cb=ctypes.sizeof(c)
        if not psapi.GetProcessMemoryInfo(h,ctypes.byref(c),c.cb): return None
        return {'working_set_bytes':c.WorkingSetSize,'peak_working_set_bytes':c.PeakWorkingSetSize,'private_commit_bytes':c.PagefileUsage}
    finally: kernel.CloseHandle(h)

class LlamaServer:
    def __init__(self, executable, model, threads=None, context=4096, startup_timeout=120, request_timeout=120, host="127.0.0.1", port=0, *, threads_batch=None):
        from .cpu_policy import allocate
        policy = {} if threads is None else dict(mode='custom',decode=threads,prefill=threads if threads_batch is None else threads_batch)
        threads,self.threads_batch = allocate(policy)
        if threads_batch is not None and not policy:
            raise ValueError('threads_batch requires explicit threads')
        self.executable=Path(executable); self.model=Path(model); self.threads=threads; self.context=context
        if host not in ("127.0.0.1", "localhost") or type(port) is not int or not 0 <= port <= 65535: raise ServerError("invalid local server address or port")
        self.host="127.0.0.1"; self.requested_port=port
        self.startup_timeout=startup_timeout; self.request_timeout=request_timeout; self.process=None; self.log=None; self.job=None; self.verified_model=None; self.adapter=None
        self._cancel_event=threading.Event();self._socket_lock=threading.Lock();self._active_socket=None
        self._last_system = None
        _owned_servers.add(self)
    def begin_request(self):
        self._cancel_event.clear()
    def cancel_request(self):
        self._last_system = None
        self._cancel_event.set()
        with self._socket_lock:
            sock=self._active_socket
            if sock is None:return False
            try:sock.shutdown(socket.SHUT_RDWR);return True
            except OSError:return False
    def _check_cancel(self):
        if self._cancel_event.is_set():raise ServerError('generation cancelled')
    def start(self):
        self._last_system = None
        if not self.executable.is_file(): raise ServerError('server executable missing: '+str(self.executable))
        if not self.model.is_file(): raise ServerError('GGUF missing: '+str(self.model))
        try:self.adapter=adapter_for_model(self.model)
        except ModelArchitectureError as exc:raise ServerError(str(exc)) from exc
        self.port=self.requested_port or _port()
        if self.requested_port:
            try:
                with socket.socket() as probe: probe.bind((self.host,self.port))
            except OSError as exc: raise ServerError('requested local port is unavailable: '+str(exc)) from exc
        self.url='http://'+self.host+':'+str(self.port)
        (DATA/'tmp').mkdir(parents=True,exist_ok=True)
        self.log=tempfile.TemporaryFile(mode='w+b',dir=DATA/'tmp')
        args=[str(self.executable),'-m',str(self.model),'--host',self.host,'--port',str(self.port),'-ngl','0','-t',str(self.threads),'-tb',str(self.threads_batch),'-c',str(self.context),'--parallel','1','--reasoning','off','--no-webui']
        start=time.perf_counter()
        try:
            flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
            self.process=subprocess.Popen(args,stdout=self.log,stderr=subprocess.STDOUT,creationflags=flags)
            self.job=_attach_owned_job(self.process)
            deadline=time.monotonic()+self.startup_timeout
            listen_deadline=time.monotonic()+min(15,self.startup_timeout);endpoint_seen=False
            while time.monotonic()<deadline:
                self._check_cancel()
                if self.process.poll() is not None: raise ServerError('server exited during startup: '+self.diagnostics())
                try:
                    with urllib.request.urlopen(self.url+'/health',timeout=1) as response:
                        endpoint_seen=True
                        if response.status==200:
                            self._verify_model(); self.load_seconds=time.perf_counter()-start; log('INFO','MODEL',f'Loaded decode={self.threads} prefill={self.threads_batch} model={self.model.name} elapsed={self.load_seconds:.3f}s context={self.context}'); return self
                except urllib.error.HTTPError as exc:
                    endpoint_seen=True
                    if exc.code not in (503,429):raise ServerError('서버 준비 확인 실패: HTTP '+str(exc.code)) from exc
                except (OSError,urllib.error.URLError): pass
                if not endpoint_seen and time.monotonic()>=listen_deadline:raise ServerError('서버 연결 실패: 로컬 엔드포인트가 열리지 않았습니다.')
                time.sleep(.2)
            raise ServerError('server startup timed out: '+self.diagnostics())
        except Exception:
            self.close(); raise
    def diagnostics(self):
        if not self.log: return ''
        self.log.flush(); self.log.seek(0); return self.log.read()[-4000:].decode('utf-8','replace')
    def _verify_model(self):
        self.verified_model=None
        try:
            with urllib.request.urlopen(self.url+'/props',timeout=5) as response:metadata=json.load(response)
            value=metadata.get('model_path')
            if not isinstance(value,str) or not value:raise ServerError('서버의 실제 모델 경로를 확인할 수 없습니다.')
            if os.path.normcase(os.path.realpath(value))!=os.path.normcase(os.path.realpath(self.model)):
                raise ServerError('선택한 모델과 서버의 실제 모델이 다릅니다. 서버를 종료한 뒤 모델을 다시 선택하세요.')
            self.verified_model=Path(value)
            return self.verified_model
        except (OSError,ValueError,TypeError,urllib.error.URLError) as exc:
            raise ServerError('서버의 실제 모델 정보를 확인할 수 없습니다.') from exc
    def _token_budget(self,system,user,minimum,conversion=None):
        # Count the exact chat template and user text with the running model's tokenizer.
        def post(endpoint,body):
            req=urllib.request.Request(self.url+endpoint,data=json.dumps(body,ensure_ascii=False).encode('utf8'),headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=10) as response:return json.load(response)
        try:
            template=post('/apply-template',{'messages':self.adapter.messages(system,user)})['prompt']
            def count(value):
                tokens=post('/tokenize',{'content':value,'add_special':False})['tokens']
                if conversion and (not isinstance(tokens,list) or not tokens):
                    raise ValueError('missing tokenizer result')
                return len(tokens)
            prompt_tokens=count(template)
            user_tokens=count(user)
            if conversion:
                # On the bundled Gemma 4 runtime, API usage includes one more
                # input token than /apply-template + /tokenize(add_special=False).
                extra = int(self.adapter.family == 'gemma4')
                conversion.record['template_n'] = prompt_tokens
                conversion.record['special_reserve'] = extra
                prompt_tokens += extra
                remaining=self.context-prompt_tokens-32
                if remaining<minimum:
                    raise ServerError(f'E1006: P2P 입력 {prompt_tokens}토큰, 컨텍스트 {self.context}토큰. 출력 공간이 부족합니다.')
                return conversion.allowance(remaining,minimum,user_tokens,count),prompt_tokens
        except (OSError,ValueError,KeyError,TypeError,urllib.error.URLError) as exc:
            if conversion:
                raise ServerError('P2P 토큰 계수 실패. 서버 연결과 모델을 확인하세요.') from exc
            log('WARNING','INFERENCE','Token counts unavailable; using existing output limit')
            return minimum,None
        available=self.context-prompt_tokens-32
        if available<minimum:
            raise ServerError(f'E1006: 컨텍스트 한도 초과 (입력 {prompt_tokens} 토큰, 컨텍스트 {self.context} 토큰). 입력을 줄이거나 컨텍스트가 큰 모델 환경을 사용하세요.')
        budget=min(available,max(minimum,min(1024,128+(user_tokens*3//4))))
        return budget,prompt_tokens
    def chat_p2p(self, system, user, request, negative=None):
        from .p2p_budget import Conversion
        return self.chat(system, user, conversion=Conversion(request, negative))

    def chat(self, system, user, max_tokens=256, timeout=None, *, conversion=None):
        # One serial slot. Only a completed same-policy request may prime the next call.
        prior, self._last_system = self._last_system, None
        self._check_cancel()
        if not self.process or self.process.poll() is not None: raise ServerError('owned server is not running')
        self._verify_model()
        guard=None
        if conversion:
            from .p2p_budget import LoopGuard, verify_conversion
            max_tokens,input_tokens=self._token_budget(system,user,max_tokens,conversion)
            guard=LoopGuard(user)
        else:
            max_tokens,input_tokens=self._token_budget(system,user,max_tokens)
        self._check_cancel()
        log('DEBUG','INFERENCE',f'template_input_tokens={input_tokens if input_tokens is not None else "N/A"} allocated_output_tokens={max_tokens}')
        payload={'model':'local','messages':self.adapter.messages(system,user), 'max_tokens':max_tokens,'stream':True,'stream_options':{'include_usage':True},'cache_prompt':prior is not None and prior == system,**self.adapter.sampling()}
        req=urllib.request.Request(self.url+'/v1/chat/completions',data=json.dumps(payload,ensure_ascii=False).encode('utf-8'),headers={'Content-Type':'application/json'})
        effective_timeout=timeout if timeout is not None else max(self.request_timeout,min(600,int(self.request_timeout*max_tokens/256)))
        log('DEBUG','INFERENCE',f'context={self.context} max_tokens={max_tokens} timeout={effective_timeout} temperature=0 seed=42 model={self.model.name}'); start=time.perf_counter(); first=None; chunks=[]; finish=None; completed=False; usage=None; timings=None; deadline=time.monotonic()+effective_timeout
        try:
            with urllib.request.urlopen(req,timeout=effective_timeout) as response:
                with self._socket_lock:
                    try:self._active_socket=response.fp.raw._sock
                    except AttributeError:self._active_socket=None
                self._check_cancel()
                for raw in response:
                    self._check_cancel()
                    if time.monotonic()>deadline: raise TimeoutError('request total deadline exceeded')
                    line=raw.decode('utf-8').strip()
                    if not line.startswith('data: '): continue
                    data=line[6:]
                    if data=='[DONE]': completed=True; break
                    try: packet=json.loads(data)
                    except json.JSONDecodeError as exc: raise ServerError('invalid streaming JSON') from exc
                    usage=packet.get('usage') or usage
                    timings=packet.get('timings') or timings
                    choices=packet.get('choices',[])
                    if choices:
                        content=choices[0].get('delta',{}).get('content') or ''
                        if content and first is None: first=time.perf_counter()-start
                        chunks.append(content); finish=choices[0].get('finish_reason') or finish
                        if guard and content and finish!='length':
                            guard.feed(content)
            self._check_cancel()
            if not completed or finish is None: raise ServerError('incomplete server stream')
            log('DEBUG','INFERENCE',f'input_tokens={(usage or {}).get("prompt_tokens", "N/A")} output_tokens={(usage or {}).get("completion_tokens", "N/A")} finish_reason={finish} elapsed={time.perf_counter()-start:.3f}s')
            text=''.join(chunks).strip()
            if conversion and finish not in ('stop','length'):
                raise ServerError('P2P 비정상 종료: '+str(finish))
            if not text and not (conversion and finish=='length'):
                raise ServerError('E1001: EMPTY_OUTPUT')
            if guard and finish=='stop':
                guard.feed('',final=True)
                verify_conversion(conversion,text,usage)
            if (finish == 'stop' and self.adapter.family == 'qwen35'
                    and self.adapter.size_label in ('4B', '9.0B') and not self._cancel_event.is_set()):
                self._last_system = system
            result={'text':text,'first_token_seconds':first,'total_seconds':time.perf_counter()-start,'finish_reason':finish,'memory':memory_info(self.process.pid),'usage':usage,'server_timings':timings,'token_budget':max_tokens,'temperature':payload['temperature'],'seed':payload['seed'],'top_p':None,'top_k':None}
            if conversion:
                result['p2p_budget']=dict(conversion.record,prompt_n=input_tokens)
            return result
        except (OSError,ValueError,urllib.error.URLError,TimeoutError) as exc:
            self._check_cancel()
            if conversion:
                from .engine import ValidationError
                if isinstance(exc, ValidationError):
                    raise
            raise ServerError('server request failed or timed out: '+str(exc)) from exc
        finally:
            with self._socket_lock:self._active_socket=None
    def close(self):
        self._last_system = None
        self.verified_model=None
        if self.process:log('INFO','SERVER','Stopping owned server')
        if self.process:
            if self.process.poll() is None:
                self.process.terminate()
                try: self.process.wait(timeout=5)
                except subprocess.TimeoutExpired: self.process.kill(); self.process.wait(timeout=5)
            self.process=None
        if self.job: _close_job(self.job); self.job=None
        if self.log: self.log.close(); self.log=None
    def __enter__(self): return self.start()
    def __exit__(self,*args): self.close()
