import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
# scripts/patch_viewport_zoom.py
import re

with open(str(ws_path(r"OpenBIM/gui/viewport_3d.py")), 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update set_view_preset FIT zoom max
p1_old = "self.zoom_factor = max(0.05, min(min(zoom_x, zoom_y), 5.0))"
p1_new = "self.zoom_factor = max(0.01, min(min(zoom_x, zoom_y), 50.0))"
assert p1_old in content, "Pattern 1 not found"
content = content.replace(p1_old, p1_new, 1)
print("Applied Pattern 1 (set_view_preset FIT max zoom)")

# 2. Update wheelEvent zoom limits
p2_old = "new_zoom = max(0.05, min(old_zoom * factor, 10.0))"
p2_new = "new_zoom = max(0.01, min(old_zoom * factor, 1000.0))"
assert p2_old in content, "Pattern 2 not found"
content = content.replace(p2_old, p2_new, 1)
print("Applied Pattern 2 (wheelEvent zoom limit up to 1000.0)")

# 3. Update zoom_to_selected zoom limits
p3_old = "self.zoom_factor = max(0.1, min(10.0, target_zoom))"
p3_new = "self.zoom_factor = max(0.01, min(1000.0, target_zoom))"
assert p3_old in content, "Pattern 3 not found"
content = content.replace(p3_old, p3_new, 1)
print("Applied Pattern 3 (zoom_to_selected zoom limit up to 1000.0)")

# 4. Update load_imported_objects centering loop for BOLT_GROUP and WELD
p4_target = """                        if obj.get("faces_3d"):
                            obj["faces_3d"] = [
                                [(vx - mid_x, vy - mid_y, vz - shift_z) for (vx, vy, vz) in loop]
                                for loop in obj["faces_3d"]
                            ]"""
p4_replacement = """                        if obj.get("faces_3d"):
                            obj["faces_3d"] = [
                                [(vx - mid_x, vy - mid_y, vz - shift_z) for (vx, vy, vz) in loop]
                                for loop in obj["faces_3d"]
                            ]
                        # Phase 263: Fastener & Weld Coordinate Offset Coherence
                        if obj.get("positions"):
                            obj["positions"] = [
                                (float(p[0]) - mid_x, float(p[1]) - mid_y, float(p[2]) - shift_z)
                                for p in obj["positions"] if isinstance(p, (list, tuple)) and len(p) >= 3
                            ]
                        if obj.get("first_pos") and isinstance(obj["first_pos"], (list, tuple)) and len(obj["first_pos"]) >= 3:
                            fp = obj["first_pos"]
                            obj["first_pos"] = (fp[0] - mid_x, fp[1] - mid_y, fp[2] - shift_z)
                        if obj.get("second_pos") and isinstance(obj["second_pos"], (list, tuple)) and len(obj["second_pos"]) >= 3:
                            sp2 = obj["second_pos"]
                            obj["second_pos"] = (sp2[0] - mid_x, sp2[1] - mid_y, sp2[2] - shift_z)
                        if obj.get("origin") and isinstance(obj["origin"], (list, tuple)) and len(obj["origin"]) >= 3:
                            og = obj["origin"]
                            obj["origin"] = (og[0] - mid_x, og[1] - mid_y, og[2] - shift_z)
                        if obj.get("start_pos") and obj.get("end_pos"):
                            sp_w = obj["start_pos"]
                            ep_w = obj["end_pos"]
                            obj["start_pos"] = (sp_w[0] - mid_x, sp_w[1] - mid_y, sp_w[2] - shift_z)
                            obj["end_pos"] = (ep_w[0] - mid_x, ep_w[1] - mid_y, ep_w[2] - shift_z)"""

# Account for CRLF
if p4_target not in content and p4_target.replace("\n", "\r\n") in content:
    p4_target = p4_target.replace("\n", "\r\n")
    p4_replacement = p4_replacement.replace("\n", "\r\n")

assert p4_target in content, "Pattern 4 not found"
content = content.replace(p4_target, p4_replacement, 1)
print("Applied Pattern 4 (load_imported_objects fastener & weld offset coherence)")

# 5. Pass base_scale to evaluate_element_lod in _draw_bolt_group
p5_target = """        lod_metrics = ViewportLODEngine.evaluate_element_lod(
            obj, self.camera_rot_x, self.camera_rot_y, zoom,
            self.camera_pan_x, self.camera_pan_y, self.width(), self.height(),
            is_ortho=self.is_ortho
        )"""
p5_replacement = """        scale_base = getattr(self, "_cached_base_scale", 0.025 if len(self.scene_objects) > 300 else 0.045)
        lod_metrics = ViewportLODEngine.evaluate_element_lod(
            obj, self.camera_rot_x, self.camera_rot_y, zoom,
            self.camera_pan_x, self.camera_pan_y, self.width(), self.height(),
            is_ortho=self.is_ortho,
            base_scale=scale_base
        )"""
if p5_target not in content and p5_target.replace("\n", "\r\n") in content:
    p5_target = p5_target.replace("\n", "\r\n")
    p5_replacement = p5_replacement.replace("\n", "\r\n")

assert p5_target in content, "Pattern 5 not found"
content = content.replace(p5_target, p5_replacement, 1)
print("Applied Pattern 5 (_draw_bolt_group base_scale alignment)")

# 6. Pass base_scale to evaluate_element_lod in _draw_weld
p6_target = """        weld_lod = ViewportLODEngine.evaluate_element_lod(
            obj, self.camera_rot_x, self.camera_rot_y, zoom,
            self.camera_pan_x, self.camera_pan_y, self.width(), self.height(),
            is_ortho=self.is_ortho
        )"""
p6_replacement = """        scale_base = getattr(self, "_cached_base_scale", 0.025 if len(self.scene_objects) > 300 else 0.045)
        weld_lod = ViewportLODEngine.evaluate_element_lod(
            obj, self.camera_rot_x, self.camera_rot_y, zoom,
            self.camera_pan_x, self.camera_pan_y, self.width(), self.height(),
            is_ortho=self.is_ortho,
            base_scale=scale_base
        )"""
if p6_target not in content and p6_target.replace("\n", "\r\n") in content:
    p6_target = p6_target.replace("\n", "\r\n")
    p6_replacement = p6_replacement.replace("\n", "\r\n")

assert p6_target in content, "Pattern 6 not found"
content = content.replace(p6_target, p6_replacement, 1)
print("Applied Pattern 6 (_draw_weld base_scale alignment)")

# Write updated content
with open(str(ws_path(r"OpenBIM/gui/viewport_3d.py")), 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully patched viewport_3d.py!")
