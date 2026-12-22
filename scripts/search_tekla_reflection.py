import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import json, re

with open(str(ws_path(r"OpenBIM/scripts/tekla_2022_full_reflection.json")), 'r', encoding='utf-8') as f:
    text = f.read()

terms = ['BoltGroup', 'BoltArray', 'BoltXYList', 'Weld', 'BoltRepresentation', 'WeldRepresentation', 'Representation']
for t in terms:
    m = re.findall(rf'\"([^\"]*{t}[^\"]*)\"', text)
    print(f'{t}: {len(m)} occurrences. First 5: {m[:5]}')
