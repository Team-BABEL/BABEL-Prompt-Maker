"""Optional per-user Windows desktop shortcut through the system Shell COM API."""
import base64,json,os,subprocess,sys,uuid
from pathlib import Path

NAME='BABEL Prompt Maker.lnk'
MARKER='BABEL Prompt Maker | managed shortcut v1'
class ShortcutError(ValueError):pass

def _powershell(script,extra=None):
    env=os.environ.copy();env.update(extra or {})
    exe=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    if not exe.is_file():raise ShortcutError('Windows PowerShell을 찾을 수 없습니다: '+str(exe))
    code='[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); '+script
    result=subprocess.run([str(exe),'-NoLogo','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(code.encode('utf-16le')).decode('ascii')],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=30)
    if result.returncode:raise ShortcutError('Windows 바로가기 처리 오류: '+result.stderr.decode('utf-8','replace')[-1000:])
    return result.stdout.decode('utf-8-sig','replace').strip()

def desktop_path():
    value=_powershell("[Environment]::GetFolderPath('DesktopDirectory')")
    if not value or not Path(value).is_dir():raise ShortcutError('사용자 바탕화면을 찾을 수 없습니다: '+value)
    return Path(value)

def inspect(path):
    path=Path(path)
    if not path.exists():return None
    output=_powershell("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:BPM_LINK_PATH); @{target=$s.TargetPath;description=$s.Description;working=$s.WorkingDirectory;icon=$s.IconLocation} | ConvertTo-Json -Compress",{'BPM_LINK_PATH':str(path)})
    try:return json.loads(output)
    except ValueError as exc:raise ShortcutError('기존 바로가기를 읽을 수 없습니다.') from exc

def current_target():
    if not getattr(sys,'frozen',False) or Path(sys.executable).name.lower()!='bpm.exe':raise ShortcutError('바로가기는 패키징된 BPM.exe에서만 사용할 수 있습니다.')
    return Path(sys.executable).resolve()

def classify(path,exe):
    info=inspect(path)
    if not info:return 'absent',None
    raw=info.get('target') or ''
    if not raw:return 'unrelated',info
    old=Path(raw)
    if os.path.normcase(os.path.abspath(str(old)))==os.path.normcase(os.path.abspath(str(exe))):return 'current',info
    if info.get('description')==MARKER and old.name.lower()=='bpm.exe':return 'previous',info
    root=old.parent
    if old.name.lower()=='bpm.exe' and (root/'resources'/'Babel-Tower.ico').is_file() and (root/'generators'/'pony'/'profile.json').is_file():return 'previous',info
    return 'unrelated',info

def create(exe=None,approve_previous=False):
    exe=Path(exe).resolve() if exe else current_target();desk=desktop_path();dest=desk/NAME
    status,old=classify(dest,exe)
    if status=='current':return '이미 현재 BPM 바로가기가 있습니다: '+str(dest)
    if status=='unrelated':raise ShortcutError('같은 이름의 무관한 바로가기를 변경하지 않습니다: '+str(dest))
    if status=='previous' and not approve_previous:raise ShortcutError('이전 BPM 바로가기 갱신에 사용자 확인이 필요합니다.')
    before=(dest.stat().st_mtime_ns,dest.stat().st_size) if dest.exists() else None
    temp=desk/('.bpm-'+uuid.uuid4().hex+'.lnk')
    try:
        _powershell("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:BPM_LINK_PATH); $s.TargetPath=$env:BPM_EXE; $s.WorkingDirectory=$env:BPM_DIR; $s.IconLocation=$env:BPM_EXE+',0'; $s.Description=$env:BPM_DESC; $s.Save()",{'BPM_LINK_PATH':str(temp),'BPM_EXE':str(exe),'BPM_DIR':str(exe.parent),'BPM_DESC':MARKER})
        now=(dest.stat().st_mtime_ns,dest.stat().st_size) if dest.exists() else None
        if now!=before:raise ShortcutError('기존 바로가기가 변경되어 작업을 취소했습니다.')
        os.replace(temp,dest)
    finally:
        if temp.exists():temp.unlink()
    return '바탕화면 바로가기를 저장했습니다: '+str(dest)+'\n폴더 이동 후 다시 갱신하세요.'

def remove():
    dest=desktop_path()/NAME;info=inspect(dest)
    if not info:return 'BPM 바로가기가 없습니다.'
    if info.get('description')!=MARKER or Path(info.get('target') or '').name.lower()!='bpm.exe':raise ShortcutError('BPM이 생성한 바로가기인지 확인할 수 없어 제거하지 않습니다.')
    before=(dest.stat().st_mtime_ns,dest.stat().st_size)
    if inspect(dest)!=info or (dest.stat().st_mtime_ns,dest.stat().st_size)!=before:raise ShortcutError('바로가기가 변경되어 제거를 취소했습니다.')
    dest.unlink();return 'BPM 바로가기를 제거했습니다.'
