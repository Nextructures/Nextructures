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

num_records = struct.unpack_from("<I", data, 4)[0]
record_size = struct.unpack_from("<I", data, 8)[0]
print(f"num_records: {num_records}, record_size: {record_size}")

for idx in range(num_records):
    offset = 12 + idx * record_size
    rec = data[offset:offset + record_size]
    
    # First bytes: type / category
    # Let's inspect bytes 0..16
    type_code = struct.unpack_from("<I", rec, 0)[0]
    
    # Strings in rec
    # Usually name starts at byte 4 or 5
    raw_str = rec[5:65]
    name_end = raw_str.find(b"\x00")
    name = raw_str[:name_end].decode("ascii", errors="ignore") if name_end != -1 else raw_str.decode("ascii", errors="ignore")
    
    # Let's look for double/float values (density ~ 7850 or 2400, E ~ 210000 or 2.1e11)
    # 7850 as double: struct.pack('<d', 7850) = b'\x00\x00\x00\x00\x00\xaa\xbe@'
    # 2400 as double: struct.pack('<d', 2400) = b'\x00\x00\x00\x00\x00\xc0\xa2@'
    # 7850 as float: struct.pack('<f', 7850) = b'\x00U\xf5E'
    doubles = []
    for d_off in range(len(rec) - 8):
        val = struct.unpack_from("<d", rec, d_off)[0]
        if 10.0 <= abs(val) <= 1e12 and not (abs(val) > 1e10 and val % 1 != 0):
            doubles.append((d_off, round(val, 4)))
            
    print(f"[{idx:2d}] offset={offset} type={type_code:x} name={name:<20} doubles={doubles}")
