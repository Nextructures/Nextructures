"""
core/drawing_multiview_engine.py

Automated Multi-View Drawing Generation & Automated Dimensioning Engine
(Tekla Structures General Arrangement [GA] & Assembly Drawing Parity).

Compliant with:
  - ISO 128: Technical product documentation - General principles of presentation
  - ISO 129-1: Technical drawings - Indication of dimensions and tolerances
  - AISC / NISD: Detailing for Steel Construction
  - Tekla Structures GA Drawing & Assembly Drawing Layout Automation
"""

from __future__ import annotations
import math
import io
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple

from .drawing_layout_engine import (
    SheetSize, DrawingWatermark, TitleBlockData,
    SHEET_DIMENSIONS_MM, DrawingLayoutEngine
)
from .peb_tapered_frame import PEBFrameParameters, PEBFrameEngine


class ViewType(Enum):
    PLAN_ROOF = "Plan / Roof Framing View"
    FRONT_ELEVATION = "Front Longitudinal Elevation"
    TRANSVERSE_SECTION = "Transverse Section A-A (Portal Frame)"
    DETAIL_KNEE = "Detail 1: Knee Moment Connection"


class DimensionStyle(Enum):
    ARCHITECTURAL_TICK = "45-Degree Tick Marks"
    ENGINEERING_ARROW = "Filled Arrowheads"


@dataclass
class DrawingLine:
    x1: float
    y1: float
    x2: float
    y2: float
    stroke: str = "#000000"
    width: float = 0.35
    dash: Optional[str] = None


@dataclass
class DrawingDimension:
    """Automated dimension string with extension lines, tick marks, and label."""
    x1: float
    y1: float
    x2: float
    y2: float
    dim_text: str
    offset_mm: float = 12.0
    is_vertical: bool = False
    stroke: str = "#0066CC"


@dataclass
class DatumLevelSymbol:
    """Inverted datum level triangle with elevation mark (e.g. \u25bd +6.500 EAVES)."""
    x: float
    y: float
    elevation_m: float
    label: str
    stroke: str = "#333333"


@dataclass
class PartMarkAnnotation:
    """Tekla-style part mark with leader line and enclosed rectangular tag."""
    target_x: float
    target_y: float
    tag_x: float
    tag_y: float
    mark_text: str
    stroke: str = "#005500"


@dataclass
class DrawingView:
    """Independent orthographic 2D drawing projection view."""
    view_type: ViewType
    title: str
    scale_label: str
    scale_factor: float
    box_x: float
    box_y: float
    box_w: float
    box_h: float
    lines: List[DrawingLine] = field(default_factory=list)
    dimensions: List[DrawingDimension] = field(default_factory=list)
    datums: List[DatumLevelSymbol] = field(default_factory=list)
    part_marks: List[PartMarkAnnotation] = field(default_factory=list)


class MultiViewDrawingEngine:
    """
    Parametrically generates 4-view General Arrangement / Assembly drawings directly
    from structural model parameters, complete with dimension strings, datum levels, and title blocks.
    """

    @classmethod
    def generate_peb_multiview(
        cls,
        params: PEBFrameParameters,
        sheet_size: SheetSize = SheetSize.ISO_A1,
        title_meta: Optional[TitleBlockData] = None,
        watermark: DrawingWatermark = DrawingWatermark.ISSUED_FOR_FABRICATION
    ) -> Dict[str, Any]:
        """
        Generates 4 views:
          1. Top Left: Plan / Roof Framing View
          2. Bottom Left: Transverse Section A-A (Tapered Portal Frame)
          3. Top Right: Front Longitudinal Elevation
          4. Bottom Right: Detail 1 (Knee Moment Connection)
        """
        sheet_w, sheet_h = SHEET_DIMENSIONS_MM.get(sheet_size, (841.0, 594.0))

        if title_meta is None:
            title_meta = TitleBlockData(
                project_name="PEB INDUSTRIAL WAREHOUSE",
                drawing_title="PORTAL FRAME & ROOF FRAMING GA",
                drawing_number="GA-101",
                drawn_by="TEKLA-AI",
                checked_by="QC",
                scale_str="1:100 / 1:20"
            )

        # Drawing Sheet Bounds (excluding margins & title block)
        margin = 15.0
        title_block_w = 180.0
        title_block_h = 75.0

        avail_w = sheet_w - 2 * margin
        avail_h = sheet_h - 2 * margin

        # 4 Quadrants
        quad_w = (avail_w - 20.0) / 2.0
        quad_h = (avail_h - 25.0) / 2.0

        # View Positions:
        # Quadrant 1 (Top Left): Plan Roof
        v1_x, v1_y = margin, margin + quad_h + 10.0
        # Quadrant 2 (Bottom Left): Section A-A Portal
        v2_x, v2_y = margin, margin + 5.0
        # Quadrant 3 (Top Right): Front Elevation
        v3_x, v3_y = margin + quad_w + 10.0, margin + quad_h + 10.0
        # Quadrant 4 (Bottom Right): Detail Knee (above title block)
        v4_x, v4_y = margin + quad_w + 10.0, margin + 5.0

        views: List[DrawingView] = []

        # -------------------------------------------------------------
        # 1. VIEW 1: TRANSVERSE SECTION A-A (Clear-Span Portal Frame)
        # -------------------------------------------------------------
        sec_view = cls._build_section_a_a_view(params, v2_x, v2_y, quad_w, quad_h)
        views.append(sec_view)

        # -------------------------------------------------------------
        # 2. VIEW 2: PLAN / ROOF FRAMING VIEW
        # -------------------------------------------------------------
        plan_view = cls._build_plan_roof_view(params, v1_x, v1_y, quad_w, quad_h)
        views.append(plan_view)

        # -------------------------------------------------------------
        # 3. VIEW 3: FRONT LONGITUDINAL ELEVATION
        # -------------------------------------------------------------
        front_view = cls._build_front_elevation_view(params, v3_x, v3_y, quad_w, quad_h)
        views.append(front_view)

        # -------------------------------------------------------------
        # 4. VIEW 4: DETAIL 1 - KNEE MOMENT CONNECTION
        # -------------------------------------------------------------
        detail_view = cls._build_knee_detail_view(params, v4_x, v4_y, quad_w, quad_h)
        views.append(detail_view)

        return {
            "sheet_size": sheet_size.value,
            "sheet_width_mm": sheet_w,
            "sheet_height_mm": sheet_h,
            "title_metadata": title_meta,
            "watermark": watermark.value,
            "views": views,
            "total_views": len(views)
        }

    @classmethod
    def _build_section_a_a_view(
        cls, params: PEBFrameParameters, bx: float, by: float, bw: float, bh: float
    ) -> DrawingView:
        """Constructs Transverse Section A-A showing clear span, haunches, knee & apex."""
        L = params.span_mm
        H_e = params.eaves_height_mm
        theta = math.radians(params.roof_pitch_deg)
        H_r = H_e + (L / 2.0) * math.tan(theta)

        # Scale factor to fit inside (bw * 0.85, bh * 0.65)
        scale = min((bw * 0.80) / L, (bh * 0.60) / H_r)

        ox = bx + (bw - L * scale) / 2.0
        oy = by + 30.0  # Room for bottom dimensions

        lines: List[DrawingLine] = []
        dims: List[DrawingDimension] = []
        datums: List[DatumLevelSymbol] = []
        marks: List[PartMarkAnnotation] = []

        # Floor line
        lines.append(DrawingLine(ox - 20, oy, ox + L * scale + 20, oy, stroke="#777777", width=0.5))

        # Portal Frame Left Column
        lines.append(DrawingLine(ox, oy, ox, oy + H_e * scale, stroke="#000000", width=1.0))
        # Portal Frame Right Column
        lines.append(DrawingLine(ox + L * scale, oy, ox + L * scale, oy + H_e * scale, stroke="#000000", width=1.0))

        # Apex Point
        apex_x = ox + (L / 2.0) * scale
        apex_y = oy + H_r * scale

        # Rafters
        lines.append(DrawingLine(ox, oy + H_e * scale, apex_x, apex_y, stroke="#000000", width=1.0))
        lines.append(DrawingLine(ox + L * scale, oy + H_e * scale, apex_x, apex_y, stroke="#000000", width=1.0))

        # Haunch lines
        L_h = min(L * 0.2, max(1500.0, params.haunch_length_mm))
        hx_l = ox + L_h * scale
        hy_l = oy + (H_e + L_h * math.tan(theta)) * scale
        lines.append(DrawingLine(ox, oy + (H_e - 300) * scale, hx_l, hy_l, stroke="#003366", width=0.7))

        hx_r = ox + (L - L_h) * scale
        hy_r = hy_l
        lines.append(DrawingLine(ox + L * scale, oy + (H_e - 300) * scale, hx_r, hy_r, stroke="#003366", width=0.7))

        # Overall Clear Span Dimension
        dims.append(DrawingDimension(
            ox, oy - 15, ox + L * scale, oy - 15,
            f"{L:.0f} CLEAR SPAN", offset_mm=-15, is_vertical=False
        ))

        # Eaves Height Dimension (Vertical on Left)
        dims.append(DrawingDimension(
            ox - 15, oy, ox - 15, oy + H_e * scale,
            f"{H_e:.0f}", offset_mm=-15, is_vertical=True
        ))

        # Ridge Height Dimension (Vertical on Right)
        dims.append(DrawingDimension(
            ox + L * scale + 15, oy, ox + L * scale + 15, apex_y,
            f"{H_r:.0f} RIDGE", offset_mm=15, is_vertical=True
        ))

        # Datum Level Symbols
        datums.append(DatumLevelSymbol(ox - 35, oy, 0.000, "FINISHED FLOOR"))
        datums.append(DatumLevelSymbol(ox - 35, oy + H_e * scale, H_e / 1000.0, "EAVES LEVEL"))
        datums.append(DatumLevelSymbol(apex_x + 10, apex_y, H_r / 1000.0, "RIDGE APEX"))

        # Part Mark Annotations
        marks.append(PartMarkAnnotation(
            ox, oy + (H_e / 2.0) * scale,
            ox - 25, oy + (H_e / 2.0) * scale + 10,
            "[C1] TAPER-COL"
        ))
        marks.append(PartMarkAnnotation(
            ox + (L * 0.25) * scale, oy + (H_e + (H_r - H_e) * 0.5) * scale,
            ox + (L * 0.25) * scale - 10, oy + (H_e + (H_r - H_e) * 0.5) * scale + 18,
            "[R1] TAPER-RAFTER"
        ))
        marks.append(PartMarkAnnotation(
            apex_x, apex_y,
            apex_x, apex_y + 15,
            "[APEX] SP-106"
        ))

        return DrawingView(
            view_type=ViewType.TRANSVERSE_SECTION,
            title="SECTION A-A: TYPICAL PORTAL FRAME",
            scale_label="SCALE 1:100",
            scale_factor=scale,
            box_x=bx, box_y=by, box_w=bw, box_h=bh,
            lines=lines, dimensions=dims, datums=datums, part_marks=marks
        )

    @classmethod
    def _build_plan_roof_view(
        cls, params: PEBFrameParameters, bx: float, by: float, bw: float, bh: float
    ) -> DrawingView:
        """Constructs Roof Framing Plan view showing grids, rafters, purlin lines & sag rods."""
        L = params.span_mm
        bay = params.bay_spacing_mm
        num_bays = 5
        tot_len = bay * num_bays

        scale = min((bw * 0.80) / tot_len, (bh * 0.65) / L)
        ox = bx + (bw - tot_len * scale) / 2.0
        oy = by + 25.0

        lines: List[DrawingLine] = []
        dims: List[DrawingDimension] = []
        marks: List[PartMarkAnnotation] = []

        # Longitudinal Grid Lines
        for b in range(num_bays + 1):
            gx = ox + b * bay * scale
            # Rafter grid line
            lines.append(DrawingLine(gx, oy, gx, oy + L * scale, stroke="#222222", width=0.6, dash="8,4"))
            # Dimension between grids
            if b < num_bays:
                dims.append(DrawingDimension(
                    gx, oy - 10, gx + bay * scale, oy - 10,
                    f"{bay:.0f}", offset_mm=-10, is_vertical=False
                ))

        # Overall Building Length Dimension
        dims.append(DrawingDimension(
            ox, oy - 20, ox + tot_len * scale, oy - 20,
            f"{tot_len:.0f} OVERALL LENGTH", offset_mm=-20, is_vertical=False
        ))

        # Purlin Lines across bays
        p_count = 6
        p_spacing = L / p_count
        for p in range(p_count + 1):
            py = oy + p * p_spacing * scale
            lines.append(DrawingLine(ox, py, ox + tot_len * scale, py, stroke="#006600", width=0.35))

        # Ridge Line (Center)
        ridge_y = oy + (L / 2.0) * scale
        lines.append(DrawingLine(ox, ridge_y, ox + tot_len * scale, ridge_y, stroke="#CC0000", width=0.5, dash="12,4,2,4"))

        # Width Dimension
        dims.append(DrawingDimension(
            ox - 12, oy, ox - 12, oy + L * scale,
            f"{L:.0f} WIDTH", offset_mm=-12, is_vertical=True
        ))

        # Part Mark for Purlin
        marks.append(PartMarkAnnotation(
            ox + bay * 0.5 * scale, oy + p_spacing * scale,
            ox + bay * 0.5 * scale, oy + p_spacing * scale + 15,
            "[P1] Z20020 PURLIN"
        ))

        return DrawingView(
            view_type=ViewType.PLAN_ROOF,
            title="ROOF FRAMING PLAN (EL. +6.500)",
            scale_label="SCALE 1:150",
            scale_factor=scale,
            box_x=bx, box_y=by, box_w=bw, box_h=bh,
            lines=lines, dimensions=dims, datums=[], part_marks=marks
        )

    @classmethod
    def _build_front_elevation_view(
        cls, params: PEBFrameParameters, bx: float, by: float, bw: float, bh: float
    ) -> DrawingView:
        """Constructs Front Elevation along building eaves line."""
        bay = params.bay_spacing_mm
        num_bays = 5
        tot_len = bay * num_bays
        H_e = params.eaves_height_mm
        theta = math.radians(params.roof_pitch_deg)
        H_r = H_e + (params.span_mm / 2.0) * math.tan(theta)

        scale = min((bw * 0.80) / tot_len, (bh * 0.65) / H_r)
        ox = bx + (bw - tot_len * scale) / 2.0
        oy = by + 25.0

        lines: List[DrawingLine] = []
        dims: List[DrawingDimension] = []
        datums: List[DatumLevelSymbol] = []

        # Ground line
        lines.append(DrawingLine(ox - 15, oy, ox + tot_len * scale + 15, oy, stroke="#555555", width=0.5))

        # Eaves fascia beam line
        lines.append(DrawingLine(ox, oy + H_e * scale, ox + tot_len * scale, oy + H_e * scale, stroke="#000000", width=0.8))

        # Columns at each grid
        for b in range(num_bays + 1):
            gx = ox + b * bay * scale
            lines.append(DrawingLine(gx, oy, gx, oy + H_e * scale, stroke="#000000", width=0.8))

        # Datums
        datums.append(DatumLevelSymbol(ox - 30, oy, 0.0, "FINISHED GROUND"))
        datums.append(DatumLevelSymbol(ox - 30, oy + H_e * scale, H_e / 1000.0, "EAVES LINE"))

        # Chain Dimensions
        dims.append(DrawingDimension(
            ox, oy - 12, ox + tot_len * scale, oy - 12,
            f"{tot_len:.0f} OVERALL ELEVATION", offset_mm=-12, is_vertical=False
        ))

        return DrawingView(
            view_type=ViewType.FRONT_ELEVATION,
            title="FRONT LONGITUDINAL ELEVATION (GRID 1)",
            scale_label="SCALE 1:150",
            scale_factor=scale,
            box_x=bx, box_y=by, box_w=bw, box_h=bh,
            lines=lines, dimensions=dims, datums=datums, part_marks=[]
        )

    @classmethod
    def _build_knee_detail_view(
        cls, params: PEBFrameParameters, bx: float, by: float, bw: float, bh: float
    ) -> DrawingView:
        """Constructs close-up callout Detail 1: Knee Moment Connection (Tekla 40)."""
        scale = 0.12  # Large scale for connection detail (approx 1:10 - 1:20)
        ox = bx + bw * 0.35
        oy = by + bh * 0.30

        lines: List[DrawingLine] = []
        dims: List[DrawingDimension] = []
        marks: List[PartMarkAnnotation] = []

        d_col = params.col_knee_depth_mm
        d_raf = params.rafter_haunch_depth_mm

        # Column knee top corner
        lines.append(DrawingLine(ox, oy, ox, oy + d_raf * scale, stroke="#000000", width=1.2))
        lines.append(DrawingLine(ox - d_col * scale, oy, ox - d_col * scale, oy + d_raf * scale, stroke="#000000", width=1.0))

        # End plate
        tp = params.knee_plate_thk_mm
        lines.append(DrawingLine(ox, oy, ox + tp * scale, oy, stroke="#9E7B34", width=1.5))
        lines.append(DrawingLine(ox, oy + d_raf * scale, ox + tp * scale, oy + d_raf * scale, stroke="#9E7B34", width=1.5))

        # Diagonal Stiffener
        if params.has_knee_diagonal_stiffener:
            lines.append(DrawingLine(ox - d_col * scale, oy, ox, oy + d_raf * scale, stroke="#D4AF37", width=0.8, dash="4,2"))

        # Bolt holes / Bolt rows
        num_bolts = params.knee_bolt_rows
        pitch = params.knee_bolt_pitch_mm
        for r in range(num_bolts):
            by_pos = oy + (r * pitch * scale)
            if by_pos < oy + d_raf * scale:
                lines.append(DrawingLine(ox - 3, by_pos, ox + 3, by_pos, stroke="#CC0000", width=1.2))

        # Detail Dimensions
        dims.append(DrawingDimension(
            ox + 15, oy, ox + 15, oy + (num_bolts - 1) * pitch * scale,
            f"{num_bolts}x{pitch:.0f} PITCH", offset_mm=15, is_vertical=True
        ))

        marks.append(PartMarkAnnotation(
            ox, oy + d_raf * scale * 0.5,
            ox + 35, oy + d_raf * scale * 0.5 + 20,
            f"END PLATE PL{params.knee_plate_thk_mm:.0f}x{params.knee_plate_width_mm:.0f}"
        ))

        marks.append(PartMarkAnnotation(
            ox - d_col * scale * 0.5, oy + d_raf * scale * 0.5,
            ox - d_col * scale * 0.5 - 25, oy + d_raf * scale * 0.5 + 20,
            f"DIAG. STIFF. PL10"
        ))

        return DrawingView(
            view_type=ViewType.DETAIL_KNEE,
            title="DETAIL 1: KNEE MOMENT CONNECTION (HAUNCH 40)",
            scale_label="SCALE 1:15",
            scale_factor=scale,
            box_x=bx, box_y=by, box_w=bw, box_h=bh,
            lines=lines, dimensions=dims, datums=[], part_marks=marks
        )

    @classmethod
    def export_multiview_svg(cls, sheet_data: Dict[str, Any]) -> str:
        """
        Renders complete multi-view drawing sheet including views, dimensions, datum symbols,
        part marks, revision block, and title block into pure SVG format.
        """
        w = sheet_data["sheet_width_mm"]
        h = sheet_data["sheet_height_mm"]

        svg_parts = [
            f'<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">',
            f'<rect width="{w}" height="{h}" fill="#FDFDFD" stroke="#000000" stroke-width="0.8"/>',
            f'<rect x="15" y="15" width="{w-30}" height="{h-30}" fill="none" stroke="#000000" stroke-width="0.5"/>'
        ]

        # Render Views
        views: List[DrawingView] = sheet_data.get("views", [])
        for v in views:
            # View Boundary & Title
            svg_parts.append(
                f'<rect x="{v.box_x}" y="{h - v.box_y - v.box_h}" width="{v.box_w}" height="{v.box_h}" '
                f'fill="none" stroke="#DDDDDD" stroke-dasharray="3,3" stroke-width="0.3"/>'
            )
            # View Title Header
            title_y = h - (v.box_y + v.box_h - 10.0)
            svg_parts.append(
                f'<text x="{v.box_x + 5}" y="{title_y}" font-family="Arial, sans-serif" font-size="3.5" '
                f'font-weight="bold" fill="#003366">{v.title} ({v.scale_label})</text>'
            )

            # Lines
            for l in v.lines:
                y1 = h - l.y1
                y2 = h - l.y2
                dash_attr = f' stroke-dasharray="{l.dash}"' if l.dash else ''
                svg_parts.append(
                    f'<line x1="{l.x1:.2f}" y1="{y1:.2f}" x2="{l.x2:.2f}" y2="{y2:.2f}" '
                    f'stroke="{l.stroke}" stroke-width="{l.width}"{dash_attr}/>'
                )

            # Dimensions
            for d in v.dimensions:
                y1 = h - d.y1
                y2 = h - d.y2
                svg_parts.append(
                    f'<line x1="{d.x1:.2f}" y1="{y1:.2f}" x2="{d.x2:.2f}" y2="{y2:.2f}" '
                    f'stroke="{d.stroke}" stroke-width="0.25"/>'
                )
                mid_x = (d.x1 + d.x2) / 2.0
                mid_y = (y1 + y2) / 2.0 - 1.5
                svg_parts.append(
                    f'<text x="{mid_x:.2f}" y="{mid_y:.2f}" font-family="Arial, sans-serif" font-size="2.4" '
                    f'text-anchor="middle" fill="{d.stroke}">{d.dim_text}</text>'
                )

            # Datum Level Symbols (Inverted Triangle)
            for dt in v.datums:
                dy = h - dt.y
                # Inverted triangle
                pts = f"{dt.x},{dy} {dt.x-3},{dy-4} {dt.x+3},{dy-4}"
                svg_parts.append(f'<polygon points="{pts}" fill="#333333"/>')
                svg_parts.append(
                    f'<text x="{dt.x + 5}" y="{dy - 1}" font-family="Arial, sans-serif" font-size="2.2" '
                    f'font-weight="bold" fill="#333333">\u25bd +{dt.elevation_m:.3f} {dt.label}</text>'
                )

            # Part Marks
            for pm in v.part_marks:
                ty = h - pm.target_y
                ly = h - pm.tag_y
                # Leader line
                svg_parts.append(f'<line x1="{pm.target_x:.2f}" y1="{ty:.2f}" x2="{pm.tag_x:.2f}" y2="{ly:.2f}" stroke="{pm.stroke}" stroke-width="0.3"/>')
                # Tag text with small rect
                svg_parts.append(
                    f'<text x="{pm.tag_x:.2f}" y="{ly:.2f}" font-family="Courier, monospace" font-size="2.2" '
                    f'font-weight="bold" fill="{pm.stroke}">{pm.mark_text}</text>'
                )

        # Title Block Box at Bottom-Right
        tb_x = w - 195.0
        tb_y = h - 85.0
        svg_parts.append(
            f'<rect x="{tb_x}" y="{tb_y}" width="180" height="70" fill="#FFFFFF" stroke="#000000" stroke-width="0.7"/>'
        )
        meta: TitleBlockData = sheet_data["title_metadata"]
        svg_parts.append(f'<text x="{tb_x + 5}" y="{tb_y + 12}" font-family="Arial, sans-serif" font-size="3.8" font-weight="bold">{meta.project_name}</text>')
        svg_parts.append(f'<text x="{tb_x + 5}" y="{tb_y + 24}" font-family="Arial, sans-serif" font-size="3.2">{meta.drawing_title}</text>')
        svg_parts.append(f'<text x="{tb_x + 5}" y="{tb_y + 36}" font-family="Arial, sans-serif" font-size="2.8">DWG NO: {meta.drawing_number}  |  REV: {meta.current_rev}</text>')
        svg_parts.append(f'<text x="{tb_x + 5}" y="{tb_y + 48}" font-family="Arial, sans-serif" font-size="2.5">SCALE: {meta.scale_str}  |  DATE: {meta.date_str}</text>')
        svg_parts.append(f'<text x="{tb_x + 5}" y="{tb_y + 60}" font-family="Arial, sans-serif" font-size="2.5">DRAWN: {meta.drawn_by}  |  CHECKED: {meta.checked_by}</text>')

        # Watermark Stamp
        wm = sheet_data.get("watermark", "")
        if wm and wm != "None":
            cx = w / 2.0
            cy = h / 2.0
            svg_parts.append(
                f'<text x="{cx}" y="{cy}" font-family="Arial, sans-serif" font-size="18.0" font-weight="bold" '
                f'text-anchor="middle" fill="#FF0000" opacity="0.18" transform="rotate(-30 {cx} {cy})">{wm}</text>'
            )

        svg_parts.append('</svg>')
        return "\n".join(svg_parts)

    @classmethod
    def export_multiview_pdf(cls, sheet_data: Dict[str, Any], filepath: str) -> str:
        """
        Exports the multi-view drawing sheet to a compliant pure-Python vector PDF 1.4 document.
        """
        w_mm = sheet_data["sheet_width_mm"]
        h_mm = sheet_data["sheet_height_mm"]
        # Convert mm to points (1 inch = 25.4 mm = 72 points -> 1 mm = 72 / 25.4 = 2.83465 pt)
        k = 72.0 / 25.4
        w_pt = w_mm * k
        h_pt = h_mm * k

        stream_ops: List[str] = []

        # 1. Sheet Border & Margins
        stream_ops.append("q")
        stream_ops.append("0.8 w 0 0 0 RG")
        stream_ops.append(f"0 0 {w_pt:.2f} {h_pt:.2f} re S")
        stream_ops.append("0.5 w")
        m_pt = 15.0 * k
        stream_ops.append(f"{m_pt:.2f} {m_pt:.2f} {w_pt - 2*m_pt:.2f} {h_pt - 2*m_pt:.2f} re S")
        stream_ops.append("Q")

        # 2. Render Views
        views: List[DrawingView] = sheet_data.get("views", [])
        for v in views:
            # View bounding box
            vx = v.box_x * k
            vy = v.box_y * k
            vw = v.box_w * k
            vh = v.box_h * k
            stream_ops.append("q")
            stream_ops.append("0.3 w [3 3] 0 d 0.7 0.7 0.7 RG")
            stream_ops.append(f"{vx:.2f} {vy:.2f} {vw:.2f} {vh:.2f} re S")
            stream_ops.append("Q")

            # Title
            stream_ops.append("BT")
            stream_ops.append("/F1 10 Tf")
            stream_ops.append("0 0.2 0.4 rg")
            stream_ops.append(f"{vx + 10:.2f} {vy + vh - 15:.2f} Td")
            clean_title = f"{v.title} ({v.scale_label})".replace("(", "\\(").replace(")", "\\)")
            stream_ops.append(f"({clean_title}) Tj")
            stream_ops.append("ET")

            # Lines
            stream_ops.append("q")
            stream_ops.append("0.6 w 0 0 0 RG")
            for l in v.lines:
                stream_ops.append(f"{l.x1 * k:.2f} {l.y1 * k:.2f} m {l.x2 * k:.2f} {l.y2 * k:.2f} l S")
            stream_ops.append("Q")

            # Dimensions
            for d in v.dimensions:
                stream_ops.append("q")
                stream_ops.append("0.35 w 0 0.4 0.8 RG")
                stream_ops.append(f"{d.x1 * k:.2f} {d.y1 * k:.2f} m {d.x2 * k:.2f} {d.y2 * k:.2f} l S")
                stream_ops.append("Q")
                stream_ops.append("BT")
                stream_ops.append("/F1 8 Tf")
                stream_ops.append("0 0.4 0.8 rg")
                mid_x = (d.x1 + d.x2) / 2.0 * k
                mid_y = (d.y1 + d.y2) / 2.0 * k + 3.0
                stream_ops.append(f"{mid_x:.2f} {mid_y:.2f} Td")
                stream_ops.append(f"({d.dim_text}) Tj")
                stream_ops.append("ET")

        # 3. Title Block
        tb_x = (w_mm - 195.0) * k
        tb_y = 15.0 * k
        tb_w = 180.0 * k
        tb_h = 70.0 * k
        stream_ops.append("q")
        stream_ops.append("0.8 w 0 0 0 RG")
        stream_ops.append(f"{tb_x:.2f} {tb_y:.2f} {tb_w:.2f} {tb_h:.2f} re S")
        stream_ops.append("Q")

        meta: TitleBlockData = sheet_data["title_metadata"]
        stream_ops.append("BT")
        stream_ops.append("/F1 11 Tf 0 0 0 rg")
        stream_ops.append(f"{tb_x + 10:.2f} {tb_y + tb_h - 15:.2f} Td ({meta.project_name}) Tj ET")
        stream_ops.append("BT")
        stream_ops.append("/F1 9 Tf 0 0 0 rg")
        stream_ops.append(f"{tb_x + 10:.2f} {tb_y + tb_h - 30:.2f} Td ({meta.drawing_title}) Tj ET")
        stream_ops.append(f"BT /F1 8 Tf 0 0 0 rg {tb_x + 10:.2f} {tb_y + tb_h - 45:.2f} Td (DWG: {meta.drawing_number}  REV: {meta.current_rev}) Tj ET")
        stream_ops.append(f"BT /F1 8 Tf 0 0 0 rg {tb_x + 10:.2f} {tb_y + tb_h - 60:.2f} Td (SCALE: {meta.scale_str}  DATE: {meta.date_str}) Tj ET")

        stream_data = "\n".join(stream_ops).encode("latin-1", "replace")

        # Assemble PDF 1.4 objects
        objects: List[bytes] = []
        objects.append(b"")  # 0 unused

        # Obj 1: Catalog
        objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
        # Obj 2: Pages
        objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
        # Obj 3: Page
        page_dict = f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w_pt:.2f} {h_pt:.2f}] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>".encode("latin-1")
        objects.append(page_dict)
        # Obj 4: Content Stream
        stream_hdr = f"<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1")
        objects.append(stream_hdr + stream_data + b"\nendstream")
        # Obj 5: Font
        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

        # Build xref table
        pdf_out = io.BytesIO()
        pdf_out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")

        offsets = []
        for i in range(1, len(objects)):
            offsets.append(pdf_out.tell())
            pdf_out.write(f"{i} 0 obj\n".encode("latin-1"))
            pdf_out.write(objects[i])
            pdf_out.write(b"\nendobj\n")

        xref_pos = pdf_out.tell()
        pdf_out.write(f"xref\n0 {len(objects)}\n".encode("latin-1"))
        pdf_out.write(b"0000000000 65535 f \n")
        for off in offsets:
            pdf_out.write(f"{off:010d} 00000 n \n".encode("latin-1"))

        pdf_out.write(b"trailer\n")
        pdf_out.write(f"<< /Size {len(objects)} /Root 1 0 R >>\n".encode("latin-1"))
        pdf_out.write(b"startxref\n")
        pdf_out.write(f"{xref_pos}\n%%EOF\n".encode("latin-1"))

        with open(filepath, "wb") as f:
            f.write(pdf_out.getvalue())

        return filepath
