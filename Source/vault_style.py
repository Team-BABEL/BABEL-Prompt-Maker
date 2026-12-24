"""Shared vault model badges and profile-aware selection styles."""
from PySide6 import QtCore,QtWidgets
from theme_manager import palette,PALETTES
from gui_layout import MODELS

COLORS={'qwen_image':'#008B83','minimax_h3':'#CE7820','minimax_image':'#CE7820','z_image':'#B74778','flux':'#8055CC','sdxl':'#3285C8','pony':'#CF5360','wan':'#639B35'}
NAMES={key:value[0] for key,value in MODELS.items()}
NAMES.update(pony='Pony Diffusion',sdxl='SDXL 1.0',wan='WAN')
ALIASES={key.casefold():key for key in NAMES}
for key,name in NAMES.items():ALIASES[name.casefold()]=key
ALIASES.update({'pony':'pony','pony diffusion v6 xl':'pony','sdxl':'sdxl','qwen-image':'qwen_image','z-image':'z_image','minimax image':'minimax_image','minimax h3':'minimax_h3'})
def model_style(value):
 raw=value if isinstance(value,str) else '';key=ALIASES.get(raw.strip().casefold());return (NAMES[key],COLORS.get(key,'#64748B')) if key else (raw or '미분류','#64748B')
def model_badge(value):
 name,color=model_style(value);badge=QtWidgets.QLabel(name);badge.setObjectName('vaultModelBadge');badge.setToolTip(name);badge.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter);badge.setFixedHeight(26);badge.setSizePolicy(QtWidgets.QSizePolicy.Policy.Maximum,QtWidgets.QSizePolicy.Policy.Fixed);badge.setStyleSheet('QLabel#vaultModelBadge {color:white;background:'+color+';border:0;border-radius:11px;padding:2px 7px;font-weight:600;}');return badge
def selection_color(w):
 name=w.theme_combo.currentText() if hasattr(w,'theme_combo') else 'Amethyst';mode=w.appearance_mode.currentData() if hasattr(w,'appearance_mode') else 'dark'
 name=name if name in PALETTES else 'Amethyst'
 if name=='Velia':return palette(name,mode)[5]
 if mode=='light':
  accent=PALETTES[name][4].lstrip('#');rgb=[int(accent[i:i+2],16) for i in (0,2,4)];return '#'+''.join(f'{round(255*.68+c*.32):02x}' for c in rgb)
 return palette(name,mode)[5]
def row_style(w,active):
 return 'QWidget#libraryRow {background:'+ (selection_color(w) if active else 'transparent') +';border:0;border-radius:6px;} QWidget#libraryRow QCheckBox,QWidget#libraryRow QToolButton {background:transparent;border:0;}'
def table_style(w):
 color=selection_color(w);name=w.theme_combo.currentText() if hasattr(w,'theme_combo') else 'Amethyst';mode=w.appearance_mode.currentData() if hasattr(w,'appearance_mode') else 'dark';text=palette(name if name in PALETTES else 'Amethyst',mode)[6];return 'QTableWidget#vaultTable {gridline-color:transparent;show-decoration-selected:1;} QTableWidget#vaultTable::item {border:0;padding:4px;background:transparent;} QTableWidget#vaultTable::item:selected {background:'+color+';color:'+text+';outline:0;} QTableWidget#vaultTable QCheckBox {background:transparent;border:0;} QTableWidget#vaultTable QHeaderView::section {border:0;border-right:1px solid '+palette(name if name in PALETTES else 'Amethyst',mode)[3]+';padding:4px;font-weight:600;text-align:left;}'


def header_style(w):
 name=w.theme_combo.currentText() if hasattr(w,'theme_combo') else 'Amethyst'
 mode=w.appearance_mode.currentData() if hasattr(w,'appearance_mode') else 'dark'
 colors=palette(name if name in PALETTES else 'Amethyst',mode)
 return ('QHeaderView {background:'+colors[1]+';border:0;}'
         ' QHeaderView::section {background:'+colors[1]+';color:'+colors[6]+';border:0;border-right:1px solid '+colors[3]+';padding:4px;font-weight:600;}')
