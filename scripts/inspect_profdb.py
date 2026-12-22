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

print("profdb decompressed length:", len(data))
# First 12 bytes:
h1, h2, h3 = struct.unpack_from("<III", data, 0)
print(f"profdb header: h1={h1}, h2={h2}, h3={h3}")

# Let's search for "T25", "T30", "HEA100", "IPE200", "UB"
for name in [b"T25", b"HEA100", b"IPE200", b"HE200B", b"HE200A"]:
    pos = data.find(name)
    print(f"Found {name} at pos {pos}")
    if pos != -1:
        # inspect surrounding 120 bytes
        chunk = data[max(0, pos-20):pos+80]
        print(f"  bytes around {name}: {chunk}")
