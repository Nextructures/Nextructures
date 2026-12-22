"""
export/dxf_plate_exporter.py

1:1 DXF Plate CNC Burn Exporter for OpenBIM / NexTructures.
Generates production-grade, dependency-free AutoCAD R12 / R2000 standard ASCII DXF files
tailored specifically for CNC plasma, oxy-fuel, laser, and waterjet cutting tables
(Hypertherm ProNest, SigmaNEST, Radan, Lantek, FastCAM).

Key Specifications:
- True 1:1 scale in millimeters (no scaling distortions).
- 3D-to-2D Local Plane Unrolling: projects arbitrarily oriented 3D plates (baseplates,
  shear tabs, vertical gussets, inclined brace plates) onto a flat 2D XY plane.
- Standardized CNC Layering:
  * LAYER 'OUTER' (Color 7 / White): Closed perimeter contour for torch cut path.
  * LAYER 'HOLES' (Color 1 / Red): Circular bolt holes and slotted cutout contours.
  * LAYER 'SCRIBE' (Color 4 / Cyan): Etching / marking layout lines for welder fit-up
    and piece mark identification text.
- Full support for both `ContourPlate` / `StructuralElement` instances and scene object dicts.
"""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union


@dataclass
class DXFHole:
    """Represents a CNC hole or slot in 2D plate local coordinates."""
    x: float
    y: float
    diameter: float
    is_slotted: bool = False
    slot_length: float = 0.0
    slot_width: float = 0.0
    slot_angle_deg: float = 0.0


@dataclass
class DXFScribeLine:
    """Represents an etching / scribe line for welder fit-up layout."""
    x1: float
    y1: float
    x2: float
    y2: float


@dataclass
class DXFScribeText:
    """Represents marking text etched onto the plate surface."""
    x: float
    y: float
    text: str
    height: float = 15.0
    rotation_deg: float = 0.0


@dataclass
class DXFPlateData:
    """Fully resolved 2D plate geometry ready for DXF generation."""
    part_mark: str = "p1"
    material: str = "A36"
    profile: str = "PL20"
    thickness: float = 20.0
    outer_contour: List[Tuple[float, float]] = field(default_factory=list)
    holes: List[DXFHole] = field(default_factory=list)
    scribe_lines: List[DXFScribeLine] = field(default_factory=list)
    scribe_texts: List[DXFScribeText] = field(default_factory=list)
    length: float = 0.0
    width: float = 0.0


def _parse_vec(pt: Any) -> Tuple[float, float, float]:
    """Extract (x, y, z) tuple from Point3D, dict, list, or tuple."""
    if hasattr(pt, "x") and hasattr(pt, "y") and hasattr(pt, "z"):
        return (float(pt.x), float(pt.y), float(pt.z))
    if isinstance(pt, dict):
        return (float(pt.get("x", 0.0)), float(pt.get("y", 0.0)), float(pt.get("z", 0.0)))
    if isinstance(pt, (list, tuple)):
        if len(pt) >= 3:
            return (float(pt[0]), float(pt[1]), float(pt[2]))
        elif len(pt) == 2:
            return (float(pt[0]), float(pt[1]), 0.0)
    return (0.0, 0.0, 0.0)


def _vec_sub(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vec_dot(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _vec_cross(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vec_len(a: Tuple[float, float, float]) -> float:
    return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)


def _vec_norm(a: Tuple[float, float, float]) -> Tuple[float, float, float]:
    l = _vec_len(a)
    if l < 1e-9:
        return (0.0, 0.0, 0.0)
    return (a[0] / l, a[1] / l, a[2] / l)


def project_3d_points_to_2d_plane(points_3d: Sequence[Any]) -> List[Tuple[float, float]]:
    """
    Projects arbitrary 3D coplanar polygon vertices onto a normalized 2D local plane (XY).
    Translates vertices so that min(X) = 0 and min(Y) = 0 (first quadrant, CNC nesting ready),
    and enforces counter-clockwise (CCW) winding order.
    """
    pts = [_parse_vec(p) for p in points_3d]
    if len(pts) < 3:
        return [(p[0], p[1]) for p in pts]

    # Find normal vector using Newell's method for robust polygon normal calculation
    nx = ny = nz = 0.0
    n = len(pts)
    for i in range(n):
        curr = pts[i]
        nxt = pts[(i + 1) % n]
        nx += (curr[1] - nxt[1]) * (curr[2] + nxt[2])
        ny += (curr[2] - nxt[2]) * (curr[0] + nxt[0])
        nz += (curr[0] - nxt[0]) * (curr[1] + nxt[1])

    normal = _vec_norm((nx, ny, nz))
    if _vec_len(normal) < 1e-6:
        # Fallback to standard cross product between first 3 non-collinear vertices
        for i in range(1, n - 1):
            v1 = _vec_sub(pts[i], pts[0])
            v2 = _vec_sub(pts[i + 1], pts[0])
            cross = _vec_cross(v1, v2)
            if _vec_len(cross) > 1e-6:
                normal = _vec_norm(cross)
                break
        if _vec_len(normal) < 1e-6:
            normal = (0.0, 0.0, 1.0)

    # Establish local X axis (U) along the longest edge or first distinct edge
    u_axis = (0.0, 0.0, 0.0)
    for i in range(n):
        v = _vec_sub(pts[(i + 1) % n], pts[i])
        if _vec_len(v) > 1e-4:
            u_axis = _vec_norm(v)
            break

    if _vec_len(u_axis) < 1e-6:
        # Fallback arbitrary axis perpendicular to normal
        if abs(normal[0]) < 0.9:
            arbitrary = (1.0, 0.0, 0.0)
        else:
            arbitrary = (0.0, 1.0, 0.0)
        u_axis = _vec_norm(_vec_cross(arbitrary, normal))

    # Local Y axis (V) = Normal x U
    v_axis = _vec_norm(_vec_cross(normal, u_axis))
    origin = pts[0]

    # Project to 2D
    uv_pts = []
    for p in pts:
        d = _vec_sub(p, origin)
        u = _vec_dot(d, u_axis)
        v = _vec_dot(d, v_axis)
        uv_pts.append((u, v))

    # Shift to 1st quadrant: min_u = 0, min_v = 0
    min_u = min(p[0] for p in uv_pts)
    min_v = min(p[1] for p in uv_pts)
    res_2d = [(round(p[0] - min_u, 3), round(p[1] - min_v, 3)) for p in uv_pts]

    # Enforce CCW winding order (positive signed area)
    area = 0.0
    for i in range(len(res_2d)):
        x1, y1 = res_2d[i]
        x2, y2 = res_2d[(i + 1) % len(res_2d)]
        area += (x1 * y2 - x2 * y1)
    if area < 0:
        res_2d.reverse()

    return res_2d


def extract_plate_data(obj: Any) -> DXFPlateData:
    """
    Extracts structured 2D DXFPlateData from a ContourPlate, StructuralElement, or dictionary.
    """
    part_mark = "p1"
    material = "A36"
    profile = "PL20"
    thickness = 20.0
    contour_2d: List[Tuple[float, float]] = []
    holes: List[DXFHole] = []
    scribe_lines: List[DXFScribeLine] = []
    scribe_texts: List[DXFScribeText] = []

    # 1. Inspect dictionary representation
    if isinstance(obj, dict):
        part_mark = str(obj.get("part_mark") or obj.get("mark") or obj.get("name") or "p1")
        material = str(obj.get("material") or "A36")
        profile = str(obj.get("profile") or "PL20")
        
        # Parse thickness
        nums = re.findall(r"[-+]?\d*\.\d+|\d+", profile)
        if nums:
            thickness = float(nums[0])
        elif "dz" in obj and obj.get("type", "").upper() in ("PLATE", "BASEPLATE", "ENDPLATE", "GUSSET"):
            thickness = float(obj.get("dz", 20.0))

        # Check contour points
        raw_pts = obj.get("contour_points") or obj.get("points") or []
        if raw_pts and len(raw_pts) >= 3:
            contour_2d = project_3d_points_to_2d_plane(raw_pts)
        else:
            # Fallback to dimensions dx, dy
            dx = float(obj.get("dx", 400.0))
            dy = float(obj.get("dy", 400.0))
            if dx <= 0: dx = 400.0
            if dy <= 0: dy = 400.0
            contour_2d = [(0.0, 0.0), (dx, 0.0), (dx, dy), (0.0, dy)]

        # Extract holes
        raw_holes = obj.get("holes") or []
        for h in raw_holes:
            if isinstance(h, dict):
                hx = float(h.get("x", 0.0))
                hy = float(h.get("y", 0.0))
                dia = float(h.get("diameter", 22.0))
                is_slot = bool(h.get("is_slotted") or h.get("slot_length", 0) > dia)
                sl_len = float(h.get("slot_length") or h.get("length") or 0.0)
                sl_w = float(h.get("slot_width") or h.get("width") or dia)
                sl_ang = float(h.get("angle") or h.get("slot_angle_deg") or 0.0)
                holes.append(DXFHole(hx, hy, dia, is_slot, sl_len, sl_w, sl_ang))
            elif hasattr(h, "x") and hasattr(h, "y"):
                dia = float(getattr(h, "diameter", 22.0))
                holes.append(DXFHole(float(h.x), float(h.y), dia))

        # Extract scribe lines
        raw_scribes = obj.get("scribe_lines") or obj.get("fit_up") or []
        for s in raw_scribes:
            if isinstance(s, (list, tuple)) and len(s) == 2:
                p1, p2 = s
                scribe_lines.append(DXFScribeLine(float(p1[0]), float(p1[1]), float(p2[0]), float(p2[1])))
            elif isinstance(s, dict):
                scribe_lines.append(DXFScribeLine(
                    float(s.get("x1", 0)), float(s.get("y1", 0)),
                    float(s.get("x2", 0)), float(s.get("y2", 0))
                ))

    # 2. Inspect StructuralElement / ContourPlate object
    else:
        part_mark = str(getattr(obj, "_part_mark", "") or getattr(obj, "name", "p1"))
        material = str(getattr(obj, "material_string", "A36"))
        profile = str(getattr(obj, "profile_string", "PL20"))
        
        nums = re.findall(r"[-+]?\d*\.\d+|\d+", profile)
        if nums:
            thickness = float(nums[0])
            
        raw_pts = getattr(obj, "contour_points", [])
        if raw_pts and len(raw_pts) >= 3:
            contour_2d = project_3d_points_to_2d_plane(raw_pts)
        else:
            contour_2d = [(0.0, 0.0), (400.0, 0.0), (400.0, 400.0), (0.0, 400.0)]

        raw_holes = getattr(obj, "holes", [])
        for h in raw_holes:
            if isinstance(h, dict):
                holes.append(DXFHole(
                    float(h.get("x", 0)), float(h.get("y", 0)), float(h.get("diameter", 22.0))
                ))
            elif hasattr(h, "x") and hasattr(h, "y"):
                holes.append(DXFHole(float(h.x), float(h.y), float(getattr(h, "diameter", 22.0))))

    # Calculate overall dimensions
    xs = [p[0] for p in contour_2d]
    ys = [p[1] for p in contour_2d]
    length = max(xs) - min(xs) if xs else 400.0
    width = max(ys) - min(ys) if ys else 400.0

    # Auto-generate piece mark identification text centered on plate
    cx = (min(xs) + max(xs)) / 2.0 if xs else 200.0
    cy = (min(ys) + max(ys)) / 2.0 if ys else 200.0
    txt_height = min(25.0, max(8.0, min(length, width) * 0.08))
    mark_text = f"{part_mark}  {profile}  {material}"
    scribe_texts.append(DXFScribeText(cx - (len(mark_text) * txt_height * 0.3), cy, mark_text, txt_height))

    return DXFPlateData(
        part_mark=part_mark,
        material=material,
        profile=profile,
        thickness=thickness,
        outer_contour=contour_2d,
        holes=holes,
        scribe_lines=scribe_lines,
        scribe_texts=scribe_texts,
        length=length,
        width=width,
    )


class DXFPlateExporter:
    """
    Pure Python ASCII DXF Generator for CNC cutting tables.
    Adheres strictly to AutoCAD R12 ASCII DXF standard for universal CAM compatibility.
    """

    @classmethod
    def generate_dxf(cls, plate_data: DXFPlateData, include_scribe: bool = True) -> str:
        """
        Generates full ASCII DXF content string for a given DXFPlateData.
        """
        lines: List[str] = []

        # 1. HEADER SECTION
        lines.extend([
            "  0", "SECTION",
            "  2", "HEADER",
            "  9", "$ACADVER",
            "  1", "AC1009",  # AutoCAD R12 standard
            "  9", "$INSUNITS",
            " 70", "4",       # Millimeters
            "  0", "ENDSEC",
        ])

        # 2. TABLES SECTION (Layer definitions)
        lines.extend([
            "  0", "SECTION",
            "  2", "TABLES",
            "  0", "TABLE",
            "  2", "LAYER",
            " 70", "4",
            # Standard Layer 0
            "  0", "LAYER",
            "  2", "0",
            " 70", "0",
            " 62", "7",
            "  6", "CONTINUOUS",
            # Layer OUTER (Color 7 / White)
            "  0", "LAYER",
            "  2", "OUTER",
            " 70", "0",
            " 62", "7",
            "  6", "CONTINUOUS",
            # Layer HOLES (Color 1 / Red)
            "  0", "LAYER",
            "  2", "HOLES",
            " 70", "0",
            " 62", "1",
            "  6", "CONTINUOUS",
            # Layer SCRIBE (Color 4 / Cyan)
            "  0", "LAYER",
            "  2", "SCRIBE",
            " 70", "0",
            " 62", "4",
            "  6", "CONTINUOUS",
            "  0", "ENDTAB",
            "  0", "ENDSEC",
        ])

        # 3. BLOCKS SECTION (Empty)
        lines.extend([
            "  0", "SECTION",
            "  2", "BLOCKS",
            "  0", "ENDSEC",
        ])

        # 4. ENTITIES SECTION
        lines.extend([
            "  0", "SECTION",
            "  2", "ENTITIES",
        ])

        # A. Outer Perimeter: Closed POLYLINE on layer OUTER
        if plate_data.outer_contour and len(plate_data.outer_contour) >= 3:
            lines.extend([
                "  0", "POLYLINE",
                "  8", "OUTER",
                " 66", "1",
                " 70", "1",   # Closed polyline flag
                " 10", "0.0",
                " 20", "0.0",
                " 30", "0.0",
            ])
            for pt in plate_data.outer_contour:
                lines.extend([
                    "  0", "VERTEX",
                    "  8", "OUTER",
                    " 10", f"{pt[0]:.3f}",
                    " 20", f"{pt[1]:.3f}",
                    " 30", "0.0",
                ])
            lines.extend([
                "  0", "SEQEND",
                "  8", "OUTER",
            ])

        # B. Holes on layer HOLES
        for hole in plate_data.holes:
            if hole.is_slotted and hole.slot_length > hole.diameter:
                # Slotted hole: generate closed polyline capsule track
                slot_pts = cls._generate_slot_vertices(
                    hole.x, hole.y, hole.slot_length, hole.slot_width or hole.diameter, hole.slot_angle_deg
                )
                lines.extend([
                    "  0", "POLYLINE",
                    "  8", "HOLES",
                    " 66", "1",
                    " 70", "1",  # Closed
                    " 10", "0.0",
                    " 20", "0.0",
                    " 30", "0.0",
                ])
                for spt in slot_pts:
                    lines.extend([
                        "  0", "VERTEX",
                        "  8", "HOLES",
                        " 10", f"{spt[0]:.3f}",
                        " 20", f"{spt[1]:.3f}",
                        " 30", "0.0",
                    ])
                lines.extend([
                    "  0", "SEQEND",
                    "  8", "HOLES",
                ])
            else:
                # Circular hole: standard CIRCLE entity
                radius = hole.diameter / 2.0
                lines.extend([
                    "  0", "CIRCLE",
                    "  8", "HOLES",
                    " 10", f"{hole.x:.3f}",
                    " 20", f"{hole.y:.3f}",
                    " 30", "0.0",
                    " 40", f"{radius:.3f}",
                ])

        # C. Scribe Lines and Text on layer SCRIBE
        if include_scribe:
            # Fit-up layout lines
            for sl in plate_data.scribe_lines:
                lines.extend([
                    "  0", "LINE",
                    "  8", "SCRIBE",
                    " 10", f"{sl.x1:.3f}",
                    " 20", f"{sl.y1:.3f}",
                    " 30", "0.0",
                    " 11", f"{sl.x2:.3f}",
                    " 21", f"{sl.y2:.3f}",
                    " 31", "0.0",
                ])

            # Part Mark & Grade Etching Text
            scribe_texts = list(plate_data.scribe_texts)
            if not scribe_texts and plate_data.part_mark and plate_data.outer_contour:
                xs = [p[0] for p in plate_data.outer_contour]
                ys = [p[1] for p in plate_data.outer_contour]
                cx = (min(xs) + max(xs)) / 2.0
                cy = (min(ys) + max(ys)) / 2.0
                length = max(xs) - min(xs)
                width = max(ys) - min(ys)
                txt_height = min(25.0, max(8.0, min(length, width) * 0.08))
                mark_text = f"{plate_data.part_mark}  {plate_data.profile}  {plate_data.material}"
                scribe_texts.append(DXFScribeText(cx - (len(mark_text) * txt_height * 0.3), cy, mark_text, txt_height))

            for st in scribe_texts:
                lines.extend([
                    "  0", "TEXT",
                    "  8", "SCRIBE",
                    " 10", f"{st.x:.3f}",
                    " 20", f"{st.y:.3f}",
                    " 30", "0.0",
                    " 40", f"{st.height:.2f}",
                    "  1", st.text,
                ])
                if abs(st.rotation_deg) > 1e-3:
                    lines.extend([
                        " 50", f"{st.rotation_deg:.2f}",
                    ])

        # Close ENTITIES and EOF
        lines.extend([
            "  0", "ENDSEC",
            "  0", "EOF",
            "",
        ])

        return "\n".join(lines)

    @staticmethod
    def _generate_slot_vertices(
        cx: float, cy: float, length: float, width: float, angle_deg: float, segments_per_cap: int = 12
    ) -> List[Tuple[float, float]]:
        """Generates closed 2D polygon vertices for a slotted hole (stadium capsule)."""
        rad = math.radians(angle_deg)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)

        r = width / 2.0
        d = max(0.0, (length - width) / 2.0)

        # Center 1 and Center 2 of end caps in local slot frame
        # End Cap 1 (+d, 0) from -90 deg to +90 deg
        pts: List[Tuple[float, float]] = []
        for i in range(segments_per_cap + 1):
            theta = -math.pi / 2.0 + (math.pi * i / segments_per_cap)
            lx = d + r * math.cos(theta)
            ly = r * math.sin(theta)
            # Rotate & translate
            gx = cx + (lx * cos_a - ly * sin_a)
            gy = cy + (lx * sin_a + ly * cos_a)
            pts.append((gx, gy))

        # End Cap 2 (-d, 0) from +90 deg to 270 deg
        for i in range(segments_per_cap + 1):
            theta = math.pi / 2.0 + (math.pi * i / segments_per_cap)
            lx = -d + r * math.cos(theta)
            ly = r * math.sin(theta)
            # Rotate & translate
            gx = cx + (lx * cos_a - ly * sin_a)
            gy = cy + (lx * sin_a + ly * cos_a)
            pts.append((gx, gy))

        return pts


def plate_to_dxf_string(plate_or_dict: Any, include_scribe: bool = True) -> str:
    """Convenience function: converts plate or dict directly to DXF ASCII string."""
    data = extract_plate_data(plate_or_dict)
    return DXFPlateExporter.generate_dxf(data, include_scribe=include_scribe)


def export_plate_to_dxf(plate_or_dict: Any, output_path: Union[str, Path], include_scribe: bool = True) -> str:
    """
    Exports a single plate to a 1:1 DXF file.
    Creates parent directories if necessary and returns the absolute file path.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    dxf_str = plate_to_dxf_string(plate_or_dict, include_scribe=include_scribe)
    with open(path, "w", encoding="ascii", errors="replace") as f:
        f.write(dxf_str)
    return str(path.resolve())


def batch_export_plates_to_dxf(
    scene_objects_or_elements: Sequence[Any],
    output_dir: Union[str, Path],
    file_prefix: str = "",
    include_scribe: bool = True,
) -> List[str]:
    """
    Batch exports all plates in a scene or element list to separate DXF files.
    Groups identical part marks so each unique part mark produces exactly one master DXF file.
    """
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    exported_files: List[str] = []
    seen_marks: set[str] = set()

    for item in scene_objects_or_elements:
        # Check if item is a plate
        is_plate = False
        if isinstance(item, dict):
            t = str(item.get("type", "")).upper()
            n = str(item.get("name", "")).upper()
            p = str(item.get("profile", "")).upper()
            if t in ("PLATE", "BASEPLATE", "ENDPLATE", "GUSSET", "STIFFENER") or "PL" in p or "PLATE" in n:
                is_plate = True
        else:
            e_type = getattr(item, "element_type", None)
            e_type_str = e_type.name if hasattr(e_type, "name") else str(e_type)
            p_str = getattr(item, "profile_string", "").upper()
            if e_type_str == "PLATE" or "PL" in p_str:
                is_plate = True

        if not is_plate:
            continue

        plate_data = extract_plate_data(item)
        mark = plate_data.part_mark or "plate"
        if mark in seen_marks:
            continue
        seen_marks.add(mark)

        safe_mark = re.sub(r'[\\/*?:"<>|]', "_", mark)
        fname = f"{file_prefix}{safe_mark}.dxf"
        dest_path = out_dir / fname
        export_plate_to_dxf(plate_data, dest_path, include_scribe=include_scribe)
        exported_files.append(str(dest_path.resolve()))

    return exported_files
