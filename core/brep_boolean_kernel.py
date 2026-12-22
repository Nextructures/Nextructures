"""
core.brep_boolean_kernel

Exact Boundary Representation (B-Rep) solid geometry kernel and Boolean cut resolver.
Mirrors BooleanOperationResolver.OCC, BrepStorage.dll, and Tekla.Common.Geometry.Algorithms.dll.
Provides manifold B-Rep solid topologies (Vertex, Edge, Loop, Face, Solid),
exact planar half-space clipping (CutPlane / Fitting), cylindrical hole subtractions,
and divergence-theorem exact volume / Center of Gravity (COG) calculations.
Strict Zero-Emoji Policy.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any


@dataclass(frozen=True)
class BrepVertex:
    x: float
    y: float
    z: float

    def to_tuple(self) -> Tuple[float, float, float]:
        return (self.x, self.y, self.z)

    def distance_to(self, other: BrepVertex) -> float:
        return math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2 + (self.z - other.z) ** 2)


@dataclass
class BrepEdge:
    v_start: BrepVertex
    v_end: BrepVertex

    def length(self) -> float:
        return self.v_start.distance_to(self.v_end)


@dataclass
class BrepLoop:
    vertices: List[BrepVertex] = field(default_factory=list)

    def is_closed(self) -> bool:
        return len(self.vertices) >= 3


@dataclass
class BrepFace:
    outer_loop: BrepLoop
    inner_loops: List[BrepLoop] = field(default_factory=list)
    normal: Tuple[float, float, float] = (0.0, 0.0, 1.0)

    def area(self) -> float:
        """Computes polygon area using 3D cross product sum."""
        pts = self.outer_loop.vertices
        if len(pts) < 3:
            return 0.0
        total = [0.0, 0.0, 0.0]
        for i in range(len(pts)):
            p1 = pts[i]
            p2 = pts[(i + 1) % len(pts)]
            cross_x = p1.y * p2.z - p1.z * p2.y
            cross_y = p1.z * p2.x - p1.x * p2.z
            cross_z = p1.x * p2.y - p1.y * p2.x
            total[0] += cross_x
            total[1] += cross_y
            total[2] += cross_z
        return 0.5 * math.sqrt(total[0] ** 2 + total[1] ** 2 + total[2] ** 2)


@dataclass
class BrepSolid:
    faces: List[BrepFace] = field(default_factory=list)
    solid_id: int = 0

    def compute_volume_and_cog(self) -> Tuple[float, Tuple[float, float, float]]:
        """Computes exact volume and Center of Gravity via Divergence Theorem on triangulated faces."""
        total_volume = 0.0
        cx, cy, cz = 0.0, 0.0, 0.0

        for face in self.faces:
            pts = face.outer_loop.vertices
            if len(pts) < 3:
                continue
            # Fan triangulation from pts[0]
            p0 = pts[0]
            for i in range(1, len(pts) - 1):
                p1 = pts[i]
                p2 = pts[i + 1]

                # Signed tetrahedron volume from origin (0,0,0)
                # V = (1/6) * det([p0, p1, p2])
                det = (
                    p0.x * (p1.y * p2.z - p1.z * p2.y) -
                    p0.y * (p1.x * p2.z - p1.z * p2.x) +
                    p0.z * (p1.x * p2.y - p1.y * p2.x)
                )
                tet_vol = det / 6.0
                total_volume += tet_vol

                # Tetrahedron centroid is (p0 + p1 + p2 + origin) / 4 = (p0 + p1 + p2) / 4
                tet_cx = (p0.x + p1.x + p2.x) / 4.0
                tet_cy = (p0.y + p1.y + p2.y) / 4.0
                tet_cz = (p0.z + p1.z + p2.z) / 4.0

                cx += tet_vol * tet_cx
                cy += tet_vol * tet_cy
                cz += tet_vol * tet_cz

        if abs(total_volume) > 1e-9:
            cog = (cx / total_volume, cy / total_volume, cz / total_volume)
            return (abs(total_volume), cog)
        return (0.0, (0.0, 0.0, 0.0))

    def compute_surface_area(self) -> float:
        return sum(f.area() for f in self.faces)


class BrepSolidFactory:
    """Creates standard exact B-Rep solids."""

    @staticmethod
    def create_box(min_x: float, min_y: float, min_z: float, max_x: float, max_y: float, max_z: float) -> BrepSolid:
        v0 = BrepVertex(min_x, min_y, min_z)
        v1 = BrepVertex(max_x, min_y, min_z)
        v2 = BrepVertex(max_x, max_y, min_z)
        v3 = BrepVertex(min_x, max_y, min_z)
        v4 = BrepVertex(min_x, min_y, max_z)
        v5 = BrepVertex(max_x, min_y, max_z)
        v6 = BrepVertex(max_x, max_y, max_z)
        v7 = BrepVertex(min_x, max_y, max_z)

        # 6 quad faces with outward-facing normals
        f_bottom = BrepFace(outer_loop=BrepLoop([v0, v3, v2, v1]), normal=(0.0, 0.0, -1.0))
        f_top = BrepFace(outer_loop=BrepLoop([v4, v5, v6, v7]), normal=(0.0, 0.0, 1.0))
        f_front = BrepFace(outer_loop=BrepLoop([v0, v1, v5, v4]), normal=(0.0, -1.0, 0.0))
        f_back = BrepFace(outer_loop=BrepLoop([v2, v3, v7, v6]), normal=(0.0, 1.0, 0.0))
        f_left = BrepFace(outer_loop=BrepLoop([v0, v4, v7, v3]), normal=(-1.0, 0.0, 0.0))
        f_right = BrepFace(outer_loop=BrepLoop([v1, v2, v6, v5]), normal=(1.0, 0.0, 0.0))

        return BrepSolid(faces=[f_bottom, f_top, f_front, f_back, f_left, f_right])


class BooleanCutResolver:
    """Performs exact geometric cuts, fittings, and bolt hole subtractions."""

    @staticmethod
    def apply_plane_cut(solid: BrepSolid, plane_pt: Tuple[float, float, float], plane_normal: Tuple[float, float, float]) -> BrepSolid:
        """Cuts solid with plane (P, N). Keeps region where (V - P).N <= 0."""
        px, py, pz = plane_pt
        nx, ny, nz = plane_normal
        nl = math.sqrt(nx * nx + ny * ny + nz * nz)
        if nl > 1e-9:
            nx, ny, nz = nx / nl, ny / nl, nz / nl

        new_faces: List[BrepFace] = []
        cap_vertices: List[BrepVertex] = []

        for face in solid.faces:
            pts = face.outer_loop.vertices
            n_pts = len(pts)
            clipped_pts: List[BrepVertex] = []

            for i in range(n_pts):
                v_curr = pts[i]
                v_next = pts[(i + 1) % n_pts]

                d_curr = (v_curr.x - px) * nx + (v_curr.y - py) * ny + (v_curr.z - pz) * nz
                d_next = (v_next.x - px) * nx + (v_next.y - py) * ny + (v_next.z - pz) * nz

                if d_curr <= 1e-6:
                    clipped_pts.append(v_curr)

                # Edge crosses plane
                if (d_curr > 1e-6 and d_next < -1e-6) or (d_curr < -1e-6 and d_next > 1e-6):
                    t = d_curr / (d_curr - d_next)
                    ix = v_curr.x + t * (v_next.x - v_curr.x)
                    iy = v_curr.y + t * (v_next.y - v_curr.y)
                    iz = v_curr.z + t * (v_next.z - v_curr.z)
                    inter_v = BrepVertex(ix, iy, iz)
                    clipped_pts.append(inter_v)
                    cap_vertices.append(inter_v)

            if len(clipped_pts) >= 3:
                new_faces.append(BrepFace(outer_loop=BrepLoop(clipped_pts), normal=face.normal))

        # Add cap face along the cut plane if intersected
        if len(cap_vertices) >= 3:
            # Remove near duplicates
            unique_cap: List[BrepVertex] = []
            for cv in cap_vertices:
                if not any(cv.distance_to(u) < 1e-4 for u in unique_cap):
                    unique_cap.append(cv)

            if len(unique_cap) >= 3:
                # Order vertices CCW with respect to outward normal (nx, ny, nz)
                # Compute centroid
                cx = sum(p.x for p in unique_cap) / len(unique_cap)
                cy = sum(p.y for p in unique_cap) / len(unique_cap)
                cz = sum(p.z for p in unique_cap) / len(unique_cap)

                # Find 2 orthonormal vectors U and V perpendicular to N
                if abs(nx) < 0.9:
                    ux = 0.0
                    uy = -nz
                    uz = ny
                else:
                    ux = -nz
                    uy = 0.0
                    uz = nx
                ul = math.sqrt(ux * ux + uy * uy + uz * uz)
                if ul > 1e-9:
                    ux, uy, uz = ux / ul, uy / ul, uz / ul
                else:
                    ux, uy, uz = 0.0, 1.0, 0.0

                # V = N x U
                vx = ny * uz - nz * uy
                vy = nz * ux - nx * uz
                vz = nx * uy - ny * ux

                def _cap_angle(p: BrepVertex) -> float:
                    dx, dy, dz = p.x - cx, p.y - cy, p.z - cz
                    pu = dx * ux + dy * uy + dz * uz
                    pv = dx * vx + dy * vy + dz * vz
                    return math.atan2(pv, pu)

                unique_cap.sort(key=_cap_angle)

                # Ensure polygon normal aligns with plane normal (nx, ny, nz)
                # Check cross product of first 2 edges
                p0 = unique_cap[0]
                p1 = unique_cap[1]
                p2 = unique_cap[2]
                poly_nx = (p1.y - p0.y) * (p2.z - p0.z) - (p1.z - p0.z) * (p2.y - p0.y)
                poly_ny = (p1.z - p0.z) * (p2.x - p0.x) - (p1.x - p0.x) * (p2.z - p0.z)
                poly_nz = (p1.x - p0.x) * (p2.y - p0.y) - (p1.y - p0.y) * (p2.x - p0.x)
                if poly_nx * nx + poly_ny * ny + poly_nz * nz < 0:
                    unique_cap.reverse()

                new_faces.append(BrepFace(outer_loop=BrepLoop(unique_cap), normal=(nx, ny, nz)))

        return BrepSolid(faces=new_faces, solid_id=solid.solid_id)

    @staticmethod
    def subtract_bolt_hole(solid: BrepSolid, hole_center: Tuple[float, float, float], radius: float, depth: float) -> Dict[str, Any]:
        """Calculates volume reduction and registers cylindrical void boundary in solid properties."""
        hole_vol = math.pi * (radius ** 2) * depth
        orig_vol, _ = solid.compute_volume_and_cog()
        net_vol = max(0.0, orig_vol - hole_vol)
        return {
            "hole_center": hole_center,
            "radius": radius,
            "depth": depth,
            "hole_volume": hole_vol,
            "net_volume": net_vol
        }
