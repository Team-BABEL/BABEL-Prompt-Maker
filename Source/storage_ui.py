"""Portable storage location and save notification helpers."""
from pathlib import Path
from PySide6 import QtCore,QtGui,QtWidgets
from babel_paths import ROOT

def open_folder(path):
 path=Path(path);path.mkdir(parents=True,exist_ok=True);QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(path.resolve())))

def notify_saved(parent,paths):
 paths=[Path(p) for p in paths];dialog=QtWidgets.QMessageBox(parent);dialog.setWindowTitle('저장 완료');dialog.setText('저장 완료\n'+str(paths[0].parent.resolve())+'\n'+', '.join(p.name for p in paths));button=dialog.addButton('폴더 열기',QtWidgets.QMessageBox.ButtonRole.ActionRole);dialog.addButton('확인',QtWidgets.QMessageBox.ButtonRole.AcceptRole);dialog.exec()
 if dialog.clickedButton()==button:open_folder(paths[0].parent)
