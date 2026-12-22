import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
from export.ifc_step_parser import FastIFCStepParser
p = FastIFCStepParser()
r = p.parse_file(str(ws_path(r"ModelsFromEngineers/P065703-17-7-2026/IFC/P065703.ifc")))
print(f'Grid axes: {len(r.get("grid_system", []))}')
for g in r.get("grid_system", [])[:10]:
    print(f'  {g["label"]:>5} ({g["start"][0]:.0f},{g["start"][1]:.0f}) -> ({g["end"][0]:.0f},{g["end"][1]:.0f})')
