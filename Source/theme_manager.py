"""Single palette-driven QSS and bundled, redistributable icon/font resources."""
from pathlib import Path
import re
from PySide6 import QtCore,QtGui,QtSvg

from babel_paths import RESOURCES
ROOT=RESOURCES
_FONT_CACHE=None
PALETTES={
 'Amethyst':('#100E18','#171322','#201A2C','#382D49','#A47AEB','#35244D','#EEE8F8','#9C90B0'),
 'Obsidian':('#101113','#17181B','#202226','#35373D','#E0E2E8','#303238','#F2F2F4','#999DA7'),
 'Midnight Blue':('#0C1422','#111D2E','#18263A','#2B3E58','#639DF5','#203A5D','#E6EFFF','#8DA2BD'),
 'Jade':('#0D1715','#13201D','#1A2B26','#30453E','#66C6A3','#21463A','#E3F3EC','#8DA99E'),
 'Copper':('#181411','#211B17','#2B231E','#493A30','#D5A06D','#493326','#F3E9DF','#B09C8B'),
 'Rose':('#1B1117','#261820','#30202A','#503444','#EB8DB7','#50263B','#FAE8F1','#B89AA9'),
 'Ocean':('#0D171A','#122125','#1A2B30','#2D454C','#64BCCD','#1E444C','#E4F3F5','#8BA6AC')}

DEFAULT_PROFILES=tuple(PALETTES)
PALETTES['Velia']=('#17151D','#211D29','#292431','#493D50','#ED3975','#512239','#F2EDF5','#B4A6BB')
VELIA_LIGHT=('#F4F0F5','#E9E3ED','#FDFBFD','#CFC3D2','#D92E68','#F5D5E3','#302633','#756779')
VELIA_SECONDARY='#A85B83'

def palette(name,mode='dark'):
 if name=='Velia' and mode=='light':return VELIA_LIGHT
 colors=PALETTES[name]
 if mode!='light':return colors
 accent=QtGui.QColor(colors[4]).darker(165).name();select=QtGui.QColor(colors[4]).lighter(180).name()
 return ('#F4F5F8','#E8EBF0','#FFFFFF','#AEB8C5',accent,select,'#18212C','#4C5B6B')

def stylesheet(name,scale=100,mode='dark',gradient=False):
 bg,side,card,border,accent,select,text,muted=palette(name,mode)
 end=QtGui.QColor(accent).lighter(150).name() if mode=='light' else QtGui.QColor(accent).darker(150).name()
 if name=='Velia':end=accent
 arrow=(ROOT/'icons'/('chevron-down-'+('light' if mode=='light' else 'dark')+'.svg')).as_posix()
 check=(ROOT/'icons'/'check-white.svg').as_posix()
 primary=f'qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {select},stop:1 {end})' if gradient else select
 css=f"""
 QWidget {{background:{bg};color:{text};font-family:'Pretendard','Malgun Gothic';font-size:12pt;}}
 QLabel {{background:transparent;}} QFrame#header,QFrame#sidebar {{background:{side};border:1px solid {border};}}
 QLabel#ciBrand {{background:transparent;}}
 QWidget#headerControls {{background:transparent;}}
 QFrame#panel,QFrame#subpanel,QGroupBox {{background:{card};border:1px solid {border};border-radius:8px;padding:6px;}}
 QGroupBox#videoSettings {{border:0;padding:4px;}}
 QLabel#brand {{font-size:19.5pt;font-weight:700;color:{text};}} QLabel#heading {{font-size:13.5pt;font-weight:600;}}
 QLabel#pageTitle {{font-size:18pt;font-weight:600;}}
 QLabel#cardIcon {{color:{accent};font-size:10pt;}} QLabel#cardTitle {{font-size:12pt;font-weight:600;}}
 QLabel#subtitle,QLabel#minor {{color:{muted};font-size:9.75pt;}}
 QPushButton {{background:{card};border:1px solid {border};border-radius:7px;padding:8px 12px;font-weight:500;}}
 QPushButton:hover {{background:{select};border-color:{accent};}} QPushButton:pressed {{background:{border};}}
 QPushButton:disabled {{color:{muted};background:{side};}} QPushButton#primary {{background:{primary};border:1px solid {accent};font-size:12pt;font-weight:600;}}
 QPushButton#generateError {{background:#B91C1C;color:#FFFFFF;border:1px solid #7F1D1D;font-weight:600;}} QPushButton#generateError:disabled {{background:#B91C1C;color:#FFFFFF;}} QFrame#generationError {{border:1px solid #B91C1C;border-radius:6px;}}
 QPushButton#generationCancel:enabled {{background:#B91C1C;color:#FFFFFF;border:1px solid #7F1D1D;font-weight:700;}} QPushButton#generateSuccess {{background:#15803D;color:#FFFFFF;border:1px solid #166534;font-weight:700;}}
 QPushButton#primary[generateAction="true"], QPushButton#generateSuccess[generateAction="true"], QPushButton#generateError[generateAction="true"] {{font-size:14pt;font-weight:700;}}
 QPushButton#serverOnline {{background:#15803D;color:white;border:1px solid #166534;font-weight:700;}} QPushButton#serverOffline {{background:#B91C1C;color:white;border:1px solid #7F1D1D;font-weight:700;}} QPushButton#serverTransition, QPushButton#serverTransition:disabled {{background:#EAB308;color:#191919;border:1px solid #A16207;font-weight:700;}}
 QPushButton#nav {{text-align:left;background:transparent;border:0;}} QPushButton#navActive,QPushButton#modelCard:checked {{text-align:left;background:{primary};border:1px solid {accent};}}
 QLineEdit,QPlainTextEdit,QTextEdit,QComboBox,QSpinBox,QDoubleSpinBox,QListWidget,QTableWidget,QMenu {{background:{card};border:1px solid {border};border-radius:6px;padding:6px;selection-background-color:{select};}}
 QLineEdit,QPlainTextEdit,QTextEdit {{selection-background-color:{accent};selection-color:{'#FFFFFF' if QtGui.QColor(accent).lightness()<128 else '#111111'};}}
 QComboBox {{padding-right:30px;}} QComboBox::drop-down {{subcontrol-origin:padding;subcontrol-position:top right;width:24px;border:0;background:transparent;}} QComboBox::down-arrow {{image:url('{arrow}');width:14px;height:14px;}}
 QLineEdit:focus,QPlainTextEdit:focus,QTextEdit:focus,QComboBox:focus {{border:1px solid {accent};}}
 QAbstractItemView {{background:{card};selection-background-color:{select};color:{text};}}
 QHeaderView::section {{background:{side};border:0;padding:7px;color:{text};}}
 QTabBar::tab {{background:{card};border:1px solid {border};border-radius:7px;padding:9px 20px;}} QTabBar::tab:selected {{background:{select};border-color:{accent};}}
 QCheckBox::indicator,QRadioButton::indicator {{width:15px;height:15px;border:1px solid {border};border-radius:3px;background:{card};}}
 QCheckBox::indicator:checked {{background:#15803D;border:1px solid #166534;image:url('{check}');}} QCheckBox::indicator:checked:disabled {{background:#718078;border-color:#59645e;}} QRadioButton::indicator:checked {{background:{accent};}}
 QScrollArea,QScrollArea > QWidget > QWidget {{background:transparent;border:0;}}
 QScrollBar:vertical {{background:{side};width:10px;}} QScrollBar::handle:vertical {{background:{border};min-height:25px;border-radius:5px;}}
 QToolTip,QDialog,QMessageBox {{background:{card};color:{text};border:1px solid {border};}}
 QSplitter::handle {{background:{border};}} QSlider::groove:horizontal {{background:{border};height:4px;}} QSlider::sub-page:horizontal {{background:{accent};height:6px;border-radius:3px;}} QSlider::add-page:horizontal {{background:{border};height:6px;border-radius:3px;}} QSlider::handle:horizontal {{background:{accent};border:1px solid {text};width:18px;margin:-7px 0;border-radius:9px;}} QSlider::handle:horizontal:disabled {{background:{muted};border-color:{border};}}
 """
 if name=='Velia':
  css+=f"""
  QFrame#panel,QFrame#subpanel,QGroupBox,QDialog,QMessageBox {{background:{side};}}
  QFrame#panel,QFrame#subpanel {{border-color:transparent;border-radius:0;}}
  QFrame#panel > QLabel,QFrame#subpanel > QLabel,QMessageBox QLabel {{background:transparent;}}
  QPushButton#nav:hover,QPushButton#navActive:hover,QToolButton:hover {{background:{select};color:{text};}}
  QPushButton#primary:disabled,QComboBox:disabled,QToolButton:disabled {{background:{side};color:{muted};border-color:{border};}}
  QCheckBox::indicator:checked:enabled {{background:{accent};border-color:{VELIA_SECONDARY};}}
  QAbstractItemView,QLineEdit,QPlainTextEdit,QTextEdit,QTableWidget {{selection-background-color:{select};selection-color:{text};}}
  QScrollBar:horizontal {{background:{side};}} QScrollBar::handle:horizontal {{background:{border};}}
  QScrollBar::handle:hover,QSplitter::handle:hover {{background:{VELIA_SECONDARY};}}
  QSlider::sub-page:horizontal:disabled {{background:{muted};}}
  QToolTip {{border-color:{VELIA_SECONDARY};}}
  """
 return re.sub(r'(?<![\w.#])(-?\d+(?:\.\d+)?)(pt|px)',lambda m:f'{float(m.group(1))*scale/100:g}{m.group(2)}',css)

def load_fonts():
 global _FONT_CACHE
 if _FONT_CACHE is not None:return dict(_FONT_CACHE)
 result={}
 for name in ('Pretendard-Medium.otf','Pretendard-SemiBold.otf'):
  QtGui.QFontDatabase.addApplicationFont(str(ROOT/'fonts'/name))
 for key,path in [('ui','Pretendard-Regular.otf'),('mono','JetBrainsMono-Regular.ttf')]:
  fid=QtGui.QFontDatabase.addApplicationFont(str(ROOT/'fonts'/path));families=QtGui.QFontDatabase.applicationFontFamilies(fid) if fid>=0 else []
  result[key]=families[0] if families else None
 _FONT_CACHE=result;return dict(result)

def icon(name,color):
 path=ROOT/'icons'/(name+'.svg')
 if not path.is_file():return QtGui.QIcon()
 data=path.read_text(encoding='utf8').replace('currentColor',color)
 renderer=QtSvg.QSvgRenderer(QtCore.QByteArray(data.encode('utf8')));pix=QtGui.QPixmap(20,20);pix.fill(QtCore.Qt.GlobalColor.transparent)
 painter=QtGui.QPainter(pix);renderer.render(painter);painter.end();return QtGui.QIcon(pix)

class LogHighlighter(QtGui.QSyntaxHighlighter):
 def __init__(self,document):
  super().__init__(document);self.mode='dark'
 def highlightBlock(self,text):
  light=self.mode=='light';color=('#A21B1B' if light else '#F87171') if any(x in text.lower() for x in ('[오류]','error','exception','traceback','critical')) else ('#805000' if light else '#FBBF24') if 'warning' in text.lower() else ('#176838' if light else '#4ADE80') if '[info]' in text.lower() else None
  if color:
   fmt=QtGui.QTextCharFormat();fmt.setForeground(QtGui.QColor(color));self.setFormat(0,len(text),fmt)
