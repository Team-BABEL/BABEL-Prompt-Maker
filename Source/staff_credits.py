"""Independent, silent Team BABEL credits."""
from PySide6 import QtCore, QtGui, QtWidgets
from babel_paths import RESOURCES

PRODUCT=RESOURCES/'credits_212'/'product_dark.png'
TEAM=RESOURCES/'credits_212'/'team_dark.png'
WATERMARK=RESOURCES/'credits_212'/'symbol.png'
CREDITS=[
 ('section','PROJECT LEADERSHIP'),
 ('role','Project Director & Producer'),('name','GrapePollapo'),
 ('role','Product Planning & Creative Direction'),('name','GrapePollapo'),
 ('section','DEVELOPMENT'),
 ('role','Software Architecture & Engineering'),('name','Team BABEL'),
 ('role','AI-Assisted Development'),('name','OpenAI Codex'),
 ('role','Technical Research & Documentation'),('name','ChatGPT'),
 ('role','Technical Review & Consultation'),('name','ChatGPT'),('name','Gemini'),('name','Grok'),
 ('section','DESIGN'),
 ('role','UI/UX Design & Art Direction'),('name','GrapePollapo'),
 ('role','Corporate Identity Design'),('name','GrapePollapo & ChatGPT'),
 ('role','Original Icon Design'),('name','Stranger things'),
 ('section','QUALITY ASSURANCE'),
 ('role','QA Director'),('name','GrapePollapo'),
 ('role','Official Testers'),('name','레리혼'),('name','틀리틀리딱딱'),('name','Stranger things'),
 ('section','PUBLISHING'),
 ('role','Release Management & Distribution'),('name','Team BABEL'),
 ('section','SPECIAL THANKS'),('name','All BABEL Testers & Users')]
class CreditsCanvas(QtWidgets.QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.product=QtGui.QPixmap(str(PRODUCT));self.team=QtGui.QPixmap(str(TEAM));self.symbol=QtGui.QPixmap(str(WATERMARK));self._credit_layer=None;self._layer_width=0;self._mark_size=None
        self.clock=QtCore.QElapsedTimer();self.clock.start()
        self.timer=QtCore.QTimer(self);self.timer.setTimerType(QtCore.Qt.PreciseTimer);self.timer.setInterval(16);self.timer.timeout.connect(self.update);self.timer.start()
        self.setMinimumSize(450,420)
        self._positions=[];y=0
        for kind,text in CREDITS:
            y+=46 if kind=='section' else 28 if kind=='role' else 7
            self._positions.append((kind,text,y))
            y+=40 if kind=='section' else 24 if kind=='role' else 36
        self.total=y+60
        self.speed=48.0
        self.scroll_start=3.4
        self.scroll_duration=(self.total+600)/self.speed
    def phase(self):
        t=self.clock.elapsed()/1000
        if t<self.scroll_start:return 'opening',t
        t-=self.scroll_start
        if t<(self.total+self.height())/self.speed:return 'credits',t
        t-=(self.total+self.height())/self.speed
        if t<4.5:return 'publishing',t
        return 'team',t-4.5
    def draw_logo(self,p,pix,opacity=1,team=False):
        p.save();p.setOpacity(max(0,min(1,opacity)))
        maxsize=QtCore.QSize(max(1,self.width()-70),max(1,self.height()-120))
        size=pix.size().scaled(maxsize,QtCore.Qt.KeepAspectRatio)
        x=(self.width()-size.width())//2;y=(self.height()-size.height())//2-(20 if team else 0)
        p.drawPixmap(QtCore.QRect(x,y,size.width(),size.height()),pix)
        p.restore()
    def credit_layer(self):
        if self._credit_layer is None or self._layer_width!=self.width():
            self._layer_width=self.width();layer=QtGui.QPixmap(max(1,self.width()),self.total+50);layer.fill(QtCore.Qt.transparent)
            p=QtGui.QPainter(layer);p.setRenderHint(QtGui.QPainter.Antialiasing)
            for kind,text,y in self._positions:
                font=QtGui.QFont('Pretendard');font.setPointSize(18 if kind=='section' else 11 if kind=='role' else 15)
                font.setWeight(QtGui.QFont.Bold if kind=='section' else QtGui.QFont.DemiBold if kind=='name' else QtGui.QFont.Medium)
                p.setFont(font);p.setPen(QtGui.QColor('#a86bff' if kind=='section' else '#55d8f8' if kind=='role' else '#ffffff'))
                p.drawText(QtCore.QRectF(20,y,self.width()-40,35),QtCore.Qt.AlignCenter,text)
            p.end();self._credit_layer=layer
        return self._credit_layer
    def watermark(self,p):
        size=QtCore.QSize(round(self.width()*.8),round(self.height()*.8))
        if self._mark_size!=size:
            self._mark_size=size;self._mark=self.symbol.scaled(size,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation)
        p.save();p.setOpacity(.10);p.drawPixmap((self.width()-self._mark.width())//2,(self.height()-self._mark.height())//2,self._mark);p.restore()
    def paintEvent(self,event):
        p=QtGui.QPainter(self);p.setRenderHint(QtGui.QPainter.Antialiasing);p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
        p.fillRect(self.rect(),QtGui.QColor('#08080d'))
        phase,t=self.phase()
        if phase=='opening':
            self.draw_logo(p,self.product,min(1,t/0.8,(self.scroll_start-t)/0.8))
        elif phase=='credits':
            self.watermark(p)
            p.save();p.setClipRect(self.rect().adjusted(0,12,0,-48))
            p.drawPixmap(QtCore.QPointF(0,self.height()-t*self.speed),self.credit_layer())
            p.restore()
        elif phase=='publishing':
            self.watermark(p)
            p.setOpacity(max(0,min(1,t/0.7,(4.5-t)/0.7)))
            font=QtGui.QFont('Pretendard',16,QtGui.QFont.DemiBold);p.setFont(font);p.setPen(QtGui.QColor('#ffffff'))
            p.drawText(self.rect().adjusted(30,0,-30,0),QtCore.Qt.AlignCenter|QtCore.Qt.TextWordWrap,'Developed and Published by Team BABEL')
        else:
            self.draw_logo(p,self.team,min(1,t/1.0),True)
            p.setOpacity(min(1,t/1.0));p.setPen(QtGui.QColor('#dddded'));p.setFont(QtGui.QFont('Pretendard',10))
            p.drawText(QtCore.QRectF(10,self.height()-78,self.width()-20,48),QtCore.Qt.AlignCenter,'Copyright © 2026 Team BABEL (팀 바벨탑).\nAll rights reserved.')
            if t>1 and self.timer.isActive():self.timer.stop()
        p.end()

class CreditsDialog(QtWidgets.QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowTitle('Staff Credits');self.setProperty('independentCredits',True)
        self.resize(720,720)
        self.setStyleSheet('QDialog, QWidget {background:#08080d;color:white;} QPushButton {background:#21172d;color:white;border:1px solid #9656dc;border-radius:5px;padding:6px 20px;} QPushButton:hover {background:#4a2665;}')
        lay=QtWidgets.QVBoxLayout(self);lay.setContentsMargins(0,0,0,10);self.canvas=CreditsCanvas(self);lay.addWidget(self.canvas,1)
        close=QtWidgets.QPushButton('닫기');close.clicked.connect(self.reject);lay.addWidget(close,0,QtCore.Qt.AlignHCenter)
    def closeEvent(self,event):
        self.canvas.timer.stop();super().closeEvent(event)
    def done(self,result):
        self.canvas.timer.stop();super().done(result)

