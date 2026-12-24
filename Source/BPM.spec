# PyInstaller OneDir build; mutable resources are assembled beside BPM.exe.
a = Analysis(['start_babel.pyw'], pathex=[], binaries=[], datas=[], hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=['numpy','pandas','matplotlib','tkinter','PySide6.QtWebEngineCore','PySide6.QtWebEngineWidgets','PySide6.QtQml','PySide6.QtQuick'], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='BPM', debug=False, bootloader_ignore_signals=False, strip=False, upx=False, console=False, icon='resources/brand_210/BABEL.ico', version='version_info.txt')
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='BPM')
