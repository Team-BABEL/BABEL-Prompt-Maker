import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtCore,QtWidgets,QtTest
from preset_system import load_presets,assemble_negative_presets
from babel_gui import MainWindow
from product_info import show_licenses

class RC082(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([]);cls.presets={x['id']:x for x in load_presets()['negative']}
 def test_popup(self):
  from multi_preset_combo import MultiPresetCombo
  from theme_manager import stylesheet
  for mode in ('light','dark'):
   self.app.setStyleSheet(stylesheet('Amethyst',mode=mode));c=MultiPresetCombo()
   for i in ('none','one','two'):c.addItem(i,i)
   c.show();c.showPopup();self.app.processEvents()
   for row in (1,2):
    idx=c.model().index(row,0);QtTest.QTest.mouseClick(c.view().viewport(),QtCore.Qt.MouseButton.LeftButton,QtCore.Qt.KeyboardModifier.NoModifier,c.view().visualRect(idx).center());self.assertTrue(c.view().isVisible())
   self.assertEqual(c.currentText(),'2개 선택됨');self.assertEqual(c.selected_ids(),['one','two'])
   idx=c.model().index(0,0);QtTest.QTest.mouseClick(c.view().viewport(),QtCore.Qt.MouseButton.LeftButton,QtCore.Qt.KeyboardModifier.NoModifier,c.view().visualRect(idx).center());self.assertEqual(c.selected_ids(),[]);c.hidePopup();c.close()
  self.app.setStyleSheet('')
 def test_assembly(self):
  a=self.presets['anti_anime'];b=self.presets['realism_protection']
  for form in ('tags','natural'):
   out=assemble_negative_presets('anime',[a,b],form,True,'woman','woman');self.assertEqual(out.lower().split(', ').count('anime'),1)
  self.assertEqual(assemble_negative_presets('existing',[],positive='x'),'existing')
  self.assertNotIn('anime',assemble_negative_presets('',[a],'tags',False,'애니메이션',''))
  skin=self.presets['anti_artificial_face_skin'];self.assertEqual(assemble_negative_presets('',[skin],'tags',False),'');self.assertIn('airbrushed skin',assemble_negative_presets('',[skin],'tags',True))
 def test_restoration(self):
  with tempfile.TemporaryDirectory() as tmp,patch('babel_gui.data_root',return_value=Path(tmp)),patch('app_data.data_root',return_value=Path(tmp)):
   w=MainWindow();w.generator.setCurrentIndex(w.generator.findData('sdxl'));key=w._preset_key();w._preset_selections[key]={'positive':'none','negative':'anti_anime','extra':'keep'};w._preset_restore();self.assertEqual(w.negative_preset.selected_ids(),['anti_anime'])
   w.negative_preset.set_selected_ids(['basic_quality','anti_anime']);w.negative_preset.selectionChanged.emit();w.cleaned=True;w.close()
   w=MainWindow();w.generator.setCurrentIndex(w.generator.findData('sdxl'));self.assertEqual(w.negative_preset.selected_ids(),['basic_quality','anti_anime']);self.assertEqual(w._preset_selections[key]['extra'],'keep')
   w._preset_selections[key]['negative']='none';w._preset_restore();self.assertEqual(w.negative_preset.selected_ids(),[])
   w.negative_preset.set_selected_ids(list(self.presets));self.assertEqual(len(w.negative_preset.selected_ids()),8)
   w.generator.setCurrentIndex(w.generator.findData('flux'));self.assertFalse(w.negative_preset.isEnabled());self.assertEqual(w._preset_snapshot()['negative'],[]);w.cleaned=True;w.close()
 def test_license(self):
  w=QtWidgets.QWidget()
  def inspect():
   d=self.app.activeModalWidget();tabs=d.findChild(QtWidgets.QTabWidget);self.assertEqual([tabs.tabText(i) for i in range(tabs.count())],['BPM 사용자 라이선스','구성 요소','외부 모델 라이선스','제3자 고지','LGPL 소스 및 권리 안내']);box=tabs.widget(0).findChild(QtWidgets.QComboBox);text=tabs.widget(0).findChild(QtWidgets.QPlainTextEdit);self.assertEqual(text.toPlainText(),Path('LICENSE.ko.txt').read_text(encoding='utf8'));box.setCurrentIndex(1);self.assertEqual(text.toPlainText(),Path('LICENSE.txt').read_text(encoding='utf8'));self.assertIn('Korean version shall prevail',text.toPlainText());self.assertNotIn('Qwen',tabs.widget(2).toPlainText());d.accept()
  QtCore.QTimer.singleShot(0,inspect);show_licenses(w)
