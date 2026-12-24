import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from babel_gui import MainWindow
class ResetPrompt(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def test_reset_scoped_and_confirmed(self):
  with tempfile.TemporaryDirectory() as d,patch('babel_gui.data_root',return_value=Path(d)),patch('app_data.data_root',return_value=Path(d)),patch('prompt_library_ui.data_root',return_value=Path(d)):
   w=MainWindow();w.generator.setCurrentIndex(w.generator.findData('minimax_h3'));w.source.setPlainText('장면');w.negative.setText('제외');w.lora_triggers.setText('KEEP');c=w.beta2_video.state['T2VA'];other=w.beta2_video.state['I2VA'];c['duration'].setValue(9);c['environment_custom'].setText('설정 보존');c['instructions'].setText('지시');c['audio_voice'].setText('음성');c['subjects'][0]['description'].setText('사람');other['instructions'].setText('다른 모드');w.output.setPlainText('결과 보존');w._recent=[{'text':'보존'}]
   with patch.object(w,'_confirm_prompt_reset',return_value=False):w.reset_prompt()
   self.assertEqual(w.source.toPlainText(),'장면')
   with patch.object(w,'_confirm_prompt_reset',return_value=True):w.reset_prompt()
   self.assertEqual(w.source.toPlainText(),'');self.assertEqual(w.negative.text(),'');self.assertEqual(c['audio_voice'].text(),'');self.assertEqual(c['subjects'][0]['description'].text(),'');self.assertEqual(c['duration'].value(),9);self.assertEqual(c['environment_custom'].text(),'설정 보존');self.assertEqual(other['instructions'].text(),'다른 모드');self.assertEqual(w.lora_triggers.text(),'KEEP');self.assertEqual(w.output.toPlainText(),'결과 보존');self.assertEqual(len(w._recent),1)
   with patch.object(w,'_confirm_prompt_reset') as confirm:w.reset_prompt();confirm.assert_not_called()
   w.cleaned=True;w.close()
if __name__=='__main__':unittest.main()
