import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from babel_phase2.engine import generate, load_profile, InputError, ProfileError, ValidationError, PREFIX
from babel_phase2.server import LlamaServer, ServerError

ROOT=Path(__file__).resolve().parents[2]/'generators'
class Fake:
    def __init__(self,text='A red bicycle.'): self.text=text;self.calls=[]
    def chat(self,system,user,**kwargs):
        self.calls.append((system,user)); return {'text':self.text,'finish_reason':'stop','total_seconds':0.01}

class EngineTests(unittest.TestCase):
    def test_all_profiles_independent(self):
        files=list(ROOT.rglob('profile.json')); self.assertGreaterEqual(len(files),16); self.assertTrue((ROOT/'qwen_image'/'profile.json').is_file())
        for f in files:
            p=json.loads(f.read_text(encoding='utf-8-sig')); parent=f.parent
            variant=p['profile_id'] if parent.parent.name=='variants' else None
            x=load_profile(ROOT,p['generator_id'],variant)
            self.assertEqual(x['profile']['profile_id'],p['profile_id']); self.assertFalse(p['profile_inheritance'])
    def test_missing_id_and_files(self):
        with self.assertRaises(ProfileError): load_profile(ROOT,'../../bad')
        with self.assertRaises(ProfileError): load_profile(ROOT,'unknown')
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ProfileError): load_profile(tmp,'sdxl')
    def test_blank(self):
        with self.assertRaises(InputError): generate(Fake(),ROOT,'sdxl','   ')
    def test_negative_blocked_and_separate(self):
        with self.assertRaises(InputError): generate(Fake(),ROOT,'z_image','차',options={'negative_ko':'흐림'})
        server=Fake('test'); r=generate(server,ROOT,'sdxl','차',options={'negative_ko':'흐림'})
        self.assertEqual(len(server.calls),2); self.assertEqual(r['negative'],'test'); self.assertIn('NEGATIVE ONLY',server.calls[1][0])
    def test_tags(self):
        t=['Aa_Bb','tag-X:0.7']; r=generate(Fake(),ROOT,'sdxl','차',options={'tags_enabled':True,'tags':t,'lora_loader':[{'name':'demo','strength':0.7}]})
        self.assertTrue(r['prompt'].endswith(', Aa_Bb, tag-X:0.7')); self.assertEqual(r['user_tags'],t);self.assertEqual(r['lora_loader'][0]['name'],'demo')
        with self.assertRaises(InputError): generate(Fake(),ROOT,'sdxl','차',options={'tags':t})
        self.assertEqual(json.loads(json.dumps(r,ensure_ascii=False))['user_tags'],t)
    def test_request_isolation(self):
        f=Fake();a=generate(f,ROOT,'pony','여우');b=generate(f,ROOT,'flux','자전거')
        self.assertTrue(a['prompt'].startswith(PREFIX)); self.assertNotIn('여우',f.calls[1][1]);self.assertNotIn(PREFIX,f.calls[1][0]);self.assertNotIn('negative',b)
    def test_invalid_h3_and_missing_duration(self):
        with self.assertRaises(InputError): generate(Fake(),ROOT,'minimax_h3','꽃',options={'mode':'L2VA','references':[{}]})
        with self.assertRaises(InputError): generate(Fake(),ROOT,'minimax_h3','꽃',options={'mode':'I2VA','references':[{'label':'<Video 1>','role':'first frame'}]})
        with self.assertRaises(InputError): generate(Fake(),ROOT,'minimax_h3','꽃',options={'mode':'I2VA','references':[{'label':'<Picture 1>','role':'last frame'}]})
        with self.assertRaises(InputError): generate(Fake(),ROOT,'minimax_h3','꽃',options={'timeline_enabled':True,'shots':[{'shot_id':1,'start_seconds':2,'end_seconds':1}]})
        with self.assertRaises(ValidationError): generate(Fake(),ROOT,'minimax_h3','꽃')
    def test_invalid_model_reply(self):
        with self.assertRaises(ValidationError): generate(Fake('```bad```'),ROOT,'sdxl','자전거')

class ServerTests(unittest.TestCase):
    def test_missing_gguf(self):
        with self.assertRaises(ServerError): LlamaServer(__file__,'not-present.gguf').start()
    def test_failed_executable(self):
        with tempfile.TemporaryDirectory() as t:
            dummy=Path(t)/'model.gguf';dummy.touch()
            with self.assertRaises((ServerError,OSError)): LlamaServer(dummy,dummy,startup_timeout=1).start()
    def test_invalid_json_and_connection_loss(self):
        s=LlamaServer(__file__,__file__);s.url='http://127.0.0.1:1';s.process=mock.Mock();s.process.poll.return_value=None
        with mock.patch('urllib.request.urlopen',side_effect=TimeoutError('fake timeout')):
            with self.assertRaises(ServerError): s.chat('s','u',timeout=.01)
        with mock.patch('urllib.request.urlopen',side_effect=ConnectionResetError('server died')):
            with self.assertRaises(ServerError): s.chat('s','u',timeout=.01)
        fake=mock.MagicMock();fake.__enter__.return_value=iter([b'data: not-json\n'])
        with mock.patch.object(s,'_verify_model'), mock.patch.object(s,'_token_budget',return_value=(256,None)), mock.patch('urllib.request.urlopen',return_value=fake):
            with self.assertRaises(ServerError): s.chat('s','u',timeout=.01)
        fake=mock.MagicMock();fake.__enter__.return_value=iter([b'data: {"choices":[{"delta":{"content":"partial"}}]}\n'])
        with mock.patch.object(s,'_verify_model'), mock.patch.object(s,'_token_budget',return_value=(256,None)), mock.patch('urllib.request.urlopen',return_value=fake):
            with self.assertRaisesRegex(ServerError,'incomplete'): s.chat('s','u',timeout=.01)
    def test_dead_server(self):
        s=LlamaServer(__file__,__file__);s.process=mock.Mock();s.process.poll.return_value=1
        with self.assertRaises(ServerError): s.chat('s','u')

if __name__=='__main__': unittest.main(verbosity=2)


