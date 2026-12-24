import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtCore,QtGui,QtTest,QtWidgets
from babel_gui import MainWindow
from theme_manager import palette
class Server:
 process=None
 def __init__(self):self.starts=0;self.closes=0
 def close(self):self.closes+=1
 def start(self):self.starts+=1
class Phase1(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd());self.patches=[patch('babel_gui.data_root',return_value=Path(self.tmp.name)),patch('app_data.data_root',return_value=Path(self.tmp.name)),patch('prompt_library_ui.data_root',return_value=Path(self.tmp.name))]
  for x in self.patches:x.start()
  self.server=Server();self.w=MainWindow(server=self.server);self.w.resize(1200,800);self.w.show();self.w.navigate('settings');self.app.processEvents()
 def tearDown(self):
  self.w.cleaned=True;self.w.close();self.app.processEvents()
  for x in self.patches:x.stop()
  self.tmp.cleanup()
 def test_theme_preserves_state_and_dialog_style(self):
  w=self.w;w.source.setPlainText('원문 보존');w.output.setPlainText('result');w.theme_combo.setCurrentText('Jade');w.appearance_mode.setCurrentIndex(w.appearance_mode.findData('dark'));w.gradient_check.setChecked(True);self.app.processEvents()
  self.assertEqual(w.source.toPlainText(),'원문 보존');self.assertEqual(w.output.toPlainText(),'result');self.assertEqual((self.server.starts,self.server.closes),(0,0))
  box=QtWidgets.QMessageBox(w);box.setText('한글 English');box.show();self.app.processEvents();self.assertEqual(box.palette().color(QtGui.QPalette.ColorRole.Window).name(),palette('Jade','dark')[2].lower());box.close()
  with patch.object(w,'setStyleSheet',wraps=w.setStyleSheet) as apply:w._apply_theme('Jade');apply.assert_not_called()
 def test_settings_header_and_checkbox_group(self):
  w=self.w;title=next(x for x in w.settings_scroll.findChildren(QtWidgets.QLabel) if x.text()=='엔진 및 서버 설정');a=title.mapTo(w.pages.widget(3),QtCore.QPoint());b=w.settings_save.mapTo(w.pages.widget(3),QtCore.QPoint());self.assertLess(abs(a.y()-b.y()),15)
  self.assertTrue(w.settings_scroll.isAncestorOf(w.settings_save));self.assertTrue(all(w.settings_scroll.isAncestorOf(x) for x in (w.auto_copy_check,w.show_profiles_check,w.show_logs_check,w.resource_check,w.diagnostics_check)))
 def test_combo_keyboard_and_flat_arrow(self):
  w=self.w;self.assertIn('QComboBox::drop-down',w.styleSheet());self.assertIn('QComboBox::down-arrow',w.styleSheet());w.appearance_mode.setFocus();before=w.appearance_mode.currentIndex();QtTest.QTest.keyClick(w.appearance_mode,QtCore.Qt.Key.Key_Down);self.app.processEvents();self.assertNotEqual(w.appearance_mode.currentIndex(),before)
if __name__=='__main__':unittest.main()
