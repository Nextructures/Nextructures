"""
drawings/drawing_projection.py

Tekla Structures 2022 2D Drawing Projection Engine.
Translates 3D structural model objects (columns, beams, footings, plates, rebar)
and rectilinear/radial grid systems into orthographic 2D General Arrangement (GA)
and Section/Elevation drawing sheet entities.
"""

from __future__ import annotations
import math
from typing import List, Dict, Any, Optional, Tuple


class DrawingProjector:
    """
    Orthographic 2D projection engine converting 3D model geometry into
    2D GA Plan and Elevation drawing views with grids, dimensions, and marks.
    """

    @staticmethod
    def project_plan_view(
        scene_objects: List[Dict[str, Any]],
        grid_system: Any = None,
        z_elevation: Optional[float] = None,
        tolerance: float = 1500.0,
        scale: float = 0.05
    ) -> Dict[str, Any]:
        """
        Projects 3D scene objects onto a 2D Plan View (looking down along -Z).
        Filters members within [z_elevation - tolerance, z_elevation + tolerance]
        (or all members if z_elevation is None).
        """
        members_2d = []
        dimensions_2d = []
        grid_lines_2d = []

        # 1. Filter and project 3D members
        valid_objs = []
        for obj in scene_objects:
            obj_type = str(obj.get("type", "")).upper()
            if obj_type in ("COMPONENT_SYMBOL", "WELD", "CONSTRUCTION_LINE", "CONSTRUCTION_POINT"):
                continue

            cz = float(obj.get("cz", 0.0))
            if z_elevation is not None and abs(cz - z_elevation) > tolerance:
                continue
            valid_objs.append(obj)

        min_x, max_x = float("inf"), float("-inf")
        min_y, max_y = float("inf"), float("-inf")

        for obj in valid_objs:
            cx = float(obj.get("cx", 0.0))
            cy = float(obj.get("cy", 0.0))
            cz = float(obj.get("cz", 0.0))
            dx = float(obj.get("dx", 200.0))
            dy = float(obj.get("dy", 200.0))
            dz = float(obj.get("dz", 200.0))
            m_type = str(obj.get("type", "BEAM")).upper()
            mark = str(obj.get("assembly_mark", obj.get("name", f"M/{obj.get('id', 1)}")))

            # Determine start and end points
            if "start_point" in obj and "end_point" in obj and obj["start_point"] and obj["end_point"]:
                sp = obj["start_point"]
                ep = obj["end_point"]
                sx, sy = float(sp[0]), float(sp[1])
                ex, ey = float(ep[0]), float(ep[1])
            else:
                if m_type == "COLUMN":
                    sx, sy = cx - dx / 2.0, cy
                    ex, ey = cx + dx / 2.0, cy
                else:
                    sx, sy = cx - dx / 2.0, cy
                    ex, ey = cx + dx / 2.0, cy

            width = max(100.0, dy) if m_type != "COLUMN" else max(150.0, dx)

            members_2d.append({
                "id": obj.get("id"),
                "name": obj.get("name", "MEMBER"),
                "mark": mark,
                "profile": obj.get("profile", "W310x38.7"),
                "type": m_type,
                "start": (sx, sy),
                "end": (ex, ey),
                "width": width,
                "cx": cx,
                "cy": cy,
            })

            min_x = min(min_x, sx, ex)
            max_x = max(max_x, sx, ex)
            min_y = min(min_y, sy, ey)
            max_y = max(max_y, sy, ey)

        if min_x == float("inf"):
            min_x, max_x = -3000.0, 3000.0
            min_y, max_y = -3000.0, 3000.0

        # 2. Project Grid Lines
        if grid_system is not None:
            if hasattr(grid_system, "x_coords") and hasattr(grid_system, "y_coords"):
                x_coords = getattr(grid_system, "x_coords", [])
                y_coords = getattr(grid_system, "y_coords", [])
                x_labels = getattr(grid_system, "x_labels", [])
                y_labels = getattr(grid_system, "y_labels", [])

                g_min_y = min(min_y - 1000.0, min(y_coords) - 1000.0 if y_coords else min_y - 1000.0)
                g_max_y = max(max_y + 1000.0, max(y_coords) + 1000.0 if y_coords else max_y + 1000.0)
                g_min_x = min(min_x - 1000.0, min(x_coords) - 1000.0 if x_coords else min_x - 1000.0)
                g_max_x = max(max_x + 1000.0, max(x_coords) + 1000.0 if x_coords else max_x + 1000.0)

                for idx, x in enumerate(x_coords):
                    lbl = x_labels[idx] if idx < len(x_labels) else str(idx + 1)
                    grid_lines_2d.append({
                        "label": lbl,
                        "axis": "X",
                        "start": (float(x), g_min_y),
                        "end": (float(x), g_max_y),
                    })

                for idx, y in enumerate(y_coords):
                    lbl = y_labels[idx] if idx < len(y_labels) else chr(65 + idx)
                    grid_lines_2d.append({
                        "label": lbl,
                        "axis": "Y",
                        "start": (g_min_x, float(y)),
                        "end": (g_max_x, float(y)),
                    })
            elif isinstance(grid_system, list):
                for g in grid_system:
                    if isinstance(g, dict) and "start" in g and "end" in g:
                        grid_lines_2d.append({
                            "label": str(g.get("label", "G")),
                            "axis": str(g.get("axis", "X")),
                            "start": (float(g["start"][0]), float(g["start"][1])),
                            "end": (float(g["end"][0]), float(g["end"][1])),
                        })

        # Fallback default grids if none exist
        if not grid_lines_2d:
            grid_lines_2d = [
                {"label": "1", "axis": "X", "start": (min_x - 500.0, min_y - 800.0), "end": (min_x - 500.0, max_y + 800.0)},
                {"label": "2", "axis": "X", "start": (max_x + 500.0, min_y - 800.0), "end": (max_x + 500.0, max_y + 800.0)},
                {"label": "A", "axis": "Y", "start": (min_x - 800.0, min_y - 500.0), "end": (max_x + 800.0, min_y - 500.0)},
                {"label": "B", "axis": "Y", "start": (min_x - 800.0, max_y + 500.0), "end": (max_x + 800.0, max_y + 500.0)},
            ]

        # 3. Overall Bounding Dimensions
        dim_span_x = abs(max_x - min_x)
        if dim_span_x > 10.0:
            dimensions_2d.append({
                "start": (min_x, max_y + 800.0),
                "end": (max_x, max_y + 800.0),
                "text": f"{dim_span_x:.0f}",
                "type": "HORIZ"
            })

        dim_span_y = abs(max_y - min_y)
        if dim_span_y > 10.0:
            dimensions_2d.append({
                "start": (min_x - 800.0, min_y),
                "end": (min_x - 800.0, max_y),
                "text": f"{dim_span_y:.0f}",
                "type": "VERT"
            })

        elev_str = f"+{z_elevation:.0f}" if (z_elevation is not None and z_elevation >= 0) else (f"{z_elevation:.0f}" if z_elevation is not None else "0")

        return {
            "title": f"GA Plan View Level ∇ {elev_str}",
            "project_name": "NexTructures 2026 Model",
            "drawing_number": f"GA-{elev_str.replace('+', '')}",
            "view_type": "PLAN",
            "elevation": z_elevation or 0.0,
            "scale": "1:50",
            "sheet_size": "A1",
            "members": members_2d,
            "grid_lines": grid_lines_2d,
            "dimensions": dimensions_2d,
        }

    @staticmethod
    def project_elevation_view(
        scene_objects: List[Dict[str, Any]],
        grid_system: Any = None,
        grid_axis: str = "X",
        grid_coord: float = 0.0,
        tolerance: float = 1500.0,
        scale: float = 0.05
    ) -> Dict[str, Any]:
        """
        Projects 3D scene objects onto a 2D Elevation View along a grid line.
        Projects X or Y coordinates onto horizontal axis, and Z coordinates onto vertical axis.
        """
        members_2d = []
        dimensions_2d = []
        grid_lines_2d = []

        valid_objs = []
        for obj in scene_objects:
            obj_type = str(obj.get("type", "")).upper()
            if obj_type in ("COMPONENT_SYMBOL", "WELD", "CONSTRUCTION_LINE", "CONSTRUCTION_POINT"):
                continue

            coord = float(obj.get("cy", 0.0)) if grid_axis == "X" else float(obj.get("cx", 0.0))
            if abs(coord - grid_coord) > tolerance:
                continue
            valid_objs.append(obj)

        min_u, max_u = float("inf"), float("-inf")
        min_z, max_z = float("inf"), float("-inf")

        for obj in valid_objs:
            cx = float(obj.get("cx", 0.0))
            cy = float(obj.get("cy", 0.0))
            cz = float(obj.get("cz", 0.0))
            dx = float(obj.get("dx", 200.0))
            dy = float(obj.get("dy", 200.0))
            dz = float(obj.get("dz", 200.0))
            m_type = str(obj.get("type", "BEAM")).upper()
            mark = str(obj.get("assembly_mark", obj.get("name", f"M/{obj.get('id', 1)}")))

            # U is coordinate along view horizontal plane
            u = cx if grid_axis == "X" else cy

            if m_type == "COLUMN":
                su, sz = u, cz - dz / 2.0
                eu, ez = u, cz + dz / 2.0
                w = max(150.0, dx)
            else:
                span = dx if grid_axis == "X" else dy
                su, sz = u - span / 2.0, cz
                eu, ez = u + span / 2.0, cz
                w = max(100.0, dz)

            members_2d.append({
                "id": obj.get("id"),
                "name": obj.get("name", "MEMBER"),
                "mark": mark,
                "profile": obj.get("profile", "W310x38.7"),
                "type": m_type,
                "start": (su, sz),
                "end": (eu, ez),
                "width": w,
                "cx": u,
                "cy": cz,
            })

            min_u = min(min_u, su, eu)
            max_u = max(max_u, su, eu)
            min_z = min(min_z, sz, ez)
            max_z = max(max_z, sz, ez)

        if min_u == float("inf"):
            min_u, max_u = -3000.0, 3000.0
            min_z, max_z = 0.0, 6000.0

        # Grid lines along elevation (vertical rays)
        grid_lines_2d = [
            {"label": "1", "axis": "U", "start": (min_u, min_z - 500.0), "end": (min_u, max_z + 800.0)},
            {"label": "2", "axis": "U", "start": (max_u, min_z - 500.0), "end": (max_u, max_z + 800.0)},
        ]

        # Elevation dimensions
        height_span = abs(max_z - min_z)
        if height_span > 10.0:
            dimensions_2d.append({
                "start": (min_u - 600.0, min_z),
                "end": (min_u - 600.0, max_z),
                "text": f"{height_span:.0f}",
                "type": "VERT"
            })

        return {
            "title": f"Elevation View along Grid {grid_axis} ({grid_coord:.0f})",
            "project_name": "NexTructures 2026 Model",
            "drawing_number": f"EL-{grid_axis}-{int(grid_coord)}",
            "view_type": "ELEVATION",
            "scale": "1:50",
            "sheet_size": "A1",
            "members": members_2d,
            "grid_lines": grid_lines_2d,
            "dimensions": dimensions_2d,
        }

    @staticmethod
    def project_section_view(
        scene_objects: List[Dict[str, Any]],
        cut_pt1: Tuple[float, float] = (0.0, 0.0),
        cut_pt2: Tuple[float, float] = (6000.0, 0.0),
        cut_depth: float = 1500.0,
        section_label: str = "A-A",
        scale: float = 0.05
    ) -> Dict[str, Any]:
        """
        Projects an associative cross-section view cut along a 2D line (cut_pt1 -> cut_pt2) in plan.
        Filters members within cut_depth distance to the vertical cutting plane.
        """
        x1, y1 = float(cut_pt1[0]), float(cut_pt1[1])
        x2, y2 = float(cut_pt2[0]), float(cut_pt2[1])
        dx_cut = x2 - x1
        dy_cut = y2 - y1
        l_cut = math.hypot(dx_cut, dy_cut)
        if l_cut < 1e-4:
            dx_cut, dy_cut, l_cut = 6000.0, 0.0, 6000.0

        ux = dx_cut / l_cut
        uy = dy_cut / l_cut
        # Normal (perpendicular) to cut line
        nx = -uy
        ny = ux

        members_2d = []
        dimensions_2d = []

        valid_objs = []
        for obj in scene_objects:
            obj_type = str(obj.get("type", "")).upper()
            if obj_type in ("COMPONENT_SYMBOL", "WELD", "CONSTRUCTION_LINE", "CONSTRUCTION_POINT"):
                continue

            cx = float(obj.get("cx", 0.0))
            cy = float(obj.get("cy", 0.0))
            vx = cx - x1
            vy = cy - y1

            d_par = vx * ux + vy * uy
            d_perp = abs(vx * nx + vy * ny)

            if d_perp <= cut_depth and (-800.0 <= d_par <= l_cut + 800.0):
                valid_objs.append((obj, d_par))

        min_u, max_u = 0.0, l_cut
        min_z, max_z = 0.0, 6000.0

        for obj, d_par in valid_objs:
            cz = float(obj.get("cz", 0.0))
            dx = float(obj.get("dx", 200.0))
            dy = float(obj.get("dy", 200.0))
            dz = float(obj.get("dz", 200.0))
            m_type = str(obj.get("type", "BEAM")).upper()
            mark = str(obj.get("assembly_mark", obj.get("name", f"M/{obj.get('id', 1)}")))

            if m_type == "COLUMN":
                su, sz = d_par, cz - dz / 2.0
                eu, ez = d_par, cz + dz / 2.0
                w = max(150.0, dx)
            else:
                # Check orientation relative to cut line
                su, sz = d_par - dx / 2.0, cz
                eu, ez = d_par + dx / 2.0, cz
                w = max(100.0, dz)

            members_2d.append({
                "id": obj.get("id"),
                "name": obj.get("name", "MEMBER"),
                "mark": mark,
                "profile": obj.get("profile", "W310x38.7"),
                "type": m_type,
                "start": (su, sz),
                "end": (eu, ez),
                "width": w,
                "cx": d_par,
                "cy": cz,
            })

            min_z = min(min_z, sz, ez)
            max_z = max(max_z, sz, ez)

        # Dimension across section span
        dimensions_2d.append({
            "start": (0.0, min_z - 400.0),
            "end": (l_cut, min_z - 400.0),
            "text": f"{l_cut:.0f}",
            "type": "HORIZ"
        })

        # Height dimension
        h_span = abs(max_z - min_z)
        if h_span > 10.0:
            dimensions_2d.append({
                "start": (-500.0, min_z),
                "end": (-500.0, max_z),
                "text": f"{h_span:.0f}",
                "type": "VERT"
            })

        return {
            "title": f"Section {section_label} (Scale 1:50)",
            "project_name": "NexTructures 2026 Model",
            "drawing_number": f"SEC-{section_label.replace('-', '')}",
            "view_type": "SECTION",
            "section_label": section_label,
            "scale": "1:50",
            "sheet_size": "A1",
            "cut_length": l_cut,
            "members": members_2d,
            "dimensions": dimensions_2d,
        }

