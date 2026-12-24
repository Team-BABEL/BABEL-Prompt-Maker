"""Compact presentation of the shared resource sampler; no additional timer."""
import time
from collections import deque
from PySide6 import QtCore,QtGui,QtWidgets

def _size(value):return f'{value/(1024**2):.0f} MiB' if value is not None else 'N/A'

class ResourceChart(QtWidgets.QWidget):
 def __init__(self,parent=None):
  super().__init__(parent);self.kind='box';self.values=None;self.history=deque(maxlen=61);self._accent=QtGui.QColor('#66C6A3');self._foreground=None;self.color_mode='usage';self.set_kind('box')
 def set_kind(self,kind):
  self.kind=kind if kind in ('box','graph') else 'box'
  self.setMinimumSize(190,51);self.setMaximumSize(340,51);self.updateGeometry();self.update()
 def set_colors(self,foreground,accent):self._foreground=QtGui.QColor(foreground);self._accent=QtGui.QColor(accent);self.update()
 def set_color_mode(self,mode):self.color_mode=mode if mode in ('usage','system','classic','theme') else 'usage';self.update()
 def color_for(self,name,value):
  if self.color_mode=='theme':return self._accent
  if self.color_mode=='classic':return QtGui.QColor('#16803b')
  if self.color_mode=='system':return QtGui.QColor('#2563eb' if name=='CPU' else '#9333ea')
  v=value or 0;return QtGui.QColor('#159447' if v<60 else '#d4a600' if v<80 else '#e17400' if v<90 else '#d32323')
 def set_values(self,values):
  self.values=values;now=time.monotonic();ram=values.get('ram');self.history.append((now,values.get('cpu'),ram.get('percent') if ram else None))
  while self.history and now-self.history[0][0]>60:self.history.popleft()
  self.update()
 def paintEvent(self,event):
  if not self.values:return
  p=QtGui.QPainter(self);p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing);fg=self._foreground or self.palette().color(QtGui.QPalette.ColorRole.Text);muted=self.palette().color(QtGui.QPalette.ColorRole.Mid)
  ram=self.values.get('ram')
  vals=[('CPU',self.values.get('cpu')),('RAM',ram.get('percent') if ram else None)];width=self.width();cell=(width-8)/2
  for i,(name,value) in enumerate(vals):
   x=i*(cell+4);text=name+' '+(f'{value:.0f}%' if value is not None else 'N/A');color=self.color_for(name,value);ratio=max(0,min(100,value or 0))/100
   p.setPen(fg)
   # Fit labels such as CPU 100% into the fixed chart cell at large UI scales.
   font=QtGui.QFont(p.font());font.setPointSizeF(max(7.0,min(font.pointSizeF(),10.0)))
   while QtGui.QFontMetricsF(font).horizontalAdvance(text)>cell-12 and font.pointSizeF()>7.0:font.setPointSizeF(font.pointSizeF()-0.5)
   p.setFont(font)
   if self.kind=='box':
    r=QtCore.QRectF(x+1,2,cell-3,46);p.setPen(muted);p.drawRoundedRect(r,4,4);p.setPen(fg);p.drawText(r.adjusted(5,3,-3,-17),QtCore.Qt.AlignmentFlag.AlignLeft|QtCore.Qt.AlignmentFlag.AlignVCenter,text)
    for j in range(10):p.fillRect(QtCore.QRectF(x+5+j*(cell-12)/10,34,(cell-12)/10-1,7),color if j<ratio*10 else muted)
   elif self.kind=='graph':
    r=QtCore.QRectF(x+1,18,cell-3,31);p.setPen(muted);p.drawRect(r);p.setPen(fg);p.drawText(QtCore.QRectF(x+5,0,cell-10,17),QtCore.Qt.AlignmentFlag.AlignLeft|QtCore.Qt.AlignmentFlag.AlignVCenter,text);now=time.monotonic();points=[QtCore.QPointF(r.right()-max(0,now-t)/60*r.width(),r.bottom()-max(0,min(100,v))/100*r.height()) for t,cpu,ram_value in self.history for v in [cpu if i==0 else ram_value] if v is not None];p.setPen(QtGui.QPen(color,2));
    if len(points)>1:p.drawPolyline(QtGui.QPolygonF(points))
  p.end()
 def event(self,event):
  if event.type()==QtCore.QEvent.Type.ToolTip:
   QtWidgets.QToolTip.showText(event.globalPos(),self.toolTip() if event.pos().x()>=self.width()/2 else '시스템 CPU 사용률',self);return True
  return super().event(event)

class ResourceView(QtWidgets.QWidget):
 def __init__(self,parent=None):
  super().__init__(parent);self.setObjectName('resourceView');layout=QtWidgets.QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(0);self.chart=ResourceChart(self);layout.addWidget(self.chart);self.summary=QtWidgets.QLabel(self);self.summary.hide();self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Maximum,QtWidgets.QSizePolicy.Policy.Maximum)
 def set_kind(self,kind):self.chart.set_kind(kind);self.setMaximumWidth(self.chart.maximumWidth());self.setMinimumHeight(self.chart.minimumHeight());self.setMaximumHeight(self.chart.maximumHeight());self.updateGeometry()
 def set_values(self,values):
  self.chart.set_values(values);ram=values.get('ram');gui=values.get('gui');server=values.get('server');total=gui+server if gui is not None and server is not None else gui if not values.get('active') else None
  details='시스템 RAM: '+((_size(ram['used'])+' / '+_size(ram['total'])) if ram else 'N/A')+'\nGUI: '+_size(gui)+'\n서버: '+_size(server)+'\nBABEL 합계: '+_size(total)+'\n프로세스 메모리는 작업 집합으로 공유 페이지가 중복될 수 있습니다.'
  self.summary.setText(details);self.setToolTip(details);self.chart.setToolTip(details)
