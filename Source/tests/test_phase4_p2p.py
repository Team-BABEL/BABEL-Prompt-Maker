import unittest
from pathlib import Path
from babel_phase2.p2p import P2PRequest,generate_p2p,detect_source_format
from babel_phase2.engine import ValidationError,InputError
R=Path(__file__).resolve().parents[1]
class Fake:
 def __init__(self,text):self.text=text;self.calls=[]
 def chat(self,s,u,*a,**kw):self.calls.append((s,u));return {'text':self.text,'finish_reason':'stop'}
class P2PTests(unittest.TestCase):
 def test_no_false_source_model(self):
  self.assertEqual(detect_source_format('a woman, red coat, rain, umbrella'),'comma-separated tags or mixed');self.assertIn('unknown',P2PRequest('red umbrella','flux').user_message());self.assertIn('unknown',P2PRequest('red umbrella','flux',source_model='auto').user_message())
 def test_pony_target_prefix(self):
  r=generate_p2p(Fake('red umbrella, rain'),R/'generators',P2PRequest('A red umbrella in rain','pony',source_modality='image'));self.assertTrue(r['prompt'].startswith('score_9'));self.assertEqual(r['task'],'p2p')
 def test_unsupported_negative_and_weight(self):
  r=generate_p2p(Fake('A red umbrella.'),R/'generators',P2PRequest('(red umbrella:1.2)','flux',negative_prompt='text',source_modality='image'));self.assertEqual({x['kind'] for x in r['limitations']},{'negative_not_supported','weight_equivalence'});self.assertEqual(r['source_negative'],'text')
 def test_video_audio_preserved(self):
  src='integrated_multimodal_description: [Shot 1] A woman walks.\noverall_soundscape: footsteps\nnon_diegetic_music: piano';server=Fake('A woman.');
  with self.assertRaises(InputError):generate_p2p(server,R/'generators',P2PRequest(src,'flux'))
  self.assertEqual(server.calls,[])
 def test_edit_reference(self):
  req=P2PRequest('Change Image 1 color','qwen_image',options={'qwen_mode':'edit'},source_modality='image_edit');r=generate_p2p(Fake('Change < IMAGE 1 > color.'),R/'generators',req);self.assertIn('<image1>',r['prompt'])
  with self.assertRaises(ValidationError):generate_p2p(Fake('Change image2.'),R/'generators',req)
 def test_supported_negative_separate(self):
  class Two(Fake):
   def chat(self,s,u,*a,**kw):
    self.calls.append((s,u));return {'text':'blur, text' if 'NEGATIVE ONLY' in s else 'A red umbrella.', 'finish_reason':'stop'}
  server=Two('');r=generate_p2p(server,R/'generators',P2PRequest('A red umbrella','sdxl',negative_prompt='blur, text',source_modality='image'));self.assertEqual(r['negative'],'blur, text');self.assertEqual(len(server.calls),2)
 def test_h3_output_and_reference_free_edit(self):
  text='integrated_multimodal_description: [Shot 1] A woman stands.\n\noverall_soundscape: N/A\n\nnon_diegetic_music: N/A';r=generate_p2p(Fake(text),R/'generators',P2PRequest('A woman stands','minimax_h3',source_modality='video'));self.assertIn('[Shot 1]',r['prompt']);self.assertTrue(r['fields'])
  r=generate_p2p(Fake('Change the jacket.'),R/'generators',P2PRequest('Change the jacket','qwen_image',options={'qwen_mode':'edit'},source_modality='image'));self.assertEqual(r['limitations'][0]['kind'],'edit_reference_unspecified')
 def test_all_profile_variants_structure(self):
  for gen in ('sdxl','pony','flux','qwen_image','minimax_image','z_image'):
   variants=[None];folder=R/'generators'/gen/'variants'
   if folder.exists():variants.extend(p.name for p in folder.iterdir() if p.is_dir())
   for variant in variants:
    with self.subTest(generator=gen,variant=variant):
     result=generate_p2p(Fake('A person in blue.'),R/'generators',P2PRequest('A person in blue.',gen,target_variant=variant,source_modality='image'));self.assertTrue(result['prompt'])
 def test_connection_error_is_propagated(self):
  from babel_phase2.server import ServerError
  class Broken:
   def chat(self,*a,**kw):raise ServerError('actual connection failed')
  with self.assertRaisesRegex(ServerError,'actual connection failed'):generate_p2p(Broken(),R/'generators',P2PRequest('A woman','flux',source_modality='image'))
 def test_negative_not_sent_in_positive_call(self):
  class Two(Fake):
   def chat(self,s,u,*a,**kw):
    self.calls.append((s,u));return {'text':'blur' if 'NEGATIVE ONLY' in s else 'A person.', 'finish_reason':'stop'}
  server=Two('');r=generate_p2p(server,R/'generators',P2PRequest('A person.\nNegative prompt: blur','sdxl',source_modality='image'));self.assertNotIn('Negative prompt: blur',server.calls[0][1]);self.assertIn('blur',server.calls[1][1]);self.assertEqual(r['source_negative'],'blur')
 def test_legacy_negative_option_and_bare_reference(self):
  r=generate_p2p(Fake('A scene.'),R/'generators',P2PRequest('A scene','flux',options={'negative_ko':'blur'},source_modality='image'));self.assertEqual(r['limitations'][0]['kind'],'negative_not_supported');self.assertEqual(r['source_negative'],'blur')
  r=generate_p2p(Fake('image1'),R/'generators',P2PRequest('<image1>','qwen_image',options={'qwen_mode':'edit'},source_modality='image'));self.assertIn('edit_instruction_unspecified',[x['kind'] for x in r['limitations']])
 def test_cross_modal_block_before_call(self):
  cases=[P2PRequest('A woman','minimax_h3',source_model='flux'),P2PRequest('A person walks','flux',source_modality='video'),P2PRequest('A woman','minimax_h3',source_modality='image_edit'),P2PRequest('integrated_multimodal_description: scene','flux')]
  for request in cases:
   server=Fake('never')
   with self.subTest(request=request):
    with self.assertRaisesRegex(InputError,'교차 변환'):generate_p2p(server,R/'generators',request)
    self.assertEqual(server.calls,[])
 def test_internal_engine_cannot_bypass_preflight(self):
  from babel_phase2.engine import generate
  server=Fake('never');req=P2PRequest('A woman','minimax_h3',source_model='flux')
  with self.assertRaises(InputError):generate(server,R/'generators','minimax_h3','A woman',_p2p_request=req)
  self.assertEqual(server.calls,[])
  req=P2PRequest('A woman','flux',source_model='flux')
  with self.assertRaises(InputError):generate(server,R/'generators','minimax_h3','A woman',_p2p_request=req)
  self.assertEqual(server.calls,[])
 def test_ambiguous_and_conflicting_source(self):
  for request in (P2PRequest('A person walks','flux'),P2PRequest('A person walks','minimax_h3',source_model='auto'),P2PRequest('integrated_multimodal_description: x','minimax_h3',source_modality='image')):
   server=Fake('never')
   with self.assertRaises(InputError):generate_p2p(server,R/'generators',request)
   self.assertEqual(server.calls,[])
 def test_video_to_video_and_explicit_source(self):
  output='integrated_multimodal_description: [Shot 1] A woman walks.\n\noverall_soundscape: N/A\n\nnon_diegetic_music: N/A';server=Fake(output)
  r=generate_p2p(server,R/'generators',P2PRequest('integrated_multimodal_description: [Shot 1] A woman walks.','minimax_h3'));self.assertEqual(len(server.calls),1);self.assertIn('[Shot 1]',r['prompt'])
  server=Fake(output);generate_p2p(server,R/'generators',P2PRequest('A woman walks.','minimax_h3',source_modality='video'));self.assertEqual(len(server.calls),1)
 def test_score_tag_rejection(self):
  with self.assertRaises(ValidationError):generate_p2p(Fake('score_9, a woman'),R/'generators',P2PRequest('score_9, a woman','flux',source_modality='image'))
if __name__=='__main__':unittest.main()
