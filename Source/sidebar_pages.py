"""Sidebar pages; all modifications are delegated to the window's services."""
from PySide6 import QtCore,QtGui,QtWidgets
from components import label,panel,Disclosure
from model_combo import ModelCombo

def make_page(title,subtitle):
    outer=QtWidgets.QScrollArea();outer.setWidgetResizable(True);container=QtWidgets.QWidget();outer.setWidget(container)
    layout=QtWidgets.QVBoxLayout(container);layout.setContentsMargins(24,22,24,22);layout.setSpacing(12)
    layout.addWidget(label(title,'pageTitle'));note=label(subtitle,'minor');note.setWordWrap(True);layout.addWidget(note)
    return outer,layout

def build_pages(w):
    page,l=make_page('프로파일 관리','내부 프로파일의 표시 이름과 메모를 편집합니다.');w.pages.addWidget(page)
    w.profiles_list=QtWidgets.QListWidget();w.profiles_list.setMinimumHeight(230);l.addWidget(w.profiles_list)
    w.profile_details=QtWidgets.QPlainTextEdit();w.profile_details.setReadOnly(True);w.profile_details.setMaximumHeight(160);l.addWidget(w.profile_details)
    form=QtWidgets.QFormLayout();w.profile_name=QtWidgets.QLineEdit();w.profile_notes=QtWidgets.QPlainTextEdit();w.profile_notes.setMaximumHeight(72);form.addRow('표시 이름',w.profile_name);form.addRow('사용자 메모',w.profile_notes);l.addLayout(form)
    buttons=QtWidgets.QHBoxLayout();w.profile_apply=QtWidgets.QPushButton('현재 생성 화면에 적용');w.profile_save=QtWidgets.QPushButton('프로파일 저장');buttons.addWidget(w.profile_apply);buttons.addWidget(w.profile_save);l.addLayout(buttons);w.profiles_msg=label('','minor');w.profiles_msg.setWordWrap(True);l.addWidget(w.profiles_msg);l.addStretch()
    w.profiles_list.currentItemChanged.connect(w.profile_selected);w.profile_apply.clicked.connect(w.apply_profile);w.profile_save.clicked.connect(w.save_profile)

    from prompt_library_ui import LibraryController
    library_shell=QtWidgets.QWidget();library_layout=QtWidgets.QVBoxLayout(library_shell);library_layout.setContentsMargins(0,0,0,0);w.library_stack=QtWidgets.QStackedWidget();library_layout.addWidget(w.library_stack);w.library=LibraryController(w);w.external_library=LibraryController(w,external=True);w.library_stack.addWidget(w.library.page);w.library_stack.addWidget(w.external_library.page);w.library_switch=w.library.switch;w.external_library.switch.setCurrentIndex(1)
    def switch_library(i):
        w.library_stack.setCurrentIndex(i)
        for bar in (w.library.switch,w.external_library.switch):
            bar.blockSignals(True);bar.setCurrentIndex(i);bar.blockSignals(False)
        (w.external_library if i else w.library).refresh()
    w.library.switch.currentChanged.connect(switch_library);w.external_library.switch.currentChanged.connect(switch_library);w.pages.addWidget(library_shell)

    page,l=make_page('설정','작업을 마친 후 설정을 적용하세요. 서버 주소와 포트는 엔진을 중지한 후 변경할 수 있습니다.');w.settings_scroll=page
    title=l.takeAt(0).widget();title.hide();title.deleteLater();note=l.takeAt(0).widget();note.hide();note.deleteLater()
    l.setContentsMargins(24,8,24,22);w.settings_save=QtWidgets.QPushButton('설정 적용');w.pages.addWidget(page)
    from theme_manager import DEFAULT_PROFILES
    appearance_box=QtWidgets.QWidget();appearance_layout=QtWidgets.QVBoxLayout(appearance_box);appearance_layout.setContentsMargins(0,0,0,0);appearance_layout.setSpacing(8)
    appearance_layout.addWidget(label('외관 및 테마','heading'));appearance_layout.addWidget(label('테마와 UI 배율은 즉시 적용됩니다.','minor'))
    appearance_grid=QtWidgets.QGridLayout();appearance_grid.setHorizontalSpacing(12);appearance_grid.setVerticalSpacing(8);appearance_layout.addLayout(appearance_grid)
    w.theme_combo=QtWidgets.QComboBox();w.theme_combo.addItems(DEFAULT_PROFILES);w.theme_preview=QtWidgets.QLabel();appearance_grid.addWidget(label('색상 프로파일','minor'),0,0);appearance_grid.addWidget(w.theme_combo,0,1);appearance_grid.addWidget(w.theme_preview,0,2)
    w.appearance_mode=QtWidgets.QComboBox();w.appearance_mode.addItem('다크','dark');w.appearance_mode.addItem('라이트','light');w.gradient_check=QtWidgets.QCheckBox('그라데이션 사용');appearance_grid.addWidget(label('화면 모드','minor'),1,0);appearance_grid.addWidget(w.appearance_mode,1,1);appearance_grid.addWidget(w.gradient_check,1,2)
    w.scale_combo=QtWidgets.QComboBox()
    for scale in (100,110,125,150,175,200):w.scale_combo.addItem(str(scale)+'%',scale)
    w.scale_reset=QtWidgets.QPushButton('기본 배율');appearance_grid.addWidget(label('UI 배율','minor'),2,0);appearance_grid.addWidget(w.scale_combo,2,1);appearance_grid.addWidget(w.scale_reset,2,2)
    w.nav_position=QtWidgets.QComboBox();w.nav_position.addItem('왼쪽','left');w.nav_position.addItem('오른쪽','right');w.nav_position.addItem('상단','top');appearance_grid.addWidget(label('사이드 패널 위치','minor'),3,0);appearance_grid.addWidget(w.nav_position,3,1);appearance_grid.setColumnStretch(3,1)
    w.sidebar_mode=QtWidgets.QComboBox();w.sidebar_mode.addItem('아이콘 및 텍스트','full');w.sidebar_mode.addItem('아이콘만','icons');appearance_grid.addWidget(label('사이드 패널 표시 방식','minor'),4,0);appearance_grid.addWidget(w.sidebar_mode,4,1)
    w.sidebar_width=QtWidgets.QSpinBox();w.sidebar_width.setRange(160,420);w.sidebar_width.setSuffix(' px');appearance_grid.addWidget(label('사이드 패널 너비','minor'),5,0);appearance_grid.addWidget(w.sidebar_width,5,1)
    w.velia_label=label('테마','minor');w.velia_choice=QtWidgets.QComboBox();w.velia_choice.addItem('기본','default');w.velia_choice.addItem('벨리아','velia');appearance_grid.addWidget(w.velia_label,6,0);appearance_grid.addWidget(w.velia_choice,6,1);w.velia_label.hide();w.velia_choice.hide()
    top=QtWidgets.QHBoxLayout();top.addWidget(label('엔진 및 서버 설정','heading'));top.addStretch();top.addWidget(w.settings_save);l.addLayout(top)
    form=QtWidgets.QFormLayout();w.model_selector=ModelCombo();w.model_selector.addItem('등록된 모델 선택',None);w.settings_model=QtWidgets.QLineEdit();w.settings_server=QtWidgets.QLineEdit();w.settings_host=QtWidgets.QComboBox();w.settings_host.addItems(['127.0.0.1','localhost']);w.settings_port=QtWidgets.QSpinBox();w.settings_port.setRange(0,65535);w.settings_port.setSpecialValueText('자동');w.settings_default=QtWidgets.QComboBox();w.settings_output=QtWidgets.QLineEdit()
    def browse_row(edit,kind):
        box=QtWidgets.QWidget();h=QtWidgets.QHBoxLayout(box);h.setContentsMargins(0,0,0,0);h.addWidget(edit);b=QtWidgets.QPushButton('찾아보기');h.addWidget(b)
        def choose():
            if kind=='dir':value=QtWidgets.QFileDialog.getExistingDirectory(w,'폴더 선택',edit.text())
            else:value=QtWidgets.QFileDialog.getOpenFileName(w,'파일 선택',edit.text() or str(w.root/'models'),'파일 (*'+kind+')')[0]
            if value:
                edit.setText(value)
                if edit is w.settings_model:w._change_model_folder(value)
        b.clicked.connect(choose);return box
    form.addRow('사용 모델',w.model_selector);form.addRow('모델 폴더 경로',browse_row(w.settings_model,'dir'));w.settings_server.setReadOnly(True);form.addRow('내부 llama 서버',w.settings_server);form.addRow('서버 주소 (로컬 전용)',w.settings_host);form.addRow('포트 (0 = 자동)',w.settings_port);l.addLayout(form)
    l.addWidget(label('프로그램 설정','heading'));program_form=QtWidgets.QFormLayout();program_form.addRow('기본 프로파일',w.settings_default);program_form.addRow('결과 저장 폴더',browse_row(w.settings_output,'dir'));l.addLayout(program_form)
    from cpu_settings import CpuSettings
    w.cpu_settings=CpuSettings(w)
    l.addWidget(w.cpu_settings)
    l.addWidget(appearance_box)
    l.addWidget(label('보관함 표시 설정','heading'))
    w.prompt_dates_check=QtWidgets.QCheckBox('프롬프트 보관함 저장 일시 표시');l.addWidget(w.prompt_dates_check)
    w.trigger_dates_check=QtWidgets.QCheckBox('트리거 보관함 저장 일시 표시');l.addWidget(w.trigger_dates_check)
    w.vault_visibility=QtWidgets.QComboBox();w.vault_visibility.addItem('개별 설정 유지','individual');w.vault_visibility.addItem('상시 숨김','hidden');w.vault_visibility.addItem('숨기기 해제','shown');l.addWidget(label('보관함 내용 표시','minor'));l.addWidget(w.vault_visibility)
    l.addWidget(label('일반 옵션 및 진단','heading'))
    w.auto_copy_check=QtWidgets.QCheckBox('생성 결과 자동 복사');l.addWidget(w.auto_copy_check)
    w.completion_seconds=QtWidgets.QSpinBox();w.completion_seconds.setRange(1,60);w.completion_seconds.setSuffix('초');completion_form=QtWidgets.QFormLayout();completion_form.addRow('생성 완료 표시 유지시간',w.completion_seconds);l.addLayout(completion_form)
    w.show_profiles_check=QtWidgets.QCheckBox('프로파일 관리 메뉴 표시');w.show_logs_check=QtWidgets.QCheckBox('로그 메뉴 표시')
    w.resource_check=QtWidgets.QCheckBox('CPU 및 메모리 사용량 표시');l.addWidget(w.resource_check);monitor_form=QtWidgets.QFormLayout();w.resource_position=QtWidgets.QComboBox();w.resource_position.addItem('상단','top');w.resource_position.addItem('하단','bottom');w.resource_position.addItem('사이드 패널','side');monitor_form.addRow(label('리소스 표시 위치','minor'),w.resource_position);w.resource_style=QtWidgets.QComboBox();
    for title,key in [('박스형 게이지','box'),('실시간 그래프','graph')]:w.resource_style.addItem(title,key)
    monitor_form.addRow(label('표시 스타일','minor'),w.resource_style)
    w.resource_color=QtWidgets.QComboBox()
    for title,key in [('자동 색상','usage'),('시스템 모니터','system'),('클래식','classic'),('테마 연동','theme')]:w.resource_color.addItem(title,key)
    monitor_form.addRow(label('모니터 색상','minor'),w.resource_color);w.resource_interval=QtWidgets.QComboBox();
    for seconds in (1,2,3,4,5):w.resource_interval.addItem(str(seconds)+'초',seconds)
    monitor_form.addRow(label('갱신 주기','minor'),w.resource_interval);l.addLayout(monitor_form)
    benchmarks=QtWidgets.QHBoxLayout();w.benchmark_single_btn=QtWidgets.QPushButton('단일 모델 벤치마크');w.benchmark_multi_btn=QtWidgets.QPushButton('멀티모델 벤치마크');benchmarks.addWidget(w.benchmark_single_btn);benchmarks.addWidget(w.benchmark_multi_btn);benchmarks.addStretch();l.addLayout(benchmarks)
    w.benchmark_single_btn.clicked.connect(lambda:w._benchmark.open('single'));w.benchmark_multi_btn.clicked.connect(lambda:w._benchmark.open('multi'))
    w.diagnostics_check=QtWidgets.QCheckBox('상세 진단 로그 기록')
    w.expert_options=Disclosure('전문가용 고급 옵션');expert_layout=QtWidgets.QVBoxLayout(w.expert_options.body);expert_layout.setContentsMargins(4,4,4,4);expert_layout.addWidget(w.show_profiles_check);expert_layout.addWidget(w.show_logs_check);expert_layout.addWidget(w.diagnostics_check);w.library_settings_check=QtWidgets.QCheckBox('프롬프트 보관함 생성 설정 보기');expert_layout.addWidget(w.library_settings_check);l.addWidget(w.expert_options)
    from storage_ui import open_folder
    folders=QtWidgets.QHBoxLayout()
    for title,path in [('로그 폴더 열기',w.root/'Logs'),('벤치마크 결과 폴더 열기',w.root/'Benchmarks')]:
        button=QtWidgets.QPushButton(title);button.clicked.connect(lambda _checked=False,p=path:open_folder(p));folders.addWidget(button)
    l.addLayout(folders)
    l.addWidget(label('데이터 관리','heading'))
    note=label('백업에는 개인 입력과 프롬프트가 포함될 수 있습니다. 복원 시 기존 데이터가 교체되며 안전 백업을 만듭니다.','minor');note.setWordWrap(True);l.addWidget(note)
    row=QtWidgets.QHBoxLayout()
    for text,handler in [('사용자 데이터 백업',w.backup_user_data),('사용자 데이터 복원',w.restore_user_data),('이전 버전 데이터 가져오기',w.import_previous_data)]:
        button=QtWidgets.QPushButton(text);button.clicked.connect(handler);row.addWidget(button)
    l.addLayout(row);l.addWidget(label('바로가기 관리','heading'))
    hint=label('프로그램 폴더를 이동한 경우 바로가기를 다시 생성하거나 갱신하세요.','minor');hint.setWordWrap(True);l.addWidget(hint)
    row=QtWidgets.QHBoxLayout()
    for text,handler in [('바탕화면 바로가기 생성',w.create_desktop_shortcut),('바탕화면 바로가기 제거',w.remove_desktop_shortcut)]:
        button=QtWidgets.QPushButton(text);button.clicked.connect(handler);row.addWidget(button)
    l.addLayout(row)
    about=QtWidgets.QPushButton('프로그램 정보');about.clicked.connect(w.show_about);l.addWidget(about);license_button=QtWidgets.QPushButton('라이선스');license_button.clicked.connect(w.show_licenses);l.addWidget(license_button);w.settings_msg=label('','minor');w.settings_msg.setWordWrap(True);l.addWidget(w.settings_msg);l.addStretch();w.settings_save.clicked.connect(w.save_settings_ui)

    page,l=make_page('로그','현재 실행 세션의 로그를 표시합니다. 필요한 경우 직접 내보내세요.');w.pages.addWidget(page)
    row=QtWidgets.QHBoxLayout();w.logs_file=QtWidgets.QComboBox(w);w.logs_file.hide();w.logs_filter=QtWidgets.QComboBox();w.logs_filter.addItems(['전체','오류','일반','상세 진단']);w.logs_refresh=QtWidgets.QPushButton('새로고침');w.logs_open=QtWidgets.QPushButton('로그 내보내기');w.logs_copy=QtWidgets.QPushButton('전체 복사');w.logs_copy.clicked.connect(w.copy_logs);row.addWidget(w.logs_copy);row.addWidget(w.logs_filter);row.addWidget(w.logs_refresh);row.addWidget(w.logs_open);l.addLayout(row)
    w.logs_view=QtWidgets.QPlainTextEdit();w.logs_view.setReadOnly(True);l.addWidget(w.logs_view);w.logs_msg=label('','minor');w.logs_msg.setWordWrap(True);l.addWidget(w.logs_msg)
    w.logs_file.currentIndexChanged.connect(w.refresh_logs);w.logs_filter.currentIndexChanged.connect(w.refresh_logs);w.logs_refresh.clicked.connect(w.refresh_logs);w.logs_open.clicked.connect(w.open_logs)
