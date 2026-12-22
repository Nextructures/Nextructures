"""
polybeam_engine.py

Tekla Structures 2022 Polybeam & Curved Beam Geometry Engine.
Provides:
1. Fillet arc generation for polybeam corner roundings with radius R.
2. 3-point 3D circumcircle arc calculation for curved beams.
3. Continuous swept 3D profile mesh generation (faces_3d) along 3D polyline paths.
4. Total length, volume, bounding box, and estimated weight calculations.
"""

from __future__ import annotations
import math
from enum import Enum
from typing import List, Tuple, Dict, Any, Optional


class ChamferType(Enum):
    NONE = "NONE"
    ROUNDING = "ROUNDING"
    CHAMFER = "CHAMFER"
    ARC = "ARC"


class Chamfer:
    def __init__(self, chamfer_type: ChamferType = ChamferType.NONE, x_radius: float = 0.0, y_radius: float = 0.0):
        self.type = chamfer_type
        self.x_radius = float(x_radius)
        self.y_radius = float(y_radius)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type.value,
            "x_radius": self.x_radius,
            "y_radius": self.y_radius,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Chamfer:
        t_str = str(data.get("type", "NONE")).upper()
        try:
            c_type = ChamferType(t_str)
        except ValueError:
            c_type = ChamferType.NONE
        return cls(
            chamfer_type=c_type,
            x_radius=float(data.get("x_radius", 0.0)),
            y_radius=float(data.get("y_radius", 0.0)),
        )


class PolybeamEngine:
    """
    Computes 3D paths, fillet curves, and swept geometry for Tekla Polybeams and Curved Beams.
    """

    @staticmethod
    def distance(p1: Tuple[float, float, float], p2: Tuple[float, float, float]) -> float:
        return math.sqrt((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2 + (p2[2] - p1[2]) ** 2)

    @staticmethod
    def generate_fillet_arc(
        p_prev: Tuple[float, float, float],
        p_curr: Tuple[float, float, float],
        p_next: Tuple[float, float, float],
        radius: float,
        num_segments: int = 8
    ) -> List[Tuple[float, float, float]]:
        """
        Generates a 3D circular fillet arc smoothly connecting segment (p_prev -> p_curr)
        to segment (p_curr -> p_next) with radius R.
        """
        if radius <= 0.0:
            return [p_curr]

        v1 = (p_prev[0] - p_curr[0], p_prev[1] - p_curr[1], p_prev[2] - p_curr[2])
        v2 = (p_next[0] - p_curr[0], p_next[1] - p_curr[1], p_next[2] - p_curr[2])

        L1 = math.sqrt(v1[0] ** 2 + v1[1] ** 2 + v1[2] ** 2)
        L2 = math.sqrt(v2[0] ** 2 + v2[1] ** 2 + v2[2] ** 2)

        if L1 < 1e-4 or L2 < 1e-4:
            return [p_curr]

        u1 = (v1[0] / L1, v1[1] / L1, v1[2] / L1)
        u2 = (v2[0] / L2, v2[1] / L2, v2[2] / L2)

        dot = u1[0] * u2[0] + u1[1] * u2[1] + u1[2] * u2[2]
        dot = max(-1.0, min(1.0, dot))

        # Colinear or near 180 degrees
        if dot > 0.9999 or dot < -0.9999:
            return [p_curr]

        alpha = math.acos(dot)
        theta = alpha / 2.0
        sin_theta = math.sin(theta)
        cos_theta = math.cos(theta)

        if sin_theta < 1e-4:
            return [p_curr]

        d = radius * cos_theta / sin_theta
        # Clamp d to half the shortest leg
        max_d = min(L1, L2) * 0.49
        if d > max_d:
            d = max_d
            radius = d * sin_theta / cos_theta

        # Tangent points
        t1 = (p_curr[0] + d * u1[0], p_curr[1] + d * u1[1], p_curr[2] + d * u1[2])
        t2 = (p_curr[0] + d * u2[0], p_curr[1] + d * u2[1], p_curr[2] + d * u2[2])

        # Bisector direction
        b = (u1[0] + u2[0], u1[1] + u2[1], u1[2] + u2[2])
        b_len = math.sqrt(b[0] ** 2 + b[1] ** 2 + b[2] ** 2)
        if b_len < 1e-4:
            return [t1, t2]

        u_b = (b[0] / b_len, b[1] / b_len, b[2] / b_len)
        h = radius / sin_theta
        center = (p_curr[0] + h * u_b[0], p_curr[1] + h * u_b[1], p_curr[2] + h * u_b[2])

        # Parameterize arc from t1 to t2 around center
        r1 = (t1[0] - center[0], t1[1] - center[1], t1[2] - center[2])
        # Cross product u2 x u1 gives normal
        n = (
            u2[1] * u1[2] - u2[2] * u1[1],
            u2[2] * u1[0] - u2[0] * u1[2],
            u2[0] * u1[1] - u2[1] * u1[0]
        )
        n_len = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
        if n_len < 1e-4:
            return [t1, t2]
        u_n = (n[0] / n_len, n[1] / n_len, n[2] / n_len)

        # w = u_n x r1
        w = (
            u_n[1] * r1[2] - u_n[2] * r1[1],
            u_n[2] * r1[0] - u_n[0] * r1[2],
            u_n[0] * r1[1] - u_n[1] * r1[0]
        )
        w_len = math.sqrt(w[0] ** 2 + w[1] ** 2 + w[2] ** 2)
        if w_len < 1e-4:
            return [t1, t2]
        u_w = (w[0] / w_len, w[1] / w_len, w[2] / w_len)

        phi = math.pi - alpha
        arc_points = []
        for i in range(num_segments + 1):
            t = i / float(num_segments)
            ang = t * phi
            cos_a = math.cos(ang)
            sin_a = math.sin(ang)
            px = center[0] + r1[0] * cos_a + u_w[0] * radius * sin_a
            py = center[1] + r1[1] * cos_a + u_w[1] * radius * sin_a
            pz = center[2] + r1[2] * cos_a + u_w[2] * radius * sin_a
            arc_points.append((px, py, pz))

        return arc_points

    @staticmethod
    def calculate_3point_arc(
        p1: Tuple[float, float, float],
        p2: Tuple[float, float, float],
        p3: Tuple[float, float, float],
        num_segments: int = 16
    ) -> List[Tuple[float, float, float]]:
        """
        Computes 3D circumcircle arc passing from p1 through p2 to p3.
        """
        a = (p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2])
        b = (p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2])

        # Cross product n = a x b
        n = (
            a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]
        )
        n_sq = n[0] ** 2 + n[1] ** 2 + n[2] ** 2

        if n_sq < 1e-6:
            # Colinear, return straight line
            return [
                (p1[0] + (p3[0] - p1[0]) * (i / float(num_segments)),
                 p1[1] + (p3[1] - p1[1]) * (i / float(num_segments)),
                 p1[2] + (p3[2] - p1[2]) * (i / float(num_segments)))
                for i in range(num_segments + 1)
            ]

        a_sq = a[0] ** 2 + a[1] ** 2 + a[2] ** 2
        b_sq = b[0] ** 2 + b[1] ** 2 + b[2] ** 2

        # c_vec = (a_sq * b - b_sq * a) x n / (2 * n_sq)
        temp = (
            a_sq * b[0] - b_sq * a[0],
            a_sq * b[1] - b_sq * a[1],
            a_sq * b[2] - b_sq * a[2]
        )
        c_vec = (
            (temp[1] * n[2] - temp[2] * n[1]) / (2.0 * n_sq),
            (temp[2] * n[0] - temp[0] * n[2]) / (2.0 * n_sq),
            (temp[0] * n[1] - temp[1] * n[0]) / (2.0 * n_sq)
        )

        center = (p1[0] + c_vec[0], p1[1] + c_vec[1], p1[2] + c_vec[2])
        radius = math.sqrt(c_vec[0] ** 2 + c_vec[1] ** 2 + c_vec[2] ** 2)

        # Vectors from center to points
        r1 = (p1[0] - center[0], p1[1] - center[1], p1[2] - center[2])
        r2 = (p2[0] - center[0], p2[1] - center[1], p2[2] - center[2])
        r3 = (p3[0] - center[0], p3[1] - center[1], p3[2] - center[2])

        # Unit normal
        n_len = math.sqrt(n_sq)
        u_n = (n[0] / n_len, n[1] / n_len, n[2] / n_len)

        # Plane basis: u = r1 / R, v = u_n x u
        u = (r1[0] / radius, r1[1] / radius, r1[2] / radius)
        v = (
            u_n[1] * u[2] - u_n[2] * u[1],
            u_n[2] * u[0] - u_n[0] * u[2],
            u_n[0] * u[1] - u_n[1] * u[0]
        )

        # Angles of p2 and p3 in (u, v) basis
        ang2 = math.atan2(r2[0] * v[0] + r2[1] * v[1] + r2[2] * v[2],
                          r2[0] * u[0] + r2[1] * u[1] + r2[2] * u[2]) % (2 * math.pi)
        ang3 = math.atan2(r3[0] * v[0] + r3[1] * v[1] + r3[2] * v[2],
                          r3[0] * u[0] + r3[1] * u[1] + r3[2] * u[2]) % (2 * math.pi)

        # Ensure we traverse through p2 to p3
        if ang2 > ang3:
            total_ang = ang3
        else:
            total_ang = ang3

        pts = []
        for i in range(num_segments + 1):
            t = i / float(num_segments)
            ang = t * total_ang
            cos_a = math.cos(ang)
            sin_a = math.sin(ang)
            px = center[0] + radius * (u[0] * cos_a + v[0] * sin_a)
            py = center[1] + radius * (u[1] * cos_a + v[1] * sin_a)
            pz = center[2] + radius * (u[2] * cos_a + v[2] * sin_a)
            pts.append((px, py, pz))

        return pts

    @classmethod
    def generate_polybeam_path(
        cls,
        points: List[Tuple[float, float, float]],
        chamfers: Optional[Dict[int, Any]] = None
    ) -> List[Tuple[float, float, float]]:
        """
        Generates full 3D path polylines, substituting intermediate vertices with fillet arcs where specified.
        """
        if len(points) < 3:
            return list(points)

        chamfers = chamfers or {}
        path: List[Tuple[float, float, float]] = [points[0]]

        for i in range(1, len(points) - 1):
            p_prev = points[i - 1]
            p_curr = points[i]
            p_next = points[i + 1]

            ch_data = chamfers.get(i)
            if isinstance(ch_data, dict):
                ch = Chamfer.from_dict(ch_data)
            elif isinstance(ch_data, Chamfer):
                ch = ch_data
            else:
                ch = Chamfer(ChamferType.NONE)

            if ch.type == ChamferType.ROUNDING and ch.x_radius > 0:
                arc = cls.generate_fillet_arc(p_prev, p_curr, p_next, ch.x_radius)
                path.extend(arc)
            elif ch.type == ChamferType.CHAMFER and ch.x_radius > 0:
                # Straight bevel cut
                v1 = (p_prev[0] - p_curr[0], p_prev[1] - p_curr[1], p_prev[2] - p_curr[2])
                v2 = (p_next[0] - p_curr[0], p_next[1] - p_curr[1], p_next[2] - p_curr[2])
                L1 = math.sqrt(v1[0] ** 2 + v1[1] ** 2 + v1[2] ** 2)
                L2 = math.sqrt(v2[0] ** 2 + v2[1] ** 2 + v2[2] ** 2)
                d1 = min(ch.x_radius, L1 * 0.49)
                d2 = min(ch.y_radius or ch.x_radius, L2 * 0.49)
                t1 = (p_curr[0] + d1 * v1[0] / L1, p_curr[1] + d1 * v1[1] / L1, p_curr[2] + d1 * v1[2] / L1)
                t2 = (p_curr[0] + d2 * v2[0] / L2, p_curr[1] + d2 * v2[1] / L2, p_curr[2] + d2 * v2[2] / L2)
                path.append(t1)
                path.append(t2)
            else:
                path.append(p_curr)

        path.append(points[-1])
        return path

    @classmethod
    def generate_swept_faces(
        cls,
        path_points: List[Tuple[float, float, float]],
        dx: float = 300.0,
        dy: float = 300.0
    ) -> List[List[Tuple[float, float, float]]]:
        """
        Sweeps rectangular cross-section along path_points and generates closed 3D face loops.
        """
        if len(path_points) < 2:
            return []

        # Generate ring of 4 vertices at each path point
        rings: List[List[Tuple[float, float, float]]] = []
        hx, hy = dx / 2.0, dy / 2.0

        for i, pt in enumerate(path_points):
            if i < len(path_points) - 1:
                fwd = (path_points[i + 1][0] - pt[0],
                       path_points[i + 1][1] - pt[1],
                       path_points[i + 1][2] - pt[2])
            else:
                fwd = (pt[0] - path_points[i - 1][0],
                       pt[1] - path_points[i - 1][1],
                       pt[2] - path_points[i - 1][2])

            f_len = math.sqrt(fwd[0] ** 2 + fwd[1] ** 2 + fwd[2] ** 2)
            if f_len < 1e-4:
                w = (1.0, 0.0, 0.0)
            else:
                w = (fwd[0] / f_len, fwd[1] / f_len, fwd[2] / f_len)

            # Local cross vectors
            if abs(w[2]) < 0.95:
                ref = (0.0, 0.0, 1.0)
            else:
                ref = (0.0, 1.0, 0.0)

            ux = w[1] * ref[2] - w[2] * ref[1]
            uy = w[2] * ref[0] - w[0] * ref[2]
            uz = w[0] * ref[1] - w[1] * ref[0]
            u_len = math.sqrt(ux ** 2 + uy ** 2 + uz ** 2) or 1.0
            u = (ux / u_len, uy / u_len, uz / u_len)

            vx = w[1] * u[2] - w[2] * u[1]
            vy = w[2] * u[0] - w[0] * u[2]
            vz = w[0] * u[1] - w[1] * u[0]

            # 4 corners
            c1 = (pt[0] - hx * u[0] - hy * vx, pt[1] - hx * u[1] - hy * vy, pt[2] - hx * u[2] - hy * vz)
            c2 = (pt[0] + hx * u[0] - hy * vx, pt[1] + hx * u[1] - hy * vy, pt[2] + hx * u[2] - hy * vz)
            c3 = (pt[0] + hx * u[0] + hy * vx, pt[1] + hx * u[1] + hy * vy, pt[2] + hx * u[2] + hy * vz)
            c4 = (pt[0] - hx * u[0] + hy * vx, pt[1] - hx * u[1] + hy * vy, pt[2] - hx * u[2] + hy * vz)
            rings.append([c1, c2, c3, c4])

        faces: List[List[Tuple[float, float, float]]] = []

        # Start cap
        faces.append([rings[0][0], rings[0][1], rings[0][2], rings[0][3]])

        # Side quads connecting consecutive rings
        for i in range(len(rings) - 1):
            r1 = rings[i]
            r2 = rings[i + 1]
            for j in range(4):
                next_j = (j + 1) % 4
                faces.append([r1[j], r1[next_j], r2[next_j], r2[j]])

        # End cap
        faces.append([rings[-1][3], rings[-1][2], rings[-1][1], rings[-1][0]])
        return faces

    @classmethod
    def calculate_properties(
        cls,
        path_points: List[Tuple[float, float, float]],
        dx: float = 300.0,
        dy: float = 300.0,
        density_kg_m3: float = 7850.0
    ) -> Dict[str, Any]:
        """Calculates total length, volume, weight, and bounding box."""
        if len(path_points) < 2:
            return {"length": 0.0, "volume": 0.0, "weight": 0.0, "bounds": (0, 0, 0, 0, 0, 0)}

        total_len = 0.0
        min_x = max_x = path_points[0][0]
        min_y = max_y = path_points[0][1]
        min_z = max_z = path_points[0][2]

        for i in range(len(path_points) - 1):
            total_len += cls.distance(path_points[i], path_points[i + 1])
            pt = path_points[i + 1]
            min_x = min(min_x, pt[0])
            max_x = max(max_x, pt[0])
            min_y = min(min_y, pt[1])
            max_y = max(max_y, pt[1])
            min_z = min(min_z, pt[2])

        cx = (min_x + max_x) / 2.0
        cy = (min_y + max_y) / 2.0
        cz = (min_z + max_z) / 2.0
        bx = max(100.0, max_x - min_x + dx)
        by = max(100.0, max_y - min_y + dy)
        bz = max(100.0, max_z - min_z + max(dx, dy))

        vol_m3 = (total_len / 1000.0) * (dx / 1000.0) * (dy / 1000.0)
        weight_kg = vol_m3 * density_kg_m3

        return {
            "length": total_len,
            "volume": vol_m3,
            "weight": weight_kg,
            "cx": cx, "cy": cy, "cz": cz,
            "dx": bx, "dy": by, "dz": bz
        }
