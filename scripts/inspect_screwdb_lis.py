import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import os

profil_dir = str(ws_path(r"2022.0/Environments/default/General/Shared/Profil"))
with open(os.path.join(profil_dir, "screwdb.lis"), "r", encoding="latin-1", errors="ignore") as f:
    lines = [f.readline() for _ in range(60)]
    print("".join(lines))
