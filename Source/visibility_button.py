"""Theme-aware eye button for per-item visibility."""
from PySide6 import QtCore,QtGui,QtWidgets
class VisibilityButton(QtWidgets.QToolButton):
 def __init__(self,parent=None):
  super().__init__(parent);self.setCheckable(True);self.setFixedSize(32,32);self.setToolTip('내용 숨기기 / 표시');self.setAccessibleName('내용 숨기기 / 표시');self.setCursor(QtCore.Qt.PointingHandCursor)
 def paintEvent(self,event):
  p=QtGui.QPainter(self);p.setRenderHint(QtGui.QPainter.Antialiasing);color=self.palette().color(QtGui.QPalette.WindowText);p.setPen(QtGui.QPen(color,1.8));path=QtGui.QPainterPath();path.moveTo(4,16);path.cubicTo(10,7,22,7,28,16);path.cubicTo(22,25,10,25,4,16);p.drawPath(path);p.drawEllipse(QtCore.QPointF(16,16),3,3)
  if self.isChecked():p.drawLine(5,5,27,27)
