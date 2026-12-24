import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from babel_gui import MainWindow
class Navigation(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def test_positions_and_restore(self):
  with tempfile.TemporaryDirectory() as d,patch('babel_gui.data_root',return_value=Path(d)),patch('app_data.data_root',return_value=Path(d)):
   w=MainWindow();w.source.setPlainText('작성 중');w.navigate('settings');page=w.pages.currentIndex()
   for pos in ('right','top','left','top'):
    w.nav_position.setCurrentIndex(w.nav_position.findData(pos));self.assertEqual(w.pages.currentIndex(),page);self.assertEqual(w.source.toPlainText(),'작성 중')
    self.assertEqual(w.sidebar.parentWidget(), w.centralWidget() if pos=='top' else w.main_layout)
   w.cleaned=True;w.close();w=MainWindow();self.assertEqual(w.nav_position.currentData(),'top');w.cleaned=True;w.close()
if __name__=='__main__':unittest.main()
