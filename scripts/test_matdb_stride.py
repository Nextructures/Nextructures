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

num_records = 59
stride = 181
materials = []

for i in range(num_records):
    rec_offset = 12 + i * stride
    rec = data[rec_offset:rec_offset + stride]
    
    # Category / Type byte
    # byte 0..4: integer or flags
    flag1, flag2 = rec[0], rec[1]
    
    # Primary Name at offset 5
    raw_name = rec[5:37].split(b"\x00")[0].decode("ascii", errors="ignore")
    
    # Aliases
    aliases = []
    for a_offset in [37, 69, 101]:
        a_str = rec[a_offset:a_offset + 32].split(b"\x00")[0].decode("ascii", errors="ignore")
        if a_str:
            aliases.append(a_str)
            
    # Floats/Doubles at the end of the record (last 48 bytes)
    # Let's inspect the double values at offsets 133, 141, 149, 157, 165, 173
    d1 = struct.unpack_from("<d", rec, 133)[0] # Density or profile weight
    d2 = struct.unpack_from("<d", rec, 141)[0] # Density
    d3 = struct.unpack_from("<d", rec, 149)[0] # Modulus of elasticity (E)
    d4 = struct.unpack_from("<d", rec, 157)[0] # Thermal expansion
    d5 = struct.unpack_from("<d", rec, 165)[0] # Poisson's ratio
    
    materials.append({
        "name": raw_name,
        "aliases": aliases,
        "density": d2,
        "elastic_modulus": d3,
        "thermal_expansion": d4,
        "poisson_ratio": d5
    })
    print(f"[{i:2d}] {raw_name:<25} aliases={str(aliases):<30} rho={d2:<8.1f} E={d3:<12.1e} nu={d5:.2f}")
