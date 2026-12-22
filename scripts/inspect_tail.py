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

bin_path = str(ws_path(r"2022.0/Environments/default/General/Shared/Profil/matdb.bin"))
with open(bin_path, "rb") as f:
    data = gzip.decompress(f.read())

# Let's inspect data from 10680 onwards
tail = data[10680:]
print("Tail length:", len(tail))

# Let's search for "EC3.FY_UNDER_40_MM" or "S355JR" in tail
pos = 0
entries = []
while pos < len(tail) - 30:
    # Look for material name string or property string
    # Let's see what null-terminated strings exist
    if 32 <= tail[pos] <= 126:
        start = pos
        while pos < len(tail) and 32 <= tail[pos] <= 126:
            pos += 1
        s = tail[start:pos].decode("ascii")
        if len(s) >= 2:
            entries.append((10680 + start, s))
    else:
        pos += 1

print(f"Total string tokens in tail: {len(entries)}")
for off, s in entries[:40]:
    # Look around offset for floats/doubles
    print(f"Off {off:5d}: {s}")
