"""Regenerator 2: redesigned view with the verified Rg1 controller."""
import sys
import random
import time
import threading
import re
import json
from html import escape
import os
from pathlib import Path
from app_data import (data_root, defaults, load_settings, save_settings, validate_settings, initialize_profiles, list_profiles, edit_profile, ConfigurationError)
from server_slot import ServerSlot
from PySide6 import QtCore,QtGui,QtWidgets
from legacy_controller import MainWindow as ExistingController, ROOT
from gui_layout import build, MODELS
from version import APP_TITLE, VERSION
from gui_fonts import ensure_point_font
from beta2_generation import negative_available, generate_negative, generate_audio
from video_inputs import prepare_video
from babel_phase2.engine import generate, InputError, ValidationError, GEMMA_H3_MESSAGE
H3_HINT='한국어 대사 입력 시 영어 번역이 함께 생성될 수 있습니다. 번역을 원하지 않는 경우 생성된 프롬프트에서 해당 번역문을 삭제한 후 사용해 주세요.'
GENERATION_ERRORS={
    'E1001':'생성된 프롬프트가 비어 있습니다. 입력을 확인한 후 다시 시도해 주세요.',
    'E1005':'출력 토큰 한도에 도달하여 프롬프트 생성을 완료하지 못했습니다. 입력 길이 또는 추가 지시를 줄인 후 다시 시도해 주세요.',
    'E1006':'입력 프롬프트를 처리하기 위한 공간이 부족합니다. 원본 프롬프트 또는 추가 지시의 길이를 줄여 주세요.',
    'E1008':'비정상적인 반복 출력이 감지되어 생성을 중단했습니다. 입력 프롬프트를 확인한 후 다시 시도해 주세요.',
    'E1009':'생성된 프롬프트에서 불완전하거나 비정상적인 출력이 감지되었습니다. 원본 프롬프트와 변환 조건을 확인한 후 다시 시도해 주세요.',
}
UNSUPPORTED_WARNING='해당 모델은 본 프로그램에 최적화되지 않은 모델입니다.'
from app_data import atomic_json
from theme_manager import PALETTES,DEFAULT_PROFILES,palette,stylesheet,load_fonts,icon,LogHighlighter
from babel_paths import validate_installation, RESOURCES
from product_info import show_about, show_licenses

class MainWindow(ExistingController):
    def __init__(self, root=ROOT, server=None):
        validate_installation(root)
        self._restore_needs_restart=False
        self.config_warning=''
        try: self.config=load_settings(root)
        except Exception as exc:
            self.config=defaults(root);self.config_warning=str(exc)
        if not self.config_warning and (not self.config.get('model_path') or not Path(self.config['model_path']).is_file()):self.config_warning='GGUF 모델 경로를 확인하세요. 설정에서 모델을 선택하고 저장하세요.'
        profiles=initialize_profiles(root);self.profiles_writable=True
        owned=server if server is not None else ServerSlot(self.config)
        super().__init__(root=root,server=owned,profile_root=profiles)
        self._populate_sidebar()
        index=self.generator.findData(self.config['default_generator'])
        if index>=0:self.generator.setCurrentIndex(index)
        index=self.profile.findData(self.config['default_variant'])
        if index>=0:self.profile.setCurrentIndex(index)
        self._show_model()
        self._init_beta2()
        from session_log import set_detail
        try: detail=bool(json.loads((data_root()/'beta2_preferences.json').read_text(encoding='utf8')).get('diagnostics_enabled',False))
        except (OSError,ValueError):detail=False
        self.diagnostics_check.setChecked(detail);set_detail(detail)
        self.diagnostics_check.toggled.connect(self._diagnostics_changed)
        from resource_monitor import ResourceMonitor
        self.resource_monitor=ResourceMonitor(self.server,self)
        self.resource_monitor.updated.connect(self._resource_update)
        try: enabled=bool(json.loads((data_root()/'beta2_preferences.json').read_text(encoding='utf8')).get('resource_monitor_enabled',True))
        except (OSError,ValueError):enabled=True
        self.resource_check.setChecked(enabled)
        self.resource_check.toggled.connect(self._resource_toggle)
        self.resource_status.setVisible(enabled)
        if enabled:self.resource_monitor.start()
        self._init_theme()
        self._init_library_display()
        self._init_velia()
        self._init_notices()
        from trigger_vault import TriggerVault
        self.trigger_vault=TriggerVault(self)
        self.trigger_page=self.trigger_vault.choose(embedded=True);self.pages.addWidget(self.trigger_page)
        from trigger_loader import choose_triggers
        self.trigger_select.clicked.connect(lambda:choose_triggers(self.trigger_vault));self.trigger_save.clicked.connect(lambda:self.trigger_vault.edit(raw=self.lora_triggers.text()))
        self._init_validation()
        self.qwen_mode.currentIndexChanged.connect(self._sync_triggers)
        self._init_recent_and_shortcuts()
        self._init_generation_status();self.signals.generation_ready.connect(self._generation_ready)
        from benchmark_ui import BenchmarkController
        self._benchmark=BenchmarkController(self)
        self._restore_workspace()
        self._restore_triggers()
        self._init_presets()
        self.task_mode.currentIndexChanged.connect(self._task_mode_changed)
        self.video_task_mode.currentIndexChanged.connect(self._sync_triggers)
        self.video_pipeline.currentIndexChanged.connect(self._sync_triggers)
        self._task_mode_changed()
        if self.config_warning:self.info.setText('설정/프로파일 알림: '+self.config_warning)

    def _init_library_display(self):
        for widget,key in ((self.prompt_dates_check,'prompt_dates'),(self.trigger_dates_check,'trigger_dates')):
            widget.setChecked(self._appearance.get(key) is True)
            widget.toggled.connect(lambda value,k=key:self._save_library_display(k,value))
        self.library.set_date_visible(self.prompt_dates_check.isChecked());self.external_library.set_date_visible(self.prompt_dates_check.isChecked())
        idx=self.vault_visibility.findData(self._appearance.get('vault_visibility_220','individual'));self.vault_visibility.setCurrentIndex(max(0,idx));self.vault_visibility.currentIndexChanged.connect(self._visibility_changed)
    def _save_library_display(self,key,value):
        self._appearance[key]=bool(value)
        if key=='prompt_dates':self.library.set_date_visible(bool(value));self.external_library.set_date_visible(bool(value))
        try:atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('보관함 표시 설정 저장 오류: '+str(exc))

    def _visibility_changed(self,*_):
        self._appearance['vault_visibility_220']=self.vault_visibility.currentData()
        try:atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('보관함 표시 설정 저장 오류: '+str(exc))
        self.library.refresh_visibility();self.external_library.refresh_visibility()
        if hasattr(self,'trigger_page_refresh'):self.trigger_page_refresh()

    def server_status_text(self,text):
        self._server_status_key=text
        states={'준비됨':('작동 중','#4ADE80'),'시작 중':('시작 중','#FBBF24'),'종료 중':('종료 중','#FBBF24'),'중지':('정지','#9CA3AF'),'중지됨':('정지','#9CA3AF'),'오류 / 재시도 가능':('오류','#F87171'),'생성 중':('작동 중','#4ADE80')}
        name,color=states.get(text,('오류','#F87171'))
        if hasattr(self,'appearance_mode') and self.appearance_mode.currentData()=='light':color={'#4ADE80':'#176838','#FBBF24':'#805000','#9CA3AF':'#4C5B6B','#F87171':'#A21B1B'}.get(color,color)
        model_name=(Path(self.config['model_path']).name if Path(self.config['model_path']).is_file() else '경로 확인 필요') if self.config.get('model_path') else '선택 안 됨'
        short_name=model_name if len(model_name)<=20 else model_name[:19]+'…'
        self.server_status.setText('모델: '+escape(short_name)+'　 <span style="color:'+color+';font-weight:600">● 서버 '+name+'</span>')
        loaded=getattr(self.server,'verified_model',None) if self.started and self.server.process and self.server.process.poll() is None else None
        self.server_status.setToolTip('선택 모델: '+model_name+'\n서버 로딩 모델: '+(Path(loaded).name if loaded else '없음'))
        if hasattr(self,'_velia_ready'):
            self._velia_event = 5 if text=='오류 / 재시도 가능' else None
            self._refresh_velia()
        if sys.stdout is not None:
            try: print('[INFO] 서버: '+text, file=sys.stdout, flush=True)
            except OSError: pass

    def _show_model(self):
        name=Path(self.config['model_path']).name
        self.server_status_text('준비됨' if self.started else '중지')
        if hasattr(self,'_generation_state'):self._update_generation_button()

    def _build(self):
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(QtGui.QIcon(str(RESOURCES/'brand_210'/'BABEL.ico')))
        build(self)
        self._server_timer=QtCore.QTimer(self);self._server_timer.timeout.connect(self._poll_server);self._server_timer.start(1000)
        self._actions()
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'brand_label'):
            self.brand_label.setStyleSheet('')
        if hasattr(self,'header_layout'):
            threshold=round(700*getattr(self,'_ui_scale',100)/100)
            self.header_layout.setDirection(QtWidgets.QBoxLayout.Direction.TopToBottom if event.size().width()<threshold else QtWidgets.QBoxLayout.Direction.LeftToRight)
        if hasattr(self,'_sidebar_width') and (event.size().width()<760)!=(event.oldSize().width()<760):
            self._refresh_sidebar()
        if hasattr(self,'generate_splitter') and hasattr(self,'_ui_scale'):self._responsive_layout()
        if hasattr(self,'_velia_ready'):self._refresh_velia()
        if hasattr(self,'notice') and self.notice.isVisible():QtCore.QTimer.singleShot(0,self._place_notice)
    def _responsive_layout(self):
        factor=getattr(self,'_ui_scale',100)/100
        narrow=self.width()<round(1100*factor)
        self.generate_splitter.setOrientation(QtCore.Qt.Orientation.Vertical if narrow else QtCore.Qt.Orientation.Horizontal)
        self.model_row.setDirection(QtWidgets.QBoxLayout.Direction.TopToBottom if narrow else QtWidgets.QBoxLayout.Direction.LeftToRight)
        self.entry_header.setDirection(QtWidgets.QBoxLayout.Direction.TopToBottom if narrow else QtWidgets.QBoxLayout.Direction.LeftToRight)
        self.generate_splitter.setMinimumHeight(round(440*factor) if narrow else 0)
        self.entry_layout.setContentsMargins(*(round(x*factor) for x in ((6,14,6,14) if narrow else (15,14,15,14))))
        for form in self.beta2_video.findChildren(QtWidgets.QWidget):
            layout=form.layout()
            if isinstance(layout,QtWidgets.QFormLayout):layout.setRowWrapPolicy(QtWidgets.QFormLayout.RowWrapPolicy.WrapAllRows if narrow else QtWidgets.QFormLayout.RowWrapPolicy.DontWrapRows)
        for row in self.beta2_video.findChildren(QtWidgets.QBoxLayout,'responsiveRow'):
            row.setDirection(QtWidgets.QBoxLayout.Direction.TopToBottom if narrow else QtWidgets.QBoxLayout.Direction.LeftToRight)
        self._resize_combos()
    def _changed_generator(self,*args):
        super()._changed_generator(*args)
        gen=self.generator.currentData()
        if not gen:return
        if hasattr(self,'lora_triggers'):
            previous=getattr(self,'_trigger_generator',None);self._trigger_generator=gen
            if previous is not None and previous!=gen and hasattr(self,'trigger_vault') and self.trigger_vault.selected:
                self.trigger_vault.selected=[];self.lora_triggers.clear();self.lora_triggers.setReadOnly(False);self.trigger_vault.update_label()
            self.lora_triggers.setEnabled(gen!='minimax_h3' or bool(getattr(getattr(self,'trigger_vault',None),'selected',[])));self.trigger_select.setEnabled(True);self.trigger_save.setEnabled(gen!='minimax_h3')
            self._sync_triggers()
        for index in range(self.profile.count()):
            full=self.profile.itemText(index);self.profile.setItemData(index,full,QtCore.Qt.ItemDataRole.ToolTipRole);self.profile.setItemText(index,full.split(' — ',1)[0])
        if gen in ('wan_video','ltx_video'):
            from video_capabilities import PATHS
            self.video_pipeline.blockSignals(True);self.video_pipeline.clear()
            for key,(title,_,_) in PATHS[gen].items():self.video_pipeline.addItem(title,key)
            self.video_pipeline.blockSignals(False);self._sync_triggers()
        video=gen in ('minimax_h3','wan_video','ltx_video');self.tabs.blockSignals(True);self.tabs.setCurrentIndex(1 if video else 0);self.tabs.blockSignals(False)
        if hasattr(self,'p2p_modality') and video:self.p2p_modality.setCurrentIndex(self.p2p_modality.findData('video'))
        self._source_hint()
        self.model_heading.setText('생성 모델 선택  (영상)' if video else '생성 모델 선택  (이미지)')
        for key,card in self.model_cards.items():
            card.hide();card.setChecked(key==gen)
        for i in range(self.generator.count()):
            key=self.generator.itemData(i);self.generator.setItemText(i,MODELS.get(key,(str(key),''))[0]);self.generator.view().setRowHidden(i,(key in ('minimax_h3','wan_video','ltx_video'))!=video)
        self._sync_panels()
        if hasattr(self,'nav_buttons'):self._set_generation_nav(1 if video else 0)
        if hasattr(self,'_appearance'):self._resize_combos()
    def choose_card(self,key):
        index=self.generator.findData(key)
        if index>=0:self.generator.setCurrentIndex(index)
    def tab_changed(self,index):
        if index==1:self.choose_card('minimax_h3')
        elif self.generator.currentData() in ('minimax_h3','wan_video','ltx_video'):self.choose_card('flux')
        self._set_generation_nav(index)
    def _selection_changed(self,*args):
        super()._selection_changed(*args)
        if not self.busy:
            self.output.setReadOnly(True)
            if hasattr(self,'result_state'):self.result_state.setText('결과 없음');self._result_model=None
            if hasattr(self,'beta2_negative_box'):self.beta2_negative_box.hide()
            if hasattr(self,'beta2_audio_box'):self.beta2_audio_box.hide()
            if hasattr(self,'beta2_visual_box'):self.beta2_visual_box.hide()

    def _workflow_changed(self,*args):
        super()._workflow_changed(*args);self._sync_panels()
    def _actions(self):
        super()._actions()
        if hasattr(self,'task_mode'):
            self.task_mode.setEnabled(not self.busy and not self.closing)
            self.p2p_inputs.setEnabled(not self.busy and not self.closing)
        if not hasattr(self,'model_cards'):return
        for card in self.model_cards.values():card.setEnabled(not self.busy and not self.closing)
        self.tabs.setEnabled(not self.busy and not self.closing)
        self.mode.setEnabled(not self.busy and self.generator.currentData()=='minimax_h3')
        self.start_server_btn.setEnabled(not self.busy and not self.closing)
        job=getattr(self,'_job_kind',None)
        state=('STARTING' if job=='server_start' else 'STOPPING') if self.busy and job in ('server_start','server_stop') else ('ONLINE' if self.started else 'OFFLINE')
        self.start_server_btn.setText(('◌  ' if state in ('STARTING','STOPPING') else '⏻  ')+state);self.start_server_btn.setMinimumWidth(145);self.start_server_btn.setMinimumHeight(42)
        style={'ONLINE':'serverOnline','OFFLINE':'serverOffline','STARTING':'serverTransition','STOPPING':'serverTransition'}[state]
        if self.start_server_btn.objectName()!=style:self.start_server_btn.setObjectName(style);self.start_server_btn.style().unpolish(self.start_server_btn);self.start_server_btn.style().polish(self.start_server_btn)
        self.start_server_btn.setToolTip(self.server_status.toolTip());self.stop_server_btn.hide();self.stop_server_btn.setEnabled(False)
        self.model_selector.setEnabled(not self.busy and not self.closing)
        if hasattr(self,'cpu_settings'):
            self.settings_save.setEnabled(not self.busy and not self.closing)
            self.cpu_settings.setEnabled(not self.busy and not self.closing)
            self.cpu_settings.refresh()
        self.reset_prompt_btn.setEnabled(not self.busy and not self.closing)
        if hasattr(self,'_generation_state'):self._update_generation_button()
        tl=self.workflow.currentData()=='timeline'
        if tl:self.negative.setEnabled(False);self.options.setEnabled(False)
        self._sync_panels()
        if hasattr(self,'library_save_btn'):self.library_save_btn.setEnabled(bool(self.display_kind) and not self.busy and not self.closing)
        if hasattr(self,'_negative_preference'):self._update_negative_capability()
        if hasattr(self,'beta2_video'):self.beta2_video.setEnabled(not self.busy and not self.closing)
    def _sync_panels(self):
        if not hasattr(self,'review_panel'):return
        video=self.generator.currentData()=='minimax_h3';tl=video and self.workflow.currentData()=='timeline'
        self.video_controls.setVisible(video);self.video_task_box.setVisible(self.generator.currentData() in ('wan_video','ltx_video'));self.video_task_box.setEnabled(not self.busy and not self.closing);self.audio_box.hide()
        self.qwen_mode_box.setVisible(self.generator.currentData()=='qwen_image');self.qwen_mode.setEnabled(not self.busy and not self.closing)
        if hasattr(self,'beta2_video'):self.beta2_video.setVisible(video and (not hasattr(self,'task_mode') or self.task_mode.currentData()!='p2p'))
        session=self.service.status()['has_session']
        self.timeline_hint.setVisible(tl)
        self.review_panel.setVisible(tl and session);self.save_btn.setVisible(tl);self.load_btn.setVisible(tl);self.review_status.setVisible(tl)
    def _init_beta2(self):
        self._negative_preference=False
        self._beta2_source_cache={m:'' for m in ('T2VA','I2VA','FL2VA','L2VA','reference')};self._beta2_source_mode=self.mode.currentText()
        self.beta2_video.active.toggled.connect(self._beta2_active_changed)
        self.beta2_video.modes.currentIndexChanged.connect(self._beta2_mode_changed)
        for mode,controls in self.beta2_video.state.items():
            controls['timeline_toggle'].toggled.connect(lambda on,m=mode:self._timeline_toggled(m,on))
        try:
            p=data_root()/'beta2_preferences.json'
            if p.is_file():
                value=json.loads(p.read_text(encoding='utf8')).get('negative_enabled',False)
                if isinstance(value,bool):self._negative_preference=value
        except (OSError,ValueError,TypeError):pass
        self.negative_generate.toggled.connect(self._negative_changed)
        self.generator.currentIndexChanged.connect(self._update_negative_capability)
        self.profile.currentIndexChanged.connect(self._update_negative_capability)
        self.options.textChanged.connect(self._update_negative_capability)
        self.negative.textChanged.connect(self._update_negative_capability)
        self.beta2_negative_copy.clicked.connect(lambda:self._copy_aux(self.beta2_negative_output))
        self.beta2_audio_copy.clicked.connect(lambda:self._copy_aux(self.beta2_audio_output))
        self.beta2_visual_copy.clicked.connect(self._copy_beta2_visual)
        self._update_negative_capability()

    def _init_theme(self):
        self._fonts=load_fonts()
        try:appearance=json.loads((data_root()/'appearance.json').read_text(encoding='utf8'))
        except (OSError,ValueError,TypeError):appearance={}
        if not isinstance(appearance,dict):appearance={}
        self._appearance=appearance
        self.generate_splitter.splitterMoved.connect(self._save_generation_splitter)
        QtCore.QTimer.singleShot(0,self._restore_generation_splitter)
        width=appearance.get('sidebar_width',210);self._sidebar_width=max(160,min(420,width)) if type(width) is int else 210
        mode=appearance.get('sidebar_mode','full');self.sidebar_mode.setCurrentIndex(max(0,self.sidebar_mode.findData(mode)))
        self.sidebar_width.setValue(self._sidebar_width);self._appearance.pop('sidebar_collapsed',None)
        self._sidebar_save_timer=QtCore.QTimer(self);self._sidebar_save_timer.setSingleShot(True);self._sidebar_save_timer.setInterval(300);self._sidebar_save_timer.timeout.connect(self._save_sidebar_settings)
        self.sidebar_mode.currentIndexChanged.connect(self._sidebar_changed);self.sidebar_width.valueChanged.connect(self._sidebar_width_changed);self.main_layout.splitterMoved.connect(self._sidebar_dragged)
        self._refresh_sidebar()
        QtCore.QTimer.singleShot(0,self._refresh_sidebar)
        style=appearance.get('resource_style','box')
        if style in ('compact','circle'):
            style='box';appearance['resource_style']=style
            try:atomic_json(data_root()/'appearance.json',appearance)
            except OSError as exc:self.settings_msg.setText('리소스 스타일 전환 저장 오류: '+str(exc))
        style_index=self.resource_style.findData(style);self.resource_style.setCurrentIndex(style_index if style_index>=0 else self.resource_style.findData('box'));self.resource_status.set_kind(self.resource_style.currentData())
        color=appearance.get('resource_color','usage');color_index=self.resource_color.findData(color);self.resource_color.setCurrentIndex(max(0,color_index));self.resource_status.chart.set_color_mode(self.resource_color.currentData());self.resource_color.currentIndexChanged.connect(self._resource_color_changed)
        interval=appearance.get('resource_interval',3);interval_index=self.resource_interval.findData(interval);self.resource_interval.setCurrentIndex(interval_index if interval_index>=0 else self.resource_interval.findData(3));self.resource_monitor.set_interval(self.resource_interval.currentData())
        self.resource_style.currentIndexChanged.connect(self._resource_style_changed);self.resource_interval.currentIndexChanged.connect(self._resource_interval_changed)
        position=appearance.get('resource_position','top');self.resource_position.setCurrentIndex(max(0,self.resource_position.findData(position)));self._set_resource_position(self.resource_position.currentData(),False);self.resource_position.currentIndexChanged.connect(lambda:self._set_resource_position(self.resource_position.currentData()))
        self.auto_copy_check.setChecked(appearance.get('auto_copy',False) is True);self.auto_copy_check.toggled.connect(self._set_auto_copy)
        seconds=appearance.get('completion_seconds',4);self.completion_seconds.setValue(seconds if type(seconds) is int and 1<=seconds<=60 else 4);self.completion_seconds.valueChanged.connect(lambda value:self._set_appearance_option('completion_seconds',value))
        self.library.restore_layout();self.library_settings_check.setChecked(appearance.get('library_show_settings',False) is True);self.library.set_settings_visible(self.library_settings_check.isChecked());self.library_settings_check.toggled.connect(lambda value:(self.library.set_settings_visible(value),self._set_appearance_option('library_show_settings',value)))
        current=self.config.get('model_path','');needs_migration=not appearance.get('model_folder');folder=appearance.get('model_folder') or (str(Path(current).parent) if current else str(self.root/'models'))
        if not appearance.get('model_folder') and not current:(self.root/'models').mkdir(parents=True,exist_ok=True)
        self._appearance['model_folder']=folder;self._refresh_model_list()
        if needs_migration:
            try:atomic_json(data_root()/'appearance.json',self._appearance)
            except OSError as exc:self.settings_msg.setText('모델 폴더 저장 오류: '+str(exc))
        self.model_selector.currentIndexChanged.connect(self._model_selection_changed);self.settings_model.editingFinished.connect(lambda:self._change_model_folder(self.settings_model.text().strip()))
        for key,checkbox in (('profiles',self.show_profiles_check),('logs',self.show_logs_check)):
            checkbox.setChecked(appearance.get('show_'+key+'_menu',False) is True);self.nav_buttons[key].setVisible(checkbox.isChecked())
            checkbox.toggled.connect(lambda enabled,k=key:self._set_menu_visibility(k,enabled))
        position=appearance.get('nav_position','left');self.nav_position.setCurrentIndex(max(0,self.nav_position.findData(position)));self._set_nav_position(self.nav_position.currentData(),False);self.nav_position.currentIndexChanged.connect(lambda:self._set_nav_position(self.nav_position.currentData()))
        name=appearance.get('theme','Amethyst');scale=appearance.get('scale',100)
        mode=appearance.get('mode','dark');self.appearance_mode.setCurrentIndex(max(0,self.appearance_mode.findData(mode)));self.gradient_check.setChecked(appearance.get('gradient',False) is True)
        self.appearance_mode.currentIndexChanged.connect(lambda:self._apply_theme(self.theme_combo.currentText()));self.gradient_check.toggled.connect(lambda _enabled:self._apply_theme(self.theme_combo.currentText()))
        self._ui_scale=scale if scale in (100,110,125,150,175,200) else 100
        self._layout_metrics=[]
        for layout in self.findChildren(QtWidgets.QLayout):
            margins=layout.contentsMargins();self._layout_metrics.append((layout,(margins.left(),margins.top(),margins.right(),margins.bottom()),layout.spacing()))
        sized=[self.source,self.output,self.beta2_negative_output,self.beta2_audio_output,self.beta2_visual_output,self.table,self.profiles_list,self.profile_details,self.profile_notes,self.library.items,self.library.korean,self.library.english,self.library.negative,self.library.settings]
        sized.extend(c['timeline_text'] for c in self.beta2_video.state.values())
        self._height_metrics=[(widget,widget.minimumHeight(),widget.maximumHeight()) for widget in sized]
        self.scale_combo.setCurrentIndex(self.scale_combo.findData(self._ui_scale))
        self.theme_combo.currentTextChanged.connect(self._apply_theme)
        self.scale_combo.currentIndexChanged.connect(self._scale_changed);self.scale_reset.clicked.connect(lambda:self.scale_combo.setCurrentIndex(self.scale_combo.findData(100)))
        self.theme_combo.setCurrentText(name if name in DEFAULT_PROFILES else 'Amethyst');self._apply_theme(self.theme_combo.currentText(),False)
        if self._fonts.get('mono'):
            for widget in (self.output,self.beta2_negative_output,self.beta2_audio_output,self.beta2_visual_output,self.logs_view,self.profile_details,self.library.english,self.library.settings):
                widget.setFont(QtGui.QFont(self._fonts['mono'],10))
                widget.setStyleSheet("font-family:'JetBrains Mono','Pretendard';")
        self._log_highlighter=LogHighlighter(self.logs_view.document());self._log_highlighter.mode=self.appearance_mode.currentData();self._log_highlighter.rehighlight()

    def _apply_theme(self,name,save=True):
        if name not in PALETTES:return
        signature=(name,getattr(self,'_ui_scale',100),self.appearance_mode.currentData(),self.gradient_check.isChecked())
        if getattr(self,'_theme_signature',None)==signature:return
        self._theme_signature=signature
        css=stylesheet(name,getattr(self,'_ui_scale',100),self.appearance_mode.currentData(),self.gradient_check.isChecked());self.setStyleSheet(css)
        ci_mode='Light' if self.appearance_mode.currentData()=='light' else 'Dark';ci_velia=name=='Velia';ci_name=('BABEL_07_Horizon_Wide_'+('Light' if ci_mode=='Light' else 'Alpha') if ci_velia else 'BABEL_07_Slim_8x1_'+ci_mode)+'.png';ci=QtGui.QPixmap(str(RESOURCES/'brand_210'/ci_name))
        if ci_velia:
            ci=ci.copy(362,205,1372,248).scaled(210,45,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation)
            canvas=QtGui.QPixmap(250,66);canvas.fill(QtCore.Qt.transparent);p=QtGui.QPainter(canvas);p.drawPixmap((250-ci.width())//2,max(0,(66-ci.height())//2-5),ci);p.end();self.brand_label.setPixmap(canvas)
        else:self.brand_label.setPixmap(ci.scaled(480,66,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation))
        if self.notice.styleSheet():
            notice_css=re.sub(r'font-size:[\d.]+pt',f'font-size:{12*self._ui_scale/100:g}pt',self.notice.styleSheet())
            pairs=(('#F87171','#A21B1B'),('#FBBF24','#805000'),('#4ADE80','#176838'))
            for dark,light in pairs:notice_css=notice_css.replace(dark,light) if self.appearance_mode.currentData()=='light' else notice_css.replace(light,dark)
            notice_css=re.sub(r'background:#[0-9a-fA-F]{6}', 'background:'+palette(name,signature[2])[2],notice_css)
            self.notice.setStyleSheet(notice_css)
        factor=getattr(self,'_ui_scale',100)/100;self.modelpanel.setMinimumWidth(0);self.modelpanel.setMaximumWidth(16777215)
        for card in self.model_cards.values():card.setMinimumHeight(round(75+120*(factor-1)))
        if hasattr(self,'header_layout'):
            self.header_layout.setDirection(QtWidgets.QBoxLayout.Direction.TopToBottom if self.width()<round(700*factor) else QtWidgets.QBoxLayout.Direction.LeftToRight)
        for layout,margins,spacing in getattr(self,'_layout_metrics',[]):
            try:
                layout.setContentsMargins(*(round(x*factor) for x in margins))
                if spacing>=0:layout.setSpacing(round(spacing*factor))
            except RuntimeError:pass
        for widget,minimum,maximum in getattr(self,'_height_metrics',[]):
            widget.setMinimumHeight(0);widget.setMaximumHeight(round(maximum*factor) if maximum<16777215 else 16777215);widget.setMinimumHeight(round(minimum*factor))
        for button in self.findChildren(QtWidgets.QAbstractButton):button.setIconSize(QtCore.QSize(round(20*factor),round(20*factor)))
        self._responsive_layout()
        if hasattr(self,'_server_status_key'):self.server_status_text(self._server_status_key)
        if hasattr(self,'library'):self.library.update_badges();self.external_library.update_badges()
        colors=palette(name,self.appearance_mode.currentData());self.resource_status.chart.set_colors(colors[6],colors[4]);self.resource_status.set_kind(self.resource_style.currentData());self.theme_preview.setText(' '.join('<span style="color:'+c+'">●</span>' for c in colors))
        for key,name2 in [('image','image-nav'),('video','video-nav'),('profiles','sliders-horizontal'),('library','library'),('triggers','bookmark'),('logs','scroll-text'),('settings','settings')]:
            b=self.nav_buttons[key];b.setIcon(icon(name2,colors[4] if b.objectName()=='navActive' else colors[6]))
            b.setText({'image':'이미지 프롬프트','video':'영상 프롬프트','profiles':'프로파일 관리','library':'프롬프트 보관함','triggers':'트리거 보관함','logs':'로그','settings':'설정'}[key])
        for button,name2 in [(self.copy_btn,'copy'),(self.library_save_btn,'bookmark'),(self.stop_server_btn,'square'),(self.library.delete_btn,'trash')]:button.setIcon(icon(name2,colors[6]))
        for controls in self.beta2_video.state.values():
            controls['add_subject'].setIcon(icon('plus',colors[6]))
            for subject in controls['subjects']:subject['remove'].setIcon(icon('trash',colors[6]))
        if hasattr(self,'_sidebar_width'):self._refresh_sidebar(apply_size=False)
        for field_label in getattr(self,'_field_errors',{}).values():
            field_label.setStyleSheet('color:'+('#A21B1B' if self.appearance_mode.currentData()=='light' else '#f87171')+';font-weight:600;')
        if hasattr(self,'_log_highlighter'):
            self._log_highlighter.mode=self.appearance_mode.currentData();self._log_highlighter.rehighlight()
        if hasattr(self,'_velia_ready'):
            from velia_graphics import apply
            self._refresh_velia()
            apply(self,name=='Velia')
        if save:
            try:
                if name in DEFAULT_PROFILES:self._appearance['theme']=name
                self._appearance.update(scale=self._ui_scale,mode=self.appearance_mode.currentData(),gradient=self.gradient_check.isChecked());atomic_json(data_root()/'appearance.json',self._appearance)
            except OSError as exc:self.settings_msg.setText('테마 저장 오류: '+str(exc))

    def _resize_combos(self):
        from model_combo import ModelCombo
        for combo in self.findChildren(QtWidgets.QComboBox):
            if not combo.count():continue
            # Benchmark model selectors are intentionally flexible inside their
            # rows; theme changes must not replace that policy with fixed width.
            if isinstance(combo,ModelCombo) and combo is not self.model_selector:continue
            metrics=QtGui.QFontMetrics(combo.font());longest=max(metrics.horizontalAdvance(combo.itemText(i)) for i in range(combo.count()))
            option=QtWidgets.QStyleOptionComboBox();combo.initStyleOption(option)
            size=combo.style().sizeFromContents(QtWidgets.QStyle.ContentsType.CT_ComboBox,option,QtCore.QSize(longest,metrics.height()),combo)
            factor=getattr(self,'_ui_scale',100)/100;desired=max(round(180*factor) if combo in (self.generator,self.profile) else 70,size.width()+12);limit=round((185 if self.width()<round(1100*factor) else 400)*factor)
            if combo in (self.generator,self.profile):
                combo.setMinimumWidth(min(desired,limit));combo.setMaximumWidth(limit);combo.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding,QtWidgets.QSizePolicy.Policy.Fixed)
            else:combo.setSizePolicy(QtWidgets.QSizePolicy.Policy.Fixed,QtWidgets.QSizePolicy.Policy.Fixed);combo.setFixedWidth(min(desired,limit))
            combo.view().setMinimumWidth(desired)
            combo.setToolTip(combo.currentText() if desired>limit else '')
        width=self.resource_position.width()
        for combo in (self.resource_style,self.resource_color,self.resource_interval):combo.setFixedWidth(width)

    def _scale_changed(self,*args):
        self._ui_scale=self.scale_combo.currentData();self._apply_theme(self.theme_combo.currentText())

    def _init_notices(self):
        self._notice_critical=False;self.notice_close.clicked.connect(self._dismiss_notice)
        self._notice_timer=QtCore.QTimer(self);self._notice_timer.setSingleShot(True);self._notice_timer.timeout.connect(self._dismiss_notice)
        for source in (self.info,self.settings_msg,self.profiles_msg,self.library.message,self.logs_msg):source.changed.connect(self._show_notice)
        self.info.changed.connect(lambda text:self.info.setVisible(bool(text)))
        self._progress_timer=QtCore.QTimer(self);self._progress_timer.setInterval(100);self._progress_timer.timeout.connect(self._update_progress);self._generation_started=None

    def _log_notice_error(self,text):
        try:
            if sys.stderr is not None:print(text,file=sys.stderr,flush=True)
        except (OSError,UnicodeError):pass

    def _display_notice_face(self):
        from velia_theme import expression
        face=self._notice_face if self.theme_combo.currentText()=='Velia' else None
        if face:self.notice_image.setPixmap(expression(face,72))
        self.notice_image.setVisible(bool(face))
        if self.notice.isVisible():self._place_notice()

    def _show_notice(self,text):
        if not text or text=='처리 중…':return
        error=any(x in text for x in ('오류','실패','변경됐습니다','변경되었습니다'))
        success=any(x in text for x in ('저장했습니다','복사했습니다','삭제했습니다','승인 완료','수정 반영','생성 완료'))
        warning=not success and any(x in text for x in ('주의','경고','확인하세요','필요'))
        if not (error or warning or success):return
        # Technical detail is already in the generation panel and request log.
        generation=next((c for c in GENERATION_ERRORS if text.startswith('오류: '+c+':')),None)
        if generation:
            self._dismiss_notice()
            text='오류: '+generation+': '+GENERATION_ERRORS[generation]
        if success and not (error or warning) and self._notice_critical and not self.notice.isHidden():return
        if text.startswith('생성 완료'):
            self._notice_face=random.choice((3,4))
        elif text.startswith(('입력 오류:','오류: E1007:')) or warning:
            self._notice_face=1
        elif generation or (error and getattr(self,'_job_kind',None) in ('normal','timeline')):
            self._notice_face=2
        elif error:
            self._notice_face=5
        else:
            self._notice_face=None
        self._display_notice_face()
        if (error or warning) and self._notice_critical and not self.notice.isHidden():
            if error:
                self._notice_timer.start(10000)
                self._log_notice_error(text)
            if error:self.notice.setStyleSheet(self.notice.styleSheet().replace('#FBBF24','#F87171').replace('#805000','#A21B1B'))
            if text not in self.notice_text.text():self.notice_text.setText(self.notice_text.text()+'\n'+text)
            return
        self._notice_critical=bool(error or warning)
        light=hasattr(self,'appearance_mode') and self.appearance_mode.currentData()=='light'
        color=('#A21B1B' if light else '#F87171') if error else ('#805000' if light else '#FBBF24') if warning else ('#176838' if light else '#4ADE80')
        title='오류' if error else '확인 필요' if warning else '완료'
        if text.startswith('보관함 저장 오류:'):
            title='보관함 저장 실패';text=text.partition(':')[2].strip()
        if error and not generation:
            if '서버' in text:text+='\n모델 및 서버 경로와 실행 상태를 확인한 후 다시 시도하세요.'
            elif '설정' in text:text+='\n설정값과 파일 경로를 확인한 후 다시 저장하세요.'
            elif '입력 오류' in text:text+='\n입력값을 확인하고 다시 시도하세요.'
            elif title!='보관함 저장 실패':text+='\n상세 내용을 확인한 후 다시 시도하세요.'
        if text.startswith(('입력 오류:','오류:')):self.progress_text.setText('프롬프트 생성 실패')
        mark='[!]' if error or warning else '[OK]'
        self.notice_text.setText(mark+'  '+title+'\n'+text)
        background=palette(self.theme_combo.currentText(),self.appearance_mode.currentData())[2]
        self.notice.setStyleSheet('QFrame#noticeBanner {background:'+background+';border:1px solid '+color+';border-radius:6px;} QLabel {color:'+color+';font-size:'+str(12*self._ui_scale/100)+'pt;font-weight:600;}')
        self._model_notice=('모델' in text and any(x in text for x in ('선택','경로','GGUF')));self._notice_timer.stop();self._place_notice();self.notice.show();self.notice.raise_();QtCore.QTimer.singleShot(0,self._place_notice)
        if error:
            self._notice_timer.start(10000)
            self._log_notice_error(text)
        elif success and not warning:self._notice_timer.start(4000)

    def _dismiss_notice(self):
        self._notice_critical=False;self.notice.hide()

    def _place_notice(self):
        parent=self.centralWidget();width=max(180,parent.width()-24) if getattr(self,'_model_notice',False) else min(460,max(180,parent.width()-24));self.notice.setFixedWidth(width);self.notice.adjustSize();self.notice.move((parent.width()-width)//2,max(0,parent.height()-self.notice.height()-12))

    def _update_progress(self):
        if self._generation_started is not None:
            self._spinner_frame=(self._spinner_frame+1)%8;self._update_generation_button()

    def _copy_beta2_visual(self):
        if self.display_kind=='timeline' and self.service.status()['semantic_review']!='approved':
            self.info.setText('복사 오류: 타임라인을 승인해 주세요.');return
        if self.display_kind=='timeline':self.beta2_visual_output.setPlainText(self.service.get_review()['fields']['integrated_multimodal_description'])
        QtWidgets.QApplication.clipboard().setText(self.beta2_visual_output.toPlainText())
        self.info.setText('영상 프롬프트를 복사했습니다.')

    def _copy_aux(self,widget):
        text=widget.toPlainText()
        if not text.strip():self.info.setText('복사 오류: 복사할 결과가 없습니다.');return
        QtWidgets.QApplication.clipboard().setText(text);self.info.setText('클립보드에 복사했습니다.')

    def _run(self,kind,fn):
        if self.busy or self.closing:return False
        if kind in ('server_start','normal','timeline') and self._unsupported_selection() and not self._appearance.get('hide_unoptimized_model_notice',False):
            dialog=QtWidgets.QMessageBox(QtWidgets.QMessageBox.Icon.Warning,'모델 최적화 안내',UNSUPPORTED_WARNING,QtWidgets.QMessageBox.StandardButton.Ok,self)
            checkbox=QtWidgets.QCheckBox('다시 보지 않기',dialog);dialog.setCheckBox(checkbox);dialog.exec()
            if checkbox.isChecked():
                self._appearance['hide_unoptimized_model_notice']=True
                try:atomic_json(data_root()/'appearance.json',self._appearance)
                except OSError as exc:self._appearance.pop('hide_unoptimized_model_notice',None);self.info.setText('안내 설정 저장 오류: '+str(exc))
        if kind in ('server_start','normal','timeline') and isinstance(self.server,ServerSlot):
            process=self.server.process
            model=self.config.get('model_path')
            if not (process and process.poll() is None) and model and Path(model).is_file():
                from memory_preflight import assess,message
                try:result=assess(model,self.server.context)
                except (OSError,RuntimeError) as exc:self.info.setText('메모리 오류: '+str(exc));return False
                if result['status']=='block':self.info.setText('메모리 오류: 가용 RAM이 매우 부족하여 서버 실행을 차단했습니다. '+message(result));return False
                if result['status']=='warn':self.info.setText('메모리 경고: 서버 실행에 필요한 RAM이 부족할 수 있습니다. '+message(result))
        if kind in ('normal','timeline') and hasattr(self,'_generation_state'):
            if '오류:' in self.notice_text.text() or not self._notice_critical:self._dismiss_notice()
            self._cancel_requested=False
            if hasattr(self.server,'begin_request'):self.server.begin_request()
            with self.service._lock:self._previous_review=(self.service._review,self.service._state,self.service._last_error)
            self.info.setText('');self.generation_error.hide();self._set_generation_state('connecting')
        self._job_kind=kind
        if kind in ('normal','timeline'):
            import copy
            self._request_triggers=copy.deepcopy(getattr(getattr(self,'trigger_vault',None),'selected',[]));self._request_generator=self.generator.currentData()
            self._generation_started=None
        started=super()._run(kind,fn)
        if started and kind in ('normal','timeline'):
            self._update_generation_button()
            self.result_state.setText('서버 연결 중 · 아래는 이전 생성 결과' if self.display_kind else '서버 연결 중')
        elif not started and kind in ('normal','timeline'):self._generation_started=None
        return started

    def _beta2_active_changed(self,enabled):
        if enabled:
            self._beta2_source_mode=self.mode.currentText()
            self._beta2_source_cache[self._beta2_source_mode]=self.source.toPlainText()

    def _beta2_mode_changed(self,index):
        if not self.beta2_video.active.isChecked():return
        mode=self.mode.currentText()
        self._beta2_source_cache[self._beta2_source_mode]=self.source.toPlainText()
        self._beta2_source_mode=mode
        self.source.setPlainText(self._beta2_source_cache[mode])
        if hasattr(self,'beta2_video'):
            self.workflow.setCurrentIndex(self.workflow.findData('timeline' if self.beta2_video.state[mode]['timeline_toggle'].isChecked() else 'normal'))

    def _timeline_toggled(self,mode,on):
        if self.mode.currentText()==mode:self.workflow.setCurrentIndex(self.workflow.findData('timeline' if on else 'normal'))

    def _set_resource_position(self,position,save=True):
        for layout in (self.outer_layout,self.header_layout,self.sidebar_layout):layout.removeWidget(self.resource_status)
        if position=='top':self.header_layout.insertWidget(self.header_layout.indexOf(self.header_controls),self.resource_status,0)
        elif position=='side':self.sidebar_layout.addWidget(self.resource_status)
        else:self.outer_layout.addWidget(self.resource_status)
        self.resource_status.setVisible(self.resource_check.isChecked())
        if save:
            try:self._appearance['resource_position']=position;atomic_json(data_root()/'appearance.json',self._appearance)
            except OSError as exc:self.settings_msg.setText('리소스 위치 저장 오류: '+str(exc))

    def _resource_style_changed(self,*args):
        value=self.resource_style.currentData();self.resource_status.set_kind(value)
        try:self._appearance['resource_style']=value;atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('리소스 스타일 저장 오류: '+str(exc))

    def _resource_color_changed(self,*args):
        value=self.resource_color.currentData();self.resource_status.chart.set_color_mode(value)
        try:self._appearance['resource_color']=value;atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('리소스 색상 저장 오류: '+str(exc))

    def _resource_interval_changed(self,*args):
        value=self.resource_interval.currentData();self.resource_monitor.set_interval(value)
        try:self._appearance['resource_interval']=value;atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('리소스 주기 저장 오류: '+str(exc))

    def _resource_toggle(self,enabled):
        self.resource_status.setVisible(enabled)
        if enabled:self.resource_monitor.start()
        else:self.resource_monitor.stop()
        try:
            path=data_root()/'beta2_preferences.json'
            try:prefs=json.loads(path.read_text(encoding='utf8'))
            except (OSError,ValueError):prefs={}
            prefs['resource_monitor_enabled']=enabled;atomic_json(path,prefs)
        except OSError as exc:self.settings_msg.setText('리소스 표시 설정 저장 오류: '+str(exc))

    def _resource_update(self,values):
        if self.resource_check.isChecked():self.resource_status.set_values(values)

    def _diagnostics_changed(self,enabled):
        from session_log import set_detail
        set_detail(enabled)
        try:
            path=data_root()/'beta2_preferences.json'
            try: prefs=json.loads(path.read_text(encoding='utf8'))
            except (OSError,ValueError):prefs={}
            prefs['diagnostics_enabled']=enabled;atomic_json(path,prefs)
        except OSError as exc:self.info.setText('진단 설정 저장 오류: '+str(exc))

    def _negative_changed(self,enabled):
        self._negative_preference=enabled
        try:
            path=data_root()/'beta2_preferences.json'
            try:prefs=json.loads(path.read_text(encoding='utf8'))
            except (OSError,ValueError):prefs={}
            prefs['negative_enabled']=enabled;atomic_json(path,prefs)
        except OSError as exc:self.info.setText('네거티브 설정 저장 오류: '+str(exc))

    def _update_negative_capability(self,*args):
        if not hasattr(self,'_negative_preference'):return
        try:
            options=json.loads(self.options.toPlainText());available=negative_available(self.profile_root,self.generator.currentData(),self.profile.currentData(),options)
        except Exception:available=False
        self.negative_generate.blockSignals(True);self.negative_generate.setChecked(available and bool(self.negative.text().strip()));self.negative_generate.setEnabled(available and not self.busy);self.negative_generate.blockSignals(False)
        self.negative.setEnabled(available and not self.busy)
        if hasattr(self,'negative_preset'):
            self.negative_preset.setEnabled(available and not self.busy and bool(getattr(self,'_presets',None)))
            if getattr(self,'_presets',None):
                desired=self._preset_selections.get(self._preset_key(),{});desired=desired.get('negative',[]) if isinstance(desired,dict) and available else [];self.negative_preset.set_selected_ids(desired)
        self.negative_generate.setToolTip('선택한 프로파일과 실행 설정에서 지원 여부가 확인된 경우에만 사용할 수 있습니다.' if not available else '')

    def _render_review(self,review):
        self.output.setReadOnly(True)
        super()._render_review(review);self._sync_panels()
        for row in range(self.table.rowCount()):
            for col in (2,3):
                item=self.table.item(row,col)
                if item:item.setToolTip(item.text())
        self.table.resizeRowsToContents()
    def toggle_server(self):
        if self.busy or self.closing:return
        if self.started:self.stop_server()
        else:self.start_server()
    def start_server(self):
        self._run('server_start',self._ensure_server)
    def stop_server(self):
        def stop():
            self.signals.progress.emit('종료 중');self.server.close();self.started=False;self.signals.progress.emit('중지')
        self._run('server_stop',stop)
    def _preset_key(self):
        return json.dumps([self.config.get('model_path',''),self.generator.currentData(),self.profile.currentData()],ensure_ascii=False)
    def _init_presets(self):
        from preset_system import load_presets,PresetError
        self._preset_pending=None;self._preset_loading=False;self._presets={};self._preset_selections={}
        try:
            self._presets=load_presets(self.root)
            path=data_root()/'settings'/'preset_selections.json'
            if path.exists():
                stored=json.loads(path.read_text(encoding='utf-8-sig'))
                if not isinstance(stored,dict):raise ValueError('선택 기록 형식 오류')
                self._preset_selections=stored
            for kind,combo in (('positive',self.positive_preset),('negative',self.negative_preset)):
                for item in self._presets[kind]:
                    combo.addItem(item['name_ko'],item['id']);combo.setItemData(combo.count()-1,item['description_ko'],QtCore.Qt.ItemDataRole.ToolTipRole)
                (combo.selectionChanged if kind=='negative' else combo.currentIndexChanged).connect(self._preset_changed)
            self.generator.currentIndexChanged.connect(self._preset_restore);self.profile.currentIndexChanged.connect(self._preset_restore);self.model_selector.currentIndexChanged.connect(self._preset_restore)
            self._preset_restore();self._resize_combos();self._update_negative_capability()
        except (PresetError,OSError,ValueError,TypeError) as exc:
            self._presets={};self.positive_preset.setEnabled(False);self.negative_preset.setEnabled(False);self.info.setText('프리셋 오류: '+str(exc))
    def _preset_restore(self,*args):
        if not self._presets:return
        self._preset_loading=True
        try:
            stored=self._preset_selections.get(self._preset_key(),{});stored=stored if isinstance(stored,dict) else {}
            for kind,combo in (('positive',self.positive_preset),('negative',self.negative_preset)):
                
                if kind=='negative':combo.set_selected_ids(stored.get(kind,[]))
                else:
                    index=combo.findData(stored.get(kind,'none'));combo.setCurrentIndex(index if index>=0 else combo.findData('none'));combo.setToolTip(combo.itemData(combo.currentIndex(),QtCore.Qt.ItemDataRole.ToolTipRole) or '')
        finally:self._preset_loading=False
        self._update_negative_capability()
    def _preset_changed(self,*args):
        if self._preset_loading or not self._presets:return
        self.positive_preset.setToolTip(self.positive_preset.itemData(self.positive_preset.currentIndex(),QtCore.Qt.ItemDataRole.ToolTipRole) or '')
        self._preset_selections.setdefault(self._preset_key(),{}).update({'positive':self.positive_preset.currentData(),'negative':self.negative_preset.selected_ids()})
        try:atomic_json(data_root()/'settings'/'preset_selections.json',self._preset_selections)
        except OSError as exc:self.info.setText('프리셋 선택 저장 오류: '+str(exc))
    def _preset_snapshot(self):
        from preset_system import person_present
        if not self._presets:return None
        gen=self.generator.currentData();variant=self.profile.currentData()
        try:options=json.loads(self.options.toPlainText());supported=negative_available(self.profile_root,gen,variant,options)
        except Exception:supported=False
        selected=lambda kind,ident:next((p for p in self._presets[kind] if p['id']==ident),None)
        source=self.source.toPlainText()
        if gen=='minimax_h3' and self.beta2_video.active.isChecked():
            try:
                video=self.beta2_video.values();source+='\n'+str(video.get('timeline_text',''))+'\n'+'\n'.join(str(v) for v in video.get('visual',{}).values())+'\n'+json.dumps(video.get('subjects',[]),ensure_ascii=False)
            except (ValueError,TypeError,KeyError):pass
        return {'positive':selected('positive',self.positive_preset.currentData()),'negative':[selected('negative',ident) for ident in self.negative_preset.selected_ids()] if supported else [],'generator':gen,'source':source,'person':person_present(source)}
    def _apply_preset_result(self,value,kind):
        from preset_system import assemble,assemble_negative_presets
        context=self._preset_pending
        if not context or not isinstance(value,dict):return
        gen=context['generator'];form='tags' if gen in ('sdxl','pony') else 'natural';source=context['source'];positive=context['positive'];negative=context['negative'];person=context.get('person',False)
        if kind=='timeline':
            shots=value.get('review_shots') or []
            if shots and positive and positive['id']!='none':
                first=shots[0];before=first['english'];after=assemble(before,positive,form,person,source,'positive')
                if before!=after:
                    revised=self.service.revise(first['shot_id'],after);value.clear();value.update(revised)
            return
        if kind!='normal':return
        if gen=='minimax_h3' and isinstance(value.get('fields'),dict):
            fields=value['fields'];key='detailed_description' if 'detailed_description' in fields else 'integrated_multimodal_description';old=fields.get(key,'');new=assemble(old,positive,form,person,source,'positive')
            if old and old!=new:value['fields']=dict(fields,**{key:new});value['prompt']=value['prompt'].replace(old,new,1)
        else:value['prompt']=assemble(value.get('prompt',''),positive,form,person,source,'positive')
        if negative:
            value['negative']=assemble_negative_presets(value.get('negative') or '',negative,form,person,source,value.get('prompt',''))
            value['beta2_negative_enabled']=bool(value.get('negative'))
    def _prompt_reset_fields(self):
        fields=[self.source,self.negative]
        tables=[]
        if self.generator.currentData()=='minimax_h3':
            c=self.beta2_video.state[self.mode.currentText()]
            for key in ('start','end','retention','instructions','timeline_text','audio_dialogue','audio_dialogue_text','audio_voice','audio_ambience','audio_effects','audio_music','audio_instructions'):
                if key in c:fields.append(c[key])
            for subject in c['subjects']:fields.extend(subject[k] for k in ('id','description','action'))
            tables=[c['audio_table_'+key] for key in ('speakers','dialogues','constraints')]
        return fields,tables

    def _confirm_prompt_reset(self):
        box=QtWidgets.QMessageBox(self);box.setWindowTitle('프롬프트 초기화');box.setText('현재 입력한 프롬프트를 초기화하시겠습니까?');reset=box.addButton('초기화',QtWidgets.QMessageBox.ButtonRole.AcceptRole);cancel=box.addButton('취소',QtWidgets.QMessageBox.ButtonRole.RejectRole);box.setDefaultButton(cancel);box.exec();return box.clickedButton()==reset

    def reset_prompt(self):
        if self.busy or self.closing:return
        fields,tables=self._prompt_reset_fields()
        def contents(widget):return widget.toPlainText() if isinstance(widget,QtWidgets.QPlainTextEdit) else widget.text()
        has_text=any(contents(widget).strip() for widget in fields)
        if self.generator.currentData()=='minimax_h3':has_text=has_text or any(widget.text().strip().upper() not in ('','N/A') for widget in (self.sound,self.music))
        has_text=has_text or any(table.item(row,col) and table.item(row,col).text().strip() for table in tables for row in range(table.rowCount()) for col in range(table.columnCount()-1))
        if not has_text:return
        if not self._confirm_prompt_reset():return
        for widget in fields:widget.clear()
        for table in tables:
            for row in range(table.rowCount()):
                for col in range(table.columnCount()-1):
                    if table.item(row,col):table.item(row,col).setText('')
        if self.generator.currentData()=='minimax_h3':
            self.sound.setText('N/A');self.music.setText('N/A');self._beta2_source_cache[self.mode.currentText()]=''
        self.info.setText('현재 프롬프트 입력을 초기화했습니다.')

    def _generation_engine_ready(self):
        model=self.config.get('model_path','')
        process=getattr(self.server,'process',None)
        verified=getattr(self.server,'verified_model',None)
        if not model:message='모델을 선택하고 엔진을 실행한 후 다시 시도해 주세요.'
        elif self.busy:message='엔진 연결 또는 모델 초기화가 진행 중입니다. 완료 후 다시 시도해 주세요.'
        elif not self.started or not process or process.poll() is not None:message='엔진이 연결되어 있지 않습니다. 엔진을 실행한 후 다시 시도해 주세요.'
        elif not verified or Path(verified).resolve()!=Path(model).resolve():message='선택한 모델이 준비되지 않았습니다. 모델 로딩 상태를 확인해 주세요.'
        else:return True
        # E1001-E1006 are already used by generation/engine validation; reserve
        # the next unused code for a request made before the engine is ready.
        self.info.setText('오류: E1007: '+message);self._show_generation_error(self.info.text(),None)
        if hasattr(self,'_velia_ready'):self._velia_event=1;self._refresh_velia()
        return False

    def start_generation(self):
        if self.closing:return
        if not self._generation_engine_ready():return
        self._preset_pending=self._preset_snapshot()
        self._start_generation_impl()
        if not self.busy and self.info.text().startswith(('입력 오류:','오류:','메모리 오류:')):
            self._set_generation_state('failed');self._show_generation_error(self.info.text(),None)
            if hasattr(self,'_velia_ready'):self._velia_event=1;self._refresh_velia()

    def _source_hint(self):
        p2p=hasattr(self,'task_mode') and self.task_mode.currentData()=='p2p'
        self.source.setPlaceholderText(H3_HINT if self.generator.currentData()=='minimax_h3' else
            '변환할 원본 프롬프트를 입력하세요.' if p2p else '생성할 장면을 자연어로 입력하세요.')

    def _task_mode_changed(self,*_):
        active=self.task_mode.currentData()=='p2p'
        self.p2p_inputs.setVisible(active)
        self._source_hint()
        self.p2p_review.hide()
        self._sync_panels()

    def _start_p2p(self):
        from babel_phase2.p2p import P2PRequest,generate_p2p,validate_same_modality
        try:
            options=json.loads(self.options.toPlainText())
            if not isinstance(options,dict):raise InputError('추가 옵션은 JSON 객체여야 합니다.')
            if 'thinking' in options:raise InputError('이 버전에서는 Thinking을 지원하지 않습니다.')
            gen=self.generator.currentData();variant=self.profile.currentData()
            edit=gen=='qwen_image' and self.qwen_mode.currentData()=='edit'
            if gen=='qwen_image':options['qwen_mode']=self.qwen_mode.currentData()
            if gen=='minimax_h3':options['mode']=self.mode.currentText()
            modality=self.p2p_modality.currentData()
            if (modality=='image_edit') != edit:raise InputError('이미지 편집 P2P는 편집 원본과 Qwen Image 편집 대상을 함께 선택해야 합니다.')
            request=P2PRequest(source_prompt=self.source.toPlainText(),target_generator=gen,source_model=self.p2p_source_model.currentData(),target_variant=variant,instructions=self.p2p_instructions.text().strip(),negative_prompt=self.p2p_negative.text().strip(),options=options,source_modality=modality)
            if not request.source_prompt.strip():raise InputError('원본 프롬프트를 입력하세요.')
            validate_same_modality(request)
            pending=self.library.capture_pending()
        except Exception as exc:self.info.setText('입력 오류: '+str(exc));return
        def task():
            self._ensure_server();return generate_p2p(self.server,self.profile_root,request)
        if self._run('normal',task):self.library.pending=pending

    def _cancel_generation(self):
        if getattr(self,'_cancel_requested',False):return
        if not self.busy or getattr(self,'_job_kind',None) not in ('normal','timeline'):return
        self._cancel_requested=True;self._progress_timer.stop();self._set_generation_state('cancelling');self.info.setText('생성 요청을 취소하는 중입니다.')
        # Terminate only the owned server process off the GUI thread. The worker must
        # finish before another generation can start, including during server startup.
        def interrupt():
            try:
                if hasattr(self.server,'cancel_request') and self.server.cancel_request():return
            except Exception:pass
            while self.worker and self.worker.is_alive() and self._cancel_requested:
                process=getattr(self.server,'process',None)
                try:
                    if process and process.poll() is None:process.terminate()
                except (OSError,AttributeError):pass
                time.sleep(.05)
        threading.Thread(target=interrupt,name='babel-cancel',daemon=True).start()

    def _start_generation_impl(self):
        if self.closing or not self._generation_engine_ready():return
        if self.task_mode.currentData()=='p2p':return self._start_p2p()
        if not self._validate_generation():return
        self._sync_triggers()
        try:
            options_probe=json.loads(self.options.toPlainText())
            if isinstance(options_probe,dict) and 'negative_ko' in options_probe:
                self.info.setText('입력 오류: 네거티브는 전용 입력란에 작성하세요.');return
        except (ValueError,TypeError):pass
        if self.generator.currentData()=='minimax_h3' and self.beta2_video.active.isChecked():
            return self._start_beta2_video()
        if not self.negative_generate.isChecked():
            pending=self.library.capture_pending()
            super().start_generation()
            if self.busy:self.library.pending=pending
            return
        try:
            options=json.loads(self.options.toPlainText());source=self.source.toPlainText();gen=self.generator.currentData();variant=self.profile.currentData()
            if not isinstance(options,dict) or not source.strip():raise InputError('원문과 유효한 JSON 옵션이 필요합니다.')
            if self.negative.text().strip():
                if 'negative_ko' in options:raise InputError('네거티브를 두 곳에 입력했습니다.')
                options['negative_ko']=self.negative.text().strip()
            if not negative_available(self.profile_root,gen,variant,options):raise InputError('선택한 프로파일에서 네거티브가 지원되지 않습니다.')
            pending=self.library.capture_pending()
        except Exception as exc:self.info.setText('입력 오류: '+str(exc));return
        def task():
            self._ensure_server();result=generate(self.server,self.profile_root,gen,source,variant,options)
            if not options.get('negative_ko'):
                neg=generate_negative(self.server,self.profile_root,gen,variant,source,result['prompt'],options);result['negative']=neg['negative'];result['negative_semantic_review']='required';result['beta2_negative_discarded']=neg.get('discarded_conflicts',[])
            result['beta2_negative_enabled']=True
            return result
        if self._run('normal',task):self.library.pending=pending

    def _start_beta2_video(self):
        try:
            data=self.beta2_video.values();mode=data['mode'];timeline_on=self.beta2_video.state[mode]['timeline_toggle'].isChecked() or self.workflow.currentData()=='timeline'
            legacy_timeline=timeline_on and not data['timeline_text']
            if legacy_timeline:data['timeline_text']=self.source.toPlainText()
            if timeline_on and not data['timeline_text'].strip():raise InputError('타임라인 구간을 입력하세요.', 'timeline')
            if timeline_on and mode=='reference':raise InputError('Reference 타임라인은 현재 지원하지 않습니다.')
            audio_v2=data['audio_v2']
            if data['audio_enabled'] and data['audio_items_enabled'].get('dialogue') and data['audio'].get('dialogue','').strip():raise InputError('이전 대사 및 음성 입력을 대사 원문 또는 음성 설명으로 분류하세요.', 'audio')
            if data['audio_enabled']:
                from audio_pipeline import _input,AudioError
                active,_,_,dialogs,_,_,_,_=_input(audio_v2)
                if not active and not dialogs:raise InputError('오디오 항목을 하나 이상 활성화하여 입력하세요.', 'audio')
            prepared=prepare_video(mode,data['duration'],data['visual'],None,data['timeline_text'],data['audio_enabled'],{})
            labels={'start':'시작 장면','end':'종료 장면','retention':'유지할 특징','instructions':'추가 지시'}
            parts=[('' if legacy_timeline else self.source.toPlainText().strip())]+[labels[k]+': '+v.strip() for k,v in data['visual'].items() if v.strip()]
            for index,subject in enumerate(data['subjects'],1):
                parts.append('피사체 '+str(index)+': '+json.dumps(subject,ensure_ascii=False))
            preset_text=[]
            for key,preset in data['presets'].items():
                value=preset.get('value')
                if not value or not value.strip():continue
                if preset['index']==self.beta2_video.state[mode][key+'_preset'].count()-1:
                    parts.append({'environment':'배경','composition':'카메라 구도','movement':'카메라 움직임'}[key]+': '+value.strip())
                else:preset_text.append(value.strip())
            context='\n'.join(x for x in parts if x)
            conflict_context=(context+'\n'+data['timeline_text']).lower()
            camera_move=data['presets']['movement'].get('value') or ''
            background=data['presets']['environment'].get('value') or ''
            if camera_move and camera_move!='Static camera' and any(x in conflict_context for x in ('카메라 고정','카메라를 고정','카메라는 고정','static camera','camera remains static')):
                raise InputError('카메라 고정 지시와 카메라 움직임 프리셋이 충돌합니다.', 'camera')
            if background=='Keep the background unchanged' and any(x in conflict_context for x in ('배경이 변','배경을 바꾸','배경 변화')):
                raise InputError('배경 유지 프리셋과 배경 변화 지시가 충돌합니다.', 'background')
            if not context and not timeline_on:raise InputError('영상 장면 설명을 입력하세요.', 'source')
            mode_id=mode;refs=[]
            options=json.loads(self.options.toPlainText())
            if not isinstance(options,dict):raise InputError('추가 옵션은 JSON 객체여야 합니다.')
            refs=options.get('references',[])
            if timeline_on and options:raise InputError('타임라인에서 추가 JSON 옵션은 지원되지 않습니다.')
            for key,value in [('mode',mode_id),('references',refs),('duration_seconds',data['duration'])]:
                if key in options and options[key]!=value:raise InputError('영상 입력과 추가 옵션이 충돌합니다: '+key)
                options[key]=value
            self.workflow.setCurrentIndex(self.workflow.findData('timeline' if timeline_on else 'normal'));self.mode.setCurrentText(mode_id)
            pending=self.library.capture_pending()
        except Exception as exc:
            self._mark_video_error(exc);self.info.setText('입력 오류: '+str(exc));return
        def task():
            self._ensure_server();audio=None
            if data['audio_enabled']:audio=generate_audio(self.server,self.profile_root,audio_v2)
            sound=audio['overall_soundscape'] if audio else 'N/A';music=audio['non_diegetic_music'] if audio else 'N/A'
            if timeline_on:
                result=self.service.generate(data['timeline_text'],sound,music,mode=mode_id,references=refs,duration=data['duration'],context_ko=context)
                if preset_text:
                    shot=result['review_shots'][0];result=self.service.revise(shot['shot_id'],shot['english']+' '+'. '.join(preset_text)+'.')
            else:
                result=generate(self.server,self.profile_root,'minimax_h3',context,None,options)
                fields=dict(result['fields']);fields['overall_soundscape']=sound;fields['non_diegetic_music']=music
                visual='detailed_description' if mode_id=='reference' else 'integrated_multimodal_description'
                if camera_move=='Static camera' and any(x in fields[visual].lower() for x in ('camera moves','camera pans','camera tracks','camera follows','camera zooms')):
                    raise ValidationError('생성된 카메라 움직임이 고정 프리셋과 충돌합니다. 입력과 결과를 검토하세요.')
                missing=[x for x in preset_text if x.casefold() not in fields[visual].casefold()]
                if missing:fields[visual]+=' '+'. '.join(missing)+'.'
                raw='\n'.join(k+': '+v for k,v in fields.items())
                class Prepared:
                    def chat(self,*args,**kwargs):return {'text':raw,'finish_reason':'stop'}
                checked=generate(Prepared(),self.profile_root,'minimax_h3',context,None,options)
                checked['timing']=result.get('timing');checked['raw_qwen_output']=result['raw_qwen_output'];result=checked
            from audio_pipeline import AudioError
            final_fields=result.get('fields') or {}
            if final_fields.get('overall_soundscape')!=sound or final_fields.get('non_diegetic_music')!=music:
                raise AudioError('A3108','최종 영상과 검증된 오디오 필드가 일치하지 않습니다.')
            result['beta2_video']=data;result['beta2_audio_enabled']=bool(audio)
            if audio:result['beta2_audio_prompt']='overall_soundscape: '+sound+'\nnon_diegetic_music: '+music;result['beta2_audio_raw']=audio['raw']
            return result
        if self._run('timeline' if timeline_on else 'normal',task):self.library.pending=pending

    def load_from(self,path):
        self._recent_timeline_id=None
        super().load_from(path)
        data=json.loads(Path(path).read_text(encoding='utf8'))
        view=self.service.get_review();self.source.setPlainText(data['source'])
        self.options.setPlainText('{}');self.negative.clear()
        self.sound.setText(view['fields']['overall_soundscape']);self.music.setText(view['fields']['non_diegetic_music'])
        self.library.pending=self.library.capture_pending();self.library.complete(view)
        self._actions()

    def copy_result(self):
        if self.display_kind!='timeline':return super().copy_result()
        try:
            from trigger_loader import assemble
            text=assemble(self.service.export(),getattr(self,'_request_triggers',[]),getattr(self,'_request_generator','minimax_h3'));QtWidgets.QApplication.clipboard().setText(text);self.info.setText('클립보드에 복사했습니다.')
        except Exception as exc:self.info.setText('복사 오류: '+str(exc))

    def _render_review(self,review):
        super()._render_review(review)
        from trigger_loader import assemble
        self.output.setPlainText(assemble(review['prompt'],getattr(self,'_request_triggers',[]),getattr(self,'_request_generator','minimax_h3')))
        if hasattr(self,'beta2_visual_output'):
            self.beta2_visual_output.setPlainText((review.get('fields') or {}).get('integrated_multimodal_description',''))

    def _finished(self,kind,value,error):
        from session_log import set_request
        set_request(getattr(self,'_current_request_id',None))
        if error and kind in ('normal','timeline'):
            match=re.search(r'\bE\d{4}\b',error)
            if match and match[0] in GENERATION_ERRORS:
                error=match[0]+': '+GENERATION_ERRORS[match[0]]
        if error and kind in ('normal','timeline') and hasattr(self,'diagnostics_check') and not self.diagnostics_check.isChecked():
            error+=' · 상세 진단은 설정에서 활성화할 수 있습니다.'
        try:return self._finished_impl(kind,value,error)
        finally:set_request(None);self._current_request_id=None
    def _finished_impl(self,kind,value,error):
        if kind in ('normal','timeline') and getattr(self,'_cancel_requested',False):
            if self.worker:self.worker.join();self.worker=None
            with self.service._lock:
                self.service._review,self.service._state,self.service._last_error=self._previous_review
            self.library.pending=None;self._preset_pending=None;self._generation_started=None;self._progress_timer.stop()
            self._job_kind=None;self.busy=False;process=getattr(self.server,'process',None);self.started=bool(process and process.poll() is None);self._cancel_requested=False
            if hasattr(self.server,'begin_request'):self.server.begin_request()
            self._set_generation_state('idle');self.server_status_text('준비됨' if self.started else '중지');self._actions();self.info.setText('생성이 취소되었습니다. 다시 생성할 수 있습니다.')
            if self.closing:self._begin_close()
            return
        if not error and kind in ('normal','timeline'):
            try:self._apply_preset_result(value,kind)
            except Exception as exc:error='프리셋 적용 오류: '+str(exc)
        if not error and kind=='normal' and isinstance(value,dict):
            from trigger_loader import assemble
            value=dict(value);value['prompt']=assemble(value['prompt'],getattr(self,'_request_triggers',[]),getattr(self,'_request_generator',None))
        if kind in ('normal','timeline'):self._preset_pending=None
        if kind in ('normal','timeline') and self._generation_started is not None:
            self._generation_started=None;self._progress_timer.stop()
        if kind in ('normal','timeline'):
            if error:self.result_state.setText('생성 실패 · 아래는 이전 생성 결과' + ((' · 사용 모델: '+self._result_model) if getattr(self,'_result_model',None) else ''))
            else:
                model=getattr(self.server,'verified_model',None)
                self._result_model=Path(model).name if model else '확인 불가'
                self.result_state.setText('생성 완료 · 사용 모델: '+self._result_model)
            if not error and self.library.pending is not None:self.library.complete(value)
            elif error:self.library.pending=None
        if not error and kind in ('normal','timeline') and sys.stdout is not None:
            try: print('[INFO] 생성 완료: '+kind, file=sys.stdout, flush=True)
            except OSError: pass
        if kind not in ('server_start','server_stop'):
            result=super()._finished(kind,value,error)
            self._job_kind=None
            if kind in ('normal','timeline') and self.started:self.server_status_text('준비됨')
            if not error and kind in ('normal','timeline'):
                negative=value.get('negative') if isinstance(value,dict) else None
                self.beta2_negative_box.setVisible(bool(value.get('beta2_negative_enabled')) if isinstance(value,dict) else False)
                self.beta2_negative_output.setPlainText(negative or '')
                if kind=='normal' and isinstance(value,dict) and value.get('beta2_negative_enabled'):self.output.setPlainText(value['prompt'])
                self.beta2_audio_box.setVisible(bool(value.get('beta2_audio_enabled')) if isinstance(value,dict) else False)
                if isinstance(value,dict):self.beta2_audio_output.setPlainText(value.get('beta2_audio_prompt',''))
                self.beta2_visual_box.setVisible(bool(value.get('beta2_audio_enabled')) if isinstance(value,dict) else False)
                self.beta2_visual_output.setReadOnly(kind=='timeline')
                if isinstance(value,dict):
                    fields=value.get('fields') or {};self.beta2_visual_output.setPlainText(fields.get('integrated_multimodal_description',fields.get('detailed_description','')))
                if isinstance(value,dict) and value.get('beta2_negative_discarded'):self.info.setText('긍정 내용과 충돌하는 네거티브를 제외했습니다. 결과의 의미를 검토하세요.')
                if isinstance(value,dict) and (value.get('task')=='p2p' or value.get('limitations')):
                    messages=[str(x.get('message','')) for x in value.get('limitations',[]) if isinstance(x,dict)]
                    self.p2p_review.setText('의미 검토 필요 · 문법 검증이 의미 보존을 보장하지 않습니다.'+ ('\n'+'\n'.join(messages) if messages else ''));self.p2p_review.show()
                else:self.p2p_review.hide()
                self.output.setReadOnly(kind=='timeline' or self.generator.currentData()!='minimax_h3')
                self._add_recent(kind,self.output.toPlainText())
            if kind in ('normal','timeline'):
                self._set_generation_state('failed' if error else 'success')
                if error:self._show_generation_error(error,getattr(self,'_current_request_id',None))
            return result
        if self.worker:self.worker.join();self.worker=None
        self.busy=False
        if error:
            self.info.setText('서버 오류: '+error)
            if not self.server.process or self.server.process.poll() is not None:self.started=False;self.server_status_text('오류 / 재시도 가능')
        else:self.info.setText('서버 준비 완료' if kind=='server_start' else '서버를 종료했습니다.')
        self._job_kind=None;self._actions()
        if self.closing:self._begin_close()
    def navigate(self,key):
        if key=='generate':key='video' if self.tabs.currentIndex()==1 else 'image'
        indices={'image':0,'video':0,'profiles':1,'library':2,'settings':3,'logs':4,'triggers':5}
        if key in ('image','video'):self.tabs.setCurrentIndex(1 if key=='video' else 0)
        self.pages.setCurrentIndex(indices[key])
        for name,button in self.nav_buttons.items():
            button.setObjectName('navActive' if name==key else 'nav');button.style().unpolish(button);button.style().polish(button)
        if hasattr(self,'theme_combo'):
            colors=palette(self.theme_combo.currentText(),self.appearance_mode.currentData())
            for name,icon_name in [('image','image-nav'),('video','video-nav'),('profiles','sliders-horizontal'),('library','library'),('triggers','bookmark'),('logs','scroll-text'),('settings','settings')]:
                self.nav_buttons[name].setIcon(icon(icon_name,colors[4] if name==key else colors[6]))
        if key=='profiles':self.refresh_profiles()
        elif key=='library':(self.external_library if self.library_switch.currentIndex() else self.library).refresh()
        elif key=='triggers':self.trigger_page_refresh()
        elif key=='settings':
            self.populate_settings()
            if getattr(self,'_reveal_theme',False):self._show_theme_row()
        elif key=='logs':self.refresh_logs()

    def _init_generation_status(self):
        self._generation_state='idle';self._spinner_frame=0;self._completion_timer=QtCore.QTimer(self);self._completion_timer.setSingleShot(True);self._completion_timer.timeout.connect(self._completion_expired);self._generation_log_text='';self.source.viewport().installEventFilter(self);self.source.installEventFilter(self);self.source.textChanged.connect(self._generation_input_changed);self.generation_error_detail.clicked.connect(self._show_generation_log);self._update_generation_button()

    def _generation_input_changed(self):
        if getattr(self,'_generation_state','idle') in ('success','failed'):self._set_generation_state('idle');self.generation_error.hide()

    def eventFilter(self,watched,event):
        if hasattr(self,'product_logo') and watched is self.product_logo and event.type()==QtCore.QEvent.Type.MouseButtonRelease and event.button()==QtCore.Qt.MouseButton.LeftButton:
            self._velia_click()
        if hasattr(self,'source') and watched in (self.source,self.source.viewport()) and event.type()==QtCore.QEvent.Type.MouseButtonPress and getattr(self,'_generation_state','idle') in ('success','failed'):
            self._set_generation_state('idle');self.generation_error.hide()
        return super().eventFilter(watched,event)

    def _completion_expired(self):
        if self._generation_state=='success':self._set_generation_state('idle')

    def _set_generation_state(self,state):
        self._completion_timer.stop();self._generation_state=state;self._update_generation_button()
        if hasattr(self,'_velia_ready'):
            if state=='success':
                self._velia_event=self._notice_face if self._notice_face in (3,4) else random.choice((3,4))
            else:self._velia_event=2 if state=='failed' else None
            self._refresh_velia()
        if state=='success':self._completion_timer.start(self.completion_seconds.value()*1000)

    def _generation_ready(self):
        if self.busy and getattr(self,'_job_kind',None) in ('normal','timeline') and not self._cancel_requested:
            self._generation_started=time.monotonic();self._set_generation_state('running');self._progress_timer.start();self.result_state.setText('생성 중 · 아래는 이전 생성 결과' if self.display_kind else '생성 중')

    def _update_generation_button(self):
        state=getattr(self,'_generation_state','idle');active=state=='running';connecting=state=='connecting';cancelling=state=='cancelling'
        elapsed=int(time.monotonic()-self._generation_started) if active and self._generation_started is not None else 0
        self.generate_btn.setText(('생성 중... %02d:%02d' % (elapsed//60,elapsed%60)) if active else ('서버 연결 중...' if connecting else '프롬프트 생성'))
        unsupported=self._unsupported_selection()
        self.generate_btn.setEnabled(not (active or connecting or cancelling or self.closing or (self.busy and getattr(self,'_job_kind',None) not in ('server_start','server_stop'))))
        self.generate_btn.setToolTip(UNSUPPORTED_WARNING if unsupported else '')
        self.cancel_generation_btn.setText('취소 처리 중...' if cancelling else '생성 취소');self.cancel_generation_btn.setEnabled((active or connecting) and not self.closing)
        name='generateSuccess' if active else 'primary'
        if self.generate_btn.objectName()!=name:self.generate_btn.setObjectName(name);self.generate_btn.style().unpolish(self.generate_btn);self.generate_btn.style().polish(self.generate_btn)
        if active:
            pix=QtGui.QPixmap(20,20);pix.fill(QtCore.Qt.GlobalColor.transparent);painter=QtGui.QPainter(pix);painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing);pen=QtGui.QPen(QtGui.QColor('white'),2.5);painter.setPen(pen);painter.drawArc(3,3,14,14,self._spinner_frame*45*16,240*16);painter.end()
        factor=getattr(self,'_ui_scale',100)/100
        if active and self.theme_combo.currentText()=='Velia':
            from velia_theme import progress_icon
            progress_icon(self.generate_btn,pix,factor)
        else:
            self.generate_btn.setIconSize(QtCore.QSize(round(20*factor),round(20*factor)))
            self.generate_btn.setIcon(QtGui.QIcon(pix) if active else QtGui.QIcon())

    def _show_generation_error(self,error,request):
        match=re.search(r'(?<![A-Za-z0-9])(?:A|E)\d{4}(?![A-Za-z0-9])',str(error));code=match.group(0) if match else '코드 없음'
        description=re.sub(r'(?i)(?:[a-z]:[\\/]|\\\\)[^\r\n]*','<경로>',str(error)).splitlines()[0][:180]
        description=GENERATION_ERRORS.get(code,description)
        self.generation_error_text.setText('오류 코드: '+code+'  ·  '+description);self.generation_error.show()
        from session_log import current_path
        path=current_path();lines=[]
        if path and request:
            try:
                with Path(path).open('rb') as f:
                    f.seek(0,2);end=f.tell();f.seek(max(0,end-1024*1024));lines=[line for line in f.read().decode('utf8','replace').splitlines() if '[request='+str(request)+']' in line]
            except OSError:pass
        self._generation_log_text='\n'.join(lines) if lines else '관련 세션 로그를 사용할 수 없습니다. 요청 ID: '+str(request or '없음')+' · 오류 코드: '+code

    def _show_generation_log(self):
        dialog=QtWidgets.QDialog(self);dialog.setWindowTitle('생성 오류 상세 로그');dialog.resize(720,460);outer=QtWidgets.QVBoxLayout(dialog);top=QtWidgets.QHBoxLayout();heading=QtWidgets.QLabel('관련 진단 로그');heading.setObjectName('heading');top.addWidget(heading);top.addStretch();copy=QtWidgets.QPushButton('로그 복사');top.addWidget(copy);outer.addLayout(top)
        view=QtWidgets.QPlainTextEdit();view.setReadOnly(True);view.setPlainText(self._generation_log_text);outer.addWidget(view);status=QtWidgets.QLabel('');outer.addWidget(status)
        def copy_log():QtWidgets.QApplication.clipboard().setText(view.toPlainText());status.setText('로그를 복사했습니다.')
        copy.clicked.connect(copy_log);dialog.exec()

    def _set_appearance_option(self,key,value):
        try:self._appearance[key]=value;atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('설정 저장 오류: '+str(exc))

    def _set_auto_copy(self,enabled):
        try:self._appearance['auto_copy']=bool(enabled);atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('자동 복사 설정 저장 오류: '+str(exc))

    def _init_recent_and_shortcuts(self):
        self._recent=[];self._recent_sequence=0;self._recent_timeline_id=None;self._recent_timeline_service=None
        self.recent_combo.currentIndexChanged.connect(self._recent_changed);self.recent_copy.clicked.connect(self._copy_recent);self.recent_delete.clicked.connect(self._delete_recent)
        self._shortcuts=[]
        for key,handler in (('Ctrl+Return',self._shortcut_generate),('Ctrl+Shift+C',self.copy_result),('Ctrl+S',self._shortcut_save_settings)):
            shortcut=QtGui.QShortcut(QtGui.QKeySequence(key),self);shortcut.activated.connect(handler);self._shortcuts.append(shortcut)
        self._recent_changed()

    def _shortcut_generate(self):
        self.start_generation()

    def _shortcut_save_settings(self):
        if self.pages.currentIndex()==3 and not self.busy:self.save_settings_ui()

    def _recent_changed(self,*args):
        index=self.recent_combo.currentIndex();item=self._recent[index] if 0<=index<len(self._recent) else None
        self.recent_preview.setPlainText(item['text'] if item else '');self.recent_copy.setEnabled(bool(item and item['approved']));self.recent_delete.setEnabled(bool(item))

    def _add_recent(self,kind,text):
        if not text.strip():return
        self._recent_sequence+=1;item={'id':self._recent_sequence,'type':'영상' if self.generator.currentData() in ('minimax_h3','wan_video','ltx_video') else '이미지','text':text,'approved':kind!='timeline'}
        self._recent.insert(0,item);self._recent=self._recent[:10]
        self._recent_timeline_id=item['id'] if kind=='timeline' else None;self._recent_timeline_service=self.service if kind=='timeline' else None
        self.recent_combo.blockSignals(True);self.recent_combo.clear()
        for item in self._recent:self.recent_combo.addItem(item['type']+' · 결과 '+str(item['id'])+(' · 승인 필요' if not item['approved'] else ''))
        self.recent_combo.setCurrentIndex(0);self.recent_combo.blockSignals(False);self._recent_changed()
        if kind!='timeline' and self.auto_copy_check.isChecked():QtWidgets.QApplication.clipboard().setText(text)

    def _delete_recent(self):
        index=self.recent_combo.currentIndex()
        if not 0<=index<len(self._recent):return
        item=self._recent.pop(index)
        if item['id']==self._recent_timeline_id:self._recent_timeline_id=None;self._recent_timeline_service=None
        self.recent_combo.blockSignals(True);self.recent_combo.removeItem(index);self.recent_combo.setCurrentIndex(min(index,len(self._recent)-1));self.recent_combo.blockSignals(False);self._recent_changed()

    def _copy_recent(self):
        index=self.recent_combo.currentIndex()
        if not 0<=index<len(self._recent) or not self._recent[index]['approved']:return
        QtWidgets.QApplication.clipboard().setText(self._recent[index]['text']);self.info.setText('최근 결과를 복사했습니다.')

    def approve(self):
        super().approve()
        if self.service is not self._recent_timeline_service or self.service.status().get('semantic_review')!='approved':return
        for index,item in enumerate(self._recent):
            if item['id']==self._recent_timeline_id:
                from trigger_loader import assemble
                item['text']=assemble(self.service.export(),getattr(self,'_request_triggers',[]),getattr(self,'_request_generator','minimax_h3'));item['approved']=True;self.recent_combo.setItemText(index,item['type']+' · 결과 '+str(item['id']));self._recent_changed()
                if self.auto_copy_check.isChecked():QtWidgets.QApplication.clipboard().setText(item['text'])
                break

    def revise(self):
        super().revise()
        if self.service is not self._recent_timeline_service or self.service.status().get('semantic_review')=='approved':return
        for index,item in enumerate(self._recent):
            if item['id']==self._recent_timeline_id:
                item['approved']=False;self.recent_combo.setItemText(index,item['type']+' · 결과 '+str(item['id'])+' · 승인 필요');self._recent_changed();break

    def _init_velia(self):
        from velia_theme import PopupDecorator
        self.header_layout.parentWidget().bind(self,[self.brand_label,self.resource_status,self.header_controls])
        self.sidebar.bind(self,[self.nav_scroll.viewport(),self.nav_scroll.widget(),*self.nav_buttons.values(),self.product_logo])
        self._notice_face=None
        self._velia_ready=True;self._velia_click_count=0;self._velia_event=None;self._velia_popup_decorator=PopupDecorator(self)
        self.product_logo.installEventFilter(self)
        unlocked=self._appearance.get('velia_unlocked') is True
        self.velia_label.setVisible(unlocked);self.velia_choice.setVisible(unlocked)
        self.velia_choice.setCurrentIndex(1 if unlocked and self._appearance.get('velia_theme') is True else 0)
        self.velia_choice.currentIndexChanged.connect(self._velia_selected)
        self._sync_profile(False)

    def _velia_selected(self,*_):
        self._sync_profile(True)

    def _sync_profile(self,save):
        active=self._appearance.get('velia_unlocked') is True and self.velia_choice.currentData()=='velia'
        combo=self.theme_combo
        with QtCore.QSignalBlocker(combo):
            if active:
                if combo.currentText() in DEFAULT_PROFILES:self._appearance['theme']=combo.currentText()
                if combo.findText('Velia')<0:combo.addItem('Velia')
                combo.setCurrentText('Velia')
            else:
                if combo.findText('Velia')>=0:combo.removeItem(combo.findText('Velia'))
                combo.setCurrentText(self._appearance.get('theme','Amethyst'))
            combo.setEnabled(not active)
        if save:self._appearance['velia_theme']=active
        self._apply_theme(combo.currentText(),save)
        self._refresh_velia()
        if hasattr(self,'_generation_state'):self._update_generation_button()

    def _show_theme_row(self):
        self.velia_label.show()
        self.velia_choice.show()
        for container in (self.velia_choice.parentWidget(),self.settings_scroll.widget()):
            container.layout().invalidate()
            container.layout().activate()
            container.updateGeometry()
        if self.pages.currentWidget() is self.settings_scroll:
            self._reveal_theme=False
            self._resize_combos()
            QtCore.QTimer.singleShot(0,self._scroll_to_theme)

    def _scroll_to_theme(self):
        if self.pages.currentWidget() is self.settings_scroll:
            self.settings_scroll.ensureWidgetVisible(self.velia_choice,12,16)

    def _velia_click(self):
        if self._appearance.get('velia_unlocked') is True:return
        self._velia_click_count+=1
        if self._velia_click_count<10:return
        self._velia_click_count=0
        from velia_theme import UnlockDialog
        if UnlockDialog(self,1,'들켰다!').exec()!=QtWidgets.QDialog.DialogCode.Accepted:return
        if UnlockDialog(self,8,'이제 날 만날 수 있어!','벨리아 테마를 해금했습니다.\n설정 → 테마에서 벨리아를 선택할 수 있습니다.').exec()!=QtWidgets.QDialog.DialogCode.Accepted:return
        self._appearance['velia_unlocked']=True
        try:atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self._appearance.pop('velia_unlocked',None);self.info.setText('테마 저장 오류: '+str(exc));return
        self._reveal_theme=True
        self._show_theme_row()

    def _refresh_velia(self):
        from velia_theme import ROOT,expression
        active=self._appearance.get('velia_unlocked') is True and self.velia_choice.currentData()=='velia'
        mode=self.appearance_mode.currentData()
        compact=self.sidebar_mode.currentData()=='icons' or self.width()<760 or self.nav_position.currentData()=='top'
        narrow=self.width()<round(700*getattr(self,'_ui_scale',100)/100)
        self.sidebar.set_picture(ROOT/mode/'sidebar.png' if active and not compact else None)
        self.header_layout.parentWidget().set_picture(ROOT/mode/'header.png' if active and not narrow else None)
        self.velia_status.setVisible(active)
        self._display_notice_face()
        if active:self.velia_status.setPixmap(expression(self._velia_event or (7 if self.started else 6),54))

    def _set_menu_visibility(self,key,enabled):
        self.nav_buttons[key].setVisible(enabled)
        if not enabled and self.pages.currentIndex()=={'profiles':1,'logs':4}[key]:self.navigate('generate')
        try:self._appearance['show_'+key+'_menu']=bool(enabled);atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('메뉴 표시 설정 저장 오류: '+str(exc))

    def _set_generation_nav(self,index):
        if not hasattr(self,'pages') or self.pages.currentIndex()!=0:return
        key='video' if index else 'image'
        for name,button in self.nav_buttons.items():
            button.setObjectName('navActive' if name==key else 'nav');button.style().unpolish(button);button.style().polish(button)

    def _set_nav_position(self,position,save=True):
        top=position=='top'
        if top:
            self.outer_layout.insertWidget(self.outer_layout.indexOf(self.main_layout),self.sidebar)
            self.nav_content_layout.setDirection(QtWidgets.QBoxLayout.Direction.LeftToRight)
            self.nav_scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.sidebar.setMinimumWidth(0);self.sidebar.setMaximumWidth(16777215);self.sidebar.setMaximumHeight(round(80*getattr(self,'_ui_scale',100)/100))
        else:
            self.sidebar.setMaximumHeight(16777215)
            self.main_layout.insertWidget(0 if position=='left' else self.main_layout.count(),self.sidebar)
            self.nav_content_layout.setDirection(QtWidgets.QBoxLayout.Direction.TopToBottom)
            self.nav_scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._refresh_sidebar()
        if save:
            try:self._appearance['nav_position']=position;atomic_json(data_root()/'appearance.json',self._appearance)
            except OSError as exc:self.settings_msg.setText('내비게이션 위치 저장 오류: '+str(exc))

    def _save_generation_splitter(self,*args):
        sizes=self.generate_splitter.sizes()
        if len(sizes)!=2 or sum(sizes)<=0:return
        try:self._appearance['generation_splitter']=sizes;atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('분할선 위치 저장 오류: '+str(exc))

    def _restore_generation_splitter(self):
        sizes=self._appearance.get('generation_splitter')
        if isinstance(sizes,list) and len(sizes)==2 and all(type(n) is int and n>0 for n in sizes):self.generate_splitter.setSizes(sizes)

    def _refresh_sidebar(self,apply_size=True):
        top=self.nav_position.currentData()=='top'
        compact=self.sidebar_mode.currentData()=='icons' or self.width()<760
        names={'image':'이미지 프롬프트','video':'영상 프롬프트','profiles':'프로파일 관리','library':'프롬프트 보관함','triggers':'트리거 보관함','logs':'로그','settings':'설정'}
        for key,button in self.nav_buttons.items():button.setText('' if compact else names[key]);button.setToolTip(names[key]);button.setAccessibleName(names[key])
        self.product_logo.setVisible(not top)
        for widget in (self.sidebar_brand,self.sidebar_subtitle):widget.setVisible(not compact and not top)
        if top:
            self.sidebar.setMinimumWidth(0);self.sidebar.setMaximumWidth(16777215);return
        if compact:
            compact_width=max(70,round(90*getattr(self,'_ui_scale',100)/100));self.sidebar.setMinimumWidth(compact_width);self.sidebar.setMaximumWidth(compact_width)
        else:
            factor=getattr(self,'_ui_scale',100)/100;minimum=min(420,max(160,round(185*factor)));self.sidebar.setMinimumWidth(minimum);self.sidebar.setMaximumWidth(420)
        if hasattr(self,'_velia_ready'):self._refresh_velia()
        if apply_size:
            target=self.sidebar.minimumWidth() if compact else self._sidebar_width;total=max(self.main_layout.width(),target+200);self.main_layout.setSizes([target,total-target] if self.main_layout.indexOf(self.sidebar)==0 else [total-target,target])

    def _save_sidebar_settings(self):
        try:self._appearance.update(sidebar_width=self._sidebar_width,sidebar_mode=self.sidebar_mode.currentData());atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('사이드 패널 설정 저장 오류: '+str(exc))

    def _sidebar_changed(self,*args):self._refresh_sidebar();self._save_sidebar_settings()
    def _sidebar_width_changed(self,value):self._sidebar_width=value;self._refresh_sidebar();self._sidebar_save_timer.start()
    def _sidebar_dragged(self,*args):
        if self.nav_position.currentData()=='top' or self.sidebar_mode.currentData()=='icons':return
        width=max(160,min(420,self.sidebar.width()));self._sidebar_width=width;self.sidebar_width.blockSignals(True);self.sidebar_width.setValue(width);self.sidebar_width.blockSignals(False);self._sidebar_save_timer.start()

    def _populate_sidebar(self):
        self.library.populate_models(MODELS);self.external_library.populate_models(MODELS)
        from session_log import current_path
        current=current_path();self.logs_file.addItem('현재 세션',str(current) if current else '')
        self.refresh_profiles();self.populate_settings()

    def refresh_profiles(self):
        self.profiles_list.clear()
        for row in list_profiles(self.profile_root):
            p=row['profile'];name=(p.get('model_version','') if p else '파일 오류')
            item=QtWidgets.QListWidgetItem(row['generator']+' / '+str(row['variant'] or '기본')+'  ·  '+name)
            item.setData(QtCore.Qt.ItemDataRole.UserRole,row);self.profiles_list.addItem(item)
        if not self.profiles_list.count():self.profiles_msg.setText('등록된 프로파일이 없습니다.')

    def profile_selected(self,current,previous):
        if not current:return
        row=current.data(QtCore.Qt.ItemDataRole.UserRole);p=row['profile']
        if row['error']:
            self.profile_details.setPlainText('프로파일 오류: '+row['error']);self.profile_name.clear();self.profile_notes.clear();return
        self.profile_details.setPlainText(json.dumps(p,ensure_ascii=False,indent=2));self.profile_name.setText(p.get('model_version',''));self.profile_notes.setPlainText(p.get('user_notes',''))

    def apply_profile(self):
        try:
            if self.busy:raise ValueError('생성이 끝난 후 적용하세요.')
            item=self.profiles_list.currentItem()
            if not item:raise ValueError('프로파일을 선택하세요.')
            row=item.data(QtCore.Qt.ItemDataRole.UserRole)
            if row['error']:raise ValueError(row['error'])
            gi=self.generator.findData(row['generator'])
            if gi<0:raise ValueError('생성기를 찾을 수 없습니다.')
            self.generator.setCurrentIndex(gi);pi=self.profile.findData(row['variant'])
            if pi<0:raise ValueError('프로파일을 찾을 수 없습니다.')
            self.profile.setCurrentIndex(pi);self.navigate('generate');self.info.setText('선택한 프로파일을 적용했습니다.')
        except Exception as exc:self.profiles_msg.setText('적용 오류: '+str(exc))

    def save_profile(self):
        try:
            if self.busy:raise ValueError('생성이 끝난 후 저장하세요.')
            if not self.profiles_writable:raise ValueError('사용자 프로파일 폴더를 사용할 수 없습니다.')
            item=self.profiles_list.currentItem()
            if not item:raise ValueError('프로파일을 선택하세요.')
            row=item.data(QtCore.Qt.ItemDataRole.UserRole)
            if row['error']:raise ValueError(row['error'])
            edit_profile(self.profile_root,row['generator'],row['variant'],self.profile_name.text(),self.profile_notes.toPlainText())
            active=(self.generator.currentData(),self.profile.currentData());self.refresh_profiles()
            if active==(row['generator'],row['variant']):
                index=self.profile.findData(active[1])
                if index>=0:self.profile.setItemData(index,self.profile_name.text(),QtCore.Qt.ItemDataRole.ToolTipRole)
            self.profiles_msg.setText('내부 프로파일에 저장했습니다. 다음 생성부터 적용됩니다.')
        except Exception as exc:self.profiles_msg.setText('저장 오류: '+str(exc))

    def _model_selection_changed(self,*args):
        value=self.model_selector.currentData()
        if value:self._commit_selected_model(value)

    def _unsupported_selection(self):
        path=getattr(self,'config',{}).get('model_path','')
        if not path or not Path(path).is_file():return False
        try:
            from babel_phase2.model_adapters import officially_supported
            p=Path(path); st=p.stat(); key=(str(p.resolve()),st.st_size,st.st_mtime_ns,self.generator.currentData())
            if getattr(self,'_support_cache_key',None)!=key:
                self._support_cache_value=not officially_supported(p,self.generator.currentData());self._support_cache_key=key
            return self._support_cache_value
        except (OSError,ValueError,TypeError,UnicodeError,OverflowError):return False

    def _gemma_selected(self):
        value=getattr(self,'config',{}).get('model_path','')
        try:
            p=Path(value); st=p.stat(); key=(str(p.resolve()),st.st_size,st.st_mtime_ns)
            if getattr(self,'_architecture_cache_key',None)!=key:
                from babel_phase2.model_adapters import adapter_for_model
                self._architecture_cache_key=key;self._architecture_cache_gemma=False
                self._architecture_cache_gemma=adapter_for_model(p).family=='gemma4'
            return self._architecture_cache_gemma
        except (OSError,ValueError,TypeError):return False

    def _refresh_model_list(self):
        from benchmark_core import discover_models
        folder=self._appearance.get('model_folder',str(self.root/'models'));current=self.config.get('model_path','')
        try:
            if not Path(folder).is_dir():raise OSError('폴더를 찾을 수 없습니다: '+folder)
            models=discover_models(folder)
        except OSError as exc:models=[];self.settings_msg.setText('모델 검색 오류: '+str(exc))
        self.model_selector.blockSignals(True);self.model_selector.clear();self.model_selector.addItem('모델 선택',None)
        for model in models:self.model_selector.addItem(model['name'],model['path'])
        index=next((i for i in range(1,self.model_selector.count()) if os.path.normcase(self.model_selector.itemData(i))==os.path.normcase(current)),0);self.model_selector.setCurrentIndex(index);self.model_selector.blockSignals(False)
        return models

    def _change_model_folder(self,value):
        if self.busy or self.closing:self.settings_msg.setText('작업을 마친 후 모델 폴더를 변경하세요.');return False
        path=Path(value)
        if not value or not path.is_dir():self.settings_msg.setText('모델 폴더에 접근할 수 없습니다: '+value);return False
        self._appearance['model_folder']=str(path.resolve())
        try:atomic_json(data_root()/'appearance.json',self._appearance)
        except OSError as exc:self.settings_msg.setText('모델 폴더 저장 오류: '+str(exc));return False
        self.settings_model.setText(self._appearance['model_folder']);self._refresh_model_list();return True

    def _commit_selected_model(self,value):
        if self.busy or self.closing:self.settings_msg.setText('모델 선택 오류: 작업을 마친 후 변경하세요.');return False
        try:
            previous=self.config;candidate=dict(previous);candidate['model_path']=str(value);validated=validate_settings(candidate,self.root)
            if validated['model_path']==previous['model_path']:return True
            process=self.server.process;running=bool(process and process.poll() is None)
            if not running:
                if not hasattr(self.server,'reconfigure'):raise ValueError('현재 서버 인스턴스는 모델 변경을 지원하지 않습니다.')
                self.server.reconfigure(validated)
            try:saved=save_settings(validated,self.root)
            except Exception:
                if not running:self.server.reconfigure(previous)
                raise
            self.config=saved;path=saved['model_path']
            self.model_selector.blockSignals(True)
            if self.model_selector.findData(path)<0:self.model_selector.addItem(Path(path).name,path)
            self.model_selector.setCurrentIndex(self.model_selector.findData(path));self.model_selector.blockSignals(False)
            try:
                self._appearance['model_paths']=[self.model_selector.itemData(i) for i in range(1,self.model_selector.count()) if self.model_selector.itemData(i)];atomic_json(data_root()/'appearance.json',self._appearance)
            except OSError as exc:self.settings_msg.setText('모델 목록 저장 오류: '+str(exc));self._show_model();return True
            self._show_model();self.settings_msg.setText('모델 선택을 저장했습니다.'+(' 서버 종료 후 새 모델을 시작하세요.' if running else ''))
            return True
        except Exception as exc:self.settings_msg.setText('모델 선택 오류: '+str(exc));return False

    def _ensure_server(self):
        if not self.config.get('model_path') or not Path(self.config['model_path']).is_file():return super()._ensure_server()
        process=self.server.process
        if not (process and process.poll() is None) and hasattr(self.server,'model') and Path(self.server.model).resolve()!=Path(self.config['model_path']).resolve():
            if not hasattr(self.server,'reconfigure'):raise ValueError('현재 서버 인스턴스는 모델 변경을 지원하지 않습니다.')
            self.server.reconfigure(self.config)
        result=super()._ensure_server()
        if getattr(self,'_job_kind',None) in ('normal','timeline'):
            if getattr(self,'_cancel_requested',False):raise RuntimeError('서버 연결 취소')
            if hasattr(self.server,'verify_ready'):self.server.verify_ready()
            if getattr(self,'_cancel_requested',False):raise RuntimeError('서버 연결 취소')
            self.signals.generation_ready.emit()
        return result

    def populate_settings(self):
        c=self.config;self.cpu_settings.load(c.get('cpu',{}));self.settings_model.setText(getattr(self,'_appearance',{}).get('model_folder',str(Path(c['model_path']).parent) if c.get('model_path') else str(self.root/'models')));self.settings_server.setText(c['server_path']);self.settings_host.setCurrentText(c['server_host']);self.settings_port.setValue(c['server_port']);self.settings_output.setText(c['output_dir']);self.settings_default.clear()
        for row in list_profiles(self.profile_root):
            if not row['error']:self.settings_default.addItem(row['generator']+' / '+str(row['variant'] or '기본'),(row['generator'],row['variant']))
        for i in range(self.settings_default.count()):
            value=self.settings_default.itemData(i)
            if value and tuple(value)==(c['default_generator'],c['default_variant']):self.settings_default.setCurrentIndex(i);break

    def save_settings_ui(self):
        try:
            if self.busy or self.closing:raise ValueError('작업을 마친 후 설정을 적용하세요.')
            bad=[]
            model_path=Path(self.model_selector.currentData() or '')
            try:
                with model_path.open('rb') as f:model_ok=model_path.suffix.lower()=='.gguf' and f.read(4)==b'GGUF'
            except OSError:model_ok=False
            output_path=Path(self.settings_output.text().strip())
            if not model_ok:bad.append((self.settings_model,'읽을 수 있는 GGUF 모델 파일을 선택하세요.'))
            if not output_path.is_dir() or not os.access(output_path,os.W_OK):bad.append((self.settings_output,'쓰기 가능한 결과 폴더를 선택하세요.'))
            if bad:
                for widget,message in bad:self._field_error(widget,message)
                self.settings_scroll.ensureWidgetVisible(bad[0][0]);raise ValueError('강조된 입력 항목을 확인하세요.')
            running=bool(self.server.process and self.server.process.poll() is None)
            choice=self.settings_default.currentData()
            if not choice:raise ValueError('기본 프로파일을 선택하세요.')
            data={'model_path':str(model_path),'server_path':self.settings_server.text().strip(),'server_host':self.settings_host.currentText(),'server_port':self.settings_port.value(),'default_generator':choice[0],'default_variant':choice[1],'output_dir':self.settings_output.text().strip()}
            data['cpu']=self.cpu_settings.value()
            validated=validate_settings(data,self.root)
            from babel_phase2.cpu_policy import allocate
            endpoint=any(validated[k]!=self.config[k] for k in ('model_path','server_path','server_host','server_port'))
            if running and endpoint:raise ValueError('모델 또는 서버 주소를 변경하려면 엔진을 먼저 중지하세요.')
            changed=allocate(validated['cpu'])!=getattr(self.server,'thread_counts',allocate(self.config.get('cpu',{})))
            if (endpoint or changed) and not hasattr(self.server,'reconfigure'):raise ValueError('현재 서버 인스턴스는 설정 변경을 지원하지 않습니다.')
            if running and changed and Path(self.server.model).resolve()!=model_path.resolve():
                raise ValueError('선택 모델과 실행 모델이 다릅니다. 엔진을 먼저 중지하세요.')
            previous=self.config
            if not running and hasattr(self.server,'reconfigure'):self.server.reconfigure(validated)
            try:saved=save_settings(validated,self.root)
            except Exception:
                if not running and hasattr(self.server,'reconfigure'):self.server.reconfigure(previous)
                raise
            self.config=saved;model=saved['model_path']
            self.cpu_settings.load(saved['cpu'])
            if running and changed:
                def reconnect():
                    self.signals.progress.emit('종료 중')
                    self.server.close()
                    self.started=False
                    self.server.reconfigure(saved)
                    self._ensure_server()
                self._run('server_start', reconnect)
            if self.model_selector.findData(model)<0:self.model_selector.addItem(Path(model).name,model)
            self.model_selector.setCurrentIndex(self.model_selector.findData(model))
            try:
                self._appearance['model_paths']=[self.model_selector.itemData(i) for i in range(1,self.model_selector.count()) if self.model_selector.itemData(i)];atomic_json(data_root()/'appearance.json',self._appearance)
            except OSError as exc:self.settings_msg.setText('모델 목록 저장 오류: '+str(exc));return
            self.config_warning='';self._show_model();self.settings_msg.setText('설정을 저장했습니다. 다음 실행에도 유지됩니다.')
        except Exception as exc:self.settings_msg.setText('설정 오류: '+str(exc))

    def refresh_logs(self,*args):
        if not hasattr(self,'logs_file'):return
        value=self.logs_file.currentData()
        if not value:return
        p=Path(value)
        if not p.is_file():self.logs_view.setPlainText('로그 파일이 아직 없습니다.');self.logs_msg.setText(str(p));return
        try:
            with p.open('rb') as f:
                f.seek(0,2);n=f.tell();f.seek(max(0,n-1024*1024));text=f.read().decode('utf8','replace')
            lines=text.splitlines();mode=self.logs_filter.currentText();out=[]
            for line in lines[-2000:]:
                error=any(x in line.lower() for x in ('error','traceback','exception','오류','critical','warning'))
                if mode=='오류' and not error or mode=='일반' and error:continue
                
                if mode=='상세 진단' and '[DEBUG]' not in line:continue
                if mode=='일반' and '[DEBUG]' in line:continue
                out.append(line)
            self.logs_view.setPlainText('\n'.join(out) if out else '표시할 로그가 없습니다.');self.logs_msg.setText(str(p))
        except OSError as exc:self.logs_view.setPlainText('로그를 읽을 수 없습니다: '+str(exc));self.logs_msg.setText(str(p))

    def copy_logs(self):
        try:
            value=self.logs_file.currentData()
            if not value:raise ValueError('로그 경로가 없습니다.')
            QtWidgets.QApplication.clipboard().setText(Path(value).read_text(encoding='utf8',errors='replace'))
            self.logs_msg.setText('로그 전체를 복사했습니다.')
        except (OSError,ValueError) as exc:self.logs_msg.setText('로그 복사 오류: '+str(exc))

    def open_logs(self):
        try:
            value=self.logs_file.currentData()
            if not value:raise ValueError('로그 경로가 없습니다.')
            import shutil
            from datetime import datetime
            from storage_ui import notify_saved
            directory=self.root/'Logs';directory.mkdir(parents=True,exist_ok=True);target=directory/('babel-export-'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.log')
            with Path(value).open('rb') as source,target.open('xb') as output:shutil.copyfileobj(source,output)
            self.logs_msg.setText('로그 저장: '+str(target));notify_saved(self,[target])
        except Exception as exc:self.logs_msg.setText('로그 내보내기 오류: '+str(exc))

    def _poll_server(self):
        if self.started and (not self.server.process or self.server.process.poll() is not None):
            self.started=False;self.server_status_text('중지됨');self._actions()

    def _data_ready(self):
        if self.busy or self.closing or self._restore_needs_restart:
            self.settings_msg.setText('데이터 오류: 진행 중인 작업을 마치거나 프로그램을 다시 시작하세요.');return False
        return True

    def backup_user_data(self):
        if not self._data_ready():return
        from datetime import datetime
        from data_backup import create_backup
        name='BPM_Backup_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.zip'
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,'사용자 데이터 백업',str(Path(self.root)/name),'ZIP (*.zip)')
        if not path:return
        try:
            self._save_workspace();result=create_backup(self.root,path)
            self.settings_msg.setText('백업을 저장했습니다: '+str(result)+' — 개인 입력이 포함될 수 있습니다.')
        except Exception as exc:self.settings_msg.setText('백업 오류: '+str(exc))

    def _confirm_restore(self):
        return QtWidgets.QMessageBox.question(self,'데이터 복원','현재 설정과 보관함, 프로파일이 교체될 수 있습니다. 기존 데이터는 자동 백업됩니다. 계속할까요?',QtWidgets.QMessageBox.StandardButton.Yes|QtWidgets.QMessageBox.StandardButton.No,QtWidgets.QMessageBox.StandardButton.No)==QtWidgets.QMessageBox.StandardButton.Yes

    def _finish_restore(self,operation):
        try:
            self._save_workspace()
            if self.server.process and self.server.process.poll() is None:self.server.close();self.started=False;self.server_status_text('중지');self._actions()
            safety=operation();self._restore_needs_restart=True
            self.pages.setEnabled(False);self.start_server_btn.setEnabled(False);self.stop_server_btn.setEnabled(False)
            self.info.setText('데이터 복원 완료. 프로그램을 종료하고 다시 실행하세요. 안전 백업: '+str(safety))
            QtWidgets.QMessageBox.information(self,'복원 완료','복원을 완료했습니다. 안전한 적용을 위해 프로그램을 종료하고 다시 실행하세요.\n기존 데이터 백업: '+str(safety))
        except Exception as exc:self.settings_msg.setText('데이터 복원 오류: '+str(exc))

    def restore_user_data(self):
        if not self._data_ready():return
        from data_backup import restore_backup
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,'사용자 데이터 복원',str(self.root),'ZIP (*.zip)')
        if path and self._confirm_restore():self._finish_restore(lambda:restore_backup(self.root,path))

    def import_previous_data(self):
        if not self._data_ready():return
        from data_backup import import_legacy
        path=QtWidgets.QFileDialog.getExistingDirectory(self,'이전 버전 프로그램 폴더 선택',str(self.root.parent))
        if path and self._confirm_restore():self._finish_restore(lambda:import_legacy(self.root,path))

    def create_desktop_shortcut(self):
        if not self._data_ready():return
        from desktop_shortcut import create,classify,current_target,desktop_path,NAME
        try:
            exe=current_target();status,info=classify(desktop_path()/NAME,exe);approved=False
            if status=='previous':
                approved=QtWidgets.QMessageBox.question(self,'바로가기 갱신','기존 BPM 바로가기의 대상이 다릅니다. 현재 버전으로 갱신할까요?\n'+str(info.get('target','')),QtWidgets.QMessageBox.StandardButton.Yes|QtWidgets.QMessageBox.StandardButton.No,QtWidgets.QMessageBox.StandardButton.No)==QtWidgets.QMessageBox.StandardButton.Yes
                if not approved:return
            self.settings_msg.setText(create(exe,approved))
        except Exception as exc:self.settings_msg.setText('바로가기 오류: '+str(exc))

    def remove_desktop_shortcut(self):
        if not self._data_ready():return
        from desktop_shortcut import remove
        try:self.settings_msg.setText(remove())
        except Exception as exc:self.settings_msg.setText('바로가기 오류: '+str(exc))

    def show_about(self):show_about(self)
    def show_licenses(self):show_licenses(self)

    def _restore_triggers(self):
        try:
            cfg=json.loads(self.options.toPlainText()).get('true_cfg_scale',1.0)
            if isinstance(cfg,(int,float)) and not isinstance(cfg,bool):
                self.flux_cfg.blockSignals(True);self.flux_cfg.setValue(cfg);self.flux_cfg.blockSignals(False)
        except (ValueError,TypeError,AttributeError):pass
        if not self.lora_triggers.text().strip():
            try:
                data=json.loads(self.options.toPlainText())
                if data.get('tags_enabled') and isinstance(data.get('tags'),list):self.lora_triggers.setText(', '.join(x for x in data['tags'] if isinstance(x,str)))
            except (ValueError,TypeError,AttributeError):pass
        self._sync_triggers()

    def _display_selected_triggers(self):
        selected=getattr(getattr(self,'trigger_vault',None),'selected',[])
        self.lora_triggers.setReadOnly(bool(selected))
        if selected:
            raw=' | '.join(e.get('text','') for e in selected)
            self.lora_triggers.setEnabled(True);self.lora_triggers.setText(raw);self.lora_triggers.setToolTip(raw)
        else:self.lora_triggers.setToolTip('')

    def _sync_triggers(self):
        if not hasattr(self,'lora_triggers'):return
        try:
            options=json.loads(self.options.toPlainText() or '{}')
            if not isinstance(options,dict):return
            manual=self.lora_triggers.text()
            snapshots=list(getattr(getattr(self,'trigger_vault',None),'selected',[]))
            tags=[manual] if manual and not snapshots else []
            options.pop('trigger_snapshots',None)
            if self.generator.currentData() in ('wan_video','ltx_video'):options.update(video_mode=self.video_task_mode.currentText(),video_pipeline=self.video_pipeline.currentData() or 'unknown')
            else:options.pop('video_mode',None);options.pop('video_pipeline',None)
            if self.generator.currentData()=='qwen_image':options['qwen_mode']=self.qwen_mode.currentData()
            else:options.pop('qwen_mode',None)
            flux_enabled=self.generator.currentData()=='flux' and self.profile.currentData()=='flux_1_dev_diffusers'
            self.flux_cfg_box.setVisible(flux_enabled)
            if flux_enabled:
                if self.flux_cfg.value()>1:options['true_cfg_scale']=self.flux_cfg.value()
                else:options.pop('true_cfg_scale',None)
            if self.generator.currentData()=='minimax_h3':
                options.pop('tags',None);options.pop('tags_enabled',None)
            elif tags:options.update(tags_enabled=True,tags=tags)
            else:options.pop('tags',None);options.pop('tags_enabled',None)
            value=json.dumps(options,ensure_ascii=False)
            if self.options.toPlainText()!=value:self.options.setPlainText(value)
        except (ValueError,TypeError):pass

    def _init_validation(self):
        self._field_errors={}
        self.lora_triggers.textChanged.connect(self._sync_triggers)
        self.flux_cfg.valueChanged.connect(self._sync_triggers)
        self.profile.currentIndexChanged.connect(self._sync_triggers)
        for widget in (self.source,self.negative,self.settings_model,self.settings_output):
            signal=widget.textChanged
            signal.connect(lambda *_,w=widget:self._clear_error_if_valid(w))
        for controls in self.beta2_video.state.values():
            for widget in controls.values():
                if isinstance(widget,(QtWidgets.QLineEdit,QtWidgets.QPlainTextEdit)):
                    widget.textChanged.connect(lambda *_,w=widget:self._clear_error_if_valid(w))
                elif isinstance(widget,(QtWidgets.QComboBox,QtWidgets.QDoubleSpinBox)):
                    (widget.currentIndexChanged if isinstance(widget,QtWidgets.QComboBox) else widget.valueChanged).connect(lambda *_,w=widget:self._clear_error_if_valid(w))

    def _clear_error_if_valid(self,widget):
        if widget is self.source and not widget.toPlainText().strip():return
        if widget is self.settings_model:
            if not Path(widget.text().strip()).is_dir():return
            if self.config_warning.startswith('GGUF 모델 경로를 확인하세요'):
                self.config_warning=''
                if self.info.text().startswith('설정/프로파일 알림: GGUF 모델 경로를 확인하세요'):self.info.setText('유효한 모델 경로입니다. 설정 적용 후 사용할 수 있습니다.')
                if self.notice.isVisible() and self.notice_text.text().count('\n')==1 and '설정/프로파일 알림: GGUF 모델 경로를 확인하세요' in self.notice_text.text():self._dismiss_notice()
        if widget is self.settings_output and not Path(widget.text().strip()).is_dir():return
        if self.generator.currentData()=='minimax_h3':
            c=self.beta2_video.state.get(self.mode.currentText(),{})
            if c.get('timeline_toggle') and c['timeline_toggle'].isChecked() and widget in (c.get('timeline_text'),c.get('duration'),self.source):
                field=c['timeline_text'] if c['timeline_text'].toPlainText().strip() else self.source
                try:
                    from babel_phase2.timeline import parse
                    if any(shot['end']>c['duration'].value() for shot in parse(field.toPlainText())):return
                except (ValueError,TypeError):return
                for linked in (field,c['duration']):self._clear_error(linked)
        self._clear_error(widget)

    def _field_error(self,widget,message):
        if widget not in self._field_errors:
            label=QtWidgets.QLabel(widget.parentWidget());label.setWordWrap(True);label.setStyleSheet('color:'+('#A21B1B' if self.appearance_mode.currentData()=='light' else '#f87171')+';font-weight:600;');layout=widget.parentWidget().layout()
            if isinstance(layout,QtWidgets.QFormLayout):layout.insertRow(layout.getWidgetPosition(widget)[0]+1,label)
            elif isinstance(layout,QtWidgets.QBoxLayout):layout.insertWidget(layout.indexOf(widget)+1,label)
            else:label.deleteLater();return
            self._field_errors[widget]=label
        widget.setStyleSheet('border: 2px solid #ef4444; border-radius: 4px;');self._field_errors[widget].setText(message);self._field_errors[widget].show()

    def _clear_error(self,widget):
        if widget in self._field_errors:
            widget.setStyleSheet('');self._field_errors.pop(widget).deleteLater()

    def _mark_video_error(self,error):
        c=self.beta2_video.state[self.mode.currentText()]
        code=getattr(error,'field_code',None)
        targets={'timeline':[c['timeline_text']], 'duration':[c['duration']],
                 'timeline_duration':[c['timeline_text'],c['duration']],
                 'camera':[self.source,c['movement_preset']],
                 'background':[self.source,c['environment_preset']],
                 'audio':[c['audio_instructions']], 'source':[self.source]}
        fields=targets.get(code,[])
        for widget in fields:self._field_error(widget,str(error))
        if fields:self.generate_scroll.ensureWidgetVisible(fields[0])

    def _validate_generation(self):
        errors=[];video=self.generator.currentData()=='minimax_h3' and self.beta2_video.active.isChecked()
        if not video and not self.source.toPlainText().strip():errors.append((self.source,'장면 설명을 입력하세요.'))
        if video:
            c=self.beta2_video.state[self.mode.currentText()]
            timeline=c['timeline_toggle'].isChecked()
            if timeline:
                timeline_widget=c['timeline_text'] if c['timeline_text'].toPlainText().strip() or not self.source.toPlainText().strip() else self.source
                timeline_value=timeline_widget.toPlainText()
                if not timeline_value.strip():errors.append((timeline_widget,'타임라인 구간을 입력하세요.'))
                else:
                    try:
                        from babel_phase2.timeline import parse
                        shots=parse(timeline_value)
                        if any(shot['end']>c['duration'].value() for shot in shots):errors.append((timeline_widget,'타임라인이 영상 길이를 초과합니다.'));errors.append((c['duration'],'영상 길이를 확인하세요.'))
                    except (ValueError,TypeError):errors.append((timeline_widget,'각 줄에 시간 범위와 장면을 입력하세요. 예: 0~2초: 문이 열린다.'))
            if not timeline and not self.source.toPlainText().strip() and not any(c[k].text().strip() for k in ('start','end','retention','instructions') if k in c) and not any(any(item[k].text().strip() for k in ('id','description','action')) for item in c['subjects']) and not any(c[k+'_preset'].currentData() is None and c[k+'_custom'].text().strip() for k in ('environment','composition','movement')):errors.append((self.source,'영상 장면 설명을 입력하세요.'))
        if errors:
            for widget,message in errors:self._field_error(widget,message)
            if self.beta2_video.isAncestorOf(errors[0][0]):self.beta2_video.expand_btn.setChecked(True)
            self.input_scroll.ensureWidgetVisible(errors[0][0]);self.info.setText('입력 오류: '+errors[0][1]);return False
        return True

    def _save_workspace(self):
        state={'generator':self.generator.currentData(),'variant':self.profile.currentData(),
               'mode':self.mode.currentText(),'qwen_mode':self.qwen_mode.currentData(),'source':self.source.toPlainText(),
               'source_modes':dict(self._beta2_source_cache),'trigger_snapshots':list(self.trigger_vault.selected),'options':self.options.toPlainText(),'lora_triggers':'' if self.trigger_vault.selected else self.lora_triggers.text(),
               'negative':self.negative.text(),'video':{}}
        for mode,controls in self.beta2_video.state.items():
            fields={}
            for key,widget in controls.items():
                if isinstance(widget,QtWidgets.QLineEdit):fields[key]=widget.text()
                elif isinstance(widget,QtWidgets.QPlainTextEdit):fields[key]=widget.toPlainText()
                elif isinstance(widget,QtWidgets.QCheckBox):fields[key]=widget.isChecked()
                elif isinstance(widget,QtWidgets.QComboBox):fields[key]=widget.currentIndex()
                elif isinstance(widget,QtWidgets.QDoubleSpinBox):fields[key]=widget.value()
            fields['subjects']=[{k:item[k].text() for k in ('id','description','action')} for item in controls['subjects']]
            fields['audio_tables']={k:self.beta2_video._audio_rows(controls['audio_table_'+k]) for k in ('speakers','dialogues','constraints')}
            state['video'][mode]=fields
        atomic_json(data_root()/'settings'/'workspace.json',state)

    def _restore_workspace(self):
        path=data_root()/'settings'/'workspace.json'
        if not path.is_file():return
        try:
            state=json.loads(path.read_text(encoding='utf-8-sig'))
            gi=self.generator.findData(state.get('generator'));
            if gi>=0:self.generator.setCurrentIndex(gi)
            pi=self.profile.findData(state.get('variant'));
            if pi>=0:self.profile.setCurrentIndex(pi)
            qi=self.qwen_mode.findData(state.get('qwen_mode','generation'));self.qwen_mode.setCurrentIndex(max(0,qi))
            mi=self.mode.findText(state.get('mode',''));
            if mi>=0:self.mode.setCurrentIndex(mi)
            self.options.setPlainText(state.get('options','{}'))
            try:cfg=json.loads(self.options.toPlainText()).get('true_cfg_scale',1.0)
            except (ValueError,AttributeError):cfg=1.0
            self.flux_cfg.blockSignals(True);self.flux_cfg.setValue(cfg if isinstance(cfg,(int,float)) and not isinstance(cfg,bool) else 1.0);self.flux_cfg.blockSignals(False)
            # Loaded sets are session-only; opening the app must not apply a previous selection.
            self.trigger_vault.selected=[]
            self.trigger_vault.update_label()
            # Prompt text and temporary video content start empty in a new session.
            for mode,fields in state.get('video',{}).items():
                if mode not in self.beta2_video.state or not isinstance(fields,dict):continue
                controls=self.beta2_video.state[mode]
                for key,value in fields.items():
                    widget=controls.get(key)
                    if isinstance(widget,QtWidgets.QCheckBox) and isinstance(value,bool):widget.setChecked(value)
                    elif isinstance(widget,QtWidgets.QComboBox) and type(value)==int:widget.setCurrentIndex(value)
                    elif isinstance(widget,QtWidgets.QDoubleSpinBox) and isinstance(value,(int,float)):widget.setValue(value)
        except (OSError,ValueError,TypeError,AttributeError) as exc:self.info.setText('작업 데이터 복원 오류: '+str(path)+' — '+str(exc))

    def closeEvent(self,event):
        if hasattr(self,'_benchmark') and self._benchmark.running:
            self._benchmark_close_pending=True;self._benchmark.cancel();event.ignore();return
        if hasattr(self,'_sidebar_save_timer') and self._sidebar_save_timer.isActive():self._sidebar_save_timer.stop();self._save_sidebar_settings()
        if hasattr(self,'resource_monitor'):self.resource_monitor.stop()
        if not self.closing and not self.cleaned and not self._restore_needs_restart:
            try:self._save_workspace()
            except (OSError,ValueError,TypeError) as exc:
                self.info.setText('작업 데이터 저장 오류: '+str(data_root()/'settings'/'workspace.json')+' — 쓰기 권한을 확인하세요: '+str(exc));event.ignore();return
        if hasattr(self,'_notice_timer'):self._notice_timer.stop()
        if hasattr(self,'_progress_timer'):self._progress_timer.stop()
        if self.cleaned and hasattr(self,'_server_timer'):self._server_timer.stop()
        if self.cleaned and hasattr(self,'resource_monitor'):self.resource_monitor.shutdown()
        super().closeEvent(event)

def main():
    from session_log import start,current_path
    owned=current_path() is None;session=start(tee=True) if owned else None
    if sys.platform=='win32':
        import ctypes
        try:ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('BABEL.PromptMaker.Desktop')
        except (OSError,AttributeError):pass
    app=QtWidgets.QApplication(sys.argv);app.setApplicationVersion(VERSION);app.setQuitOnLastWindowClosed(False)
    from wheel_guard import WheelGuard
    app._wheel_guard=WheelGuard(app);app.installEventFilter(app._wheel_guard)
    app.setWindowIcon(QtGui.QIcon(str(RESOURCES/'brand_210'/'BABEL.ico')))
    fonts=load_fonts()
    font = QtGui.QFont(fonts['ui'],10) if fonts.get('ui') else app.font()
    screen = app.primaryScreen()
    app.setFont(ensure_point_font(font, screen.logicalDotsPerInch() if screen else 96.0))
    import threading
    from startup_check import run_checks
    class CheckSignals(QtCore.QObject):
        progress=QtCore.Signal(int,int)
        done=QtCore.Signal(object,object)
    splash=QtWidgets.QWidget(None,QtCore.Qt.WindowType.SplashScreen|QtCore.Qt.WindowType.FramelessWindowHint);splash.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground);layout=QtWidgets.QVBoxLayout(splash);logo=QtWidgets.QLabel();logo.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter);image=QtGui.QPixmap(str(RESOURCES/'brand_210'/'BABEL_01_Wave_Square_Alpha.png'));logo.setPixmap(image.scaled(340,340,QtCore.Qt.AspectRatioMode.KeepAspectRatio,QtCore.Qt.TransformationMode.SmoothTransformation));layout.addWidget(logo);bar=QtWidgets.QProgressBar();bar.setTextVisible(False);bar.setFixedHeight(6);bar.setRange(0,8);layout.addWidget(bar);splash.show()
    signals=CheckSignals();signals.progress.connect(lambda n,total:bar.setValue(n));state={};check_timeout=QtCore.QTimer();check_timeout.setSingleShot(True)
    def checked(warnings,error):
        if state.get('done'):return
        state['done']=True;check_timeout.stop()
        splash.close()
        if error:
            print('[ERROR] 기동 점검: '+str(error),flush=True);QtWidgets.QMessageBox.critical(None,'기동 점검 오류',str(error));app.exit(1);return
        try:
            for warning in warnings:print('[WARNING] 기동 점검: '+warning,flush=True)
            state['window']=MainWindow();state['window'].show();app.setQuitOnLastWindowClosed(True)
        except Exception as exc:
            import traceback;traceback.print_exc();QtWidgets.QMessageBox.critical(None,'기동 오류',str(exc));app.exit(1)
    signals.done.connect(checked)
    check_timeout.timeout.connect(lambda:checked([],'기동 점검 시간이 초과되었습니다. 파일 및 저장 경로를 확인하세요.'));check_timeout.start(30000)
    def check_worker():
        try:signals.done.emit(run_checks(ROOT,signals.progress.emit),None)
        except Exception as exc:signals.done.emit([],str(exc))
    threading.Thread(target=check_worker,name='startup-check',daemon=True).start()
    completed=False
    try:
        code=app.exec();completed=code==0;return code
    finally:
        if session:session.close(remove=completed)
if __name__=='__main__':sys.exit(main())




