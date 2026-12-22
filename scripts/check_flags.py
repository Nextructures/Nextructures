import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import gzip

bin_path = str(ws_path(r"2022.0/Environments/default/General/Shared/Profil/matdb.bin"))
with open(bin_path, "rb") as f:
    data = gzip.decompress(f.read())

stride = 181
for i in range(59):
    rec = data[12 + i * stride: 12 + (i + 1) * stride]
    raw_name = rec[5:37].split(b"\x00")[0].decode("ascii", errors="ignore")
    print(f"[{i:2d}] {raw_name:<25} bytes 0..5: {list(rec[0:5])}")
