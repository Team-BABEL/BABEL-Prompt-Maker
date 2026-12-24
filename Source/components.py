from PySide6 import QtWidgets,QtCore

class SignalLabel(QtWidgets.QLabel):
    changed=QtCore.Signal(str)
    def setText(self,text):
        super().setText(text);self.changed.emit(text)

def label(text, role=None):
    widget=SignalLabel(text)
    if role: widget.setObjectName(role)
    return widget

def panel(name='panel'):
    widget=QtWidgets.QFrame();widget.setObjectName(name)
    return widget

class ModelCard(QtWidgets.QPushButton):
    def __init__(self, name, hint, parent=None):
        super().__init__(parent)
        self.setObjectName('modelCard');self.setCheckable(True);self.setMinimumHeight(75)
        layout=QtWidgets.QHBoxLayout(self);layout.setContentsMargins(12,9,12,9);layout.setSpacing(10)
        icon=label('●','cardIcon');layout.addWidget(icon)
        text=QtWidgets.QVBoxLayout();text.setSpacing(2);layout.addLayout(text,1)
        title=label(name);title.setWordWrap(True);title.setObjectName('cardTitle');text.addWidget(title)
        subtitle=label(hint,'minor');subtitle.setWordWrap(True);text.addWidget(subtitle)

class Disclosure(QtWidgets.QWidget):
    def __init__(self, title):
        super().__init__();layout=QtWidgets.QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
        self.toggle=QtWidgets.QPushButton('▸  '+title);self.toggle.setCheckable(True);self.toggle.setStyleSheet('text-align:left;');layout.addWidget(self.toggle)
        self.body=QtWidgets.QWidget();self.body.setVisible(False);layout.addWidget(self.body)
        self.toggle.toggled.connect(lambda on:(self.body.setVisible(on),self.toggle.setText(('▾  ' if on else '▸  ')+title)))

