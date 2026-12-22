"""
drawing_placing_engine.py

Tekla Structures 2022 Drawing Placement, Snapping, & Dimensioning Engine.
Implements official Tekla Structures 2022 placement and dimensioning architecture:
- Tekla.Structures.Drawing.PlacingBase
- Tekla.Structures.Drawing.LeaderLinePlacing
- Tekla.Structures.Drawing.PointPlacing
- Tekla.Structures.Drawing.AlongLinePlacing
- Tekla.Structures.Drawing.BaseLinePlacing
- Tekla.Structures.Drawing.StraightDimensionSet
- Tekla.Structures.Drawing.AngleDimension
- Tekla.Structures.Drawing.RadiusDimension
- Tekla.Structures.Drawing.LevelMark

Strict Zero-Emoji Policy Enforced.
"""

import math
from typing import Optional, Dict, Any, List, Tuple
from enum import Enum


class PlacingType(Enum):
    """Drawing element placement strategy."""
    POINT = "Point"
    LEADER_LINE = "LeaderLine"
    ALONG_LINE = "AlongLine"
    BASE_LINE = "BaseLine"
    INSIDE_PART = "InsidePart"


class PlacingQuarter(Enum):
    """Quarter quadrant preference for mark placement."""
    NORTH_EAST = 0
    NORTH_WEST = 1
    SOUTH_EAST = 2
    SOUTH_WEST = 3


class SnapMode(Enum):
    """CAD object snap modes in drawing space."""
    END_POINT = "EndPoint"
    MID_POINT = "MidPoint"
    CENTER = "Center"
    INTERSECTION = "Intersection"
    PERPENDICULAR = "Perpendicular"
    NEAREST = "Nearest"


class DrawingPlacingEngine:
    """
    Engine for interactive 2D CAD snapping, associative placement,
    and dimension line construction on drawing sheets.
    """

    @staticmethod
    def distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
        return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

    @staticmethod
    def find_snap_point(
        cursor_pt: Tuple[float, float],
        geometries: List[Dict[str, Any]],
        snap_radius: float = 10.0,
        enabled_modes: Optional[List[SnapMode]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Evaluates active CAD geometry (polygons, lines, circles) and finds
        the closest snap candidate within snap_radius mm.
        """
        modes = enabled_modes or [
            SnapMode.END_POINT, SnapMode.MID_POINT, SnapMode.CENTER,
            SnapMode.INTERSECTION, SnapMode.NEAREST
        ]
        # Sort candidates by priority (Geometric snaps > Nearest)
        priority_order = {
            SnapMode.END_POINT: 1,
            SnapMode.MID_POINT: 2,
            SnapMode.CENTER: 3,
            SnapMode.INTERSECTION: 4,
            SnapMode.PERPENDICULAR: 5,
            SnapMode.NEAREST: 6
        }

        candidates = []
        cx, cy = cursor_pt

        for geom in geometries:
            # 1. Line Segments
            lines = geom.get("lines", []) or geom.get("lines_visible", [])
            for line in lines:
                if len(line) == 2:
                    p1, p2 = line[0], line[1]

                    # End points
                    if SnapMode.END_POINT in modes:
                        for ep in (p1, p2):
                            d = DrawingPlacingEngine.distance((cx, cy), ep)
                            if d <= snap_radius:
                                candidates.append({"point": ep, "mode": SnapMode.END_POINT, "distance": d})

                    # Mid point
                    if SnapMode.MID_POINT in modes:
                        mp = ((p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0)
                        d = DrawingPlacingEngine.distance((cx, cy), mp)
                        if d <= snap_radius:
                            candidates.append({"point": mp, "mode": SnapMode.MID_POINT, "distance": d})

                    # Nearest on line
                    if SnapMode.NEAREST in modes:
                        dx = p2[0] - p1[0]
                        dy = p2[1] - p1[1]
                        l_sq = dx * dx + dy * dy
                        if l_sq > 1e-6:
                            t = max(0.0, min(1.0, ((cx - p1[0]) * dx + (cy - p1[1]) * dy) / l_sq))
                            proj = (p1[0] + t * dx, p1[1] + t * dy)
                            d = DrawingPlacingEngine.distance((cx, cy), proj)
                            if d <= snap_radius:
                                candidates.append({"point": proj, "mode": SnapMode.NEAREST, "distance": d})

            # 2. Polygons
            for poly in geom.get("polygons", []):
                n = len(poly)
                if n >= 2:
                    for i in range(n):
                        p1 = poly[i]
                        p2 = poly[(i + 1) % n]

                        if SnapMode.END_POINT in modes:
                            d = DrawingPlacingEngine.distance((cx, cy), p1)
                            if d <= snap_radius:
                                candidates.append({"point": p1, "mode": SnapMode.END_POINT, "distance": d})

                        if SnapMode.MID_POINT in modes:
                            mp = ((p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0)
                            d = DrawingPlacingEngine.distance((cx, cy), mp)
                            if d <= snap_radius:
                                candidates.append({"point": mp, "mode": SnapMode.MID_POINT, "distance": d})

            # 3. Circles / Bolt Holes
            for circ in geom.get("circles", []):
                center = circ.get("center", (0.0, 0.0))
                if SnapMode.CENTER in modes:
                    d = DrawingPlacingEngine.distance((cx, cy), center)
                    if d <= snap_radius:
                        candidates.append({"point": center, "mode": SnapMode.CENTER, "distance": d})

        if not candidates:
            return None

        # Sort primarily by priority (END_POINT before NEAREST), then by distance
        candidates.sort(key=lambda c: (priority_order.get(c["mode"], 99), c["distance"]))
        return candidates[0]

    @staticmethod
    def create_straight_dimension(
        p1: Tuple[float, float],
        p2: Tuple[float, float],
        offset: float = 15.0,
        dim_type: str = "Horizontal",
        custom_text: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Creates associative straight dimension line with witness lines and arrowheads.
        dim_type: 'Horizontal', 'Vertical', 'Parallel', 'Free'.
        """
        x1, y1 = p1
        x2, y2 = p2

        if dim_type == "Horizontal":
            dist = abs(x2 - x1)
            sign = 1.0 if offset >= 0 else -1.0
            dy_off = abs(offset) * sign
            target_y = max(y1, y2) + dy_off if sign > 0 else min(y1, y2) + dy_off
            d1 = (x1, target_y)
            d2 = (x2, target_y)
            w1 = (p1, (x1, target_y + 2.0 * sign))
            w2 = (p2, (x2, target_y + 2.0 * sign))
            mid = ((x1 + x2) / 2.0, target_y + 3.0 * sign)
            dim_val = dist
        elif dim_type == "Vertical":
            dist = abs(y2 - y1)
            sign = 1.0 if offset >= 0 else -1.0
            dx_off = abs(offset) * sign
            target_x = max(x1, x2) + dx_off if sign > 0 else min(x1, x2) + dx_off
            d1 = (target_x, y1)
            d2 = (target_x, y2)
            w1 = (p1, (target_x + 2.0 * sign, y1))
            w2 = (p2, (target_x + 2.0 * sign, y2))
            mid = (target_x + 3.0 * sign, (y1 + y2) / 2.0)
            dim_val = dist
        else:
            # Parallel / Free
            dx = x2 - x1
            dy = y2 - y1
            dist = math.hypot(dx, dy)
            if dist <= 1e-4:
                nx, ny = 0.0, 1.0
            else:
                nx = -dy / dist * offset
                ny = dx / dist * offset
            d1 = (x1 + nx, y1 + ny)
            d2 = (x2 + nx, y2 + ny)
            w1 = (p1, (d1[0] + nx * 0.1, d1[1] + ny * 0.1))
            w2 = (p2, (d2[0] + nx * 0.1, d2[1] + ny * 0.1))
            mid = ((d1[0] + d2[0]) / 2.0, (d1[1] + d2[1]) / 2.0)
            dim_val = dist

        text = custom_text if custom_text is not None else str(int(round(dim_val)))

        # Arrowhead triangles
        arrow_len = 3.0
        arrow_half_w = 1.0
        ax = d2[0] - d1[0]
        ay = d2[1] - d1[1]
        alen = math.hypot(ax, ay)
        arrows = []
        if alen > 2.0 * arrow_len:
            ux, uy = ax / alen, ay / alen
            vx, vy = -uy, ux
            # Arrow 1 at d1 pointing to d1
            a1_tip = d1
            a1_b1 = (d1[0] + ux * arrow_len + vx * arrow_half_w, d1[1] + uy * arrow_len + vy * arrow_half_w)
            a1_b2 = (d1[0] + ux * arrow_len - vx * arrow_half_w, d1[1] + uy * arrow_len - vy * arrow_half_w)
            arrows.append([a1_tip, a1_b1, a1_b2])

            # Arrow 2 at d2 pointing to d2
            a2_tip = d2
            a2_b1 = (d2[0] - ux * arrow_len + vx * arrow_half_w, d2[1] - uy * arrow_len + vy * arrow_half_w)
            a2_b2 = (d2[0] - ux * arrow_len - vx * arrow_half_w, d2[1] - uy * arrow_len - vy * arrow_half_w)
            arrows.append([a2_tip, a2_b1, a2_b2])

        return {
            "type": "STRAIGHT_DIMENSION",
            "dim_type": dim_type,
            "measured_value": dim_val,
            "text": text,
            "text_position": mid,
            "dimension_line": (d1, d2),
            "witness_lines": [w1, w2],
            "arrowheads": arrows
        }

    @staticmethod
    def create_angle_dimension(
        vertex: Tuple[float, float],
        p1: Tuple[float, float],
        p2: Tuple[float, float],
        radius: float = 30.0
    ) -> Dict[str, Any]:
        """
        Creates an angular dimension arc between 2 rays with center at vertex.
        """
        vx, vy = vertex
        ang1 = math.degrees(math.atan2(p1[1] - vy, p1[0] - vx))
        ang2 = math.degrees(math.atan2(p2[1] - vy, p2[0] - vx))

        # Sweep angle in standard CCW orientation
        sweep = (ang2 - ang1) % 360.0
        if sweep > 180.0:
            sweep = 360.0 - sweep
            start_ang = ang2
        else:
            start_ang = ang1

        # Sample arc points
        num_pts = max(8, int(sweep / 5.0))
        arc_pts = []
        for i in range(num_pts + 1):
            theta = math.radians(start_ang + (sweep * i / num_pts))
            arc_pts.append((vx + radius * math.cos(theta), vy + radius * math.sin(theta)))

        mid_theta = math.radians(start_ang + sweep / 2.0)
        text_pos = (vx + (radius + 6.0) * math.cos(mid_theta), vy + (radius + 6.0) * math.sin(mid_theta))

        return {
            "type": "ANGLE_DIMENSION",
            "vertex": vertex,
            "angle_deg": sweep,
            "text": f"{sweep:.1f} deg",
            "text_position": text_pos,
            "arc_points": arc_pts,
            "radius": radius
        }

    @staticmethod
    def create_radius_dimension(
        center: Tuple[float, float],
        arc_pt: Tuple[float, float],
        is_diameter: bool = False
    ) -> Dict[str, Any]:
        """Creates radial/diameter dimension line with leader and marker."""
        r = DrawingPlacingEngine.distance(center, arc_pt)
        val = r * 2.0 if is_diameter else r
        prefix = "DIA " if is_diameter else "R"
        text = f"{prefix}{val:.1f}"

        dx = arc_pt[0] - center[0]
        dy = arc_pt[1] - center[1]
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length

        leader_end = (arc_pt[0] + ux * 15.0, arc_pt[1] + uy * 15.0)
        tail_end = (leader_end[0] + (10.0 if ux >= 0 else -10.0), leader_end[1])
        text_pos = (tail_end[0] + (2.0 if ux >= 0 else -20.0), tail_end[1] + 2.0)

        return {
            "type": "RADIUS_DIMENSION",
            "radius": r,
            "is_diameter": is_diameter,
            "text": text,
            "text_position": text_pos,
            "dimension_line": (center, arc_pt),
            "leader_lines": [(arc_pt, leader_end), (leader_end, tail_end)]
        }

    @staticmethod
    def create_level_mark(
        pos: Tuple[float, float],
        elevation_mm: float,
        prefix: str = "EL. "
    ) -> Dict[str, Any]:
        """
        Creates a standard Tekla Structures datum level marker with triangle glyph.
        """
        x, y = pos
        # Downward pointing level triangle
        tri_h = 4.0
        tri_w = 4.0
        triangle = [
            (x, y),
            (x - tri_w / 2.0, y + tri_h),
            (x + tri_w / 2.0, y + tri_h)
        ]
        baseline = ((x, y + tri_h), (x + 25.0, y + tri_h))

        # Format elevation in meters with sign
        elev_m = elevation_mm / 1000.0
        sign_str = "+" if elev_m >= 0 else ""
        text = f"{prefix}{sign_str}{elev_m:.3f}"
        text_pos = (x + 3.0, y + tri_h + 3.0)

        return {
            "type": "LEVEL_MARK",
            "position": pos,
            "elevation_mm": elevation_mm,
            "text": text,
            "text_position": text_pos,
            "triangle": triangle,
            "baseline": baseline
        }
