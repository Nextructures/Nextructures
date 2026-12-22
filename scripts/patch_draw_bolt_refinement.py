import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
# scripts/patch_draw_bolt_refinement.py
with open(str(ws_path(r"OpenBIM/gui/viewport_3d.py")), 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Enhance _draw_bolt parameter handling
old_b_params = """        dia = float(obj.get("diameter") or obj.get("bolt_size") or 16.0)
        std = str(obj.get("bolt_standard", "ISO 4014"))
        grip = float(obj.get("grip_length", 30.0))"""

new_b_params = """        dia = float(obj.get("diameter") or obj.get("bolt_size") or obj.get("dx") or 16.0)
        std = str(obj.get("bolt_standard", "ISO 4014"))
        dz_val = float(obj.get("dz", 0.0) or 0.0)
        grip = float(obj.get("grip_length") or (dz_val - 40.0 if dz_val > 50.0 else 35.0))"""

if old_b_params not in content and old_b_params.replace("\n", "\r\n") in content:
    old_b_params = old_b_params.replace("\n", "\r\n")
    new_b_params = new_b_params.replace("\n", "\r\n")

assert old_b_params in content, "old_b_params not found"
content = content.replace(old_b_params, new_b_params, 1)
print("Applied _draw_bolt parameter enhancement")

# 2. Add cam_dot check in _draw_bolt face loop
old_face_loop = """        for face in faces:
            nx, ny, nz = face.get("normal", (0, 0, 1))
            dot = max(0.0, nx * light_x + ny * light_y + nz * light_z)"""

new_face_loop = """        for face in faces:
            nx, ny, nz = face.get("normal", (0, 0, 1))

            # Camera visibility check
            cam_dot = -nx * sin_y * cos_x - ny * cos_y * cos_x + nz * sin_x
            if cam_dot < -0.25:
                continue

            dot = max(0.0, nx * light_x + ny * light_y + nz * light_z)"""

if old_face_loop not in content and old_face_loop.replace("\n", "\r\n") in content:
    old_face_loop = old_face_loop.replace("\n", "\r\n")
    new_face_loop = new_face_loop.replace("\n", "\r\n")

assert old_face_loop in content, "old_face_loop not found"
content = content.replace(old_face_loop, new_face_loop, 1)
print("Applied _draw_bolt cam_dot culling")

with open(str(ws_path(r"OpenBIM/gui/viewport_3d.py")), 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully updated _draw_bolt!")
