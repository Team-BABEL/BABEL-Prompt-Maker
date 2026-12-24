import unittest
from video_inputs import prepare_video
from babel_phase2.engine import InputError
class Tests(unittest.TestCase):
 def test_t2va_timeline(self):
  x=prepare_video('T2VA',4,{'instructions':'여자'},timeline_text='0~2초: 문이 열린다.\n2~4초: 사람이 들어온다.');self.assertEqual(len(x['timeline']),2);self.assertEqual(x['audio'],{})
 def test_i2va_without_image_and_audio(self):
  x=prepare_video('I2VA',3,{'instructions':'걷는다'},audio_enabled=True,audio={'music':'피아노'});self.assertEqual(x['audio']['music'],'피아노')
 def test_reject_invalid(self):
  for args in [('invalid',4,{}),('T2VA',0,{},None),('T2VA',2,{'instructions':'x'},None,'0~3초: 이동')]:
   with self.assertRaises(InputError):prepare_video(*args)
