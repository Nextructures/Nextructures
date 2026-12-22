"""
drawing_canvas_2d_3d.py

Tekla Structures 2022 Interactive 2D/3D Drawing Canvas.
Implements high-precision vector drawing canvas supporting:
- Drawing sheet paper sizes: DotPrintPaperSize (Auto, A0, A1, A2, A3, A4, A5)
- Sheet borders, margins, and standard ISO/Tekla Title Block
- Multiple 2D orthogonal views (Plan, Elevation, Section, Detail)
- Embedded 3D isometric viewports projected directly on the drawing sheet
- True-to-scale constructibility: 1 model mm = (1.0 / view.scale) sheet mm
- Integration with DrawingPartEngine, DrawingBoltEngine, and DrawingWeldEngine
- Vector export to SVG and PDF (via QPdfWriter / QSvgGenerator)
- Smooth panning, mouse-wheel zooming, and zoom-fit

Strict Zero-Emoji Policy Enforced.
"""

import math
import os
from typing import Optional, Dict, Any, List, Tuple
from enum import Enum

from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtCore import Qt, QPointF, QRectF, QSize, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPainterPath,
    QPolygonF, QTransform, QImage, QPixmap, QPdfWriter, QPageSize, QPageLayout
)

try:
    from PySide6.QtSvg import QSvgGenerator
    HAS_SVG = True
except ImportError:
    HAS_SVG = False

from drawings.drawing_part_engine import (
    DrawingPartEngine, DrawingPartRepresentation, DrawingPartAttributes, SectionHatchType
)
from drawings.drawing_bolt_engine import (
    DrawingBoltEngine, DrawingBoltRepresentation, DrawingBoltAttributes
)
from drawings.drawing_weld_engine import (
    DrawingWeldEngine, DrawingWeldRepresentation, DrawingWeldAttributes, WeldSymbolStandard
)


class DotPrintPaperSize(Enum):
    """Paper sizes decompiled from Tekla.Structures.Drawing.dll."""
    Auto = 0
    A0 = 1
    A1 = 2
    A2 = 3
    A3 = 4
    A4 = 5
    A5 = 6


PAPER_DIMENSIONS_MM: Dict[str, Tuple[float, float]] = {
    "A0": (1189.0, 841.0),
    "A1": (841.0, 594.0),
    "A2": (594.0, 420.0),
    "A3": (420.0, 297.0),
    "A4": (297.0, 210.0),
    "A5": (210.0, 148.0),
}


class DrawingTitleBlock:
    """Standard structural engineering drawing title block."""
    def __init__(
        self,
        project_name: str = "NEXTRUCTURES STEEL PROJECT",
        drawing_title: str = "GENERAL ARRANGEMENT & CONNECTION DETAILS",
        drawing_number: str = "GA-001",
        drawn_by: str = "AUTOPARITY",
        checked_by: str = "PE_CHIEF",
        date_str: str = "2026-10-24",
        revision: str = "A",
        width_mm: float = 180.0,
        height_mm: float = 65.0
    ):
        self.project_name = project_name
        self.drawing_title = drawing_title
        self.drawing_number = drawing_number
        self.drawn_by = drawn_by
        self.checked_by = checked_by
        self.date_str = date_str
        self.revision = revision
        self.width_mm = width_mm
        self.height_mm = height_mm
        self.revisions: List[Dict[str, str]] = [
            {"rev": "A", "date": date_str, "desc": "ISSUED FOR CONSTRUCTION", "by": drawn_by}
        ]


class DrawingView2D3D:
    """
    A drawing view placed on the drawing sheet.
    Can represent 2D Plan, Elevation, Section, Detail, or 3D Isometric View.
    """
    def __init__(
        self,
        name: str,
        view_type: str = "Elevation",
        scale: float = 20.0,
        origin_x: float = 50.0,
        origin_y: float = 50.0,
        width: float = 300.0,
        height: float = 200.0,
        show_frame: bool = True,
        show_title: bool = True
    ):
        self.name = name
        self.view_type = view_type
        self.scale = max(1.0, float(scale))
        self.origin_x = float(origin_x)
        self.origin_y = float(origin_y)
        self.width = float(width)
        self.height = float(height)
        self.show_frame = show_frame
        self.show_title = show_title

        self.parts: List[Dict[str, Any]] = []
        self.bolts: List[Dict[str, Any]] = []
        self.welds: List[Dict[str, Any]] = []
        self.dimensions: List[Dict[str, Any]] = []
        self.notes: List[Dict[str, Any]] = []

    def add_part_column_plan(self, column: Dict[str, Any], attr: Optional[DrawingPartAttributes] = None) -> Dict[str, Any]:
        data = DrawingPartEngine.generate_column_2d_plan(column, attr)
        self.parts.append({"type": "column_plan", "data": data, "model": column})
        return data

    def add_part_column_elevation(self, column: Dict[str, Any], attr: Optional[DrawingPartAttributes] = None) -> Dict[str, Any]:
        data = DrawingPartEngine.generate_column_2d_elevation(column, attr)
        self.parts.append({"type": "column_elevation", "data": data, "model": column})
        return data

    def add_part_beam_elevation(self, beam: Dict[str, Any], attr: Optional[DrawingPartAttributes] = None) -> Dict[str, Any]:
        data = DrawingPartEngine.generate_beam_2d_elevation(beam, attr)
        self.parts.append({"type": "beam_elevation", "data": data, "model": beam})
        return data

    def add_part_girder_detailing(self, girder: Dict[str, Any], attr: Optional[DrawingPartAttributes] = None) -> Dict[str, Any]:
        data = DrawingPartEngine.generate_girder_2d_detailing(girder, attr)
        self.parts.append({"type": "girder_detailing", "data": data, "model": girder})
        return data

    def add_part_3d_isometric(
        self, part: Dict[str, Any], attr: Optional[DrawingPartAttributes] = None,
        camera_rot_x: float = 30.0, camera_rot_y: float = 145.0
    ) -> Dict[str, Any]:
        data = DrawingPartEngine.generate_part_3d_isometric_view(part, attr, camera_rot_x, camera_rot_y)
        self.parts.append({"type": "part_3d_isometric", "data": data, "model": part})
        return data

    def add_bolt_group_plan(self, bolt_group: Dict[str, Any], attr: Optional[DrawingBoltAttributes] = None) -> Dict[str, Any]:
        data = DrawingBoltEngine.generate_bolt_group_2d_plan(bolt_group, attr)
        self.bolts.append({"type": "bolt_group_plan", "data": data, "model": bolt_group})
        return data

    def add_bolt_elevation(self, bolt: Dict[str, Any], attr: Optional[DrawingBoltAttributes] = None) -> Dict[str, Any]:
        data = DrawingBoltEngine.generate_bolt_2d_elevation(bolt, attr)
        self.bolts.append({"type": "bolt_elevation", "data": data, "model": bolt})
        return data

    def add_weld_seam(self, weld: Dict[str, Any], attr: Optional[DrawingWeldAttributes] = None) -> Dict[str, Any]:
        data = DrawingWeldEngine.generate_weld_seam_2d(weld, attr)
        self.welds.append({"type": "weld_seam", "data": data, "model": weld})
        return data

    def add_weld_symbol(
        self, weld: Dict[str, Any], anchor_pt: Tuple[float, float], attr: Optional[DrawingWeldAttributes] = None
    ) -> Dict[str, Any]:
        data = DrawingWeldEngine.generate_weld_symbol_callout(weld, anchor_pt, attr)
        self.welds.append({"type": "weld_symbol", "data": data, "model": weld, "anchor": anchor_pt})
        return data

    def add_dimension(
        self, p1: Tuple[float, float], p2: Tuple[float, float], text: str,
        dim_type: str = "Horizontal", offset: float = 15.0
    ) -> None:
        self.dimensions.append({
            "p1": p1, "p2": p2, "text": text, "type": dim_type, "offset": offset
        })

    def add_text_note(self, pt: Tuple[float, float], text: str, font_size: float = 3.5) -> None:
        self.notes.append({"pt": pt, "text": text, "font_size": font_size})


class DrawingCanvas2D3D(QWidget):
    """
    High-Precision 2D/3D Drawing Canvas for Tekla Structures 2022 Parity.
    Renders millimeter-scale drawings with multiple views, ISO/Tekla title block,
    structural linework, bolt groups, weld symbols, and 3D isometric viewports.
    """
    view_selected = Signal(str)
    paper_size_changed = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_OpaquePaintEvent, False)

        # Paper Configuration
        self.paper_size: str = "A1"
        self.paper_orientation: str = "Landscape"
        self.margin_left_mm: float = 20.0
        self.margin_top_mm: float = 10.0
        self.margin_right_mm: float = 10.0
        self.margin_bottom_mm: float = 10.0

        # Title Block
        self.title_block = DrawingTitleBlock()

        # Views collection
        self.views: List[DrawingView2D3D] = []
        self.selected_view_index: int = -1

        # Pan and Zoom navigation
        self.zoom_level: float = 1.0
        self.pan_x: float = 50.0
        self.pan_y: float = 50.0
        self._is_panning: bool = False
        self._pan_start_pos = QPointF(0.0, 0.0)

        # Color Palette (Dark CAD background, White paper)
        self.bg_color = QColor(15, 23, 42)          # Dark slate CAD workspace
        self.paper_color = QColor(255, 255, 255)     # Crisp white drawing sheet
        self.sheet_border_color = QColor(0, 0, 0)    # Crisp black sheet border
        self.view_frame_color = QColor(148, 163, 184) # Slate 400 for view frame dashed line
        self.text_color = QColor(0, 0, 0)

        self.setMouseTracking(True)

    def get_sheet_dimensions_mm(self) -> Tuple[float, float]:
        w, h = PAPER_DIMENSIONS_MM.get(self.paper_size, (841.0, 594.0))
        if self.paper_orientation == "Portrait":
            return (h, w)
        return (w, h)

    def set_paper_size(self, size: str) -> None:
        if size in PAPER_DIMENSIONS_MM:
            self.paper_size = size
            self.paper_size_changed.emit(size)
            self.update()

    def set_paper_orientation(self, orientation: str) -> None:
        if orientation in ["Landscape", "Portrait"]:
            self.paper_orientation = orientation
            self.update()

    def add_view(self, view: DrawingView2D3D) -> None:
        self.views.append(view)
        self.update()

    def clear_views(self) -> None:
        self.views.clear()
        self.selected_view_index = -1
        self.update()

    def zoom_fit(self) -> None:
        """Fits the entire drawing sheet within the current widget view."""
        sheet_w, sheet_h = self.get_sheet_dimensions_mm()
        if self.width() <= 0 or self.height() <= 0:
            return
        margin = 40.0
        scale_x = (self.width() - margin * 2) / sheet_w
        scale_y = (self.height() - margin * 2) / sheet_h
        self.zoom_level = max(0.05, min(scale_x, scale_y))
        self.pan_x = (self.width() - sheet_w * self.zoom_level) / 2.0
        self.pan_y = (self.height() - sheet_h * self.zoom_level) / 2.0
        self.update()

    def mm_to_screen(self, x_mm: float, y_mm: float) -> Tuple[float, float]:
        """Converts sheet millimeter coordinates to screen pixels."""
        sx = self.pan_x + x_mm * self.zoom_level
        sy = self.pan_y + y_mm * self.zoom_level
        return (sx, sy)

    def screen_to_mm(self, sx: float, sy: float) -> Tuple[float, float]:
        """Converts screen pixels to sheet millimeter coordinates."""
        x_mm = (sx - self.pan_x) / self.zoom_level
        y_mm = (sy - self.pan_y) / self.zoom_level
        return (x_mm, y_mm)

    # --- Mouse Event Handling ---
    def wheelEvent(self, event) -> None:
        delta = event.angleDelta().y()
        factor = 1.15 if delta > 0 else (1.0 / 1.15)
        mouse_pos = event.position()
        old_x, old_y = self.screen_to_mm(mouse_pos.x(), mouse_pos.y())

        self.zoom_level = max(0.05, min(25.0, self.zoom_level * factor))
        self.pan_x = mouse_pos.x() - old_x * self.zoom_level
        self.pan_y = mouse_pos.y() - old_y * self.zoom_level
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() in (Qt.MiddleButton, Qt.RightButton):
            self._is_panning = True
            self._pan_start_pos = event.position()
        elif event.button() == Qt.LeftButton:
            # Hit test views
            mx, my = self.screen_to_mm(event.position().x(), event.position().y())
            clicked_idx = -1
            for idx, v in enumerate(self.views):
                if v.origin_x <= mx <= v.origin_x + v.width and v.origin_y <= my <= v.origin_y + v.height:
                    clicked_idx = idx
                    break
            self.selected_view_index = clicked_idx
            if clicked_idx >= 0:
                self.view_selected.emit(self.views[clicked_idx].name)
            self.update()

    def mouseMoveEvent(self, event) -> None:
        if self._is_panning:
            cur_pos = event.position()
            dx = cur_pos.x() - self._pan_start_pos.x()
            dy = cur_pos.y() - self._pan_start_pos.y()
            self.pan_x += dx
            self.pan_y += dy
            self._pan_start_pos = cur_pos
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() in (Qt.MiddleButton, Qt.RightButton):
            self._is_panning = False

    # --- Core Painting Pipeline ---
    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        self._render_drawing(painter)
        painter.end()

    def _render_drawing(self, painter: QPainter) -> None:
        sheet_w, sheet_h = self.get_sheet_dimensions_mm()

        # 1. Fill CAD background
        painter.fillRect(self.rect(), self.bg_color)

        # 2. Draw Paper with Drop Shadow
        sx, sy = self.mm_to_screen(0, 0)
        sw = sheet_w * self.zoom_level
        sh = sheet_h * self.zoom_level

        # Drop shadow
        shadow_rect = QRectF(sx + 6, sy + 6, sw, sh)
        painter.fillRect(shadow_rect, QColor(0, 0, 0, 90))

        # Paper sheet surface
        paper_rect = QRectF(sx, sy, sw, sh)
        painter.fillRect(paper_rect, self.paper_color)

        # Outer border
        painter.setPen(QPen(self.sheet_border_color, max(1.0, 1.2 * self.zoom_level)))
        painter.drawRect(paper_rect)

        # 3. Inner Drawing Margin Frame
        mx1, my1 = self.mm_to_screen(self.margin_left_mm, self.margin_top_mm)
        mw = (sheet_w - self.margin_left_mm - self.margin_right_mm) * self.zoom_level
        mh = (sheet_h - self.margin_top_mm - self.margin_bottom_mm) * self.zoom_level
        margin_rect = QRectF(mx1, my1, mw, mh)
        painter.setPen(QPen(self.sheet_border_color, max(1.0, 0.7 * self.zoom_level)))
        painter.drawRect(margin_rect)

        # 4. Title Block
        self._render_title_block(painter, sheet_w, sheet_h)

        # 5. Render Views
        for idx, view in enumerate(self.views):
            is_selected = (idx == self.selected_view_index)
            self._render_view(painter, view, is_selected)

    def _render_title_block(self, painter: QPainter, sheet_w: float, sheet_h: float) -> None:
        tb = self.title_block
        tb_x = sheet_w - self.margin_right_mm - tb.width_mm
        tb_y = sheet_h - self.margin_bottom_mm - tb.height_mm

        sx, sy = self.mm_to_screen(tb_x, tb_y)
        sw = tb.width_mm * self.zoom_level
        sh = tb.height_mm * self.zoom_level

        # Outer boundary of title block
        tb_rect = QRectF(sx, sy, sw, sh)
        painter.setPen(QPen(self.sheet_border_color, max(1.0, 1.0 * self.zoom_level)))
        painter.setBrush(QBrush(QColor(250, 250, 250)))
        painter.drawRect(tb_rect)

        # Internal grid divisions
        font = QFont("Segoe UI", max(6, int(8 * self.zoom_level)))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QPen(self.text_color))

        # Top project row
        p_row_h = 16.0 * self.zoom_level
        painter.drawLine(QPointF(sx, sy + p_row_h), QPointF(sx + sw, sy + p_row_h))
        painter.drawText(
            QRectF(sx + 5 * self.zoom_level, sy + 2 * self.zoom_level, sw - 10 * self.zoom_level, p_row_h),
            Qt.AlignLeft | Qt.AlignVCenter,
            f"PROJECT: {tb.project_name}"
        )

        # Middle title row
        t_row_h = 24.0 * self.zoom_level
        painter.drawLine(QPointF(sx, sy + p_row_h + t_row_h), QPointF(sx + sw, sy + p_row_h + t_row_h))
        font_title = QFont("Segoe UI", max(7, int(10 * self.zoom_level)))
        font_title.setBold(True)
        painter.setFont(font_title)
        painter.drawText(
            QRectF(sx + 5 * self.zoom_level, sy + p_row_h, sw - 10 * self.zoom_level, t_row_h),
            Qt.AlignLeft | Qt.AlignVCenter,
            tb.drawing_title
        )

        # Bottom info cells
        painter.setFont(font)
        col_w = sw / 4.0
        y_bot = sy + p_row_h + t_row_h
        h_bot = sh - (p_row_h + t_row_h)

        cells = [
            f"DWG: {tb.drawing_number}",
            f"REV: {tb.revision}",
            f"BY: {tb.drawn_by}",
            f"DATE: {tb.date_str}"
        ]
        for i, text in enumerate(cells):
            cx = sx + i * col_w
            if i > 0:
                painter.drawLine(QPointF(cx, y_bot), QPointF(cx, y_bot + h_bot))
            painter.drawText(
                QRectF(cx + 2 * self.zoom_level, y_bot, col_w - 4 * self.zoom_level, h_bot),
                Qt.AlignCenter,
                text
            )

    def _render_view(self, painter: QPainter, view: DrawingView2D3D, is_selected: bool) -> None:
        vx, vy = self.mm_to_screen(view.origin_x, view.origin_y)
        vw = view.width * self.zoom_level
        vh = view.height * self.zoom_level

        # View Boundary Box
        if view.show_frame:
            frame_pen = QPen(
                QColor(14, 165, 233) if is_selected else self.view_frame_color,
                max(1.0, (1.5 if is_selected else 0.8) * self.zoom_level)
            )
            frame_pen.setStyle(Qt.DashLine if not is_selected else Qt.SolidLine)
            painter.setPen(frame_pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(QRectF(vx, vy, vw, vh))

        # View Title Label
        if view.show_title:
            font_title = QFont("Segoe UI", max(7, int(9 * self.zoom_level)))
            font_title.setBold(True)
            painter.setFont(font_title)
            painter.setPen(QPen(self.text_color))
            label_text = f"{view.name} (SCALE 1:{int(view.scale)})"
            painter.drawText(
                QRectF(vx, vy + vh + 2 * self.zoom_level, vw, 15 * self.zoom_level),
                Qt.AlignLeft | Qt.AlignTop,
                label_text
            )

        # Coordinate transform for view elements:
        # 1 model mm = (1.0 / view.scale) sheet mm
        model_scale = (1.0 / view.scale) * self.zoom_level
        view_center_x = vx + vw / 2.0
        view_center_y = vy + vh / 2.0

        painter.save()
        # Clip to view frame
        painter.setClipRect(QRectF(vx, vy, vw, vh))

        # Render Parts
        for part in view.parts:
            self._render_part_element(painter, part, view_center_x, view_center_y, model_scale)

        # Render Bolts
        for bolt in view.bolts:
            self._render_bolt_element(painter, bolt, view_center_x, view_center_y, model_scale)

        # Render Welds
        for weld in view.welds:
            self._render_weld_element(painter, weld, view_center_x, view_center_y, model_scale)

        # Render Dimensions
        for dim in view.dimensions:
            self._render_dimension_element(painter, dim, view_center_x, view_center_y, model_scale)

        # Render Notes
        for note in view.notes:
            self._render_note_element(painter, note, view_center_x, view_center_y, model_scale)

        painter.restore()

    def _render_part_element(
        self, painter: QPainter, part: Dict[str, Any], cx: float, cy: float, s: float
    ) -> None:
        data = part.get("data", {})

        pen_solid = QPen(QColor(15, 23, 42), max(1.0, 1.4 * self.zoom_level))
        pen_hidden = QPen(QColor(71, 85, 105), max(1.0, 0.9 * self.zoom_level), Qt.DashLine)
        pen_center = QPen(QColor(14, 165, 233), max(1.0, 0.8 * self.zoom_level), Qt.DashDotLine)

        # Render Polygons
        for poly_pts in data.get("polygons", []):
            if poly_pts and len(poly_pts) >= 3:
                poly = QPolygonF([QPointF(cx + pt[0] * s, cy - pt[1] * s) for pt in poly_pts])
                painter.setPen(pen_solid)
                painter.setBrush(QBrush(QColor(226, 232, 240, 180)))
                painter.drawPolygon(poly)

        # Render Visible Lines
        painter.setPen(pen_solid)
        for line in data.get("lines_visible", []):
            if len(line) == 2:
                p1, p2 = line[0], line[1]
                painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + p2[0] * s, cy - p2[1] * s))

        # Render Hidden Lines
        painter.setPen(pen_hidden)
        for line in data.get("lines_hidden", []):
            if len(line) == 2:
                p1, p2 = line[0], line[1]
                painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + p2[0] * s, cy - p2[1] * s))

        # Render Centerlines
        painter.setPen(pen_center)
        for line in data.get("lines_center", []):
            if len(line) == 2:
                p1, p2 = line[0], line[1]
                painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + p2[0] * s, cy - p2[1] * s))

        # Render Hatch Lines (45-degree steel section hatch)
        painter.setPen(QPen(QColor(100, 116, 139), max(0.5, 0.6 * self.zoom_level)))
        for line in data.get("hatch_lines", []):
            if len(line) == 2:
                p1, p2 = line[0], line[1]
                painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + p2[0] * s, cy - p2[1] * s))

        # Render North Orientation Arrow
        oa = data.get("orientation_arrow")
        if oa:
            base = oa.get("base", (0, 0))
            tip = oa.get("tip", (0, 0))
            painter.setPen(QPen(QColor(220, 38, 38), max(1.0, 1.5 * self.zoom_level)))
            painter.drawLine(QPointF(cx + base[0] * s, cy - base[1] * s), QPointF(cx + tip[0] * s, cy - tip[1] * s))
            lbl_pos = oa.get("label_pos", tip)
            font = QFont("Segoe UI", max(6, int(8 * self.zoom_level)))
            font.setBold(True)
            painter.setFont(font)
            painter.drawText(QPointF(cx + lbl_pos[0] * s, cy - lbl_pos[1] * s), oa.get("label", "N"))

        # Render 3D Isometric View Projected Lines
        for line in data.get("lines", []):
            if len(line) == 2:
                p1, p2 = line[0], line[1]
                painter.setPen(pen_solid)
                painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + p2[0] * s, cy - p2[1] * s))

    def _render_bolt_element(
        self, painter: QPainter, bolt: Dict[str, Any], cx: float, cy: float, s: float
    ) -> None:
        data = bolt.get("data", {})

        pen_bolt = QPen(QColor(0, 0, 0), max(1.0, 1.2 * self.zoom_level))
        pen_cross = QPen(QColor(59, 130, 246), max(0.5, 0.7 * self.zoom_level))

        # Render Bolt Holes / Circles
        for c in data.get("circles", []):
            center = c.get("center", (0, 0))
            r = c.get("radius", 10.0)
            painter.setPen(pen_bolt)
            painter.setBrush(QBrush(QColor(255, 255, 255)))
            painter.drawEllipse(
                QPointF(cx + center[0] * s, cy - center[1] * s),
                r * s, r * s
            )

        # Render Slotted Capsules
        for cap in data.get("slotted_capsules", []):
            if len(cap) >= 3:
                poly = QPolygonF([QPointF(cx + pt[0] * s, cy - pt[1] * s) for pt in cap])
                painter.setPen(pen_bolt)
                painter.setBrush(QBrush(QColor(248, 250, 252)))
                painter.drawPolygon(poly)

        # Render Crosshairs
        painter.setPen(pen_cross)
        for line in data.get("crosshairs", []):
            if len(line) == 2:
                p1, p2 = line[0], line[1]
                painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + p2[0] * s, cy - p2[1] * s))

        # Render Bolt Elevation Polygons (Hex head, shank, nuts)
        for poly_pts in data.get("polygons", []):
            if len(poly_pts) >= 3:
                poly = QPolygonF([QPointF(cx + pt[0] * s, cy - pt[1] * s) for pt in poly_pts])
                painter.setPen(pen_bolt)
                painter.setBrush(QBrush(QColor(226, 232, 240)))
                painter.drawPolygon(poly)

        # Render Bolt Elevation Hidden / Thread Lines
        pen_hidden = QPen(QColor(71, 85, 105), max(0.5, 0.8 * self.zoom_level), Qt.DashLine)
        painter.setPen(pen_hidden)
        for line in data.get("lines_hidden", []):
            if len(line) == 2:
                p1, p2 = line[0], line[1]
                painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + p2[0] * s, cy - p2[1] * s))

    def _render_weld_element(
        self, painter: QPainter, weld: Dict[str, Any], cx: float, cy: float, s: float
    ) -> None:
        data = weld.get("data", {})

        pen_weld = QPen(QColor(220, 38, 38), max(1.0, 1.2 * self.zoom_level))

        # Render Weld Bead Outline Polygons
        for poly_pts in data.get("polygons_outline", []):
            if len(poly_pts) >= 3:
                poly = QPolygonF([QPointF(cx + pt[0] * s, cy - pt[1] * s) for pt in poly_pts])
                painter.setPen(pen_weld)
                painter.setBrush(QBrush(QColor(254, 202, 202, 160)))
                painter.drawPolygon(poly)

        # Render Weld Path Centerline
        painter.setPen(pen_weld)
        for line in data.get("lines_path", []):
            if len(line) == 2:
                p1, p2 = line[0], line[1]
                painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + p2[0] * s, cy - p2[1] * s))

        # Render Caterpillar Scallops
        for arc in data.get("caterpillar_arcs", []):
            base = arc.get("base", (0, 0))
            tip = arc.get("tip", (0, 0))
            painter.setPen(pen_weld)
            painter.drawLine(QPointF(cx + base[0] * s, cy - base[1] * s), QPointF(cx + tip[0] * s, cy - tip[1] * s))

        # Render Weld Callout Lines (Leader, Baseline, Tail fork)
        painter.setPen(pen_weld)
        for line in data.get("lines", []):
            if len(line) == 2:
                p1, p2 = line[0], line[1]
                painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + p2[0] * s, cy - p2[1] * s))

        # Render ISO Dashed Identification Line
        pen_iso = QPen(QColor(220, 38, 38), max(1.0, 1.0 * self.zoom_level), Qt.DashLine)
        painter.setPen(pen_iso)
        for line in data.get("dashed_lines", []):
            if len(line) == 2:
                p1, p2 = line[0], line[1]
                painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + p2[0] * s, cy - p2[1] * s))

        # Render All-Around Circle
        cir = data.get("all_around_circle")
        if cir:
            c = cir.get("center", (0, 0))
            r = cir.get("radius", 6.0)
            painter.setPen(pen_weld)
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(QPointF(cx + c[0] * s, cy - c[1] * s), r * s, r * s)

        # Render Field Weld Flag
        flag = data.get("field_weld_flag")
        if flag:
            pole = flag.get("pole")
            if pole and len(pole) == 2:
                painter.setPen(pen_weld)
                painter.drawLine(QPointF(cx + pole[0][0] * s, cy - pole[0][1] * s), QPointF(cx + pole[1][0] * s, cy - pole[1][1] * s))
            f_poly_pts = flag.get("polygon", [])
            if len(f_poly_pts) >= 3:
                f_poly = QPolygonF([QPointF(cx + pt[0] * s, cy - pt[1] * s) for pt in f_poly_pts])
                painter.setPen(pen_weld)
                painter.setBrush(QBrush(QColor(0, 0, 0)))
                painter.drawPolygon(f_poly)

        # Render Weld Symbol Glyphs (Fillet triangles, bevels, etc.)
        for sym in data.get("symbols", []):
            poly_pts = sym.get("polygon", [])
            if len(poly_pts) >= 3:
                poly = QPolygonF([QPointF(cx + pt[0] * s, cy - pt[1] * s) for pt in poly_pts])
                painter.setPen(pen_weld)
                painter.setBrush(QBrush(QColor(220, 38, 38)))
                painter.drawPolygon(poly)

        # Render Tail Note (WPS specification)
        tail_text = data.get("tail_text")
        if tail_text:
            pos = data.get("tail_text_pos", (0, 0))
            font = QFont("Segoe UI", max(6, int(7 * self.zoom_level)))
            painter.setFont(font)
            painter.setPen(pen_weld)
            painter.drawText(QPointF(cx + pos[0] * s, cy - pos[1] * s), tail_text)

    def _render_dimension_element(
        self, painter: QPainter, dim: Dict[str, Any], cx: float, cy: float, s: float
    ) -> None:
        p1 = dim.get("p1", (0, 0))
        p2 = dim.get("p2", (0, 0))
        text = dim.get("text", "")
        offset = dim.get("offset", 15.0)

        # Dimension line offset perpendicular
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        length = math.hypot(dx, dy)
        if length <= 1e-4:
            return

        nx = -dy / length * offset
        ny = dx / length * offset

        d1 = (p1[0] + nx, p1[1] + ny)
        d2 = (p2[0] + nx, p2[1] + ny)

        pen_dim = QPen(QColor(0, 0, 0), max(0.5, 0.8 * self.zoom_level))
        painter.setPen(pen_dim)

        # Witness lines
        painter.drawLine(QPointF(cx + p1[0] * s, cy - p1[1] * s), QPointF(cx + d1[0] * s, cy - d1[1] * s))
        painter.drawLine(QPointF(cx + p2[0] * s, cy - p2[1] * s), QPointF(cx + d2[0] * s, cy - d2[1] * s))

        # Main dimension line
        painter.drawLine(QPointF(cx + d1[0] * s, cy - d1[1] * s), QPointF(cx + d2[0] * s, cy - d2[1] * s))

        # Dimension text
        mid_x = (d1[0] + d2[0]) / 2.0
        mid_y = (d1[1] + d2[1]) / 2.0
        font = QFont("Segoe UI", max(6, int(8 * self.zoom_level)))
        painter.setFont(font)
        painter.drawText(
            QRectF(cx + mid_x * s - 30, cy - mid_y * s - 12, 60, 20),
            Qt.AlignCenter,
            text
        )

    def _render_note_element(
        self, painter: QPainter, note: Dict[str, Any], cx: float, cy: float, s: float
    ) -> None:
        pt = note.get("pt", (0, 0))
        text = note.get("text", "")
        font_size = note.get("font_size", 3.5)
        font = QFont("Segoe UI", max(6, int(font_size * 2.0 * self.zoom_level)))
        painter.setFont(font)
        painter.setPen(QPen(self.text_color))
        painter.drawText(QPointF(cx + pt[0] * s, cy - pt[1] * s), text)

    # --- High-Resolution Export Facilities ---
    def render_to_image(self, width: int = 1920, height: int = 1080) -> QImage:
        """Renders the drawing canvas to an off-screen QImage for export or thumbnail."""
        image = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
        image.fill(self.bg_color)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        # Auto-fit zoom to image
        sheet_w, sheet_h = self.get_sheet_dimensions_mm()
        margin = 40.0
        scale_x = (width - margin * 2) / sheet_w
        scale_y = (height - margin * 2) / sheet_h
        saved_zoom = self.zoom_level
        saved_px = self.pan_x
        saved_py = self.pan_y

        self.zoom_level = min(scale_x, scale_y)
        self.pan_x = (width - sheet_w * self.zoom_level) / 2.0
        self.pan_y = (height - sheet_h * self.zoom_level) / 2.0

        self._render_drawing(painter)
        painter.end()

        # Restore viewport state
        self.zoom_level = saved_zoom
        self.pan_x = saved_px
        self.pan_y = saved_py
        return image

    def export_to_pdf(self, filepath: str) -> bool:
        """Exports the drawing sheet to a high-resolution vector PDF using QPdfWriter."""
        sheet_w, sheet_h = self.get_sheet_dimensions_mm()
        writer = QPdfWriter(filepath)
        writer.setResolution(300)  # 300 DPI high-resolution vector

        # Set page dimensions (mm)
        from PySide6.QtCore import QSizeF
        page_size = QPageSize(QSizeF(sheet_w, sheet_h), QPageSize.Unit.Millimeter)
        layout = QPageLayout()
        layout.setPageSize(page_size)
        layout.setOrientation(QPageLayout.Landscape if self.paper_orientation == "Landscape" else QPageLayout.Portrait)
        layout.setMargins(QPageLayout().margins())
        writer.setPageLayout(layout)

        painter = QPainter(writer)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        # Save view state
        saved_zoom = self.zoom_level
        saved_px = self.pan_x
        saved_py = self.pan_y

        # Scale to 300 DPI (1 mm = 300 / 25.4 dots)
        dots_per_mm = 300.0 / 25.4
        self.zoom_level = dots_per_mm
        self.pan_x = 0.0
        self.pan_y = 0.0

        self._render_drawing(painter)
        painter.end()

        self.zoom_level = saved_zoom
        self.pan_x = saved_px
        self.pan_y = saved_py
        return os.path.exists(filepath) and os.path.getsize(filepath) > 0

    def export_to_svg(self, filepath: str) -> bool:
        """Exports the drawing sheet to vector SVG format."""
        if not HAS_SVG:
            return False
        sheet_w, sheet_h = self.get_sheet_dimensions_mm()
        generator = QSvgGenerator()
        generator.setFileName(filepath)
        # 1 mm approx 3.7795 px at 96 DPI
        px_w = int(sheet_w * 3.7795)
        px_h = int(sheet_h * 3.7795)
        generator.setSize(QSize(px_w, px_h))
        generator.setViewBox(QRectF(0, 0, px_w, px_h))
        generator.setTitle(self.title_block.drawing_title)
        generator.setDescription("Generated by OpenBIM / NexTructures Drawing Engine")

        painter = QPainter(generator)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        saved_zoom = self.zoom_level
        saved_px = self.pan_x
        saved_py = self.pan_y

        self.zoom_level = 3.7795
        self.pan_x = 0.0
        self.pan_y = 0.0

        self._render_drawing(painter)
        painter.end()

        self.zoom_level = saved_zoom
        self.pan_x = saved_px
        self.pan_y = saved_py
        return os.path.exists(filepath) and os.path.getsize(filepath) > 0
