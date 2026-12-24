import unittest
from pathlib import Path
from babel_phase2.engine import normalize_edit_references,generate
class Fake:
 def chat(self,*a,**k):return {'text':'Use Image 1 and < IMAGE 2 >. Keep image3.jpg and /a/image 4.png.', 'finish_reason':'stop'}
class Normalize(unittest.TestCase):
 def test_variants_and_idempotence(self):
  for v in ['image1','Image1','image 1','Image 1','< IMAGE 1 >','<image1>']:
   self.assertEqual(normalize_edit_references(v),'<image1>')
  text='Image 1, < IMAGE 2 >. image3.png /tmp/image 4.png file_image5 <<image6>>';expected='<image1>, <image2>. image3.png /tmp/image 4.png file_image5 <<image6>>';self.assertEqual(normalize_edit_references(text),expected);self.assertEqual(normalize_edit_references(expected),expected)
 def test_only_edit(self):
  root=Path(__file__).resolve().parents[1];s=Fake();edit=generate(s,root/'generators','qwen_image','내용',options={'qwen_mode':'edit'});self.assertEqual(edit['prompt'],'Use <image1> and <image2>. Keep image3.jpg and /a/image 4.png.');self.assertIn('Image 1',edit['raw_qwen_output']);other=generate(s,root/'generators','qwen_image','내용',options={'qwen_mode':'generation'});self.assertIn('Image 1',other['prompt'])
if __name__=='__main__':unittest.main()
