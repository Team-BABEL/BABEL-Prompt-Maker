"""Local transactional prompt library. No generation or review logic."""
import copy,json,re,sqlite3,uuid
from datetime import datetime,timezone
from contextlib import closing
from pathlib import Path

class LibraryError(ValueError): pass

def _now():return datetime.now(timezone.utc).isoformat(timespec='microseconds')

def _validate(record):
    if not isinstance(record,dict):raise LibraryError('항목 형식이 올바르지 않습니다.')
    for key in ('id','title','created_at','updated_at','modality','generator','profile_id','workflow','korean','english'):
        if not isinstance(record.get(key),str) or (not record[key].strip() and not (key=='korean' and record.get('source_type')=='external')):raise LibraryError('필수 항목이 비어 있습니다: '+key)
    try:uuid.UUID(record['id']);datetime.fromisoformat(record['created_at']);datetime.fromisoformat(record['updated_at'])
    except (ValueError,TypeError) as exc:raise LibraryError('식별자 또는 시간 형식이 잘못되었습니다.') from exc
    if record['modality'] not in ('image','video') or record['workflow'] not in ('normal','timeline'):raise LibraryError('모델 또는 작업 종류가 잘못되었습니다.')
    if not re.fullmatch(r'[a-z0-9_]+',record['generator']):raise LibraryError('생성기 ID가 잘못되었습니다.')
    if record.get('source_type')!='external' and (record['generator'] in ('minimax_h3','wan_video','ltx_video')) != (record['modality']=='video'):raise LibraryError('생성기와 이미지·영상 구분이 일치하지 않습니다.')
    if record.get('variant') is not None and (not isinstance(record['variant'],str) or not re.fullmatch(r'[a-z0-9_]+',record['variant'])):raise LibraryError('프로파일 ID가 잘못되었습니다.')
    if record.get('mode') is not None and not isinstance(record['mode'],str):raise LibraryError('모드 형식이 잘못되었습니다.')
    if record.get('negative') is not None and not isinstance(record['negative'],str):raise LibraryError('네거티브 형식이 잘못되었습니다.')
    if not isinstance(record.get('settings'),dict) or not isinstance(record.get('h3'),dict):raise LibraryError('설정 또는 구조화 데이터 형식이 잘못되었습니다.')
    if record['workflow']=='timeline' and (record['generator']!='minimax_h3' or not isinstance(record['h3'].get('review_session'),dict)):
        raise LibraryError('타임라인 검토 데이터가 누락되었습니다.')
    try:json.dumps(record,ensure_ascii=False,allow_nan=False)
    except (TypeError,ValueError) as exc:raise LibraryError('JSON으로 저장할 수 없는 데이터입니다.') from exc
    return record

class PromptLibrary:
    def __init__(self,path):self.path=Path(path)
    def _open(self):
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            con=sqlite3.connect(str(self.path),timeout=5)
            try:
                version=con.execute('PRAGMA user_version').fetchone()[0]
                if version not in (0,1):raise LibraryError('지원하지 않는 보관함 버전입니다.')
                tables={r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
                if version==0 and tables:raise LibraryError('알 수 없는 데이터베이스는 변경하지 않습니다.')
                if version==1 and 'prompts' not in tables:raise LibraryError('보관함 테이블이 없습니다.')
                if version==0:
                    con.execute('CREATE TABLE prompts (id TEXT PRIMARY KEY, title TEXT NOT NULL, updated_at TEXT NOT NULL, generator TEXT NOT NULL, modality TEXT NOT NULL, korean TEXT NOT NULL, english TEXT NOT NULL, payload TEXT NOT NULL)')
                    con.execute('PRAGMA user_version=1')
                con.commit();return con
            except Exception:con.close();raise
        except (sqlite3.Error,OSError) as exc:raise LibraryError('보관함을 열 수 없습니다: '+str(exc)) from exc
    def get(self,identity):
        try:
            with closing(self._open()) as con, con:
                row=con.execute('SELECT id,title,updated_at,generator,modality,korean,english,payload FROM prompts WHERE id=?',(identity,)).fetchone()
            if row is None:raise LibraryError('항목을 찾을 수 없습니다.')
            r=json.loads(row[7]);_validate(r)
            if (r['id'],r['title'],r['updated_at'],r['generator'],r['modality'],r['korean'],r['english'])!=row[:7]:raise LibraryError('보관함 항목의 데이터가 일치하지 않습니다.')
            return r
        except LibraryError:raise
        except (sqlite3.Error,OSError,ValueError,TypeError,KeyError) as exc:raise LibraryError('보관함 항목을 읽을 수 없습니다: '+str(exc)) from exc
    def list(self,query='',generator='',modality=''):
        try:
            with closing(self._open()) as con, con:
                rows=con.execute('SELECT id FROM prompts WHERE (?="" OR generator=?) AND (?="" OR modality=?) AND (?="" OR title LIKE ? ESCAPE "\\" OR korean LIKE ? ESCAPE "\\" OR english LIKE ? ESCAPE "\\") ORDER BY updated_at DESC,id DESC',(generator,generator,modality,modality,query,*(["%"+query.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+"%"]*3))).fetchall()
            return [self.get(row[0]) for row in rows]
        except LibraryError:raise
        except (sqlite3.Error,OSError,ValueError,TypeError) as exc:raise LibraryError('보관함 목록을 읽을 수 없습니다: '+str(exc)) from exc
    def save(self,record,identity=None):
        r=copy.deepcopy(record);now=_now()
        try:
            with closing(self._open()) as con, con:
                con.execute('BEGIN IMMEDIATE')
                if identity:
                    row=con.execute('SELECT payload FROM prompts WHERE id=?',(identity,)).fetchone()
                    if row is None:raise LibraryError('항목을 찾을 수 없습니다.')
                    old=json.loads(row[0]);_validate(old);r['id']=old['id'];r['created_at']=old['created_at'];r['favorite']=bool(old.get('favorite',False));r['content_hidden']=bool(old.get('content_hidden',False))
                else:r['id']=str(uuid.uuid4());r['created_at']=now
                r['updated_at']=now;_validate(r);payload=json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':'))
                if identity:
                    con.execute('UPDATE prompts SET title=?,updated_at=?,generator=?,modality=?,korean=?,english=?,payload=? WHERE id=?',(r['title'],now,r['generator'],r['modality'],r['korean'],r['english'],payload,identity))
                else:con.execute('INSERT INTO prompts VALUES (?,?,?,?,?,?,?,?)',(r['id'],r['title'],now,r['generator'],r['modality'],r['korean'],r['english'],payload))
            return r
        except LibraryError:raise
        except (sqlite3.Error,OSError,ValueError,TypeError) as exc:raise LibraryError('보관함에 저장할 수 없습니다: '+str(exc)) from exc
    def set_favorite(self,identity,enabled):
        if type(enabled) is not bool:raise LibraryError('즐겨찾기 값이 잘못되었습니다.')
        try:
            with closing(self._open()) as con, con:
                con.execute('BEGIN IMMEDIATE')
                row=con.execute('SELECT payload FROM prompts WHERE id=?',(identity,)).fetchone()
                if row is None:raise LibraryError('항목을 찾을 수 없습니다.')
                record=json.loads(row[0]);_validate(record);record['favorite']=enabled
                con.execute('UPDATE prompts SET payload=? WHERE id=?',(json.dumps(record,ensure_ascii=False,allow_nan=False,separators=(',',':')),identity))
            return record
        except (sqlite3.Error,OSError,ValueError,TypeError) as exc:raise LibraryError('즐겨찾기를 저장할 수 없습니다: '+str(exc)) from exc

    def set_hidden(self,identity,enabled):
        if type(enabled) is not bool:raise LibraryError('표시 상태가 잘못되었습니다.')
        try:
            with closing(self._open()) as con, con:
                con.execute('BEGIN IMMEDIATE');row=con.execute('SELECT payload FROM prompts WHERE id=?',(identity,)).fetchone()
                if row is None:raise LibraryError('항목을 찾을 수 없습니다.')
                record=json.loads(row[0]);_validate(record);record['content_hidden']=enabled
                con.execute('UPDATE prompts SET payload=? WHERE id=?',(json.dumps(record,ensure_ascii=False,allow_nan=False,separators=(',',':')),identity))
            return record
        except (sqlite3.Error,OSError,ValueError,TypeError) as exc:raise LibraryError('표시 상태를 저장할 수 없습니다: '+str(exc)) from exc

    def rename(self,identity,title):
        if not isinstance(title,str) or not title.strip():raise LibraryError('제목을 입력하세요.')
        try:
            with closing(self._open()) as con, con:
                con.execute('BEGIN IMMEDIATE')
                row=con.execute('SELECT payload FROM prompts WHERE id=?',(identity,)).fetchone()
                if row is None:raise LibraryError('항목을 찾을 수 없습니다.')
                r=json.loads(row[0]);_validate(r);r['title']=title;_validate(r)
                payload=json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':'))
                con.execute('UPDATE prompts SET title=?,payload=? WHERE id=?',(title,payload,identity))
            return r
        except LibraryError:raise
        except (sqlite3.Error,OSError,ValueError,TypeError) as exc:raise LibraryError('제목을 저장할 수 없습니다: '+str(exc)) from exc

    def delete(self,identity):
        try:
            with closing(self._open()) as con, con:
                c=con.execute('DELETE FROM prompts WHERE id=?',(identity,))
                if c.rowcount!=1:raise LibraryError('항목을 찾을 수 없습니다.')
        except LibraryError:raise
        except (sqlite3.Error,OSError) as exc:raise LibraryError('항목을 삭제할 수 없습니다: '+str(exc)) from exc


    def delete_many(self, identities):
        """Delete the selected records in one database transaction."""
        try:
            with closing(self._open()) as con, con:
                for identity in identities:
                    c=con.execute('DELETE FROM prompts WHERE id=?',(identity,))
                    if c.rowcount!=1:raise LibraryError('항목을 찾을 수 없습니다.')
        except LibraryError:raise
        except (sqlite3.Error,OSError) as exc:raise LibraryError('항목을 삭제할 수 없습니다: '+str(exc)) from exc
