import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import os, struct

profil_dir = str(ws_path(r"2022.0/Environments/default/General/Shared/Profil"))
with open(os.path.join(profil_dir, "assdb.db"), "rb") as f:
    data = f.read()

print("Length of assdb.db:", len(data))
# Header: 3, num_records, record_stride
h1, num_recs, stride = struct.unpack_from("<III", data, 0)
print(f"h1={h1}, num_recs={num_recs}, stride={stride}")

# Inspect strings in each record:
for i in range(num_recs):
    off = 12 + i * stride
    rec = data[off:off + stride]
    # find ascii strings
    strings = []
    p = 0
    while p < len(rec):
        if 32 <= rec[p] <= 126:
            start = p
            while p < len(rec) and 32 <= rec[p] <= 126:
                p += 1
            s = rec[start:p].decode("ascii")
            if len(s) >= 2:
                strings.append((start, s))
        else:
            p += 1
    print(f"Assembly {i}: {strings[:8]}")
