import tempfile,unittest,io,contextlib
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from babel_gui import MainWindow
class Server:
 process=None
 def close(self):pass
class Phase2(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd());self.patch=patch('babel_gui.data_root',return_value=Path(self.tmp.name));self.patch.start();self.w=MainWindow(server=Server());self.w.show();self.app.processEvents()
 def tearDown(self):self.w.cleaned=True;self.w.close();self.app.processEvents();self.patch.stop();self.tmp.cleanup()
 def test_default_hide_and_restore_visibility(self):
  w=self.w;self.assertTrue(w.nav_buttons['profiles'].isHidden());self.assertTrue(w.nav_buttons['logs'].isHidden());self.assertGreater(w.profiles_list.count(),0)
  from session_log import log
  capture=io.StringIO()
  with contextlib.redirect_stdout(capture):log('INFO','TEST','hidden-menu-log')
  self.assertIn('hidden-menu-log',capture.getvalue())
  w.show_profiles_check.setChecked(True);w.show_logs_check.setChecked(True);self.assertFalse(w.nav_buttons['profiles'].isHidden());self.assertFalse(w.nav_buttons['logs'].isHidden())
  w.cleaned=True;w.close();self.w=MainWindow(server=Server());self.assertTrue(self.w.show_profiles_check.isChecked());self.assertTrue(self.w.show_logs_check.isChecked())
  self.w.navigate('logs');self.w.show_logs_check.setChecked(False);self.assertEqual(self.w.pages.currentIndex(),0)
 def test_advanced_values_preserved_closed(self):
  w=self.w;self.assertFalse(w.options_disclosure.toggle.isChecked());w.navigate('video');c=w.beta2_video.state['T2VA'];c['audio_enabled'].setChecked(True);advanced=c['audio_advanced'];self.assertFalse(advanced.toggle.isChecked())
  advanced.toggle.setChecked(True);w.beta2_video._audio_add_row(c['audio_table_speakers'],['S01','가','낮은 목소리',True]);advanced.toggle.setChecked(False)
  data=w.beta2_video.audio_v2('T2VA');self.assertEqual(data['speakers'][0]['id'],'S01');self.assertEqual(data['speakers'][0]['voice_description'],'낮은 목소리')
if __name__=='__main__':unittest.main()
