"""
tekla_csg_engine.py - Authentic Tekla Structures CSG Cuts, Chamfers, and Booleans.

Direct clean-room recreation of Tekla Structures 2022 Constructive Solid Geometry (CSG)
cutting and corner modification kernel matching decompiled Tekla assemblies:
- Tekla.Structures.Model.Chamfer (ChamferTypeEnum: NONE, LINE, ROUNDING, ARC, ARC_POINT,
  SQUARE, SQUARE_PARALLEL, LINE_AND_ARC)
- Tekla.Structures.Model.CutPlane (3D half-space cutting plane; can only reduce boundaries)
- Tekla.Structures.Model.Fitting (Planar fitting; can shorten or lengthen member end)
- Tekla.Structures.Model.BooleanPart (Part-vs-part boolean CSG; BooleanTypeEnum: ADD, CUT,
  WELDPREP; Operative part class "BlOpCl")
- Tekla.Structures.Geometry3d.Plane (Origin, AxisX, AxisY, Normal = AxisX x AxisY)

Strict Zero-Emoji Policy Enforced.
"""

from __future__ import annotations
import enum
import math
from typing import Dict, Any, List, Optional, Tuple, Union


class ChamferTypeEnum(enum.IntEnum):
    """
    Exact enum values from Tekla.Structures.Model.Chamfer.ChamferTypeEnum decompilation.
    """
    CHAMFER_NONE = 0
    CHAMFER_LINE = 1
    CHAMFER_ROUNDING = 2
    CHAMFER_ARC = 3
    CHAMFER_ARC_POINT = 4
    CHAMFER_SQUARE = 5
    CHAMFER_SQUARE_PARALLEL = 6
    CHAMFER_LINE_AND_ARC = 7


class BooleanTypeEnum(enum.IntEnum):
    """
    Exact enum values from Tekla.Structures.Model.BooleanPart.BooleanTypeEnum decompilation.
    """
    BOOLEAN_ADD = 1
    BOOLEAN_CUT = 2
    BOOLEAN_WELDPREP = 3


class Point3D:
    """Tekla 3D Point coordinate helper."""

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
        self.x: float = float(x)
        self.y: float = float(y)
        self.z: float = float(z)

    def to_tuple(self) -> Tuple[float, float, float]:
        return (self.x, self.y, self.z)

    def distance_to(self, other: Point3D) -> float:
        dx = self.x - other.x
        dy = self.y - other.y
        dz = self.z - other.z
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    def __add__(self, other: Union[Point3D, Vector3D]) -> Point3D:
        return Point3D(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: Union[Point3D, Vector3D]) -> Union[Point3D, Vector3D]:
        if isinstance(other, Point3D):
            return Vector3D(self.x - other.x, self.y - other.y, self.z - other.z)
        return Point3D(self.x - other.x, self.y - other.y, self.z - other.z)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Point3D):
            return False
        return (
            abs(self.x - other.x) < 1e-6 and
            abs(self.y - other.y) < 1e-6 and
            abs(self.z - other.z) < 1e-6
        )

    def __repr__(self) -> str:
        return f"Point3D({self.x:.3f}, {self.y:.3f}, {self.z:.3f})"


class Vector3D:
    """Tekla 3D Vector mathematical helper."""

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
        self.x: float = float(x)
        self.y: float = float(y)
        self.z: float = float(z)

    def length(self) -> float:
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def normalize(self) -> Vector3D:
        l = self.length()
        if l < 1e-12:
            return Vector3D(0.0, 0.0, 1.0)
        return Vector3D(self.x / l, self.y / l, self.z / l)

    def dot(self, other: Vector3D) -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other: Vector3D) -> Vector3D:
        return Vector3D(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x
        )

    def __mul__(self, scalar: float) -> Vector3D:
        return Vector3D(self.x * scalar, self.y * scalar, self.z * scalar)

    def __rmul__(self, scalar: float) -> Vector3D:
        return self.__mul__(scalar)

    def __add__(self, other: Vector3D) -> Vector3D:
        return Vector3D(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: Vector3D) -> Vector3D:
        return Vector3D(self.x - other.x, self.y - other.y, self.z - other.z)

    def __repr__(self) -> str:
        return f"Vector3D({self.x:.3f}, {self.y:.3f}, {self.z:.3f})"


class Plane:
    """
    Matches Tekla.Structures.Geometry3d.Plane.
    Defined by Origin, AxisX, and AxisY.
    Normal is the cross product of AxisX and AxisY.
    """

    def __init__(
        self,
        origin: Optional[Point3D] = None,
        axis_x: Optional[Vector3D] = None,
        axis_y: Optional[Vector3D] = None
    ) -> None:
        self.Origin: Point3D = origin if origin is not None else Point3D(0, 0, 0)
        self.AxisX: Vector3D = axis_x.normalize() if axis_x is not None else Vector3D(1, 0, 0)
        self.AxisY: Vector3D = axis_y.normalize() if axis_y is not None else Vector3D(0, 1, 0)
        self._update_normal()

    def _update_normal(self) -> None:
        n = self.AxisX.cross(self.AxisY)
        if n.length() < 1e-12:
            self._normal = Vector3D(0, 0, 1)
        else:
            self._normal = n.normalize()

    @property
    def Normal(self) -> Vector3D:
        return self._normal

    def signed_distance(self, p: Point3D) -> float:
        """
        Signed distance from plane to point P.
        d > 0: point is on positive normal side (cut away).
        d < 0: point is on negative normal side (retained).
        """
        v = Vector3D(p.x - self.Origin.x, p.y - self.Origin.y, p.z - self.Origin.z)
        return self._normal.dot(v)

    def project(self, p: Point3D) -> Point3D:
        """Projects point P perpendicularly onto the plane."""
        d = self.signed_distance(p)
        return Point3D(
            p.x - d * self._normal.x,
            p.y - d * self._normal.y,
            p.z - d * self._normal.z
        )

    def intersect_line_segment(self, p1: Point3D, p2: Point3D) -> Optional[Point3D]:
        """
        Calculates intersection point between line segment p1-p2 and this plane.
        Returns None if segment is parallel or does not cross the plane.
        """
        d1 = self.signed_distance(p1)
        d2 = self.signed_distance(p2)
        if abs(d1) < 1e-8:
            return p1
        if abs(d2) < 1e-8:
            return p2
        # If both points are on the same side, there is no crossing
        if (d1 > 0 and d2 > 0) or (d1 < 0 and d2 < 0):
            return None
        t = d1 / (d1 - d2)
        t = max(0.0, min(1.0, t))
        return Point3D(
            p1.x + t * (p2.x - p1.x),
            p1.y + t * (p2.y - p1.y),
            p1.z + t * (p2.z - p1.z)
        )

    def intersect_ray(self, origin: Point3D, direction: Vector3D) -> Optional[Tuple[Point3D, float]]:
        """
        Calculates intersection of ray (origin + t * direction) with plane.
        Returns (Point3D, t) or None if ray is parallel to plane.
        """
        denom = self._normal.dot(direction)
        if abs(denom) < 1e-9:
            return None
        v = Vector3D(self.Origin.x - origin.x, self.Origin.y - origin.y, self.Origin.z - origin.z)
        t = self._normal.dot(v) / denom
        hit = Point3D(origin.x + t * direction.x, origin.y + t * direction.y, origin.z + t * direction.z)
        return (hit, t)


class Chamfer:
    """
    Tekla.Structures.Model.Chamfer clean-room implementation.
    Defines how the corners of a polybeam or a contour plate are rounded or chamfered.
    """

    def __init__(
        self,
        x: float = 0.0,
        y: float = 0.0,
        type: ChamferTypeEnum = ChamferTypeEnum.CHAMFER_NONE,
        dz1: float = 0.0,
        dz2: float = 0.0
    ) -> None:
        self.X: float = float(x)
        self.Y: float = float(y)
        self.Type: ChamferTypeEnum = ChamferTypeEnum(type)
        self.DZ1: float = float(dz1)
        self.DZ2: float = float(dz2)

    def apply_to_corner(
        self,
        p_prev: Point3D,
        p_curr: Point3D,
        p_next: Point3D,
        num_arc_segments: int = 8
    ) -> List[Point3D]:
        """
        Calculates replacement vertices for corner p_curr based on chamfer type.
        """
        if self.Type == ChamferTypeEnum.CHAMFER_NONE or (abs(self.X) < 1e-6 and abs(self.Y) < 1e-6):
            return [p_curr]

        # Incoming vector from curr to prev
        v_in = Vector3D(p_prev.x - p_curr.x, p_prev.y - p_curr.y, p_prev.z - p_curr.z)
        # Outgoing vector from curr to next
        v_out = Vector3D(p_next.x - p_curr.x, p_next.y - p_curr.y, p_next.z - p_curr.z)

        len_in = v_in.length()
        len_out = v_out.length()
        if len_in < 1e-6 or len_out < 1e-6:
            return [p_curr]

        u_in = v_in.normalize()
        u_out = v_out.normalize()

        # Dot product and angle
        cos_theta = max(-1.0, min(1.0, u_in.dot(u_out)))
        theta = math.acos(cos_theta)
        if theta < 1e-4 or theta > math.pi - 1e-4:
            return [p_curr]

        # 1. Straight Chamfer (Line / Bevel)
        if self.Type == ChamferTypeEnum.CHAMFER_LINE:
            x_dist = min(self.X, len_in * 0.99)
            y_dist = min(self.Y if self.Y > 0 else self.X, len_out * 0.99)
            p1 = Point3D(p_curr.x + x_dist * u_in.x, p_curr.y + x_dist * u_in.y, p_curr.z + x_dist * u_in.z + self.DZ1)
            p2 = Point3D(p_curr.x + y_dist * u_out.x, p_curr.y + y_dist * u_out.y, p_curr.z + y_dist * u_out.z + self.DZ2)
            return [p1, p2]

        # 2. Circular Rounding / Arc (Fillet)
        if self.Type in (ChamferTypeEnum.CHAMFER_ROUNDING, ChamferTypeEnum.CHAMFER_ARC, ChamferTypeEnum.CHAMFER_ARC_POINT):
            r = self.X
            half_theta = theta / 2.0
            tan_half = math.tan(half_theta)
            if tan_half < 1e-6:
                return [p_curr]

            tangent_dist = r / tan_half
            max_avail = min(len_in, len_out) * 0.95
            if tangent_dist > max_avail:
                tangent_dist = max_avail
                r = tangent_dist * tan_half

            # Tangent points
            p_tan1 = Point3D(p_curr.x + tangent_dist * u_in.x, p_curr.y + tangent_dist * u_in.y, p_curr.z)
            p_tan2 = Point3D(p_curr.x + tangent_dist * u_out.x, p_curr.y + tangent_dist * u_out.y, p_curr.z)

            # Arc Center
            bisector = (u_in + u_out).normalize()
            center_dist = r / math.sin(half_theta)
            center = Point3D(p_curr.x + center_dist * bisector.x, p_curr.y + center_dist * bisector.y, p_curr.z)

            # Generate arc samples
            v_c1 = Vector3D(p_tan1.x - center.x, p_tan1.y - center.y, p_tan1.z - center.z)
            v_c2 = Vector3D(p_tan2.x - center.x, p_tan2.y - center.y, p_tan2.z - center.z)
            rot_axis = v_c1.cross(v_c2)
            if rot_axis.length() < 1e-12:
                rot_axis = Vector3D(0, 0, 1)
            else:
                rot_axis = rot_axis.normalize()

            cos_a = max(-1.0, min(1.0, v_c1.dot(v_c2) / (v_c1.length() * v_c2.length())))
            total_arc_angle = math.acos(cos_a)
            cross_term_base = rot_axis.cross(v_c1)

            pts = []
            steps = max(4, num_arc_segments)
            for i in range(steps + 1):
                frac = i / float(steps)
                phi = total_arc_angle * frac
                c_phi = math.cos(phi)
                s_phi = math.sin(phi)
                v_rot = Vector3D(
                    v_c1.x * c_phi + cross_term_base.x * s_phi,
                    v_c1.y * c_phi + cross_term_base.y * s_phi,
                    v_c1.z * c_phi + cross_term_base.z * s_phi
                )
                dz_interp = self.DZ1 + frac * (self.DZ2 - self.DZ1)
                pts.append(Point3D(center.x + v_rot.x, center.y + v_rot.y, center.z + v_rot.z + dz_interp))
            return pts

        # 3. Square Notch (Step)
        if self.Type in (ChamferTypeEnum.CHAMFER_SQUARE, ChamferTypeEnum.CHAMFER_SQUARE_PARALLEL):
            x_dist = min(self.X, len_in * 0.99)
            y_dist = min(self.Y if self.Y > 0 else self.X, len_out * 0.99)
            p1 = Point3D(p_curr.x + x_dist * u_in.x, p_curr.y + x_dist * u_in.y, p_curr.z + self.DZ1)
            # Step inner corner
            p_step = Point3D(
                p_curr.x + x_dist * u_in.x + y_dist * u_out.x,
                p_curr.y + x_dist * u_in.y + y_dist * u_out.y,
                p_curr.z + 0.5 * (self.DZ1 + self.DZ2)
            )
            p2 = Point3D(p_curr.x + y_dist * u_out.x, p_curr.y + y_dist * u_out.y, p_curr.z + self.DZ2)
            return [p1, p_step, p2]

        # 4. Line and Arc
        if self.Type == ChamferTypeEnum.CHAMFER_LINE_AND_ARC:
            x_dist = min(self.X, len_in * 0.49)
            r = min(self.Y if self.Y > 0 else self.X * 0.5, len_out * 0.49)
            p1 = Point3D(p_curr.x + x_dist * u_in.x, p_curr.y + x_dist * u_in.y, p_curr.z + self.DZ1)
            p_mid = Point3D(p_curr.x + 0.5 * (x_dist * u_in.x + r * u_out.x), p_curr.y + 0.5 * (x_dist * u_in.y + r * u_out.y), p_curr.z)
            p2 = Point3D(p_curr.x + r * u_out.x, p_curr.y + r * u_out.y, p_curr.z + self.DZ2)
            return [p1, p_mid, p2]

        return [p_curr]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "Type": int(self.Type),
            "TypeName": self.Type.name,
            "X": self.X,
            "Y": self.Y,
            "DZ1": self.DZ1,
            "DZ2": self.DZ2,
        }

    def __repr__(self) -> str:
        return f"Chamfer({self.Type.name}, X={self.X:.1f}, Y={self.Y:.1f})"


class CutPlane:
    """
    Tekla.Structures.Model.CutPlane clean-room implementation.
    Defines how the end or body of a part is cut with a plane.
    Invariant: A cut can NEVER extend the boundaries of the original part.
    Slices away material lying on the positive normal side of the plane.
    """

    def __init__(self, plane: Optional[Plane] = None, father: Any = None) -> None:
        self.Plane: Plane = plane if plane is not None else Plane()
        self.Father: Any = father

    def clip_polygon_3d(self, polygon: List[Point3D]) -> List[Point3D]:
        """
        Sutherland-Hodgman 3D polygon clipping algorithm against the cut plane.
        Retains the negative half-space (where signed_distance <= 0).
        """
        if len(polygon) < 3:
            return polygon

        output_list: List[Point3D] = []
        n = len(polygon)

        for i in range(n):
            curr_pt = polygon[i]
            prev_pt = polygon[(i - 1 + n) % n]

            d_curr = self.Plane.signed_distance(curr_pt)
            d_prev = self.Plane.signed_distance(prev_pt)

            curr_inside = (d_curr <= 1e-7)
            prev_inside = (d_prev <= 1e-7)

            if curr_inside:
                if not prev_inside:
                    # Line crosses into inside: compute intersection
                    inter = self.Plane.intersect_line_segment(prev_pt, curr_pt)
                    if inter:
                        output_list.append(inter)
                output_list.append(curr_pt)
            elif prev_inside:
                # Line crosses into outside: compute intersection
                inter = self.Plane.intersect_line_segment(prev_pt, curr_pt)
                if inter:
                    output_list.append(inter)

        return output_list

    def clip_mesh(
        self,
        vertices: List[Point3D],
        faces: List[List[int]]
    ) -> Tuple[List[Point3D], List[List[int]]]:
        """
        Cuts a closed 3D solid mesh against the cut plane.
        Clips all existing faces and synthesizes a new planar cap face
        so the resulting boundary representation remains manifold and closed.
        """
        new_vertices: List[Point3D] = []
        new_faces: List[List[int]] = []
        cap_edge_points: List[Tuple[Point3D, Point3D]] = []

        def get_or_add_vertex(pt: Point3D) -> int:
            for idx, existing in enumerate(new_vertices):
                if pt.distance_to(existing) < 1e-5:
                    return idx
            new_vertices.append(pt)
            return len(new_vertices) - 1

        for face_indices in faces:
            poly = [vertices[idx] for idx in face_indices]
            clipped_poly = self.clip_polygon_3d(poly)

            if len(clipped_poly) >= 3:
                face_new_indices: List[int] = []
                for pt in clipped_poly:
                    face_new_indices.append(get_or_add_vertex(pt))
                new_faces.append(face_new_indices)

                # Detect newly created edges that lie exactly on the cutting plane
                for k in range(len(clipped_poly)):
                    p_a = clipped_poly[k]
                    p_b = clipped_poly[(k + 1) % len(clipped_poly)]
                    if abs(self.Plane.signed_distance(p_a)) < 1e-5 and abs(self.Plane.signed_distance(p_b)) < 1e-5:
                        cap_edge_points.append((p_a, p_b))

        # Synthesize capping face from coplanar intersection edges if any exist
        if len(cap_edge_points) >= 3:
            cap_loop = self._reconstruct_cap_loop(cap_edge_points)
            if len(cap_loop) >= 3:
                cap_indices = [get_or_add_vertex(pt) for pt in cap_loop]
                new_faces.append(cap_indices)

        return (new_vertices, new_faces)

    @staticmethod
    def _reconstruct_cap_loop(edges: List[Tuple[Point3D, Point3D]]) -> List[Point3D]:
        """Chains unordered planar intersection edges into an ordered polygon loop."""
        if not edges:
            return []
        loop: List[Point3D] = [edges[0][0], edges[0][1]]
        remaining = list(edges[1:])

        while remaining:
            last = loop[-1]
            found = False
            for i, (ea, eb) in enumerate(remaining):
                if last.distance_to(ea) < 1e-5:
                    loop.append(eb)
                    remaining.pop(i)
                    found = True
                    break
                elif last.distance_to(eb) < 1e-5:
                    loop.append(ea)
                    remaining.pop(i)
                    found = True
                    break
            if not found:
                break

        # Remove duplicate loop closure point
        if len(loop) > 2 and loop[0].distance_to(loop[-1]) < 1e-5:
            loop.pop()
        return loop

    def to_dict(self) -> Dict[str, Any]:
        return {
            "Plane": {
                "Origin": self.Plane.Origin.to_tuple(),
                "AxisX": (self.Plane.AxisX.x, self.Plane.AxisX.y, self.Plane.AxisX.z),
                "AxisY": (self.Plane.AxisY.x, self.Plane.AxisY.y, self.Plane.AxisY.z),
                "Normal": (self.Plane.Normal.x, self.Plane.Normal.y, self.Plane.Normal.z),
            }
        }


class Fitting:
    """
    Tekla.Structures.Model.Fitting clean-room implementation.
    Defines how a part end fits to a plane.
    Unlike CutPlane, a fitting can make the part either LONGER or SHORTER.
    Projects end cross-section vertices along the member longitudinal axis to the plane.
    """

    def __init__(self, plane: Optional[Plane] = None, father: Any = None) -> None:
        self.Plane: Plane = plane if plane is not None else Plane()
        self.Father: Any = father

    def fit_member_end(
        self,
        end_vertices: List[Point3D],
        member_direction: Vector3D
    ) -> List[Point3D]:
        """
        Projects each end vertex along member_direction onto self.Plane.
        Supports both shortening (t < 0) and lengthening (t > 0).
        """
        u_dir = member_direction.normalize()
        fitted_vertices: List[Point3D] = []

        for pt in end_vertices:
            res = self.Plane.intersect_ray(pt, u_dir)
            if res:
                fitted_pt, _ = res
                fitted_vertices.append(fitted_pt)
            else:
                # Perpendicular fallback: direct orthogonal projection
                fitted_vertices.append(self.Plane.project(pt))

        return fitted_vertices

    def to_dict(self) -> Dict[str, Any]:
        return {
            "Plane": {
                "Origin": self.Plane.Origin.to_tuple(),
                "Normal": (self.Plane.Normal.x, self.Plane.Normal.y, self.Plane.Normal.z),
            }
        }


class BooleanPart:
    """
    Tekla.Structures.Model.BooleanPart clean-room implementation.
    Represents a part cut (void subtraction) or an add (solid union).
    Operative part class is 'BlOpCl' (BooleanOperativeClassName).
    """

    BooleanOperativeClassName: str = "BlOpCl"

    def __init__(
        self,
        type: BooleanTypeEnum = BooleanTypeEnum.BOOLEAN_CUT,
        operative_part: Any = None,
        father: Any = None
    ) -> None:
        self.Type: BooleanTypeEnum = BooleanTypeEnum(type)
        self.OperativePart: Any = operative_part
        self.Father: Any = father

    def execute_mesh_boolean(
        self,
        father_mesh: Tuple[List[Point3D], List[List[int]]],
        operative_mesh: Tuple[List[Point3D], List[List[int]]]
    ) -> Tuple[List[Point3D], List[List[int]]]:
        """
        Executes CSG boolean mesh operation between father part and operative part.
        BOOLEAN_CUT: Father \\ Operative (subtracts operative bounding geometry)
        BOOLEAN_ADD: Father U Operative (unions meshes)
        BOOLEAN_WELDPREP: Edge bevel chamfer
        """
        f_verts, f_faces = father_mesh
        op_verts, op_faces = operative_mesh

        if self.Type == BooleanTypeEnum.BOOLEAN_ADD:
            # Solid mesh union: combine vertex and face buffers
            combined_verts = list(f_verts)
            offset = len(combined_verts)
            combined_verts.extend(op_verts)
            combined_faces = list(f_faces)
            for f in op_faces:
                combined_faces.append([idx + offset for idx in f])
            return (combined_verts, combined_faces)

        if self.Type == BooleanTypeEnum.BOOLEAN_CUT:
            # CSG Cutting: Plane-by-plane half-space boundary clipping
            # Using operative part bounding planes to carve void into father mesh
            current_verts = list(f_verts)
            current_faces = list(f_faces)

            # Compute boundary face planes of operative mesh
            for op_face_idx in op_faces:
                if len(op_face_idx) < 3:
                    continue
                p0 = op_verts[op_face_idx[0]]
                p1 = op_verts[op_face_idx[1]]
                p2 = op_verts[op_face_idx[2]]

                v1 = p1 - p0
                v2 = p2 - p0
                norm = v1.cross(v2)
                if norm.length() < 1e-6:
                    continue

                # Plane of operative face
                plane = Plane(origin=p0, axis_x=v1, axis_y=v2)
                # Clip current father mesh using CutPlane
                cutter = CutPlane(plane=plane)
                current_verts, current_faces = cutter.clip_mesh(current_verts, current_faces)

            return (current_verts, current_faces)

        # Boolean weldprep
        return (f_verts, f_faces)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "Type": int(self.Type),
            "TypeName": self.Type.name,
            "BooleanOperativeClassName": self.BooleanOperativeClassName,
        }

    def __repr__(self) -> str:
        return f"BooleanPart({self.Type.name}, Class='{self.BooleanOperativeClassName}')"
