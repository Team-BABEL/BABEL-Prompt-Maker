import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtCore,QtWidgets
from babel_gui import MainWindow
class Proc:
 def poll(self):return None
class Server:
 def __init__(self):self.process=None;self.model='';self.verified_model=None
 def reconfigure(self,c):self.model=c['model_path']
 def start(self):self.process=Proc();self.verified_model=self.model
 def close(self):self.process=None;self.verified_model=None
class Phase3(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd());p=Path(self.tmp.name);self.path=p;self.patches=[patch('babel_gui.data_root',return_value=p),patch('app_data.data_root',return_value=p),patch('prompt_library_ui.data_root',return_value=p)]
  for x in self.patches:x.start()
  self.server=Server();self.w=MainWindow(server=self.server);self.w.resize(1200,800);self.w.show();self.app.processEvents()
 def tearDown(self):
  self.w.resource_monitor.shutdown();self.w.cleaned=True;self.w.close();self.app.processEvents()
  for x in self.patches:x.stop()
  self.tmp.cleanup()
 def test_model_immediate_save_running_mismatch_and_restore(self):
  w=self.w;first=self.path/'first.gguf';second=self.path/'second.gguf';first.write_bytes(b'GGUF');second.write_bytes(b'GGUF')
  w.model_selector.addItem('first',str(first));w.model_selector.setCurrentIndex(w.model_selector.findData(str(first)));self.assertEqual(w.config['model_path'],str(first));self.assertTrue((self.path/'settings/settings.json').exists());self.assertEqual(self.server.model,str(first))
  self.server.start();w.started=True;w.model_selector.addItem('second',str(second));w.model_selector.setCurrentIndex(w.model_selector.findData(str(second)));self.assertEqual(w.config['model_path'],str(second));self.assertEqual(self.server.model,str(first))
  with self.assertRaisesRegex(RuntimeError,'모델'):w._ensure_server()
  self.server.close();w.started=False;w._ensure_server();self.assertEqual(self.server.model,str(second));self.assertTrue(w.started)
  self.server.close();w.started=False;w.resource_monitor.shutdown();w.cleaned=True;w.close();self.w=MainWindow(server=Server());self.assertEqual(self.w.config['model_path'],str(second))
 def test_invalid_selection_does_not_replace_last_good(self):
  first=self.path/'good.gguf';first.write_bytes(b'GGUF');self.assertTrue(self.w._commit_selected_model(str(first)));before=(self.path/'settings/settings.json').read_bytes();bad=self.path/'bad.gguf';bad.write_bytes(b'bad')
  self.assertFalse(self.w._commit_selected_model(str(bad)));self.assertEqual((self.path/'settings/settings.json').read_bytes(),before);self.assertEqual(self.w.config['model_path'],str(first))
 def test_h3_collapse_preserves_values_and_button_order(self):
  w=self.w;w.navigate('video');self.app.processEvents();video=w.beta2_video;self.assertFalse(video.expand_btn.isChecked());self.assertTrue(video.body.isHidden());c=video.state['T2VA'];c['audio_enabled'].setChecked(True);c['audio_enabled_ambience'].setChecked(True);c['audio_ambience'].setText('빗소리');before=video.values()
  video.expand_btn.setChecked(True);self.assertFalse(video.body.isHidden());video.expand_btn.setChecked(False);self.assertEqual(video.values(),before)
  self.assertLess(w.input_work.indexOf(w.generate_btn),w.input_work.indexOf(w.video_controls));self.assertLess(w.input_work.indexOf(w.video_controls),w.input_work.indexOf(video));self.assertEqual(w.model_row.direction(),QtWidgets.QBoxLayout.Direction.LeftToRight)
  w.resize(760,560);w.scale_combo.setCurrentIndex(w.scale_combo.findData(150));self.app.processEvents();self.assertEqual(w.model_row.direction(),QtWidgets.QBoxLayout.Direction.TopToBottom)
if __name__=='__main__':unittest.main()
