"""Offline product information and license viewer."""
import json
from pathlib import Path
from PySide6 import QtCore, QtGui, QtWidgets
from babel_paths import ROOT, RESOURCES
from version import APP_TITLE, VERSION, CONTACT, DEVELOPER_CREDIT, ICON_CREDIT
from theme_manager import icon, PALETTES


def _dialog(parent, title):
    d=QtWidgets.QDialog(parent);d.setWindowTitle(title);d.setWindowIcon(QtGui.QIcon(str(RESOURCES/'brand_210'/'BABEL.ico')));d.resize(760,620)
    return d


def show_about(parent):
    d=_dialog(parent,'프로그램 정보');layout=QtWidgets.QVBoxLayout(d)
    from staff_credits import CreditsDialog
    light=parent.appearance_mode.currentData()=='light'
    PRODUCT=RESOURCES/'credits_212'/('product_light.png' if light else 'product_dark.png')
    TEAM=RESOURCES/'credits_212'/('team_light.png' if light else 'team_dark.png')
    class TeamLogo(QtWidgets.QLabel):
        def mouseReleaseEvent(self,event):
            if event.button()==QtCore.Qt.LeftButton and self.rect().contains(event.position().toPoint()):
                current=getattr(d,'_staff_credits',None)
                if current is None:
                    current=CreditsDialog(d);d._staff_credits=current
                    try:current.exec()
                    finally:d._staff_credits=None;current.deleteLater()
                else:current.raise_();current.activateWindow()
            super().mouseReleaseEvent(event)
    row=QtWidgets.QHBoxLayout();row.setSpacing(18)
    for path,cls in ((PRODUCT,QtWidgets.QLabel),(TEAM,TeamLogo)):
        logo=cls();logo.setAlignment(QtCore.Qt.AlignCenter);logo.setMinimumSize(210,210);logo.setMaximumSize(280,245)
        logo.setStyleSheet('background:transparent;border:0;')
        logo.setPixmap(QtGui.QPixmap(str(path)).scaled(235,235,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation))
        if path==TEAM:logo.setCursor(QtCore.Qt.PointingHandCursor);logo.setToolTip('Staff Credits');logo.setAccessibleName('Staff Credits')
        row.addWidget(logo,1,QtCore.Qt.AlignCenter)
    layout.addLayout(row)
    separator=QtWidgets.QFrame();separator.setFrameShape(QtWidgets.QFrame.HLine);layout.addWidget(separator)
    title_row=QtWidgets.QHBoxLayout();title=QtWidgets.QLabel('BABEL Prompt Maker');title.setObjectName('pageTitle');title_row.setSpacing(10);title_row.addWidget(title,0,QtCore.Qt.AlignVCenter);version=QtWidgets.QLabel(VERSION);version.setFixedSize(64,26);version.setAlignment(QtCore.Qt.AlignCenter);version.setStyleSheet('border:1px solid #8b5cf6;border-radius:7px;padding:3px 10px;font-weight:600;');title_row.addWidget(version,0,QtCore.Qt.AlignVCenter);title_row.addStretch();layout.addLayout(title_row)
    subtitle=QtWidgets.QLabel('바벨 프롬프트 메이커');subtitle.setObjectName('heading');layout.addWidget(subtitle)
    info=QtWidgets.QLabel(f'Independent Software Project\nOperation Tower of Babel\nCopyright © 2026 Team BABEL (팀 바벨탑)\n{DEVELOPER_CREDIT}\n\n외부 구성 요소와 모델에는 각자의 라이선스가 적용됩니다.');info.setWordWrap(True);info.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse);layout.addWidget(info)
    contact_row=QtWidgets.QHBoxLayout();contact_row.addWidget(QtWidgets.QLabel('문의:'))
    email=QtWidgets.QLineEdit(CONTACT);email.setReadOnly(True);email.setObjectName('contactEmail');contact_row.addWidget(email,1)
    copy_button=QtWidgets.QPushButton('복사');copy_button.setObjectName('contactCopy')
    theme=parent.theme_combo.currentText() if hasattr(parent,'theme_combo') else 'Amethyst'
    copy_button.setIcon(icon('copy',PALETTES.get(theme,PALETTES['Amethyst'])[6]));contact_row.addWidget(copy_button);layout.addLayout(contact_row)
    timer=QtCore.QTimer(d);timer.setSingleShot(True);timer.setInterval(2000);timer.timeout.connect(lambda:copy_button.setText('복사'))
    def copy_contact():
        QtWidgets.QApplication.clipboard().setText(CONTACT);copy_button.setText('복사 완료');timer.start()
    copy_button.clicked.connect(copy_contact);layout.addSpacing(12)
    button=QtWidgets.QPushButton('닫기');button.clicked.connect(d.accept);layout.addWidget(button);d.exec()


def _read(rel):
    if not rel:return '라이선스 원문 또는 허가 범위가 아직 확인되지 않았습니다.'
    path=(ROOT/rel).resolve()
    if ROOT.resolve() not in path.parents:return '잘못된 라이선스 경로입니다.'
    try:return path.read_text(encoding='utf-8-sig')
    except (OSError,UnicodeError) as exc:return '라이선스 파일을 열 수 없습니다: '+str(path)+'\n'+str(exc)


def show_licenses(parent):
    d=_dialog(parent,'라이선스');outer=QtWidgets.QVBoxLayout(d);tabs=QtWidgets.QTabWidget();outer.addWidget(tabs)
    own=QtWidgets.QWidget();own_layout=QtWidgets.QVBoxLayout(own);language=QtWidgets.QComboBox();language.addItems(['한국어','English']);own_layout.addWidget(language)
    intro=QtWidgets.QLabel('자체 소스 코드: GPL-3.0 / 별도 지정 브랜드 자산 및 제3자 구성 요소: 각 권리·라이선스 적용\n문의: '+CONTACT);intro.setWordWrap(True);intro.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse);own_layout.addWidget(intro)
    text=QtWidgets.QPlainTextEdit();text.setReadOnly(True);own_layout.addWidget(text);language.currentIndexChanged.connect(lambda i:text.setPlainText(_read('LICENSE.ko.txt' if i==0 else 'LICENSE.txt')));text.setPlainText(_read('LICENSE.ko.txt'));tabs.addTab(own,'BPM 사용자 라이선스')
    try:components=json.loads((ROOT/'licenses'/'manifest.json').read_text(encoding='utf-8-sig'))['components']
    except (OSError,ValueError,KeyError,TypeError):components=[]
    page=QtWidgets.QWidget();layout=QtWidgets.QVBoxLayout(page)
    note=QtWidgets.QLabel('구성 요소 및 개별 라이선스 안내\nBABEL Prompt Maker는 오픈소스 소프트웨어 및 제3자 구성 요소를 기반으로 개발되었습니다. 각 구성 요소의 저작권 및 지식재산권은 해당 제작자와 정당한 권리자에게 귀속되며, 각각의 개별 라이선스가 적용됩니다. BPM 사용자 라이선스는 해당 구성 요소의 개별 라이선스에서 보장하는 권리를 제한하지 않습니다. 구성 요소별 라이선스 전문, 저작권 고지 및 관련 출처는 아래 목록과 프로그램에 포함된 licenses 디렉터리에서 확인할 수 있습니다.');note.setWordWrap(True);layout.addWidget(note)
    listing=QtWidgets.QListWidget();layout.addWidget(listing)
    detail=QtWidgets.QTextBrowser();detail.setOpenExternalLinks(True);detail.setMaximumHeight(150);layout.addWidget(detail)
    source=QtWidgets.QPlainTextEdit();source.setReadOnly(True);layout.addWidget(source)
    for item in components:
        if not item.get('external_model'):
            row=QtWidgets.QListWidgetItem(item['name']+' — '+item['version']+' — '+item['license']);row.setData(QtCore.Qt.ItemDataRole.UserRole,item);listing.addItem(row)
    def selected(current,previous):
        if not current:return
        from html import escape
        item=current.data(QtCore.Qt.ItemDataRole.UserRole);url=item.get('source_url','');link=('<a href="'+escape(url,quote=True)+'">'+escape(url)+'</a>') if url else '없음'
        detail.setHtml('<b>'+escape(item['name'])+'</b><br>'+escape(item['license'])+'<br>'+escape(item.get('copyright','원문 참조'))+'<br>'+escape(item['obligations'])+'<br>출처: '+link)
        source.setPlainText(_read(item.get('license_path','')))
    listing.currentItemChanged.connect(selected)
    if listing.count():listing.setCurrentRow(0)
    tabs.addTab(page,'구성 요소')
    for title,path in [('외부 모델 라이선스','licenses/EXTERNAL_MODELS.txt'),('제3자 고지','THIRD_PARTY_NOTICES.txt'),('LGPL 소스 및 권리 안내','licenses/LGPL_SOURCE_INFO.txt')]:
        page=QtWidgets.QPlainTextEdit();page.setReadOnly(True);page.setPlainText(_read(path));tabs.addTab(page,title)
    close=QtWidgets.QPushButton('닫기');close.clicked.connect(d.accept);outer.addWidget(close);d.exec()
