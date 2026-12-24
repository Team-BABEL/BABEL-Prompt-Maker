import json,tempfile,threading,unittest
from pathlib import Path
from benchmark_core import run_benchmark,save_pair,discover_models,summarize
class Proc:
 def __init__(self):self.dead=False;self.pid=123
 def poll(self):return 0 if self.dead else None
class Slot:
 def __init__(self):self._server=self;self.process=None;self.context=4096;self.threads=4;self.model='original';self.events=[]
 def reconfigure(self,c):
  if self.process and self.process.poll() is None:raise RuntimeError('still running')
  self.model=c['model_path'];self.events.append(('config',self.model))
 def start(self):self.events.append(('start',self.model));self.process=Proc()
 def close(self):
  if self.process:self.process.dead=True
  self.events.append(('stop',self.model));self.process=None
class Samples:
 def __init__(self,slot):pass
 def start(self):pass
 def stop(self):return [{'cpu_percent':30.,'system_ram_used':200,'gui_memory':20,'server_memory':50}]
def fake(*_):return {'raw_qwen_output':'원문 한글','validation':'structural_only','timing':{'first_token_seconds':.1,'total_seconds':1.5}}
def preflight(*_):return {'status':'ok'}
class TestBench(unittest.TestCase):
 def test_sequential_restore_save_and_measurements(self):
  slot=Slot();slot.start();models=[{'path':f'model{i}.gguf','name':str(i)} for i in range(2)];progress=[]
  result=run_benchmark(slot,{'model_path':'original'},'.',models,'flux',None,'검사',2,1,0,progress=progress.append,generate_fn=fake,preflight=preflight,sampler_factory=Samples)
  self.assertEqual(result['status'],'complete');self.assertEqual(slot.model,'original');self.assertIsNotNone(slot.process);self.assertEqual([x[1] for x in slot.events if x[0]=='start'],['original','model0.gguf','model1.gguf','original']);self.assertEqual(len(result['models'][0]['runs']),2);self.assertEqual(summarize(result['models'][0])['success'],2);self.assertIsNone(result['models'][0]['runs'][0]['output_tps']);self.assertEqual(progress[-1]['done'],6);self.assertTrue(any(p['done']==0 and p['eta_seconds'] is None for p in progress));self.assertTrue(any(0<p['done']<p['total'] and p['eta_seconds'] is not None for p in progress))
  with tempfile.TemporaryDirectory() as d:
   files=save_pair(Path(d)/'한글 !',[result]);self.assertEqual(json.loads(files[0].read_text(encoding='utf8'))['reports'][0]['prompt'],'검사');self.assertIn('원문 한글',files[1].read_text(encoding='utf8'))
   with self.assertRaises(FileExistsError):save_pair(Path(d)/'한글 !',[result])
 def test_cancel_preserves_completed_runs_and_offline(self):
  slot=Slot();cancel=threading.Event()
  def onprogress(p):
   if p['done']==1:cancel.set()
  result=run_benchmark(slot,{'model_path':'original'},'.',[{'path':'one.gguf','name':'one'}],'flux',None,'검사',3,0,0,cancel,onprogress,generate_fn=fake,preflight=preflight,sampler_factory=Samples)
  self.assertEqual(result['status'],'cancelled');self.assertEqual(len(result['models'][0]['runs']),1);self.assertEqual(slot.model,'original');self.assertIsNone(slot.process)
 def test_scan_and_duplicate(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'name-Q4_K_M.gguf';p.write_bytes(b'GGUF');models=discover_models(d,[p]);self.assertEqual(len(models),1);self.assertEqual(models[0]['quantization'],'Q4_K_M')
   with self.assertRaises(ValueError):run_benchmark(Slot(),{'model_path':'x'},'.',models*2,'flux',None,'x')
 def test_failure_and_restoration_failure(self):
  slot=Slot();slot.start()
  def fail(*args):raise TimeoutError('mock timeout')
  result=run_benchmark(slot,{'model_path':'original'},'.',[{'path':'one.gguf','name':'one'}],'flux',None,'검사',1,0,0,generate_fn=fail,preflight=preflight,sampler_factory=Samples)
  self.assertEqual(result['models'][0]['runs'][0]['status'],'failed');self.assertEqual(slot.model,'original');self.assertIsNotNone(slot.process)
  result=run_benchmark(slot,{'model_path':'original'},'.',[{'path':'one.gguf','name':'one'}],'flux',None,'검사',1,0,0,generate_fn=fake,preflight=lambda path,*args: {'status':'block'} if path=='original' else {'status':'ok'},sampler_factory=Samples)
  self.assertEqual(result['status'],'failed');self.assertIsNotNone(result['restore_error'])
 def test_restores_loaded_model_when_selected_model_differs(self):
  slot=Slot();slot.model='loaded';slot.start()
  result=run_benchmark(slot,{'model_path':'selected'},'.',[{'path':'one.gguf','name':'one'}],'flux',None,'검사',1,0,0,generate_fn=fake,preflight=preflight,sampler_factory=Samples)
  self.assertEqual(result['status'],'complete');self.assertEqual(slot.model,'loaded');self.assertIsNotNone(slot.process)
if __name__=='__main__':unittest.main()
