import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from babel_gui import MainWindow
from theme_manager import PALETTES,palette,stylesheet
class Server:
 process=None
 def close(self):pass
class Phase3(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd());self.patch=patch('babel_gui.data_root',return_value=Path(self.tmp.name));self.patch.start();self.w=MainWindow(server=Server())
 def tearDown(self):self.w.cleaned=True;self.w.close();self.patch.stop();self.tmp.cleanup()
 def test_palettes_modes_gradient_and_restart(self):
  w=self.w;self.assertTrue({'Amethyst','Obsidian','Midnight Blue','Jade','Copper','Rose','Ocean'}<=set(PALETTES))
  for name in PALETTES:
   for mode in ('dark','light'):
    self.assertNotEqual(palette(name,mode)[0],palette(name,mode)[6]);self.assertNotIn('qlineargradient',stylesheet(name,100,mode,False));self.assertIn('qlineargradient',stylesheet(name,100,mode,True))
  w.theme_combo.setCurrentText('Ocean');w.appearance_mode.setCurrentIndex(w.appearance_mode.findData('light'));w.gradient_check.setChecked(True);self.assertIn('qlineargradient',w.styleSheet());self.assertIn('#4C5B6B',w.server_status.text())
  w.cleaned=True;w.close();self.w=MainWindow(server=Server());self.assertEqual(self.w.theme_combo.currentText(),'Ocean');self.assertEqual(self.w.appearance_mode.currentData(),'light');self.assertTrue(self.w.gradient_check.isChecked());self.w.gradient_check.setChecked(False);self.assertNotIn('qlineargradient',self.w.styleSheet())
if __name__=='__main__':unittest.main()
