from pathlib import Path
import unittest
from unittest.mock import patch
from babel_phase2.engine import generate
from babel_phase2.model_adapters import adapter_for_model
R=Path(__file__).resolve().parents[1]
class Fake:
 def __init__(self,family,size=''):self.adapter=type('A',(),{'family':family,'size_label':size})();self.calls=[]
 def chat(self,system,user):
  self.calls.append((system,user));return {'text':'text, blur' if 'NEGATIVE ONLY' in system else 'A scene.', 'finish_reason':'stop'}
class Rules(unittest.TestCase):
 def test_size_policy_and_architecture(self):
  for family,size,should_remove in [('qwen35','9.0B',True),('qwen35','9B',True),('qwen35','4B',False),('qwen3','9B',False),('gemma4','9B',False)]:
   s=Fake(family,size);generate(s,R/'generators','flux','장면');self.assertEqual('For natural light only, write "only natural light".' not in s.calls[0][0],should_remove)
 def test_positive_negative_separation(self):
  s=Fake('qwen35','4B');res=generate(s,R/'generators','sdxl','장면',options={'negative_ko':'글자, 흐림'});self.assertIn('For this positive request',s.calls[0][0]);self.assertNotIn('For this positive request',s.calls[1][0]);self.assertEqual(res['negative'],'text, blur')
 def test_metadata_classification_no_filename(self):
  with patch('babel_phase2.model_adapters.inspect',return_value={'metadata':{'general.architecture':'qwen35','general.size_label':'9.0B'}}):self.assertEqual(adapter_for_model('whatever.gguf').size_label,'9.0B')
if __name__=='__main__':unittest.main()
