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

# Let's search all occurrences in tail
# Look for known property keys:
keys = [
    b"EC3.FY_UNDER_40_MM", b"EC3.FY_40_TO_100_MM",
    b"EC3.FU_UNDER_40_MM", b"EC3.FU_40_TO_100_MM",
    b"EA95.FY", b"EC3.STEEL_GRADE"
]

results = {}
for k in keys:
    idx = 0
    while True:
        pos = data.find(k, idx)
        if pos == -1:
            break
        # Material name should precede this key at pos - 32 (or pos - 33/32/31)
        # Let's inspect bytes before pos
        before = data[pos - 32:pos]
        mat_name = before.split(b"\x00")[0].decode("ascii", errors="ignore")
        prop_name = k.decode("ascii")
        
        # After key: key length is len(k), key field is 32 bytes from pos
        val_bytes = data[pos + 32: pos + 48]
        # Try unpack double
        val = None
        for off in range(len(val_bytes) - 7):
            try:
                v = struct.unpack_from("<d", val_bytes, off)[0]
                if 1e5 <= abs(v) <= 1e11:
                    val = v
                    break
            except Exception:
                pass
        
        # Or string if EC3.STEEL_GRADE
        str_val = None
        if k == b"EC3.STEEL_GRADE":
            # look for string
            s_cand = [s for s in val_bytes.split(b"\x00") if len(s) > 0]
            if s_cand:
                str_val = s_cand[0].decode("ascii", errors="ignore")
                
        if mat_name not in results:
            results[mat_name] = {}
        if val is not None:
            results[mat_name][prop_name] = val / 1e6 # convert to MPa
        elif str_val:
            results[mat_name][prop_name] = str_val
            
        idx = pos + 1

for mat, props in sorted(results.items()):
    print(f"{mat:<20}: {props}")
