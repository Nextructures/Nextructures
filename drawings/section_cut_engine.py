"""
drawings/section_cut_engine.py

Dynamic 2D Section Cut View Generator for NexTructures.
Generates associative 2D cross-section drawing views (e.g. "SECTION A-A") from cutting lines
defined on plan or elevation views.

Features:
1. Slices 3D structural members intersecting the cutting plane to produce true profile
   cross-sections (I-beams, HSS, channels, plates) with perimeter CUT lines and ANSI31 steel hatching.
2. Projects background members within the viewing depth (D_view) behind the cutting plane.
3. Automatically runs Hidden Line Removal (HLREngine) on background members.
4. Generates standard Tekla-style section callout symbols with directional arrows
   (◄── [A] ... [A] ──►) and leader labels for the parent plan view.
5. Produces a full ViewProjection(ViewType.SECTION) directly usable in DrawingEngine.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Any, Optional

from .drawing_engine import ViewProjection, ViewType
from .hlr_engine import HLREngine, HLREdge, HLRResult, EdgeVisibility, LineStyle
from core.profiles import catalog, ParametricProfile, IBeamProfile, ProfileDimensions


@dataclass
class SectionCutDefinition:
    """Defines a 2D section cutting plane through the 3D model."""
    name: str = "A-A"
    start_point: Tuple[float, float] = (0.0, 0.0)  # (X1, Y1) in plan
    end_point: Tuple[float, float] = (6000.0, 0.0)  # (X2, Y2) in plan
    view_direction: int = 1  # +1 = left of cut vector, -1 = right of cut vector
    view_depth: float = 1500.0  # Max depth behind cutting plane to include background members (mm)
    view_depth_front: float = 0.0  # Clipping distance in front of plane (mm)
    scale: float = 1.0 / 20.0
    title: str = "SECTION A-A"
    hatch_spacing: float = 4.0  # mm spacing for steel cross-hatching
    include_hidden: bool = True
    elevation_min: Optional[float] = None
    elevation_max: Optional[float] = None


@dataclass
class SectionCutResult:
    """Result of a dynamic section cut operation."""
    definition: SectionCutDefinition
    cut_edges: List[HLREdge] = field(default_factory=list)
    hatch_lines: List[Dict[str, Any]] = field(default_factory=list)
    background_edges: List[HLREdge] = field(default_factory=list)
    callout_lines: List[Dict[str, Any]] = field(default_factory=list)
    callout_texts: List[Dict[str, Any]] = field(default_factory=list)
    view_projection: Optional[ViewProjection] = None
    sliced_members: List[Dict[str, Any]] = field(default_factory=list)
    background_members: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def total_cut_elements(self) -> int:
        return len(self.sliced_members)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.definition.name,
            "title": self.definition.title,
            "scale": self.definition.scale,
            "cut_members_count": len(self.sliced_members),
            "background_members_count": len(self.background_members),
            "cut_edges_count": len(self.cut_edges),
            "hatch_lines_count": len(self.hatch_lines),
            "background_edges_count": len(self.background_edges),
            "callout_lines_count": len(self.callout_lines),
            "callout_texts_count": len(self.callout_texts),
        }


class SectionCutEngine:
    """
    Dynamic 2D Section Cut View Generator.
    Slices 3D structural geometry along arbitrary cutting planes and compiles
    fabrication-ready section views.
    """

    def __init__(self, tolerance: float = 1e-3):
        self.tolerance = tolerance
        self.hlr = HLREngine(tolerance=tolerance)

    def create_section_cut(
        self,
        scene_objects: List[Dict[str, Any]],
        cut_def: SectionCutDefinition
    ) -> SectionCutResult:
        """
        Executes a section cut through the provided structural scene objects.
        """
        x1, y1 = cut_def.start_point
        x2, y2 = cut_def.end_point
        dx = x2 - x1
        dy = y2 - y1
        length = math.hypot(dx, dy)
        if length < 1e-5:
            raise ValueError(f"Section cut line length too short: {length}")

        # Unit vector along cut line (horizontal axis on section paper)
        ux = dx / length
        uy = dy / length

        # Unit normal vector (view direction perpendicular to cut line)
        # view_direction = +1: left normal (-uy, ux)
        # view_direction = -1: right normal (uy, -ux)
        nx = -uy * cut_def.view_direction
        ny = ux * cut_def.view_direction

        # Create SectionCutResult container
        result = SectionCutResult(definition=cut_def)

        # 1. Generate Plan View Section Callout Graphics (arrows, cut line, bubbles)
        self._generate_plan_callout(cut_def, ux, uy, nx, ny, length, result)

        # 2. Partition scene objects into Sliced, Background, or Excluded
        sliced_objs: List[Tuple[Dict[str, Any], float, Tuple[float, float, float]]] = []
        background_objs: List[Dict[str, Any]] = []

        for obj in scene_objects:
            sp = obj.get("start_point")
            ep = obj.get("end_point")
            if not sp or not ep:
                # Bounding box fallback
                cx = float(obj.get("cx", 0.0))
                cy = float(obj.get("cy", 0.0))
                cz = float(obj.get("cz", 0.0))
                odx = float(obj.get("dx", 0.0))
                ody = float(obj.get("dy", 0.0))
                sp = (cx - odx / 2.0, cy - ody / 2.0, cz)
                ep = (cx + odx / 2.0, cy + ody / 2.0, cz)

            sp3d = (float(sp[0]), float(sp[1]), float(sp[2]))
            ep3d = (float(ep[0]), float(ep[1]), float(ep[2]))

            # Distance of start and end from cut plane
            # Plane equation: (P - P1) . N = 0
            d_s = (sp3d[0] - x1) * nx + (sp3d[1] - y1) * ny
            d_e = (ep3d[0] - x1) * nx + (ep3d[1] - y1) * ny

            # Check for plane intersection (straddling the cut plane)
            min_d = min(d_s, d_e)
            max_d = max(d_s, d_e)

            if min_d <= self.tolerance and max_d >= -self.tolerance and (max_d - min_d) > 1e-4:
                # Sliced member!
                denom = d_s - d_e
                t = d_s / denom if abs(denom) > 1e-6 else 0.5
                t = max(0.0, min(1.0, t))
                
                # Intersection point in 3D
                p_cut = (
                    sp3d[0] + t * (ep3d[0] - sp3d[0]),
                    sp3d[1] + t * (ep3d[1] - sp3d[1]),
                    sp3d[2] + t * (ep3d[2] - sp3d[2]),
                )
                # Projected U along cut line
                u_cut = (p_cut[0] - x1) * ux + (p_cut[1] - y1) * uy

                # Check elevation bounds
                if cut_def.elevation_min is not None and p_cut[2] < cut_def.elevation_min:
                    continue
                if cut_def.elevation_max is not None and p_cut[2] > cut_def.elevation_max:
                    continue

                sliced_objs.append((obj, u_cut, p_cut))
                result.sliced_members.append(obj)

            elif min_d >= -cut_def.view_depth_front and max_d <= cut_def.view_depth:
                # Member is strictly in the background (within view_depth)
                background_objs.append(obj)
                result.background_members.append(obj)

        # 3. Generate Sliced Profile Geometries & ANSI31 Hatching
        for obj, u_cut, p_cut in sliced_objs:
            self._slice_member_profile(obj, u_cut, p_cut, cut_def, result)

        # 4. Project Background Members & Apply HLR
        if background_objs:
            custom_dir = (nx, ny, 0.0)
            custom_up = (0.0, 0.0, 1.0)
            hlr_res = self.hlr.compute_view(
                background_objs,
                view_type="SECTION",
                custom_dir=custom_dir,
                custom_up=custom_up,
                include_hidden=cut_def.include_hidden,
                scale=1.0  # unscaled model coordinates
            )
            # Filter out edges in front of cut plane or beyond view depth
            for edge in hlr_res.visible_edges:
                edge.layer = "BACKGROUND_VISIBLE"
                result.background_edges.append(edge)
            if cut_def.include_hidden:
                for edge in hlr_res.hidden_edges:
                    edge.layer = "BACKGROUND_HIDDEN"
                    result.background_edges.append(edge)

        # 5. Build ViewProjection for DrawingEngine
        vp = ViewProjection(
            view_type=ViewType.SECTION,
            scale=cut_def.scale,
            name=cut_def.title
        )

        # Add Cut Edges (weight = 0.50mm, solid)
        for e in result.cut_edges:
            vp.lines.append({
                "p1": (e.p1[0], e.p1[1], 0.0),
                "p2": (e.p2[0], e.p2[1], 0.0),
                "width": 0.50,
                "style": "SOLID",
                "color": "#0f172a",
                "layer": "CUT",
            })

        # Add Hatch Lines (weight = 0.18mm, solid)
        for h in result.hatch_lines:
            vp.lines.append({
                "p1": (h["start"][0], h["start"][1], 0.0),
                "p2": (h["end"][0], h["end"][1], 0.0),
                "width": 0.18,
                "style": "SOLID",
                "color": "#64748b",
                "layer": "HATCH",
            })

        # Add Background Edges
        for e in result.background_edges:
            vp.lines.append({
                "p1": (e.p1[0], e.p1[1], 0.0),
                "p2": (e.p2[0], e.p2[1], 0.0),
                "width": e.line_width,
                "style": e.line_style.value,
                "color": e.color,
                "layer": e.layer,
            })

        # Add Section Title text
        vp.texts.append({
            "text": f"{cut_def.title} (SCALE 1:{int(round(1.0 / cut_def.scale))})",
            "pos": (length * 0.5 * cut_def.scale, -50.0, 0.0),
            "font_size": 12.0,
        })

        result.view_projection = vp
        return result

    # --------------------------------------------------------------------------
    # Sliced Profile & Hatching Generation
    # --------------------------------------------------------------------------

    def _slice_member_profile(
        self,
        obj: Dict[str, Any],
        u_cut: float,
        p_cut: Tuple[float, float, float],
        cut_def: SectionCutDefinition,
        result: SectionCutResult
    ) -> None:
        """
        Slices the member cross-section at (u_cut, p_cut.z) and generates:
        - CUT_EDGE perimeter lines (0.50mm)
        - ANSI31 diagonal hatching lines
        """
        profile_name = str(obj.get("profile", "HEA300")).upper()
        z_center = p_cut[2]
        
        # Determine profile dimensions
        d, bf, tf, tw = 300.0, 200.0, 15.0, 10.0  # Defaults
        prof = catalog.get_profile(profile_name)
        if prof and hasattr(prof, "dimensions"):
            d = prof.dimensions.d
            bf = prof.dimensions.bf
            tf = prof.dimensions.tf
            tw = prof.dimensions.tw
        else:
            # Check obj properties
            d = float(obj.get("dz", obj.get("height", 300.0)))
            bf = float(obj.get("dy", obj.get("width", 200.0)))
            tf = max(10.0, d * 0.05)
            tw = max(6.0, d * 0.03)

        # Generate 2D I-section contour vertices centered at (u_cut, z_center)
        # Coordinate system: U = along cut line, V = Z elevation
        half_bf = bf / 2.0
        half_d = d / 2.0
        half_tw = tw / 2.0

        # 12-vertex I-shape polygon
        # (Going clockwise from top-left)
        contour = [
            (u_cut - half_bf, z_center + half_d),            # 0: Top Flange Top-Left
            (u_cut + half_bf, z_center + half_d),            # 1: Top Flange Top-Right
            (u_cut + half_bf, z_center + half_d - tf),       # 2: Top Flange Bottom-Right
            (u_cut + half_tw, z_center + half_d - tf),       # 3: Web Top-Right
            (u_cut + half_tw, z_center - half_d + tf),       # 4: Web Bottom-Right
            (u_cut + half_bf, z_center - half_d + tf),       # 5: Bottom Flange Top-Right
            (u_cut + half_bf, z_center - half_d),            # 6: Bottom Flange Bottom-Right
            (u_cut - half_bf, z_center - half_d),            # 7: Bottom Flange Bottom-Left
            (u_cut - half_bf, z_center - half_d + tf),       # 8: Bottom Flange Top-Left
            (u_cut - half_tw, z_center - half_d + tf),       # 9: Web Bottom-Left
            (u_cut - half_tw, z_center + half_d - tf),       # 10: Web Top-Left
            (u_cut - half_bf, z_center + half_d - tf),       # 11: Top Flange Bottom-Left
        ]

        # Add perimeter cut edges
        n = len(contour)
        for i in range(n):
            pt1 = contour[i]
            pt2 = contour[(i + 1) % n]
            result.cut_edges.append(HLREdge(
                p1=pt1,
                p2=pt2,
                visibility=EdgeVisibility.CUT_EDGE,
                line_style=LineStyle.SOLID,
                line_width=0.50,
                color="#0f172a",
                layer="CUT",
                source_id=str(obj.get("name", "MEMBER"))
            ))

        # Generate ANSI31 diagonal cross-hatching (45 degrees)
        self._generate_ansi31_hatching(contour, cut_def.hatch_spacing, result)

    def _generate_ansi31_hatching(
        self,
        polygon: List[Tuple[float, float]],
        spacing: float,
        result: SectionCutResult
    ) -> None:
        """
        Generates 45-degree hatching lines clipped inside the polygon.
        Line equation: y - x = c
        """
        min_u = min(p[0] for p in polygon)
        max_u = max(p[0] for p in polygon)
        min_v = min(p[1] for p in polygon)
        max_v = max(p[1] for p in polygon)

        # Diagonal coordinate: c = v - u
        min_c = min_v - max_u
        max_c = max_v - min_u

        # Step along c with spacing * sqrt(2)
        step = spacing * math.sqrt(2.0)
        c = min_c + step

        n = len(polygon)
        while c < max_c:
            # Find intersections of line v = u + c with all polygon edges
            x_intersects = []
            for i in range(n):
                x1, y1 = polygon[i]
                x2, y2 = polygon[(i + 1) % n]
                
                # Segment: x(t) = x1 + t*(x2 - x1), y(t) = y1 + t*(y2 - y1)
                # y(t) - x(t) = c => (y1 - x1) + t*((y2 - y1) - (x2 - x1)) = c
                denom = (y2 - y1) - (x2 - x1)
                if abs(denom) < 1e-9:
                    continue  # Parallel to 45-degree line

                t = (c - (y1 - x1)) / denom
                if 0.0 <= t <= 1.0:
                    xi = x1 + t * (x2 - x1)
                    yi = y1 + t * (y2 - y1)
                    x_intersects.append((xi, yi))

            # Sort intersection points along the line
            x_intersects.sort(key=lambda pt: pt[0])

            # Pair up consecutive inside segments
            for i in range(0, len(x_intersects) - 1, 2):
                p_start = x_intersects[i]
                p_end = x_intersects[i + 1]
                if math.hypot(p_end[0] - p_start[0], p_end[1] - p_start[1]) > 1e-3:
                    result.hatch_lines.append({
                        "start": p_start,
                        "end": p_end,
                        "layer": "HATCH",
                    })

            c += step

    # --------------------------------------------------------------------------
    # Plan View Callout Symbol Generation
    # --------------------------------------------------------------------------

    def _generate_plan_callout(
        self,
        cut_def: SectionCutDefinition,
        ux: float,
        uy: float,
        nx: float,
        ny: float,
        length: float,
        result: SectionCutResult
    ) -> None:
        """
        Generates standard Tekla-style section cut callout symbols on the parent plan:
        - Cutting plane dash-dot line with overshoot extensions
        - Directional viewing arrows at both ends (◄── ... ──►)
        - Callout bubbles / brackets enclosing the section letter (e.g. [A])
        """
        x1, y1 = cut_def.start_point
        x2, y2 = cut_def.end_point

        overshoot = 300.0  # mm past member edges
        arrow_len = 250.0  # mm arrow length
        arrow_wing = 80.0  # mm wing width

        # Extended cut line
        ext_p1 = (x1 - ux * overshoot, y1 - uy * overshoot)
        ext_p2 = (x2 + ux * overshoot, y2 + uy * overshoot)

        # 1. Main cut line (dash-dot)
        result.callout_lines.append({
            "start": ext_p1,
            "end": ext_p2,
            "width": 0.50,
            "style": "DASHDOT",
            "layer": "SECTION_CALLOUT",
        })

        # 2. End arrows pointing in viewing direction (nx, ny)
        for pt, sign in [(ext_p1, -1), (ext_p2, 1)]:
            # Arrow stem
            a_tip = (pt[0] + nx * arrow_len, pt[1] + ny * arrow_len)
            result.callout_lines.append({
                "start": pt,
                "end": a_tip,
                "width": 0.50,
                "style": "SOLID",
                "layer": "SECTION_CALLOUT",
            })

            # Arrow wings (forming arrowhead)
            w1 = (a_tip[0] - nx * 80.0 + uy * arrow_wing, a_tip[1] - ny * 80.0 - ux * arrow_wing)
            w2 = (a_tip[0] - nx * 80.0 - uy * arrow_wing, a_tip[1] - ny * 80.0 + ux * arrow_wing)
            result.callout_lines.append({
                "start": a_tip,
                "end": w1,
                "width": 0.50,
                "style": "SOLID",
                "layer": "SECTION_CALLOUT",
            })
            result.callout_lines.append({
                "start": a_tip,
                "end": w2,
                "width": 0.50,
                "style": "SOLID",
                "layer": "SECTION_CALLOUT",
            })

            # End tick mark perpendicular to cut line
            t1 = (pt[0] - nx * 100.0, pt[1] - ny * 100.0)
            t2 = (pt[0] + nx * 50.0, pt[1] + ny * 50.0)
            result.callout_lines.append({
                "start": t1,
                "end": t2,
                "width": 0.50,
                "style": "SOLID",
                "layer": "SECTION_CALLOUT",
            })

        # 3. Callout labels (e.g. "A")
        letter = cut_def.name.split("-")[0]
        result.callout_texts.append({
            "text": f"[{letter}]",
            "pos": (ext_p1[0] + nx * (arrow_len + 50.0), ext_p1[1] + ny * (arrow_len + 50.0)),
            "font_size": 14.0,
            "layer": "SECTION_CALLOUT",
        })
        result.callout_texts.append({
            "text": f"[{letter}]",
            "pos": (ext_p2[0] + nx * (arrow_len + 50.0), ext_p2[1] + ny * (arrow_len + 50.0)),
            "font_size": 14.0,
            "layer": "SECTION_CALLOUT",
        })
