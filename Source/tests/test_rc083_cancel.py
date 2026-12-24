import tempfile,time,threading,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from babel_gui import MainWindow
class Process:
 def __init__(self):self.ended=threading.Event()
 def poll(self):return 0 if self.ended.is_set() else None
 def terminate(self):self.ended.set()
class Server:
 def __init__(self):self.process=Process();self.verified_model=None
 def close(self):pass
class Cancellation(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def wait(self,w):
  end=time.monotonic()+5
  while w.busy and time.monotonic()<end:self.app.processEvents();time.sleep(.01)
  self.app.processEvents();self.assertFalse(w.busy)
 def test_cancel_and_late_result(self):
  with tempfile.TemporaryDirectory() as d,patch('babel_gui.data_root',return_value=Path(d)),patch('app_data.data_root',return_value=Path(d)):
   server=Server();w=MainWindow(server=server);w.started=True;w.output.setPlainText('이전 결과');w.display_kind='normal';w.library.pending={'old':1}
   def work():
    server.process.ended.wait(2);return {'prompt':'늦은 결과'}
   self.assertTrue(w._run('normal',work));self.assertFalse(w.generate_btn.isEnabled());self.assertTrue(w.cancel_generation_btn.isEnabled());w.cancel_generation_btn.click();self.assertFalse(w.cancel_generation_btn.isEnabled());self.wait(w)
   self.assertTrue(server.process.ended.is_set());self.assertEqual(w.output.toPlainText(),'이전 결과');self.assertIsNone(w.library.pending);self.assertEqual(w._generation_state,'idle');self.assertEqual(w._recent,[])
   server.process=Process();w.started=True;w.library.pending=None
   self.assertTrue(w._run('normal',lambda:{'prompt':'새 결과'}));self.wait(w);self.assertEqual(w.output.toPlainText(),'새 결과');w.cleaned=True;w.close()
if __name__=='__main__':unittest.main()
