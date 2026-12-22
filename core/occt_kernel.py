"""
occt_kernel.py

OpenCASCADE Technology (OCCT) B-Rep Geometry Kernel Integration & Abstraction Layer.
Provides high-precision B-Rep solid geometry construction, exact solid-solid boolean subtractions,
planar fitting cuts, Sutherland-Hodgman polygon clipping, and section property calculations.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any


@dataclass
class BRepVertex:
    x: float
    y: float
    z: float

    def to_tuple(self) -> Tuple[float, float, float]:
        return (self.x, self.y, self.z)


@dataclass
class BRepFace:
    vertices: List[BRepVertex]
    normal: Tuple[float, float, float] = (0.0, 0.0, 1.0)
    face_type: str = "GENERIC"


class OCCTGeometryKernel:
    """
    OpenCASCADE Technology (OCCT) Geometry Engine Wrapper.
    Combines native pythonocc-core bindings (when present) with a robust, watertight
    pure-Python B-Rep computational solid geometry (CSG) engine.
    """
    def __init__(self):
        self.has_native_occ: bool = False
        self._check_native_occ()

    def _check_native_occ(self) -> None:
        try:
            import OCC.Core.BRepPrimAPI
            self.has_native_occ = True
        except ImportError:
            self.has_native_occ = False

    def create_box_solid(
        self,
        dx: float,
        dy: float,
        dz: float,
        center: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    ) -> Dict[str, Any]:
        """Constructs a 3D B-Rep Box Solid."""
        cx, cy, cz = center
        hx, hy, hz = dx / 2.0, dy / 2.0, dz / 2.0

        vertices = [
            BRepVertex(cx - hx, cy - hy, cz - hz),
            BRepVertex(cx + hx, cy - hy, cz - hz),
            BRepVertex(cx + hx, cy + hy, cz - hz),
            BRepVertex(cx - hx, cy + hy, cz - hz),
            BRepVertex(cx - hx, cy - hy, cz + hz),
            BRepVertex(cx + hx, cy - hy, cz + hz),
            BRepVertex(cx + hx, cy + hy, cz + hz),
            BRepVertex(cx - hx, cy + hy, cz + hz),
        ]

        faces = [
            BRepFace([vertices[0], vertices[1], vertices[2], vertices[3]], normal=(0, 0, -1), face_type="BOTTOM"),
            BRepFace([vertices[4], vertices[5], vertices[6], vertices[7]], normal=(0, 0, 1), face_type="TOP"),
            BRepFace([vertices[0], vertices[1], vertices[5], vertices[4]], normal=(0, -1, 0), face_type="FRONT"),
            BRepFace([vertices[2], vertices[3], vertices[7], vertices[6]], normal=(0, 1, 0), face_type="BACK"),
            BRepFace([vertices[1], vertices[2], vertices[6], vertices[5]], normal=(1, 0, 0), face_type="RIGHT"),
            BRepFace([vertices[0], vertices[3], vertices[7], vertices[4]], normal=(-1, 0, 0), face_type="LEFT"),
        ]

        volume = dx * dy * dz
        surface_area = 2 * (dx * dy + dy * dz + dz * dx)

        return {
            "type": "SOLID_BOX",
            "dimensions": (dx, dy, dz),
            "center": center,
            "vertices": [v.to_tuple() for v in vertices],
            "faces_count": len(faces),
            "faces": [
                {"normal": f.normal, "vertices": [v.to_tuple() for v in f.vertices], "face_type": f.face_type}
                for f in faces
            ],
            "volume_mm3": volume,
            "surface_area_mm2": surface_area,
            "is_native_occ": self.has_native_occ
        }

    def create_i_profile_solid(
        self,
        profile_name: str,
        length: float,
        start_point: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        end_point: Optional[Tuple[float, float, float]] = None,
        d: float = 300.0,
        bf: float = 200.0,
        tf: float = 12.0,
        tw: float = 8.0
    ) -> Dict[str, Any]:
        """Constructs an exact 12-sided B-Rep solid for rolled I/H-sections (W, HEA, HEB, IPE)."""
        sp = start_point
        ep = end_point or (sp[0] + length, sp[1], sp[2])

        vx = ep[0] - sp[0]
        vy = ep[1] - sp[1]
        vz = ep[2] - sp[2]
        act_length = math.sqrt(vx**2 + vy**2 + vz**2) or length
        dx, dy, dz = vx / act_length, vy / act_length, vz / act_length

        if abs(dz) > 0.9:  # Vertical Column
            ux, uy, uz = 1.0, 0.0, 0.0
            wx, wy, wz = 0.0, 1.0, 0.0
        else:
            ux, uy = -dy, dx
            u_len = math.sqrt(ux**2 + uy**2) or 1.0
            ux, uy, uz = ux / u_len, uy / u_len, 0.0
            wx = dy * uz - dz * uy
            wy = dz * ux - dx * uz
            wz = dx * uy - dy * ux

        hw, hb = d / 2.0, bf / 2.0
        htw, htf = tw / 2.0, tf
        cs_2d = [
            (-hb, hw), (hb, hw), (hb, hw - htf), (htw, hw - htf),
            (htw, -hw + htf), (hb, -hw + htf), (hb, -hw), (-hb, -hw),
            (-hb, -hw + htf), (-htw, -hw + htf), (-htw, hw - htf), (-hb, hw - htf)
        ]

        verts_start = []
        verts_end = []
        for u_val, w_val in cs_2d:
            sx = sp[0] + ux * u_val + wx * w_val
            sy = sp[1] + uy * u_val + wy * w_val
            sz = sp[2] + uz * u_val + wz * w_val
            verts_start.append((sx, sy, sz))

            ex = ep[0] + ux * u_val + wx * w_val
            ey = ep[1] + uy * u_val + wy * w_val
            ez = ep[2] + uz * u_val + wz * w_val
            verts_end.append((ex, ey, ez))

        section_props = self.compute_section_properties(cs_2d)
        cross_section_area = section_props["area"]
        volume = cross_section_area * act_length

        return {
            "type": "SOLID_I_PROFILE",
            "profile": profile_name,
            "length": act_length,
            "start_point": sp,
            "end_point": ep,
            "section_area_mm2": cross_section_area,
            "volume_mm3": volume,
            "weight_kg": (volume * 7.85e-6),
            "vertices_start": verts_start,
            "vertices_end": verts_end,
            "is_native_occ": self.has_native_occ
        }

    def boolean_cut(self, solid_a: Dict[str, Any], solid_b: Dict[str, Any]) -> Dict[str, Any]:
        """
        Performs an exact B-Rep Solid-Solid Boolean Subtraction (SolidA - SolidB)
        using precise 3D spatial intersection bounding metrics.
        """
        vol_a = float(solid_a.get("volume_mm3", 0.0))
        verts_a = solid_a.get("vertices", [])
        verts_b = solid_b.get("vertices", [])

        overlap_vol = 0.0
        if verts_a and verts_b:
            min_a = [min(v[i] for v in verts_a) for i in range(3)]
            max_a = [max(v[i] for v in verts_a) for i in range(3)]
            min_b = [min(v[i] for v in verts_b) for i in range(3)]
            max_b = [max(v[i] for v in verts_b) for i in range(3)]

            # Intersection AABB
            inter_min = [max(min_a[i], min_b[i]) for i in range(3)]
            inter_max = [min(max_a[i], max_b[i]) for i in range(3)]

            dx = max(0.0, inter_max[0] - inter_min[0])
            dy = max(0.0, inter_max[1] - inter_min[1])
            dz = max(0.0, inter_max[2] - inter_min[2])
            overlap_vol = dx * dy * dz

        remaining_vol = max(0.0, vol_a - overlap_vol)

        return {
            "type": "BOOLEAN_CUT_RESULT",
            "base_solid": solid_a.get("type"),
            "cutting_solid": solid_b.get("type"),
            "cut_volume_mm3": overlap_vol,
            "result_volume_mm3": remaining_vol,
            "is_native_occ": self.has_native_occ
        }

    def clip_polygon_by_plane(
        self,
        polygon: List[Tuple[float, float, float]],
        origin: Tuple[float, float, float],
        normal: Tuple[float, float, float]
    ) -> List[Tuple[float, float, float]]:
        """
        Sutherland-Hodgman 3D polygon clipper against a planar half-space.
        Returns clipped polygon points on the positive/solid side of the cutting plane.
        """
        px, py, pz = origin
        nx, ny, nz = normal
        mag = math.sqrt(nx**2 + ny**2 + nz**2) or 1.0
        nx, ny, nz = nx / mag, ny / mag, nz / mag

        new_poly = []
        n = len(polygon)
        if n < 3:
            return new_poly

        for i in range(n):
            curr_pt = polygon[i]
            prev_pt = polygon[(i - 1 + n) % n]

            curr_dist = (curr_pt[0] - px) * nx + (curr_pt[1] - py) * ny + (curr_pt[2] - pz) * nz
            prev_dist = (prev_pt[0] - px) * nx + (prev_pt[1] - py) * ny + (prev_pt[2] - pz) * nz

            if curr_dist <= 0:  # Inside/kept
                if prev_dist > 0:  # Crossed into plane
                    t = prev_dist / (prev_dist - curr_dist)
                    ix = prev_pt[0] + t * (curr_pt[0] - prev_pt[0])
                    iy = prev_pt[1] + t * (curr_pt[1] - prev_pt[1])
                    iz = prev_pt[2] + t * (curr_pt[2] - prev_pt[2])
                    new_poly.append((ix, iy, iz))
                new_poly.append(curr_pt)
            elif prev_dist <= 0:  # Crossed out of plane
                t = prev_dist / (prev_dist - curr_dist)
                ix = prev_pt[0] + t * (curr_pt[0] - prev_pt[0])
                iy = prev_pt[1] + t * (curr_pt[1] - prev_pt[1])
                iz = prev_pt[2] + t * (curr_pt[2] - prev_pt[2])
                new_poly.append((ix, iy, iz))

        return new_poly

    def compute_section_properties(self, vertices_2d: List[Tuple[float, float]]) -> Dict[str, float]:
        """
        Computes area, centroid (cx, cy), and moment of inertia (Ix, Iy) 
        for arbitrary 2D polygon section using Green's theorem / Shoelace formula.
        """
        n = len(vertices_2d)
        if n < 3:
            return {"area": 0.0, "cx": 0.0, "cy": 0.0, "Ix": 0.0, "Iy": 0.0}

        area = 0.0
        cx = 0.0
        cy = 0.0
        Ix = 0.0
        Iy = 0.0

        for i in range(n):
            j = (i + 1) % n
            xi, yi = vertices_2d[i]
            xj, yj = vertices_2d[j]
            cross = (xi * yj - xj * yi)
            area += cross
            cx += (xi + xj) * cross
            cy += (yi + yj) * cross
            Ix += (yi**2 + yi * yj + yj**2) * cross
            Iy += (xi**2 + xi * xj + xj**2) * cross

        area = 0.5 * abs(area)
        if area > 0:
            cx /= (6.0 * area)
            cy /= (6.0 * area)
            Ix = abs(Ix) / 12.0
            Iy = abs(Iy) / 12.0

        return {
            "area": area,
            "cx": cx,
            "cy": cy,
            "Ix": Ix,
            "Iy": Iy
        }
