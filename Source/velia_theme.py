"""Event-driven Velia presentation, independent from engine state."""
from functools import lru_cache
from PySide6 import QtCore,QtGui,QtWidgets
from babel_paths import RESOURCES
ROOT=RESOURCES/'themes'/'velia'
_CACHE={}
def pixmap(path):
    key=str(path)
    if key not in _CACHE:_CACHE[key]=QtGui.QPixmap(key)
    return _CACHE[key]

PROGRESS_FACE=7

@lru_cache(maxsize=24)
def expression(index,size=72):
    p=pixmap(ROOT/'expressions'/f'{index}.png')
    return p.scaled(size,size,QtCore.Qt.AspectRatioMode.KeepAspectRatio,QtCore.Qt.TransformationMode.SmoothTransformation)

class BackgroundFrame(QtWidgets.QFrame):
    def __init__(self,name):
        super().__init__();self.setObjectName(name);self.picture=None
    def set_picture(self,path):
        path=str(path) if path else None
        if self.picture!=path:self.picture=path;self.update()
    def bind(self,window,widgets):
        self.owner=window
        for widget in widgets:
            widget.installEventFilter(self)

    def eventFilter(self,obj,event):
        if self.picture and event.type() in (QtCore.QEvent.Move,QtCore.QEvent.Resize,
                                             QtCore.QEvent.Show,QtCore.QEvent.Hide):
            self.update()
        return False

    def space(self):
        w=self.owner
        area=self.contentsRect()
        if self is w.sidebar:
            viewport=w.nav_scroll.viewport()
            area=area.intersected(QtCore.QRect(viewport.mapTo(self,QtCore.QPoint()),viewport.size()))
            for button in w.nav_buttons.values():
                if button.isVisibleTo(self):
                    area.setTop(max(area.top(),button.mapTo(self,QtCore.QPoint(0,button.height())).y()))
            area.setBottom(min(area.bottom(),w.product_logo.mapTo(self,QtCore.QPoint()).y()-1))
        else:
            right=w.resource_status if w.header_layout.indexOf(w.resource_status)>=0 and w.resource_status.isVisibleTo(self) else w.header_controls
            area.setLeft(w.brand_label.geometry().right()+1)
            area.setRight(right.x()-1)
        return area

    def paintEvent(self,event):
        super().paintEvent(event)
        if not self.picture:return
        area=self.space()
        if area.isEmpty():return
        source=pixmap(self.picture)
        if source.isNull():return
        key=(self.picture,area.size())
        if getattr(self,'_key',None)!=key:
            self._key=key
            self._layer=self.render_art(source,area.size())
        painter=QtGui.QPainter(self)
        painter.drawPixmap(area.topLeft(),self._layer)
        painter.end()

    def render_art(self,source,size):
        width,height=size.width(),size.height()
        side=self is self.owner.sidebar
        layer=QtGui.QPixmap(size)
        layer.fill(QtCore.Qt.transparent)
        p=QtGui.QPainter(layer)
        p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
        sw,sh=source.width(),source.height()
        if side:
            fit=source.size().scaled(size,QtCore.Qt.KeepAspectRatio)
            rect=QtCore.QRect((width-fit.width())//2,height-fit.height(),fit.width(),fit.height())
            p.drawPixmap(rect,source)
        else:
            # Keep the character proportional. Only extend the frame outside the hair.
            rect=layer.rect()
            # Preserve the symbol, corner marks and central portrait at one scale.
            scale=min(height/sh*1.09,width/sw)
            y=round((height-sh*scale)*.5)
            extra=(width-sw*scale)/2
            cuts=((0,0),(.068,0),(.081,.48),(.178,.48),(.185,1),
                  (.825,1),(.92,2),(1,2))
            x=0
            for (u,_),(v,extend) in zip(cuts,cuts[1:]):
                right=round(sw*v*scale+extra*extend)
                if right>x:
                    p.drawPixmap(QtCore.QRectF(x,y,right-x,sh*scale),source,
                                 QtCore.QRectF(sw*u,0,sw*(v-u),sh))
                x=right
        p.setCompositionMode(QtGui.QPainter.CompositionMode_DestinationIn)
        for vertical in ([False,True] if side else [False]):
            distance=rect.height() if vertical else rect.width()
            fade=min(.14,(7 if side else 48)/max(1,distance))
            gradient=QtGui.QLinearGradient(rect.x(),rect.y(),rect.x()+(0 if vertical else distance),rect.y()+(distance if vertical else 0))
            for pos,opacity in ((0,0),(fade,255),(1-fade,255),(1,0)):
                gradient.setColorAt(pos,QtGui.QColor(0,0,0,opacity))
            p.fillRect(rect,gradient)
        p.end()
        return layer


def progress_icon(button,spinner,scale):
    # The disabled button still needs the original art and the white spinner.
    available=button.width()-button.fontMetrics().horizontalAdvance(button.text())-round(34*scale)
    small=round(20*scale)
    face=max(0,min(36,button.height()-round(20*scale),available-small-4))
    if face<12:face=0
    size=QtCore.QSize(small+(face+4 if face else 0),max(face,small))
    combined=QtGui.QPixmap(size)
    combined.fill(QtCore.Qt.transparent)
    painter=QtGui.QPainter(combined)
    painter.drawPixmap(0,(size.height()-small)//2,small,small,spinner)
    if face:painter.drawPixmap(small+4,(size.height()-face)//2,expression(PROGRESS_FACE,face))
    painter.end()
    icon=QtGui.QIcon(combined)
    icon.addPixmap(combined,QtGui.QIcon.Disabled)
    button.setIconSize(size)
    button.setIcon(icon)


class UnlockDialog(QtWidgets.QDialog):
    def __init__(self,parent,index,title,detail=''):
        super().__init__(parent);self.setWindowTitle('BABEL');self.setMinimumWidth(330)
        dark=parent.appearance_mode.currentData()=='dark'
        self.setStyleSheet('QDialog {background:'+('#201524' if dark else '#f4eef5')+';color:'+('#fff3fc' if dark else '#2a1929')+';} QLabel {background:transparent;} QPushButton {background:#a6296f;color:white;border:1px solid #cc5794;border-radius:6px;padding:8px 20px;}')
        l=QtWidgets.QVBoxLayout(self);l.setContentsMargins(24,20,24,20);l.setSpacing(8)
        image=QtWidgets.QLabel();image.setPixmap(expression(index,180));image.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter);l.addWidget(image)
        text=QtWidgets.QLabel(title);text.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter);text.setStyleSheet('font-size:19pt;font-weight:700');l.addWidget(text)
        if detail:
            caption=QtWidgets.QLabel(detail);caption.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter);caption.setWordWrap(True);l.addWidget(caption)
        button=QtWidgets.QPushButton('확인');button.clicked.connect(self.accept);l.addWidget(button,0,QtCore.Qt.AlignmentFlag.AlignHCenter)

class PopupDecorator(QtCore.QObject):
    def __init__(self,window):
        super().__init__(window);self.window=window
        QtWidgets.QApplication.instance().installEventFilter(self)
    def eventFilter(self,obj,event):
        if event.type()==QtCore.QEvent.Type.Show and isinstance(obj,QtWidgets.QDialog):
            parent=obj.parentWidget()
            while parent is not None and parent is not self.window:
                parent=parent.parentWidget()
            if parent is self.window and self.window.theme_combo.currentText()=='Velia' and not isinstance(obj,QtWidgets.QFileDialog) and not obj.property('independentCredits'):
                from velia_graphics import attach,decorate_controls
                attach(obj,'dialog',self.window)
                decorate_controls(obj,self.window)
        if event.type()==QtCore.QEvent.Type.Show and isinstance(obj,QtWidgets.QMessageBox):
            parent=obj.parentWidget()
            owned=parent is self.window or (parent is not None and self.window.isAncestorOf(parent))
            if owned and self.window._appearance.get('velia_unlocked') is True and self.window.velia_choice.currentData()=='velia':
                number=5 if obj.icon()==QtWidgets.QMessageBox.Icon.Critical else 1
                obj.setIconPixmap(expression(number,72))
        return False
