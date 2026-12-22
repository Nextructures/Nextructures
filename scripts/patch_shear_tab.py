with open('core/connection_engine.py', 'r', encoding='utf-8') as f:
    text = f.read()

start_marker = '    def _regenerate_shear_tab('
end_marker = '    def _regenerate_end_plate('

p1 = text.find(start_marker)
p2 = text.find(end_marker)
assert p1 != -1 and p2 != -1

new_shear_tab = '''    def _regenerate_shear_tab(
        self,
        rec: ComponentRecord,
        pri: Dict[str, Any],
        sec: Dict[str, Any],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Regenerates Shear Tab (Macro 146) children matching primary and secondary beam intersection."""
        p_cx = float(pri.get("cx", 0.0))
        p_cy = float(pri.get("cy", 0.0))
        s_cx = float(sec.get("cx", 0.0))
        s_cy = float(sec.get("cy", 0.0))
        s_cz = float(sec.get("cz", 0.0))
        s_dx = float(sec.get("dx", 3000.0))
        p_dx = float(pri.get("dx", 300.0))

        # Joint position along secondary beam end
        dir_x = 1.0 if s_cx >= p_cx else -1.0
        joint_x = p_cx + dir_x * (p_dx / 2.0)
        joint_y = s_cy
        joint_z = s_cz

        sym = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "COMPONENT_SYMBOL"), None)
        params = rec.parameters or (sym.get("parameters", {}) if sym else {})
        th = float(params.get("plate_thickness", 10.0))
        plate_w = float(params.get("plate_width", 100.0))
        plate_h = float(params.get("plate_height", 230.0))
        bolt_rows = int(params.get("bolt_rows", 3))
        bolt_pitch = float(params.get("bolt_pitch", 75.0))
        edge_dist = float(params.get("edge_distance", 40.0))
        hole_type = str(params.get("hole_type", "Standard Round"))
        slot_len = float(params.get("slot_length", 26.0 if "Slot" in hole_type else 0.0))

        # Copes on secondary beam
        has_top_cope = bool(params.get("has_top_cope", False))
        has_bot_cope = bool(params.get("has_bot_cope", False))
        cope_d = float(params.get("cope_depth", 45.0))
        cope_l = float(params.get("cope_length", 100.0))
        if has_top_cope or has_bot_cope:
            sec["top_cope"] = {"depth": cope_d, "length": cope_l} if has_top_cope else None
            sec["bot_cope"] = {"depth": cope_d, "length": cope_l} if has_bot_cope else None

        for o in scene_objects:
            if o.get("component_id") == rec.component_id:
                otype = o.get("type")
                if otype == "PLATE":
                    o["cx"] = joint_x + dir_x * (plate_w / 2.0)
                    o["cy"] = joint_y
                    o["cz"] = joint_z
                    o["dx"] = plate_w
                    o["dy"] = th
                    o["dz"] = plate_h
                elif otype == "BOLT_GROUP":
                    bolt_x = joint_x + dir_x * (edge_dist + 20.0)
                    o["cx"] = bolt_x
                    o["cy"] = joint_y
                    o["cz"] = joint_z
                    o["hole_type"] = hole_type
                    o["slot_length"] = slot_len
                    positions = []
                    z_start = joint_z - ((bolt_rows - 1) * bolt_pitch) / 2.0
                    for r in range(bolt_rows):
                        positions.append((bolt_x, joint_y, z_start + r * bolt_pitch))
                    o["positions"] = positions
                elif otype == "WELD":
                    o["cx"] = joint_x
                    o["cy"] = joint_y
                    o["cz"] = joint_z
                    o["start_point"] = (joint_x, joint_y, joint_z - plate_h / 2.0)
                    o["end_point"] = (joint_x, joint_y, joint_z + plate_h / 2.0)
                    o["length"] = plate_h
                elif otype == "COMPONENT_SYMBOL":
                    o["cx"] = joint_x
                    o["cy"] = joint_y
                    o["cz"] = joint_z

        return True

'''

text = text[:p1] + new_shear_tab + text[p2:]
with open('core/connection_engine.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('Updated _regenerate_shear_tab successfully!')
