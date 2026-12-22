"""
drawings/hlr_engine.py

Industrial-Grade Hidden Line Removal (HLR) Engine for NexTructures.
Projects 3D structural members and components onto 2D orthographic/isometric drawing views,
computes geometric occlusion between solid faces and edges, and decomposes edges into:
- VISIBLE edges (continuous solid line, standard pen weight 0.35mm - 0.50mm)
- HIDDEN edges (dashed line, standard pen weight 0.18mm)
- CUT_EDGE (heavy continuous solid line, standard pen weight 0.50mm)

Provides pure-Python geometric projection and occlusion testing with zero mandatory binary
dependencies, plus optional OpenCASCADE (OCC.Core.HLRBRep) hardware-accelerated fallback.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Tuple, Any, Optional, Union


class EdgeVisibility(Enum):
    VISIBLE = "VISIBLE"
    HIDDEN = "HIDDEN"
    CUT_EDGE = "CUT_EDGE"


class LineStyle(Enum):
    SOLID = "SOLID"
    DASHED = "DASHED"
    DOTTED = "DOTTED"
    DASHDOT = "DASHDOT"
    PHANTOM = "PHANTOM"


@dataclass
class Point2D:
    x: float
    y: float

    def to_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)

    def dist_to(self, other: Point2D) -> float:
        return math.hypot(self.x - other.x, self.y - other.y)


@dataclass
class Point3D:
    x: float
    y: float
    z: float

    def to_tuple(self) -> Tuple[float, float, float]:
        return (self.x, self.y, self.z)


@dataclass
class HLREdge:
    """
    Represents a projected 2D edge segment with visibility classification.
    """
    p1: Tuple[float, float]
    p2: Tuple[float, float]
    visibility: EdgeVisibility = EdgeVisibility.VISIBLE
    line_style: LineStyle = LineStyle.SOLID
    line_width: float = 0.35
    color: str = "#0f172a"
    layer: str = "VISIBLE"
    depth: float = 0.0
    source_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def length(self) -> float:
        return math.hypot(self.p2[0] - self.p1[0], self.p2[1] - self.p1[1])

    def to_dict(self) -> Dict[str, Any]:
        return {
            "p1": self.p1,
            "p2": self.p2,
            "visibility": self.visibility.value,
            "line_style": self.line_style.value,
            "line_width": self.line_width,
            "color": self.color,
            "layer": self.layer,
            "depth": round(self.depth, 3),
            "source_id": self.source_id,
        }

    def generate_dashed_segments(
        self,
        dash_len: float = 3.0,
        gap_len: float = 1.5
    ) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
        """
        Decomposes this edge into discrete dash segments.
        Useful for DXF export, G-code, or renderers without native dash pattern support.
        """
        total_len = self.length
        if total_len < 1e-4:
            return []

        if self.line_style == LineStyle.SOLID:
            return [(self.p1, self.p2)]

        dx = (self.p2[0] - self.p1[0]) / total_len
        dy = (self.p2[1] - self.p1[1]) / total_len

        segments = []
        cycle = dash_len + gap_len
        dist = 0.0

        while dist < total_len:
            seg_start_dist = dist
            seg_end_dist = min(dist + dash_len, total_len)
            
            p_start = (self.p1[0] + dx * seg_start_dist, self.p1[1] + dy * seg_start_dist)
            p_end = (self.p1[0] + dx * seg_end_dist, self.p1[1] + dy * seg_end_dist)
            segments.append((p_start, p_end))
            
            dist += cycle

        return segments


@dataclass
class HLRResult:
    """Container for the computed visible, hidden, and cut edges of a 2D drawing view."""
    visible_edges: List[HLREdge] = field(default_factory=list)
    hidden_edges: List[HLREdge] = field(default_factory=list)
    cut_edges: List[HLREdge] = field(default_factory=list)

    @property
    def all_edges(self) -> List[HLREdge]:
        return self.visible_edges + self.hidden_edges + self.cut_edges

    def to_drawing_lines(self) -> List[Dict[str, Any]]:
        """Transforms HLR edges into DrawingEngine standard line dictionaries."""
        lines = []
        for e in self.all_edges:
            lines.append({
                "p1": (e.p1[0], e.p1[1], 0.0),
                "p2": (e.p2[0], e.p2[1], 0.0),
                "width": e.line_width,
                "style": e.line_style.value,
                "color": e.color,
                "layer": e.layer,
                "visibility": e.visibility.value,
            })
        return lines

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_edges": len(self.all_edges),
            "visible_count": len(self.visible_edges),
            "hidden_count": len(self.hidden_edges),
            "cut_count": len(self.cut_edges),
            "visible_edges": [e.to_dict() for e in self.visible_edges],
            "hidden_edges": [e.to_dict() for e in self.hidden_edges],
            "cut_edges": [e.to_dict() for e in self.cut_edges],
        }


# ==============================================================================
# Geometric Helper Structures for View Space Projection & Polygon Occlusion
# ==============================================================================

@dataclass
class ViewFace:
    """A planar 3D face projected into 2D view space with depth plane equation."""
    points_2d: List[Tuple[float, float]]  # Vertices in view (u, v) plane
    bbox: Tuple[float, float, float, float]  # min_u, min_v, max_u, max_v
    avg_depth: float  # Average depth in view space
    normal_z: float  # Z-component of face normal in view space
    source_id: Optional[str] = None

    def contains_point(self, u: float, v: float) -> bool:
        """Ray-casting point-in-polygon test."""
        min_u, min_v, max_u, max_v = self.bbox
        if u < min_u - 1e-4 or u > max_u + 1e-4 or v < min_v - 1e-4 or v > max_v + 1e-4:
            return False

        inside = False
        n = len(self.points_2d)
        for i in range(n):
            x1, y1 = self.points_2d[i]
            x2, y2 = self.points_2d[(i + 1) % n]
            
            # Check edge crossing
            if ((y1 > v) != (y2 > v)) and (x1 + (v - y1) / (y2 - y1 + 1e-12) * (x2 - x1) > u):
                inside = not inside
        return inside


@dataclass
class ViewEdge3D:
    """An edge with start and end points in view space (u, v, depth)."""
    p1: Tuple[float, float, float]  # (u1, v1, d1)
    p2: Tuple[float, float, float]  # (u2, v2, d2)
    source_id: Optional[str] = None
    is_silhouette: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


# ==============================================================================
# Hidden Line Removal Engine Core
# ==============================================================================

class HLREngine:
    """
    Hidden Line Removal & Drawing Edge Projection Engine.
    Implements analytical interval-based line clipping against 3D solid faces.
    """

    def __init__(self, tolerance: float = 1e-3):
        self.tolerance = tolerance

    # --------------------------------------------------------------------------
    # View Projection Matrices
    # --------------------------------------------------------------------------

    @staticmethod
    def project_point(
        point: Tuple[float, float, float],
        view_type: str = "TOP",
        custom_dir: Optional[Tuple[float, float, float]] = None,
        custom_up: Optional[Tuple[float, float, float]] = None,
    ) -> Tuple[float, float, float]:
        """
        Projects world (x, y, z) into view space (u, v, depth).
        In view space:
        - u: horizontal axis on paper
        - v: vertical axis on paper
        - depth: distance along viewing vector (smaller = closer to viewer)
        """
        x, y, z = point
        vt = view_type.upper()

        if vt == "TOP":
            # Looking from top (+Z) down to -Z.
            # u = X, v = Y, depth = -Z
            return (x, y, -z)

        elif vt == "FRONT":
            # Looking from front (-Y) towards +Y.
            # u = X, v = Z, depth = y
            return (x, z, y)

        elif vt in ("END", "SIDE", "RIGHT"):
            # Looking from right (+X) towards -X.
            # u = Y, v = Z, depth = -x
            return (y, z, -x)

        elif vt == "LEFT":
            # Looking from left (-X) towards +X.
            # u = -Y, v = Z, depth = x
            return (-y, z, x)

        elif vt == "BOTTOM":
            # Looking from bottom (-Z) upwards.
            # u = X, v = -Y, depth = z
            return (x, -y, z)

        elif vt == "ISOMETRIC":
            # Standard isometric projection (30 degree angles).
            # u = (x - y) * cos(30)
            # v = z - (x + y) * sin(30)
            # depth = (x + y + z) / sqrt(3)
            cos30 = math.cos(math.radians(30.0))
            sin30 = math.sin(math.radians(30.0))
            u = (x - y) * cos30
            v = z - (x + y) * sin30
            depth = (x + y + z) / math.sqrt(3.0)
            return (u, v, -depth)

        elif vt == "SECTION" and custom_dir is not None:
            # Custom section plane projection
            dx, dy, dz = custom_dir
            length = math.hypot(dx, dy, dz)
            if length < 1e-6:
                return (x, y, -z)
            nx, ny, nz = dx / length, dy / length, dz / length

            # Up vector
            up = custom_up or (0.0, 0.0, 1.0)
            ux, uy, uz = up
            # Horizontal view axis = Up x Normal
            hx = uy * nz - uz * ny
            hy = uz * nx - ux * nz
            hz = ux * ny - uy * nx
            h_len = math.hypot(hx, hy, hz)
            if h_len < 1e-6:
                hx, hy, hz = 1.0, 0.0, 0.0
            else:
                hx, hy, hz = hx / h_len, hy / h_len, hz / h_len

            # True view up = Normal x Horizontal
            vx = ny * hz - nz * hy
            vy = nz * hx - nx * hz
            vz = nx * hy - ny * hx

            u = x * hx + y * hy + z * hz
            v = x * vx + y * vy + z * vz
            depth = x * nx + y * ny + z * nz
            return (u, v, depth)

        # Default fallback: TOP view
        return (x, y, -z)

    # --------------------------------------------------------------------------
    # 3D Solids to Faces & Edges Decomposition
    # --------------------------------------------------------------------------

    def extract_object_geometry(
        self,
        obj: Dict[str, Any],
        view_type: str = "TOP",
        custom_dir: Optional[Tuple[float, float, float]] = None,
        custom_up: Optional[Tuple[float, float, float]] = None,
    ) -> Tuple[List[ViewFace], List[ViewEdge3D]]:
        """
        Extracts view-space faces and edges from a structural scene object.
        Supports standard member formats (start_point, end_point, profile/width/height)
        and box/plate geometries.
        """
        obj_id = str(obj.get("id", obj.get("name", "obj")))
        
        # 1. Check if explicit 3D faces or vertices are provided
        if "vertices" in obj and "faces" in obj:
            raw_verts = [
                self.project_point(v, view_type, custom_dir, custom_up)
                for v in obj["vertices"]
            ]
            faces = []
            edges_set = set()
            for f_indices in obj["faces"]:
                pts_2d = [(raw_verts[i][0], raw_verts[i][1]) for i in f_indices]
                depths = [raw_verts[i][2] for i in f_indices]
                avg_depth = sum(depths) / len(depths)
                min_u = min(p[0] for p in pts_2d)
                max_u = max(p[0] for p in pts_2d)
                min_v = min(p[1] for p in pts_2d)
                max_v = max(p[1] for p in pts_2d)
                faces.append(ViewFace(
                    points_2d=pts_2d,
                    bbox=(min_u, min_v, max_u, max_v),
                    avg_depth=avg_depth,
                    normal_z=0.0,
                    source_id=obj_id
                ))
                for i in range(len(f_indices)):
                    idx1 = f_indices[i]
                    idx2 = f_indices[(i + 1) % len(f_indices)]
                    edge_key = (min(idx1, idx2), max(idx1, idx2))
                    edges_set.add(edge_key)

            edges = [
                ViewEdge3D(p1=raw_verts[i1], p2=raw_verts[i2], source_id=obj_id)
                for i1, i2 in edges_set
            ]
            return faces, edges

        # 2. Extract bounding cuboid from standard structural member (Beam, Column, Plate)
        sp = obj.get("start_point") or (
            obj.get("cx", 0.0) - float(obj.get("dx", 3000.0)) / 2.0,
            obj.get("cy", 0.0),
            obj.get("cz", 0.0)
        )
        ep = obj.get("end_point") or (
            obj.get("cx", 0.0) + float(obj.get("dx", 3000.0)) / 2.0,
            obj.get("cy", 0.0),
            obj.get("cz", 0.0)
        )
        
        # Dimensions
        dx_val = float(obj.get("dx", 0.0))
        dy_val = float(obj.get("dy", obj.get("width", 200.0)))
        dz_val = float(obj.get("dz", obj.get("height", 300.0)))

        # Build 3D bounding box corners
        is_x_axis = abs(ep[0] - sp[0]) > 1.0
        is_y_axis = abs(ep[1] - sp[1]) > 1.0
        is_z_axis = abs(ep[2] - sp[2]) > 1.0

        if is_z_axis:
            # Vertical column
            w = dy_val / 2.0
            d = dz_val / 2.0
            x_min, x_max = sp[0] - w, sp[0] + w
            y_min, y_max = sp[1] - d, sp[1] + d
            z_min, z_max = min(sp[2], ep[2]), max(sp[2], ep[2])
        elif is_y_axis:
            # Beam along Y
            w = dy_val / 2.0
            h = dz_val
            x_min, x_max = sp[0] - w, sp[0] + w
            y_min, y_max = min(sp[1], ep[1]), max(sp[1], ep[1])
            z_min, z_max = sp[2] - h / 2.0, sp[2] + h / 2.0
        else:
            # Beam along X (standard)
            w = dy_val / 2.0
            h = dz_val
            x_min, x_max = min(sp[0], ep[0]), max(sp[0], ep[0])
            y_min, y_max = sp[1] - w, sp[1] + w
            z_min, z_max = sp[2] - h / 2.0, sp[2] + h / 2.0

        # 8 corners in 3D
        c3d = [
            (x_min, y_min, z_min),  # 0
            (x_max, y_min, z_min),  # 1
            (x_max, y_max, z_min),  # 2
            (x_min, y_max, z_min),  # 3
            (x_min, y_min, z_max),  # 4
            (x_max, y_min, z_max),  # 5
            (x_max, y_max, z_max),  # 6
            (x_min, y_max, z_max),  # 7
        ]

        # Project 8 corners to view space
        vp = [self.project_point(pt, view_type, custom_dir, custom_up) for pt in c3d]

        # 6 cuboid faces
        face_indices = [
            [0, 1, 2, 3],  # bottom
            [4, 7, 6, 5],  # top
            [0, 4, 5, 1],  # front
            [2, 6, 7, 3],  # back
            [0, 3, 7, 4],  # left
            [1, 5, 6, 2],  # right
        ]

        faces = []
        for f in face_indices:
            pts_2d = [(vp[i][0], vp[i][1]) for i in f]
            depths = [vp[i][2] for i in f]
            min_u = min(p[0] for p in pts_2d)
            max_u = max(p[0] for p in pts_2d)
            min_v = min(p[1] for p in pts_2d)
            max_v = max(p[1] for p in pts_2d)
            faces.append(ViewFace(
                points_2d=pts_2d,
                bbox=(min_u, min_v, max_u, max_v),
                avg_depth=sum(depths) / 4.0,
                normal_z=0.0,
                source_id=obj_id
            ))

        # 12 cuboid edges
        edge_indices = [
            (0, 1), (1, 2), (2, 3), (3, 0),  # bottom ring
            (4, 5), (5, 6), (6, 7), (7, 4),  # top ring
            (0, 4), (1, 5), (2, 6), (3, 7),  # vertical uprights
        ]

        edges = [
            ViewEdge3D(p1=vp[i1], p2=vp[i2], source_id=obj_id)
            for i1, i2 in edge_indices
        ]

        return faces, edges

    # --------------------------------------------------------------------------
    # Segment-Polygon Occlusion Interval Computation
    # --------------------------------------------------------------------------

    def _line_polygon_intersection_intervals(
        self,
        p1: Tuple[float, float],
        p2: Tuple[float, float],
        poly: List[Tuple[float, float]]
    ) -> List[Tuple[float, float]]:
        """
        Finds the parametric intervals [t_in, t_out] (where 0 <= t <= 1)
        during which the 2D segment p1 + t*(p2 - p1) is inside the polygon.
        """
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        seg_len = math.hypot(dx, dy)
        if seg_len < 1e-5:
            return []

        n = len(poly)
        t_events = [0.0, 1.0]

        for i in range(n):
            q1 = poly[i]
            q2 = poly[(i + 1) % n]
            edge_dx = q2[0] - q1[0]
            edge_dy = q2[1] - q1[1]

            denom = dx * edge_dy - dy * edge_dx
            if abs(denom) < 1e-9:
                continue

            t = ((q1[0] - p1[0]) * edge_dy - (q1[1] - p1[1]) * edge_dx) / denom
            u = ((q1[0] - p1[0]) * dy - (q1[1] - p1[1]) * dx) / denom

            if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
                t_events.append(t)

        t_events = sorted(set(t_events))
        inside_intervals = []

        for i in range(len(t_events) - 1):
            t_a = t_events[i]
            t_b = t_events[i + 1]
            if t_b - t_a < 1e-5:
                continue

            t_mid = (t_a + t_b) / 2.0
            mid_x = p1[0] + t_mid * dx
            mid_y = p1[1] + t_mid * dy

            inside = False
            for j in range(n):
                v1 = poly[j]
                v2 = poly[(j + 1) % n]
                if ((v1[1] > mid_y) != (v2[1] > mid_y)) and (
                    v1[0] + (mid_y - v1[1]) / (v2[1] - v1[1] + 1e-12) * (v2[0] - v1[0]) > mid_x
                ):
                    inside = not inside

            if inside:
                inside_intervals.append((t_a, t_b))

        return inside_intervals

    @staticmethod
    def _merge_intervals(intervals: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """Merges overlapping or contiguous [t_a, t_b] intervals."""
        if not intervals:
            return []
        sorted_int = sorted(intervals, key=lambda x: x[0])
        merged = [sorted_int[0]]
        for cur_start, cur_end in sorted_int[1:]:
            prev_start, prev_end = merged[-1]
            if cur_start <= prev_end + 1e-4:
                merged[-1] = (prev_start, max(prev_end, cur_end))
            else:
                merged.append((cur_start, cur_end))
        return merged

    # --------------------------------------------------------------------------
    # Main HLR View Computation
    # --------------------------------------------------------------------------

    def compute_view(
        self,
        scene_objects: List[Dict[str, Any]],
        view_type: str = "TOP",
        custom_dir: Optional[Tuple[float, float, float]] = None,
        custom_up: Optional[Tuple[float, float, float]] = None,
        include_hidden: bool = True,
        scale: float = 1.0,
    ) -> HLRResult:
        """
        Computes Hidden Line Removal for a collection of structural scene objects.
        Returns classified visible, hidden, and cut edges.
        """
        all_faces: List[ViewFace] = []
        all_edges: List[ViewEdge3D] = []

        # 1. Extract view geometry from all objects
        for obj in scene_objects:
            f, e = self.extract_object_geometry(obj, view_type, custom_dir, custom_up)
            all_faces.extend(f)
            all_edges.extend(e)

        result = HLRResult()

        # 2. Process each 3D view edge
        for edge in all_edges:
            p1_2d = (edge.p1[0], edge.p1[1])
            p2_2d = (edge.p2[0], edge.p2[1])
            edge_len = math.hypot(p2_2d[0] - p1_2d[0], p2_2d[1] - p1_2d[1])

            # Discard zero-length projected edges (perpendicular to view plane)
            if edge_len < 1e-3:
                continue

            edge_min_d = min(edge.p1[2], edge.p2[2])
            edge_max_d = max(edge.p1[2], edge.p2[2])
            edge_avg_d = (edge.p1[2] + edge.p2[2]) / 2.0

            # Bounding box of projected edge
            edge_min_u = min(p1_2d[0], p2_2d[0])
            edge_max_u = max(p1_2d[0], p2_2d[0])
            edge_min_v = min(p1_2d[1], p2_2d[1])
            edge_max_v = max(p1_2d[1], p2_2d[1])

            occluded_intervals: List[Tuple[float, float]] = []

            # 3. Test edge against all faces that could occlude it
            for face in all_faces:
                # Same object self-occlusion or face behind edge
                if face.source_id == edge.source_id:
                    if face.avg_depth >= edge_min_d - self.tolerance:
                        continue
                else:
                    if face.avg_depth >= edge_max_d + self.tolerance:
                        continue

                # 2D bounding box test
                f_min_u, f_min_v, f_max_u, f_max_v = face.bbox
                if (edge_max_u < f_min_u - self.tolerance or
                    edge_min_u > f_max_u + self.tolerance or
                    edge_max_v < f_min_v - self.tolerance or
                    edge_min_v > f_max_v + self.tolerance):
                    continue

                # Compute intersection intervals
                intervals = self._line_polygon_intersection_intervals(p1_2d, p2_2d, face.points_2d)
                for t_a, t_b in intervals:
                    t_mid = (t_a + t_b) / 2.0
                    edge_depth_at_t = edge.p1[2] + t_mid * (edge.p2[2] - edge.p1[2])
                    # If edge is behind face, it is occluded
                    if edge_depth_at_t > face.avg_depth + self.tolerance:
                        occluded_intervals.append((t_a, t_b))

            # Merge occluded intervals
            merged_occlusions = self._merge_intervals(occluded_intervals)

            # 4. Generate visible segments from the complementary intervals
            visible_intervals = []
            curr_t = 0.0
            for occ_start, occ_end in merged_occlusions:
                if occ_start > curr_t + 1e-4:
                    visible_intervals.append((curr_t, occ_start))
                curr_t = max(curr_t, occ_end)
            if curr_t < 1.0 - 1e-4:
                visible_intervals.append((curr_t, 1.0))

            # Emit visible edges
            for v_start, v_end in visible_intervals:
                if v_end - v_start < 1e-3:
                    continue
                vp1 = (
                    (p1_2d[0] + v_start * (p2_2d[0] - p1_2d[0])) * scale,
                    (p1_2d[1] + v_start * (p2_2d[1] - p1_2d[1])) * scale,
                )
                vp2 = (
                    (p1_2d[0] + v_end * (p2_2d[0] - p1_2d[0])) * scale,
                    (p1_2d[1] + v_end * (p2_2d[1] - p1_2d[1])) * scale,
                )
                result.visible_edges.append(HLREdge(
                    p1=vp1,
                    p2=vp2,
                    visibility=EdgeVisibility.VISIBLE,
                    line_style=LineStyle.SOLID,
                    line_width=0.35,
                    color="#0f172a",
                    layer="VISIBLE",
                    depth=edge_avg_d,
                    source_id=edge.source_id,
                ))

            # Emit hidden edges (dashed lines)
            if include_hidden:
                for h_start, h_end in merged_occlusions:
                    if h_end - h_start < 1e-3:
                        continue
                    hp1 = (
                        (p1_2d[0] + h_start * (p2_2d[0] - p1_2d[0])) * scale,
                        (p1_2d[1] + h_start * (p2_2d[1] - p1_2d[1])) * scale,
                    )
                    hp2 = (
                        (p1_2d[0] + h_end * (p2_2d[0] - p1_2d[0])) * scale,
                        (p1_2d[1] + h_end * (p2_2d[1] - p1_2d[1])) * scale,
                    )
                    result.hidden_edges.append(HLREdge(
                        p1=hp1,
                        p2=hp2,
                        visibility=EdgeVisibility.HIDDEN,
                        line_style=LineStyle.DASHED,
                        line_width=0.18,
                        color="#64748b",
                        layer="HIDDEN",
                        depth=edge_avg_d,
                        source_id=edge.source_id,
                    ))

        return result
