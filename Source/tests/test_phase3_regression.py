import importlib.util,types,unittest,zipfile
from pathlib import Path
from babel_phase2 import engine as current
from babel_phase2.request_policy import is_qwen35_9b,N2PRequest,select_profile_instructions
R=Path(__file__).resolve().parents[1]
with zipfile.ZipFile(R.parent/'babel_200_p2p_stabilization'/'phase3_phase2_source_snapshot.zip') as z:old_source=z.read('babel_phase2/engine.py')
old=types.ModuleType('babel_phase2.phase3_old');old.__package__='babel_phase2';exec(compile(old_source,'phase2_snapshot/engine.py','exec'),old.__dict__)
class Fake:
 def __init__(self,family='qwen35',size='4B',replies=None):self.adapter=types.SimpleNamespace(family=family,size_label=size);self.calls=[];self.replies=list(replies or ['A scene.']);self.preserve_audio_input=False
 def chat(self,system,user):
  self.calls.append((system,user));v=self.replies.pop(0) if len(self.replies)>1 else self.replies[0]
  return {'text':v,'finish_reason':'stop','first_token_seconds':1,'total_seconds':2,'memory':None}
def run(engine,server,gen,variant=None,options=None):
 try:return ('result',engine.generate(server,R/'generators',gen,'원래 입력',variant,options))
 except Exception as e:return ('error',type(e).__name__,str(e))
class AssemblyRegression(unittest.TestCase):
 def compare(self,gen,variant=None,options=None,family='qwen35',size='4B',replies=None):
  x=Fake(family,size,replies);y=Fake(family,size,replies);before=run(old,x,gen,variant,options);after=run(current,y,gen,variant,options);self.assertEqual(before,after);self.assertEqual(x.calls,y.calls)
 def test_all_existing_profiles(self):
  for gen in ('sdxl','pony','flux','qwen_image','minimax_image','z_image'):
   with self.subTest(gen=gen):self.compare(gen)
  for gen in ('flux','minimax_image','z_image'):
   for v in (R/'generators'/gen/'variants').iterdir():
    if v.is_dir():
     with self.subTest(variant=v.name):self.compare(gen,v.name)
 def test_phase2_policies_and_triggers(self):
  self.compare('flux',family='qwen35',size='9.0B')
  self.compare('qwen_image',options={'qwen_mode':'edit','tags_enabled':True,'tags':['image1','image1','tag']},replies=['Use Image 1 and < IMAGE 2 >.'])
  self.compare('sdxl',options={'negative_ko':'글자'},replies=['A scene.','text'])
  self.compare('pony',replies=['Description: scene','A scene.'])
 def test_h3_and_existing_failures(self):
  h3='integrated_multimodal_description: [Shot 1] A person walks.\n\noverall_soundscape: N/A\n\nnon_diegetic_music: N/A'
  self.compare('minimax_h3',replies=[h3]);self.compare('minimax_h3',replies=['invalid']);self.compare('sdxl',options={'tags':['x']});self.compare('qwen_image',options={'qwen_mode':'invalid'})
  reference='subject_definitions: person\n\nsummary: person walks\n\nretention_analysis: keep person\n\ndetailed_description: [Shot 1] A person walks.\n\noverall_soundscape: N/A\n\nnon_diegetic_music: N/A'
  self.compare('minimax_h3',options={'mode':'reference'},replies=['invalid',reference])
 def test_size_metadata(self):
  for label in ('9B','9.0B',' 9.00 b ','9.000b'):
   self.assertTrue(is_qwen35_9b(types.SimpleNamespace(family='qwen35',size_label=label)))
  for label in ('','9','9.1B','19B','9M','unknown',None):
   self.assertFalse(is_qwen35_9b(types.SimpleNamespace(family='qwen35',size_label=label)))
  self.assertFalse(is_qwen35_9b(types.SimpleNamespace(family='qwen3',size_label='9B')))
 def test_request_contract(self):
  x=N2PRequest('의도','flux');self.assertEqual(x.user_message(),'한국어: 의도\n영어 프롬프트:');self.assertEqual(x.generator,'flux')
  loaded=current.load_profile(R/'generators','flux');rules=select_profile_instructions(loaded,'flux','T2VA');self.assertTrue(rules);self.assertNotIn('Translate the user request', ' '.join(rules))
if __name__=='__main__':unittest.main()
