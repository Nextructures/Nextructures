"""
connection_engine.py

Core Tekla Structures 2022 Parametric Connection & Component Macro Engine for OpenBIM / NexTructures.
Provides:
- ComponentRecord: Dataclass tracking component instance metadata, inputs (Primary & Secondary parts),
  child elements (Plates, Bolt Groups, Welds, Cuts), and macro parameters.
- ComponentEngine: Manages lifecycle, parametric upstream/downstream dependency tracking,
  and real-time automatic regeneration of connections when connected members are moved or modified.
- Macro implementations for:
  - 1042: Column Base Plate
  - 1004: Heavy Base Plate with Anchor Rods
  - 146: Shear Tab / Fin Plate Connection
  - 144: Bolted End Plate Shear Connection
  - 141: Clip Angle (Double Web Angles) Connection
  - 40: Beam-to-Column Haunch Connection
  - 11: Diagonal Bracing Gusset Connection

Strict zero-emoji compliance.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Tuple, Set


@dataclass
class ComponentRecord:
    """Metadata for an instantiated Tekla system component or connection macro."""
    component_id: str
    macro_number: str
    name: str
    primary_id: int
    secondary_ids: List[int] = field(default_factory=list)
    symbol_id: Optional[int] = None
    child_ids: List[int] = field(default_factory=list)
    parameters: Dict[str, Any] = field(default_factory=dict)
    status: str = "VALID"  # VALID (Green), WARNING (Yellow), ERROR (Red)


class ComponentEngine:
    """
    Manages parametric system components, maintaining upstream-downstream dependency tracking
    and executing automatic geometric regeneration when primary or secondary parts are transformed.
    """

    def __init__(self) -> None:
        self.components: Dict[str, ComponentRecord] = {}

    def register_component(
        self,
        component_id: str,
        macro_number: str,
        name: str,
        primary_id: int,
        secondary_ids: Optional[List[int]] = None,
        symbol_id: Optional[int] = None,
        child_ids: Optional[List[int]] = None,
        parameters: Optional[Dict[str, Any]] = None,
        status: str = "VALID"
    ) -> ComponentRecord:
        """Registers a component instance into the tracking registry."""
        rec = ComponentRecord(
            component_id=component_id,
            macro_number=str(macro_number),
            name=name,
            primary_id=primary_id,
            secondary_ids=list(secondary_ids or []),
            symbol_id=symbol_id,
            child_ids=list(child_ids or []),
            parameters=dict(parameters or {}),
            status=status
        )
        self.components[component_id] = rec
        return rec

    def unregister_component(self, component_id: str) -> Optional[ComponentRecord]:
        """Removes a component from the tracking registry."""
        return self.components.pop(component_id, None)

    def get_component(self, component_id: str) -> Optional[ComponentRecord]:
        """Returns component record by its unique component_id string."""
        return self.components.get(component_id)

    def find_components_for_objects(self, object_ids: List[int]) -> List[ComponentRecord]:
        """Finds all components that depend on any of the specified object IDs as primary or secondary parts."""
        id_set = set(object_ids)
        matched: List[ComponentRecord] = []
        for rec in self.components.values():
            if rec.primary_id in id_set or any(sec_id in id_set for sec_id in rec.secondary_ids):
                matched.append(rec)
        return matched

    def scan_scene_for_components(self, scene_objects: List[Dict[str, Any]]) -> None:
        """Scans scene_objects for COMPONENT_SYMBOL elements and synchronizes the registry."""
        for obj in scene_objects:
            if obj.get("type") == "COMPONENT_SYMBOL":
                comp_id = obj.get("component_id")
                if comp_id and comp_id not in self.components:
                    macro_num = str(obj.get("macro", "0"))
                    name = obj.get("name", f"Component ({macro_num})")
                    prim_id = int(obj.get("primary_id", 0))
                    sec_ids = [int(obj["secondary_id"])] if obj.get("secondary_id") else []
                    
                    # Find children with this component_id
                    child_ids = [
                        o["id"] for o in scene_objects 
                        if o.get("component_id") == comp_id and o.get("type") != "COMPONENT_SYMBOL"
                    ]
                    
                    self.register_component(
                        component_id=comp_id,
                        macro_number=macro_num,
                        name=name,
                        primary_id=prim_id,
                        secondary_ids=sec_ids,
                        symbol_id=obj.get("id"),
                        child_ids=child_ids,
                        parameters=obj.get("parameters", {}),
                        status=obj.get("status", "VALID")
                    )

    def regenerate_component(
        self,
        component_id: str,
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """
        Recalculates and updates the 3D geometries of all child elements (plates, bolts, welds, cuts)
        belonging to the given component_id to match the current geometry of primary and secondary parts.
        """
        rec = self.components.get(component_id)
        if not rec:
            return False

        obj_map = {o.get("id"): o for o in scene_objects if "id" in o}
        primary_obj = obj_map.get(rec.primary_id)
        if not primary_obj:
            return False

        secondary_objs = [obj_map.get(sid) for sid in rec.secondary_ids if sid in obj_map]

        macro = str(rec.macro_number)
        if macro in ("1042", "1004"):
            return self._regenerate_base_plate(rec, primary_obj, scene_objects)
        elif macro in ("146", "144", "141"):
            sec_obj = secondary_objs[0] if secondary_objs else None
            if not sec_obj:
                return False
            if macro == "146":
                return self._regenerate_shear_tab(rec, primary_obj, sec_obj, scene_objects)
            elif macro == "144":
                return self._regenerate_end_plate(rec, primary_obj, sec_obj, scene_objects)
            elif macro == "141":
                return self._regenerate_clip_angle(rec, primary_obj, sec_obj, scene_objects)
        elif macro == "40":
            sec_obj = secondary_objs[0] if secondary_objs else None
            if not sec_obj:
                return False
            return self._regenerate_haunch(rec, primary_obj, sec_obj, scene_objects)
        elif macro == "11":
            sec_obj = secondary_objs[0] if secondary_objs else None
            if not sec_obj:
                return False
            return self._regenerate_corner_gusset(rec, primary_obj, sec_obj, scene_objects)
        elif macro == "20":
            if len(secondary_objs) >= 2:
                return self._regenerate_chevron_gusset(rec, primary_obj, secondary_objs[0], secondary_objs[1], scene_objects)
            sec_obj = secondary_objs[0] if secondary_objs else None
            if not sec_obj:
                return False
            return self._regenerate_tube_gusset(rec, primary_obj, sec_obj, scene_objects)
        elif macro == "60":
            sec1 = secondary_objs[0] if secondary_objs else None
            sec2 = secondary_objs[1] if len(secondary_objs) > 1 else None
            if not sec1:
                return False
            return self._regenerate_chevron_gusset(rec, primary_obj, sec1, sec2, scene_objects)
        elif macro in ("77", "57"):
            sec_obj = secondary_objs[0] if secondary_objs else None
            if not sec_obj:
                return False
            return self._regenerate_splice(rec, primary_obj, sec_obj, scene_objects)
        elif macro == "1003":
            return self._regenerate_stiffeners(rec, primary_obj, scene_objects)

        return False

    def regenerate_all_for_objects(
        self,
        modified_obj_ids: List[int],
        scene_objects: List[Dict[str, Any]]
    ) -> int:
        """
        Regenerates all connection macros dependent on the specified modified object IDs.
        Returns the count of successfully regenerated components.
        """
        self.scan_scene_for_components(scene_objects)
        affected = self.find_components_for_objects(modified_obj_ids)
        count = 0
        for comp in affected:
            if self.regenerate_component(comp.component_id, scene_objects):
                count += 1
        return count

    # -------------------------------------------------------------
    # Macro Regeneration Handlers
    # -------------------------------------------------------------

    def _regenerate_base_plate(
        self,
        rec: ComponentRecord,
        col: Dict[str, Any],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Regenerates Base Plate (Macro 1042 / 1004) children based on column base coordinates."""
        cx = float(col.get("cx", 0.0))
        cy = float(col.get("cy", 0.0))
        cz = float(col.get("cz", 0.0))
        dz = float(col.get("dz", 4000.0))
        col_dx = float(col.get("dx", 300.0))
        col_dy = float(col.get("dy", 300.0))

        base_z = cz - dz / 2.0

        plate = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "PLATE" and o.get("subtype") != "STIFFENER" and not o.get("shear_lug_depth")), None)
        t_plate = float(plate.get("dz", 25.0)) if plate else 25.0
        plate_w = float(plate.get("dx", max(450.0, col_dx + 120.0))) if plate else max(450.0, col_dx + 120.0)
        plate_l = float(plate.get("dy", max(450.0, col_dy + 120.0))) if plate else max(450.0, col_dy + 120.0)

        grout_obj = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "GROUT"), None)
        t_grout = float(grout_obj.get("dz", 50.0)) if grout_obj else 0.0

        bolt_group = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "BOLT_GROUP"), None)
        is_anchor_rod = bool(bolt_group and bolt_group.get("subtype") == "ANCHOR_ROD")
        anchor_embed = float(bolt_group.get("embedment_length", 600.0)) if bolt_group else 600.0

        gauge = float(bolt_group.get("gauge", plate_w - 140.0)) if bolt_group and "gauge" in bolt_group else (plate_w - 140.0)
        pitch = float(bolt_group.get("pitch", plate_l - 140.0)) if bolt_group and "pitch" in bolt_group else (plate_l - 140.0)

        for o in scene_objects:
            if o.get("component_id") == rec.component_id:
                otype = o.get("type")
                subtype = o.get("subtype", "")
                if otype == "PLATE" and subtype == "STIFFENER":
                    stiff_h = float(o.get("stiffener_height", 200.0))
                    s_sign = float(o.get("stiffener_offset_sign", 1.0))
                    o["cx"] = cx + s_sign * (col_dx / 4.0)
                    o["cy"] = cy
                    o["cz"] = base_z + stiff_h / 2.0
                elif otype == "PLATE" and (subtype == "SHEAR_LUG" or "shear_lug_depth" in o):
                    lug_depth = float(o.get("shear_lug_depth", 100.0))
                    o["cx"] = cx
                    o["cy"] = cy
                    o["cz"] = base_z - t_plate - t_grout - lug_depth / 2.0
                elif otype == "PLATE":
                    th = float(o.get("dz", t_plate))
                    o["cx"] = cx
                    o["cy"] = cy
                    o["cz"] = base_z - th / 2.0
                    o["dx"] = plate_w
                    o["dy"] = plate_l
                elif otype == "GROUT":
                    g_th = float(o.get("dz", t_grout))
                    o["cx"] = cx
                    o["cy"] = cy
                    o["cz"] = base_z - t_plate - g_th / 2.0
                    o["dx"] = plate_w + 60.0
                    o["dy"] = plate_l + 60.0
                elif otype == "BOLT_GROUP":
                    if is_anchor_rod:
                        rod_z = base_z - t_plate - t_grout - anchor_embed / 2.0
                        o["cx"] = cx
                        o["cy"] = cy
                        o["cz"] = rod_z
                        rows = int(o.get("rows", 2))
                        cols = int(o.get("cols", 2))
                        orig_x = cx - ((cols - 1) * gauge) / 2.0
                        orig_y = cy - ((rows - 1) * pitch) / 2.0
                        o["origin"] = (orig_x, orig_y, rod_z)
                        positions = []
                        for r in range(rows):
                            for c in range(cols):
                                positions.append((orig_x + c * gauge, orig_y + r * pitch, base_z - t_plate))
                        o["positions"] = positions
                    else:
                        o["origin"] = (cx - gauge / 2.0, cy - pitch / 2.0, base_z - t_plate / 2.0)
                        o["cx"] = cx
                        o["cy"] = cy
                        o["cz"] = base_z - t_plate / 2.0
                        o["dist_x"] = f"{gauge:.0f}"
                        o["dist_y"] = f"{pitch:.0f}"
                        o["relative_positions"] = [(0.0, 0.0), (gauge, 0.0), (0.0, pitch), (gauge, pitch)]
                        o["positions"] = [
                            (cx - gauge / 2.0, cy - pitch / 2.0, base_z),
                            (cx + gauge / 2.0, cy - pitch / 2.0, base_z),
                            (cx - gauge / 2.0, cy + pitch / 2.0, base_z),
                            (cx + gauge / 2.0, cy + pitch / 2.0, base_z),
                        ]
                elif otype == "WELD":
                    o["cx"] = cx
                    o["cy"] = cy
                    o["cz"] = base_z
                    o["length"] = 2.0 * (col_dx + col_dy)
                elif otype == "COMPONENT_SYMBOL":
                    o["cx"] = cx
                    o["cy"] = cy
                    o["cz"] = base_z

        return True

    def _regenerate_shear_tab(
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

    def _regenerate_end_plate(
        self,
        rec: ComponentRecord,
        pri: Dict[str, Any],
        sec: Dict[str, Any],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Regenerates Bolted End Plate (Macro 144 / 185) children at secondary beam end face."""
        p_cx = float(pri.get("cx", 0.0))
        p_cy = float(pri.get("cy", 0.0))
        p_cz = float(pri.get("cz", 0.0))
        p_dx = float(pri.get("dx", 300.0))
        p_dy = float(pri.get("dy", 300.0))

        s_cx = float(sec.get("cx", 0.0))
        s_cy = float(sec.get("cy", 0.0))
        s_cz = float(sec.get("cz", 0.0))
        s_dx = float(sec.get("dx", 3000.0))
        s_dz = float(sec.get("dz", 400.0))

        # Check framing direction: along X or along Y
        dx_diff = s_cx - p_cx
        dy_diff = s_cy - p_cy
        is_along_x = abs(dx_diff) >= abs(dy_diff)

        if is_along_x:
            dir_x = 1.0 if dx_diff >= 0 else -1.0
            face_x = p_cx + dir_x * (p_dx / 2.0)
            face_y = s_cy
            face_z = s_cz
        else:
            dir_y = 1.0 if dy_diff >= 0 else -1.0
            face_x = s_cx
            face_y = p_cy + dir_y * (p_dy / 2.0)
            face_z = s_cz

        plate = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "PLATE"), None)
        bolt_group = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "BOLT_GROUP"), None)

        rows = int(bolt_group.get("rows", 4)) if bolt_group else 4
        cols = int(bolt_group.get("cols", 2)) if bolt_group else 2
        pitch = float(bolt_group.get("pitch", 75.0)) if bolt_group else 75.0
        gauge = float(bolt_group.get("gauge", 100.0)) if bolt_group else 100.0
        th = float(plate.get("dy" if is_along_x else "dx", 20.0)) if plate else 20.0

        for o in scene_objects:
            if o.get("component_id") == rec.component_id:
                otype = o.get("type")
                if otype == "PLATE":
                    if is_along_x:
                        o["cx"] = face_x + dir_x * (th / 2.0)
                        o["cy"] = face_y
                        o["cz"] = face_z
                    else:
                        o["cx"] = face_x
                        o["cy"] = face_y + dir_y * (th / 2.0)
                        o["cz"] = face_z
                elif otype == "BOLT_GROUP":
                    o["cx"] = face_x
                    o["cy"] = face_y
                    o["cz"] = face_z
                    positions = []
                    z_start = face_z - ((rows - 1) * pitch) / 2.0
                    for r in range(rows):
                        bz = z_start + r * pitch
                        if is_along_x:
                            y_start = face_y - ((cols - 1) * gauge) / 2.0
                            for c in range(cols):
                                positions.append((face_x, y_start + c * gauge, bz))
                        else:
                            x_start = face_x - ((cols - 1) * gauge) / 2.0
                            for c in range(cols):
                                positions.append((x_start + c * gauge, face_y, bz))
                    o["positions"] = positions
                elif otype == "WELD":
                    o["cx"] = face_x
                    o["cy"] = face_y
                    o["cz"] = face_z
                elif otype == "COMPONENT_SYMBOL":
                    o["cx"] = face_x
                    o["cy"] = face_y
                    o["cz"] = face_z

        return True

    def _regenerate_clip_angle(
        self,
        rec: ComponentRecord,
        pri: Dict[str, Any],
        sec: Dict[str, Any],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Regenerates Clip Angle (Macro 141) children."""
        p_cx = float(pri.get("cx", 0.0))
        p_cy = float(pri.get("cy", 0.0))
        p_cz = float(pri.get("cz", 0.0))
        p_dx = float(pri.get("dx", 300.0))
        p_dy = float(pri.get("dy", 300.0))

        s_cx = float(sec.get("cx", 0.0))
        s_cy = float(sec.get("cy", 0.0))
        s_cz = float(sec.get("cz", 0.0))

        dx_diff = s_cx - p_cx
        dy_diff = s_cy - p_cy
        is_along_x = abs(dx_diff) >= abs(dy_diff)

        if is_along_x:
            dir_x = 1.0 if dx_diff >= 0 else -1.0
            face_x = p_cx + dir_x * (p_dx / 2.0)
            face_y = s_cy
            face_z = s_cz
            jx = face_x + dir_x * 50.0
            jy = s_cy
            jz = s_cz
        else:
            dir_y = 1.0 if dy_diff >= 0 else -1.0
            face_x = s_cx
            face_y = p_cy + dir_y * (p_dy / 2.0)
            face_z = s_cz
            jx = s_cx
            jy = face_y + dir_y * 50.0
            jz = s_cz

        angle_idx = 0
        for o in scene_objects:
            if o.get("component_id") == rec.component_id:
                otype = o.get("type")
                if otype == "PLATE":
                    y_offset = (15.0 if angle_idx == 0 else -15.0) if is_along_x else 0.0
                    x_offset = (15.0 if angle_idx == 0 else -15.0) if not is_along_x else 0.0
                    o["cx"] = jx + x_offset
                    o["cy"] = jy + y_offset
                    o["cz"] = jz
                    angle_idx += 1
                elif otype == "BOLT_GROUP":
                    name = str(o.get("name", "")).upper()
                    num_rows = int(o.get("rows", 3))
                    pitch = float(o.get("pitch", 75.0))
                    z_start = jz - ((num_rows - 1) * pitch) / 2.0
                    if "WEB" in name:
                        o["cx"] = jx
                        o["cy"] = jy
                        o["cz"] = jz
                        o["origin"] = (jx, jy, z_start)
                        o["positions"] = [(jx, jy, z_start + r * pitch) for r in range(num_rows)]
                    else:  # SUPPORT BOLTS
                        gauge = float(o.get("gauge", 100.0))
                        o["cx"] = face_x
                        o["cy"] = face_y
                        o["cz"] = jz
                        o["origin"] = (face_x, face_y, z_start)
                        positions = []
                        for r in range(num_rows):
                            bz = z_start + r * pitch
                            if is_along_x:
                                positions.append((face_x, face_y - gauge / 2.0, bz))
                                positions.append((face_x, face_y + gauge / 2.0, bz))
                            else:
                                positions.append((face_x - gauge / 2.0, face_y, bz))
                                positions.append((face_x + gauge / 2.0, face_y, bz))
                        o["positions"] = positions
                elif otype == "WELD":
                    o["cx"] = face_x
                    o["cy"] = face_y
                    o["cz"] = jz
                elif otype == "COMPONENT_SYMBOL":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz

        return True

    def _regenerate_haunch(
        self,
        rec: ComponentRecord,
        pri: Dict[str, Any],
        sec: Dict[str, Any],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Regenerates Haunch / Moment (Macro 40 / 106) children."""
        p_cx = float(pri.get("cx", 0.0))
        p_cy = float(pri.get("cy", 0.0))
        p_cz = float(pri.get("cz", 0.0))
        p_dx = float(pri.get("dx", 300.0))
        p_dy = float(pri.get("dy", 300.0))

        s_cx = float(sec.get("cx", 0.0))
        s_cy = float(sec.get("cy", 0.0))
        s_cz = float(sec.get("cz", 0.0))
        beam_depth = float(sec.get("dz", 400.0))

        dx_diff = s_cx - p_cx
        dy_diff = s_cy - p_cy
        is_along_x = abs(dx_diff) >= abs(dy_diff)

        if is_along_x:
            dir_x = 1.0 if dx_diff >= 0 else -1.0
            face_x = p_cx + dir_x * (p_dx / 2.0)
            face_y = s_cy
            face_z = s_cz
        else:
            dir_y = 1.0 if dy_diff >= 0 else -1.0
            face_x = s_cx
            face_y = p_cy + dir_y * (p_dy / 2.0)
            face_z = s_cz

        sym = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "COMPONENT_SYMBOL"), None)
        h_len = float(sym.get("haunch_length", 1200.0)) if sym else 1200.0
        h_dep = float(sym.get("haunch_depth", 350.0)) if sym else 350.0
        bolt_rows = int(sym.get("bolt_rows", 4)) if sym else 4
        bolt_pitch = float(sym.get("bolt_pitch", 90.0)) if sym else 90.0
        bolt_gauge = float(sym.get("bolt_gauge", 120.0)) if sym else 120.0

        for o in scene_objects:
            if o.get("component_id") == rec.component_id:
                otype = o.get("type")
                name = str(o.get("name", "")).upper()
                if otype == "PLATE":
                    if "CONTINUITY" in name or o.get("subtype") == "STIFFENER":
                        o["cx"] = p_cx
                        o["cy"] = p_cy
                    elif "FLANGE" in name or "WEB" in name:
                        offset_x = (dir_x * h_len / 2.0) if is_along_x else 0.0
                        offset_y = (dir_y * h_len / 2.0) if not is_along_x else 0.0
                        o["cx"] = face_x + offset_x
                        o["cy"] = face_y + offset_y
                        o["cz"] = face_z - (beam_depth / 2.0 + h_dep / 2.0)
                    else:  # Endplate
                        o["cx"] = face_x
                        o["cy"] = face_y
                        o["cz"] = face_z
                elif otype == "BOLT_GROUP":
                    o["cx"] = face_x
                    o["cy"] = face_y
                    o["cz"] = face_z
                    positions = []
                    z_start = face_z - ((bolt_rows - 1) * bolt_pitch) / 2.0
                    for r in range(bolt_rows):
                        bz = z_start + r * bolt_pitch
                        if is_along_x:
                            positions.append((face_x, face_y - bolt_gauge / 2.0, bz))
                            positions.append((face_x, face_y + bolt_gauge / 2.0, bz))
                        else:
                            positions.append((face_x - bolt_gauge / 2.0, face_y, bz))
                            positions.append((face_x + bolt_gauge / 2.0, face_y, bz))
                    o["positions"] = positions
                elif otype == "WELD":
                    o["cx"] = face_x
                    o["cy"] = face_y
                    o["cz"] = face_z
                elif otype == "COMPONENT_SYMBOL":
                    o["cx"] = face_x
                    o["cy"] = face_y
                    o["cz"] = face_z

        return True

    def _regenerate_gusset(
        self,
        rec: ComponentRecord,
        pri: Dict[str, Any],
        sec: Dict[str, Any],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Alias for _regenerate_corner_gusset (Macro 11)."""
        return self._regenerate_corner_gusset(rec, pri, sec, scene_objects)

    def _regenerate_corner_gusset(
        self,
        rec: ComponentRecord,
        pri: Dict[str, Any],
        sec: Dict[str, Any],
        scene_objects: List[Dict[str, Any]]
    ) -> bool:
        """Regenerates Diagonal / Corner Gusset Plate (Macro 11) children."""
        p_cx = float(pri.get("cx", 0.0))
        p_cy = float(pri.get("cy", 0.0))
        p_cz = float(pri.get("cz", 0.0))

        s_cx = float(sec.get("cx", 0.0))
        s_cy = float(sec.get("cy", 0.0))
        s_cz = float(sec.get("cz", 0.0))

        # Vector along diagonal brace
        v_dx = s_cx - p_cx
        v_dy = s_cy - p_cy
        v_dz = s_cz - p_cz
        length_3d = math.hypot(v_dx, v_dy, v_dz)
        if length_3d > 1e-4:
            ux = v_dx / length_3d
            uy = v_dy / length_3d
            uz = v_dz / length_3d
        else:
            ux, uy, uz = 0.7071, 0.0, 0.7071

        # Node position between primary and brace
        jx = (p_cx + s_cx) / 2.0
        jy = (p_cy + s_cy) / 2.0
        jz = (p_cz + s_cz) / 2.0

        sym = next((o for o in scene_objects if o.get("component_id") == rec.component_id and o.get("type") == "COMPONENT_SYMBOL"), None)
        params = rec.parameters or (sym.get("parameters", {}) if sym else {})
        th = float(params.get("plate_thickness", 16.0))
        width = float(params.get("plate_width", 350.0))
        height = float(params.get("plate_height", 350.0))
        chamfer = float(params.get("chamfer_size", 50.0))
        bolt_rows = int(params.get("bolt_rows", 3))
        bolt_pitch = float(params.get("bolt_pitch", 75.0))
        edge_dist = float(params.get("edge_distance", 40.0))
        weld_beam = float(params.get("weld_size_beam", 8.0))
        weld_col = float(params.get("weld_size_column", 8.0))
        weld_sz = max(weld_beam, weld_col)

        for o in scene_objects:
            if o.get("component_id") == rec.component_id:
                otype = o.get("type")
                if otype == "PLATE":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz
                    o["dx"] = width
                    o["dy"] = th
                    o["dz"] = height
                    o["chamfer_size"] = chamfer
                elif otype == "BOLT_GROUP":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz
                    positions = []
                    z_start = jz - ((bolt_rows - 1) * bolt_pitch) / 2.0
                    for r in range(bolt_rows):
                        dist = edge_dist + r * bolt_pitch
                        bx = jx + ux * (dist - ((bolt_rows - 1) * bolt_pitch) / 2.0)
                        by = jy + uy * (dist - ((bolt_rows - 1) * bolt_pitch) / 2.0)
                        bz = z_start + r * bolt_pitch
                        positions.append((bx, by, bz))
                    o["positions"] = positions
                    o["relative_positions"] = [(0.0, r * bolt_pitch) for r in range(bolt_rows)]
                elif otype == "WELD":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz
                    o["size"] = weld_sz
                    o["length"] = width + height
                elif otype == "COMPONENT_SYMBOL":
                    o["cx"] = jx
                    o["cy"] = jy
                    o["cz"] = jz

        return True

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
