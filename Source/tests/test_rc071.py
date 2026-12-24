import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark_core import CaptureServer,aggregate_requests,discover_models,extended_stats
from benchmark_prompts import example
from babel_phase2.server import LlamaServer

class Tests(unittest.TestCase):
 def test_nested_models(self):
  with tempfile.TemporaryDirectory() as d:
   sub=Path(d)/'하위';sub.mkdir();model=sub/'test-Q4_K_M.gguf';model.write_bytes(b'GGUF');self.assertEqual(len(discover_models(d,[model])),1)
 def test_aggregate_weighted(self):
  requests=[{'input_tokens':10,'output_tokens':20,'prompt_seconds':2,'output_seconds':4},{'input_tokens':30,'output_tokens':10,'prompt_seconds':3,'output_seconds':1}]
  result=aggregate_requests(requests);self.assertEqual(result['prompt_tps'],8);self.assertEqual(result['output_tps'],6);self.assertIsNone(aggregate_requests([{'input_tokens':2}])['prompt_tps'])
 def test_server_stream_usage(self):
  class Process:
   pid=1
   def poll(self):return None
  class Response:
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def __iter__(self):
    for packet in ({'choices':[{'delta':{'content':'test'},'finish_reason':None}]},{'choices':[{'delta':{},'finish_reason':'stop'}],'usage':{'prompt_tokens':10,'completion_tokens':20},'timings':{'prompt_ms':2000,'predicted_ms':4000}}):yield ('data: '+json.dumps(packet)+'\n').encode()
    yield b'data: [DONE]\n'
  server=LlamaServer('server.exe','model.gguf');server.url='http://127.0.0.1:9999';server.process=Process();server._verify_model=lambda:None;server._token_budget=lambda *args:(128,10)
  with patch('urllib.request.urlopen',return_value=Response()),patch('babel_phase2.server.memory_info',return_value=None):
   capture=CaptureServer(server);capture.chat('system','user');data=aggregate_requests(capture.requests)
  self.assertEqual(data['prompt_tps'],5);self.assertEqual(data['output_tps'],5);self.assertEqual(capture.requests[0]['token_budget'],128);server.process=None
 def test_examples(self):
  self.assertEqual(example('flux','short')['version'],1);self.assertNotEqual(example('flux','short')['text'],example('minimax_h3','short')['text']);self.assertIsNone(example('flux','custom'))

if __name__=='__main__':unittest.main()
