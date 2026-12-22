import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import os, re

profil_dir = str(ws_path(r"2022.0/Environments/default/General/Shared/Profil"))
inp_path = os.path.join(profil_dir, "rebar_database.inp")

rebars = []
with open(inp_path, "r", encoding="latin-1", errors="ignore") as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith("/*"):
            continue
        parts = line.split()
        if len(parts) >= 10:
            try:
                code = parts[0]
                grade = parts[1]
                size = parts[2]
                usage = parts[3]
                nom_d = float(parts[4])
                act_d = float(parts[5])
                bend_r = float(parts[6])
                weight = float(parts[7])
                area = float(parts[8])
                rebars.append({
                    "code": code,
                    "grade": grade,
                    "size": size,
                    "usage": usage,
                    "nominal_diameter": nom_d,
                    "actual_diameter": act_d,
                    "min_bend_radius": bend_r,
                    "weight_per_m": weight,
                    "area_mm2": area
                })
            except ValueError:
                continue

print(f"Total rebar records parsed from rebar_database.inp: {len(rebars)}")
if rebars:
    print("Sample rebar:", rebars[0])

# Mesh
mesh_path = os.path.join(profil_dir, "mesh_database.inp")
meshes = []
with open(mesh_path, "r", encoding="latin-1", errors="ignore") as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith("/*"):
            continue
        parts = line.split()
        if len(parts) >= 12:
            try:
                grade = parts[0]
                name = parts[1].replace('"', '')
                bar_long = float(parts[2])
                pitch_long = float(parts[3].replace('"', ''))
                size_long = float(parts[4])
                bar_cross = float(parts[8])
                pitch_cross = float(parts[9].replace('"', ''))
                size_cross = float(parts[10])
                meshes.append({
                    "grade": grade,
                    "name": name,
                    "bar_long": bar_long,
                    "pitch_long": pitch_long,
                    "size_long": size_long,
                    "bar_cross": bar_cross,
                    "pitch_cross": pitch_cross,
                    "size_cross": size_cross,
                })
            except (ValueError, IndexError):
                continue

print(f"Total mesh records parsed from mesh_database.inp: {len(meshes)}")
if meshes:
    print("Sample mesh:", meshes[0])
