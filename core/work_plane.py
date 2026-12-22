"""
core/work_plane.py

Tekla Structures 2022-grade 3D Work Plane (Local Coordinate System U, V, W).
Enables modeling on sloped rafters, skewed purlins, faceted trusses, and arbitrary 3D planes.
Provides forward (local to global) and inverse (global to local) transformations,
ray-plane intersections, and interactive 3-point plane definition.
"""

from __future__ import annotations
import math
from typing import Tuple, Optional, List, Dict, Any


class WorkPlane:
    """
    Local Coordinate System (U, V, W) defined by an origin and orthonormal basis.
    - U: Local X-axis direction
    - V: Local Y-axis direction (lies in the defined work plane)
    - W: Local Z-axis normal to the work plane (U x V)
    """

    def __init__(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        u_axis: Tuple[float, float, float] = (1.0, 0.0, 0.0),
        v_axis: Tuple[float, float, float] = (0.0, 1.0, 0.0),
        w_normal: Tuple[float, float, float] = (0.0, 0.0, 1.0),
        name: str = "Global World Plane"
    ) -> None:
        self.origin = tuple(float(c) for c in origin)
        self.u_axis = tuple(float(c) for c in u_axis)
        self.v_axis = tuple(float(c) for c in v_axis)
        self.w_normal = tuple(float(c) for c in w_normal)
        self.name = name

    @classmethod
    def global_plane(cls) -> WorkPlane:
        """Standard global Cartesian coordinate system (Z up)."""
        return cls(
            origin=(0.0, 0.0, 0.0),
            u_axis=(1.0, 0.0, 0.0),
            v_axis=(0.0, 1.0, 0.0),
            w_normal=(0.0, 0.0, 1.0),
            name="Global World Plane"
        )

    @classmethod
    def from_3_points(
        cls,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        p2: Tuple[float, float, float],
        name: str = "Custom Work Plane"
    ) -> WorkPlane:
        """
        Constructs an orthonormal Work Plane from 3 non-collinear points:
        - p0: Origin of local coordinate system
        - p1: Point along positive local U-axis
        - p2: Point in positive local V half-plane (defines plane orientation)
        """
        # Vector U along P0 -> P1
        ux = float(p1[0] - p0[0])
        uy = float(p1[1] - p0[1])
        uz = float(p1[2] - p0[2])
        len_u = math.sqrt(ux * ux + uy * uy + uz * uz)
        if len_u < 1e-6:
            raise ValueError("Point 1 must be distinct from Point 0 to define U axis.")
        ux, uy, uz = ux / len_u, uy / len_u, uz / len_u

        # Vector from P0 -> P2
        vx0 = float(p2[0] - p0[0])
        vy0 = float(p2[1] - p0[1])
        vz0 = float(p2[2] - p0[2])

        # Normal vector W = U x (P2 - P0)
        wx = uy * vz0 - uz * vy0
        wy = uz * vx0 - ux * vz0
        wz = ux * vy0 - uy * vx0
        len_w = math.sqrt(wx * wx + wy * wy + wz * wz)
        if len_w < 1e-6:
            raise ValueError("Point 2 is collinear with Point 0 and Point 1.")
        wx, wy, wz = wx / len_w, wy / len_w, wz / len_w

        # Orthonormal V = W x U
        vx = wy * uz - wz * uy
        vy = wz * ux - wx * uz
        vz = wx * uy - wy * ux
        len_v = math.sqrt(vx * vx + vy * vy + vz * vz)
        vx, vy, vz = vx / len_v, vy / len_v, vz / len_v

        return cls(
            origin=(float(p0[0]), float(p0[1]), float(p0[2])),
            u_axis=(ux, uy, uz),
            v_axis=(vx, vy, vz),
            w_normal=(wx, wy, wz),
            name=name
        )

    @property
    def is_global(self) -> bool:
        """Checks if this work plane is identical to the global coordinate system."""
        eps = 1e-5
        orig_zero = all(abs(c) < eps for c in self.origin)
        u_standard = abs(self.u_axis[0] - 1.0) < eps and abs(self.u_axis[1]) < eps and abs(self.u_axis[2]) < eps
        v_standard = abs(self.v_axis[0]) < eps and abs(self.v_axis[1] - 1.0) < eps and abs(self.v_axis[2]) < eps
        w_standard = abs(self.w_normal[0]) < eps and abs(self.w_normal[1]) < eps and abs(self.w_normal[2] - 1.0) < eps
        return orig_zero and u_standard and v_standard and w_standard

    def to_local(self, x: float, y: float, z: float) -> Tuple[float, float, float]:
        """
        Transforms global coordinates (X, Y, Z) to local Work Plane coordinates (U, V, W).
        """
        dx = x - self.origin[0]
        dy = y - self.origin[1]
        dz = z - self.origin[2]

        u = dx * self.u_axis[0] + dy * self.u_axis[1] + dz * self.u_axis[2]
        v = dx * self.v_axis[0] + dy * self.v_axis[1] + dz * self.v_axis[2]
        w = dx * self.w_normal[0] + dy * self.w_normal[1] + dz * self.w_normal[2]
        return (u, v, w)

    def to_global(self, u: float, v: float, w: float = 0.0) -> Tuple[float, float, float]:
        """
        Transforms local Work Plane coordinates (U, V, W) to global coordinates (X, Y, Z).
        """
        x = self.origin[0] + u * self.u_axis[0] + v * self.v_axis[0] + w * self.w_normal[0]
        y = self.origin[1] + u * self.u_axis[1] + v * self.v_axis[1] + w * self.w_normal[1]
        z = self.origin[2] + u * self.u_axis[2] + v * self.v_axis[2] + w * self.w_normal[2]
        return (x, y, z)

    def project_to_work_plane(self, x: float, y: float, z: float) -> Tuple[float, float, float]:
        """
        Projects an arbitrary global 3D point orthogonally onto the Work Plane (W=0)
        and returns the point in global coordinates.
        """
        u, v, _ = self.to_local(x, y, z)
        return self.to_global(u, v, 0.0)

    def ray_plane_intersection(
        self,
        ray_origin: Tuple[float, float, float],
        ray_dir: Tuple[float, float, float]
    ) -> Optional[Tuple[float, float, float]]:
        """
        Calculates intersection of a 3D ray with this work plane (W=0).
        Returns global (X, Y, Z) intersection point or None if ray is parallel.
        """
        # Plane equation: (P - Origin) . W = 0
        denom = (
            ray_dir[0] * self.w_normal[0] +
            ray_dir[1] * self.w_normal[1] +
            ray_dir[2] * self.w_normal[2]
        )
        if abs(denom) < 1e-8:
            return None  # Ray parallel to work plane

        num = (
            (self.origin[0] - ray_origin[0]) * self.w_normal[0] +
            (self.origin[1] - ray_origin[1]) * self.w_normal[1] +
            (self.origin[2] - ray_origin[2]) * self.w_normal[2]
        )
        t = num / denom
        return (
            ray_origin[0] + t * ray_dir[0],
            ray_origin[1] + t * ray_dir[1],
            ray_origin[2] + t * ray_dir[2]
        )

    def get_grid_lines_3d(
        self,
        u_range: Tuple[float, float] = (-6000.0, 6000.0),
        v_range: Tuple[float, float] = (-6000.0, 6000.0),
        step: float = 1000.0
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D grid line segments for rendering the local Work Plane grid in the viewport.
        """
        lines = []
        u_min, u_max = u_range
        v_min, v_max = v_range

        # Lines along U (varying V)
        v = v_min
        while v <= v_max + 1e-4:
            p_start = self.to_global(u_min, v, 0.0)
            p_end = self.to_global(u_max, v, 0.0)
            lines.append({
                "start": p_start,
                "end": p_end,
                "direction": "U",
                "is_major": abs(v) < 1e-4
            })
            v += step

        # Lines along V (varying U)
        u = u_min
        while u <= u_max + 1e-4:
            p_start = self.to_global(u, v_min, 0.0)
            p_end = self.to_global(u, v_max, 0.0)
            lines.append({
                "start": p_start,
                "end": p_end,
                "direction": "V",
                "is_major": abs(u) < 1e-4
            })
            u += step

        return lines
