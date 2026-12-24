import unittest
from PySide6 import QtCore,QtWidgets,QtTest
from model_combo import ModelCombo
class Combo(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def test_click_and_type(self):
  c=ModelCombo();c.addItem('alpha');c.addItem('beta');c.show();QtTest.QTest.mouseClick(c.lineEdit(),QtCore.Qt.MouseButton.LeftButton);self.app.processEvents();self.assertTrue(c.view().isVisible());c.hidePopup();c.lineEdit().selectAll();QtTest.QTest.keyClicks(c.lineEdit(),'bet');self.assertEqual(c.currentText(),'bet');c.completer().setCompletionPrefix('bet');self.assertEqual(c.completer().completionCount(),1);c.close()
if __name__=='__main__':unittest.main()
