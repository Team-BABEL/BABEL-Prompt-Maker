import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtCore,QtTest,QtWidgets
from test_rc05_integration import Tests as Base
class Phase4(Base):
 def test_button_success_failure_reset_and_error_detail(self):
  w=self.w;w.show();self.app.processEvents();self.assertEqual(w.generate_btn.text(),'프롬프트 생성');self.audio();w.start_generation();self.assertTrue(w.busy);self.assertEqual(w.generate_btn.text(),'서버 연결 중...');self.assertFalse(w.generate_btn.isEnabled());self.assertTrue(w.cancel_generation_btn.isEnabled())
  import time
  end=time.monotonic()+5
  while w.busy and time.monotonic()<end:self.app.processEvents();time.sleep(.01)
  self.app.processEvents();self.assertEqual(w.generate_btn.text(),'프롬프트 생성');old=w.output.toPlainText();QtTest.QTest.mouseClick(w.source.viewport(),QtCore.Qt.MouseButton.LeftButton);self.assertEqual(w.generate_btn.text(),'프롬프트 생성')
  self.server.fail=True;self.run_job();self.assertEqual(w.generate_btn.text(),'프롬프트 생성');self.assertEqual(w.generate_btn.objectName(),'primary');self.assertEqual(w.output.toPlainText(),old);self.assertFalse(w.generation_error.isHidden());self.assertIn('A3109',w.generation_error_text.text())
  w.appearance_mode.setCurrentIndex(w.appearance_mode.findData('light'));self.assertEqual(w.generate_btn.objectName(),'primary');QtTest.QTest.mouseClick(w.source.viewport(),QtCore.Qt.MouseButton.LeftButton);self.assertEqual(w.generate_btn.text(),'프롬프트 생성');self.assertTrue(w.generation_error.isHidden())
 def test_image_failure_and_retry_clears_error(self):
  from babel_phase2.engine import ValidationError
  w=self.w;w.navigate('image');w.source.setPlainText('빨간 우산')
  def fail(*args,**kwargs):raise ValidationError('시험 오류',code='E1001')
  self.server.chat=fail;self.run_job();self.assertIn('E1001',w.generation_error_text.text());self.assertEqual(w.generate_btn.text(),'프롬프트 생성')
  self.server.chat=lambda *a,**k:{'text':'A red umbrella.','finish_reason':'stop'};w.start_generation();self.assertTrue(w.generation_error.isHidden())
  import time
  end=time.monotonic()+5
  while w.busy and time.monotonic()<end:self.app.processEvents();time.sleep(.01)
  self.app.processEvents();self.assertEqual(w.generate_btn.text(),'프롬프트 생성')
 def test_filtered_log_dialog_copy(self):
  w=self.w;path=Path(self.tmp.name)/'session.log';path.write_text('[ERROR] [request=abc123] A3109 failed\n[INFO] [request=other] private input\n',encoding='utf8')
  with patch('session_log.current_path',return_value=path):w._show_generation_error('AudioError: A3109: 실패','abc123')
  self.assertIn('A3109',w._generation_log_text);self.assertNotIn('private input',w._generation_log_text);self.assertTrue(w.nav_buttons['logs'].isHidden())
  def inspect(dialog):
   button=next(x for x in dialog.findChildren(QtWidgets.QPushButton) if x.text()=='로그 복사');button.click();self.assertEqual(self.app.clipboard().text(),w._generation_log_text);self.assertTrue(any(x.text()=='로그를 복사했습니다.' for x in dialog.findChildren(QtWidgets.QLabel)));return 0
  with patch.object(QtWidgets.QDialog,'exec',inspect):w._show_generation_log()
 def test_validation_failure_has_no_invented_code(self):
  w=self.w;w.source.clear();w.start_generation();self.assertEqual(w.generate_btn.text(),'프롬프트 생성');self.assertIn('코드 없음',w.generation_error_text.text());self.assertFalse(w.generation_error.isHidden())
def load_tests(loader,tests,pattern):return unittest.TestSuite(Phase4(n) for n in ('test_button_success_failure_reset_and_error_detail','test_image_failure_and_retry_clears_error','test_filtered_log_dialog_copy','test_validation_failure_has_no_invented_code'))
