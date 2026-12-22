with open('gui/viewport_3d.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace create_splice_connection
start_marker = '    def create_splice_connection(self, part1_obj: Dict[str, Any], part2_obj: Dict[str, Any], params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:'
end_marker = '    def create_stiffener_connection(self, member_obj: Dict[str, Any], params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:'

p1 = text.find(start_marker)
p2 = text.find(end_marker)

assert p1 != -1 and p2 != -1, f"Markers not found: p1={p1}, p2={p2}"

new_splice_func = '''    def create_splice_connection(self, part1_obj: Dict[str, Any], part2_obj: Dict[str, Any], params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Creates Tekla Macro 77 / 57 Member Splice connection:
        - Outer Flange Splice Plates PL12*250*450 (Class 4 Yellow)
        - Double Web Splice Plates PL10*200*350 (Class 4 Yellow)
        - Automatic Filler / Shim Plates if depth transition exists
        - Flange & Web Bolt Groups
        - 3D Component Symbol (Tetrahedral Cone, Macro 77, VALID green)
        """
        params = params or {}
        comp_id = f"COMP_77_{self._next_id()}"
        p1_id = part1_obj["id"]
        p2_id = part2_obj["id"]
        ass_mark = part1_obj.get("assembly_mark", f"S/{p1_id}")
        part1_obj["assembly_mark"] = ass_mark
        part1_obj["is_main_part"] = True

        p1x = float(part1_obj.get("cx", 0.0))
        p1y = float(part1_obj.get("cy", 0.0))
        p1z = float(part1_obj.get("cz", 0.0))
        p2x = float(part2_obj.get("cx", 0.0))
        p2y = float(part2_obj.get("cy", 0.0))
        p2z = float(part2_obj.get("cz", 0.0))

        p_dx = float(part1_obj.get("dx", 300.0))
        p_dy = float(part1_obj.get("dy", 300.0))
        p_dz = float(part1_obj.get("dz", 4000.0))
        s_dx = float(part2_obj.get("dx", 300.0))
        s_dy = float(part2_obj.get("dy", 300.0))
        s_dz = float(part2_obj.get("dz", 4000.0))

        jx = (p1x + p2x) / 2.0
        jy = (p1y + p2y) / 2.0
        jz = (p1z + p2z) / 2.0

        flange_th = float(params.get("flange_plate_thickness", 12.0))
        flange_w = float(params.get("flange_plate_width", max(p_dy, s_dy) * 0.85))
        flange_l = float(params.get("flange_plate_length", 450.0))
        web_th = float(params.get("web_plate_thickness", 10.0))
        web_w = float(params.get("web_plate_width", 200.0))
        web_l = float(params.get("web_plate_length", 350.0))
        material = str(params.get("material", "A36"))
        p_class = str(params.get("class", "4"))

        # 1. Outer Flange Splice Plates (Two sides)
        flange_plates = []
        for side, sign in [("TOP/FRONT", 1.0), ("BOTTOM/BACK", -1.0)]:
            fp = {
                "id": self._next_id(),
                "name": f"FLANGE SPLICE PL{int(flange_th)}x{int(flange_w)}x{int(flange_l)}",
                "type": "PLATE",
                "subtype": "OUTER_FLANGE",
                "profile": f"PL{int(flange_th)}*{int(flange_w)}*{int(flange_l)}",
                "material": material,
                "class": p_class,
                "component_id": comp_id,
                "main_part_id": p1_id,
                "secondary_part_id": p2_id,
                "assembly_mark": ass_mark,
                "flange_sign": sign,
                "cx": jx + sign * (max(p_dx, s_dx) / 2.0 + flange_th / 2.0),
                "cy": jy,
                "cz": jz,
                "dx": flange_th,
                "dy": flange_w,
                "dz": flange_l,
            }
            flange_plates.append(fp)

        # 2. Double Web Splice Plates (Both sides of web)
        web_plates = []
        for sign in (1.0, -1.0):
            wp = {
                "id": self._next_id(),
                "name": f"WEB SPLICE PL{int(web_th)}x{int(web_w)}x{int(web_l)}",
                "type": "PLATE",
                "subtype": "WEB_SPLICE",
                "profile": f"PL{int(web_th)}*{int(web_w)}*{int(web_l)}",
                "material": material,
                "class": p_class,
                "component_id": comp_id,
                "main_part_id": p1_id,
                "secondary_part_id": p2_id,
                "assembly_mark": ass_mark,
                "web_sign": sign,
                "cx": jx,
                "cy": jy + sign * (web_th / 2.0 + 5.0),
                "cz": jz,
                "dx": web_w,
                "dy": web_th,
                "dz": web_l,
            }
            web_plates.append(wp)

        # 3. Automatic Filler / Shim Plates if depth differs
        depth_diff = abs(p_dx - s_dx) / 2.0
        filler_plates = []
        if depth_diff > 1.0 or float(params.get("custom_filler_thickness", 0.0)) > 0:
            shim_th = depth_diff if depth_diff > 1.0 else float(params.get("custom_filler_thickness", 0.0))
            filler = {
                "id": self._next_id(),
                "name": f"FILLER PL{int(shim_th)}x{int(flange_w)}x{int(flange_l/2.0)}",
                "type": "PLATE",
                "subtype": "FILLER",
                "profile": f"PL{int(shim_th)}*{int(flange_w)}*{int(flange_l/2.0)}",
                "material": material,
                "class": "1",
                "component_id": comp_id,
                "main_part_id": p1_id,
                "secondary_part_id": p2_id,
                "assembly_mark": ass_mark,
                "cx": jx + (p_dx / 2.0 - shim_th / 2.0),
                "cy": jy,
                "cz": jz + flange_l / 4.0,
                "dx": shim_th,
                "dy": flange_w,
                "dz": flange_l / 2.0,
            }
            filler_plates.append(filler)

        # 4. Flange Bolt Groups
        flange_rows = int(params.get("bolt_rows_flange", 4))
        flange_pitch = float(params.get("bolt_pitch_flange", 75.0))
        flange_gauge = float(params.get("bolt_gauge_flange", 100.0))
        bolt_size = str(params.get("bolt_size", "M20"))

        flange_bolts = {
            "id": self._next_id(),
            "name": f"FLANGE SPLICE BOLTS ({flange_rows * 2}x {bolt_size})",
            "type": "BOLT_GROUP",
            "subtype": "FLANGE_BOLTS",
            "component_id": comp_id,
            "main_part_id": p1_id,
            "secondary_part_id": p2_id,
            "assembly_mark": ass_mark,
            "size": bolt_size,
            "diameter": 20.0,
            "standard": "8.8",
            "cx": jx + max(p_dx, s_dx) / 2.0,
            "cy": jy,
            "cz": jz,
            "dx": flange_gauge,
            "dy": flange_pitch,
            "dz": (flange_rows - 1) * flange_pitch,
            "positions": [(jx + max(p_dx, s_dx) / 2.0, jy + sign * flange_gauge / 2.0, jz + (r - (flange_rows-1)/2.0) * flange_pitch)
                          for r in range(flange_rows) for sign in (1.0, -1.0)],
        }

        # 5. Web Bolt Groups
        web_rows = int(params.get("bolt_rows_web", 3))
        web_cols = int(params.get("bolt_cols_web", 4))
        web_pitch = float(params.get("bolt_pitch_web", 75.0))
        web_gauge = float(params.get("bolt_gauge_web", 75.0))

        web_bolts = {
            "id": self._next_id(),
            "name": f"WEB SPLICE BOLTS ({web_rows * web_cols}x {bolt_size})",
            "type": "BOLT_GROUP",
            "subtype": "WEB_BOLTS",
            "component_id": comp_id,
            "main_part_id": p1_id,
            "secondary_part_id": p2_id,
            "assembly_mark": ass_mark,
            "size": bolt_size,
            "diameter": 20.0,
            "standard": "8.8",
            "cx": jx,
            "cy": jy,
            "cz": jz,
            "dx": (web_cols - 1) * web_gauge,
            "dy": web_th + 20.0,
            "dz": (web_rows - 1) * web_pitch,
            "positions": [(jx + (c - (web_cols-1)/2.0) * web_gauge, jy, jz + (r - (web_rows-1)/2.0) * web_pitch)
                          for r in range(web_rows) for c in range(web_cols)],
        }

        # 6. Component Symbol
        symbol_obj = {
            "id": self._next_id(),
            "name": "Column splice (77)",
            "type": "COMPONENT_SYMBOL",
            "component_id": comp_id,
            "macro": "77",
            "status": params.get("status", "VALID"),
            "cx": jx,
            "cy": jy,
            "cz": jz,
            "dx": 120.0,
            "dy": 120.0,
            "dz": 160.0,
            "primary_id": p1_id,
            "secondary_id": p2_id,
            "parameters": dict(params),
        }

        created = flange_plates + web_plates + filler_plates + [flange_bolts, web_bolts, symbol_obj]
        self.scene_objects.extend(created)

        if hasattr(self, "component_engine") and self.component_engine:
            self.component_engine.register_component(
                component_id=comp_id,
                macro_number="77",
                name="Column splice (77)",
                primary_id=p1_id,
                secondary_ids=[p2_id],
                symbol_id=symbol_obj["id"],
                child_ids=[o["id"] for o in created if o["type"] != "COMPONENT_SYMBOL"],
                parameters=params,
                status="VALID"
            )

        self.selected_object_id = symbol_obj["id"]
        self.selected_object_ids = [o["id"] for o in created]
        for o in created:
            self.object_added.emit(o)
        self.object_selected.emit(symbol_obj)
        self.update()

        return {
            "component_id": comp_id,
            "macro": "77",
            "symbol": symbol_obj,
            "flange_plates": flange_plates,
            "web_plates": web_plates,
            "filler_plates": filler_plates,
            "flange_bolts": flange_bolts,
            "web_bolts": web_bolts,
            "objects": created,
        }

    def open_splice_dialog(self, comp_obj: Optional[Dict[str, Any]] = None) -> None:
        """Opens Tekla Component 77 / 57 Splice Properties Dialog."""
        import os
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return
        from gui.dialogs.splice_dialog import SplicePropertiesDialog
        c_data = (comp_obj.get("parameters", {}) if comp_obj else {}) or comp_obj or {}
        dlg = SplicePropertiesDialog(current_data=c_data, parent=self, viewport=self)
        dlg.exec()

'''

text = text[:p1] + new_splice_func + text[p2:]

# Also add registration inside create_stiffener_connection if missing
stiff_marker = '        self.selected_object_id = symbol_obj["id"]\n        self.selected_object_ids = [o["id"] for o in created]'
stiff_p = text.find(stiff_marker, p1)
if stiff_p != -1:
    stiff_reg = '''        if hasattr(self, "component_engine") and self.component_engine:
            self.component_engine.register_component(
                component_id=comp_id,
                macro_number="1003",
                name="Stiffeners (1003)",
                primary_id=m_id,
                secondary_ids=[],
                symbol_id=symbol_obj["id"],
                child_ids=[o["id"] for o in created if o["type"] != "COMPONENT_SYMBOL"],
                parameters=params,
                status="VALID"
            )
'''
    text = text[:stiff_p] + stiff_reg + text[stiff_p:]

with open('gui/viewport_3d.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('Patched gui/viewport_3d.py successfully!')
