from pathlib import Path
from PySide6 import QtWidgets as W,QtCore as C,QtTest as T
import product_info
app=W.QApplication([]);p=W.QWidget()
def inspect():
 d=app.activeModalWidget();assert d is not None
 tabs=d.findChild(W.QTabWidget);own=tabs.widget(0);combo=own.findChild(W.QComboBox);txt=own.findChild(W.QPlainTextEdit);assert 'GNU General Public License Version 3(GPL-3.0)' in txt.toPlainText();assert '개인의 비상업적 이용' not in txt.toPlainText();assert any('GPL-3.0' in x.text() for x in own.findChildren(W.QLabel));combo.setCurrentIndex(1);assert 'open-source software' in txt.toPlainText();assert 'non-commercial use' not in txt.toPlainText();print('KOREAN ENGLISH LICENSE GUI PASS');d.close()
C.QTimer.singleShot(100,inspect);product_info.show_licenses(p)
