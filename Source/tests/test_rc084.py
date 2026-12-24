import tempfile,time,threading,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtCore,QtTest,QtWidgets
from babel_gui import MainWindow
from multi_preset_combo import MultiPresetCombo
class Process:
 def __init__(self):self.dead=threading.Event()
 def poll(self):return 0 if self.dead.is_set() else None
 def terminate(self):self.dead.set()
class Server:
 def __init__(self):self.process=Process();self.verified_model=None
 def close(self):pass
class Test084(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def test_states_and_cancel(self):
  with tempfile.TemporaryDirectory() as d,patch('babel_gui.data_root',return_value=Path(d)),patch('app_data.data_root',return_value=Path(d)),patch('prompt_library_ui.data_root',return_value=Path(d)):
   server=Server();w=MainWindow(server=server);w.show();self.app.processEvents();self.assertEqual(w.generate_btn.text(),'프롬프트 생성');self.assertFalse(w.cancel_generation_btn.isEnabled())
   def task():server.process.dead.wait(2);return {'prompt':'늦은 결과'}
   self.assertTrue(w._run('normal',task));self.assertEqual(w.generate_btn.text(),'서버 연결 중...');self.assertFalse(w.generate_btn.isEnabled());self.assertTrue(w.cancel_generation_btn.isEnabled());self.assertIsNone(w._generation_started)
   w._generation_ready();self.assertTrue(w.generate_btn.text().startswith('생성 중... 00:'));w._generation_started=time.monotonic()-65;w._update_progress();self.assertTrue(w.generate_btn.text().startswith('생성 중... 01:05')); self.assertFalse(w.generate_btn.icon().isNull());self.assertTrue(w._progress_timer.isActive());w.cancel_generation_btn.click();self.assertEqual(w.cancel_generation_btn.text(),'취소 처리 중...');self.assertFalse(w.cancel_generation_btn.isEnabled())
   end=time.monotonic()+5
   while w.busy and time.monotonic()<end:self.app.processEvents();time.sleep(.01)
   self.app.processEvents();self.assertFalse(w.busy);self.assertEqual(w.generate_btn.text(),'프롬프트 생성');self.assertFalse(w.cancel_generation_btn.isEnabled());self.assertFalse(w._progress_timer.isActive());self.assertTrue(w.generate_btn.icon().isNull());w.cleaned=True;w.close()
 def test_cancel_during_connection(self):
  with tempfile.TemporaryDirectory() as d,patch('babel_gui.data_root',return_value=Path(d)),patch('app_data.data_root',return_value=Path(d)),patch('prompt_library_ui.data_root',return_value=Path(d)):
   server=Server();server.process=None;w=MainWindow(server=server)
   def task():
    time.sleep(.15);server.process=Process();server.process.dead.wait(3);return {'prompt':'지연된 결과'}
   self.assertTrue(w._run('normal',task));self.assertEqual(w.generate_btn.text(),'서버 연결 중...');w.cancel_generation_btn.click();end=time.monotonic()+5
   while w.busy and time.monotonic()<end:self.app.processEvents();time.sleep(.01)
   self.app.processEvents();self.assertFalse(w.busy);self.assertTrue(server.process.dead.is_set());self.assertEqual(w.output.toPlainText(),'');self.assertEqual(w.generate_btn.text(),'프롬프트 생성');w.cleaned=True;w.close()
 def test_multiselect_click_and_selection(self):
  c=MultiPresetCombo();c.addItem('미적용','none');c.addItem('하나','one');c.resize(260,40);c.show();self.app.processEvents()
  QtTest.QTest.mouseClick(c.lineEdit(),QtCore.Qt.MouseButton.LeftButton);self.app.processEvents();self.assertTrue(c.view().isVisible());c.hidePopup();QtTest.QTest.mouseClick(c,QtCore.Qt.MouseButton.LeftButton,pos=QtCore.QPoint(c.width()-35,c.height()//2));self.app.processEvents();self.assertTrue(c.view().isVisible());c.hidePopup();c.set_selected_ids(['one']);self.assertEqual(c.selected_ids(),['one']);c.close()
if __name__=='__main__':unittest.main()
