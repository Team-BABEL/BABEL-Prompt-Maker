import json,unittest
from pathlib import Path
from babel_phase2.engine import generate,ValidationError,PREFIX
from babel_phase2.service import TimelineReviewService
from babel_phase2.timeline_adapter import assemble_timeline
from beta2_generation import generate_negative
from audio_pipeline import generate as audio,AudioError
from response_cleanup import strip_response_preamble
from preset_system import load_presets,assemble
ROOT=Path(__file__).resolve().parents[1]/'generators'
class Fake:
 def __init__(self,*texts):self.texts=list(texts);self.calls=[]
 def chat(self,system,user,**kwargs):self.calls.append((system,user));return {'text':self.texts.pop(0),'finish_reason':'stop'}
def j(value):return json.dumps(value,ensure_ascii=False)
def fields(visual):return 'integrated_multimodal_description: '+visual+'\noverall_soundscape: N/A\nnon_diegetic_music: N/A'
def payload(**v):return {'fields':{k:{'enabled':True,'text':x} for k,x in v.items()}}
class CleanupTests(unittest.TestCase):
 def test_exact_wrappers_and_protected_body(self):
  for raw in ('A prompt: red umbrella.','Here is the prompt in the scene.','A sign reads Here is the prompt:','Here is the translation on a sign.','<lora:here is the prompt:0.8>',''):self.assertEqual(strip_response_preamble(raw),raw)
  self.assertEqual(strip_response_preamble('Here is the prompt: A red umbrella.'),'A red umbrella.')
  self.assertEqual(strip_response_preamble('HERE IS THE TRANSLATION: piano'),'piano')
  self.assertEqual(strip_response_preamble('[Shot 1] Here is the prompt: A woman.',shot=True),'[Shot 1] A woman.')
 def test_image_negative_tags_preset(self):
  s=Fake('Here is the prompt: A woman.','Here is the translation: blurry');r=generate(s,ROOT,'sdxl','여성',options={'negative_ko':'흐림','tags_enabled':True,'tags':['Aa_Bb','<lora:test:0.7>']});self.assertEqual(r['prompt'],'A woman., Aa_Bb, <lora:test:0.7>');self.assertEqual(r['negative'],'blurry');self.assertEqual(len(s.calls),2);p=next(p for p in load_presets()['positive'] if p['id']=='natural_realism');self.assertIn('Aa_Bb',assemble(r['prompt'],p,'tags'));self.assertEqual(r['raw_qwen_output'],'Here is the prompt: A woman.')
  r=generate(Fake('Here is the prompt: scene'),ROOT,'pony','장면');self.assertEqual(r['prompt'],PREFIX+', scene')
  f=Fake(j({'negative':'Here is the translation: blurry'}));self.assertEqual(generate_negative(f,ROOT,'sdxl',None,'흐림 제외','A woman')['negative'],'blurry');self.assertEqual(len(f.calls),1)
  with self.assertRaises(ValidationError):generate(Fake('Here is the prompt:'),ROOT,'sdxl','장면')
  with self.assertRaises(ValidationError):generate(Fake('scene','Here is the translation:'),ROOT,'sdxl','장면',options={'negative_ko':'흐림'})
  with self.assertRaises(ValidationError):generate_negative(Fake(j({'negative':'Here is the translation:'})),ROOT,'sdxl',None,'흐림 제외','A woman')
  self.assertEqual(generate_negative(Fake(j({'negative':''})),ROOT,'sdxl',None,'장면','A woman')['negative'],'')
 def test_h3_fields_and_timeline_review(self):
  r=generate(Fake(fields('[Shot 1] Here is the prompt: A woman walks.')),ROOT,'minimax_h3','여성이 걷는다');self.assertIn('[Shot 1] A woman walks.',r['prompt']);self.assertNotIn('Here is the prompt:',r['prompt'])
  direct='integrated_multimodal_description: [Shot 1] A woman walks.\noverall_soundscape: Here is the translation: wind\nnon_diegetic_music: N/A';cleaned=generate(Fake(direct),ROOT,'minimax_h3','여성');self.assertIn('overall_soundscape: wind',cleaned['prompt'])
  preserved=assemble_timeline(ROOT,'0~2초: 여성이 걷는다.',['A woman walks.'],'Here is the prompt: 안녕','N/A');self.assertIn('Here is the prompt: 안녕',preserved['prompt'])
  with self.assertRaises(ValidationError):generate(Fake(fields('[Shot 1] Here is the prompt:')),ROOT,'minimax_h3','여성')
  with self.assertRaises(ValidationError):generate(Fake('Here is the prompt:\n'+fields('[Shot 1] woman')),ROOT,'minimax_h3','여성')
  f=Fake(j(['Here is the translation: A door opens.','Here is the prompt: A woman enters.']));svc=TimelineReviewService(f,ROOT);v=svc.generate('0~2초: 문이 열린다.\n2~4초: 여성이 들어온다.','N/A','N/A',duration=4);self.assertEqual([x['english'] for x in v['review_shots']],['A door opens.','A woman enters.']);self.assertEqual([(x['start'],x['end']) for x in v['review_shots']],[(0,2),(2,4)]);self.assertEqual(len(f.calls),1);self.assertNotIn('Here is the',svc.approve()['prompt'])
  with self.assertRaises(ValidationError):TimelineReviewService(Fake(j(['Here is the translation:'])),ROOT).generate('0~2초: 문이 열린다.','N/A','N/A')
 def test_audio_single_batch_retry_and_dialogue(self):
  for key in ('voice','ambience','effects','music'):
   s=Fake(j({key:'Here is the translation: test'}));r=audio(s,payload(**{key:'소리'}));self.assertEqual(r['items'][key],'test');self.assertEqual(len(s.calls),1)
  data=payload(ambience='비',music='피아노');data['dialogues']=[{'enabled':True,'speaker_id':'','text':'Here is the prompt: 안녕'}];s=Fake(j({'ambience':'Here is the translation: rain','music':'Here is the prompt: piano'}));r=audio(s,data);self.assertEqual(r['items'],{'ambience':'rain','music':'piano'});self.assertIn('Here is the prompt: 안녕',r['overall_soundscape']);self.assertEqual(len(s.calls),1)
  s=Fake(j({'ambience':'rain','music':'Here is the translation:'}),j({'music':'piano'}));r=audio(s,payload(ambience='비',music='피아노'));self.assertEqual(r['items']['music'],'piano');self.assertEqual(r['first_failure'],'A3103');self.assertEqual(len(s.calls),2);self.assertNotIn('ambience',s.calls[1][1])
  with self.assertRaises(AudioError) as e:audio(Fake(j({'music':'Here is the translation:'}),j({'music':'Here is the translation:'})),payload(music='피아노'))
  self.assertEqual(e.exception.code,'A3109')
if __name__=='__main__':unittest.main()
