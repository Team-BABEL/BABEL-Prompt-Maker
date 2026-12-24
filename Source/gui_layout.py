from version import APP_NAME, VERSION
from multi_preset_combo import MultiPresetCombo
from PySide6 import QtCore,QtGui,QtWidgets

class QwenModeButtons(QtWidgets.QWidget):
 currentIndexChanged=QtCore.Signal(int)
 def __init__(self,parent=None):
  super().__init__(parent);self._items=[];self._index=-1;self._group=QtWidgets.QButtonGroup(self);self._group.setExclusive(True);self._layout=QtWidgets.QHBoxLayout(self);self._layout.setContentsMargins(0,0,0,0);self._layout.setSpacing(4)
 def addItem(self,text,data):
  index=len(self._items);button=QtWidgets.QPushButton(text);button.setCheckable(True);button.setSizePolicy(QtWidgets.QSizePolicy.Policy.Maximum,QtWidgets.QSizePolicy.Policy.Fixed);self._layout.addWidget(button);self._group.addButton(button,index);button.clicked.connect(lambda checked,i=index:self.setCurrentIndex(i));self._items.append((data,button))
  if self._index<0:self.setCurrentIndex(0)
 def setCurrentIndex(self,index):
  if not 0<=index<len(self._items):return
  changed=index!=self._index;self._index=index
  for i,(_,b) in enumerate(self._items):
   b.setChecked(i==index);b.setObjectName('primary' if i==index else '');b.style().unpolish(b);b.style().polish(b)
  if changed:self.currentIndexChanged.emit(index)
 def currentIndex(self):return self._index
 def currentData(self):return self._items[self._index][0] if self._index>=0 else None
 def findData(self,value):return next((i for i,(data,_) in enumerate(self._items) if data==value),-1)
from babel_paths import RESOURCES
from components import label,panel,ModelCard,Disclosure
from theme import STYLE

MODELS={
 'qwen_image':('Qwen-Image','일반 생성 · 이미지 편집'),
 'flux':('FLUX','자연어 중심 · 정교한 묘사'),
 'sdxl':('SDXL 1.0','자연어 + 태그 · 네거티브 지원'),
 'z_image':('Z-Image','상세 자연어 · Base / Turbo'),
 'pony':('Pony Diffusion V6 XL','score · source · rating 태그'),
 'minimax_image':('MiniMax Image','자연어 · 참조 이미지'),
 'minimax_h3':('MiniMax H3','영상 · 카메라 · 음향'),
 'wan_video':('WAN Video','영상 · 자연어 프롬프트'),
 'ltx_video':('LTX Video','영상 · 자연어 프롬프트')}

def build(w):
 w.setStyleSheet(STYLE);w.resize(1540,970);w.setMinimumSize(min(760, max(660, min(s.availableGeometry().width() for s in QtWidgets.QApplication.screens()) - 38)),560)
 central=QtWidgets.QWidget();w.setCentralWidget(central);outer=QtWidgets.QVBoxLayout(central);w.outer_layout=outer;outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
 from velia_theme import BackgroundFrame
 header=BackgroundFrame('header');h=QtWidgets.QHBoxLayout(header);w.header_layout=h;h.setContentsMargins(22,1,20,1);h.setSpacing(16);outer.addWidget(header)
 from resource_widgets import ResourceView
 w.resource_status=ResourceView();w.resource_status.hide()
 w.brand_label=QtWidgets.QLabel();w.brand_label.setObjectName('ciBrand');w.brand_label.setAccessibleName('BABEL Prompt Maker · Team BABEL');ci=QtGui.QPixmap(str(RESOURCES/'BABEL-CI-05-mono.png'));w.brand_label.setPixmap(ci.scaled(250,66,QtCore.Qt.AspectRatioMode.KeepAspectRatio,QtCore.Qt.TransformationMode.SmoothTransformation));w.brand_label.setSizePolicy(QtWidgets.QSizePolicy.Policy.Maximum,QtWidgets.QSizePolicy.Policy.Preferred);h.addWidget(w.brand_label);h.addStretch(1);h.addWidget(w.resource_status)
 controls=QtWidgets.QWidget();controls.setObjectName('headerControls');controls.setSizePolicy(QtWidgets.QSizePolicy.Policy.Maximum,QtWidgets.QSizePolicy.Policy.Preferred);w.header_controls=controls;controls_layout=QtWidgets.QHBoxLayout(controls);controls_layout.setContentsMargins(0,0,0,0);w.velia_status=QtWidgets.QLabel();w.velia_status.hide();controls_layout.addWidget(w.velia_status)
 w.server_status=label('','status');w.server_status.hide()
 w.start_server_btn=QtWidgets.QPushButton('서버 시작');w.stop_server_btn=QtWidgets.QPushButton('서버 종료');controls_layout.addWidget(w.start_server_btn);controls_layout.addWidget(w.stop_server_btn);w.stop_server_btn.hide();h.addWidget(controls)
 w.notice=QtWidgets.QFrame(central);w.notice.setObjectName('noticeBanner');notice_layout=QtWidgets.QHBoxLayout(w.notice);notice_layout.setContentsMargins(16,4,16,4);w.notice_image=QtWidgets.QLabel();w.notice_image.hide();notice_layout.addWidget(w.notice_image);w.notice_text=label('');w.notice_text.setWordWrap(True);notice_layout.addWidget(w.notice_text,1);w.notice_close=QtWidgets.QPushButton('확인');notice_layout.addWidget(w.notice_close);w.notice_close.clicked.connect(w.notice.hide);w.notice.hide()
 main=QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal);w.main_layout=main;main.setChildrenCollapsible(False);outer.addWidget(main,1)
 side=BackgroundFrame('sidebar');w.sidebar=side;side.setMinimumWidth(64);side.setMaximumWidth(420);side_layout=QtWidgets.QVBoxLayout(side);w.sidebar_layout=side_layout;side_layout.setContentsMargins(0,0,0,0);nav_scroll=QtWidgets.QScrollArea();nav_scroll.setWidgetResizable(True);nav_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded);nav_content=QtWidgets.QWidget();nav_scroll.setWidget(nav_content);side_layout.addWidget(nav_scroll);s=QtWidgets.QBoxLayout(QtWidgets.QBoxLayout.Direction.TopToBottom,nav_content);w.nav_content_layout=s;s.setContentsMargins(10,20,10,18);s.setSpacing(5);main.addWidget(side);w.nav_scroll=nav_scroll
 w.nav_buttons={}
 for key,title in [('image','이미지 프롬프트'),('video','영상 프롬프트'),('profiles','▣   프로파일 관리'),('library','▤   프롬프트 보관함'),('triggers','트리거 보관함'),('logs','≡   로그'),('settings','⚙   설정')]:
  b=QtWidgets.QPushButton(title);b.setObjectName('navActive' if key=='image' else 'nav');w.nav_buttons[key]=b;b.clicked.connect(lambda checked=False,k=key:w.navigate(k));s.addWidget(b)
 s.addStretch();w.product_logo=QtWidgets.QLabel();w.product_logo.setPixmap(QtGui.QIcon(str(RESOURCES/'brand_210'/'BABEL.ico')).pixmap(48,48));s.addWidget(w.product_logo);w.sidebar_brand=label('BABEL Prompt Maker', 'heading');w.sidebar_brand.setWordWrap(True);s.addWidget(w.sidebar_brand);w.sidebar_subtitle=label(VERSION,'subtitle');s.addWidget(w.sidebar_subtitle)
 scroll=QtWidgets.QScrollArea();w.generate_scroll=scroll;scroll.setWidgetResizable(True);w.pages=QtWidgets.QStackedWidget();main.addWidget(w.pages);w.pages.addWidget(scroll);content=QtWidgets.QWidget();content.setMinimumWidth(0);scroll.setWidget(content);vl=QtWidgets.QVBoxLayout(content);vl.setContentsMargins(16,16,16,18);vl.setSpacing(12)
 w.generation_error=QtWidgets.QFrame();w.generation_error.setObjectName('generationError');error_row=QtWidgets.QHBoxLayout(w.generation_error);w.generation_error_text=label('');w.generation_error_text.setWordWrap(True);error_row.addWidget(w.generation_error_text,1);w.generation_error_detail=QtWidgets.QPushButton('로그 자세히 보기');error_row.addWidget(w.generation_error_detail);vl.addWidget(w.generation_error);w.generation_error.hide()
 w.tabs=QtWidgets.QTabBar();w.tabs.setExpanding(False);w.tabs.addTab('이미지');w.tabs.addTab('영상  (MiniMax H3)');vl.addWidget(w.tabs);w.tabs.hide()
 split=QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal);w.generate_splitter=split;split.setChildrenCollapsible(False);vl.addWidget(split,1)
 left_scroll=QtWidgets.QScrollArea();left_scroll.setWidgetResizable(True);left_content=QtWidgets.QWidget();left_scroll.setWidget(left_content);columns=QtWidgets.QVBoxLayout(left_content);columns.setContentsMargins(0,0,7,0);columns.setSpacing(14);split.addWidget(left_scroll)
 right_scroll=QtWidgets.QScrollArea();right_scroll.setWidgetResizable(True);right_content=QtWidgets.QWidget();right_scroll.setWidget(right_content);result_work=QtWidgets.QVBoxLayout(right_content);result_work.setContentsMargins(7,0,0,0);result_work.setSpacing(10);split.addWidget(right_scroll);split.setSizes([800,600]);w.input_scroll=left_scroll;w.result_scroll=right_scroll
 modelpanel=panel();w.modelpanel=modelpanel;modelpanel.setMinimumWidth(0);modelpanel.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred,QtWidgets.QSizePolicy.Policy.Maximum);ml=QtWidgets.QVBoxLayout(modelpanel);ml.setContentsMargins(8,10,8,10);ml.setSpacing(7);columns.addWidget(modelpanel,0);columns.setAlignment(modelpanel,QtCore.Qt.AlignmentFlag.AlignTop)
 w.model_heading=label('생성 모델 선택  (이미지)','heading');ml.addWidget(w.model_heading)
 w.generator=QtWidgets.QComboBox();w.profile=QtWidgets.QComboBox();model_row=QtWidgets.QBoxLayout(QtWidgets.QBoxLayout.Direction.LeftToRight);w.model_row=model_row;model_column=QtWidgets.QVBoxLayout();model_column.addWidget(label('생성 모델','minor'));model_column.addWidget(w.generator);profile_column=QtWidgets.QVBoxLayout();profile_column.addWidget(label('프로파일','minor'));profile_column.addWidget(w.profile);model_row.addLayout(model_column,1);model_row.addLayout(profile_column,1);ml.addLayout(model_row);w.workflow=QtWidgets.QComboBox();w.mode=QtWidgets.QComboBox();w.mode.addItems(['T2VA','I2VA','FL2VA','L2VA','reference'])
 w.video_task_box=QtWidgets.QWidget();video_task_row=QtWidgets.QHBoxLayout(w.video_task_box);video_task_row.setContentsMargins(0,0,0,0);video_task_row.addWidget(label('영상 입력 방식','minor'));w.video_task_mode=QtWidgets.QComboBox();w.video_task_mode.addItems(['T2V','I2V','FL2V']);video_task_row.addWidget(w.video_task_mode);w.video_pipeline=QtWidgets.QComboBox();video_task_row.addWidget(w.video_pipeline,1);ml.addWidget(w.video_task_box);w.video_task_box.hide()
 w.qwen_mode_box=QtWidgets.QWidget();qrow=QtWidgets.QHBoxLayout(w.qwen_mode_box);qrow.setContentsMargins(0,0,0,0);qrow.addWidget(label('Qwen-Image 모드','minor'));qrow.addStretch();w.qwen_mode=QwenModeButtons();w.qwen_mode.addItem('일반 생성','generation');w.qwen_mode.addItem('이미지 편집','edit');qrow.addWidget(w.qwen_mode);ml.addWidget(w.qwen_mode_box);w.qwen_mode_box.hide()
 w.model_cards={};w.card_group=QtWidgets.QButtonGroup(w);w.card_group.setExclusive(True)
 for key,(name,hint) in MODELS.items():
  card=ModelCard(name,hint);w.model_cards[key]=card;w.card_group.addButton(card);ml.addWidget(card);card.hide();card.clicked.connect(lambda checked=False,k=key:w.choose_card(k))
 ml.addStretch(1)
 work=QtWidgets.QVBoxLayout();w.input_work=work;work.setSpacing(10);work.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop);columns.addLayout(work,7)
 entry=panel();entry.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred,QtWidgets.QSizePolicy.Policy.Maximum);el=QtWidgets.QVBoxLayout(entry);w.entry_layout=el;el.setContentsMargins(15,14,15,14);el.setSpacing(8);work.addWidget(entry)
 entry_header=QtWidgets.QBoxLayout(QtWidgets.QBoxLayout.Direction.LeftToRight);w.entry_header=entry_header;entry_header.addWidget(label('프롬프트 입력','heading'));entry_header.addStretch();w.reset_prompt_btn=QtWidgets.QPushButton('↺ 프롬프트 초기화');entry_header.addWidget(w.reset_prompt_btn);el.addLayout(entry_header);w.reset_prompt_btn.clicked.connect(w.reset_prompt)
 mode_row=QtWidgets.QHBoxLayout();mode_row.addWidget(label('작업 모드','minor'));w.task_mode=QtWidgets.QComboBox();w.task_mode.addItem('자연어 → 프롬프트 (N2P)','n2p');w.task_mode.addItem('프롬프트 → 프롬프트 (P2P)','p2p');mode_row.addWidget(w.task_mode,1);el.addLayout(mode_row)
 w.p2p_inputs=QtWidgets.QWidget();p2p=QtWidgets.QFormLayout(w.p2p_inputs);p2p.addRow(label('기존 프롬프트를 선택한 모델의 형식으로 변환합니다. 수정 요청이 없으면 원본의 의미를 유지합니다.','minor'));p2p.setContentsMargins(0,0,0,0);w.p2p_source_model=QtWidgets.QComboBox();w.p2p_source_model.addItem('자동 (문법만 판별)','auto');
 for key,(name,_) in MODELS.items():w.p2p_source_model.addItem(name,key)
 w.p2p_source_model.addItem('Qwen Image Edit','qwen_image_edit');p2p.addRow('원본 생성 모델',w.p2p_source_model);w.p2p_modality=QtWidgets.QComboBox();w.p2p_modality.addItem('이미지','image');w.p2p_modality.addItem('영상','video');w.p2p_modality.addItem('이미지 편집','image_edit');p2p.addRow('원본 작업 유형',w.p2p_modality);w.p2p_instructions=QtWidgets.QLineEdit();w.p2p_instructions.setPlaceholderText('변경할 내용만 선택적으로 입력');p2p.addRow('추가 지시',w.p2p_instructions);w.p2p_negative=QtWidgets.QLineEdit();w.p2p_negative.setPlaceholderText('원본의 제외 조건 (선택)');p2p.addRow('네거티브',w.p2p_negative);el.addWidget(w.p2p_inputs);w.p2p_inputs.hide()
 w.positive_preset=QtWidgets.QComboBox();positive_row=QtWidgets.QHBoxLayout();positive_row.setSpacing(12);positive_row.addWidget(w.positive_preset,0,QtCore.Qt.AlignmentFlag.AlignVCenter);w.positive_preset_hint=label('포지티브 프리셋 · 생성 스타일 및 품질 보정','minor');w.positive_preset_hint.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,QtWidgets.QSizePolicy.Policy.Preferred);positive_row.addWidget(w.positive_preset_hint,1,QtCore.Qt.AlignmentFlag.AlignVCenter);el.addLayout(positive_row);w.source=QtWidgets.QPlainTextEdit();w.source.setMinimumHeight(95);w.source.setMaximumHeight(180);w.source.setPlaceholderText('생성할 장면을 자연어로 입력하세요.\n타임라인 예: 0~2초: 문이 열린다.');el.addWidget(w.source)
 opts=Disclosure('고급 옵션  ·  네거티브 / LoRA');el.addWidget(opts);w.options_disclosure=opts
 ol=QtWidgets.QVBoxLayout(opts.body);ol.setContentsMargins(5,10,5,5);ol.setSpacing(6)
 ol.addWidget(label('네거티브 입력  (지원 프로파일만)','minor'));w.negative_preset=MultiPresetCombo();negative_row=QtWidgets.QHBoxLayout();negative_row.setSpacing(12);negative_row.addWidget(w.negative_preset,0,QtCore.Qt.AlignmentFlag.AlignVCenter);w.negative_preset_hint=label('네거티브 프리셋 · 원치 않는 표현 및 오류 억제','minor');w.negative_preset_hint.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,QtWidgets.QSizePolicy.Policy.Preferred);negative_row.addWidget(w.negative_preset_hint,1,QtCore.Qt.AlignmentFlag.AlignVCenter);ol.addLayout(negative_row);w.negative=QtWidgets.QLineEdit();w.negative.setPlaceholderText('제외할 요소를 한국어로 입력');ol.addWidget(w.negative)
 ol.addWidget(label('트리거 워드 (LoRA, 체크포인트)','minor'));w.lora_triggers=QtWidgets.QLineEdit();w.lora_triggers.setPlaceholderText('character_name, special_outfit, illustration_style');ol.addWidget(w.lora_triggers)
 trigger_row=QtWidgets.QHBoxLayout();w.trigger_select=QtWidgets.QPushButton('저장 목록 선택');w.trigger_save=QtWidgets.QPushButton('저장');w.trigger_selected=label('선택: 없음','minor');trigger_row.addWidget(w.trigger_select);trigger_row.addWidget(w.trigger_save);trigger_row.addWidget(w.trigger_selected,1);ol.addLayout(trigger_row)
 w.flux_cfg_box=QtWidgets.QWidget();cfg=QtWidgets.QHBoxLayout(w.flux_cfg_box);cfg.setContentsMargins(0,0,0,0);cfg.addWidget(label('FLUX True CFG (네거티브 사용 시 1 초과)','minor'));w.flux_cfg=QtWidgets.QDoubleSpinBox();w.flux_cfg.setDecimals(4);w.flux_cfg.setRange(1.0,1000.0);w.flux_cfg.setSingleStep(0.1);w.flux_cfg.setValue(1.0);cfg.addWidget(w.flux_cfg);ol.addWidget(w.flux_cfg_box);w.flux_cfg_box.hide()
 w.options=QtWidgets.QPlainTextEdit('{}');w.options.hide()
 w.audio_box=QtWidgets.QWidget();al=QtWidgets.QHBoxLayout(w.audio_box);al.setContentsMargins(0,0,0,0);al.addWidget(label('음향 / 배경음악','minor'));w.sound=QtWidgets.QLineEdit('N/A');w.music=QtWidgets.QLineEdit('N/A');al.addWidget(w.sound);al.addWidget(w.music);ol.addWidget(w.audio_box)
 w.negative_generate=QtWidgets.QCheckBox();w.negative_generate.hide()
 w.generate_btn=QtWidgets.QPushButton('프롬프트 생성');w.generate_btn.setProperty('generateAction',True);w.generate_btn.setObjectName('primary');w.generate_btn.setMinimumHeight(62);w.cancel_generation_btn=QtWidgets.QPushButton('생성 취소');w.cancel_generation_btn.setObjectName('generationCancel');w.cancel_generation_btn.setMinimumHeight(62);w.cancel_generation_btn.setEnabled(False);w.cancel_generation_btn.clicked.connect(w._cancel_generation);generation_row=QtWidgets.QHBoxLayout();generation_row.setSpacing(8);generation_row.addWidget(w.generate_btn,7);generation_row.addWidget(w.cancel_generation_btn,3);work.addLayout(generation_row)
 w.progress_text=label('','minor');w.progress_text.hide();w.info=label('','minor');w.info.setWordWrap(True);work.addWidget(w.info);w.info.hide()
 w.video_controls=QtWidgets.QWidget();vc=QtWidgets.QHBoxLayout(w.video_controls);vc.setContentsMargins(0,0,0,0);w.workflow.hide();vc.addWidget(label('H3 모드','minor'));vc.addWidget(w.mode);work.addWidget(w.video_controls)
 from beta2_widgets import VideoInputs
 w.beta2_video=VideoInputs(w.mode);work.addWidget(w.beta2_video);w.beta2_video.hide()
 work=result_work
 result=panel();rl=QtWidgets.QVBoxLayout(result);rl.setContentsMargins(15,14,15,14);top=QtWidgets.QVBoxLayout();rl.addWidget(label('생성된 프롬프트','heading'));w.library_save_btn=QtWidgets.QPushButton('보관함에 저장');top.addWidget(w.library_save_btn);w.copy_btn=QtWidgets.QPushButton('프롬프트 복사');top.addWidget(w.copy_btn);rl.addLayout(top);w.result_state=label('결과 없음','minor');rl.addWidget(w.result_state);w.p2p_review=label('','minor');w.p2p_review.setWordWrap(True);w.p2p_review.hide();rl.addWidget(w.p2p_review);w.output=QtWidgets.QPlainTextEdit();w.output.setReadOnly(True);w.output.setMinimumHeight(125);w.output.setPlaceholderText('생성된 프롬프트가 여기에 표시됩니다.');rl.addWidget(w.output);work.addWidget(result)
 w.recent_panel=panel();recent_layout=QtWidgets.QVBoxLayout(w.recent_panel);recent_layout.addWidget(label('최근 생성 결과 (현재 실행)','heading'));w.recent_combo=QtWidgets.QComboBox();recent_layout.addWidget(w.recent_combo);w.recent_preview=QtWidgets.QPlainTextEdit();w.recent_preview.setReadOnly(True);w.recent_preview.setMaximumHeight(120);recent_layout.addWidget(w.recent_preview);w.recent_copy=QtWidgets.QPushButton('최근 결과 복사');recent_layout.addWidget(w.recent_copy);w.recent_delete=QtWidgets.QPushButton('최근 결과 삭제');recent_layout.addWidget(w.recent_delete);work.addWidget(w.recent_panel)
 w.beta2_negative_box=panel();bn=QtWidgets.QVBoxLayout(w.beta2_negative_box);bn.addWidget(label('네거티브 프롬프트','heading'));w.beta2_negative_output=QtWidgets.QPlainTextEdit();w.beta2_negative_output.setMaximumHeight(110);bn.addWidget(w.beta2_negative_output);w.beta2_negative_copy=QtWidgets.QPushButton('네거티브 프롬프트 복사');bn.addWidget(w.beta2_negative_copy);work.insertWidget(work.indexOf(w.recent_panel),w.beta2_negative_box);w.beta2_negative_box.hide()
 w.beta2_visual_box=panel();bv=QtWidgets.QVBoxLayout(w.beta2_visual_box);bv.addWidget(label('Video Prompt (분리 출력)','heading'));w.beta2_visual_output=QtWidgets.QPlainTextEdit();w.beta2_visual_output.setMaximumHeight(120);bv.addWidget(w.beta2_visual_output);w.beta2_visual_copy=QtWidgets.QPushButton('Video 복사');bv.addWidget(w.beta2_visual_copy);work.addWidget(w.beta2_visual_box);w.beta2_visual_box.hide()
 w.beta2_audio_box=panel();ba=QtWidgets.QVBoxLayout(w.beta2_audio_box);ba.addWidget(label('Audio Prompt (분리 출력)','heading'));notice=label('분리 출력의 편집은 위 H3 통합 프롬프트에 자동 반영되지 않습니다.','minor');notice.setWordWrap(True);ba.addWidget(notice);w.beta2_audio_output=QtWidgets.QPlainTextEdit();w.beta2_audio_output.setMaximumHeight(120);ba.addWidget(w.beta2_audio_output);w.beta2_audio_copy=QtWidgets.QPushButton('Audio 복사');ba.addWidget(w.beta2_audio_copy);work.addWidget(w.beta2_audio_box);w.beta2_audio_box.hide()
 w.timeline_hint=label('타임라인 결과는 검토와 승인 후 복사할 수 있습니다.', 'minor');w.timeline_hint.setWordWrap(True);work.addWidget(w.timeline_hint);w.timeline_hint.hide()
 tools=QtWidgets.QVBoxLayout();work.addLayout(tools);w.review_status=label('검토 세션 없음','minor');tools.addWidget(w.review_status);w.save_btn=QtWidgets.QPushButton('세션 저장');w.load_btn=QtWidgets.QPushButton('세션 불러오기');tools.addWidget(w.save_btn);tools.addWidget(w.load_btn)
 w.review_panel=panel();rp=QtWidgets.QVBoxLayout(w.review_panel);rp.setContentsMargins(15,14,15,14);rp.addWidget(label('타임라인  ·  원문과 번역 검토','heading'));w.table=QtWidgets.QTableWidget(0,4);w.table.setHorizontalHeaderLabels(['샷','시간','한국어 원문','영어 설명']);w.table.horizontalHeader().setSectionResizeMode(2,QtWidgets.QHeaderView.ResizeMode.Stretch);w.table.horizontalHeader().setSectionResizeMode(3,QtWidgets.QHeaderView.ResizeMode.Stretch);w.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers);w.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows);w.table.setMinimumHeight(170);w.table.setWordWrap(True);w.table.verticalHeader().setVisible(False);rp.addWidget(w.table)
 w.edit=QtWidgets.QLineEdit();w.edit.setPlaceholderText('샷을 선택해 영어 설명을 수정하세요');rp.addWidget(w.edit);rb=QtWidgets.QHBoxLayout();w.revise_btn=QtWidgets.QPushButton('수정 반영');w.approve_btn=QtWidgets.QPushButton('검토 승인');rb.addWidget(w.revise_btn);rb.addWidget(w.approve_btn);rp.addLayout(rb);work.addWidget(w.review_panel);w.review_panel.hide();work.addStretch(1)
 w.generator.currentIndexChanged.connect(w._changed_generator);w.workflow.currentIndexChanged.connect(w._workflow_changed);w.profile.currentIndexChanged.connect(w._selection_changed);w.mode.currentIndexChanged.connect(w._selection_changed)
 w.tabs.currentChanged.connect(w.tab_changed);w.generate_btn.clicked.connect(w.start_generation);w.copy_btn.clicked.connect(w.copy_result);w.table.itemSelectionChanged.connect(w._choose_shot);w.revise_btn.clicked.connect(w.revise);w.approve_btn.clicked.connect(w.approve);w.save_btn.clicked.connect(w.save_dialog);w.load_btn.clicked.connect(w.load_dialog);w.start_server_btn.clicked.connect(w.toggle_server);w.stop_server_btn.clicked.connect(w.stop_server)




 from sidebar_pages import build_pages
 build_pages(w)
 w.library_save_btn.clicked.connect(w.library.save_dialog)

