import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from babel_gui import MainWindow
class Server:
 process=None
 def close(self):pass
class Phase6(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd());self.patch=patch('babel_gui.data_root',return_value=Path(self.tmp.name));self.patch.start();self.w=MainWindow(server=Server());self.w.show();self.app.processEvents()
 def tearDown(self):self.w.resource_monitor.stop();self.w.cleaned=True;self.w.close();self.app.processEvents();self.patch.stop();self.tmp.cleanup()
 def test_monitor_position_and_visibility_restore(self):
  w=self.w;w.resource_check.setChecked(True);w.resource_position.setCurrentIndex(w.resource_position.findData('bottom'));self.assertEqual(w.outer_layout.indexOf(w.resource_status),w.outer_layout.count()-1);self.assertFalse(w.resource_status.isHidden())
  w.resource_monitor.stop();w.cleaned=True;w.close();self.w=MainWindow(server=Server());self.assertTrue(self.w.resource_check.isChecked());self.assertEqual(self.w.resource_position.currentData(),'bottom');self.assertEqual(self.w.outer_layout.indexOf(self.w.resource_status),self.w.outer_layout.count()-1);self.w.resource_check.setChecked(False);self.assertTrue(self.w.resource_status.isHidden())
if __name__=='__main__':unittest.main()
