import tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from babel_gui import MainWindow
class Process:
 def poll(self):return None
class Server:
 process=None;verified_model=None
 def __init__(self):self.model='';self.fail=False;self.fail_reconfigure=False;self.start_calls=0
 def reconfigure(self,config):
  if self.fail_reconfigure:raise RuntimeError('mock reconfigure failure')
  self.model=config['model_path']
 def start(self):
  self.start_calls+=1;time.sleep(.05)
  if self.fail:raise RuntimeError('mock server failure')
  self.process=Process();self.verified_model=self.model
 def close(self):self.process=None;self.verified_model=None
class Phase4(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd());self.path=Path(self.tmp.name);self.patches=[patch('babel_gui.data_root',return_value=self.path),patch('app_data.data_root',return_value=self.path)]
  for p in self.patches:p.start()
  self.model=self.path/'model.gguf';self.model.write_bytes(b'GGUF');self.server=Server();self.w=MainWindow(server=self.server);self.w.config['output_dir']=str(self.path);self.w.show();self.app.processEvents()
 def tearDown(self):
  self.w.cleaned=True;self.w.close();self.app.processEvents()
  for p in self.patches:p.stop()
  self.tmp.cleanup()
 def finish(self):
  end=time.monotonic()+5
  while self.w.busy and time.monotonic()<end:self.app.processEvents();time.sleep(.01)
  self.app.processEvents();self.assertFalse(self.w.busy)
 def select_model(self,path):
  self.assertTrue(self.w._change_model_folder(str(path.parent)));index=self.w.model_selector.findData(str(path));self.assertGreater(index,0);self.w.model_selector.setCurrentIndex(index)
 def test_model_selection_and_server_transitions(self):
  w=self.w;w.navigate('settings');self.select_model(self.model);w.save_settings_ui();self.assertEqual(w.config['model_path'],str(self.model));self.assertGreater(w.model_selector.count(),1)
  w.toggle_server();self.assertTrue(w.busy);self.assertFalse(w.start_server_btn.isEnabled());self.assertIn('STARTING',w.start_server_btn.text());self.finish();self.assertTrue(w.started);self.assertIn('ONLINE',w.start_server_btn.text());self.assertEqual(str(w.server.verified_model),str(self.model))
  other=self.path/'other.gguf';other.write_bytes(b'GGUF');w.save_settings_ui();self.assertEqual(w.config['model_path'],str(self.model));w.toggle_server();self.finish();self.assertFalse(w.started);self.assertIn('OFFLINE',w.start_server_btn.text())
  w.cleaned=True;w.close();self.w=MainWindow(server=Server());self.assertEqual(self.w.config['model_path'],str(self.model));self.assertGreater(self.w.model_selector.findData(str(self.model)),0)
 def test_failed_reconfigure_does_not_persist_model(self):
  w=self.w;w.navigate('settings');self.select_model(self.model);w.save_settings_ui();settings=self.path/'settings'/'settings.json';before=settings.read_bytes()
  other=self.path/'other.gguf';other.write_bytes(b'GGUF');self.server.fail_reconfigure=True;self.select_model(other)
  self.assertEqual(settings.read_bytes(),before);self.assertEqual(w.config['model_path'],str(self.model));self.assertEqual(self.server.model,str(self.model));self.assertIn('모델 선택 오류',w.settings_msg.text())
 def test_running_mismatched_model_blocked(self):
  w=self.w;w.navigate('settings');self.select_model(self.model);w.save_settings_ui();self.server.model=str(self.path/'different.gguf');self.server.process=Process();w.started=True
  with self.assertRaisesRegex(RuntimeError,'모델'):
   w._ensure_server()
 def test_start_failure_not_applied(self):
  w=self.w;w.navigate('settings');self.select_model(self.model);w.save_settings_ui();self.server.fail=True;w.toggle_server();self.finish();self.assertEqual(self.server.start_calls,1);self.assertIn('mock server failure',w.info.text());self.assertFalse(w.started);self.assertIn('OFFLINE',w.start_server_btn.text());self.assertIsNone(self.server.verified_model)
if __name__=='__main__':unittest.main()
