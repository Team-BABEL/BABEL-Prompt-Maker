"""Single portable installation root for source and frozen applications."""
import sys
from pathlib import Path

def program_root():
    return Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent

ROOT = program_root()
GENERATORS = ROOT / "generators"
RESOURCES = ROOT / "resources"
RUNTIME = ROOT / "runtime"
MODELS = ROOT / "models"
DATA = ROOT / "data"

def resolve_path(value, root=ROOT):
    p = Path(value)
    return p if p.is_absolute() else Path(root) / p

def portable_path(value, root=ROOT):
    p = resolve_path(value, root).resolve()
    try: return p.relative_to(Path(root).resolve()).as_posix()
    except ValueError: return str(p)

def validate_installation(root=ROOT):
    root=Path(root)
    for rel in ('generators', 'resources/fonts', 'resources/icons', 'runtime/llama-server.exe'):
        path=root / rel
        if not path.exists():
            raise FileNotFoundError('필수 내부 파일 또는 폴더가 없습니다: '+str(path)+' — 프로그램 파일을 복구하세요.')
