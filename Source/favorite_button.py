"""Compact star control shared by both libraries."""
from PySide6 import QtCore,QtGui,QtWidgets
class FavoriteButton(QtWidgets.QToolButton):
 def __init__(self,checked=False,parent=None):
  super().__init__(parent);self.setCheckable(True);self.setChecked(bool(checked));self.setFixedSize(27,27)
  self.setCursor(QtCore.Qt.PointingHandCursor);self.setAccessibleName('즐겨찾기');self.setToolTip('즐겨찾기')
  self.setFocusPolicy(QtCore.Qt.NoFocus);self.setStyleSheet('QToolButton {background:transparent;border:0;padding:0;}')
 def paintEvent(self,event):
  import math
  p=QtGui.QPainter(self);p.setRenderHint(QtGui.QPainter.Antialiasing);cx=self.width()/2;cy=self.height()/2;points=[]
  for i in range(10):
   angle=-math.pi/2+i*math.pi/5;radius=9 if i%2==0 else 4
   points.append(QtCore.QPointF(cx+radius*math.cos(angle),cy+radius*math.sin(angle)))
  color=QtGui.QColor('#d7a319' if self.isChecked() else '#909099')
  p.setPen(QtGui.QPen(color,1.5));p.setBrush(color if self.isChecked() else QtCore.Qt.NoBrush);p.drawPolygon(QtGui.QPolygonF(points))

