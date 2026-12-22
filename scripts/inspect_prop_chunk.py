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

# Check bytes around 11609 to 11682:
# 11609: S350GD+Z (32 bytes? 11609 + 32 = 11641: EC3.FY_UNDER_40_MM)
# Let's see: 11682 - 11609 = 73 bytes!
chunk = data[11609:11682]
print("Chunk length:", len(chunk))
print("Bytes:", list(chunk))
mat_name = chunk[:32].split(b"\x00")[0].decode("ascii")
prop_name = chunk[32:64].split(b"\x00")[0].decode("ascii")
print("mat_name:", mat_name, "prop_name:", prop_name)
# Look at remaining 9 bytes (from 64 to 73):
rem = chunk[64:]
print("Remaining bytes:", list(rem))
if len(rem) >= 8:
    print("Double val:", struct.unpack("<d", rem[:8])[0])
if len(rem) >= 4:
    print("Float val:", struct.unpack("<f", rem[:4])[0])
    print("Int val:", struct.unpack("<i", rem[:4])[0])
