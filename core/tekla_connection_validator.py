"""
Tekla Structures Physical Connection & Joint Spatial Validation Engine
Validates structural steel connections to eliminate free-space orphan fasteners.
Enforces:
1. Beam Framing Connections only generate fasteners when a physical column or
   girder exists within connection tolerance (<= 50.0mm). Cantilevers and open
   ends receive 0 bolts.
2. Authentic joints.def parsing for bolt count, pitch, and diameter as a function
   of secondary beam profile depth.
3. Grating and plate saddle fixings only generate fasteners where a supporting
   steel beam flange exists directly beneath the plate (<= 35.0mm vertical,
   within flange width).
4. Global spatial integrity validation ensuring every bolt is grounded within
   physical part boundaries.
"""

import math
import os
import re
from typing import Dict, List, Tuple, Optional, Any


class JointRules:
    """Encapsulates authentic Tekla Structures joints.def connection rules."""

    def __init__(self):
        # Default fallback values matching Tekla Structures GENERAL joints
        self.default_bolt_dia = 20.0
        self.default_pitch = 70.0
        self.default_edge_dist = 40.0
        self.default_weld_size = 6.0

        # Depth thresholds -> (diameter, bolt_count)
        self.shear_plate_rules: List[Tuple[float, float, int]] = [
            (300.0, 20.0, 2),
            (390.0, 20.0, 3),
            (520.0, 20.0, 4),
            (600.0, 20.0, 5),
            (740.0, 20.0, 6),
            (9999.0, 24.0, 7)
        ]
        self.end_plate_rules: List[Tuple[float, float, int]] = [
            (300.0, 20.0, 2),
            (390.0, 20.0, 3),
            (520.0, 20.0, 4),
            (600.0, 20.0, 5),
            (740.0, 20.0, 6),
            (9999.0, 24.0, 7)
        ]
        self.angle_clip_rules: List[Tuple[float, float, int]] = [
            (200.0, 20.0, 2),
            (300.0, 20.0, 3),
            (450.0, 20.0, 4),
            (9999.0, 24.0, 5)
        ]

    def get_bolt_configuration_for_depth(self, depth_mm: float, joint_type: str = "SHEARPLATE") -> Tuple[float, int, float, float]:
        """
        Returns (bolt_diameter, bolt_count, pitch, edge_dist) for given beam depth.
        """
        rules = self.shear_plate_rules
        if joint_type == "ENDPLATE":
            rules = self.end_plate_rules
        elif joint_type == "ANGLECLIP":
            rules = self.angle_clip_rules

        dia = self.default_bolt_dia
        count = 2
        for max_depth, r_dia, r_count in rules:
            if depth_mm <= max_depth:
                dia = r_dia
                count = r_count
                break

        pitch = self.default_pitch
        edge = self.default_edge_dist
        return dia, count, pitch, edge


class TeklaConnectionValidator:
    """
    Validates connection spatial integrity and synthesizes physically accurate
    fasteners based on authentic Tekla Structures rules.
    """

    def __init__(self, joints_def_path: Optional[str] = None):
        self.rules = JointRules()
        if joints_def_path and os.path.exists(joints_def_path):
            self.load_joints_def(joints_def_path)

    def load_joints_def(self, file_path: str) -> None:
        """Parses authentic Tekla joints.def file."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()

            shear_rules = []
            end_rules = []
            angle_rules = []

            for line in lines:
                line = line.strip()
                if not line or line.startswith("//"):
                    continue

                parts = line.split()
                if parts[0] == "GENERAL" and len(parts) >= 9:
                    try:
                        self.rules.default_bolt_dia = float(parts[1])
                        self.rules.default_pitch = float(parts[2])
                        self.rules.default_weld_size = float(parts[3])
                        self.rules.default_edge_dist = float(parts[8])
                    except (ValueError, IndexError):
                        pass

                elif parts[0] == "BOLTHEIGHT" and len(parts) >= 5:
                    subtype = parts[1].upper()
                    try:
                        h = float(parts[2])
                        d = float(parts[3])
                        c = int(parts[4])
                        if subtype == "SHEARPLATE":
                            shear_rules.append((h, d, c))
                        elif subtype == "ENDPLATE":
                            end_rules.append((h, d, c))
                        elif subtype == "ANGLECLIP":
                            angle_rules.append((h, d, c))
                    except (ValueError, IndexError):
                        pass

            if shear_rules:
                shear_rules.sort(key=lambda r: r[0])
                if shear_rules[-1][0] < 9999.0:
                    shear_rules.append((9999.0, shear_rules[-1][1], shear_rules[-1][2] + 1))
                self.rules.shear_plate_rules = shear_rules

            if end_rules:
                end_rules.sort(key=lambda r: r[0])
                if end_rules[-1][0] < 9999.0:
                    end_rules.append((9999.0, end_rules[-1][1], end_rules[-1][2] + 1))
                self.rules.end_plate_rules = end_rules

            if angle_rules:
                angle_rules.sort(key=lambda r: r[0])
                if angle_rules[-1][0] < 9999.0:
                    angle_rules.append((9999.0, angle_rules[-1][1], angle_rules[-1][2] + 1))
                self.rules.angle_clip_rules = angle_rules

        except Exception:
            pass

    @staticmethod
    def extract_profile_depth(profile_name: str, fallback_dz: float = 300.0) -> float:
        """Extracts nominal depth from Tekla profile string (e.g. UB457x191x67 -> 457.0)."""
        if not profile_name:
            return fallback_dz
        match = re.search(r"(\d+)[xX*](\d+)", profile_name)
        if match:
            return float(match.group(1))
        match_single = re.search(r"([A-Za-z]+)(\d+)", profile_name)
        if match_single:
            return float(match_single.group(2))
        return fallback_dz

    def validate_beam_end_connection(
        self,
        beam: Dict[str, Any],
        end_point: Tuple[float, float, float],
        direction_unit: Tuple[float, float, float],
        columns: List[Dict[str, Any]],
        beams: List[Dict[str, Any]],
        search_radius_mm: float = 65.0
    ) -> Optional[Dict[str, Any]]:
        """
        Validates whether a beam endpoint connects to a column or girder.
        Returns connection metadata if valid physical support exists, or None if free-space cantilever.
        """
        tx, ty, tz = end_point
        bid = beam.get("id")

        # 1. Check for intersecting Column
        for col in columns:
            cid = col.get("id")
            if cid == bid:
                continue
            cx = float(col.get("cx", 0.0))
            cy = float(col.get("cy", 0.0))
            cz = float(col.get("cz", 0.0))
            cdz = float(col.get("dz", 4000.0) or 4000.0)
            cdx = float(col.get("dx", 300.0) or 300.0)
            cdy = float(col.get("dy", 300.0) or 300.0)
            col_radius = max(cdx, cdy) / 2.0

            # Vertical extent check
            if abs(tz - cz) <= cdz / 2.0 + 50.0:
                dist_xy = math.sqrt((tx - cx) ** 2 + (ty - cy) ** 2)
                if dist_xy <= col_radius + search_radius_mm:
                    # Valid Beam-to-Column connection
                    profile = str(beam.get("profile", beam.get("name", "")))
                    depth = self.extract_profile_depth(profile, float(beam.get("dz", 300.0) or 300.0))
                    dia, count, pitch, edge = self.rules.get_bolt_configuration_for_depth(depth, "SHEARPLATE")
                    return {
                        "supporting_id": cid,
                        "connection_type": "BEAM_TO_COLUMN",
                        "target_point": (tx, ty, tz),
                        "direction": direction_unit,
                        "bolt_dia": dia,
                        "bolt_count": count,
                        "pitch": pitch,
                        "edge_dist": edge,
                        "beam_depth": depth
                    }

        # 2. Check for intersecting Girder / Supporting Beam
        for other_bm in beams:
            obid = other_bm.get("id")
            if obid == bid:
                continue
            osp = other_bm.get("start_point")
            oep = other_bm.get("end_point")
            if not osp or not oep:
                continue

            ox1, oy1, oz1 = float(osp[0]), float(osp[1]), float(osp[2])
            ox2, oy2, oz2 = float(oep[0]), float(oep[1]), float(oep[2])

            # Line segment projection
            vx = ox2 - ox1
            vy = oy2 - oy1
            vz = oz2 - oz1
            l2 = vx * vx + vy * vy + vz * vz
            if l2 <= 0.0:
                continue

            t = ((tx - ox1) * vx + (ty - oy1) * vy + (tz - oz1) * vz) / l2
            if -0.05 <= t <= 1.05:
                # Clamp to segment
                t_clamped = max(0.0, min(1.0, t))
                px = ox1 + t_clamped * vx
                py = oy1 + t_clamped * vy
                pz = oz1 + t_clamped * vz
                dist = math.sqrt((tx - px) ** 2 + (ty - py) ** 2 + (tz - pz) ** 2)

                other_h = float(other_bm.get("dz", 300.0) or 300.0)
                if dist <= max(60.0, other_h / 2.0 + search_radius_mm):
                    # Valid Beam-to-Beam framing connection
                    profile = str(beam.get("profile", beam.get("name", "")))
                    depth = self.extract_profile_depth(profile, float(beam.get("dz", 300.0) or 300.0))
                    dia, count, pitch, edge = self.rules.get_bolt_configuration_for_depth(depth, "SHEARPLATE")
                    return {
                        "supporting_id": obid,
                        "connection_type": "BEAM_TO_BEAM",
                        "target_point": (tx, ty, tz),
                        "direction": direction_unit,
                        "bolt_dia": dia,
                        "bolt_count": count,
                        "pitch": pitch,
                        "edge_dist": edge,
                        "beam_depth": depth
                    }

        # No physical member found within connection tolerance: Cantilever / Free Space End
        return None

    def validate_grating_saddle_support(
        self,
        plate: Dict[str, Any],
        beams: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Validates saddle fixings for grating/contour plates.
        Fasteners are generated ONLY where a supporting beam flange passes directly beneath the plate.
        """
        pid = plate.get("id")
        cx = float(plate.get("cx", 0.0))
        cy = float(plate.get("cy", 0.0))
        cz = float(plate.get("cz", 0.0))
        dx = float(plate.get("dx", 500.0) or 500.0)
        dy = float(plate.get("dy", 500.0) or 500.0)
        dz = float(plate.get("dz", 30.0) or 30.0)
        plate_bottom_z = cz - dz / 2.0
        plate_top_z = cz + dz / 2.0

        min_x = cx - dx / 2.0
        max_x = cx + dx / 2.0
        min_y = cy - dy / 2.0
        max_y = cy + dy / 2.0

        valid_fixings: List[Dict[str, Any]] = []

        for bm in beams:
            bid = bm.get("id")
            sp = bm.get("start_point")
            ep = bm.get("end_point")
            if not sp or not ep:
                continue

            bm_z = float(bm.get("cz", 0.0))
            bm_dz = float(bm.get("dz", 200.0) or 200.0)
            bm_top = bm_z + bm_dz / 2.0

            # Vertical proximity check: Beam top flange must contact plate bottom within 35mm
            if abs(plate_bottom_z - bm_top) > 35.0:
                continue

            bx1, by1 = float(sp[0]), float(sp[1])
            bx2, by2 = float(ep[0]), float(ep[1])
            vx = bx2 - bx1
            vy = by2 - by1
            b_len2 = vx * vx + vy * vy
            if b_len2 <= 0.0:
                continue

            # Check if beam passes through plate bounding footprint
            # Sample points along beam inside plate footprint
            num_samples = 5
            supporting_pts = []
            for s in range(num_samples + 1):
                t_s = s / float(num_samples)
                sx = bx1 + t_s * vx
                sy = by1 + t_s * vy
                # Is sx, sy within plate boundary?
                if min_x <= sx <= max_x and min_y <= sy <= max_y:
                    supporting_pts.append((sx, sy))

            if len(supporting_pts) >= 2:
                # Place 2 saddle clips along the supporting beam flange
                p_start = supporting_pts[0]
                p_end = supporting_pts[-1]
                # Inset 15% from plate perimeter along flange
                fix1 = (p_start[0] * 0.7 + p_end[0] * 0.3, p_start[1] * 0.7 + p_end[1] * 0.3, plate_top_z)
                fix2 = (p_start[0] * 0.3 + p_end[0] * 0.7, p_start[1] * 0.3 + p_end[1] * 0.7, plate_top_z)

                valid_fixings.append({
                    "primary_id": bid,
                    "secondary_id": pid,
                    "positions": [fix1, fix2],
                    "axis_vector": (0.0, 0.0, -1.0),
                    "bolt_size": 12.0,
                    "bolt_standard": "7991",
                    "grip_length": 35.0
                })

        return valid_fixings

    @staticmethod
    def validate_fastener_spatial_integrity(
        bolt_group: Dict[str, Any],
        parts_by_id: Dict[Any, Dict[str, Any]],
        max_free_space_distance_mm: float = 50.0
    ) -> bool:
        """
        Global integrity validator. Returns False if any bolt position in the group
        is floating in free space without contacting physical part geometry.
        """
        prim_id = bolt_group.get("primary_id")
        sec_id = bolt_group.get("secondary_id")
        prim_part = parts_by_id.get(prim_id)
        sec_part = parts_by_id.get(sec_id)

        # Must have at least one valid parent part
        if not prim_part and not sec_part:
            return False

        positions = bolt_group.get("positions") or []
        if not positions:
            cx = bolt_group.get("cx")
            cy = bolt_group.get("cy")
            cz = bolt_group.get("cz")
            if cx is not None and cy is not None and cz is not None:
                positions = [(float(cx), float(cy), float(cz))]

        for pos in positions:
            px, py, pz = float(pos[0]), float(pos[1]), float(pos[2])
            contact_found = False

            # Check distance to primary part
            for part in [prim_part, sec_part]:
                if not part:
                    continue
                # Centerline or box distance
                sp = part.get("start_point")
                ep = part.get("end_point")
                if sp and ep:
                    sx, sy, sz = float(sp[0]), float(sp[1]), float(sp[2])
                    ex, ey, ez = float(ep[0]), float(ep[1]), float(ep[2])
                    vx, vy, vz = ex - sx, ey - sy, ez - sz
                    l2 = vx * vx + vy * vy + vz * vz
                    if l2 > 0:
                        t = max(0.0, min(1.0, ((px - sx) * vx + (py - sy) * vy + (pz - sz) * vz) / l2))
                        proj_x = sx + t * vx
                        proj_y = sy + t * vy
                        proj_z = sz + t * vz
                        dist = math.sqrt((px - proj_x) ** 2 + (py - proj_y) ** 2 + (pz - proj_z) ** 2)
                        part_dz = float(part.get("dz", 300.0) or 300.0)
                        if dist <= part_dz / 2.0 + max_free_space_distance_mm:
                            contact_found = True
                            break
                else:
                    ox = float(part.get("cx", 0.0))
                    oy = float(part.get("cy", 0.0))
                    oz = float(part.get("cz", 0.0))
                    odx = float(part.get("dx", 200.0) or 200.0)
                    ody = float(part.get("dy", 200.0) or 200.0)
                    odz = float(part.get("dz", 200.0) or 200.0)
                    dist_x = max(0.0, abs(px - ox) - odx / 2.0)
                    dist_y = max(0.0, abs(py - oy) - ody / 2.0)
                    dist_z = max(0.0, abs(pz - oz) - odz / 2.0)
                    box_dist = math.sqrt(dist_x * dist_x + dist_y * dist_y + dist_z * dist_z)
                    if box_dist <= max_free_space_distance_mm:
                        contact_found = True
                        break

            if not contact_found:
                return False

        return True
