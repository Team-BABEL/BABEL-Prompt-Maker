import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from memory_preflight import assess,message,MIB
from unittest.mock import patch

class Preflight(unittest.TestCase):
 def test_availability_warning_block_failure_and_recovery(self):
  with tempfile.TemporaryDirectory() as folder:
   model=Path(folder)/'테스트 model!.gguf';model.write_bytes(b'GGUF')
   measure=lambda available:lambda:{'total':2*1024*MIB,'used':2*1024*MIB-available}
   ok=assess(model,8192,measure(1024*MIB));self.assertEqual(ok['status'],'ok')
   warn=assess(model,8192,measure(400*MIB));self.assertEqual(warn['status'],'warn');self.assertIn(model.name,message(warn));self.assertIn('400 MiB',message(warn))
   self.assertEqual(assess(model,4096,measure(100*MIB))['status'],'block')
   with self.assertRaisesRegex(RuntimeError,'가용 RAM'):assess(model,4096,lambda:None)
   self.assertEqual(assess(model,4096,measure(1024*MIB))['status'],'ok')
   self.assertGreater(assess(model,16384,measure(1024*MIB))['estimated_bytes'],ok['estimated_bytes'])

 def test_gui_guard_blocks_then_allows_retry(self):
  from PySide6 import QtWidgets,QtTest
  from babel_gui import MainWindow
  from server_slot import ServerSlot
  app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
  class Fake:
   process=None;context=4096
   def close(self):pass
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);model=root/'모델 space!.gguf';model.write_bytes(b'GGUF')
   with patch('babel_gui.data_root',return_value=root),patch('app_data.data_root',return_value=root),patch('prompt_library_ui.data_root',return_value=root):
    w=MainWindow(server=Fake());slot=object.__new__(ServerSlot);slot._server=Fake();w.server=slot;w.config['model_path']=str(model);calls=[]
    try:
     blocked={'status':'block','model':model.name,'estimated_bytes':1024*MIB,'available_bytes':100*MIB,'context':4096}
     with patch('memory_preflight.assess',return_value=blocked):self.assertFalse(w._run('server_start',lambda:calls.append('started')))
     self.assertEqual(calls,[]);self.assertFalse(w.busy);self.assertIn('차단',w.info.text())
     allowed=dict(blocked,status='ok',available_bytes=2048*MIB)
     with patch('memory_preflight.assess',return_value=allowed):
      self.assertTrue(w._run('server_start',lambda:calls.append('started')))
      for _ in range(40):
       app.processEvents()
       if not w.busy:break
       QtTest.QTest.qWait(10)
     self.assertEqual(calls,['started']);self.assertFalse(w.busy)
     warned=dict(blocked,status='warn',available_bytes=500*MIB)
     with patch('memory_preflight.assess',return_value=warned):
      self.assertTrue(w._run('server_start',lambda:calls.append('warned')))
      for _ in range(40):
       app.processEvents()
       if not w.busy:break
       QtTest.QTest.qWait(10)
     self.assertIn('메모리 경고',w.notice_text.text());self.assertIn(model.name,w.notice_text.text());self.assertEqual(calls,['started','warned'])
    finally:w.resource_monitor.shutdown();w.cleaned=True;w.close();app.processEvents()
if __name__=='__main__':unittest.main()
