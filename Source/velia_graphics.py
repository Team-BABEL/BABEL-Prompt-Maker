"""Paint-only Velia trim. No layout items, input handlers or animation clocks."""
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W
from theme_manager import palette, VELIA_SECONDARY

Qt = C.Qt
Point = C.QPointF
Rect = C.QRectF


def tint(color, opacity):
    c = G.QColor(color)
    c.setAlphaF(opacity)
    return c


class Trim:
    def __init__(self, painter, mode):
        self.p = painter
        self.dark = mode == 'dark'
        bg, side, card, border, accent, _, _, muted = palette('Velia', mode)
        self.bg, self.side = G.QColor(bg), G.QColor(side)
        self.hot = G.QColor(accent)
        self.edge = tint(accent, .76 if self.dark else .63)
        self.dim = tint(VELIA_SECONDARY, .66 if self.dark else .54)
        self.ink = tint(muted, .41 if self.dark else .34)
        self.haze = tint(accent, .16 if self.dark else .12)
        self.rail = G.QColor(border)
        painter.setRenderHint(G.QPainter.Antialiasing)

    def line(self, color, width, *points):
        pen = G.QPen(G.QBrush(color), width, Qt.SolidLine, Qt.FlatCap, Qt.MiterJoin)
        self.p.setPen(pen)
        self.p.setBrush(Qt.NoBrush)
        self.p.drawPolyline(G.QPolygonF([Point(*pt) for pt in points]))

    def fill(self, color, *points):
        self.p.setPen(Qt.NoPen)
        self.p.setBrush(color)
        self.p.drawPolygon(G.QPolygonF([Point(*pt) for pt in points]))

    def stripe(self, x, y, n, height=7, pitch=6, weight=1, color=None, slope=1):
        dx = height * slope
        for i in range(n):
            a = x+i*pitch
            self.fill(color or self.edge, (a,y+height),(a+weight,y+height),
                      (a+weight+dx,y),(a+dx,y))

    def dots(self, x, y, cols, rows=2, step=6):
        for row in range(rows):
            for i in range(cols-row):
                a,b = x+i*step,y+row*step
                self.fill(self.dim if i%3 else self.ink,(a-1.2,b),(a,b-1.2),(a+1.2,b),(a,b+1.2))

    def rim(self, w, h, cut, strong=False, mask=False):
        # Leave the layout's original border box intact. Only bevel its corners.
        a,b = w-.5,h-.5
        d = min(cut,w/5,h/5)
        if mask:
            for x,y,u,v in ((0,0,1,1),(w,0,-1,1),(0,h,1,-1),(w,h,-1,-1)):
                self.fill(self.bg,(x,y),(x+u*(d+1),y),(x,y+v*(d+1)))
        gradient = G.QLinearGradient(0,0,w,0)
        for k,c in ((0,self.edge),(.24,self.dim),(.58,self.rail),(.95,self.edge),(1,self.edge)):
            gradient.setColorAt(k,c if strong else tint(c,c.alphaF()*.75))
        self.line(gradient,1,(.5,d), (d,.5),(a-d,.5),(a,d),(a,b-d),
                  (a-d,b),(d,b),(.5,b-d),(.5,d))
        self.fill(self.hot,(0,d),(d,0),(d+24,0),(d+21,2),(d+2,2),(2,d+2),(2,d+8),(0,d+10))
        self.line(self.edge,1,(a-d-17,3.5),(a-d-2,3.5),(a-3.5,d+2),(a-3.5,d+6))
        self.line(self.dim,1,(a-3,b-d-5),(a-3,b-d),(a-d,b-3),(a-d-25,b-3))

    def title(self, label, parent):
        if not label.isVisibleTo(parent):
            return
        pos = label.mapTo(parent,C.QPoint())
        x,y = pos.x(),pos.y()+label.height()/2
        if x < 12 or label.alignment() & Qt.AlignHCenter:
            return
        span = min(18,x-5 if parent.objectName()=='panel' else x-10)
        height = min(15,label.height()*.72,span*1.13)
        self.stripe(x-span-3,y-height/2,2,height,span*.32,span*.25,self.hot,span*.45/height)
        end = x + label.fontMetrics().horizontalAdvance(label.text()) + 13
        if end+56 < x+label.width():
            self.stripe(end,y-5,5,9,7,1.25,self.edge)
            if end+135 < x+label.width():
                self.line(self.dim, .8, (end+42,y-5),(end+87,y-5),(end+92,y-10))

    def panel(self, obj, w, h, role):
        inset = 4 if role=='page' else 0
        self.p.save()
        self.p.translate(inset,inset)
        a,b = w-2*inset,h-2*inset
        if role=='page':
            # Keep even the secondary bevel out of the top row of controls.
            self.p.setClipRegion(G.QRegion(0,0,a,b).subtracted(G.QRegion(
                obj.layout().contentsRect().translated(-inset,-inset)
            )))
        self.rim(a,b,11,role=='result',role in ('panel','result'))
        if a>140:
            if role=='page':
                self.stripe(a*.65,1,9,5,6,1,self.edge,-1)
            else:
                self.stripe(a-62,7,7,7,6,1.2,self.edge,-1)
                self.line(self.dim,1,(3.5,16),(3.5,11),(11,3.5),(53,3.5))
                self.line(self.haze,3,(a*.8,b-2),(a-12,b-2),(a-2,b-12))
                self.line(self.edge,1,(a-1,b-24),(a-1,b-11),(a-11,b-1),(a-34,b-1))
                self.line(self.dim,1,(a-75,4.5),(a-40,4.5),(a-36,.5))
            self.line(self.dim,1,(14,b-4.5),(a*.24,b-4.5),(a*.24+4,b-.5))
            self.line(self.haze,3,(12,3),(a*.38,3),(a*.38+5,8))
        self.p.restore()
        for label in obj.findChildren(W.QLabel):
            if label.objectName() in ('heading','pageTitle'):
                if role=='page' and label.parentWidget() is not obj and label.mapTo(obj,C.QPoint()).x()!=obj.layout().contentsMargins().left():
                    continue
                self.title(label,obj)

    def editor(self, obj, w, h):
        col = self.hot if obj.hasFocus() else self.edge
        # Only paint in the original border/padding, outside the viewport.
        self.p.save()
        if obj.verticalScrollBar().isVisible():
            self.p.setClipRegion(G.QRegion(obj.rect()).subtracted(G.QRegion(
                C.QRect(obj.verticalScrollBar().mapTo(obj,C.QPoint()),obj.verticalScrollBar().size()))))
        for _ in range(2):
            self.fill(col,(0,h-18),(2,h-15),(2,h-8),(8,h-2),(18,h-2),
                      (20,h),(6,h),(0,h-6))
            self.line(col,1,(18,h-.5),(39,h-.5))
            self.p.translate(w,h)
            self.p.rotate(180)
        self.p.restore()

    def action(self, obj, w, h):
        idle = obj.objectName()=='primary'
        accent = self.hot if idle and obj.isEnabled() else self.ink
        if not idle:
            accent = tint('#FFFFFF',.68)
        self.line(accent,1.4,(.8,h-15),(.8,h-8),(8,h-.8),(w-9,h-.8),
                  (w-.8,h-9),(w-.8,9),(w-9,.8),(w-35,.8))
        room = (w-obj.fontMetrics().horizontalAdvance(obj.text())-
                (obj.iconSize().width()+6 if not obj.icon().isNull() else 0))/2-8
        if room<22:
            return
        self.p.save()
        path = G.QPainterPath()
        path.addRoundedRect(Rect(1,1,w-2,h-2),7,7)
        self.p.setClipPath(path)
        length = min(h,room*.63)
        start = w-length-21
        shine = '#FFFFFF' if self.dark or not idle or obj.isEnabled() else self.hot
        self.stripe(start,0,1,h,1,12,tint(shine,.21),length/h)
        self.stripe(start+17,0,1,h,1,6,tint(shine,.12),length/h)
        self.stripe(start-7,0,1,h,1,1.4,tint(shine,.42),length/h)
        self.line(accent,1,(0,h-7),(length,0))
        self.stripe(4,h-9,1,9,1,6,accent)
        if room>72:
            self.dots(22,h-7,8,1,4)
            self.stripe(w-43,h-11,5,7,6,1,tint(shine,.38))
        self.p.restore()

    def button(self, obj, w, h):
        if obj.objectName()=='navActive':
            self.stripe(w-16, h-8, 2, 8, 6, 3, tint('#FFFFFF',.52))
            self.line(self.hot,2,(1,h-8),(1,8))
        elif obj.objectName()!='nav' and w>55:
            col = self.edge if obj.isEnabled() else self.dim
            self.line(col,1.4,(w-22,h-1),(w-7,h-1),(w-1,h-7),(w-1,h-10))

    def header(self, obj, w, h):
        self.rim(w,h,9,True,True)
        self.line(self.edge,1,(10,h-1.5),(w-10,h-1.5))
        self.line(self.hot,2,(24,h-2),(54,h-2),(58,h-6))
        if not obj.picture:
            return
        gap = obj.space()
        x,r = gap.left(),gap.right()
        if gap.width()<320:
            return
        # Join the fading banner edges in the free strip between the real controls.
        width = min(h,gap.width()*.09)
        self.stripe(x+2,0,1,h,1,1.4,self.hot,width/h)
        self.stripe(x+10,0,1,h,1,8,self.edge,width/h)
        self.stripe(x+25,0,1,h,1,12,self.haze,width/h)
        self.dots(x+4,14,4,3)
        self.stripe(r-64,h-13,4,12,13,8,self.edge)
        self.dots(r-42,h-28,6)
        self.line(self.dim,1,(r-74,6),(r-18,6),(r-13,1))

    def menu(self, obj, w, h, window):
        self.rim(w,h,8,True)
        if h<110 or not window.product_logo.isVisibleTo(obj):
            return
        bottom = max((b.geometry().bottom() for b in window.nav_buttons.values()
                      if b.isVisibleTo(obj)),default=0)
        logo = window.product_logo.y()
        free = logo-bottom
        if free>22:
            # The sidebar illustration is fitted to the bottom by BackgroundFrame.
            frame = window.sidebar
            blank = 0
            if frame.picture:
                from velia_theme import pixmap
                area = frame.space()
                fit = pixmap(frame.picture).size().scaled(area.size(),Qt.KeepAspectRatio)
                blank = min(free-2,area.height()-fit.height())
            y = bottom+max(9,blank-4)
            self.p.save()
            self.p.setClipRect(Rect(0,bottom+2,w,free-2))
            self.line(self.edge,1,(.5,y-9),(10,y),(w-20,y),(w-1,y-19))
            self.line(self.hot,2,(w-21,y-1),(w-2,y-20))
            self.stripe(w-71,y-7,4,7,12,8,self.edge)
            self.dots(15,y-6,7,1)
            self.p.restore()
        self.line(self.dim,1,(68,logo+9),(81,logo+2),(w-11,logo+2),(w-1,logo+12))
        self.stripe(w-75,h-8,5,8,11,7,self.edge)
        self.line(self.hot,1.5,(w-22,h-1),(w-1,h-22))
        self.stripe(15,6,7,6,6,1,self.dim)

    def emblem(self, x, y, width):
        # Vector trace of the two wings and central crest in header.png (224,58..376,160).
        self.p.save()
        self.p.translate(x,y)
        self.p.scale(width/152,width/152)
        for _ in range(2):
            self.fill(self.hot,(-76,0),(-34,15),(-24,31),(-63,18))
            self.fill(self.hot,(-57,24),(-22,37),(-11,56),(-17,73),(-25,64),
                      (-37,50),(-25,52),(-42,41),(-45,42))
            self.p.scale(-1,1)
        self.fill(self.hot,(-28,16),(-10,23),(0,34),(10,23),(28,16),(12,38),(0,55),(-12,36))
        self.fill(self.hot,(-5,15),(0,5),(5,15))
        self.fill(self.hot,(-15,78),(-9,64),(0,82),(9,64),(15,78),(0,102))
        self.p.restore()

    def footers(self, layer, window):
        # Read actual child bounds after layout, including the outer bottom margin.
        # Never draw on a scrollbar, splitter handle or expanded control.
        for scroll in (window.input_scroll,window.result_scroll):
            obj = scroll.widget()
            if not obj.isVisibleTo(layer.parentWidget()):
                continue
            viewport = scroll.viewport()
            origin = viewport.mapTo(layer.parentWidget(),C.QPoint()) - layer.pos()
            if (scroll is window.input_scroll and window.generate_splitter.orientation()==Qt.Vertical
                    or origin.y()+viewport.height()<0):
                continue
            margins = obj.layout().contentsMargins()
            w = viewport.width()-margins.left()-margins.right()
            last = max((child.geometry().bottom()+1 for child in obj.children()
                        if isinstance(child,W.QWidget) and child.isVisibleTo(obj)),default=0)
            top = origin.y()+max(0,min(viewport.height(),obj.y()+last))
            if scroll.horizontalScrollBar().isVisible():
                top = origin.y()+scroll.height()
            free = min(layer.height(),layer.height()-top-3)
            if free<7:
                continue
            self.p.save()
            self.p.translate(origin.x()+margins.left(),0)
            self.p.setClipRect(Rect(0,layer.height()-free,w,free))
            self.footer(w,layer.height(),free,scroll is window.input_scroll)
            self.p.restore()

    def footer(self, w, h, free, main):
        if w<54:
            return
        y = h-2
        if not main or free<31 or w<242:
            depth = min(17,free-3)
            self.line(self.edge,1.5,(0,y-depth),(depth,y),(w-depth,y),(w,y-depth))
            if depth>=9 and w>165:
                self.stripe(14,y-depth, min(19,int(w/18)),8,6,1,self.edge,-1)
                self.stripe(w-68,y-9,4,9,13,8,self.edge)
                self.line(self.dim,3,(depth,y-2),(w*.65,y-2),(w*.65+6,y-8),(w-70,y-8))
            return
        mid = w/2
        inset = min(w*.22,155)
        lift = min(free-5,43)
        for _ in range(2):
            self.line(self.edge,1,(.5,y-lift),(.5,y-25),(14,y-11),(mid-inset,y-11),
                      (mid-inset+12,y),(mid,y))
            self.line(self.dim,5,(17,y-16),(mid-inset+5,y-16),(mid-inset+19,y-2))
            self.line(self.hot,2,(max(18,mid-inset-105),y-11),(mid-inset,y-11))
            self.stripe(mid-inset+26,y-18,int((inset-52)/7),10,7,1,self.edge,-1)
            self.stripe(23,y-26,min(9,int((mid-inset-23)/7)),6,7,1,self.edge,-1)
            self.p.translate(w,0)
            self.p.scale(-1,1)
        self.emblem(mid,y-29,38)


class Decoration(W.QWidget):
    """An unmanaged child clipped to its host, transparent to hit testing."""
    def __init__(self, obj, role, window):
        super().__init__(obj)
        self.role = role
        self.owner = window
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setFocusPolicy(Qt.NoFocus)
        obj.installEventFilter(self)
        if role=='footers':
            for scroll in (window.input_scroll,window.result_scroll):
                scroll.viewport().installEventFilter(self)
                scroll.widget().installEventFilter(self)
        self.fit(obj)

    def fit(self, obj):
        rect = obj.rect()
        if self.role=='footers':
            rect.setTop(max(0,rect.height()-56))
        self.setGeometry(rect)

    def eventFilter(self, obj, event):
        if not self.isHidden():
            kind = event.type()
            if kind in (C.QEvent.Resize,C.QEvent.Show):
                self.fit(self.parentWidget())
                self.update()
            elif kind in (C.QEvent.Move,C.QEvent.LayoutRequest,C.QEvent.FocusIn,C.QEvent.FocusOut):
                self.update()
        return False

    def paintEvent(self, event):
        obj = self.parentWidget()
        with G.QPainter(self) as painter:
            art = Trim(painter,self.owner.appearance_mode.currentData())
            w,h = self.width(),self.height()
            if self.role=='footers':
                art.footers(self,self.owner)
            elif self.role=='menu':
                art.menu(obj,w,h,self.owner)
            elif self.role in ('panel','result','page'):
                art.panel(obj,w,h,self.role)
            elif self.role=='dialog':
                art.rim(w,h,7)
                art.stripe(w-62,2,6,5,6,1,art.edge,-1)
            elif self.role=='notice':
                art.stripe(6,2,4,5,6,2,art.edge)
                art.stripe(w-37,h-7,4,5,6,2,art.edge)
            elif self.role=='header':
                art.header(obj,w,h)
            elif self.role=='editor':
                art.editor(obj,w,h)
            elif self.role=='action':
                art.action(obj,w,h)
            else:
                art.button(obj,w,h)


def attach(obj, role, window):
    layer = getattr(obj,'_velia_trim',None)
    if layer is None:
        layer = obj._velia_trim = Decoration(obj,role,window)
    layer.fit(obj)
    layer.raise_()
    layer.show()
    layer.update()


def decorate_controls(root, window):
    for obj in root.findChildren(W.QWidget):
        if isinstance(obj,(W.QPlainTextEdit,W.QTextEdit)):
            attach(obj,'editor',window)
        elif isinstance(obj,W.QPushButton) and not obj.objectName().startswith('server'):
            attach(obj,'action' if obj is window.generate_btn else 'button',window)
        elif obj.objectName() in ('panel','subpanel','videoSettings'):
            attach(obj,'result' if window.result_scroll.isAncestorOf(obj) else 'panel',window)


def apply(window, active):
    if not active:
        for layer in window.findChildren(Decoration):
            layer.hide()
        return
    attach(window.header_layout.parentWidget(),'header',window)
    attach(window.nav_scroll.widget(),'menu',window)
    attach(window.generate_scroll.widget(),'footers',window)
    attach(window.notice,'notice',window)
    for index in range(1,window.pages.count()):
        page = window.pages.widget(index)
        if isinstance(page,W.QScrollArea):
            attach(page.widget(),'page',window)
    decorate_controls(window,window)

