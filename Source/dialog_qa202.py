import tempfile
from pathlib import Path
from PySide6 import QtWidgets,QtCore,QtTest
import app_data,babel_paths
root=Path.cwd();d=Path(tempfile.mkdtemp(prefix='dialog_qa_',dir=root));app_data.DATA=babel_paths.DATA=d
from babel_gui import MainWindow
app=QtWidgets.QApplication([]);w=MainWindow(root=root);w.show();app.processEvents()
seen=[]
def confirm():
 dialog=app.activeModalWidget()
 if dialog and isinstance(dialog,QtWidgets.QDialog):
  labels=[x.text() for x in dialog.findChildren(QtWidgets.QLabel) if x.text()]
  if labels:
   seen.append(labels);dialog.accept()
   if len(seen)==2:timer.stop()
timer=QtCore.QTimer();timer.timeout.connect(confirm);timer.start(30)
for _ in range(10):QtTest.QTest.mouseClick(w.product_logo,QtCore.Qt.MouseButton.LeftButton)
assert len(seen)==2 and '들켰다!' in seen[0] and '이제 날 만날 수 있어!' in seen[1];assert w._appearance['velia_unlocked'] and w.velia_choice.currentData()=='default'
w.velia_choice.setCurrentIndex(1)
box=QtWidgets.QMessageBox(QtWidgets.QMessageBox.Icon.Critical,'테스트','메시지',QtWidgets.QMessageBox.StandardButton.Ok,w);box.show();app.processEvents();assert not box.iconPixmap().isNull();box.close()
print('two actual dialogs and popup decoration passed')
w.resource_monitor.shutdown();w.server.close();w.cleaned=True;w.close()
