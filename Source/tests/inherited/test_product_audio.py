import json,unicodedata,unittest
from audio_pipeline import AudioError,generate
class Fake:
 def __init__(self,outputs):self.outputs=iter(outputs);self.requests=[]
 def chat(self,system,user):self.requests.append(user);return {'text':next(self.outputs),'finish_reason':'stop'}
def obj(value):return json.dumps(value,ensure_ascii=False)
def field(text,enabled=True):return {'enabled':enabled,'text':text}
def dialog(text,sid='',enabled=True):return {'speaker_id':sid,'text':text,'enabled':enabled}
def ins(text,*targets):return {'text':text,'targets':list(targets)}
class ScopedTests(unittest.TestCase):
 def test_a01_a16_global_instruction(self):
  d={'fields':{'voice':field('속삭임'),'ambience':field('비'),'effects':field('발소리'),'music':field('피아노')},'dialogues':[dialog('안녕')],'instructions':[ins('모든 소리는 부드럽게','all_audio')]}
  out={'voice':'whispers','ambience':'rain','effects':'footsteps','music':'piano','instruction_001':'Keep all sounds soft.'}
  s=Fake([obj(out)]);r=generate(s,d)
  self.assertEqual(r['calls'],1);self.assertIn('All soundscape elements: Keep all sounds soft.',r['overall_soundscape']);self.assertIn('All audio, including music: Keep all sounds soft.',r['non_diegetic_music']);self.assertNotIn('안녕',s.requests[0])
 def test_a02_a07_scopes(self):
  for target in ('voice','ambience','effects','music'):
   d={'fields':{'voice':field('말'),'ambience':field('비'),'effects':field('발'),'music':field('곡')},'instructions':[ins('작게',target)]}
   values={'voice':'voice','ambience':'rain','effects':'steps','music':'music','instruction_001':'Quietly.'}
   r=generate(Fake([obj(values)]),d)
   self.assertEqual('Quietly.' in r['non_diegetic_music'],target=='music')
   self.assertEqual('Quietly.' in r['overall_soundscape'],target!='music')
  d={'fields':{'ambience':field('비'),'effects':field('발'),'music':field('곡')},'instructions':[ins('작게','ambience','effects'),ins('웅장하게','music')]}
  r=generate(Fake([obj({'ambience':'rain','effects':'footsteps','music':'music','instruction_001':'Quietly.','instruction_002':'Grandly.'})]),d)
  self.assertIn('Quietly.',r['overall_soundscape']);self.assertNotIn('Grandly.',r['overall_soundscape']);self.assertIn('Grandly.',r['non_diegetic_music']);self.assertNotIn('Quietly.',r['non_diegetic_music'])
 def test_a08_a09_dialogue_only(self):
  d={'dialogues':[dialog('안녕하세요.')]};s=Fake([]);r=generate(s,d);self.assertEqual(r['calls'],0);self.assertEqual(r['overall_soundscape'],'안녕하세요.')
  d['instructions']=[ins('조용하고 천천히','dialogue')];s=Fake([obj({'instruction_001':'Speak quietly and slowly.'})]);r=generate(s,d)
  self.assertEqual(r['calls'],1);self.assertIn('안녕하세요.',r['overall_soundscape']);self.assertIn('Speak quietly and slowly.',r['overall_soundscape']);self.assertNotIn('안녕하세요.',s.requests[0])
 def test_a10_a12_speakers(self):
  speakers=[{'id':'S01','name':'여성','voice_description':'부드러운 목소리'},{'id':'S02','name':'남성','voice_description':'낮은 목소리'}]
  d={'speakers':speakers,'dialogues':[dialog('안녕','S01'),dialog('Hello','S02'),dialog('안녕','S01'),dialog('こんにちは')], 'instructions':[ins('속삭이듯','speaker:S01')]}
  out={'speaker_name_S01':'Woman','speaker_voice_S01':'soft voice','speaker_name_S02':'Man','speaker_voice_S02':'deep voice','instruction_001':'Whisper.'};s=Fake([obj(out)]);r=generate(s,d)
  text=r['overall_soundscape'];self.assertTrue(text.index('S01 (Woman): 안녕')<text.index('S02 (Man): Hello')<text.rindex('S01 (Woman): 안녕')<text.index('こんにちは'));self.assertIn('Instruction for S01 (Woman): Whisper.',text);self.assertNotIn('こんにちは',s.requests[0])
 def test_a13_a15_invalid_scope_and_inactive(self):
  d={'fields':{'ambience':field('비',False),'music':field('곡')},'instructions':[ins('멀리','ambience')]}
  with self.assertRaises(AudioError) as e:generate(Fake([]),d)
  self.assertEqual(e.exception.code,'A3107')
  d['instructions']=[];r=generate(Fake([obj({'music':'music'})]),d);self.assertEqual(r['inactive']['ambience'],'비');self.assertEqual(r['overall_soundscape'],'N/A')
  for target in ('unspecified','speaker:S77'):
   d['instructions']=[ins('지시',target)]
   with self.assertRaises(AudioError):generate(Fake([]),d)
 def test_a17_a18_off_and_plain(self):
  self.assertEqual(generate(Fake([]),{})['overall_soundscape'],'N/A')
  with self.assertRaises(AudioError):generate(Fake([]),{'enabled':True,'fields':{'voice':field('보존',False)}})
  original={'enabled':False,'fields':{'voice':field('보존')},'dialogues':[dialog('대사')]}
  result=generate(Fake([]),original);self.assertEqual(result['calls'],0);self.assertEqual(result['preserved_input'],original)
  self.assertEqual(generate(Fake([obj({'effects':'bat swinging'})]),{'fields':{'effects':field('배트 소리')}})['overall_soundscape'],'Effects: bat swinging')
 def test_missing_untranslated_retry_partial(self):
  duplicate='{"music":"piano","music":"other"}'
  duplicate_result=generate(Fake([duplicate,obj({'music':'piano'})]),{'fields':{'music':field('피아노')}})
  self.assertEqual(duplicate_result['first_failure'],'A3102')
  d={'fields':{'ambience':field('비'),'music':field('피아노')}}
  s=Fake([obj({'ambience':'rain','music':'N/A'}),obj({'music':'piano'})]);r=generate(s,d)
  self.assertEqual(r['items']['ambience'],'rain');self.assertNotIn('ambience',s.requests[1]);self.assertEqual(r['first_failure'],'A3103')
  bad=unicodedata.normalize('NFD','피아노');s=Fake([obj({'music':bad}),obj({'music':bad})])
  with self.assertRaises(AudioError) as e:generate(s,{'fields':{'music':field('피아노')}})
  self.assertEqual(e.exception.code,'A3109');self.assertEqual(e.exception.first,'A3104')
 def test_a14_ambiguous_scope_and_a15_missing_instruction(self):
  with self.assertRaises(AudioError):generate(Fake([]),{'fields':{'music':field('곡')},'instructions':[ins('분위기에 맞게')]})
  d={'fields':{'ambience':field('비'),'music':field('곡')},'instructions':[ins('음악만 작게','ambience')]}
  with self.assertRaises(AudioError) as e:generate(Fake([]),d)
  self.assertEqual(e.exception.code,'A3107')
  d['instructions']=[ins('배경음악은 조용하게','ambience')]
  with self.assertRaises(AudioError) as e:generate(Fake([]),d)
  self.assertEqual(e.exception.code,'A3107')
  d['instructions']=[ins('배경음악은 조용하게','soundscape')]
  d['fields']['voice']=field('말')
  with self.assertRaises(AudioError) as e:generate(Fake([]),d)
  self.assertEqual(e.exception.code,'A3107')
  d['fields'].pop('voice')
  d['instructions']=[ins('음악은 없게','music')]
  with self.assertRaises(AudioError) as e:generate(Fake([]),d)
  self.assertEqual(e.exception.code,'A3106')
  d['instructions']=[ins('음악만 작게','music')]
  s=Fake([obj({'ambience':'rain','music':'piano'}),obj({'instruction_001':'Quietly.'})]);r=generate(s,d)
  self.assertEqual(r['first_failure'],'A3103');self.assertEqual(r['items']['music'],'piano');self.assertNotIn('music',s.requests[1])
 def test_dialogue_and_music_constraints_and_empty_active(self):
  data={'fields':{'music':field('피아노')},'dialogues':[dialog('원문')],'instructions':[ins('대사는 자연스럽게','dialogue'),ins('배경음악은 잔잔하게','music')]}
  r=generate(Fake([obj({'music':'piano','instruction_001':'Speak naturally','instruction_002':'Keep music calm'})]),data)
  self.assertIn('Speak naturally',r['overall_soundscape']);self.assertNotIn('Keep music calm',r['overall_soundscape'])
  self.assertIn('Keep music calm',r['non_diegetic_music']);self.assertNotIn('Speak naturally',r['non_diegetic_music'])
  with self.assertRaises(AudioError):generate(Fake([]),{'fields':{'music':field('')}})
 def test_mixed_scopes_split_and_ambiguous_rejected(self):
  d={'fields':{'ambience':field('빗소리'),'effects':field('발소리'),'music':field('피아노')},'instructions':[ins('환경음과 효과음은 작게, 음악은 웅장하게','ambience','effects','music')]}
  out={'ambience':'rain','effects':'steps','music':'piano','instruction_001':'ambient sound and effects are quiet','instruction_002':'music is grand'}
  s=Fake([obj(out)]);r=generate(s,d)
  self.assertEqual(r['calls'],1);self.assertEqual([x['source_index'] for x in r['instruction_ledger']],[1,1]);self.assertEqual([x['clause_index'] for x in r['instruction_ledger']],[1,2]);self.assertIn('quiet',r['overall_soundscape']);self.assertNotIn('grand',r['overall_soundscape']);self.assertIn('grand',r['non_diegetic_music']);self.assertNotIn('quiet',r['non_diegetic_music'])
  split={'fields':{'music':field('피아노')},'dialogues':[dialog('안녕')],'instructions':[ins('대사는 자연스럽게 말하고 배경음악은 잔잔하게 유지','dialogue','music')]}
  values={'music':'piano','instruction_001':'Speak naturally','instruction_002':'Keep music calm'}
  r=generate(Fake([obj(values)]),split);self.assertIn('Speak naturally',r['overall_soundscape']);self.assertIn('Keep music calm',r['non_diegetic_music'])
  d['instructions']=[ins('음향과 음악을 적절하게','ambience','music')]
  with self.assertRaises(AudioError):generate(Fake([]),d)
 def test_disabled_dialogue_and_instruction_preserved(self):
  d={'dialogues':[dialog('기존 대사','S99',False)],'fields':{'music':field('피아노')},'instructions':[{'text':'기존 지시','targets':['dialogue'],'enabled':False}]}
  r=generate(Fake([obj({'music':'piano'})]),d)
  self.assertEqual(r['inactive_dialogues'][0]['text'],'기존 대사');self.assertEqual(r['inactive_instructions'][0]['text'],'기존 지시')
 def test_disabled_speaker_voice_is_retained_and_not_sent(self):
  data={'speakers':[{'id':'S01','name':'','voice_description':'보존된 목소리','voice_enabled':False}],'dialogues':[dialog('안녕','S01')]}
  s=Fake([]);r=generate(s,data)
  self.assertEqual(r['calls'],0);self.assertEqual(r['speakers'][0]['voice_description'],'보존된 목소리')
  data['speakers'][0]['voice_enabled']=True;data['speakers'][0]['voice_description']=''
  with self.assertRaises(AudioError):generate(Fake([]),data)
 def test_request_diagnostics_do_not_expose_text(self):
  events=[];data={'fields':{'music':field('비밀 입력')}}
  result=generate(Fake([obj({'music':'piano'})]),data,request_id='abc123',log_event=events.append)
  self.assertEqual([e['stage'] for e in events],['audio_start','input','inference','audio_complete'])
  self.assertTrue(all(e['request_id']=='abc123' for e in events));self.assertNotIn('비밀 입력',repr(events))
 def test_truncated_response_and_retry_failure(self):
  class Truncated:
   def __init__(self,second):self.calls=0;self.second=second
   def chat(self,*a,**k):
    self.calls+=1
    return {'text':obj({'music':'piano'}),'finish_reason':('length' if self.calls==1 or self.second else 'stop')}
  ok=Truncated(False);r=generate(ok,{'fields':{'music':field('피아노')}})
  self.assertEqual(ok.calls,2);self.assertEqual(r['first_failure'],'A3102')
  bad=Truncated(True)
  with self.assertRaises(AudioError) as e:generate(bad,{'fields':{'music':field('피아노')}})
  self.assertEqual(e.exception.code,'A3109');self.assertEqual(e.exception.first,'A3102');self.assertEqual(bad.calls,2)
 def test_unknown_speaker(self):
  with self.assertRaises(AudioError) as e:generate(Fake([]),{'dialogues':[dialog('hello','S01')]})
  self.assertEqual(e.exception.code,'A3105')
if __name__=='__main__':unittest.main()

