import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import gzip
import struct

bin_path = str(ws_path(r"2022.0/Environments/default/General/Shared/Profil/profdb.bin"))
with open(bin_path, "rb") as f:
    data = gzip.decompress(f.read())

# Let's inspect the positions of names:
# Find all occurrences of b"\x04" followed by ASCII name
pos = 12
record_size = 1068
# Let's check how many 1068 records fit in 3344013:
print("3344013 / 1068 =", 3344013 / 1068)
# 3131.09 records!

# Let's check record 0, 1, 2... at 12 + i * 1068
for i in range(10):
    off = 12 + i * 1068
    rec = data[off:off + 1068]
    # find ascii strings in rec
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
    print(f"Rec {i} (off={off}): {strings[:5]}")
