"""Trigger vault with independent, exact text snapshots."""
import json, uuid, os
from pathlib import Path
from PySide6 import QtCore, QtWidgets
from app_data import atomic_json, data_root
from gui_layout import MODELS
from theme_manager import icon
from favorite_button import FavoriteButton
from visibility_button import VisibilityButton
from datetime import datetime,timezone
from vault_style import model_badge,model_style,table_style,header_style
from vault_sort import sort_rows

class VaultDelegate(QtWidgets.QStyledItemDelegate):
 def initStyleOption(self,option,index):
  super().initStyleOption(option,index)
  option.state &= ~QtWidgets.QStyle.StateFlag.State_HasFocus

DEFAULT_GROUPS=["캐릭터","인물","화풍","의상","신체·외형","자세·동작","사물","배경·환경","구도·촬영","효과","품질 개선","콘셉트","기타","미분류"]
DEFAULT_MODELS=["미분류"]+[{"sdxl":"SDXL","pony":"Pony"}.get(k,v[0]) for k,v in MODELS.items()]

class TriggerVault:
 def __init__(self,w):
  self.w=w;self.path=data_root()/'trigger_vault.json';self.groups_path=data_root()/'trigger_classifications.json';self.entries=[];self.selected=[]
  if self.path.exists():
   try:
    data=json.loads(self.path.read_text(encoding='utf-8-sig'))
    self.entries=self.validate(data)
   except Exception as e:
    self.broken=True
    backup=self.path.with_suffix('.json.bak')
    try: recovered=self.validate(json.loads(backup.read_text(encoding='utf-8-sig')))
    except (OSError,ValueError,TypeError,KeyError):
     QtWidgets.QMessageBox.warning(w,'트리거 보관함',f'보관함을 읽지 못했습니다. 원본을 보존했습니다: {e}\n경로: {self.path}');return
    answer=QtWidgets.QMessageBox.question(w,'트리거 보관함 복구',f'보관함을 읽지 못했습니다: {e}\n이전 백업에서 복구하시겠습니까? 손상 원본은 별도 파일로 보존합니다.')
    if answer==QtWidgets.QMessageBox.StandardButton.Yes:
     try:
      corrupt=self.path.with_name(self.path.name+'.corrupt-'+uuid.uuid4().hex)
      with corrupt.open('xb') as f:f.write(self.path.read_bytes());f.flush();os.fsync(f.fileno())
      atomic_json(self.path,{'version':1,'entries':recovered});self.entries=recovered;self.broken=False
     except OSError as exc:QtWidgets.QMessageBox.warning(w,'복구 오류',str(exc))
   else:self.broken=False
  else:self.broken=False
 @staticmethod
 def validate(data):
  if not isinstance(data,dict) or data.get('version')!=1 or not isinstance(data.get('entries'),list):raise ValueError('지원하지 않는 보관함 형식')
  seen=set()
  for e in data['entries']:
   if not isinstance(e,dict) or any(not isinstance(e.get(k),str) for k in ('id','name','text','category')) or not e['id'] or not e['name'].strip() or not e['text'] or e['category'] not in ('LoRA','체크포인트','공통') or e['id'] in seen:raise ValueError('잘못된 보관함 항목')
   if any(not isinstance(e.get(k,''),str) for k in ('description','model','group')):raise ValueError('잘못된 보관함 항목')
   seen.add(e['id'])
  return data['entries']
 def save(self,entries):
  if self.broken:raise ValueError('손상된 보관함을 먼저 복구하세요: '+str(self.path))
  self.validate({'version':1,'entries':entries})
  if self.path.exists():
   prior=json.loads(self.path.read_text(encoding='utf-8-sig'));self.validate(prior);atomic_json(self.path.with_suffix('.json.bak'),prior)
  atomic_json(self.path,{'version':1,'entries':entries});self.entries=entries
 def classifications(self):
  if not self.groups_path.exists():data={'groups':list(DEFAULT_GROUPS),'models':list(DEFAULT_MODELS)}
  else:
   data=json.loads(self.groups_path.read_text(encoding='utf-8-sig'))
   if not isinstance(data,dict) or any(not isinstance(data.get(k),list) or any(not isinstance(v,str) for v in data[k]) or '미분류' not in data[k] for k in ('groups','models')):raise ValueError('분류 설정을 읽을 수 없습니다.')
  for key,field in (('groups','group'),('models','model')):
   for entry in self.entries:
    value=entry.get(field,'')
    if value and value not in data[key]:data[key].append(value)
  return data
 def _manage(self,key,combo):
  try: data=self.classifications()
  except (OSError,ValueError) as exc:QtWidgets.QMessageBox.warning(self.w,'분류 오류',str(exc));return
  selected=[combo.currentText()];d=QtWidgets.QDialog(self.w);d.setWindowTitle('대분류 관리' if key=='groups' else '모델 분류 관리');lay=QtWidgets.QVBoxLayout(d);items=QtWidgets.QListWidget();lay.addWidget(items);row=QtWidgets.QHBoxLayout();lay.addLayout(row)
  def refill():items.clear();items.addItems(data[key])
  def add():
   name,ok=QtWidgets.QInputDialog.getText(d,'추가','이름')
   if ok and name.strip() and name.strip() not in data[key]:
    try:data[key].append(name.strip());atomic_json(self.groups_path,data);refill()
    except OSError as exc:data[key].remove(name.strip());QtWidgets.QMessageBox.warning(d,'저장 오류',str(exc))
  def change(remove=False):
   current=items.currentItem();old=current.text() if current else ''
   if not old or old=='미분류':return
   if remove:
    if QtWidgets.QMessageBox.question(d,'삭제 확인','이 분류의 트리거는 미분류로 이동합니다. 계속할까요?')!=QtWidgets.QMessageBox.StandardButton.Yes:return
    new='미분류'
   else:
    new,ok=QtWidgets.QInputDialog.getText(d,'이름 변경','이름',text=old);new=new.strip()
    if not ok or not new or new in data[key]:return
   field='group' if key=='groups' else 'model';updated=[dict(e,**{field:new}) if (e.get(field) or '미분류')==old else dict(e) for e in self.entries]
   previous=[dict(e) for e in self.entries]
   try:
    self.save(updated)
    data[key].remove(old)
    if not remove:data[key].append(new)
    atomic_json(self.groups_path,data)
    if selected[0]==old:selected[0]=new
    refill()
   except Exception as exc:
    try:
     if self.entries!=previous:self.save(previous)
    except Exception as rollback:QtWidgets.QMessageBox.critical(d,'복구 오류',str(rollback))
    QtWidgets.QMessageBox.warning(d,'저장 오류',str(exc))
  for title,fn in [('추가',add),('이름 변경',lambda:change()),('삭제',lambda:change(True)),('닫기',d.accept)]:
   b=QtWidgets.QPushButton(title);row.addWidget(b);b.clicked.connect(fn)
  refill();d.exec();combo.clear();combo.addItems(data[key]);combo.setCurrentText(selected[0] if selected[0] in data[key] else '미분류')
 def edit(self,entry=None,raw=''):
  old=entry or {};d=QtWidgets.QDialog(self.w);d.setWindowTitle('트리거 항목');form=QtWidgets.QFormLayout(d)
  name=QtWidgets.QLineEdit(old.get('name',''));text=QtWidgets.QPlainTextEdit(old.get('text',raw));text.setMaximumHeight(90);category=QtWidgets.QComboBox();category.addItems(['LoRA','체크포인트','공통']);category.setCurrentText(old.get('category','공통'));desc=QtWidgets.QPlainTextEdit(old.get('description',''));desc.setMaximumHeight(120)
  try:classes=self.classifications()
  except (OSError,ValueError) as exc:QtWidgets.QMessageBox.warning(d,'분류 오류',str(exc));return
  group=QtWidgets.QComboBox();group.addItems(classes['groups']);group.setCurrentText(old.get('group','미분류'));model=QtWidgets.QComboBox();model.addItems(classes['models']);existing=old.get('model','') or '미분류'
  if existing not in classes['models']:model.addItem(existing)
  model.setCurrentText(existing)
  def managed(combo,key):
   holder=QtWidgets.QWidget();layout=QtWidgets.QHBoxLayout(holder);layout.setContentsMargins(0,0,0,0);layout.addWidget(combo,1);b=QtWidgets.QPushButton('+');b.setMaximumWidth(42);layout.addWidget(b);b.clicked.connect(lambda:self._manage(key,combo));return holder
  for caption,widget in [('제목',name),('대분류',managed(group,'groups')),('트리거 유형',category),('모델 분류',managed(model,'models')),('트리거 원문',text),('설명',desc)]:form.addRow(caption,widget)
  buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Save|QtWidgets.QDialogButtonBox.StandardButton.Cancel);buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Save).setText('저장');buttons.button(QtWidgets.QDialogButtonBox.StandardButton.Cancel).setText('취소');form.addRow(buttons);buttons.accepted.connect(d.accept);buttons.rejected.connect(d.reject)
  if d.exec()!=QtWidgets.QDialog.DialogCode.Accepted:return
  if not name.text().strip() or text.toPlainText()=='':QtWidgets.QMessageBox.warning(self.w,'입력 오류','제목과 원문을 입력하세요.');return
  item=dict(old,id=old.get('id',uuid.uuid4().hex),name=name.text(),text=text.toPlainText(),group=group.currentText(),category=category.currentText(),description=desc.toPlainText(),model=model.currentText())
  if not old:item['created_at']=datetime.now(timezone.utc).isoformat(timespec='seconds')
  try:self.save([x for x in self.entries if x['id']!=item['id']]+[item])
  except Exception as e:QtWidgets.QMessageBox.warning(self.w,'저장 오류',str(e))
 def choose(self,embedded=False):
  d=QtWidgets.QDialog(self.w);
  if embedded:d.setWindowFlags(QtCore.Qt.Widget)
  d.setWindowTitle('트리거 보관함');d.resize(940,540);v=QtWidgets.QVBoxLayout(d);
  if embedded:
   heading=QtWidgets.QLabel('트리거 보관함');heading.setObjectName('pageTitle');v.addWidget(heading)
  filters=QtWidgets.QHBoxLayout();v.addLayout(filters);select_all=QtWidgets.QCheckBox('전체 선택');select_all.setStyleSheet('QCheckBox {background:transparent;border:0;}');filters.addWidget(select_all);search=QtWidgets.QLineEdit();search.setPlaceholderText('제목, 원문, 분류 또는 설명 검색');filters.addWidget(search,1);favorite_filter=QtWidgets.QComboBox();favorite_filter.addItems(['전체 보기','즐겨찾기','즐겨찾기 제외','미분류']);favorite_filter.setMinimumWidth(145);filters.addWidget(favorite_filter);model=QtWidgets.QComboBox();typ=QtWidgets.QComboBox();group=QtWidgets.QComboBox()
  try:classes=self.classifications()
  except (OSError,ValueError) as exc:QtWidgets.QMessageBox.warning(d,'분류 오류',str(exc));return
  model.addItem('전체 모델',None)
  for value in dict.fromkeys(classes['models']+[e.get('model','') for e in self.entries if e.get('model')]):model.addItem(model_style(value)[0],value)
  typ.addItems(['전체 유형','LoRA','체크포인트','공통']);group.addItems(['전체 분류']+classes['groups'])
  for widget in (model,typ,group):filters.addWidget(widget)
  hide_button=VisibilityButton();hide_button.setEnabled(False);filters.addWidget(hide_button)
  table=QtWidgets.QTableWidget(0,8);table.setObjectName('vaultTable');table.setItemDelegate(VaultDelegate(table));table.setStyleSheet(table_style(self.w));table.setHorizontalHeaderLabels(['','☆','제목','모델','유형','분류','트리거 원문','저장 일시']);table.verticalHeader().hide();table.verticalHeader().setDefaultSectionSize(38);table.setShowGrid(False);table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows);table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection);table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers);table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Interactive);table.horizontalHeader().setStretchLastSection(True);table.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignLeft|QtCore.Qt.AlignmentFlag.AlignVCenter)
  header=table.horizontalHeader();header.setStyleSheet(header_style(self.w));header.setStretchLastSection(False)
  saved=getattr(self.w,'_appearance',{}).get('trigger_columns_213',{})
  for i,width in enumerate((42,32,160,150,90,100,200,135)):
   table.setColumnWidth(i,max(55,min(1000,saved.get(str(i),width))) if i in (2,3,5,6,7) and isinstance(saved,dict) and type(saved.get(str(i),width)) is int else width)
   if i in (0,1,4):header.setSectionResizeMode(i,QtWidgets.QHeaderView.ResizeMode.Fixed)
  header.setSectionsClickable(True);header.setSortIndicatorShown(True)
  sort_state=getattr(self.w,'_appearance',{}).get('trigger_sort_213',['date',True]);sort_state=sort_state if isinstance(sort_state,list) and len(sort_state)==2 and sort_state[0] in ('favorite','title','model','kind','date') and type(sort_state[1]) is bool else ['date',True]
  def persist():
   if hasattr(self.w,'_appearance'):
    from app_data import atomic_json
    self.w._appearance['trigger_sort_213']=list(sort_state);widths=self.w._appearance.setdefault('trigger_columns_213',{});widths.update({str(i):table.columnWidth(i) for i in (2,3,5,6,7) if not table.isColumnHidden(i)})
    atomic_json(data_root()/'appearance.json',self.w._appearance)
  def set_sort(key,desc=None):
   if key==sort_state[0] and desc is None:sort_state[1]=not sort_state[1]
   else:sort_state[1]=(key=='date') if desc is None else desc
   sort_state[0]=key;header.setSortIndicator({'favorite':1,'title':2,'model':3,'kind':4,'date':7}[key],QtCore.Qt.SortOrder.DescendingOrder if sort_state[1] else QtCore.Qt.SortOrder.AscendingOrder);persist();refresh()
  header.sectionClicked.connect(lambda col:set_sort({1:'favorite',2:'title',3:'model',4:'kind',7:'date'}[col]) if col in (1,2,3,4,7) else None)
  header.sectionResized.connect(lambda *_:persist())
  header.sectionHandleDoubleClicked.connect(lambda col:(table.resizeColumnToContents(col),persist()) if col in (2,3,5,6,7) else None)
  header.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
  def sort_menu(pos):
   menu=QtWidgets.QMenu(d)
   for caption,desc in [('최신순',True),('오래된순',False)]:
    action=menu.addAction(caption);action.triggered.connect(lambda checked=False,flag=desc:set_sort('date',flag))
   menu.exec(header.mapToGlobal(pos))
  header.customContextMenuRequested.connect(sort_menu)
  header.setSortIndicator({'favorite':1,'title':2,'model':3,'kind':4,'date':7}[sort_state[0]],QtCore.Qt.SortOrder.DescendingOrder if sort_state[1] else QtCore.Qt.SortOrder.AscendingOrder)
  table.setColumnHidden(7,not bool(getattr(self.w,'_appearance',{}).get('trigger_dates',False)))
  if hasattr(self.w,'trigger_dates_check'):self.w.trigger_dates_check.toggled.connect(lambda checked:table.setColumnHidden(7,not checked))
  content=QtWidgets.QSplitter(QtCore.Qt.Horizontal);content.addWidget(table);description=QtWidgets.QPlainTextEdit();description.setReadOnly(True);description.setPlaceholderText('선택한 트리거의 원문 및 설명');content.addWidget(description);content.setSizes([600,300]);v.addWidget(content,1);count=QtWidgets.QLabel();v.addWidget(count);row=QtWidgets.QHBoxLayout();v.addLayout(row)
  def current():
   index=table.currentRow();item=table.item(index,0) if index>=0 else None;ident=item.data(QtCore.Qt.ItemDataRole.UserRole) if item else None
   return next((e for e in self.entries if e['id']==ident),None)
  managed_selected=set()
  def checked(ident,yes):
   if yes:managed_selected.add(ident)
   else:managed_selected.discard(ident)
   selection()
  def hidden(e):
   policy=getattr(self.w,'_appearance',{}).get('vault_visibility_220','individual');return policy=='hidden' or (policy=='individual' and bool(e.get('content_hidden',False)))
  def refresh(*_):
   try:
    latest=self.classifications()
    for box,values,caption in ((group,latest['groups'],'전체 분류'),(model,list(dict.fromkeys(latest['models']+[e.get('model','') for e in self.entries if e.get('model')])),'전체 모델')):
     old=box.currentData() if box is model else box.currentText();box.blockSignals(True);box.clear()
     if box is model:
      box.addItem(caption,None)
      for value in values:box.addItem(model_style(value)[0],value)
      idx=box.findData(old)
     else:box.addItems([caption]+values);idx=box.findText(old)
     box.setCurrentIndex(max(0,idx));box.blockSignals(False)
   except (OSError,ValueError) as exc:QtWidgets.QMessageBox.warning(d,'분류 오류',str(exc));return
   select_all.blockSignals(True);select_all.setChecked(False);select_all.blockSignals(False);table.setSortingEnabled(False);table.setRowCount(0);q=search.text().casefold()
   visible=sort_rows(self.entries,sort_state[0],sort_state[1],trigger=True)
   for e in visible:
    vals=[e.get('name',''),e.get('model') or '미분류',e.get('category',''),e.get('group') or '미분류',e.get('text','')]
    if favorite_filter.currentIndex()==1 and not bool(e.get('favorite',False)):continue
    if favorite_filter.currentIndex()==2 and bool(e.get('favorite',False)):continue
    if favorite_filter.currentIndex()==3 and e.get('model','') not in ('','미분류'):continue
    if q not in ' '.join(vals+[e.get('description','')]).casefold() or (group.currentIndex()>0 and vals[3]!=group.currentText()) or (typ.currentIndex()>0 and vals[2]!=typ.currentText()) or (model.currentIndex()>0 and model_style(vals[1])[0]!=model_style(model.currentData())[0]):continue
    n=table.rowCount();table.insertRow(n);ident=e['id'];marker=QtWidgets.QTableWidgetItem();marker.setData(QtCore.Qt.ItemDataRole.UserRole,ident);table.setItem(n,0,marker)
    check=QtWidgets.QCheckBox();check.setAccessibleName(vals[0]+' 선택');check.setChecked(ident in managed_selected);check.toggled.connect(lambda yes,ident=ident:checked(ident,yes));holder=QtWidgets.QWidget();holder.setStyleSheet('background:transparent;border:0;');layout=QtWidgets.QHBoxLayout(holder);layout.setContentsMargins(0,0,0,0);layout.addWidget(check,0,QtCore.Qt.AlignmentFlag.AlignCenter);table.setCellWidget(n,0,holder)
    star=FavoriteButton(e.get('favorite',False));table.setCellWidget(n,1,star);star.toggled.connect(lambda value,ident=ident,button=star:toggle_favorite(ident,button,value))
    for i,value in enumerate(vals,2):
     display=model_style(value)[0] if i==3 else ('내용 숨김' if i==6 and hidden(e) else value);item=QtWidgets.QTableWidgetItem(display);item.setToolTip('내용 숨김' if i==6 and hidden(e) else value);table.setItem(n,i,item)
     if i==3:
      cell=QtWidgets.QWidget();cell.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents);cell.setStyleSheet('background:transparent;border:0;');box=QtWidgets.QHBoxLayout(cell);box.setContentsMargins(4,0,4,0);box.addWidget(model_badge(value));box.addStretch();table.setCellWidget(n,i,cell)
    try:date=datetime.fromisoformat(e.get('created_at','').replace('Z','+00:00')).astimezone().strftime('%y/%m/%d %H:%M')
    except (ValueError,TypeError,AttributeError):date='—'
    table.setItem(n,7,QtWidgets.QTableWidgetItem(date))
   count.setText(f'표시 {table.rowCount()}개 / 전체 {len(self.entries)}개');selection()
  def toggle_favorite(ident,button,value):
   try:
    self.save([dict(e,favorite=bool(value)) if e['id']==ident else e for e in self.entries])
    if not favorite_filter.currentIndex() and sort_state[0]=='favorite':QtCore.QTimer.singleShot(0,refresh)
    if (favorite_filter.currentIndex()==1 and not value) or (favorite_filter.currentIndex()==2 and value):
     for i in range(table.rowCount()):
      marker=table.item(i,0)
      if marker and marker.data(QtCore.Qt.UserRole)==ident:
       scroll=table.verticalScrollBar().value();table.removeRow(i);table.verticalScrollBar().setValue(scroll);break
     count.setText(f'표시 {table.rowCount()}개 / 전체 {len(self.entries)}개')
   except Exception as exc:
    button.blockSignals(True);button.setChecked(not value);button.blockSignals(False);QtWidgets.QMessageBox.warning(d,'저장 오류',str(exc))
  def selection():
   e=current();hide_button.setEnabled(e is not None);hide_button.blockSignals(True);hide_button.setChecked(hidden(e) if e else False);hide_button.blockSignals(False);description.setPlainText(('내용 숨김' if hidden(e) else e.get('text','')+'\n\n'+e.get('description','')) if e else '');edit_btn.setEnabled(e is not None);delete_btn.setEnabled(bool(managed_selected) or e is not None)
  def toggle_hidden(checked):
   e=current()
   if not e:return
   if getattr(self.w,'_appearance',{}).get('vault_visibility_220','individual')!='individual':hide_button.blockSignals(True);hide_button.setChecked(hidden(e));hide_button.blockSignals(False);return
   try:
    self.save([dict(x,content_hidden=bool(checked)) if x['id']==e['id'] else x for x in self.entries]);row_index=table.currentRow();refresh();table.selectRow(row_index)
   except Exception as exc:QtWidgets.QMessageBox.warning(d,'표시 상태 오류',str(exc))
  hide_button.toggled.connect(toggle_hidden)
  def check_visible(yes):
   for n in range(table.rowCount()):
    holder=table.cellWidget(n,0);check=holder.findChild(QtWidgets.QCheckBox) if holder else None
    if check:check.setChecked(yes)
  def add():self.edit();refresh()
  def edit():
   e=current()
   if e and hidden(e):QtWidgets.QMessageBox.information(d,'내용 숨김','내용을 표시한 후 수정하세요.');return
   if e:self.edit(e);refresh()
  def delete():
   ids=managed_selected & {e['id'] for e in self.entries}
   if not ids and current():ids={current()['id']}
   if ids and QtWidgets.QMessageBox.question(d,'삭제 확인','선택한 항목을 삭제할까요?')==QtWidgets.QMessageBox.StandardButton.Yes:
    try:self.save([e for e in self.entries if e['id'] not in ids]);managed_selected.difference_update(ids);refresh()
    except Exception as exc:QtWidgets.QMessageBox.warning(d,'삭제 오류',str(exc))
  add_btn=QtWidgets.QPushButton('추가');edit_btn=QtWidgets.QPushButton('수정');delete_btn=QtWidgets.QPushButton('삭제');close=QtWidgets.QPushButton('닫기')
  for button,fn,icon_name in ((add_btn,add,'plus'),(edit_btn,edit,'pencil'),(delete_btn,delete,'trash'),(close,d.accept,None)):
   if icon_name:button.setIcon(icon(icon_name,'#8b5cf6'))
   row.addWidget(button);button.clicked.connect(fn)
  table.itemSelectionChanged.connect(selection);table.cellDoubleClicked.connect(lambda *_:edit());search.textChanged.connect(refresh);select_all.toggled.connect(check_visible)
  for f in (model,typ,group,favorite_filter):f.currentIndexChanged.connect(refresh)
  refresh()
  if embedded:
   close.hide();self.w.trigger_page_refresh=refresh;return d
  d.exec()
 def update_label(self):
  self.w.trigger_selected.setText('선택: '+(', '.join(e['name']+' ('+('우선' if e.get('placement')=='before' else '후순위')+')' for e in self.selected) if self.selected else '없음'))
