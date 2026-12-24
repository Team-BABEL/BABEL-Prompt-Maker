"""Session-only benchmark orchestration over the existing server and engine."""
import json,os,platform,re,statistics,tempfile,threading,time
from collections import deque
from datetime import datetime
from pathlib import Path
from babel_phase2.engine import generate
from babel_phase2.server import memory_info
from memory_preflight import assess,message
from resource_monitor import _cpu_times,_system_memory
from version import VERSION

class Cancelled(Exception):pass

class CaptureServer:
 def __init__(self,slot):self.slot=slot;self.text=[];self.requests=[]
 def __getattr__(self,name):return getattr(self.slot,name)
 def chat(self,*args,**kwargs):
  result=self.slot.chat(*args,**kwargs)
  if result.get('text'):self.text.append(result['text'])
  usage=result.get('usage') or {};timing=result.get('server_timings') or {}
  self.requests.append({'input_tokens':usage.get('prompt_tokens'),'output_tokens':usage.get('completion_tokens'),'prompt_seconds':timing.get('prompt_ms')/1000 if isinstance(timing.get('prompt_ms'),(int,float)) else None,'output_seconds':timing.get('predicted_ms')/1000 if isinstance(timing.get('predicted_ms'),(int,float)) else None,'first_token_seconds':result.get('first_token_seconds'),'total_seconds':result.get('total_seconds'),'token_budget':result.get('token_budget'),'temperature':result.get('temperature'),'top_p':result.get('top_p'),'top_k':result.get('top_k'),'seed':result.get('seed')})
  return result

def aggregate_requests(requests):
 def total(key):
  values=[r.get(key) for r in requests]
  return sum(values) if values and all(isinstance(x,(int,float)) and not isinstance(x,bool) and x>=0 for x in values) else None
 def rate(count,seconds):return count/seconds if count is not None and seconds is not None and seconds>0 else None
 data={key:total(key) for key in ('input_tokens','output_tokens','prompt_seconds','output_seconds')};data['prompt_tps']=rate(data['input_tokens'],data['prompt_seconds']);data['output_tps']=rate(data['output_tokens'],data['output_seconds']);return data

def discover_models(directory,known=()):
 paths={}
 root=Path(directory)
 for path in list(root.rglob('*'))+list(map(Path,filter(None,known))):
  if path.is_file() and path.suffix.lower()=='.gguf':
   try:
    size=path.stat().st_size;match=re.search(r'(?i)(Q[2-8]_[A-Z0-9_]+|F16|BF16)',path.stem)
    paths[os.path.normcase(str(path.resolve()))]={'path':str(path.resolve()),'name':path.name,'size_bytes':size,'quantization':match.group(1).upper() if match else None}
   except OSError:continue
 return sorted(paths.values(),key=lambda item:item['name'].casefold())

def stats(values):
 v=[x for x in values if isinstance(x,(int,float)) and not isinstance(x,bool)]
 return {'mean':statistics.mean(v),'min':min(v),'max':max(v)} if v else {'mean':None,'min':None,'max':None}

def cpu_name():
 try:
  import winreg
  with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:return winreg.QueryValueEx(key,'ProcessorNameString')[0].strip()
 except (OSError,ImportError):return platform.processor() or None

def extended_stats(model):
 runs=[r for r in model['runs'] if r['status']=='success'];result={k:stats([r.get(k) for r in runs]) for k in ('generation_seconds','first_token_seconds','input_tokens','output_tokens','prompt_tps','output_tps')}
 for key in ('cpu_percent','system_ram_used','gui_memory','server_memory'):
  means=[(r.get('resources',{}).get(key,{}).get('mean'),r.get('sample_counts',{}).get(key,0)) for r in runs];count=sum(n for v,n in means if v is not None);weighted=sum(v*n for v,n in means if v is not None)/count if count else None
  peaks=stats([r.get('resources',{}).get(key,{}).get('max') for r in runs]);result[key]={'sample_weighted_mean':weighted,'mean_min_max_of_run_means':stats([v for v,n in means]),'mean_min_max_of_run_peaks':peaks,'overall_sampled_peak':peaks['max']}
 return result

def summarize(model):
 runs=model['runs'];successful=[r for r in runs if r['status']=='success']
 return {'success':len(successful),'failure':sum(r['status']=='failed' for r in runs),'generation_seconds':stats([r.get('generation_seconds') for r in successful]),'output_tps':stats([r.get('output_tps') for r in successful]),'cpu_percent':stats([r.get('resources',{}).get('cpu_percent',{}).get('mean') for r in successful]),'server_memory':stats([r.get('resources',{}).get('server_memory',{}).get('max') for r in successful]),'system_ram':stats([r.get('resources',{}).get('system_ram_used',{}).get('max') for r in successful])}

class Sampler:
 def __init__(self,server):self.server=server;self.stop_event=threading.Event();self.samples=deque(maxlen=3600);self.thread=None
 def start(self):
  self.thread=threading.Thread(target=self._run,daemon=True,name='benchmark-sampler');self.thread.start()
 def _run(self):
  previous=None
  while not self.stop_event.is_set():
   try:
    current=_cpu_times();cpu=None
    if previous and current:
     idle=current[0]-previous[0];total=current[1]+current[2]-previous[1]-previous[2]
     if total>0:cpu=max(0,min(100,100*(1-idle/total)))
    previous=current;ram=_system_memory();gui=memory_info(os.getpid());proc=self.server.process;server=memory_info(proc.pid) if proc and proc.poll() is None else None
    self.samples.append({'cpu_percent':cpu,'system_ram_used':ram['used'] if ram else None,'gui_memory':gui.get('working_set_bytes') if gui else None,'server_memory':server.get('working_set_bytes') if server else None})
   except (OSError,AttributeError,ValueError):pass
   self.stop_event.wait(1)
 def stop(self):
  self.stop_event.set()
  if self.thread:self.thread.join(timeout=3)
  return list(self.samples)

def safe_ram():
 try:return _system_memory()
 except (OSError,AttributeError,ValueError):return None

def run_benchmark(slot,config,profile_root,models,generator,variant,prompt,repeats=3,warmups=1,cooldown=5,cancel=None,progress=None,generate_fn=generate,preflight=assess,sampler_factory=Sampler,active_request=None):
 """Mutates only the server slot; restores selected config and prior online state."""
 cancel=cancel or threading.Event();progress=progress or (lambda *_:None)
 if not models or len(models)>3 or len({os.path.normcase(str(Path(x['path']).resolve())) for x in models})!=len(models):raise ValueError('서로 다른 모델을 선택하세요.')
 counts=[repeats]*len(models) if type(repeats) is int else list(repeats)
 if not prompt.strip() or len(counts)!=len(models) or not all(type(n) is int and 1<=n<=50 for n in counts) or not (0<=warmups<=10 and 0<=cooldown<=300):raise ValueError('프롬프트 또는 반복 설정이 유효하지 않습니다.')
 previous=dict(config);was_online=bool(slot.process and slot.process.poll() is None);previous_runtime=dict(previous,model_path=str(slot.model)) if was_online else previous;started=time.monotonic();done=0;total=sum(counts)+len(models)*warmups;rows=[];errors=[];status='complete';restore_error=None
 report={'type':'multi' if len(models)>1 else 'single','created_at':datetime.now().isoformat(timespec='seconds'),'environment':{'cpu':cpu_name(),'os':platform.platform(),'system_ram':(safe_ram() or {}).get('total'),'engine':'llama.cpp b12651 f5e6915c2','babel':VERSION},'profile':{'generator':generator,'variant':variant},'prompt':prompt,'settings':{'context':slot.context,'threads':getattr(slot._server,'threads',None),'threads_batch':getattr(slot._server,'threads_batch',None),'repeats':repeats,'warmups':warmups,'cooldown_seconds':cooldown,'token_budget':None,'temperature':0,'seed':42,'top_p':None,'top_k':None},'before':{'selected_model':previous.get('model_path'),'loaded_model':previous_runtime.get('model_path') if was_online else None,'online':was_online},'measurement_basis':{'cpu':'system-wide percent','memory':'sampled system physical used and per-process working set in bytes','sample_interval_seconds':1},'models':rows,'errors':errors,'status':'running','restore_error':None}
 def notify(stage,detail=''):
  elapsed=time.monotonic()-started;eta=(elapsed/done*(total-done)) if done>0 and done<total else (0 if done>=total else None);progress({'stage':stage,'detail':detail,'done':done,'total':total,'eta_seconds':eta})
 def check():
  if cancel.is_set():raise Cancelled()
 def request(server):
  if active_request:
   with active_request['lock']:
    check();active_request['process']=slot.process
  try:return generate_fn(server,profile_root,generator,prompt,variant,{})
  finally:
   if active_request:
    with active_request['lock']:active_request['process']=None
 def stop_server():
  proc=slot.process;notify('모델 언로드');slot.close()
  if proc and proc.poll() is None:raise RuntimeError('이전 서버 종료가 확인되지 않아 다음 모델을 시작하지 않습니다.')
 try:
  if slot.process:stop_server()
  for index,model in enumerate(models):
   check();row={'model':model,'runs':[],'load_seconds':None,'ram_before':safe_ram(),'ram_after_unload':None,'failures':[]};rows.append(row);notify('모델 로딩',model['name'])
   candidate=dict(previous,model_path=model['path']);slot.reconfigure(candidate)
   assessment=preflight(model['path'],slot.context)
   if assessment['status']=='block':raise RuntimeError('메모리 부족: '+message(assessment))
   if assessment['status']=='warn':notify('메모리 경고',message(assessment))
   t=time.monotonic();slot.start();row['load_seconds']=getattr(slot._server,'load_seconds',None) or (time.monotonic()-t)
   for n in range(warmups):
    check();notify('워밍업',f"{model['name']} {n+1}/{warmups}");request(slot);done+=1
   for n in range(counts[index]):
    check();notify('성능 측정',f"{model['name']} {n+1}/{counts[index]}");sampler=sampler_factory(slot);sampler.start();t=time.monotonic();entry={'round':n+1,'status':'running','error':None,'raw':None,'validation':None,'first_token_seconds':None,'generation_seconds':None,'input_tokens':None,'output_tokens':None,'prompt_tps':None,'output_tps':None}
    capture=CaptureServer(slot)
    try:
     result=request(capture);timing=result.get('timing') or {};entry.update(status='success',raw=result.get('raw_qwen_output'),validation=result.get('validation'),first_token_seconds=timing.get('first_token_seconds'),generation_seconds=timing.get('total_seconds'))
    except Exception as exc:
     entry.update(status='cancelled' if cancel.is_set() else 'failed',raw='\n\n'.join(capture.text) or None,error=f'{type(exc).__name__}: {exc}');row['failures'].append(entry['error'])
    finally:
     entry['requests']=capture.requests;entry.update(aggregate_requests(capture.requests))
     if capture.requests:
      times=[r.get('total_seconds') for r in capture.requests];entry['generation_seconds']=sum(times) if all(isinstance(t,(int,float)) for t in times) else None;entry['first_token_seconds']=capture.requests[0].get('first_token_seconds');entry['token_budget']=[r.get('token_budget') for r in capture.requests]
     entry['elapsed_seconds']=time.monotonic()-t;samples=sampler.stop();entry['sample_count']=len(samples);entry['sample_counts']={key:sum(isinstance(s.get(key),(int,float)) for s in samples) for key in ('cpu_percent','system_ram_used','gui_memory','server_memory')};entry['resources']={key:stats([s.get(key) for s in samples]) for key in ('cpu_percent','system_ram_used','gui_memory','server_memory')};row['runs'].append(entry);done+=1;notify('성능 측정',f"{model['name']} {n+1}/{counts[index]}")
    check()
    if not slot.process or slot.process.poll() is not None:raise RuntimeError('측정 중 서버 연결이 종료되었습니다.')
   stop_server();row['ram_after_unload']=safe_ram()
   if index<len(models)-1 and cooldown:notify('쿨다운',f'{cooldown}초');
   if index<len(models)-1 and cooldown and cancel.wait(cooldown):raise Cancelled()
  if rows and not any(r['status']=='success' for row in rows for r in row['runs']):status='failed';errors.append('성공적으로 완료된 측정 회차가 없습니다.')
 except Cancelled:status='cancelled'
 except Exception as exc:status='cancelled' if cancel.is_set() else 'failed';errors.append(f'{type(exc).__name__}: {exc}')
 finally:
  try:
   if slot.process:stop_server()
   slot.reconfigure(previous_runtime)
   if was_online:
    assessment=preflight(previous_runtime['model_path'],slot.context)
    if assessment['status']=='block':raise RuntimeError('기존 모델 복원 중 메모리 부족: '+message(assessment))
    notify('기존 서버 복원');slot.start()
  except Exception as exc:restore_error=f'{type(exc).__name__}: {exc}';errors.append('복원 실패: '+restore_error);status='failed'
  for row in rows:row['statistics']=summarize(row);row['statistics_v2']=extended_stats(row)
  report.update(status=status,restore_error=restore_error,ended_at=datetime.now().isoformat(timespec='seconds'),duration_seconds=time.monotonic()-started,after={'online':bool(slot.process and slot.process.poll() is None),'loaded_model':str(slot.model) if slot.process and slot.process.poll() is None else None});notify({'complete':'완료','cancelled':'취소','failed':'실패'}[status])
 return report

def markdown(report):
 def fmt(v):return 'N/A' if v is None else str(v)
 lines=['# BABEL 벤치마크 결과','',f"- 유형: {report['type']}",f"- 일시: {report['created_at']}",f"- 상태: {report['status']}",f"- 프로파일: {report['profile']}",f"- 입력: {report['prompt']}",f"- 실행 환경: {report['environment']}",f"- 설정: {report['settings']}",'']
 for model in report['models']:
  lines+=['## '+model['model']['name'],f"- 로딩 시간: {fmt(model.get('load_seconds'))}초",'| 회차 | 상태 | 생성 시간(초) | TPS | 검증 |','|---|---|---:|---:|---|']
  for run in model['runs']:lines.append(f"| {run['round']} | {run['status']} | {fmt(run['generation_seconds'])} | {fmt(run['output_tps'])} | {fmt(run['validation'])} |")
  for run in model['runs']:lines+=['',f"### 회차 {run['round']}",str(run.get('raw') or run.get('error') or 'N/A'),'']
  lines+=['상세 측정: `'+json.dumps(model,ensure_ascii=False)+'`','']
 lines+=['## 오류','\n'.join(report['errors']) or '없음',''];return '\n'.join(lines)

def save_pair(base,reports):
 base=Path(base).with_suffix('');targets=[base.with_suffix('.json'),base.with_suffix('.md')]
 if any(p.exists() for p in targets):raise FileExistsError('같은 이름의 결과 파일이 이미 있습니다.')
 data={'format_version':2,'reports':reports};contents=[json.dumps(data,ensure_ascii=False,indent=2)+'\n','\n\n'.join(markdown(x) for x in reports)];temporary=[];created=[]
 try:
  for target,content in zip(targets,contents):
   fd,name=tempfile.mkstemp(prefix='.babel-result-',dir=target.parent);temporary.append(Path(name))
   with os.fdopen(fd,'w',encoding='utf8',newline='\n') as f:f.write(content);f.flush();os.fsync(f.fileno())
  for temp,target in zip(temporary,targets):
   with target.open('xb') as f:
    created.append(target);f.write(temp.read_bytes())
  return targets
 except Exception:
  for target in created:target.unlink(missing_ok=True)
  raise
 finally:
  for temp in temporary:temp.unlink(missing_ok=True)
