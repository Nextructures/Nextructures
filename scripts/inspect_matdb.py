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

print("Length:", len(data))
header = struct.unpack_from("<III", data, 0)
print("Header:", header)

# Find all ASCII strings
found_items = []
pos = 0
while pos < len(data):
    if 32 <= data[pos] <= 126:
        start = pos
        while pos < len(data) and 32 <= data[pos] <= 126:
            pos += 1
        s = data[start:pos].decode("ascii")
        if len(s) >= 2:
            found_items.append((start, s))
    else:
        pos += 1

print(f"Total string tokens: {len(found_items)}")
with open(str(ws_path(r"OpenBIM/scripts/matdb_strings.txt")), "w", encoding="utf-8") as out:
    for start, s in found_items:
        out.write(f"{start:6d}: {s}\n")
print("Saved to scripts/matdb_strings.txt")
