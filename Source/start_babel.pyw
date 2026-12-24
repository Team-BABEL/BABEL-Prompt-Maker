"""Windows GUI launcher with a session-scoped log."""
import ctypes,faulthandler,sys,traceback,os
from babel_paths import ROOT
from session_log import start

def main():
    os.chdir(ROOT)
    if sys.platform=='win32':
        try:ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('BABEL.PromptMaker.Desktop')
        except (OSError,AttributeError):pass
    try:session=start()
    except Exception as exc:
        if sys.platform=='win32':ctypes.windll.user32.MessageBoxW(None,'세션 로그를 시작할 수 없습니다. 프로그램 내부 data 폴더의 쓰기 권한을 확인하세요.\n'+str(exc),'BABEL Prompt Maker 오류',0x10);return
        raise
    completed=False;qt_core=None;previous=None
    try:
        faulthandler.enable(file=session.file)
        from version import APP_TITLE
        print(f'--- {APP_TITLE} startup ---')
        print('python_executable=',sys.executable)
        if sys.version_info[:2]!=(3,10):raise RuntimeError('BABEL에는 Python 3.10이 필요합니다.')
        if sys.platform=='win32':print('console_attached=',bool(ctypes.windll.kernel32.GetConsoleWindow()))
        from PySide6 import QtCore
        qt_core=QtCore
        def log_qt_message(kind,context,message):
            session.file.write(f'Qt {kind}: {message}\n')
            if previous is not None:previous(kind,context,message)
        previous=QtCore.qInstallMessageHandler(log_qt_message)
        from babel_gui import main as launch
        code=launch();completed=code==0
    except Exception:
        traceback.print_exc();session.file.flush()
        if sys.platform=='win32':ctypes.windll.user32.MessageBoxW(None,'BABEL을 시작할 수 없습니다. 세션 로그를 확인하세요.\n'+str(session.path),'BABEL Prompt Maker 오류',0x10)
        else:raise
    finally:
        if qt_core is not None:qt_core.qInstallMessageHandler(previous)
        faulthandler.disable();session.close(remove=completed)

if __name__=='__main__':main()
