import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import os

root = str(ws_path(r"OpenBIM"))
for dp, dn, fns in os.walk(root):
    if '.git' in dp or '__pycache__' in dp:
        continue
    for fn in fns:
        if fn.endswith('.py'):
            p = os.path.join(dp, fn)
            with open(p, 'r', encoding='utf-8', errors='ignore') as f:
                c = f.read()
            for i, line in enumerate(c.splitlines()):
                if 'class' in line.lower() and '13' in line:
                    if '\"class\"' in line or "'class'" in line:
                        print(f"{p}:{i+1}: {line.strip()[:100]}")
