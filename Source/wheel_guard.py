"""Prevent accidental value changes while forwarding wheel movement to a scroll area."""
from PySide6 import QtCore,QtGui,QtWidgets

class WheelGuard(QtCore.QObject):
 def eventFilter(self,widget,event):
  if event.type()!=QtCore.QEvent.Type.Wheel:return False
  if isinstance(widget,QtWidgets.QComboBox):
   if widget.view().isVisible():return False
  elif not isinstance(widget,QtWidgets.QAbstractSpinBox):return False
  parent=widget.parentWidget()
  while parent is not None and not isinstance(parent,QtWidgets.QAbstractScrollArea):parent=parent.parentWidget()
  if parent is not None:
   viewport=parent.viewport();pos=viewport.mapFromGlobal(event.globalPosition().toPoint())
   forwarded=QtGui.QWheelEvent(QtCore.QPointF(pos),event.globalPosition(),event.pixelDelta(),event.angleDelta(),event.buttons(),event.modifiers(),event.phase(),event.inverted(),event.source(),event.pointingDevice())
   QtWidgets.QApplication.sendEvent(viewport,forwarded)
  event.accept();return True
