"""Searchable model selector with a shared, bounded popup width policy."""
from PySide6 import QtCore,QtWidgets

class ModelCombo(QtWidgets.QComboBox):
 def __init__(self,parent=None):
  super().__init__(parent);self.setEditable(True);self.setInsertPolicy(QtWidgets.QComboBox.InsertPolicy.NoInsert)
  self._completer=QtWidgets.QCompleter(self.model(),self);self._completer.setCaseSensitivity(QtCore.Qt.CaseSensitivity.CaseInsensitive);self._completer.setFilterMode(QtCore.Qt.MatchFlag.MatchContains);self._completer.setCompletionMode(QtWidgets.QCompleter.CompletionMode.PopupCompletion);self.setCompleter(self._completer)
  self._completer.activated[str].connect(self._accept);self.lineEdit().editingFinished.connect(self._restore);self.lineEdit().installEventFilter(self);self._popup_pending=False
 def eventFilter(self,watched,event):
  if watched is self.lineEdit() and event.type()==QtCore.QEvent.Type.MouseButtonRelease and event.button()==QtCore.Qt.MouseButton.LeftButton and not self.view().isVisible() and not self._popup_pending:
   self._popup_pending=True;QtCore.QTimer.singleShot(0,self._open_from_text)
  return super().eventFilter(watched,event)
 def _open_from_text(self):
  self._popup_pending=False
  if self.isEnabled() and not self.view().isVisible():self.showPopup()
 def _accept(self,text):
  index=self.findText(text,QtCore.Qt.MatchFlag.MatchFixedString)
  if index>=0:self.setCurrentIndex(index)
 def _restore(self):
  index=self.findText(self.currentText(),QtCore.Qt.MatchFlag.MatchFixedString)
  if index>=0:self.setCurrentIndex(index)
  else:self.setEditText(self.itemText(self.currentIndex()))
 def addItem(self,text,userData=None):
  super().addItem(text,userData);self.setItemData(self.count()-1,text,QtCore.Qt.ItemDataRole.ToolTipRole)
 def showPopup(self):
  metrics=self.fontMetrics();needed=max((metrics.horizontalAdvance(self.itemText(i)) for i in range(self.count())),default=0)+60;screen=self.screen();limit=screen.availableGeometry().width() if screen else 1200;self.view().setMinimumWidth(min(max(self.width(),needed),limit-20));super().showPopup()
