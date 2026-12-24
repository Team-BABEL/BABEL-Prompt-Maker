import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets, QtCore, QtTest
from babel_gui import MainWindow
class Features(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def test_timer_and_settings(self):
  with tempfile.TemporaryDirectory() as d, patch('babel_gui.data_root',return_value=Path(d)),patch('app_data.data_root',return_value=Path(d)):
   w=MainWindow();w.completion_seconds.setValue(1);w._set_generation_state('success');QtTest.QTest.qWait(1100);self.assertEqual(w._generation_state,'idle')
   w._set_generation_state('success');w._set_generation_state('running');QtTest.QTest.qWait(1100);self.assertEqual(w._generation_state,'running')
   self.assertTrue(w.library.settings.isHidden());w.library_settings_check.setChecked(True);self.assertFalse(w.library.settings.isHidden());w.cleaned=True;w.close()
   w=MainWindow();self.assertTrue(w.library_settings_check.isChecked());self.assertEqual(w.completion_seconds.value(),1);w.cleaned=True;w.close()
 def test_visible_selection_is_cleared_on_filter(self):
  with tempfile.TemporaryDirectory() as d, patch('babel_gui.data_root',return_value=Path(d)),patch('app_data.data_root',return_value=Path(d)):
   w=MainWindow(); lib=w.library
   rows=[{'id':str(i),'title':name,'generator':'flux','workflow':'normal','updated_at':'2026-01-01T00:00:00Z'} for i,name in enumerate(('alpha','beta'))]
   lib.store.list=lambda text,model,kind:[r for r in rows if text in r['title']]
   lib.refresh();lib.select_all.setChecked(True);self.assertEqual(sum(lib.items.item(i).checkState()==QtCore.Qt.CheckState.Checked for i in range(lib.items.count())),2)
   lib.search.setText('alpha');self.assertEqual(lib.items.count(),1);self.assertEqual(lib.items.item(0).checkState(),QtCore.Qt.CheckState.Unchecked);self.assertFalse(lib.select_all.isChecked());w.cleaned=True;w.close()
if __name__=='__main__':unittest.main()
