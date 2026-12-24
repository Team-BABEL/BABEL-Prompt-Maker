"""Local trigger-set picker and deterministic prompt assembly."""
from copy import deepcopy
from PySide6 import QtCore,QtWidgets
from vault_style import model_style,model_badge,table_style,header_style

def assemble(prompt,entries,generator=None):
    before=[x['text'] for x in entries if x.get('placement','after')=='before']
    after=[x['text'] for x in entries if x.get('placement','after')!='before']
    separator='\n' if generator in ('minimax_h3','wan_video','ltx_video') else ', '
    return separator.join(before+[prompt]+after) if before or after else prompt

class TriggerLoader(QtWidgets.QDialog):
 def __init__(self,vault,parent):
  super().__init__(parent);self.vault=vault;self._state={};self.setWindowTitle('트리거 불러오기');self.resize(820,520);self.chosen=[]
  layout=QtWidgets.QVBoxLayout(self);row=QtWidgets.QHBoxLayout();layout.addLayout(row)
  self.search=QtWidgets.QLineEdit();self.search.setPlaceholderText('제목 또는 트리거 검색');row.addWidget(self.search,1)
  self.model=QtWidgets.QComboBox();self.model.addItem('전체 모델',None)
  values=list(dict.fromkeys(e.get('model','') for e in vault.entries if e.get('model')))
  current=parent.generator.currentData();display=model_style(current)[0]
  if not any(model_style(v)[0]==display for v in values):values.insert(0,current)
  for value in values:self.model.addItem(model_style(value)[0],value)
  for i in range(1,self.model.count()):
   if model_style(self.model.itemData(i))[0]==display:self.model.setCurrentIndex(i);break
  row.addWidget(self.model);self.favorites=QtWidgets.QComboBox();self.favorites.addItems(['전체 보기','즐겨찾기','즐겨찾기 제외']);row.addWidget(self.favorites)
  self.table=QtWidgets.QTableWidget(0,4);self.table.setObjectName('vaultTable');self.table.setStyleSheet(table_style(parent));self.table.horizontalHeader().setStyleSheet(header_style(parent));self.table.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignLeft|QtCore.Qt.AlignVCenter);self.table.setHorizontalHeaderLabels(['선택','제목','모델','배치']);self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows);self.table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection);self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers);self.table.horizontalHeader().setSectionResizeMode(1,QtWidgets.QHeaderView.Stretch);self.table.verticalHeader().hide();self.table.verticalHeader().setDefaultSectionSize(40);self.table.setShowGrid(False);self.table.setColumnWidth(0,42);self.table.setColumnWidth(2,155);self.table.setColumnWidth(3,145);self.table.horizontalHeader().setSectionResizeMode(0,QtWidgets.QHeaderView.Fixed);self.table.horizontalHeader().setSectionResizeMode(2,QtWidgets.QHeaderView.Interactive);self.table.horizontalHeader().setSectionResizeMode(3,QtWidgets.QHeaderView.Interactive);layout.addWidget(self.table,1)
  buttons=QtWidgets.QHBoxLayout();buttons.addStretch();self.load=QtWidgets.QPushButton('불러오기');cancel=QtWidgets.QPushButton('취소');buttons.addWidget(self.load);buttons.addWidget(cancel);layout.addLayout(buttons);self.load.setEnabled(False)
  self.search.textChanged.connect(self.refresh);self.model.currentIndexChanged.connect(self.refresh);self.favorites.currentIndexChanged.connect(self.refresh);self.table.itemSelectionChanged.connect(self._enable);self.table.cellDoubleClicked.connect(self._double);self.load.clicked.connect(self._load);cancel.clicked.connect(self.reject);self.refresh()
 def refresh(self):
  for i in range(self.table.rowCount()):self._state[self.table.item(i,1).data(QtCore.Qt.UserRole)]=(self.table.cellWidget(i,0).findChild(QtWidgets.QCheckBox).isChecked(),self.table.cellWidget(i,3).currentData())
  saved=self._state
  self.table.setRowCount(0);query=self.search.text().casefold();wanted=self.model.currentData();fav=self.favorites.currentIndex()
  for e in self.vault.entries:
   if query not in (e.get('name','')+' '+e.get('text','')).casefold():continue
   if wanted and e.get('model','') not in ('','미분류') and model_style(e.get('model',''))[0]!=model_style(wanted)[0]:continue
   if fav and bool(e.get('favorite',False))!=(fav==1):continue
   i=self.table.rowCount();self.table.insertRow(i);check=QtWidgets.QCheckBox();check.setStyleSheet('QCheckBox {background:transparent;border:0;}');check.setChecked(saved.get(e['id'],(False,'after'))[0]);holder=QtWidgets.QWidget();holder.setStyleSheet('background:transparent;border:0;');box=QtWidgets.QHBoxLayout(holder);box.setContentsMargins(0,0,0,0);box.addWidget(check,0,QtCore.Qt.AlignCenter);self.table.setCellWidget(i,0,holder)
   item=QtWidgets.QTableWidgetItem(e['name']);item.setData(QtCore.Qt.UserRole,e['id']);self.table.setItem(i,1,item);self.table.setItem(i,2,QtWidgets.QTableWidgetItem(model_style(e.get('model',''))[0]));badge=model_badge(e.get('model',''));badge.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents);badge_holder=QtWidgets.QWidget();badge_holder.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents);badge_holder.setStyleSheet('background:transparent;border:0;');badge_layout=QtWidgets.QHBoxLayout(badge_holder);badge_layout.setContentsMargins(4,0,4,0);badge_layout.addWidget(badge);badge_layout.addStretch();self.table.setCellWidget(i,2,badge_holder);where=QtWidgets.QComboBox();where.setMaximumHeight(30);where.addItem('우선 배치','before');where.addItem('후순위 배치','after');where.setCurrentIndex(where.findData(saved.get(e['id'],(False,'after'))[1]));self.table.setCellWidget(i,3,where);check.toggled.connect(lambda checked,ident=e['id'],box=where:self._change(ident,checked,box.currentData()));where.currentIndexChanged.connect(lambda _,ident=e['id'],c=check,box=where:self._change(ident,c.isChecked(),box.currentData()))
  self._enable()
 def _change(self,ident,checked,placement):
  self._state[ident]=(bool(checked),placement);self._enable()
 def _enable(self,*_):self.load.setEnabled(self.table.currentRow()>=0 or any(self.table.cellWidget(i,0).findChild(QtWidgets.QCheckBox).isChecked() for i in range(self.table.rowCount())) or any(checked for checked,_ in self._state.values()))
 def _collect(self,rows):
  entries={e['id']:e for e in self.vault.entries};out=[]
  for i in rows:
   entry=deepcopy(entries[self.table.item(i,1).data(QtCore.Qt.UserRole)]);entry['placement']=self.table.cellWidget(i,3).currentData();out.append(entry)
  return out
 def _double(self,row,_):self.chosen=self._collect([row]);self.accept()
 def _load(self):
  for i in range(self.table.rowCount()):self._state[self.table.item(i,1).data(QtCore.Qt.UserRole)]=(self.table.cellWidget(i,0).findChild(QtWidgets.QCheckBox).isChecked(),self.table.cellWidget(i,3).currentData())
  entries={e['id']:e for e in self.vault.entries};ids=[key for key,(checked,_) in self._state.items() if checked and key in entries]
  if ids:
   self.chosen=[]
   for key in ids:
    entry=deepcopy(entries[key]);entry['placement']=self._state[key][1];self.chosen.append(entry)
   self.accept();return
  if self.table.currentRow()>=0:self.chosen=self._collect([self.table.currentRow()]);self.accept()

def choose_triggers(vault):
 d=TriggerLoader(vault,vault.w)
 if d.exec()==QtWidgets.QDialog.Accepted:
  vault.selected=deepcopy(d.chosen);vault.update_label();vault.w._display_selected_triggers();vault.w._sync_triggers()
