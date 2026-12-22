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
for fname in ["rebar_database.inp", "rebar_database_EC2.inp", "mesh_database.inp", "Rebar_FIN.lis"]:
    fpath = os.path.join(profil_dir, fname)
    with open(fpath, "r", encoding="latin-1", errors="ignore") as f:
        lines = [f.readline() for _ in range(35)]
        print(f"=== {fname} ===")
        print("".join(lines[:25]))
