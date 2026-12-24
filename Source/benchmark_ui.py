"""Benchmark pages hosted in the existing main workspace."""
import json,threading
from html import escape
from datetime import datetime
from pathlib import Path
from PySide6 import QtCore,QtGui,QtWidgets
from app_data import atomic_json,data_root,list_profiles
from babel_paths import MODELS
from benchmark_core import discover_models,run_benchmark,save_pair,summarize
from components import Disclosure,label,panel
from benchmark_prompts import example
from model_combo import ModelCombo
from storage_ui import notify_saved

COLORS=('#3B82F6','#C052D4','#E08A1E')
def display(value,suffix=''):
 return 'N/A' if value is None else f'{value:.2f}{suffix}'

class PerformanceCard(QtWidgets.QFrame):
 def __init__(self,index):
  super().__init__();self.setObjectName('panel');self.index=index
  layout=QtWidgets.QVBoxLayout(self);layout.setContentsMargins(14,12,14,12);layout.setSpacing(10)
  header=QtWidgets.QHBoxLayout();header.setSpacing(8);accent=QtWidgets.QFrame();accent.setFixedSize(4,22);accent.setStyleSheet('background:'+COLORS[index%len(COLORS)]+';border:0;border-radius:2px;');header.addWidget(accent)
  self.name=QtWidgets.QLabel();self.name.setStyleSheet('font-weight:700;background:transparent;border:0;');self.name.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,QtWidgets.QSizePolicy.Policy.Preferred);header.addWidget(self.name,1)
  self.success=QtWidgets.QLabel();self.success.setStyleSheet('color:#168341;background:transparent;border:0;');self.failure=QtWidgets.QLabel();self.failure.setStyleSheet('color:#c33838;background:transparent;border:0;');header.addWidget(self.success);header.addWidget(self.failure);layout.addLayout(header)
  line=QtWidgets.QFrame();line.setFrameShape(QtWidgets.QFrame.Shape.HLine);line.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken);layout.addWidget(line)
  grid=QtWidgets.QGridLayout();grid.setHorizontalSpacing(16);grid.setVerticalSpacing(10);layout.addLayout(grid);self.values=[]
  for i,(title,unit) in enumerate((('평균 생성 시간','초'),('첫 토큰 응답','초'),('출력 TPS','t/s'),('프롬프트 TPS','t/s'),('최대 서버 RAM','GiB'),('평균 CPU','%'))):
   cell=QtWidgets.QWidget();cell.setStyleSheet('background:transparent;');box=QtWidgets.QVBoxLayout(cell);box.setContentsMargins(0,0,0,0);box.setSpacing(2);caption=label(title,'minor');box.addWidget(caption)
   row=QtWidgets.QHBoxLayout();row.setSpacing(4);value=QtWidgets.QLabel('N/A');value.setStyleSheet('font-size:18pt;font-weight:700;background:transparent;border:0;');row.addWidget(value);unit_label=label(unit,'minor');row.addWidget(unit_label,0,QtCore.Qt.AlignmentFlag.AlignBottom);row.addStretch();box.addLayout(row);grid.addWidget(cell,i//3,i%3);grid.setColumnStretch(i%3,1);self.values.append((value,unit_label))
 def set_result(self,row):
  s=summarize(row);runs=[r for r in row['runs'] if r['status']=='success'];first=[r.get('first_token_seconds') for r in runs if r.get('first_token_seconds') is not None];prompt=[r.get('prompt_tps') for r in runs if r.get('prompt_tps') is not None];name=row['model']['name'];self.full_name=f'{self.index+1}. {name}';self._update_name();self.name.setToolTip(name);self.setToolTip(name)
  self.success.setText(f"성공 {s['success']}/{len(row['runs'])}");self.failure.setText(f"실패 {s['failure']}");ram=s['server_memory']['max'];values=(s['generation_seconds']['mean'],sum(first)/len(first) if first else None,s['output_tps']['mean'],sum(prompt)/len(prompt) if prompt else None,ram/1024**3 if ram is not None else None,s['cpu_percent']['mean'])
  for (widget,unit),value in zip(self.values,values):widget.setText(display(value));unit.setVisible(value is not None)
 def _update_name(self):
  if hasattr(self,'full_name'):self.name.setText(self.name.fontMetrics().elidedText(self.full_name,QtCore.Qt.TextElideMode.ElideRight,max(1,self.name.width())))
 def resizeEvent(self,event):
  super().resizeEvent(event);self._update_name()

class Graph(QtWidgets.QWidget):
 def __init__(self):super().__init__();self.rows=[];self.setMinimumHeight(300)
 def paintEvent(self,event):
  painter=QtGui.QPainter(self);fg=self.palette().color(QtGui.QPalette.ColorRole.Text);painter.setPen(fg)
  metrics=[('생성 시간',lambda s:s['generation_seconds']['mean']),('생성 TPS',lambda s:s['output_tps']['mean']),('최대 서버 RAM',lambda s:s['server_memory']['max']),('평균 CPU',lambda s:s['cpu_percent']['mean'])]
  if not self.rows:painter.drawText(self.rect(),QtCore.Qt.AlignmentFlag.AlignCenter,'측정 결과 없음');return
  width=max(30,self.width()-230);height=max(1,(self.height()-20)//4)
  for i,(title,selector) in enumerate(metrics):
   y=8+i*height;painter.setPen(fg);painter.drawText(4,y+14,title)
   sources=([{'model':self.rows[0]['model'],'runs':[r]} for r in self.rows[0]['runs']] if len(self.rows)==1 else self.rows)
   values=[selector(summarize(row)) for row in sources];maxval=100 if i==3 else max([v for v in values if v is not None]+[0])
   for j,value in enumerate(values):
    yj=y+18+j*17
    painter.setPen(fg);painter.drawText(100,yj+10,str(j+1))
    if value is not None and maxval>0:painter.fillRect(QtCore.QRectF(120,yj,width*value/maxval,11),QtGui.QColor(COLORS[0 if len(self.rows)==1 else j%len(COLORS)]))
    painter.setPen(fg);painter.drawText(125+width,yj+10,display(value/1024**3 if value is not None and i==2 else value,' GiB' if i==2 else '%' if i==3 else ''))
  painter.end()

class Bridge(QtCore.QObject):
 progress=QtCore.Signal(object)
 finished=QtCore.Signal(str,object)

class FlexibleBenchmarkBody(QtWidgets.QWidget):
 def minimumSizeHint(self):return QtCore.QSize(0,0)

class BenchmarkController(QtCore.QObject):
 def __init__(self,window):
  super().__init__(window);self.w=window;self.results={'single':[],'multi':[]};self.saved_ids=set();self.pages={};self.running=False;self.cancel_event=None;self.bridge=Bridge(self);self.bridge.progress.connect(self.progress);self.bridge.finished.connect(self.finished)
  for kind in ('single','multi'):self.pages[kind]=self._page(kind);window.pages.addWidget(self.pages[kind]['page'])
 def _page(self,kind):
  outer=QtWidgets.QWidget();layout=QtWidgets.QVBoxLayout(outer);header=QtWidgets.QHBoxLayout();header.addWidget(label('단일 모델 벤치마크' if kind=='single' else '멀티모델 벤치마크','heading'));header.addStretch();back=QtWidgets.QPushButton('설정으로 돌아가기');back.clicked.connect(lambda:self.w.navigate('settings'));header.addWidget(back);layout.addLayout(header)
  split=QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal);layout.addWidget(split,1);areas=[]
  for _ in range(2):
   scroll=QtWidgets.QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff);body=FlexibleBenchmarkBody();body.setMinimumWidth(0);scroll.setWidget(body);box=QtWidgets.QVBoxLayout(body);box.setSizeConstraint(QtWidgets.QLayout.SizeConstraint.SetNoConstraint);box.setContentsMargins(8,8,8,8);box.setSpacing(8);split.addWidget(scroll);areas.append(box)
  left,right=areas;models=[];counts=[];form=QtWidgets.QFormLayout()
  for i in range(1 if kind=='single' else 3):
   row=QtWidgets.QWidget();row_layout=QtWidgets.QHBoxLayout(row);row_layout.setContentsMargins(0,0,0,0);combo=ModelCombo();combo.setMinimumWidth(0);combo.setSizeAdjustPolicy(QtWidgets.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);combo.setMinimumContentsLength(8);combo.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding,QtWidgets.QSizePolicy.Policy.Fixed);count=QtWidgets.QSpinBox();count.setRange(1,50);count.setValue(3);count.setSuffix('회');count.setMaximumWidth(86);row_layout.addWidget(combo,1);row_layout.addWidget(count);form.addRow('모델' if kind=='single' else f'모델 {i+1}',row);models.append(combo);counts.append(count)
  left.addLayout(form);refresh=QtWidgets.QPushButton('모델 목록 갱신');left.addWidget(refresh)
  profile=QtWidgets.QComboBox();left.addWidget(label('테스트 프로파일','minor'));left.addWidget(profile)
  for row in list_profiles(self.w.profile_root):
   if not row['error']:profile.addItem(row['generator']+' / '+str(row['variant'] or '기본'),(row['generator'],row['variant']))
  forms=QtWidgets.QFormLayout();warm=QtWidgets.QSpinBox();warm.setRange(0,10);warm.setValue(1);warm.setSpecialValueText('사용 안 함');warm.setMaximumWidth(125);cool=QtWidgets.QSpinBox();cool.setRange(0,300);cool.setValue(5);cool.setSuffix('초');cool.setSpecialValueText('사용 안 함');cool.setMaximumWidth(125);forms.addRow('워밍업',warm);forms.addRow('쿨다운',cool);left.addLayout(forms)
  left.addWidget(label('테스트 유형','minor'));test_type=QtWidgets.QComboBox();test_type.addItem('단문 테스트','short');test_type.addItem('장문 테스트','long');test_type.addItem('사용자 지정 테스트','custom');left.addWidget(test_type)
  left.addWidget(label('테스트 프롬프트','minor'));prompt=QtWidgets.QPlainTextEdit();prompt.setPlaceholderText('테스트할 한국어 장면 설명');prompt.setMinimumHeight(100);prompt.setLineWrapMode(QtWidgets.QPlainTextEdit.LineWrapMode.WidgetWidth);left.addWidget(prompt)
  buttons=QtWidgets.QHBoxLayout();start=QtWidgets.QPushButton('벤치마크 시작');cancel=QtWidgets.QPushButton('취소');cancel.setEnabled(False);start.setMinimumWidth(0);cancel.setMinimumWidth(0);start.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,QtWidgets.QSizePolicy.Policy.Fixed);cancel.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,QtWidgets.QSizePolicy.Policy.Fixed);buttons.addWidget(start,1);buttons.addWidget(cancel,1);left.addLayout(buttons);bar=QtWidgets.QProgressBar();left.addWidget(bar);state=label('대기');state.setWordWrap(True);left.addWidget(state);left.addStretch()
  right.addWidget(label('핵심 성능 지표','heading'));summary=label('측정 결과 없음');summary.setWordWrap(True);right.addWidget(summary);cards=[]
  for i in range(3):
   card=PerformanceCard(i);card.hide();right.addWidget(card);cards.append(card)
  right.addWidget(label('성능 그래프','heading'));graph=Graph();right.addWidget(graph)
  details=Disclosure('상세 측정 및 오류');details_layout=QtWidgets.QVBoxLayout(details.body);detail=QtWidgets.QPlainTextEdit();detail.setReadOnly(True);details_layout.addWidget(detail);right.addWidget(details)
  originals=Disclosure('회차별 생성 원문');originals_layout=QtWidgets.QVBoxLayout(originals.body);raw=QtWidgets.QPlainTextEdit();raw.setReadOnly(True);originals_layout.addWidget(raw);right.addWidget(originals)
  results_buttons=QtWidgets.QHBoxLayout();save=QtWidgets.QPushButton('결과 저장');clear=QtWidgets.QPushButton('결과 초기화');results_buttons.addWidget(save);results_buttons.addWidget(clear);right.addLayout(results_buttons);stored=label('세션 결과 없음','minor');right.addWidget(stored);right.addStretch()
  page={'page':outer,'split':split,'models':models,'counts':counts,'profile':profile,'test_type':test_type,'custom_text':'','previous_type':'short','warm':warm,'cool':cool,'prompt':prompt,'start':start,'cancel':cancel,'bar':bar,'state':state,'summary':summary,'cards':cards,'graph':graph,'detail':detail,'raw':raw,'details_box':details,'originals_box':originals,'stored':stored,'clear':clear,'save':save}
  def set_prompt():
   selected=test_type.currentData()
   if page['previous_type']=='custom':page['custom_text']=prompt.toPlainText()
   data=profile.currentData();item=example(data[0],selected) if data else None
   prompt.setReadOnly(selected!='custom');prompt.setPlainText(page['custom_text'] if selected=='custom' else item['text'] if item else '');page['previous_type']=selected
  test_type.currentIndexChanged.connect(set_prompt);profile.currentIndexChanged.connect(set_prompt);set_prompt()
  details.toggle.toggled.connect(lambda *_:self.render(kind));originals.toggle.toggled.connect(lambda *_:self.render(kind))
  refresh.clicked.connect(lambda:self.refresh(kind));start.clicked.connect(lambda:self.start(kind));cancel.clicked.connect(self.cancel);save.clicked.connect(lambda:self.save(kind));clear.clicked.connect(lambda:self.clear(kind));split.splitterMoved.connect(lambda *_:self.save_split(kind));return page
 def open(self,kind):
  self.refresh(kind);p=self.pages[kind];self.w.pages.setCurrentWidget(p['page']);self.w._set_generation_nav(-1)
  sizes=self.w._appearance.get('benchmark_split_'+kind)
  if isinstance(sizes,list) and len(sizes)==2 and all(type(x) is int and x>0 for x in sizes):p['split'].setSizes(sizes)
  else:p['split'].setSizes([450,550])
  self.render(kind)
 def save_split(self,kind):
  sizes=self.pages[kind]['split'].sizes()
  if len(sizes)==2 and all(x>0 for x in sizes):
   try:self.w._appearance['benchmark_split_'+kind]=sizes;atomic_json(data_root()/'appearance.json',self.w._appearance)
   except OSError as exc:self.w.settings_msg.setText('분할선 저장 오류: '+str(exc))
 def refresh(self,kind):
  models=self.w._refresh_model_list()
  for combo in self.pages[kind]['models']:
   current=combo.currentData();old=current.get('path') if isinstance(current,dict) else None;combo.blockSignals(True);combo.clear();combo.addItem('모델 선택',None)
   for item in models:combo.addItem(f"{item['name']}  ·  {item['size_bytes']/1024**3:.2f} GiB  ·  {item['quantization'] or 'N/A'}",item)
   for i in range(1,combo.count()):
    if combo.itemData(i)['path']==old:combo.setCurrentIndex(i);break
   combo.blockSignals(False)
 def start(self,kind):
  if self.running or self.w.busy or self.w.closing:return
  p=self.pages[kind];selected=[(combo.currentData(),count.value()) for combo,count in zip(p['models'],p['counts']) if combo.currentData()]
  models=[x[0] for x in selected];counts=[x[1] for x in selected];profile=p['profile'].currentData();prompt=p['prompt'].toPlainText()
  if len(models)<(2 if kind=='multi' else 1) or len({m['path'].casefold() for m in models})!=len(models) or not profile or not prompt.strip():p['state'].setText('서로 다른 모델과 프로파일 및 테스트 프롬프트를 확인하세요.');return
  self.running=True;self.cancel_event=threading.Event();self.active_request={'lock':threading.Lock(),'process':None};self.kind=kind;self.w.busy=True;self.w._actions()
  for q in self.pages.values():q['start'].setEnabled(False);q['clear'].setEnabled(False);q['cancel'].setEnabled(q is p)
  p['bar'].setValue(0);p['state'].setText('모델 로딩 준비 · ETA 계산 중');config=dict(self.w.config)
  # All widget values used by the worker are snapshotted before it starts.
  warm,cool=p['warm'].value(),p['cool'].value();test_type=p['test_type'].currentData();standard=example(profile[0],test_type)
  def execute():
   try:result=run_benchmark(self.w.server,config,self.w.profile_root,models,profile[0],profile[1],prompt,counts,warm,cool,self.cancel_event,self.bridge.progress.emit,active_request=self.active_request)
   except Exception as exc:result={'type':kind,'status':'failed','errors':[f'{type(exc).__name__}: {exc}'],'models':[],'created_at':datetime.now().isoformat(),'environment':{},'settings':{},'profile':{},'prompt':prompt}
   result['test_type']=test_type;result['standard_example']={k:v for k,v in standard.items() if k!='text'} if standard else None;self.bridge.finished.emit(kind,result)
  self.worker=threading.Thread(target=execute,name='babel-benchmark',daemon=True);self.worker.start()
 def cancel(self):
  if self.running:
   self.cancel_event.set();self.pages[self.kind]['state'].setText('취소 요청됨 · 서버 정리 중')
   with self.active_request['lock']:
    process=self.active_request['process']
    try:
     if process and process.poll() is None:process.terminate()
    except (OSError,AttributeError):pass
 def progress(self,event):
  if not self.running:return
  proc=self.w.server.process;online=bool(proc and proc.poll() is None)
  if online!=self.w.started:self.w.started=online;self.w.server_status_text('준비됨' if online else '중지');self.w._actions()
  self.stage=event['stage'];p=self.pages[self.kind];total=event['total'];p['bar'].setMaximum(total);p['bar'].setValue(event['done']);eta=event['eta_seconds'];p['state'].setText(event['stage']+' · '+event['detail']+' · ETA '+(f'{eta:.0f}초' if eta is not None else '계산 중'))
 def finished(self,kind,result):
  self.results[kind].append(result);self.running=False;self.w.busy=False;proc=self.w.server.process;self.w.started=bool(proc and proc.poll() is None);self.w.server_status_text('준비됨' if self.w.started else '중지');self.w._actions()
  for q in self.pages.values():q['start'].setEnabled(True);q['clear'].setEnabled(True);q['cancel'].setEnabled(False)
  self.render(kind);self.pages[kind]['state'].setText({'complete':'완료','failed':'실패','cancelled':'취소'}.get(result['status'],result['status'])+(' · '+result['restore_error'] if result.get('restore_error') else ''))
  if getattr(self.w,'_benchmark_close_pending',False):self.w._benchmark_close_pending=False;QtCore.QTimer.singleShot(0,self.w.close)
 def render(self,kind):
  p=self.pages[kind];reports=self.results[kind];p['stored'].setText(f'현재 세션에 결과 {len(reports)}건 보존 · 종료 시 삭제');rows=reports[-1].get('models',[]) if reports else [];p['graph'].rows=rows;p['graph'].setMinimumHeight(max(300,4*(30+17*len(rows[0]['runs'])) if len(rows)==1 else 300));p['graph'].update()
  summary=[]
  for index,row in enumerate(rows):
   s=summarize(row);marker=f'<span style="color:{COLORS[index%len(COLORS)]}">●</span> ' if kind=='multi' else '';summary.append(marker+escape(f"{row['model']['name']} · 시간 {display(s['generation_seconds']['mean'],'초')} · TPS {display(s['output_tps']['mean'])} · 서버 RAM {display(s['server_memory']['max']/1024**2 if s['server_memory']['max'] is not None else None,' MiB')} · CPU {display(s['cpu_percent']['mean'],'%')} · 성공 {s['success']}/{len(row['runs'])}"))
  p['summary'].setVisible(not rows)
  for index,card in enumerate(p['cards']):
   if index>=len(rows):card.hide();continue
   card.set_result(rows[index]);card.show()
  p['detail'].setPlainText(json.dumps(reports,ensure_ascii=False,indent=2) if reports and p['details_box'].toggle.isChecked() else '')
  p['raw'].setPlainText('\n\n'.join(f"{row['model']['name']} / {r['round']}회\n{r.get('raw') or r.get('error') or 'N/A'}" for report in reports for row in report.get('models',[]) for r in row['runs']) if p['originals_box'].toggle.isChecked() else '')
 def clear(self,kind):
  if self.running:return
  for result in self.results[kind]:self.saved_ids.discard(id(result))
  self.results[kind].clear();self.render(kind)
 def save(self,kind):
  if not self.results[kind]:self.pages[kind]['state'].setText('저장할 결과가 없습니다.');return
  reports=[r for r in self.results[kind] if id(r) not in self.saved_ids]
  if not reports:self.pages[kind]['state'].setText('현재 결과는 이미 저장되었습니다.');return
  self._save_reports(kind,reports)
 def _save_reports(self,kind,reports):
  name='BABEL_Benchmark_'+('Single' if kind=='single' else 'Multi')+'_'+datetime.now().strftime('%Y%m%d_%H%M%S')
  directory=Path(self.w.root)/'Benchmarks'/('Single' if kind=='single' else 'Multi')
  try:
   directory.mkdir(parents=True,exist_ok=True);target=directory/name;number=1
   while target.with_suffix('.json').exists() or target.with_suffix('.md').exists():target=directory/(name+'_'+str(number));number+=1
   paths=save_pair(target,reports);self.saved_ids.update(id(r) for r in reports);self.pages[kind]['state'].setText('저장 완료: '+str(directory.resolve()));notify_saved(self.w,paths)
  except (OSError,ValueError) as exc:
   text='저장 오류: '+str(directory.resolve())+' — '+str(exc);self.pages[kind]['state'].setText(text);QtWidgets.QMessageBox.warning(self.w,'저장 실패',text)
