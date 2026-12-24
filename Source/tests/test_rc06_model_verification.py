import io,json,unittest
from pathlib import Path
from unittest.mock import patch
from babel_phase2.server import LlamaServer,ServerError
class ModelVerification(unittest.TestCase):
 def test_match_mismatch_and_missing_metadata(self):
  selected=str(Path.cwd()/'expected.gguf');server=LlamaServer(__file__,selected);server.url='http://127.0.0.1:1'
  for actual,should_pass in ((selected,True),(str(Path.cwd()/'different.gguf'),False),(None,False)):
   body=json.dumps({'model_path':actual}).encode();stream=io.BytesIO(body)
   with self.subTest(actual=actual),patch('urllib.request.urlopen',return_value=stream):
    if should_pass:self.assertEqual(server._verify_model(),Path(selected))
    else:
     with self.assertRaises(ServerError):server._verify_model()
     self.assertIsNone(server.verified_model)
if __name__=='__main__':unittest.main()
