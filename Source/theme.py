STYLE = '''
QMainWindow, QWidget { background:#0d0c1b; color:#edeaf8; font-family:"Malgun Gothic"; font-size:10.5pt; }
QLabel { background:transparent; }
QFrame#header { background:#11101f; border-bottom:1px solid #302948; }
QFrame#sidebar { background:#151026; border-right:1px solid #302943; }
QFrame#panel { background:#171728; border:1px solid #35334e; border-radius:13px; }
QFrame#subpanel { background:#201c33; border:1px solid #39334f; border-radius:10px; }
QLabel#brand { color:#e3baff; font-size:20.25pt; font-weight:700; }
QLabel#subtitle { color:#aaa4c1; font-size:8.25pt; }
QLabel#heading { color:#f7f3ff; font-size:12.75pt; font-weight:700; }
QLabel#minor { color:#aaa4bd; font-size:9pt; }
QLabel#status { color:#d8c8f4; background:#211b32; border:1px solid #413957; border-radius:8px; padding:8px; }
QPushButton { background:#242235; color:#efebfa; border:1px solid #49435e; border-radius:8px; padding:8px 12px; }
QPushButton:hover { border:1px solid #9a62ef; background:#302648; }
QPushButton:disabled { color:#6b667b; background:#1b1929; border:1px solid #2e293b; }
QPushButton#primary { background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #6332e9,stop:1 #a337e8); color:white; font-size:12.75pt; font-weight:700; border:1px solid #a764ff; padding:12px; }
QPushButton#primary:disabled { color:#898395; background:#292338; border:1px solid #3a304b; }
QPushButton#nav { text-align:left; border:0; background:transparent; padding:12px; color:#d5d0e6; }
QPushButton#navActive { text-align:left; background:#32204f; border:1px solid #68438e; border-left:3px solid #be6aff; padding:11px; }
QPushButton#modelCard { text-align:left; background:#171726; border:1px solid #353146; border-radius:10px; padding:13px; font-weight:600; }
QPushButton#modelCard:checked { background:#241a3b; border:2px solid #9957f8; color:#f8eeff; }
QLineEdit,QPlainTextEdit,QComboBox,QTableWidget { background:#121321; border:1px solid #47415d; border-radius:8px; padding:7px; selection-background-color:#7440c6; }
QComboBox { min-height:22px; }
QTableWidget { gridline-color:#39334c; }
QHeaderView::section { background:#27243b; border:0; padding:7px; color:#d9d2e8; }
QTabBar::tab { background:#201e30; border:1px solid #4a435d; border-radius:9px; padding:10px 28px; margin-right:8px; }
QTabBar::tab:selected { background:#6530bd; border:1px solid #ad66ff; color:white; }
QScrollArea, QScrollArea > QWidget > QWidget { background:transparent; border:0; }
QScrollBar:vertical { background:#171424; width:9px; border-radius:4px; }
QScrollBar::handle:vertical { background:#5d4d79; border-radius:4px; min-height:25px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
'''

