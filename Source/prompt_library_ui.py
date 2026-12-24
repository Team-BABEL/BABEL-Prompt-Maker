"""Prompt library UI and an adapter around the existing generation/review APIs."""
import copy,json,os,tempfile
from datetime import datetime
from pathlib import Path
from PySide6 import QtCore,QtWidgets,QtGui
from app_data import data_root
from components import label
from theme_manager import icon
from favorite_button import FavoriteButton
from visibility_button import VisibilityButton
from vault_style import model_badge,row_style,header_style
from vault_sort import sort_rows
from prompt_store import PromptLibrary,LibraryError
from babel_phase2.engine import load_profile
from babel_phase2.service import TimelineReviewService

class LibraryRowDelegate(QtWidgets.QStyledItemDelegate):
 def initStyleOption(self,option,index):
  super().initStyleOption(option,index)
  option.features &= ~QtWidgets.QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
  option.text=''
  option.state &= ~(QtWidgets.QStyle.StateFlag.State_Selected | QtWidgets.QStyle.StateFlag.State_HasFocus)

class ElidedLabel(QtWidgets.QLabel):
 def __init__(self,text):
  super().__init__();self.full_text=text;self.setToolTip(text);self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,QtWidgets.QSizePolicy.Policy.Preferred);self._fit()
 def _fit(self):self.setText(self.fontMetrics().elidedText(self.full_text,QtCore.Qt.TextElideMode.ElideRight,max(1,self.width())))
 def resizeEvent(self,event):super().resizeEvent(event);self._fit()

class LibraryContainer(QtWidgets.QWidget):
 def minimumSizeHint(self):return QtCore.QSize(0,0)

class LibraryList(QtWidgets.QListWidget):
 resized=QtCore.Signal()
 def resizeEvent(self,event):
  super().resizeEvent(event);self.resized.emit()

class LibraryController:
 def __init__(self,w,external=False):
  self.external=external;self.w=w;self.store=PromptLibrary(data_root()/'library'/('external_prompt_library.sqlite3' if external else 'prompt_library.sqlite3'));self.current_id=None;self.context=None;self.value=None;self.pending=None;self._detail_id=None;self._detail_snapshot=None;self._selecting=False
  self.page=QtWidgets.QScrollArea();self.page.setWidgetResizable(True);container=LibraryContainer();self.page.setWidget(container);v=QtWidgets.QVBoxLayout(container);v.setSizeConstraint(QtWidgets.QLayout.SizeConstraint.SetNoConstraint);v.setContentsMargins(24,12,24,12)
  title_row=QtWidgets.QHBoxLayout();title_row.addWidget(label('외부 프롬프트 보관함' if external else '프롬프트 보관함','pageTitle'));title_row.addStretch();self.switch=QtWidgets.QTabBar();self.switch.addTab('생성 프롬프트');self.switch.addTab('외부 프롬프트');self.switch.setExpanding(False);title_row.addWidget(self.switch);v.addLayout(title_row);v.addWidget(label('저장한 원문과 결과를 검색하고 다시 불러옵니다.','minor'))
  filters=QtWidgets.QHBoxLayout();self.select_all=QtWidgets.QCheckBox('전체 선택');filters.addWidget(self.select_all);self.search=QtWidgets.QLineEdit();self.search.setPlaceholderText('제목·한국어·영어 검색');self.model=QtWidgets.QComboBox();self.model.addItem('모든 모델','');self.kind=QtWidgets.QComboBox();self.kind.addItem('이미지·영상','');self.kind.addItem('이미지','image');self.kind.addItem('영상','video');self.favorite_filter=QtWidgets.QComboBox();self.favorite_filter.addItems(['전체 보기','즐겨찾기','미분류'] if external else ['전체 보기','즐겨찾기','즐겨찾기 제외']);self.favorite_filter.setMinimumWidth(145);filters.addWidget(self.search,3);filters.addWidget(self.favorite_filter);filters.addWidget(self.model,2);filters.addWidget(self.kind);self.hide_button=VisibilityButton();self.hide_button.setEnabled(False);self.hide_button.toggled.connect(self._toggle_content);filters.addWidget(self.hide_button);v.addLayout(filters)
  if external:
   manage=QtWidgets.QHBoxLayout();add=QtWidgets.QPushButton('직접 등록');edit=QtWidgets.QPushButton('내용 수정');add.clicked.connect(lambda:self._edit_external());edit.clicked.connect(lambda:self._edit_external(True));manage.addWidget(add);manage.addWidget(edit);manage.addStretch();v.addLayout(manage)
  self.items=LibraryList();self.items.setStyleSheet('QListWidget {padding:0px;} QListWidget::item {padding:0px;margin:0px;border:0px;} QListWidget::item:selected,QListWidget::item:focus {background:transparent;border:0;outline:0;}');self.items.setItemDelegate(LibraryRowDelegate(self.items));self.items.setMinimumHeight(130);self.items.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
  list_container=QtWidgets.QWidget();list_layout=QtWidgets.QVBoxLayout(list_container);list_layout.setContentsMargins(0,0,0,0);list_layout.setSpacing(0)
  self._sort_key='date';self._sort_desc=True;self._width_ready=False
  self.header=QtWidgets.QHeaderView(QtCore.Qt.Orientation.Horizontal,list_container);self.header_model=QtGui.QStandardItemModel(0,8,self.header);self.header_model.setHorizontalHeaderLabels(['','☆','제목','모델 / 프로파일','유형','저장 일시','','']);self.header.setModel(self.header_model);self.header.setFixedHeight(32);self.header.setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignLeft|QtCore.Qt.AlignmentFlag.AlignVCenter);self.header.setSectionsClickable(True);self.header.setSortIndicatorShown(True);self.header.setStretchLastSection(False);self.header.setMinimumSectionSize(24)
  for i,width in enumerate((28,27,150,230,60,130,32,32)):
   self.header.resizeSection(i,width);self.header.setSectionResizeMode(i,QtWidgets.QHeaderView.ResizeMode.Interactive if i in (2,3,5) else QtWidgets.QHeaderView.ResizeMode.Fixed)
  self.header.hideSection(5);self.header.sectionClicked.connect(lambda col:self._set_sort({1:'favorite',2:'title',3:'model',4:'kind',5:'date'}[col]) if col in (1,2,3,4,5) else None)
  self.header.sectionResized.connect(self._column_resized);self.header.sectionHandleDoubleClicked.connect(self._auto_column);self.header.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu);self.header.customContextMenuRequested.connect(lambda pos:self._sort_menu(self.header.mapToGlobal(pos)))
  self.header_band=QtWidgets.QWidget(list_container);self.header_band.setFixedHeight(self.header.height());self.header_band_layout=QtWidgets.QHBoxLayout(self.header_band);self.header_band_layout.setContentsMargins(0,0,0,0);self.header_band_layout.setSpacing(0);self.header_band_layout.addWidget(self.header);list_layout.addWidget(self.header_band);list_layout.addWidget(self.items);self.items.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded);self.items.setHorizontalScrollMode(QtWidgets.QAbstractItemView.ScrollMode.ScrollPerPixel);self.items.horizontalScrollBar().valueChanged.connect(self.header.setOffset);self.items.verticalScrollBar().rangeChanged.connect(lambda *_:self._align_header());self.items.resized.connect(self._align_header)
  self.title=QtWidgets.QLineEdit();self.korean=QtWidgets.QPlainTextEdit();self.english=QtWidgets.QPlainTextEdit();self.negative=QtWidgets.QPlainTextEdit();self.settings=QtWidgets.QPlainTextEdit();self.settings.setReadOnly(True);self.settings.setMaximumHeight(95)
  for editor in (self.korean,self.english,self.negative):editor.setLineWrapMode(QtWidgets.QPlainTextEdit.LineWrapMode.WidgetWidth);editor.setReadOnly(True)
  lower=QtWidgets.QWidget();left_form=QtWidgets.QVBoxLayout(lower);left_form.setContentsMargins(0,0,0,0);left_form.addWidget(label('제목','heading'));title_row=QtWidgets.QHBoxLayout();title_row.addWidget(self.title,1);self.title_edit_btn=QtWidgets.QPushButton('제목 수정');self.update_btn=QtWidgets.QPushButton('저장');self.revert_btn=QtWidgets.QPushButton('취소');title_row.addWidget(self.title_edit_btn);title_row.addWidget(self.update_btn);title_row.addWidget(self.revert_btn);left_form.addLayout(title_row);self.title.setReadOnly(True);self.title_edit_btn.setEnabled(False);self.update_btn.hide();self.revert_btn.hide();left_form.addWidget(label('한국어 원문','heading'));left_form.addWidget(self.korean,1);self.settings_label=label('생성 설정 / H3 정보','heading');left_form.addWidget(self.settings_label);left_form.addWidget(self.settings)
  english_panel=QtWidgets.QWidget();eng_layout=QtWidgets.QVBoxLayout(english_panel);eng_layout.setContentsMargins(0,0,0,0);eng_layout.addWidget(label('프롬프트','heading'));eng_layout.addWidget(self.english,1)
  negative_panel=QtWidgets.QWidget();neg_layout=QtWidgets.QVBoxLayout(negative_panel);neg_layout.setContentsMargins(0,0,0,0);neg_layout.addWidget(label('네거티브 프롬프트','heading'));neg_layout.addWidget(self.negative,1)
  lower.setMinimumHeight(100);english_panel.setMinimumHeight(100);negative_panel.setMinimumHeight(80)
  self.library_split=QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal);self.library_left=QtWidgets.QSplitter(QtCore.Qt.Orientation.Vertical);self.library_right=QtWidgets.QSplitter(QtCore.Qt.Orientation.Vertical)
  self.library_left.addWidget(list_container);self.library_left.addWidget(lower);self.library_right.addWidget(english_panel);self.library_right.addWidget(negative_panel);self.library_split.addWidget(self.library_left);self.library_split.addWidget(self.library_right)
  for sp in (self.library_split,self.library_left,self.library_right):sp.setChildrenCollapsible(False);sp.splitterMoved.connect(self._save_layout)
  self.library_split.setSizes([550,450]);self.library_left.setSizes([650,350]);self.library_right.setSizes([800,200]);v.addWidget(self.library_split,1);buttons=QtWidgets.QHBoxLayout();self.load_btn=QtWidgets.QPushButton('생성 화면에 불러오기');self.copy_btn=QtWidgets.QPushButton('프롬프트 복사');self.copy_negative_btn=QtWidgets.QPushButton('네거티브 프롬프트 복사');self.copy_all_btn=QtWidgets.QPushButton('전체 프롬프트 복사');self.delete_btn=QtWidgets.QPushButton('삭제')
  for b in (self.load_btn,self.copy_btn,self.copy_negative_btn,self.copy_all_btn,self.delete_btn):buttons.addWidget(b)
  self.copy_negative_btn.setEnabled(False)
  v.addLayout(buttons);self.message=label('','minor');self.message.setWordWrap(True);v.addWidget(self.message)
  self.select_all.toggled.connect(self._select_visible);self.search.textChanged.connect(self.refresh);self.favorite_filter.currentIndexChanged.connect(self.refresh);self.model.currentIndexChanged.connect(self.refresh);self.kind.currentIndexChanged.connect(self.refresh);self.items.currentItemChanged.connect(self.select);self.items.itemChanged.connect(self._sync_item_check);self.load_btn.clicked.connect(self.load_selected);self.title_edit_btn.clicked.connect(self.begin_title_edit);self.update_btn.clicked.connect(self.update_selected);self.revert_btn.clicked.connect(self.revert_details);self.copy_btn.clicked.connect(self.copy_selected);self.copy_negative_btn.clicked.connect(self.copy_negative);self.copy_all_btn.clicked.connect(self.copy_all);self.delete_btn.clicked.connect(self.delete_selected)
 def _set_sort(self,key,descending=None):
  if key==self._sort_key and descending is None:self._sort_desc=not self._sort_desc
  else:self._sort_desc=(key=='date') if descending is None else bool(descending)
  self._sort_key=key;self._update_sort_headers()
  if hasattr(self.w,'_appearance'):
   self.w._appearance['prompt_sort_213']=[self._sort_key,self._sort_desc]
   from app_data import atomic_json
   atomic_json(data_root()/'appearance.json',self.w._appearance)
  self.refresh()
 def _update_sort_headers(self):
  index={'favorite':1,'title':2,'model':3,'kind':4,'date':5}[self._sort_key]
  self.header.setSortIndicator(index,QtCore.Qt.SortOrder.DescendingOrder if self._sort_desc else QtCore.Qt.SortOrder.AscendingOrder)
 def _sort_menu(self,pos):
  menu=QtWidgets.QMenu(self.page)
  for text,key,desc in [('제목 오름차순','title',False),('제목 내림차순','title',True),('최신순','date',True),('오래된순','date',False)]:
   a=menu.addAction(text);a.triggered.connect(lambda checked=False,k=key,d=desc:self._set_sort(k,d))
  menu.exec(pos)
 def _align_header(self):
  view=self.items.viewport();origin=self.header_band.mapFromGlobal(view.mapToGlobal(QtCore.QPoint(0,0)));left=max(0,origin.x());right=max(0,self.header_band.width()-left-view.width());m=self.header_band_layout.contentsMargins()
  if (m.left(),m.right())!=(left,right):self.header_band_layout.setContentsMargins(left,0,right,0)
  self.header.setOffset(self.items.horizontalScrollBar().value())
 def _column_resized(self,index,old,new):
  if not self._width_ready:return
  if index in (2,3,5) and 0<new<70:self.header.resizeSection(index,70);return
  self._apply_columns()
  if index in (2,3,5) and new>=70 and hasattr(self.w,'_appearance'):
   from app_data import atomic_json
   widths=self.w._appearance.setdefault('prompt_columns_213',{});widths[str(index)]=new;atomic_json(data_root()/'appearance.json',self.w._appearance)
 def _auto_column(self,index):
  if index not in (2,3,5):return
  widths=[self.header.fontMetrics().horizontalAdvance(self.header_model.headerData(index,QtCore.Qt.Horizontal))+28]
  for i in range(self.items.count()):
   row=self.items.itemWidget(self.items.item(i))
   if not row:continue
   field=row.findChild(QtWidgets.QWidget,'column'+str(index))
   if field:
    if index==3:
     widths.append(sum(x.sizeHint().width() for x in field.findChildren(QtWidgets.QLabel))+24)
    elif hasattr(field,'full_text'):widths.append(field.fontMetrics().horizontalAdvance(field.full_text)+16)
    elif isinstance(field,QtWidgets.QLabel):widths.append(field.fontMetrics().horizontalAdvance(field.text())+16)
  self.header.resizeSection(index,min(600,max(70,max(widths))))
 def _apply_columns(self):
  total=sum(self.header.sectionSize(i) for i in range(8) if not self.header.isSectionHidden(i))
  for i in range(self.items.count()):
   item=self.items.item(i);row=self.items.itemWidget(item)
   if row:
    row.setFixedWidth(total)
    for n in range(8):
     widget=row.findChild(QtWidgets.QWidget,'column'+str(n))
     if widget:widget.setFixedWidth(self.header.sectionSize(n))
    item.setSizeHint(QtCore.QSize(total,38))
 def _save_layout(self,*_):
  if not hasattr(self.w,'_appearance'):return
  try:
   self.w._appearance['library_layout_111']=[x.sizes() for x in (self.library_split,self.library_left,self.library_right)]
   from app_data import atomic_json
   atomic_json(data_root()/'appearance.json',self.w._appearance)
  except OSError as exc:self.message.setText('분할선 저장 오류: '+str(exc))
 def restore_layout(self):
  saved=self.w._appearance.get('prompt_sort_213')
  if isinstance(saved,list) and len(saved)==2 and saved[0] in ('favorite','title','model','kind','date') and type(saved[1]) is bool:self._sort_key,self._sort_desc=saved
  self._update_sort_headers()
  widths=self.w._appearance.get('prompt_columns_213',{})
  if isinstance(widths,dict):
   for i in (2,3,5):
    width=widths.get(str(i))
    if type(width) is int and 70<=width<=1000:self.header.resizeSection(i,width)
  self._width_ready=True
  sizes=self.w._appearance.get('library_layout_111')
  if isinstance(sizes,list) and len(sizes)==3:
   for sp,values in zip((self.library_split,self.library_left,self.library_right),sizes):
    if isinstance(values,list) and len(values)==2 and all(type(n) is int and n>0 for n in values):sp.setSizes(values)
 def set_settings_visible(self,visible):
  self.settings.setVisible(visible);self.settings_label.setVisible(visible)
 def _select_visible(self,checked):
  for i in range(self.items.count()):self.items.item(i).setCheckState(QtCore.Qt.CheckState.Checked if checked else QtCore.Qt.CheckState.Unchecked)
 def populate_models(self,models):
  for k,v in sorted(models.items()):self.model.addItem(v[0],k)
 def _details_dirty(self):
  return self._detail_id is not None and self._detail_snapshot != (self.title.text(),self.korean.toPlainText(),self.english.toPlainText(),self.negative.toPlainText())
 def revert_details(self):
  self._title_editing(False)
  item=self.items.currentItem()
  if item:self._detail_id=None;self.select(item,None)
 def refresh(self,*_):
  if self._details_dirty():
   self.message.setText('수정 내용을 저장하거나 취소한 후 검색·전환하세요.');return
  try:
   rows=self.store.list(self.search.text(),self.model.currentData() or '',self.kind.currentData() or '')
   rows=sort_rows(rows,self._sort_key,self._sort_desc)
   mode=self.favorite_filter.currentIndex()
   if mode==1:rows=[r for r in rows if bool(r.get('favorite',False))]
   elif mode==2:rows=[r for r in rows if r.get('generator') in ('unclassified','external_video')] if self.external else [r for r in rows if not bool(r.get('favorite',False))]
   checked={self.items.item(i).data(QtCore.Qt.ItemDataRole.UserRole) for i in range(self.items.count()) if self.items.item(i).checkState()==QtCore.Qt.CheckState.Checked};current=self.items.currentItem();current_id=current.data(QtCore.Qt.ItemDataRole.UserRole) if current else None;scroll=self.items.verticalScrollBar().value()
   self.select_all.blockSignals(True);self.select_all.setChecked(False);self.select_all.blockSignals(False);self.items.clear()
   for r in rows:
    try:display_time=datetime.fromisoformat(r['updated_at'].replace('Z','+00:00')).astimezone().strftime('%y/%m/%d %H:%M')
    except (ValueError,TypeError,AttributeError):display_time=r['updated_at']
    item=QtWidgets.QListWidgetItem(f"{r['title']}  ·  {r['generator']}  ·  {r.get('mode') or r['workflow']}  ·  {display_time}");item.setData(QtCore.Qt.ItemDataRole.UserRole,r['id']);item.setFlags(item.flags() | QtCore.Qt.ItemFlag.ItemIsUserCheckable);item.setCheckState(QtCore.Qt.CheckState.Checked if r['id'] in checked else QtCore.Qt.CheckState.Unchecked);self.items.addItem(item);self._make_row(item,r,display_time)
    if r['id']==current_id:self.items.setCurrentItem(item)
   self._apply_columns();self.items.verticalScrollBar().setValue(scroll);QtCore.QTimer.singleShot(0,self._align_header)
   self.message.setText('저장된 프롬프트가 없습니다.' if not rows else f'{len(rows)}개 항목')
  except Exception as exc:self.items.clear();self.message.setText('보관함 오류: '+str(exc))
 def _make_row(self,item,record,display_time):
  row=QtWidgets.QWidget();row.setObjectName('libraryRow');row.setStyleSheet(row_style(self.w,False));layout=QtWidgets.QHBoxLayout(row);layout.setContentsMargins(0,2,0,2);layout.setSpacing(0);check=QtWidgets.QCheckBox();check.setObjectName('column0');check.setAccessibleName(record['title']+' 선택');check.setChecked(item.checkState()==QtCore.Qt.CheckState.Checked);layout.addWidget(check)
  star=FavoriteButton(record.get('favorite',False));star.setObjectName('column1');layout.addWidget(star);star.toggled.connect(lambda value:self._toggle_favorite(item,star,value))
  value=ElidedLabel(record['title']);value.setObjectName('column2');layout.addWidget(value)
  model_cell=QtWidgets.QWidget();model_cell.setObjectName('column3');model_cell.setStyleSheet('background:transparent;border:0');model_cell.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,QtWidgets.QSizePolicy.Policy.Preferred);ml=QtWidgets.QHBoxLayout(model_cell);ml.setContentsMargins(0,0,0,0);ml.setSpacing(4)
  gen=record['generator'];badge_model=model_badge(gen);ml.addWidget(badge_model,0)
  mode=record.get('settings',{}).get('options',{}).get('qwen_mode');profile=('Image' if mode=='generation' else 'Edit' if mode=='edit' else record.get('profile_id','')) if gen=='qwen_image' else record.get('profile_id','');prof=ElidedLabel('/ '+profile);ml.addWidget(prof,1);layout.addWidget(model_cell)
  kind=record.get('modality','image');badge=QtWidgets.QLabel({'video':'영상','audio':'오디오'}.get(kind,'이미지'));badge.setProperty('badgeKind',kind);badge.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter);badge.setFixedHeight(24);badge.setMinimumWidth(55);badge.setSizePolicy(QtWidgets.QSizePolicy.Policy.Fixed,QtWidgets.QSizePolicy.Policy.Fixed)
  cell=QtWidgets.QWidget();cell.setObjectName('column4');cell.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,QtWidgets.QSizePolicy.Policy.Preferred);cell.setStyleSheet('background: transparent;');cell_layout=QtWidgets.QHBoxLayout(cell);cell_layout.setContentsMargins(0,0,0,0);cell_layout.addWidget(badge,0,QtCore.Qt.AlignmentFlag.AlignCenter);layout.addWidget(cell);self._style_badge(badge)
  value=QtWidgets.QLabel(display_time,row);value.setObjectName('column5');value.setToolTip(display_time);value.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored,QtWidgets.QSizePolicy.Policy.Preferred);layout.addWidget(value);value.setVisible(bool(getattr(self.w,'_appearance',{}).get('prompt_dates',False)))
  copy_button=QtWidgets.QToolButton();copy_button.setObjectName('column6');copy_button.setIcon(icon('copy','#8b5cf6'));copy_button.setAccessibleName('프롬프트 복사');copy_button.setToolTip('프롬프트 복사');delete_button=QtWidgets.QToolButton();delete_button.setObjectName('column7');delete_button.setIcon(icon('trash','#8b5cf6'));delete_button.setAccessibleName('삭제');delete_button.setToolTip('삭제');layout.addWidget(copy_button);layout.addWidget(delete_button)
  check.toggled.connect(lambda checked,it=item:it.setCheckState(QtCore.Qt.CheckState.Checked if checked else QtCore.Qt.CheckState.Unchecked))
  copy_button.clicked.connect(lambda:self._row_action(item,False));delete_button.clicked.connect(lambda:self._row_action(item,True))
  item.setSizeHint(QtCore.QSize(0,38));self.items.setItemWidget(item,row)
 def _toggle_favorite(self,item,button,value):
  try:
   self.store.set_favorite(item.data(QtCore.Qt.ItemDataRole.UserRole),bool(value))
   mode=self.favorite_filter.currentIndex()
   if not mode and self._sort_key=='favorite':QtCore.QTimer.singleShot(0,self.refresh)
   if (mode==1 and not value) or (mode==2 and not self.external and value):
    scroll=self.items.verticalScrollBar().value();index=self.items.row(item)
    self.items.takeItem(index);self.items.verticalScrollBar().setValue(scroll)
  except Exception as exc:
   button.blockSignals(True);button.setChecked(not value);button.blockSignals(False);self.message.setText('즐겨찾기 저장 오류: '+str(exc))
 def set_date_visible(self,visible):
  self.header.setSectionHidden(5,not visible)
  for i in range(self.items.count()):
   row=self.items.itemWidget(self.items.item(i));date=row.findChild(QtWidgets.QLabel,'column5') if row else None
   if date:date.setVisible(visible)
  self._apply_columns();self._align_header()
 def _style_badge(self,badge):
  dark=not hasattr(self.w,'appearance_mode') or self.w.appearance_mode.currentData()=='dark'
  kind=badge.property('badgeKind');colors=({'video':('#8dcaff','#2779dd','#15304b'),'audio':('#92e1c3','#19845e','#123b2e'),'image':('#ddc0ff','#9456ef','#301b4b')} if dark else {'video':('#0656c8','#176fe4','#e9f3ff'),'audio':('#066341','#19845e','#e4f7ee'),'image':('#5b10c7','#792bdf','#f1e8ff')})
  fg,border,bg=colors.get(kind,colors['image']);badge.setStyleSheet(f'QLabel {{ color: {fg}; border: 1px solid {border}; background-color: {bg}; border-radius: 11px; padding: 0 7px; font-weight: 600; }}')
 def update_badges(self):
  from theme_manager import palette,PALETTES
  name=self.w.theme_combo.currentText() if hasattr(self.w,'theme_combo') else 'Amethyst';mode=self.w.appearance_mode.currentData() if hasattr(self.w,'appearance_mode') else 'dark';colors=palette(name if name in PALETTES else 'Amethyst',mode)
  self.header_band.setStyleSheet('background:'+colors[1]+';border:0;');self.header.setStyleSheet(header_style(self.w))
  for i in range(self.items.count()):
   item=self.items.item(i);row=self.items.itemWidget(item)
   if row:row.setStyleSheet(row_style(self.w,item == self.items.currentItem()))
  for badge in self.items.findChildren(QtWidgets.QLabel):
   if badge.property('badgeKind'):self._style_badge(badge)
 def _sync_item_check(self,item):
  row=self.items.itemWidget(item)
  if row:
   check=row.findChild(QtWidgets.QCheckBox)
   if check:
    check.blockSignals(True);check.setChecked(item.checkState()==QtCore.Qt.CheckState.Checked);check.blockSignals(False)
 def _row_action(self,item,delete):
  if delete and self._details_dirty():self.message.setText('수정 내용을 저장하거나 취소한 후 삭제하세요.');return
  self.items.setCurrentItem(item)
  if self.items.currentItem() is not item:return
  if not delete:self.copy_selected();return
  try:
   ident=item.data(QtCore.Qt.ItemDataRole.UserRole)
   if not self._confirm_delete(1):return
   self.store.delete_many([ident]);self._detail_id=None;self._detail_snapshot=None
   if self.current_id==ident:self.current_id=None
   self.refresh();self.message.setText('1개 항목을 삭제했습니다.')
  except Exception as exc:self.message.setText('삭제 오류: '+str(exc))
 def select(self,current,previous):
  if self._selecting:return
  if previous and self._details_dirty():
   answer=QtWidgets.QMessageBox.question(self.w,'수정 내용 확인','저장하지 않은 수정 내용을 버리고 다른 항목을 선택할까요?',QtWidgets.QMessageBox.StandardButton.Yes|QtWidgets.QMessageBox.StandardButton.No,QtWidgets.QMessageBox.StandardButton.No)
   if answer!=QtWidgets.QMessageBox.StandardButton.Yes:
    self._selecting=True;self.items.setCurrentItem(previous);self._selecting=False;return
  for old,active in ((previous,False),(current,True)):
   if old:
    row=self.items.itemWidget(old)
    if row:row.setStyleSheet(row_style(self.w,active))
  self._detail_id=None;self._detail_snapshot=None
  self._title_editing(False);self.title_edit_btn.setEnabled(bool(current));self.copy_negative_btn.setEnabled(False)
  self.hide_button.setEnabled(bool(current))
  if not current:
   self.title.clear();self.korean.clear();self.english.clear();self.negative.clear();self.settings.clear();return
  try:
   r=self.store.get(current.data(QtCore.Qt.ItemDataRole.UserRole));hidden=self._is_hidden(r);self.hide_button.blockSignals(True);self.hide_button.setChecked(hidden);self.hide_button.blockSignals(False);self.title.setText(r['title']);self.korean.setPlainText('' if hidden else r['korean']);self.english.setPlainText('' if hidden else r['english']);self.negative.setPlainText('' if hidden else (r.get('negative') or ''))
   for editor in (self.korean,self.english,self.negative):editor.setPlaceholderText('내용 숨김' if hidden else '')
   self.settings.setPlainText('내용 숨김' if hidden else json.dumps({'model':r['generator'],'profile':r['profile_id'],'workflow':r['workflow'],'mode':r.get('mode'),'settings':r['settings'],'h3':r['h3']},ensure_ascii=False,indent=2))
   locked=r['workflow']=='timeline'
   self.copy_negative_btn.setEnabled(bool(r.get('negative')))
   self._detail_id=r['id'];self._detail_snapshot=(self.title.text(),self.korean.toPlainText(),self.english.toPlainText(),self.negative.toPlainText())
   self.message.setText('타임라인 내용은 불러온 뒤 검토 화면에서 승인하세요.' if locked else '')
  except Exception as exc:self.message.setText('항목 오류: '+str(exc))
 def _is_hidden(self,record):
  policy=getattr(self.w,'_appearance',{}).get('vault_visibility_220','individual')
  return policy=='hidden' or (policy=='individual' and bool(record.get('content_hidden',False)))
 def _toggle_content(self,checked):
  try:
   r=self._selected()
   if getattr(self.w,'_appearance',{}).get('vault_visibility_220','individual')!='individual':
    self.message.setText('전체 표시 설정을 개별 설정 유지로 변경하세요.');self.hide_button.blockSignals(True);self.hide_button.setChecked(self._is_hidden(r));self.hide_button.blockSignals(False);return
   self.store.set_hidden(r['id'],bool(checked));self.select(self.items.currentItem(),None)
  except Exception as exc:self.message.setText('표시 상태 오류: '+str(exc))
 def refresh_visibility(self):
  if self.items.currentItem():self.select(self.items.currentItem(),None)
 def _edit_external(self,existing=False):
  from gui_layout import MODELS
  try:old=self._selected() if existing else None
  except LibraryError as exc:self.message.setText(str(exc));return
  if old and self._is_hidden(old):self.message.setText('내용을 표시한 후 수정하세요.');return
  d=QtWidgets.QDialog(self.w);d.setWindowTitle('외부 프롬프트 수정' if old else '외부 프롬프트 등록');d.resize(650,500);form=QtWidgets.QFormLayout(d)
  title=QtWidgets.QLineEdit((old or {}).get('title',''));model=QtWidgets.QComboBox();model.addItem('미분류','unclassified')
  for key,value in MODELS.items():model.addItem(value[0],key)
  model.setCurrentIndex(max(0,model.findData((old or {}).get('generator','unclassified'))));profile=QtWidgets.QLineEdit((old or {}).get('profile_id','default'));kind=QtWidgets.QComboBox();kind.addItem('이미지','image');kind.addItem('영상','video');kind.setCurrentIndex(max(0,kind.findData((old or {}).get('modality','image'))));positive=QtWidgets.QPlainTextEdit((old or {}).get('english',''));negative=QtWidgets.QPlainTextEdit((old or {}).get('negative') or '')
  for name,widget in [('제목',title),('모델',model),('프로파일',profile),('유형',kind),('프롬프트',positive),('네거티브 프롬프트',negative)]:form.addRow(name,widget)
  buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Save|QtWidgets.QDialogButtonBox.Cancel);form.addRow(buttons);buttons.accepted.connect(d.accept);buttons.rejected.connect(d.reject)
  if d.exec()!=QtWidgets.QDialog.Accepted:return
  try:
   gen=model.currentData();media=kind.currentData()
   if (gen in ('minimax_h3','wan_video','ltx_video'))!=(media=='video') and gen!='unclassified':raise LibraryError('선택한 모델과 프롬프트 유형이 일치하지 않습니다.')
   if gen=='unclassified' and media=='video':gen='external_video'
   record={'source_type':'external','title':title.text(),'modality':media,'generator':gen,'variant':None,'profile_id':profile.text().strip() or 'default','workflow':'normal','mode':None,'korean':'','english':positive.toPlainText(),'negative':negative.toPlainText() or None,'settings':{},'h3':{}}
   self.store.save(record,old['id'] if old else None);self.refresh()
  except Exception as exc:QtWidgets.QMessageBox.warning(self.w,'저장 오류',str(exc))
 def _selected(self):
  item=self.items.currentItem()
  if not item:raise LibraryError('항목을 선택하세요.')
  return self.store.get(item.data(QtCore.Qt.ItemDataRole.UserRole))
 def capture_pending(self):
  w=self.w
  beta2=w.beta2_video.values() if hasattr(w,'beta2_video') and w.generator.currentData()=='minimax_h3' and w.beta2_video.active.isChecked() else None
  return {'beta2_video':beta2,'beta2_negative_enabled':bool(w.negative.text().strip()),'generator':w.generator.currentData(),'variant':w.profile.currentData(),'profile_id':w.profile.currentText(),'workflow':w.workflow.currentData(),'mode':w.mode.currentText() if w.generator.currentData()=='minimax_h3' else None,'korean':w.source.toPlainText(),'options_text':w.options.toPlainText(),'trigger_snapshots':copy.deepcopy(w.trigger_vault.selected),'lora_triggers':w.lora_triggers.text(),'negative_ko':w.negative.text(),'sound':w.sound.text(),'music':w.music.text(),'qwen_model_path':w.config['model_path']}
 def complete(self,value):
  self.context=copy.deepcopy(self.pending);self.value=copy.deepcopy(value);self.pending=None;self.current_id=None;self.settings_extra={};self.loaded_h3=None
 def _session_json(self):
  directory=data_root();directory.mkdir(parents=True,exist_ok=True);fd,path=tempfile.mkstemp(prefix='.babel-review-',suffix='.json',dir=directory);os.close(fd)
  try:self.w.service.save(path);return json.loads(Path(path).read_text(encoding='utf8'))
  finally:
   try:os.unlink(path)
   except FileNotFoundError:pass
 def _session_service(self,data):
  directory=data_root();directory.mkdir(parents=True,exist_ok=True);fd,path=tempfile.mkstemp(prefix='.babel-review-',suffix='.json',dir=directory)
  try:
   with os.fdopen(fd,'w',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,allow_nan=False)
   service=TimelineReviewService(self.w.server,self.w.profile_root);view=service.load(path);return service,view
  finally:
   try:os.unlink(path)
   except FileNotFoundError:pass
 def _record(self,title):
  w=self.w
  if not self.context or self.value is None or not w.display_kind:raise LibraryError('저장할 생성 결과가 없습니다.')
  if self.capture_pending()!=self.context:raise LibraryError('생성 후 입력 또는 옵션이 변경됐습니다. 다시 생성한 뒤 저장하세요.')
  c=self.context;value=self.value;tl=c['workflow']=='timeline';current=w.service.get_review() if tl else value
  try:options=json.loads(c['options_text'])
  except ValueError as exc:raise LibraryError('생성 옵션 JSON을 읽을 수 없습니다.') from exc
  settings=copy.deepcopy(getattr(self,'settings_extra',{}));settings.update({'options':options,'trigger_snapshots':copy.deepcopy(c.get('trigger_snapshots',[])),'lora_triggers':c['lora_triggers'],'negative_ko':c['negative_ko']});settings.setdefault('qwen_model_path',c['qwen_model_path'])
  if tl:settings.update({'soundscape':c['sound'],'music':c['music']})
  if c.get('beta2_video') is not None:
   settings['beta2_video']=copy.deepcopy(c['beta2_video']);settings['beta2_original_source']=c['korean']
  settings['beta2_negative_enabled']=c.get('beta2_negative_enabled',False)
  if getattr(w,'beta2_audio_box',None) and not w.beta2_audio_box.isHidden():settings['beta2_audio_prompt']=w.beta2_audio_output.toPlainText()
  if getattr(w,'beta2_visual_box',None) and not w.beta2_visual_box.isHidden():settings['beta2_visual_prompt']=w.beta2_visual_output.toPlainText()
  h3={}
  if c['generator']=='minimax_h3':
   if getattr(self,'loaded_h3',None) is not None:h3=copy.deepcopy(self.loaded_h3)
   if tl or not h3:h3.update({'fields':copy.deepcopy(current.get('fields')),'timeline':copy.deepcopy(current.get('timeline')),'semantic_review':current.get('semantic_review'),'structured_matches_current':True})
   if tl:h3['review_session']=self._session_json()
  if tl:
   from trigger_loader import assemble
   english=assemble(current['prompt'],c.get('trigger_snapshots',[]),c['generator'])
  else:english=w.output.toPlainText()
  legacy_negative=None
  marker='\n\n[네거티브 프롬프트]\n'
  if not tl and not c.get('beta2_negative_enabled') and marker in english:english,legacy_negative=english.split(marker,1)
  if not english.strip():raise LibraryError('프롬프트가 비어 있습니다.')
  if h3 and not tl and english!=current['prompt']:h3['structured_matches_current']=False
  negative=w.beta2_negative_output.toPlainText() if c.get('beta2_negative_enabled') else (legacy_negative if legacy_negative is not None else current.get('negative'))
  korean=c['korean']
  if not korean.strip() and c.get('beta2_video'):
   data=c['beta2_video'];korean='\n'.join([data.get('timeline_text','')]+[v for v in data.get('visual',{}).values() if v.strip()]+[v for subject in data.get('subjects',[]) for v in subject.values() if v.strip()]).strip()
  return {'title':title,'modality':'video' if c['generator'] in ('minimax_h3','wan_video','ltx_video') else 'image','generator':c['generator'],'variant':c['variant'],'profile_id':current['profile_id'],'workflow':c['workflow'],'mode':current.get('timeline_mode',c['mode']) if tl else c['mode'],'korean':korean,'english':english,'negative':negative,'settings':settings,'h3':h3}
 def save_current(self,title):
  r=self._record(title);saved=self.store.save(r,self.current_id);self.current_id=saved['id'];self.w.info.setText('보관함에 저장했습니다.');return saved
 def save_dialog(self):
  if not self.w.display_kind:self.w.info.setText('저장할 생성 결과가 없습니다.');return
  try:initial=self.store.get(self.current_id)['title'] if self.current_id else ''
  except Exception as exc:self.w.info.setText('보관함 오류: '+str(exc));return
  title,ok=QtWidgets.QInputDialog.getText(self.w,'보관함에 저장','프롬프트 제목',text=initial)
  if ok:
   try:self.save_current(title)
   except Exception as exc:self.w.info.setText('보관함 저장 오류: '+str(exc))
 def _title_editing(self,enabled):
  self.title.setReadOnly(not enabled);self.title_edit_btn.setVisible(not enabled);self.update_btn.setVisible(enabled);self.revert_btn.setVisible(enabled)
  if enabled:self.title.setFocus();self.title.selectAll()
 def begin_title_edit(self):
  if self.items.currentItem():self._title_editing(True)
 def update_selected(self):
  try:
   r=self._selected();self.store.rename(r['id'],self.title.text());self._detail_id=None;self._detail_snapshot=None;self._title_editing(False);self.refresh()
   for i in range(self.items.count()):
    if self.items.item(i).data(QtCore.Qt.ItemDataRole.UserRole)==r['id']:self.items.setCurrentRow(i);break
   self.message.setText('제목을 저장했습니다.')
  except Exception as exc:self.message.setText('제목 저장 오류: '+str(exc))
 def copy_negative(self):
  try:
   text=self._selected().get('negative')
   if not text:raise LibraryError('네거티브 프롬프트가 없습니다.')
   QtWidgets.QApplication.clipboard().setText(text);self.message.setText('네거티브 프롬프트를 복사했습니다.')
  except Exception as exc:self.message.setText('복사 오류: '+str(exc))
 def copy_all(self):
  try:
   r=self._selected();text=r['english'];negative=r.get('negative')
   if r['workflow']=='timeline':
    service,view=self._session_service(r['h3']['review_session'])
    from trigger_loader import assemble
    if assemble(view['prompt'],r.get('settings',{}).get('trigger_snapshots',[]),r['generator'])!=text or view['semantic_review']!='approved':raise LibraryError('타임라인 검토 승인 후 복사할 수 있습니다.')
   QtWidgets.QApplication.clipboard().setText('Prompt:\n'+text+'\n\nNegative Prompt:\n'+negative if negative else text);self.message.setText('전체 프롬프트를 복사했습니다.')
  except Exception as exc:self.message.setText('복사 오류: '+str(exc))
 def copy_selected(self):
  try:
   r=self._selected()
   text=r['english']
   if r['workflow']=='timeline':
    service,view=self._session_service(r['h3']['review_session'])
    from trigger_loader import assemble
    if assemble(view['prompt'],r.get('settings',{}).get('trigger_snapshots',[]),r['generator'])!=text:raise LibraryError('저장된 타임라인과 검토 세션이 일치하지 않습니다.')
    if view['semantic_review']!='approved':raise LibraryError('타임라인 검토 승인 후 복사할 수 있습니다.')
    text=r['english']
   QtWidgets.QApplication.clipboard().setText(text);self.message.setText('프롬프트를 복사했습니다.')
  except Exception as exc:self.message.setText('복사 오류: '+str(exc))
 def _confirm_delete(self,count):
  box=QtWidgets.QMessageBox(self.w);box.setWindowTitle('삭제 확인');box.setText(f'선택한 프롬프트 {count}개를 삭제하시겠습니까?');delete=box.addButton('삭제',QtWidgets.QMessageBox.ButtonRole.AcceptRole);cancel=box.addButton('취소',QtWidgets.QMessageBox.ButtonRole.RejectRole);box.setDefaultButton(cancel);box.exec()
  return box.clickedButton()==delete
 def delete_selected(self):
  try:
   if self._details_dirty():raise LibraryError('수정 내용을 저장하거나 취소한 후 삭제하세요.')
   ids=[self.items.item(i).data(QtCore.Qt.ItemDataRole.UserRole) for i in range(self.items.count()) if self.items.item(i).checkState()==QtCore.Qt.CheckState.Checked]
   if not ids:ids=[self._selected()['id']]
   if not self._confirm_delete(len(ids)):return
   self.store.delete_many(ids)
   self._detail_id=None;self._detail_snapshot=None
   if self.current_id in ids:self.current_id=None
   self.refresh();self.message.setText(f'{len(ids)}개 항목을 삭제했습니다.')
  except Exception as exc:self.message.setText('삭제 오류: '+str(exc))
 def load_selected(self):
  try:
   if self.w.busy:raise LibraryError('생성이 끝난 후 불러오세요.')
   r=self._selected();w=self.w
   if self._details_dirty():raise LibraryError('수정 내용을 먼저 저장하거나 취소하세요.')
   loaded=load_profile(w.profile_root,r['generator'],r['variant'])
   if loaded['profile']['profile_id']!=r['profile_id']:raise LibraryError('저장된 프로파일이 현재 프로파일과 다릅니다.')
   if r['workflow']=='timeline' and (r['variant'] is not None or r['mode'] not in ('T2VA','I2VA','FL2VA','L2VA')):raise LibraryError('현재 지원하지 않는 타임라인 프로파일입니다.')
   if r['generator']=='minimax_h3' and r['mode'] not in ('T2VA','I2VA','FL2VA','L2VA','reference'):raise LibraryError('지원하지 않는 H3 모드입니다.')
   if w.generator.findData(r['generator'])<0:raise LibraryError('저장된 생성기를 찾을 수 없습니다.')
   if not isinstance(r['settings'].get('options',{}),dict):raise LibraryError('저장된 옵션이 올바르지 않습니다.')
   if any(not isinstance(r['settings'].get(k,''),str) for k in ('negative_ko','soundscape','music')):raise LibraryError('저장된 설정 형식이 올바르지 않습니다.')
   draft=(w.source.toPlainText().strip() or w.output.toPlainText().strip() or w.negative.text().strip() or w.options.toPlainText().strip() not in ('','{}') or w.sound.text().strip() not in ('','N/A') or w.music.text().strip() not in ('','N/A'))
   if draft:
    answer=QtWidgets.QMessageBox.question(w,'입력 덮어쓰기','현재 입력과 결과를 바꾸고 보관함 항목을 불러올까요?',QtWidgets.QMessageBox.StandardButton.Yes|QtWidgets.QMessageBox.StandardButton.No,QtWidgets.QMessageBox.StandardButton.No)
    if answer!=QtWidgets.QMessageBox.StandardButton.Yes:return
   service=None;view=None
   if r['workflow']=='timeline':
    service,view=self._session_service(r['h3']['review_session'])
    from trigger_loader import assemble
    if assemble(view['prompt'],r.get('settings',{}).get('trigger_snapshots',[]),r['generator'])!=r['english'] or view['profile_id']!=r['profile_id']:raise LibraryError('타임라인 프롬프트와 검토 세션이 일치하지 않습니다.')
   gi=w.generator.findData(r['generator'])
   if gi<0:raise LibraryError('저장된 생성기를 찾을 수 없습니다.')
   w.generator.setCurrentIndex(gi);pi=w.profile.findData(r['variant'])
   if pi<0:raise LibraryError('저장된 프로파일을 찾을 수 없습니다.')
   w.profile.setCurrentIndex(pi)
   if r['generator']=='minimax_h3':
    wi=w.workflow.findData(r['workflow']);mi=w.mode.findText(r['mode'] or 'T2VA')
    if wi<0 or mi<0:raise LibraryError('지원하지 않는 H3 모드입니다.')
    w.workflow.setCurrentIndex(wi);w.mode.setCurrentIndex(mi)
   if r['generator']=='qwen_image':
    qi=w.qwen_mode.findData(r['settings'].get('options',{}).get('qwen_mode','generation'));w.qwen_mode.setCurrentIndex(max(0,qi))
   if r['generator'] in ('wan_video','ltx_video'):
    options=r['settings'].get('options',{});mode=w.video_task_mode.findText(options.get('video_mode','T2V'));pipeline=w.video_pipeline.findData(options.get('video_pipeline','unknown'))
    if mode<0 or pipeline<0:raise LibraryError('저장된 영상 모드 또는 파이프라인을 찾을 수 없습니다.')
    w.video_task_mode.setCurrentIndex(mode);w.video_pipeline.setCurrentIndex(pipeline)
   w.trigger_vault.selected=copy.deepcopy(r['settings'].get('trigger_snapshots',r['settings'].get('options',{}).get('trigger_snapshots',[])));w.trigger_vault.update_label();w._request_triggers=copy.deepcopy(w.trigger_vault.selected);w._request_generator=r['generator']
   w.beta2_video.restore(r['settings'].get('beta2_video'));w.source.setPlainText(r['settings'].get('beta2_original_source',r['korean']));w.options.setPlainText(json.dumps(r['settings'].get('options',{}),ensure_ascii=False,indent=2));w.lora_triggers.setText(r['settings'].get('lora_triggers',', '.join(r['settings'].get('options',{}).get('tags',[]))));w.flux_cfg.setValue(r['settings'].get('options',{}).get('true_cfg_scale',1.0));w._sync_triggers();w._display_selected_triggers();w.negative.setText(r['settings'].get('negative_ko',''));w.sound.setText(r['settings'].get('soundscape','N/A'));w.music.setText(r['settings'].get('music','N/A'))
   if service:w.service=service;w._render_review(view);self.value=copy.deepcopy(view)
   else:
    w.output.setReadOnly(w.generator.currentData()!='minimax_h3')
    w.output.setPlainText(r['english']+('\n\n[네거티브 프롬프트]\n'+r['negative'] if r.get('negative') and not r['settings'].get('beta2_negative_enabled',False) else ''));w.display_kind='normal';self.value={'prompt':r['english'],'negative':r.get('negative'),'profile_id':r['profile_id'],'fields':r['h3'].get('fields'),'timeline':r['h3'].get('timeline'),'semantic_review':r['h3'].get('semantic_review')}
   neg_enabled=bool(r['settings'].get('beta2_negative_enabled',False) or r.get('negative'));w._update_negative_capability();w.beta2_negative_box.setVisible(neg_enabled);w.beta2_negative_output.setPlainText(r.get('negative') or '')
   audio_text=r['settings'].get('beta2_audio_prompt','');w.beta2_audio_box.setVisible(bool(audio_text));w.beta2_audio_output.setPlainText(audio_text)
   visual_text=r['settings'].get('beta2_visual_prompt','');w.beta2_visual_box.setVisible(bool(visual_text));w.beta2_visual_output.setReadOnly(r['workflow']=='timeline');w.beta2_visual_output.setPlainText(visual_text)
   self.context=self.capture_pending();self.settings_extra=copy.deepcopy(r['settings']);self.loaded_h3=copy.deepcopy(r['h3']) if r['generator']=='minimax_h3' else None;self.current_id=r['id'];w.navigate('generate');w._actions();w.info.setText('보관함 항목을 불러왔습니다.');
  except Exception as exc:self.message.setText('불러오기 오류: '+str(exc))

