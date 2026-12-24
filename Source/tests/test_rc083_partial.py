import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from babel_gui import MainWindow
class RecentTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def test_remove_selected_only(self):
  with tempfile.TemporaryDirectory() as d, patch('babel_gui.data_root',return_value=Path(d)), patch('app_data.data_root',return_value=Path(d)):
   w=MainWindow();w._add_recent('normal','first');w._add_recent('normal','second');w.recent_combo.setCurrentIndex(1);w._delete_recent()
   self.assertEqual([x['text'] for x in w._recent],['second']);self.assertEqual(w.recent_preview.toPlainText(),'second')
   w._delete_recent();self.assertEqual(w._recent,[]);self.assertFalse(w.recent_delete.isEnabled());w.cleaned=True;w.close()
if __name__=='__main__':unittest.main()
