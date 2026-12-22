import os
import math

with open('core/connection_engine.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Prefix up to the first _regenerate_splice insertion
cut_pos = text.find('    def _regenerate_splice(')
prefix = text[:cut_pos]

haunch_idx = text.find('    def _regenerate_haunch(')
corner_idx = text.find('    def _regenerate_corner_gusset(')
after_corner = text.find('        return True\n', corner_idx) + len('        return True\n')

haunch_and_corner = text[haunch_idx:after_corner]

tail = '''
    def _regenerate_tube_gusset(
        self,
        rec: ComponentRecord,
        pri: Dict[str, Any],
        sec: Dict[str, Any],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Regenerates Tube Gusset (Macro 20) with slotted cut and end cap plate."""
        p_cx = float(pri.get("cx", 0.0))
        p_cy = float(pri.get("cy", 0.0))
        p_cz = float(pri.get("cz", 0.0))

        s_cx = float(sec.get("cx", 0.0))
        s_cy = float(sec.get("cy", 0.0))
        s_cz = float(sec.get("cz", 0.0))

        v_dx = s_cx - p_cx
        v_dy = s_cy - p_cy
        v_dz = s_cz - p_cz
        len_3d = math.hypot(v_dx, v_dy, v_dz)
        if len_3d > 1e-4:
            ux = v_dx / len_3d
            uy = v_dy / len_3d
            uz = v_dz / len_3d
        else:
            ux, uy, uz = 0.7071, 0.0, 0.7071

        jx = (p_cx + s_cx) / 2.0
        jy = (p_cy + s_cy) / 2.0
        jz = (p_cz + s_cz) / 2.0

        sym = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "COMPONENT_SYMBOL"), None)
        params = rec.parameters or (sym.get("parameters", {}) if sym else {})
        th = float(params.get("plate_thickness", 16.0))
        width = float(params.get("plate_width", 400.0))
        height = float(params.get("plate_height", 400.0))
        bolt_rows = int(params.get("bolt_rows", 3))
        bolt_pitch = float(params.get("bolt_pitch", 75.0))
        slot_depth = float(params.get("slot_depth", width * 0.5 + 20.0))
        slot_width = float(params.get("slot_width", th + 2.0))

        sec["slot_depth"] = slot_depth
        sec["slot_width"] = slot_width

        for o in scene_objects:
            if o.get("component_id") == rec.component_id:
                otype = o.get("type")
                subtype = o.get("subtype", "")
                if otype == "PLATE" and subtype == "CAP_PLATE":
                    o["cx"] = jx + ux * 80.0
                    o["cy"] = jy + uy * 80.0
                    o["cz"] = jz + uz * 80.0
                    o["dx"] = float(sec.get("dy", 150.0))
                    o["dy"] = 10.0
                    o["dz"] = float(sec.get("dz", 150.0))
                elif otype == "PLATE":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz
                    o["dx"] = width
                    o["dy"] = th
                    o["dz"] = height
                elif otype == "BOLT_GROUP":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz
                    positions = []
                    for r in range(bolt_rows):
                        dist = 100.0 + r * bolt_pitch
                        positions.append((jx + ux * dist, jy + uy * dist, jz + uz * dist))
                    o["positions"] = positions
                elif otype == "WELD":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz
                    o["length"] = width + height
                elif otype == "COMPONENT_SYMBOL":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz

        return True

    def _regenerate_chevron_gusset(
        self,
        rec: ComponentRecord,
        pri: Dict[str, Any],
        sec1: Dict[str, Any],
        sec2: Optional[Dict[str, Any]],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Regenerates Chevron / V-Bracing Gusset (Macro 60 / 20 dual brace) children."""
        p_cx = float(pri.get("cx", 0.0))
        p_cy = float(pri.get("cy", 0.0))
        p_cz = float(pri.get("cz", 0.0))
        p_dz = float(pri.get("dz", 400.0))

        jx = p_cx
        jy = p_cy
        jz = p_cz - p_dz / 2.0

        sym = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "COMPONENT_SYMBOL"), None)
        params = rec.parameters or (sym.get("parameters", {}) if sym else {})
        th = float(params.get("plate_thickness", 16.0))
        w = float(params.get("plate_width", 650.0))
        h = float(params.get("plate_height", 450.0))
        chamfer = float(params.get("chamfer_size", 60.0))

        b1_rows = int(params.get("brace1_bolt_rows", 3))
        b1_pitch = float(params.get("brace1_bolt_pitch", 75.0))
        b1_ang = math.radians(float(params.get("brace1_angle_deg", 45.0)))
        u1x = -math.cos(b1_ang)
        u1z = -math.sin(b1_ang)

        b2_rows = int(params.get("brace2_bolt_rows", 3))
        b2_pitch = float(params.get("brace2_bolt_pitch", 75.0))
        b2_ang = math.radians(float(params.get("brace2_angle_deg", 135.0)))
        u2x = -math.cos(b2_ang)
        u2z = -math.sin(b2_ang)

        for o in scene_objects:
            if o.get("component_id") == rec.component_id:
                otype = o.get("type")
                name = str(o.get("name", "")).upper()
                if otype == "PLATE":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz - h / 2.0
                    o["dx"] = w
                    o["dy"] = th
                    o["dz"] = h
                    o["chamfer_size"] = chamfer
                elif otype == "BOLT_GROUP":
                    if "BRACE 1" in name or o.get("brace_index") == 1:
                        o["cx"] = jx + u1x * 150.0
                        o["cy"] = jy
                        o["cz"] = jz + u1z * 150.0
                        positions = []
                        for r in range(b1_rows):
                            d = 80.0 + r * b1_pitch
                            positions.append((jx + u1x * d, jy, jz + u1z * d))
                        o["positions"] = positions
                    elif "BRACE 2" in name or o.get("brace_index") == 2:
                        o["cx"] = jx + u2x * 150.0
                        o["cy"] = jy
                        o["cz"] = jz + u2z * 150.0
                        positions = []
                        for r in range(b2_rows):
                            d = 80.0 + r * b2_pitch
                            positions.append((jx + u2x * d, jy, jz + u2z * d))
                        o["positions"] = positions
                    else:
                        o["cx"] = jx
                        o["cy"] = jy
                        o["cz"] = jz - h / 2.0
                elif otype == "WELD":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz
                    o["length"] = w
                elif otype == "COMPONENT_SYMBOL":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz

        return True

    def _regenerate_splice(
        self,
        rec: ComponentRecord,
        pri: Dict[str, Any],
        sec: Dict[str, Any],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Regenerates Column / Member Splice (Macro 77 / 57) children."""
        p1x = float(pri.get("cx", 0.0))
        p1y = float(pri.get("cy", 0.0))
        p1z = float(pri.get("cz", 0.0))
        p2x = float(sec.get("cx", 0.0))
        p2y = float(sec.get("cy", 0.0))
        p2z = float(sec.get("cz", 0.0))

        p_dx = float(pri.get("dx", 300.0))
        p_dy = float(pri.get("dy", 300.0))
        p_dz = float(pri.get("dz", 4000.0))
        s_dx = float(sec.get("dx", 300.0))
        s_dy = float(sec.get("dy", 300.0))
        s_dz = float(sec.get("dz", 4000.0))

        jx = (p1x + p2x) / 2.0
        jy = (p1y + p2y) / 2.0
        jz = (p1z + p2z) / 2.0

        sym = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "COMPONENT_SYMBOL"), None)
        params = rec.parameters or (sym.get("parameters", {}) if sym else {})
        flange_th = float(params.get("flange_plate_thickness", 12.0))
        flange_w = float(params.get("flange_plate_width", max(p_dy, s_dy) * 0.85))
        flange_l = float(params.get("flange_plate_length", 450.0))
        web_th = float(params.get("web_plate_thickness", 10.0))
        web_w = float(params.get("web_plate_width", 200.0))
        web_l = float(params.get("web_plate_length", 350.0))

        depth_diff = abs(p_dx - s_dx) / 2.0
        has_auto_shim = bool(params.get("auto_filler_plates", True))
        shim_th = depth_diff if (has_auto_shim and depth_diff > 1.0) else float(params.get("custom_filler_thickness", 0.0))

        flange_rows = int(params.get("bolt_rows_flange", 4))
        flange_pitch = float(params.get("bolt_pitch_flange", 75.0))
        flange_gauge = float(params.get("bolt_gauge_flange", 100.0))

        web_rows = int(params.get("bolt_rows_web", 3))
        web_cols = int(params.get("bolt_cols_web", 4))
        web_pitch = float(params.get("bolt_pitch_web", 75.0))
        web_gauge = float(params.get("bolt_gauge_web", 75.0))

        is_vertical = (p_dz > p_dx and p_dz > p_dy)

        for o in scene_objects:
            if o.get("component_id") == rec.component_id:
                otype = o.get("type")
                subtype = o.get("subtype", "")
                name = str(o.get("name", "")).upper()

                if otype == "PLATE":
                    if "FILLER" in name or subtype == "FILLER":
                        o["cx"] = jx + (p_dx / 2.0 - shim_th / 2.0)
                        o["cy"] = jy
                        o["cz"] = jz + (flange_l / 4.0 if is_vertical else 0.0)
                        o["dx"] = shim_th
                        o["dy"] = flange_w
                        o["dz"] = flange_l / 2.0
                    elif "INNER" in name or subtype == "INNER_FLANGE":
                        o["cx"] = jx - p_dx / 2.0 + flange_th
                        o["cy"] = jy
                        o["cz"] = jz
                        o["dx"] = flange_th
                        o["dy"] = flange_w * 0.4
                        o["dz"] = flange_l
                    elif "FLANGE" in name or subtype in ("OUTER_FLANGE", "FLANGE_SPLICE"):
                        side_sign = float(o.get("flange_sign", 1.0))
                        if is_vertical:
                            o["cx"] = jx + side_sign * (max(p_dx, s_dx) / 2.0 + flange_th / 2.0)
                            o["cy"] = jy
                            o["cz"] = jz
                            o["dx"] = flange_th
                            o["dy"] = flange_w
                            o["dz"] = flange_l
                        else:
                            o["cx"] = jx
                            o["cy"] = jy
                            o["cz"] = jz + side_sign * (max(p_dz, s_dz) / 2.0 + flange_th / 2.0)
                            o["dx"] = flange_l
                            o["dy"] = flange_w
                            o["dz"] = flange_th
                    elif "WEB" in name or subtype == "WEB_SPLICE":
                        side_sign = float(o.get("web_sign", 1.0))
                        if is_vertical:
                            o["cx"] = jx
                            o["cy"] = jy + side_sign * (web_th / 2.0 + 5.0)
                            o["cz"] = jz
                            o["dx"] = web_w
                            o["dy"] = web_th
                            o["dz"] = web_l
                        else:
                            o["cx"] = jx
                            o["cy"] = jy + side_sign * (web_th / 2.0 + 5.0)
                            o["cz"] = jz
                            o["dx"] = web_l
                            o["dy"] = web_th
                            o["dz"] = web_w
                elif otype == "BOLT_GROUP":
                    if "FLANGE" in name:
                        o["cx"] = jx + (max(p_dx, s_dx) / 2.0)
                        o["cy"] = jy
                        o["cz"] = jz
                        positions = []
                        z_start = jz - ((flange_rows - 1) * flange_pitch) / 2.0
                        for r in range(flange_rows):
                            bz = z_start + r * flange_pitch
                            positions.append((jx + max(p_dx, s_dx) / 2.0, jy - flange_gauge / 2.0, bz))
                            positions.append((jx + max(p_dx, s_dx) / 2.0, jy + flange_gauge / 2.0, bz))
                        o["positions"] = positions
                    elif "WEB" in name:
                        o["cx"] = jx
                        o["cy"] = jy
                        o["cz"] = jz
                        positions = []
                        z_start = jz - ((web_rows - 1) * web_pitch) / 2.0
                        x_start = jx - ((web_cols - 1) * web_gauge) / 2.0
                        for r in range(web_rows):
                            for c in range(web_cols):
                                positions.append((x_start + c * web_gauge, jy, z_start + r * web_pitch))
                        o["positions"] = positions
                    else:
                        o["cx"] = jx
                        o["cy"] = jy
                        o["cz"] = jz
                elif otype == "WELD":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz
                elif otype == "COMPONENT_SYMBOL":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz

        return True

    def _regenerate_stiffeners(
        self,
        rec: ComponentRecord,
        pri: Dict[str, Any],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Regenerates Column Web Stiffeners / Continuity Plates (Macro 1003) children."""
        p_cx = float(pri.get("cx", 0.0))
        p_cy = float(pri.get("cy", 0.0))
        p_cz = float(pri.get("cz", 0.0))
        p_dx = float(pri.get("dx", 300.0))
        p_dy = float(pri.get("dy", 300.0))
        p_dz = float(pri.get("dz", 4000.0))

        sym = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "COMPONENT_SYMBOL"), None)
        params = rec.parameters or (sym.get("parameters", {}) if sym else {})
        th = float(params.get("plate_thickness", 12.0))
        stiff_w = float(params.get("plate_width", (p_dy - 15.0) / 2.0))
        stiff_h = float(params.get("plate_height", p_dx - 30.0))
        corner_snip = float(params.get("corner_snip", 25.0))

        for o in scene_objects:
            if o.get("component_id") == rec.component_id:
                otype = o.get("type")
                subtype = o.get("subtype", "")
                if otype == "PLATE":
                    side_sign = float(o.get("side_sign", 1.0))
                    o["cx"] = p_cx
                    o["cy"] = p_cy + side_sign * (stiff_w / 2.0 + 8.0)
                    o["cz"] = p_cz
                    o["dx"] = stiff_h
                    o["dy"] = stiff_w
                    o["dz"] = th
                    o["corner_snip"] = corner_snip
                elif otype == "WELD":
                    o["cx"] = p_cx
                    o["cy"] = p_cy
                    o["cz"] = p_cz
                elif otype == "COMPONENT_SYMBOL":
                    o["cx"] = p_cx
                    o["cy"] = p_cy
                    o["cz"] = p_cz

        return True
'''

clean_content = prefix + haunch_and_corner + tail
with open('core/connection_engine.py', 'w', encoding='utf-8') as f:
    f.write(clean_content)

print('Cleaned connection_engine.py successfully!')
