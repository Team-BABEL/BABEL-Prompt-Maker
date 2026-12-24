from PySide6 import QtCore, QtGui, QtWidgets

class MultiPresetCombo(QtWidgets.QComboBox):
    selectionChanged = QtCore.Signal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setModel(QtGui.QStandardItemModel(self))
        self.setEditable(True)
        self.lineEdit().setReadOnly(True)
        self.lineEdit().installEventFilter(self)
        self.view().viewport().installEventFilter(self)
    def addItem(self, text, data=None):
        super().addItem(text, data)
        item=self.model().item(self.count()-1)
        item.setFlags(item.flags() | QtCore.Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(QtCore.Qt.CheckState.Checked if data=='none' else QtCore.Qt.CheckState.Unchecked)
        self._label()
    def selected_ids(self):
        return [self.itemData(i) for i in range(1,self.count()) if self.model().item(i).checkState()==QtCore.Qt.CheckState.Checked]
    def set_selected_ids(self, ids):
        if isinstance(ids,str): ids=[] if ids=='none' else [ids]
        if not isinstance(ids,list): ids=[]
        for i in range(1,self.count()): self.model().item(i).setCheckState(QtCore.Qt.CheckState.Checked if self.itemData(i) in ids else QtCore.Qt.CheckState.Unchecked)
        if self.count(): self.model().item(0).setCheckState(QtCore.Qt.CheckState.Unchecked if self.selected_ids() else QtCore.Qt.CheckState.Checked)
        self._label()
    def _label(self):
        ids=self.selected_ids()
        self.lineEdit().setText('미적용' if not ids else (self.itemText(self.findData(ids[0])) if len(ids)==1 else f'{len(ids)}개 선택됨'))
    def mousePressEvent(self,event):
        if event.button()==QtCore.Qt.MouseButton.LeftButton:
            if self.view().isVisible():self.hidePopup()
            else:self.showPopup()
            event.accept();return
        super().mousePressEvent(event)
    def eventFilter(self, obj, event):
        if obj is self.lineEdit() and event.type()==QtCore.QEvent.Type.MouseButtonPress and event.button()==QtCore.Qt.MouseButton.LeftButton:
            if self.view().isVisible():self.hidePopup()
            else:self.showPopup()
            return True
        if obj is self.view().viewport() and event.type()==QtCore.QEvent.Type.MouseButtonRelease:
            index=self.view().indexAt(event.position().toPoint())
            if index.isValid():
                ids=self.selected_ids(); ident=self.itemData(index.row())
                if ident=='none': ids=[]
                elif ident in ids: ids.remove(ident)
                else: ids.append(ident)
                self.set_selected_ids(ids);self.selectionChanged.emit()
                return True
        return super().eventFilter(obj,event)
