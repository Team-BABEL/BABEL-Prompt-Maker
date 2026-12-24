"""BABEL Windows GUI: existing engine and experimental H3 timeline service."""
import json
import sys
import threading
import uuid
import traceback
import time
from session_log import log,set_request
from pathlib import Path
from PySide6 import QtCore, QtWidgets, QtGui
from babel_phase2.engine import generate
from babel_phase2.server import LlamaServer
from babel_phase2.service import TimelineReviewService

from babel_paths import ROOT
class Signals(QtCore.QObject):
    finished = QtCore.Signal(str, object, object)
    progress = QtCore.Signal(str)
    generation_ready = QtCore.Signal()

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, root=ROOT, server=None, profile_root=None):
        super().__init__(); self.root=Path(root); self.profile_root=Path(profile_root) if profile_root is not None else self.root/'generators'; self.setWindowTitle('BABEL — 프롬프트 생성기'); self.resize(1200,820)
        self.server=server or LlamaServer(self.root/'runtime/llama-server.exe',self.root/'models/Qwen3-4B-Q8_0.gguf',threads=4,context=4096,startup_timeout=90,request_timeout=90)
        self.service=TimelineReviewService(self.server,self.profile_root); self.started=False; self.busy=False; self.closing=False; self.cleaned=False; self.display_kind=None; self.worker=None
        self.signals=Signals(); self.signals.finished.connect(self._finished); self.signals.progress.connect(self.server_status_text)
        self._build(); self._generators(); self._changed_generator()
    def _build(self):
        self.setStyleSheet('QWidget {background:#171a20;color:#e8edf5;font-size:13px;} QLineEdit,QTextEdit,QPlainTextEdit,QComboBox,QTableWidget {background:#222833;border:1px solid #465063;border-radius:4px;padding:5px;} QPushButton {background:#354c70;border:0;border-radius:4px;padding:8px;} QPushButton:disabled {color:#7f8792;background:#2a3038;} QHeaderView::section {background:#30394a;padding:5px;}')
        central=QtWidgets.QWidget(); self.setCentralWidget(central); outer=QtWidgets.QVBoxLayout(central)
        title=QtWidgets.QLabel('BABEL  |  한국어 → 영어 프롬프트'); title.setStyleSheet('font-size:20px;font-weight:600;'); outer.addWidget(title)
        self.server_status=QtWidgets.QLabel('모델: Qwen3-4B-Q8_0  ·  서버: 중지'); self.info=QtWidgets.QLabel('생성 시 서버를 시작합니다.'); self.info.setWordWrap(True); outer.addWidget(self.server_status); outer.addWidget(self.info)
        config=QtWidgets.QGridLayout(); outer.addLayout(config)
        self.generator=QtWidgets.QComboBox();self.profile=QtWidgets.QComboBox();self.workflow=QtWidgets.QComboBox();self.mode=QtWidgets.QComboBox();self.mode.addItems(['T2VA','I2VA','FL2VA','L2VA','reference'])
        for col,(name,w) in enumerate([('생성기',self.generator),('프로파일',self.profile),('작업',self.workflow),('H3 모드',self.mode)]):config.addWidget(QtWidgets.QLabel(name),0,col);config.addWidget(w,1,col)
        self.generator.currentIndexChanged.connect(self._changed_generator);self.workflow.currentIndexChanged.connect(self._workflow_changed);self.profile.currentIndexChanged.connect(self._selection_changed);self.mode.currentIndexChanged.connect(self._selection_changed)
        split=QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal);outer.addWidget(split,1)
        left=QtWidgets.QWidget(); l=QtWidgets.QVBoxLayout(left); split.addWidget(left)
        l.addWidget(QtWidgets.QLabel('한국어 입력'));self.source=QtWidgets.QPlainTextEdit();self.source.setPlaceholderText('장면을 입력하세요. 타임라인 예: 0~2초: 문이 열린다.');l.addWidget(self.source,2)
        l.addWidget(QtWidgets.QLabel('네거티브 입력 (지원 프로파일만)'));self.negative=QtWidgets.QLineEdit();l.addWidget(self.negative)
        l.addWidget(QtWidgets.QLabel('추가 옵션 JSON (참조·시간·LoRA 등)'));self.options=QtWidgets.QPlainTextEdit('{}');self.options.setMaximumHeight(100);l.addWidget(self.options)
        l.addWidget(QtWidgets.QLabel('타임라인 음향 / 배경음악 (요청 없으면 N/A)'));audio=QtWidgets.QHBoxLayout();self.sound=QtWidgets.QLineEdit('N/A');self.music=QtWidgets.QLineEdit('N/A');audio.addWidget(self.sound);audio.addWidget(self.music);l.addLayout(audio)
        self.generate_btn=QtWidgets.QPushButton('프롬프트 생성');self.generate_btn.clicked.connect(self.start_generation);l.addWidget(self.generate_btn)
        right=QtWidgets.QWidget();r=QtWidgets.QVBoxLayout(right);split.addWidget(right)
        r.addWidget(QtWidgets.QLabel('생성 결과 / 미리보기'));self.output=QtWidgets.QPlainTextEdit();self.output.setReadOnly(True);r.addWidget(self.output,2)
        self.copy_btn=QtWidgets.QPushButton('결과 복사');self.copy_btn.clicked.connect(self.copy_result);r.addWidget(self.copy_btn)
        r.addWidget(QtWidgets.QLabel('타임라인 샷별 검토'));self.table=QtWidgets.QTableWidget(0,4);self.table.setHorizontalHeaderLabels(['샷','시간','한국어 원문','영어 설명']);self.table.horizontalHeader().setSectionResizeMode(2,QtWidgets.QHeaderView.ResizeMode.Stretch);self.table.horizontalHeader().setSectionResizeMode(3,QtWidgets.QHeaderView.ResizeMode.Stretch);self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers);self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows);self.table.itemSelectionChanged.connect(self._choose_shot);r.addWidget(self.table,2)
        self.edit=QtWidgets.QLineEdit();self.edit.setPlaceholderText('선택한 샷의 영어 설명');r.addWidget(self.edit)
        buttons=QtWidgets.QHBoxLayout();r.addLayout(buttons);self.revise_btn=QtWidgets.QPushButton('수정 반영');self.approve_btn=QtWidgets.QPushButton('검토 승인');self.save_btn=QtWidgets.QPushButton('세션 저장');self.load_btn=QtWidgets.QPushButton('세션 불러오기')
        for w in (self.revise_btn,self.approve_btn,self.save_btn,self.load_btn):buttons.addWidget(w)
        self.revise_btn.clicked.connect(self.revise);self.approve_btn.clicked.connect(self.approve);self.save_btn.clicked.connect(self.save_dialog);self.load_btn.clicked.connect(self.load_dialog)
        self.review_status=QtWidgets.QLabel('검토 세션 없음');r.addWidget(self.review_status);split.setSizes([470,730]);self._actions()
    def server_status_text(self,text):self.server_status.setText('모델: Qwen3-4B-Q8_0  ·  서버: '+text)
    def _generators(self):
        for path in sorted(self.profile_root.iterdir()):
            if path.is_dir() and (path/'profile.json').is_file():self.generator.addItem(path.name,path.name)
    def _changed_generator(self,*_):
        gen=self.generator.currentData();self.profile.blockSignals(True);self.profile.clear()
        if gen:
            base=self.profile_root/gen
            for path in [base/'profile.json']+sorted((base/'variants').glob('*/profile.json')):
                if path.is_file():
                    try:
                        p=json.loads(path.read_text(encoding='utf-8-sig'));variant=None if path.parent==base else path.parent.name
                        if p.get('generator_id')!=gen or not isinstance(p.get('profile_id'),str) or not isinstance(p.get('model_version'),str):raise ValueError('프로파일 식별 또는 이름 오류')
                        self.profile.addItem(p['profile_id']+' — '+p['model_version'],variant)
                    except (OSError,ValueError,TypeError) as exc:
                        self.info.setText('프로파일 오류: '+str(path)+' — '+str(exc))
        self.profile.blockSignals(False);self.workflow.blockSignals(True);self.workflow.clear();self.workflow.addItem('일반 생성','normal')
        if gen=='minimax_h3':self.workflow.addItem('타임라인 검토 (T2VA)','timeline')
        self.workflow.blockSignals(False);self.mode.setCurrentIndex(0);self.options.setPlainText('{}');self.negative.clear();self._workflow_changed()
    def _selection_changed(self,*_):
        if not self.busy:self.display_kind=None;self.output.clear();self._actions()
    def _workflow_changed(self,*_):
        tl=self.workflow.currentData()=='timeline';self.mode.setEnabled(self.generator.currentData()=='minimax_h3' and not tl);self.sound.setEnabled(tl);self.music.setEnabled(tl);self._selection_changed()
    def _actions(self):
        tl=self.workflow.currentData()=='timeline';session=self.service.status()['has_session'];ready=tl and session and not self.busy
        for w in (self.revise_btn,self.approve_btn,self.save_btn,self.table,self.edit):w.setEnabled(ready)
        self.load_btn.setEnabled(tl and not self.busy);self.copy_btn.setEnabled(bool(self.display_kind) and not self.busy);self.generate_btn.setEnabled(not self.busy and not self.closing)
        for w in (self.generator,self.profile,self.workflow,self.source,self.options,self.negative):w.setEnabled(not self.busy and not self.closing)
        self.mode.setEnabled(not self.busy and self.generator.currentData()=='minimax_h3' and not tl);self.sound.setEnabled(not self.busy and tl);self.music.setEnabled(not self.busy and tl)
    def _run(self,kind,fn):
        if self.busy or self.closing:return False
        self.busy=True
        if kind not in ('normal','timeline'):self.info.setText('처리 중…')
        self._actions()
        request=uuid.uuid4().hex[:12] if kind in ('normal','timeline') else '-'
        self._current_request_id=request
        def work():
            set_request(request);started=time.monotonic()
            log('INFO','ENGINE',f'Started kind={kind}')
            try:
                value=fn();log('INFO','ENGINE',f'Completed elapsed={time.monotonic()-started:.3f}s');self.signals.finished.emit(kind,value,None)
            except Exception as exc:
                frames=' > '.join(f'{Path(x.filename).name}:{x.lineno}:{x.name}' for x in traceback.extract_tb(exc.__traceback__))
                log('ERROR','ENGINE',f'{getattr(exc, "code", type(exc).__name__)} elapsed={time.monotonic()-started:.3f}s request failed')
                # Keep the engine reason, including measured preflight counts, out of the UI.
                if str(exc).startswith(('E1001:', 'E1005:', 'E1006:', 'E1008:', 'E1009:')):
                    log('ERROR','INFERENCE',str(exc))
                log('DEBUG','TRACEBACK','Exception locations: '+frames)
                self.signals.finished.emit(kind,None,f'{type(exc).__name__}: {exc} [요청 {request}]')
            finally:set_request(None)
        self.worker=threading.Thread(target=work,name='babel-worker');self.worker.start();return True
    def _ensure_server(self):
        if hasattr(self,'config') and (not self.config.get('model_path') or not Path(self.config['model_path']).is_file()):raise ValueError('GGUF 모델 경로를 확인하세요. 설정에서 모델을 선택하고 저장하세요.')
        if self.started and self.server.process and self.server.process.poll() is None:
            if hasattr(self.server,'model') and hasattr(self,'config') and Path(self.server.model).resolve()!=Path(self.config['model_path']).resolve():
                raise RuntimeError('선택한 모델과 서버에 로딩된 모델이 다릅니다. 서버를 종료하고 다시 시작하세요.')
            return
        self.started=False;self.server.close();self.signals.progress.emit('시작 중');self.server.start();self.started=True;self.signals.progress.emit('준비됨')
    def start_generation(self):
        try:
            options=json.loads(self.options.toPlainText());
            if not isinstance(options,dict):raise ValueError('추가 옵션은 JSON 객체여야 합니다.')
            if self.negative.text().strip():
                if 'negative_ko' in options:raise ValueError('네거티브를 두 곳에 입력했습니다.')
                options['negative_ko']=self.negative.text().strip()
            gen=self.generator.currentData();variant=self.profile.currentData();source=self.source.toPlainText();tl=self.workflow.currentData()=='timeline';mode=self.mode.currentText();sound=self.sound.text();music=self.music.text()
            if not source.strip():raise ValueError('한국어 입력을 작성하세요.')
            if tl and (options or variant is not None):raise ValueError('타임라인 검토는 H3 기본 프로파일만 지원하며 추가 JSON·네거티브는 사용할 수 없습니다.')
            if gen=='minimax_h3' and not tl:
                if 'mode' in options and options['mode']!=mode:raise ValueError('선택한 H3 모드와 옵션의 mode가 다릅니다.')
                options['mode']=mode
        except Exception as exc:self.info.setText('입력 오류: '+str(exc));return
        def task():
            self._ensure_server()
            return self.service.generate(source,sound,music) if tl else generate(self.server,self.profile_root,gen,source,variant,options)
        self._run('timeline' if tl else 'normal',task)
    def _finished(self,kind,value,error):
        if self.worker:self.worker.join();self.worker=None
        self.busy=False
        if error:
            self.info.setText('오류: '+error)
            if kind=='close':
                self.closing=False; self._actions(); return
            if not self.started or not self.server.process or self.server.process.poll() is not None:
                self.started=False; self.server_status_text('오류 / 재시도 가능')
        elif kind=='close':
            self.cleaned=True;self.close();return
        elif kind=='timeline':self._render_review(value);self.info.setText('생성 완료. 의미를 확인하고 승인하세요.')
        else:
            self.display_kind='normal'; text=value['prompt'];
            if value.get('negative'):text+='\n\n[네거티브 프롬프트]\n'+value['negative']
            self.output.setPlainText(text);self.info.setText('생성 완료. 의미를 확인하세요.')
        self._actions()
        if self.closing:self._begin_close()
    def _render_review(self,review):
        self.display_kind='timeline';self.output.setPlainText(review['prompt']);self.table.setRowCount(len(review['review_shots']))
        for row,s in enumerate(review['review_shots']):
            for col,val in enumerate((s['shot_id'],f"{s['start']:g}–{s['end']:g}초",s['korean'],s['english'])):self.table.setItem(row,col,QtWidgets.QTableWidgetItem(str(val)))
        self.review_status.setText('의미 검토: '+review['semantic_review']+(' · 승인 필요' if review['requires_user_approval'] else ' · 승인됨'));self._actions()
    def _choose_shot(self):
        row=self.table.currentRow()
        if row>=0 and self.table.item(row,3):self.edit.setText(self.table.item(row,3).text())
    def revise(self):
        try:
            row=self.table.currentRow()
            if row<0:raise ValueError('수정할 샷을 선택하세요.')
            self._render_review(self.service.revise(int(self.table.item(row,0).text()),self.edit.text()));self.info.setText('수정 반영됨. 다시 승인해야 합니다.')
        except Exception as e:self.info.setText('수정 오류: '+str(e))
    def approve(self):
        try:self._render_review(self.service.approve());self.info.setText('사용자 승인 완료')
        except Exception as e:self.info.setText('승인 오류: '+str(e))
    def copy_result(self):
        try:
            if self.display_kind=='timeline' and self.service.status()['semantic_review']!='approved':
                raise ValueError('승인 후 최종 프롬프트를 복사할 수 있습니다.')
            text=self.service.export() if self.display_kind=='timeline' else self.output.toPlainText()
            if not text:raise ValueError('복사할 결과가 없습니다.')
            QtWidgets.QApplication.clipboard().setText(text);self.info.setText('클립보드에 복사했습니다.')
        except Exception as e:self.info.setText('복사 오류: '+str(e))
    def save_to(self,path):self.service.save(path);self.info.setText('세션을 저장했습니다.')
    def load_from(self,path):self._render_review(self.service.load(path));self.info.setText('세션을 불러왔습니다.')
    def save_dialog(self):
        path,_=QtWidgets.QFileDialog.getSaveFileName(self,'검토 세션 저장',getattr(self,'config',{}).get('output_dir',''),'JSON (*.json)')
        if path:
            try:self.save_to(path)
            except Exception as e:self.info.setText('저장 오류: '+str(e))
    def load_dialog(self):
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,'검토 세션 불러오기',getattr(self,'config',{}).get('output_dir',''),'JSON (*.json)')
        if path:
            try:self.load_from(path)
            except Exception as e:self.info.setText('불러오기 오류: '+str(e))
    def _begin_close(self):
        if self.busy:return
        self.busy=True;self.server_status_text('종료 중');self.info.setText('서버를 종료하는 중…');self._actions()
        def cleanup():
            try:self.server.close();self.signals.finished.emit('close',None,None)
            except Exception as exc:self.signals.finished.emit('close',None,f'{type(exc).__name__}: {exc}')
        self.worker=threading.Thread(target=cleanup,name='babel-cleanup');self.worker.start()
    def closeEvent(self,event):
        if self.cleaned:event.accept();return
        event.ignore();self.closing=True;self.info.setText('작업 완료 후 종료합니다…');self._begin_close()

def main():
    app=QtWidgets.QApplication(sys.argv)
    font_id=QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/malgun.ttf')
    families=QtGui.QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
    if families: app.setFont(QtGui.QFont(families[0], 10))
    window=MainWindow();window.show();sys.exit(app.exec())
if __name__=='__main__':main()




