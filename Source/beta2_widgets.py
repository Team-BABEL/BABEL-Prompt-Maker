"""H3 mode-specific forms. No image files are processed by this application."""
from PySide6 import QtCore,QtWidgets
from components import Disclosure

MODES=('T2VA','I2VA','FL2VA','L2VA','reference')
PRESETS={
 'environment':[('지정 안 함',''),('배경 유지','Keep the background unchanged'),('조명 변화','Changing lighting'),('바람에 의한 환경 변화','Wind changes the environment'),('날씨 변화','Changing weather'),('시간대 변화','Changing time of day'),('배경 흐림','Blurred background'),('직접 입력',None)],
 'composition':[('지정 안 함',''),('익스트림 클로즈업 (Extreme Close-up)','Extreme close-up'),('클로즈업 (Close-up)','Close-up'),('미디엄 클로즈업 (Medium Close-up)','Medium close-up'),('미디엄 샷 (Medium Shot)','Medium shot'),('풀 샷 (Full Shot)','Full shot'),('와이드 샷 (Wide Shot)','Wide shot'),('익스트림 와이드 샷 (Extreme Wide Shot)','Extreme wide shot'),('아이 레벨 (Eye Level)','Eye level'),('로우 앵글 (Low Angle)','Low angle'),('하이 앵글 (High Angle)','High angle'),('오버헤드 샷 (Overhead Shot)','Overhead shot'),('오버 더 숄더 (Over-the-Shoulder)','Over-the-shoulder'),('직접 입력',None)],
 'movement':[('지정 안 함',''),('카메라 고정 (Static)','Static camera'),('돌리 인 (Dolly In)','Dolly in'),('돌리 아웃 (Dolly Out)','Dolly out'),('좌측 팬 (Pan Left)','Pan left'),('우측 팬 (Pan Right)','Pan right'),('틸트 업 (Tilt Up)','Tilt up'),('틸트 다운 (Tilt Down)','Tilt down'),('줌 인 (Zoom In)','Zoom in'),('줌 아웃 (Zoom Out)','Zoom out'),('좌측 오비트 (Orbit Left)','Orbit left'),('우측 오비트 (Orbit Right)','Orbit right'),('피사체 추적 (Tracking)','Tracking shot'),('핸드헬드 (Handheld)','Handheld camera'),('직접 입력',None)]}

class VideoInputs(QtWidgets.QGroupBox):
 def __init__(self,modes,parent=None):
  super().__init__('',parent);self.setObjectName('videoSettings'); self.modes=modes; self.state={}
  layout=QtWidgets.QVBoxLayout(self)
  header=QtWidgets.QHBoxLayout();self.expand_btn=QtWidgets.QToolButton();self.expand_btn.setCheckable(True);self.expand_btn.setText('▸  H3 영상 설정');self.expand_btn.setToolButtonStyle(QtCore.Qt.ToolButtonStyle.ToolButtonTextOnly);self.expand_btn.setStyleSheet('text-align:left;');self.expand_btn.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding,QtWidgets.QSizePolicy.Policy.Preferred);self.expand_btn.setAccessibleName('H3 영상 설정 펼치기 또는 접기');header.addWidget(self.expand_btn);layout.addLayout(header)
  self.active=QtWidgets.QCheckBox('영상 전용 입력 사용');self.active.setChecked(True);self.active.hide()
  self.body=QtWidgets.QWidget();layout.addWidget(self.body);self.body.hide();self.expand_btn.toggled.connect(lambda on:(self.body.setVisible(on and self.active.isChecked()),self.expand_btn.setText(('▾  ' if on else '▸  ')+'H3 영상 설정')));b=QtWidgets.QVBoxLayout(self.body)
  self.forms=QtWidgets.QStackedWidget();self.forms.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,QtWidgets.QSizePolicy.Policy.Preferred);b.addWidget(self.forms)
  for mode in MODES:
   page=QtWidgets.QWidget();form=QtWidgets.QFormLayout(page);c={};self.state[mode]=c
   duration=QtWidgets.QDoubleSpinBox();duration.setRange(.1,600);duration.setValue(4);duration.setSuffix(' 초');c['duration']=duration;form.addRow('영상 길이',duration)
   subjects=QtWidgets.QVBoxLayout();c['subjects']=[];c['subjects_layout']=subjects
   container=QtWidgets.QWidget();container.setLayout(subjects);form.addRow('피사체',container)
   add=QtWidgets.QPushButton('피사체 추가');c['add_subject']=add;add.clicked.connect(lambda checked=False,m=mode:self.add_subject(m));form.addRow(add);self.add_subject(mode)
   for key,title in [('start','시작 장면'),('end','종료 장면'),('retention','유지할 특징')]:
    if key=='start' and mode!='FL2VA' or key=='end' and mode not in ('FL2VA','L2VA') or key=='retention' and mode!='reference':continue
    field=QtWidgets.QLineEdit();c[key]=field;form.addRow(title,field)
   for key,title in [('environment','배경 및 환경 변화'),('composition','카메라 구도'),('movement','카메라 움직임')]:
    box=QtWidgets.QWidget();row=QtWidgets.QBoxLayout(QtWidgets.QBoxLayout.Direction.LeftToRight,box);row.setObjectName('responsiveRow');row.setContentsMargins(0,0,0,0);combo=QtWidgets.QComboBox();edit=QtWidgets.QLineEdit();edit.setPlaceholderText('직접 입력');edit.hide()
    for title2,value in PRESETS[key]:combo.addItem(title2,value)
    combo.currentIndexChanged.connect(lambda i,co=combo,e=edit:e.setVisible(co.currentData() is None));row.addWidget(combo);row.addWidget(edit);c[key+'_preset']=combo;c[key+'_custom']=edit;form.addRow(title,box)
   instructions=QtWidgets.QLineEdit();c['instructions']=instructions;form.addRow('추가 지시사항',instructions)
   timeline=QtWidgets.QCheckBox('타임라인 사용');text=QtWidgets.QPlainTextEdit();text.setPlaceholderText('0~2초: 문이 열린다.\n2~4초: 사람이 들어온다.');text.setMaximumHeight(100);text.hide();timeline.toggled.connect(text.setVisible);c['timeline_toggle']=timeline;c['timeline_text']=text;form.addRow(timeline);form.addRow(text)
   audio=QtWidgets.QCheckBox('오디오 프롬프트 생성');c['audio_enabled']=audio;form.addRow(audio);audio_box=QtWidgets.QWidget();af=QtWidgets.QFormLayout(audio_box)
   hint=QtWidgets.QLabel('대사 원문은 그대로 보존하고 음성 설명은 영어로 변환합니다.');hint.setWordWrap(True);form.addRow(hint)
   legacy=QtWidgets.QLineEdit();legacy.setReadOnly(True);legacy.setPlaceholderText('기존 대사 및 음성 입력');c['audio_dialogue']=legacy
   legacy_toggle=QtWidgets.QCheckBox();legacy_toggle.hide();c['audio_enabled_dialogue']=legacy_toggle
   legacy_row=QtWidgets.QWidget();lh=QtWidgets.QBoxLayout(QtWidgets.QBoxLayout.Direction.LeftToRight,legacy_row);lh.setObjectName('responsiveRow');lh.setContentsMargins(0,0,0,0);lh.addWidget(legacy)
   legacy_kind=QtWidgets.QComboBox();legacy_kind.addItem('기존 입력 분류 선택',None);legacy_kind.addItem('대사 원문','dialogue_text');legacy_kind.addItem('음성 설명','voice');lh.addWidget(legacy_kind)
   move=QtWidgets.QPushButton('선택한 항목으로 이동');lh.addWidget(move);af.addRow('이전 입력 · 분류 필요',legacy_row);legacy_row.hide();legacy.textChanged.connect(lambda text,row=legacy_row:row.setVisible(bool(text)))
   for key,title in [('dialogue_text','대사 원문'),('voice','음성 및 발화 설명'),('ambience','환경음'),('effects','효과음'),('music','배경음악'),('instructions','추가 오디오 지시사항')]:
    toggle=QtWidgets.QCheckBox(title);f=QtWidgets.QLineEdit();f.setEnabled(False);toggle.toggled.connect(f.setEnabled);c['audio_'+key]=f;c['audio_enabled_'+key]=toggle;af.addRow(toggle,f)
   def move_legacy(checked=False,co=c,choice=legacy_kind):
    target=choice.currentData();text=co['audio_dialogue'].text()
    if not target or not text:return
    if co['audio_'+target].text().strip():
     QtWidgets.QMessageBox.warning(self,'입력 확인','대상 입력란이 비어 있을 때만 이전할 수 있습니다.');return
    co['audio_'+target].setText(text);co['audio_enabled_'+target].setChecked(True);co['audio_dialogue'].clear();co['audio_enabled_dialogue'].setChecked(False)
   move.clicked.connect(move_legacy)
   scope=QtWidgets.QComboBox();scope.addItem('적용 범위 선택',None)
   for label,key in [('전체 오디오','all_audio'),('음향 전체','soundscape'),('대사','dialogue'),('음성','voice'),('환경음','ambience'),('효과음','effects'),('배경음악','music')]:scope.addItem(label,key)
   c['audio_scope']=scope;af.addRow('추가 지시 적용 범위',scope)
   advanced=Disclosure('다중 화자 및 추가 지시 (선택)');c['audio_advanced']=advanced;adv=QtWidgets.QVBoxLayout(advanced.body)
   guide=QtWidgets.QLabel('범위: all_audio, soundscape, dialogue, voice, ambience, effects, music 또는 speaker:S01. 복수 범위는 쉼표로 구분합니다.');guide.setWordWrap(True);adv.addWidget(guide)
   for key,headers in [('speakers',['화자 ID','이름','음성 설명','음성 사용']),('dialogues',['화자 ID (선택)','대사 원문','사용']),('constraints',['추가 지시','범위: 쉼표 구분','사용'])]:
    adv.addWidget(QtWidgets.QLabel({'speakers':'화자 목록','dialogues':'추가 대사 (순서대로)','constraints':'추가 범위별 지시'}[key]))
    table=QtWidgets.QTableWidget(0,len(headers));table.setHorizontalHeaderLabels(headers);table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch);table.setMinimumHeight(90);table.setMaximumHeight(160);c['audio_table_'+key]=table;adv.addWidget(table)
    buttons=QtWidgets.QHBoxLayout();addrow=QtWidgets.QPushButton('행 추가');delrow=QtWidgets.QPushButton('선택 행 삭제');buttons.addWidget(addrow);buttons.addWidget(delrow);adv.addLayout(buttons)
    addrow.clicked.connect(lambda checked=False,t=table,k=key:self._audio_add_row(t,['','','',False] if k=='speakers' else None));delrow.clicked.connect(lambda checked=False,t=table:self._audio_remove_row(t))
   af.addRow(advanced)
   audio_box.hide();audio_box.setEnabled(False);audio.toggled.connect(audio_box.setVisible);audio.toggled.connect(audio_box.setEnabled);form.addRow(audio_box);self.forms.addWidget(page)
  modes.currentIndexChanged.connect(self.forms.setCurrentIndex);self.active.toggled.connect(lambda enabled:self.body.setVisible(enabled and self.expand_btn.isChecked()))
 @staticmethod
 def _audio_add_row(table,values=None):
  row=table.rowCount();table.insertRow(row);values=values or []
  for col in range(table.columnCount()):
   item=QtWidgets.QTableWidgetItem()
   if col==table.columnCount()-1:
    item.setFlags(item.flags()|QtCore.Qt.ItemFlag.ItemIsUserCheckable);item.setCheckState(QtCore.Qt.CheckState.Checked if len(values)<=col or bool(values[col]) else QtCore.Qt.CheckState.Unchecked)
   elif len(values)>col:item.setText(str(values[col]))
   table.setItem(row,col,item)
 @staticmethod
 def _audio_remove_row(table):
  row=table.currentRow()
  if row>=0:table.removeRow(row)
 @staticmethod
 def _audio_rows(table):
  result=[]
  for row in range(table.rowCount()):
   values=[]
   for col in range(table.columnCount()):
    item=table.item(row,col)
    values.append(bool(item and item.checkState()==QtCore.Qt.CheckState.Checked) if col==table.columnCount()-1 else (item.text() if item else ''))
   result.append(values)
  return result
 @classmethod
 def _audio_restore_rows(cls,table,rows):
  table.setRowCount(0)
  if isinstance(rows,list):
   for values in rows:
    if isinstance(values,list):cls._audio_add_row(table,values)
 def audio_v2(self,mode):
  c=self.state[mode];fields={key:{'enabled':c['audio_enabled_'+key].isChecked(),'text':c['audio_'+key].text()} for key in ('voice','ambience','effects','music')}
  dialogs=[]
  if c['audio_dialogue_text'].text().strip() or c['audio_enabled_dialogue_text'].isChecked():dialogs.append({'speaker_id':'','text':c['audio_dialogue_text'].text(),'enabled':c['audio_enabled_dialogue_text'].isChecked()})
  speakers=[{'id':row[0],'name':row[1],'voice_description':row[2],'voice_enabled':row[3]} for row in self._audio_rows(c['audio_table_speakers']) if any(str(x).strip() for x in row[:-1])]
  dialogs.extend({'speaker_id':row[0],'text':row[1],'enabled':row[2]} for row in self._audio_rows(c['audio_table_dialogues']) if any(str(x).strip() for x in row[:-1]))
  instructions=[]
  if c['audio_instructions'].text().strip() or c['audio_enabled_instructions'].isChecked():
   scope=c['audio_scope'].currentData();instructions.append({'text':c['audio_instructions'].text(),'targets':[scope] if scope else [],'enabled':c['audio_enabled_instructions'].isChecked()})
  for text,scopes,enabled in self._audio_rows(c['audio_table_constraints']):
   if text.strip() or scopes.strip():instructions.append({'text':text,'targets':[x.strip() for x in scopes.split(',') if x.strip()],'enabled':enabled})
  return {'enabled':c['audio_enabled'].isChecked(),'fields':fields,'speakers':speakers,'dialogues':dialogs,'instructions':instructions}
 def add_subject(self,mode,data=None):
  c=self.state[mode];box=QtWidgets.QGroupBox('');f=QtWidgets.QFormLayout(box)
  ident=QtWidgets.QLineEdit();description=QtWidgets.QLineEdit();action=QtWidgets.QLineEdit();ident.setPlaceholderText('식별명 (선택)')
  description.setPlaceholderText({'T2VA':'외형 및 특징','I2VA':'기존 피사체 식별','FL2VA':'피사체 식별 및 변화','L2VA':'피사체 식별','reference':'참조 대상 식별'}[mode])
  f.addRow('식별명',ident);f.addRow('설명',description);f.addRow('행동',action);remove=QtWidgets.QPushButton('피사체 삭제');f.addRow(remove)
  item={'box':box,'id':ident,'description':description,'action':action,'remove':remove};c['subjects'].append(item);c['subjects_layout'].addWidget(box)
  window=self.window()
  if hasattr(window,'theme_combo'):
   from theme_manager import icon,PALETTES
   remove.setIcon(icon('trash',PALETTES[window.theme_combo.currentText()][6]))
  def delete():
   if len(c['subjects'])<=1:return
   c['subjects'].remove(item);box.setParent(None);box.deleteLater()
  remove.clicked.connect(delete)
  for k in ('id','description','action'):item[k].setText((data or {}).get(k,''))
 def values(self):
  mode=self.modes.currentText();c=self.state[mode];visual={k:c[k].text() for k in ('start','end','retention','instructions') if k in c}
  presets={}
  for key in PRESETS:
   combo=c[key+'_preset'];presets[key]={'index':combo.currentIndex(),'custom':c[key+'_custom'].text(),'value':combo.currentData() if combo.currentData() is not None else c[key+'_custom'].text()}
  keys=('dialogue','ambience','effects','music','instructions')
  return {'mode':mode,'duration':c['duration'].value(),'visual':visual,'subjects':[{k:item[k].text() for k in ('id','description','action')} for item in c['subjects'] if any(item[k].text().strip() for k in ('id','description','action'))],'presets':presets,'timeline_text':c['timeline_text'].toPlainText() if c['timeline_toggle'].isChecked() else '', 'audio_enabled':c['audio_enabled'].isChecked(),'audio':{k:c['audio_'+k].text() for k in keys},'audio_items_enabled':{k:c['audio_enabled_'+k].isChecked() for k in keys}, 'audio_v2':self.audio_v2(mode), 'audio_simple_dialogue':{'text':c['audio_dialogue_text'].text(),'enabled':c['audio_enabled_dialogue_text'].isChecked()}, 'audio_simple_instruction':{'text':c['audio_instructions'].text(),'enabled':c['audio_enabled_instructions'].isChecked(),'scope':c['audio_scope'].currentData()}, 'audio_tables':{k:self._audio_rows(c['audio_table_'+k]) for k in ('speakers','dialogues','constraints')}}
 def restore(self,data):
  if not isinstance(data,dict):self.active.setChecked(True);return
  mode={'T2V':'T2VA','I2V':'I2VA'}.get(data.get('mode'),data.get('mode'))
  if mode not in MODES:self.active.setChecked(True);return
  self.modes.setCurrentIndex(MODES.index(mode));c=self.state[mode];c['duration'].setValue(data.get('duration',4))
  visual=data.get('visual',{});subjects=data.get('subjects')
  if subjects is None:subjects=[{'id':'','description':visual.get('subject',''),'action':visual.get('action','')}]
  for item in c['subjects']:item['box'].setParent(None);item['box'].deleteLater()
  c['subjects'].clear()
  for subject in subjects or [{}]:self.add_subject(mode,subject)
  for key in ('start','end','retention','instructions'):
   if key in c:c[key].setText(visual.get(key,''))
  if 'presets' not in data and visual.get('style'):
   c['instructions'].setText(' / '.join(x for x in (c['instructions'].text(),visual['style']) if x))
  for key in PRESETS:
   p=data.get('presets',{}).get(key,{});c[key+'_custom'].setText(p.get('custom',''));c[key+'_preset'].setCurrentIndex(p.get('index',0))
  if 'presets' not in data:
   for key,old in [('environment','environment'),('movement','camera')]:
    if visual.get(old):
     c[key+'_custom'].setText(visual[old]);c[key+'_preset'].setCurrentIndex(c[key+'_preset'].count()-1)
  for key in ('dialogue','dialogue_text','voice','ambience','effects','music','instructions'):
   c['audio_'+key].clear();c['audio_enabled_'+key].setChecked(False)
  c['audio_scope'].setCurrentIndex(0)
  for key in ('speakers','dialogues','constraints'):c['audio_table_'+key].setRowCount(0)
  t=data.get('timeline_text','');c['timeline_toggle'].setChecked(bool(t));c['timeline_text'].setPlainText(t);c['audio_enabled'].setChecked(bool(data.get('audio_enabled',False)))
  for key,value in data.get('audio',{}).items():
   if 'audio_'+key in c:c['audio_'+key].setText(value)
  flags=data.get('audio_items_enabled')
  for key in ('dialogue','ambience','effects','music','instructions'):
   c['audio_enabled_'+key].setChecked(bool(flags.get(key,False)) if isinstance(flags,dict) else bool(data.get('audio_enabled') and data.get('audio',{}).get(key,'').strip()))
  v2=data.get('audio_v2')
  if isinstance(v2,dict):
   fields=v2.get('fields',{})
   for key in ('voice','ambience','effects','music'):
    entry=fields.get(key,{})
    if isinstance(entry,dict):c['audio_'+key].setText(entry.get('text',''));c['audio_enabled_'+key].setChecked(bool(entry.get('enabled',False)))
   simple=data.get('audio_simple_dialogue',{})
   if isinstance(simple,dict):c['audio_dialogue_text'].setText(simple.get('text',''));c['audio_enabled_dialogue_text'].setChecked(bool(simple.get('enabled',False)))
   rows=data.get('audio_tables',{})
   if isinstance(rows,dict):
    for key in ('speakers','dialogues','constraints'):self._audio_restore_rows(c['audio_table_'+key],rows.get(key,[]))
   simple=data.get('audio_simple_instruction',{})
   if isinstance(simple,dict):
    c['audio_instructions'].setText(simple.get('text',''));c['audio_enabled_instructions'].setChecked(bool(simple.get('enabled',False)))
    index=c['audio_scope'].findData(simple.get('scope'));c['audio_scope'].setCurrentIndex(index if index>=0 else 0)
  self.active.setChecked(True)
