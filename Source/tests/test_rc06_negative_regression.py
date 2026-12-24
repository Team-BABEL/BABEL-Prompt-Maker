import json,unittest
from pathlib import Path
from beta2_generation import negative_available,generate_negative
from babel_phase2.engine import InputError
ROOT=Path(__file__).resolve().parents[1]/'generators'
class Fake:
 def chat(self,*args,**kwargs):return {'text':json.dumps({'negative':'no text, no apple'}),'finish_reason':'stop'}
class NegativeRegression(unittest.TestCase):
 def test_flux_true_cfg_gate(self):
  self.assertFalse(negative_available(ROOT,'flux','flux_1_dev_diffusers',{'true_cfg_scale':1.0}));self.assertTrue(negative_available(ROOT,'flux','flux_1_dev_diffusers',{'true_cfg_scale':1.5}));self.assertFalse(negative_available(ROOT,'minimax_h3',None))
 def test_positive_conflict_removed(self):
  result=generate_negative(Fake(),ROOT,'sdxl',None,'글자 없는 사과','An apple, no text.');self.assertEqual(result['negative'],'text');self.assertEqual(result['discarded_conflicts'],['apple'])
 def test_unsupported_negative_rejected(self):
  with self.assertRaises(InputError):generate_negative(Fake(),ROOT,'minimax_h3',None,'사람','A person.')
if __name__=='__main__':unittest.main()
