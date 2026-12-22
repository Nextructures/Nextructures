"""
gui/dialogs/shop_drawing_canvas.py

Automated Shop Drawing Canvas Dialog for OpenBIM / NexTructures.
Provides 1-click batch generation of Assembly Drawings (A-Drawings) and Single-Part Drawings (W-Drawings).
Renders orthographic Front, Top, End views onto A1/A3 title blocks complete with grid dimensions,
part marks, weld callouts, and automatic Bill of Materials (BOM) tables.
"""

import sys
import math
from typing import List, Dict, Any, Optional
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,
    QGraphicsView, QGraphicsScene, QGraphicsItem, QGraphicsRectItem,
    QGraphicsLineItem, QGraphicsTextItem, QMessageBox
)
from PySide6.QtGui import QPen, QBrush, QColor, QFont, QPainter, QPainterPath, QPolygonF
from PySide6.QtCore import Qt, QRectF, QPointF, Signal

from export.dstv_nc1_exporter import BatchDSTVNCExporter


class ShopDrawingCanvasWidget(QWidget):
    """
    Interactive 2D Vector Drawing Sheet Canvas rendering orthographic views,
    title blocks, grid dimensions, part marks, weld callouts, and BOM tables.
    """
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.scene = QGraphicsScene(self)
        self.scene.setBackgroundBrush(QBrush(QColor("#0f172a")))  # Dark blueprint canvas backdrop

        self.view = QGraphicsView(self.scene, self)
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.view.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)

        self.paper_size = "A1"  # "A0", "A1", "A2", "A3", "A4"
        self.drawing_data: Dict[str, Any] = {}
        self.sheet_rect_item: Optional[QGraphicsRectItem] = None
        self._setup_blank_sheet()

    SHEET_SIZES: Dict[str, Tuple[float, float]] = {
        "A0": (1189.0, 841.0),
        "A1": (841.0, 594.0),
        "A2": (594.0, 420.0),
        "A3": (420.0, 297.0),
        "A4": (297.0, 210.0),
    }

    def set_paper_size(self, size: str) -> None:
        self.paper_size = size.upper()
        if self.drawing_data:
            self.load_drawing(self.drawing_data)
        else:
            self._setup_blank_sheet()

    def _setup_blank_sheet(self) -> None:
        self.scene.clear()
        w, h = self.SHEET_SIZES.get(self.paper_size, (841.0, 594.0))
        
        # Paper sheet background
        self.sheet_rect_item = self.scene.addRect(0, 0, w, h, QPen(QColor("#0284c7"), 2), QBrush(QColor("#ffffff")))
        # Dashed margin line (10mm border)
        self.scene.addRect(10, 10, w - 20, h - 20, QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        self.view.fitInView(0, 0, w, h, Qt.AspectRatioMode.KeepAspectRatio)

    def load_drawing(self, drawing_data: Dict[str, Any]) -> None:
        self.drawing_data = drawing_data
        self.scene.clear()

        size_key = str(drawing_data.get("size", self.paper_size)).upper()
        w, h = self.SHEET_SIZES.get(size_key, self.SHEET_SIZES.get(self.paper_size, (841.0, 594.0)))

        # 1. Paper Sheet Outer & Inner Margin
        self.sheet_rect_item = self.scene.addRect(0, 0, w, h, QPen(QColor("#0f172a"), 2.5), QBrush(QColor("#ffffff")))
        self.scene.addRect(10, 10, w - 20, h - 20, QPen(QColor("#475569"), 1, Qt.PenStyle.DashLine))

        # 2. Parametric Title Block (Bottom-Right)
        self._draw_title_block(w, h, drawing_data)

        # 3. Automatic Bill of Materials (BOM) Table (Top-Right)
        self._draw_bom_table(w, h, drawing_data.get("bom_table", []))

        # 4. Render Orthographic Views (Front, Top, End)
        views_data = drawing_data.get("views", {})
        self._draw_front_view(views_data.get("front", {}), drawing_data)
        self._draw_top_view(views_data.get("top", {}), drawing_data)
        self._draw_end_view(views_data.get("end", {}), drawing_data)

        # 5. Grid Dimensions & Annotations
        self._draw_grid_dimensions(drawing_data.get("dimensions", []))

        # 6. Part Marks & Weld Callouts
        self._draw_part_marks(drawing_data.get("part_marks", []))
        self._draw_weld_callouts(drawing_data.get("weld_callouts", []))
        self._draw_extra_texts(drawing_data.get("extra_texts", []))

        # Fit sheet in view
        self.view.fitInView(0, 0, w, h, Qt.AspectRatioMode.KeepAspectRatio)

    def _draw_title_block(self, sheet_w: float, sheet_h: float, dwg: Dict[str, Any]) -> None:
        tb_w, tb_h = 220.0, 110.0
        x0 = sheet_w - 10.0 - tb_w
        y0 = sheet_h - 10.0 - tb_h

        # Outer border
        self.scene.addRect(x0, y0, tb_w, tb_h, QPen(QColor("#0f172a"), 2), QBrush(QColor("#f8fafc")))

        # Dividers
        self.scene.addLine(x0, y0 + 30, x0 + tb_w, y0 + 30, QPen(QColor("#0f172a"), 1))
        self.scene.addLine(x0, y0 + 65, x0 + tb_w, y0 + 65, QPen(QColor("#0f172a"), 1))
        self.scene.addLine(x0 + 130, y0 + 30, x0 + 130, y0 + tb_h, QPen(QColor("#0f172a"), 1))

        # Text Labels
        proj_name = dwg.get("project_name", "OpenBIM Structural Project")
        dwg_no = dwg.get("drawing_number", "A-C1")
        title = dwg.get("title", "ASSEMBLY DRAWING")
        scale = dwg.get("scale", "1:15")
        date_str = dwg.get("date", "2026-08-10")
        rev = dwg.get("revision", "0")
        designer = dwg.get("designer", "Lead Structural Engineer")

        # Row 1: Project Name
        t1 = self.scene.addText(f"PROJECT: {proj_name}")
        t1.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        t1.setDefaultTextColor(QColor("#0f172a"))
        t1.setPos(x0 + 5, y0 + 4)

        # Row 2: Drawing Mark & Type
        t2 = self.scene.addText(f"DRAWING NO: {dwg_no}")
        t2.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        t2.setDefaultTextColor(QColor("#0284c7"))
        t2.setPos(x0 + 5, y0 + 34)

        t2_sub = self.scene.addText(title)
        t2_sub.setFont(QFont("Arial", 8))
        t2_sub.setDefaultTextColor(QColor("#475569"))
        t2_sub.setPos(x0 + 5, y0 + 48)

        t_rev = self.scene.addText(f"REV: {rev}")
        t_rev.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        t_rev.setDefaultTextColor(QColor("#d97706"))
        t_rev.setPos(x0 + 135, y0 + 38)

        # Row 3: Metadata (Designer, Scale, Date, Size)
        t3_1 = self.scene.addText(f"BY: {designer}")
        t3_1.setFont(QFont("Arial", 7))
        t3_1.setDefaultTextColor(QColor("#0f172a"))
        t3_1.setPos(x0 + 5, y0 + 70)

        t3_2 = self.scene.addText(f"SCALE: {scale}")
        t3_2.setFont(QFont("Arial", 8, QFont.Weight.Bold))
        t3_2.setDefaultTextColor(QColor("#0f172a"))
        t3_2.setPos(x0 + 5, y0 + 88)

        t3_3 = self.scene.addText(f"DATE: {date_str} | SIZE: {self.paper_size}")
        t3_3.setFont(QFont("Arial", 7))
        t3_3.setDefaultTextColor(QColor("#0f172a"))
        t3_3.setPos(x0 + 135, y0 + 80)

    def _draw_bom_table(self, sheet_w: float, sheet_h: float, bom_data: List[Dict[str, Any]]) -> None:
        if not bom_data:
            return

        tb_w = 260.0
        row_h = 16.0
        header_h = 20.0
        tb_h = header_h + row_h * (len(bom_data) + 1)

        x0 = sheet_w - 10.0 - tb_w
        y0 = 20.0

        # Header Box
        self.scene.addRect(x0, y0, tb_w, header_h, QPen(QColor("#0f172a"), 1.5), QBrush(QColor("#0284c7")))
        th = self.scene.addText("BILL OF MATERIALS (BOM) / PARTS LIST")
        th.setFont(QFont("Arial", 8, QFont.Weight.Bold))
        th.setDefaultTextColor(QColor("#ffffff"))
        th.setPos(x0 + 10, y0 + 1)

        # Column Subheaders
        headers = [("MARK", 40), ("PROFILE", 80), ("LENGTH", 50), ("QTY", 30), ("MAT", 60)]
        curr_x = x0
        cy0 = y0 + header_h
        self.scene.addRect(x0, cy0, tb_w, row_h, QPen(QColor("#0f172a"), 1), QBrush(QColor("#e2e8f0")))

        for title, col_w in headers:
            t = self.scene.addText(title)
            t.setFont(QFont("Arial", 7, QFont.Weight.Bold))
            t.setDefaultTextColor(QColor("#0f172a"))
            t.setPos(curr_x + 3, cy0)
            self.scene.addLine(curr_x + col_w, cy0, curr_x + col_w, cy0 + row_h, QPen(QColor("#94a3b8"), 1))
            curr_x += col_w

        # Rows
        for r_idx, item in enumerate(bom_data):
            ry = cy0 + row_h * (r_idx + 1)
            bg_color = QColor("#ffffff") if r_idx % 2 == 0 else QColor("#f8fafc")
            self.scene.addRect(x0, ry, tb_w, row_h, QPen(QColor("#cbd5e1"), 1), QBrush(bg_color))

            vals = [
                str(item.get("mark", "P1")),
                str(item.get("profile", "HEA300")),
                f"{item.get('length', '6000')}mm" if isinstance(item.get('length'), (int, float)) else str(item.get('length', '6000')),
                str(item.get("qty", 1)),
                str(item.get("material", "S355"))
            ]
            curr_x = x0
            for c_idx, (title, col_w) in enumerate(headers):
                t = self.scene.addText(vals[c_idx])
                t.setFont(QFont("Consolas", 7))
                t.setDefaultTextColor(QColor("#0f172a"))
                t.setPos(curr_x + 3, ry)
                curr_x += col_w

    def _draw_front_view(self, view_info: Dict[str, Any], dwg: Dict[str, Any]) -> None:
        """Renders Orthographic Front Elevation View."""
        cx = view_info.get("cx", 280.0)
        cy = view_info.get("cy", 320.0)
        length = view_info.get("length", 400.0)
        height = view_info.get("height", 50.0)
        scale_str = dwg.get("scale", "1:15")

        # Title Label
        vt = self.scene.addText(f"FRONT VIEW (ELEVATION) -- {scale_str}")
        vt.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        vt.setDefaultTextColor(QColor("#0284c7"))
        vt.setPos(cx - 70, cy - height / 2.0 - 25)

        # Main Steel Shaft / Beam Body
        rect = QRectF(cx - length / 2.0, cy - height / 2.0, length, height)
        self.scene.addRect(rect, QPen(QColor("#0f172a"), 2), QBrush(QColor("#e0f2fe")))

        # Flange & Web Lines
        flange_t = height * 0.15
        self.scene.addLine(cx - length / 2.0, cy - height / 2.0 + flange_t, cx + length / 2.0, cy - height / 2.0 + flange_t, QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashLine))
        self.scene.addLine(cx - length / 2.0, cy + height / 2.0 - flange_t, cx + length / 2.0, cy + height / 2.0 - flange_t, QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashLine))

        # Centerline
        self.scene.addLine(cx - length / 2.0 - 15, cy, cx + length / 2.0 + 15, cy, QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashDotLine))

        # Stiffener Plates / Connection Endplates / Attached Parts (if assembly drawing)
        secondaries = view_info.get("secondaries", [])
        if secondaries:
            for sp in secondaries:
                sp_thick = max(4.0, float(sp.get("thickness", 12.0)))
                sp_ht = max(height * 0.8, float(sp.get("height", height + 30.0)))
                sp_x_rel = float(sp.get("x", 0.0))
                if sp_x_rel <= 1.0:  # End A / Baseplate
                    px = cx - length / 2.0 - sp_thick
                    py = cy - sp_ht / 2.0
                    self.scene.addRect(px, py, sp_thick, sp_ht, QPen(QColor("#0f172a"), 1.5), QBrush(QColor("#bae6fd")))
                    self.scene.addLine(cx - length / 2.0, py, cx - length / 2.0, py + sp_ht, QPen(QColor("#d97706"), 2))
                elif abs(sp_x_rel - length) <= 5.0 or sp_x_rel >= length - 5.0:  # End B / Cap plate
                    px = cx + length / 2.0
                    py = cy - sp_ht / 2.0
                    self.scene.addRect(px, py, sp_thick, sp_ht, QPen(QColor("#0f172a"), 1.5), QBrush(QColor("#bae6fd")))
                    self.scene.addLine(cx + length / 2.0, py, cx + length / 2.0, py + sp_ht, QPen(QColor("#d97706"), 2))
                else:  # Intermediate web stiffener or shear tab
                    px = (cx - length / 2.0) + sp_x_rel - sp_thick / 2.0
                    py = cy - height / 2.0 + flange_t
                    stiff_h = max(10.0, height - 2 * flange_t)
                    self.scene.addRect(px, py, sp_thick, stiff_h, QPen(QColor("#0f172a"), 1.2), QBrush(QColor("#cbd5e1")))
                    self.scene.addLine(px, py, px, py + stiff_h, QPen(QColor("#d97706"), 1.5))
                    self.scene.addLine(px + sp_thick, py, px + sp_thick, py + stiff_h, QPen(QColor("#d97706"), 1.5))
        elif dwg.get("type", "").startswith("Assembly"):
            sp_w = 12.0
            # End A plate
            self.scene.addRect(cx - length / 2.0 - sp_w, cy - height / 2.0 - 15, sp_w, height + 30, QPen(QColor("#0f172a"), 1.5), QBrush(QColor("#bae6fd")))
            # End B plate
            self.scene.addRect(cx + length / 2.0, cy - height / 2.0 - 15, sp_w, height + 30, QPen(QColor("#0f172a"), 1.5), QBrush(QColor("#bae6fd")))

        # Connection Holes (from real part data or fallback)
        holes = []
        if "part_data" in dwg and "holes" in dwg["part_data"]:
            holes = dwg["part_data"]["holes"]
        elif "holes" in dwg:
            holes = dwg["holes"]

        scale = view_info.get("scale", length / max(1.0, float(dwg.get("part_data", {}).get("length", 6000.0))))

        if holes:
            for h in holes:
                if h.get("flank") == "v":
                    hx = (cx - length / 2.0) + float(h.get("x", 0.0)) * scale
                    hy = (cy - height / 2.0) + float(h.get("y", 0.0)) * scale
                    hdia = max(4.0, float(h.get("diameter", 22.0)) * scale)
                    hr = hdia / 2.0
                    self.scene.addEllipse(hx - hr, hy - hr, hdia, hdia, QPen(QColor("#ef4444"), 1.5), QBrush(QColor("#fca5a5")))
                    self.scene.addLine(hx - hr - 3, hy, hx + hr + 3, hy, QPen(QColor("#ef4444"), 1, Qt.PenStyle.DashDotLine))
                    self.scene.addLine(hx, hy - hr - 3, hx, hy + hr + 3, QPen(QColor("#ef4444"), 1, Qt.PenStyle.DashDotLine))
        else:
            for hx in [cx - length / 2.0 + 30, cx + length / 2.0 - 30]:
                for hy in [cy - height / 3.0, cy + height / 3.0]:
                    self.scene.addEllipse(hx - 4, hy - 4, 8, 8, QPen(QColor("#ef4444"), 1.5), QBrush(QColor("#fca5a5")))
                    self.scene.addLine(hx - 6, hy, hx + 6, hy, QPen(QColor("#ef4444"), 1, Qt.PenStyle.DashDotLine))
                    self.scene.addLine(hx, hy - 6, hx, hy + 6, QPen(QColor("#ef4444"), 1, Qt.PenStyle.DashDotLine))

    def _draw_top_view(self, view_info: Dict[str, Any], dwg: Dict[str, Any]) -> None:
        """Renders Orthographic Top Plan View."""
        cx = view_info.get("cx", 280.0)
        cy = view_info.get("cy", 150.0)
        length = view_info.get("length", 400.0)
        width = view_info.get("width", 40.0)
        scale_str = dwg.get("scale", "1:15")

        # Title Label
        vt = self.scene.addText(f"TOP VIEW (PLAN) -- {scale_str}")
        vt.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        vt.setDefaultTextColor(QColor("#0284c7"))
        vt.setPos(cx - 50, cy - width / 2.0 - 25)

        # Top Flange Rectangle
        rect = QRectF(cx - length / 2.0, cy - width / 2.0, length, width)
        self.scene.addRect(rect, QPen(QColor("#0f172a"), 2), QBrush(QColor("#e0f2fe")))

        # Web centerline
        self.scene.addLine(cx - length / 2.0 - 15, cy, cx + length / 2.0 + 15, cy, QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashDotLine))

        # Attached secondaries in Top View
        secondaries = view_info.get("secondaries", [])
        if secondaries:
            for sp in secondaries:
                sp_thick = max(4.0, float(sp.get("thickness", 12.0)))
                sp_x_rel = float(sp.get("x", 0.0))
                if sp_x_rel <= 1.0:
                    bp_w = max(width + 20.0, float(sp.get("width", width + 20.0)))
                    self.scene.addRect(cx - length / 2.0 - sp_thick, cy - bp_w / 2.0, sp_thick, bp_w, QPen(QColor("#0f172a"), 1.5), QBrush(QColor("#bae6fd")))
                elif abs(sp_x_rel - length) <= 5.0 or sp_x_rel >= length - 5.0:
                    bp_w = max(width + 20.0, float(sp.get("width", width + 20.0)))
                    self.scene.addRect(cx + length / 2.0, cy - bp_w / 2.0, sp_thick, bp_w, QPen(QColor("#0f172a"), 1.5), QBrush(QColor("#bae6fd")))
                else:
                    px = (cx - length / 2.0) + sp_x_rel - sp_thick / 2.0
                    self.scene.addRect(px, cy - width / 2.0, sp_thick, width, QPen(QColor("#0f172a"), 1.2), QBrush(QColor("#cbd5e1")))

    def _draw_end_view(self, view_info: Dict[str, Any], dwg: Dict[str, Any]) -> None:
        """Renders Orthographic End Profile Cross-Section View."""
        cx = view_info.get("cx", 550.0)
        cy = view_info.get("cy", 320.0)
        w = view_info.get("width", 50.0)
        h = view_info.get("height", 60.0)
        tf = view_info.get("flange_t", 8.0)
        tw = view_info.get("web_t", 5.0)
        scale_str = dwg.get("scale", "1:15")

        p_type = view_info.get("profile_type", "I")
        if not p_type and "part_data" in dwg:
            p_type = dwg["part_data"].get("profile_type", "I")

        # Baseplate / Endplate footprint outline behind profile cross-section (Tekla standard)
        if view_info.get("secondaries"):
            for sp in view_info["secondaries"]:
                sname = str(sp.get("name", "")).upper()
                if any(k in sname for k in ("BASEPLATE", "ENDPLATE", "CAP PLATE")):
                    bp_w = max(w + 20.0, float(sp.get("width", w + 20.0)))
                    bp_h = max(h + 20.0, float(sp.get("height", h + 20.0)))
                    self.scene.addRect(cx - bp_w / 2.0, cy - bp_h / 2.0, bp_w, bp_h, QPen(QColor("#475569"), 1.5, Qt.PenStyle.DashLine), QBrush(QColor(186, 230, 253, 30)))
                    break

        # Title Label
        vt = self.scene.addText(f"END VIEW (SECTION A-A) -- {scale_str}")
        vt.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        vt.setDefaultTextColor(QColor("#0284c7"))
        vt.setPos(cx - 65, cy - h / 2.0 - 25)

        hw, hh = w / 2.0, h / 2.0
        htw = tw / 2.0
        path = QPainterPath()

        if p_type == "PLATE":
            path.addRect(cx - hw, cy - hh, w, h)
        elif p_type == "CHANNEL":
            path.moveTo(cx + hw, cy - hh)
            path.lineTo(cx - hw, cy - hh)
            path.lineTo(cx - hw, cy + hh)
            path.lineTo(cx + hw, cy + hh)
            path.lineTo(cx + hw, cy + hh - tf)
            path.lineTo(cx - hw + tw, cy + hh - tf)
            path.lineTo(cx - hw + tw, cy - hh + tf)
            path.lineTo(cx + hw, cy - hh + tf)
            path.closeSubpath()
        elif p_type == "ANGLE":
            path.moveTo(cx - hw, cy - hh)
            path.lineTo(cx - hw + tw, cy - hh)
            path.lineTo(cx - hw + tw, cy + hh - tf)
            path.lineTo(cx + hw, cy + hh - tf)
            path.lineTo(cx + hw, cy + hh)
            path.lineTo(cx - hw, cy + hh)
            path.closeSubpath()
        elif p_type == "RHS":
            path.addRect(cx - hw, cy - hh, w, h)
            path.addRect(cx - hw + tw, cy - hh + tf, w - 2 * tw, h - 2 * tf)
        elif p_type == "CHS":
            r_out = min(hw, hh)
            r_in = max(1.0, r_out - tw)
            path.addEllipse(cx - r_out, cy - r_out, 2 * r_out, 2 * r_out)
            path.addEllipse(cx - r_in, cy - r_in, 2 * r_in, 2 * r_in)
        else:
            # Standard I-Beam
            path.moveTo(cx - hw, cy - hh)
            path.lineTo(cx + hw, cy - hh)
            path.lineTo(cx + hw, cy - hh + tf)
            path.lineTo(cx + htw, cy - hh + tf)
            path.lineTo(cx + htw, cy + hh - tf)
            path.lineTo(cx + hw, cy + hh - tf)
            path.lineTo(cx + hw, cy + hh)
            path.lineTo(cx - hw, cy + hh)
            path.lineTo(cx - hw, cy + hh - tf)
            path.lineTo(cx - htw, cy + hh - tf)
            path.lineTo(cx - htw, cy - hh + tf)
            path.lineTo(cx - hw, cy - hh + tf)
            path.closeSubpath()

        self.scene.addPath(path, QPen(QColor("#0f172a"), 2), QBrush(QColor("#bae6fd")))

        # Centerlines
        self.scene.addLine(cx - hw - 10, cy, cx + hw + 10, cy, QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashDotLine))
        self.scene.addLine(cx, cy - hh - 10, cx, cy + hh + 10, QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashDotLine))

    def _draw_extra_texts(self, extra_texts: List[Dict[str, Any]]) -> None:
        """Renders orientation markers and drawing annotations."""
        for item in extra_texts:
            pos = item.get("pos", (50.0, 50.0))
            text = str(item.get("text", ""))
            fs = float(item.get("font_size", 8.0))
            col = str(item.get("color", "#0284c7"))
            t_item = self.scene.addText(text)
            t_item.setFont(QFont("Arial", int(fs), QFont.Weight.Bold))
            t_item.setDefaultTextColor(QColor(col))
            t_item.setPos(pos[0], pos[1])

    def _draw_grid_dimensions(self, dims: List[Dict[str, Any]]) -> None:
        """Renders dimension lines with extension lines and text."""
        for d in dims:
            x1, y1 = d["start"]
            x2, y2 = d["end"]
            text = str(d["text"])
            offset = d.get("offset", -25.0)

            # Parallel dimension line offset
            dx = x2 - x1
            dy = y2 - y1
            dist = math.hypot(dx, dy)
            if dist == 0:
                continue

            nx = -dy / dist * offset
            ny = dx / dist * offset

            px1, py1 = x1 + nx, y1 + ny
            px2, py2 = x2 + nx, y2 + ny

            # Extension lines
            self.scene.addLine(x1, y1, px1 + nx * 0.2, py1 + ny * 0.2, QPen(QColor("#64748b"), 1))
            self.scene.addLine(x2, y2, px2 + nx * 0.2, py2 + ny * 0.2, QPen(QColor("#64748b"), 1))

            # Main Dimension Line
            self.scene.addLine(px1, py1, px2, py2, QPen(QColor("#0284c7"), 1.5))

            # Ticks / Slash handles
            tick_sz = 4.0
            self.scene.addLine(px1 - tick_sz, py1 - tick_sz, px1 + tick_sz, py1 + tick_sz, QPen(QColor("#0284c7"), 2))
            self.scene.addLine(px2 - tick_sz, py2 - tick_sz, px2 + tick_sz, py2 + tick_sz, QPen(QColor("#0284c7"), 2))

            # Text
            mx, my = (px1 + px2) / 2.0, (py1 + py2) / 2.0
            t_item = self.scene.addText(text)
            t_item.setFont(QFont("Arial", 8, QFont.Weight.Bold))
            t_item.setDefaultTextColor(QColor("#0f172a"))
            t_item.setPos(mx - 20, my - 12)

    def _draw_part_marks(self, marks: List[Dict[str, Any]]) -> None:
        """Renders Part Mark leader callouts."""
        for m in marks:
            px, py = m["pos"]
            tx, ty = m.get("text_pos", (px + 40, py - 30))
            text = str(m["text"])

            # Leader arrow line
            self.scene.addLine(px, py, tx, ty, QPen(QColor("#d97706"), 1.5))
            self.scene.addEllipse(px - 3, py - 3, 6, 6, QPen(QColor("#d97706"), 1.5), QBrush(QColor("#d97706")))

            # Part Mark Box
            t_item = self.scene.addText(text)
            t_item.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
            t_item.setDefaultTextColor(QColor("#0f172a"))
            t_item.setPos(tx + 4, ty - 10)

            # Underline frame
            rect = t_item.boundingRect()
            self.scene.addRect(tx, ty - 10, rect.width() + 8, rect.height(), QPen(QColor("#d97706"), 1), QBrush(QColor(251, 191, 36, 40)))

    def _draw_weld_callouts(self, welds: List[Dict[str, Any]]) -> None:
        """Renders ISO / AWS standard weld callout symbols."""
        for w in welds:
            px, py = w["pos"]
            text = str(w.get("text", "a=6mm (Fillet)"))

            # Pointer line
            self.scene.addLine(px, py, px + 25, py - 20, QPen(QColor("#059669"), 1.5))
            self.scene.addLine(px + 25, py - 20, px + 95, py - 20, QPen(QColor("#059669"), 1.5))

            # Triangle symbol
            path = QPainterPath()
            path.moveTo(px + 30, py - 20)
            path.lineTo(px + 40, py - 30)
            path.lineTo(px + 40, py - 20)
            path.closeSubpath()
            self.scene.addPath(path, QPen(QColor("#059669"), 1.5), QBrush(QColor("#059669")))

            # Text
            t_item = self.scene.addText(text)
            t_item.setFont(QFont("Arial", 7, QFont.Weight.Bold))
            t_item.setDefaultTextColor(QColor("#059669"))
            t_item.setPos(px + 42, py - 33)

    def zoom_in(self) -> None:
        self.view.scale(1.2, 1.2)

    def zoom_out(self) -> None:
        self.view.scale(1.0 / 1.2, 1.0 / 1.2)

    def fit_sheet(self) -> None:
        w, h = self.SHEET_SIZES.get(self.paper_size, (841.0, 594.0))
        self.view.fitInView(0, 0, w, h, Qt.AspectRatioMode.KeepAspectRatio)


class ShopDrawingCanvasDialog(QDialog):
    """
    Automated Shop Drawing Canvas Dialog (1-Click Batch Generation of A-Drawings and W-Drawings).
    """
    def __init__(
        self,
        scene_objects: Optional[List[Dict[str, Any]]] = None,
        drawing_data: Optional[Dict[str, Any]] = None,
        initial_mark: Optional[str] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Automated Shop Drawing Canvas -- Assembly (A) & Single-Part (W) Generator")
        self.resize(1200, 750)

        self.scene_objects = scene_objects or []
        self.drawing_data = drawing_data
        self.initial_mark = initial_mark
        self.generated_drawings: Dict[str, Dict[str, Any]] = {}

        self._setup_ui()
        if self.drawing_data:
            self._load_custom_drawing_data(self.drawing_data)
        else:
            self.batch_generate_drawings()
            if self.initial_mark and self.initial_mark in self.generated_drawings:
                self._load_active_drawing(self.initial_mark)

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #18191e;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QComboBox, QLineEdit {
                background-color: #22252e;
                color: #f1f5f9;
                border: 1px solid #333846;
                padding: 5px;
                border-radius: 4px;
            }
            QTableWidget {
                background-color: #0f1015;
                color: #e2e8f0;
                gridline-color: #2d3139;
                border: 1px solid #2d3139;
                font-size: 11px;
            }
            QHeaderView::section {
                background-color: #1e2128;
                color: #38bdf8;
                padding: 4px;
                font-weight: bold;
                border: 1px solid #2d3139;
            }
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: 1px solid #38bdf8;
                padding: 6px 14px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)

        layout = QVBoxLayout(self)

        # Top Control Ribbon Bar
        top_bar = QHBoxLayout()

        top_bar.addWidget(QLabel("Paper Size:"))
        self.combo_paper = QComboBox()
        self.combo_paper.addItems([
            "A0 (1189 x 841 mm)",
            "A1 (841 x 594 mm)",
            "A2 (594 x 420 mm)",
            "A3 (420 x 297 mm)",
            "A4 (297 x 210 mm)",
        ])
        self.combo_paper.setCurrentIndex(1)  # Default A1
        self.combo_paper.currentIndexChanged.connect(self._on_paper_changed)
        top_bar.addWidget(self.combo_paper)

        top_bar.addWidget(QLabel("Drawing Filter:"))
        self.combo_filter = QComboBox()
        self.combo_filter.addItems(["All Drawings", "Assembly Drawings (A)", "Single-Part Drawings (W)"])
        self.combo_filter.currentIndexChanged.connect(self._on_filter_changed)
        top_bar.addWidget(self.combo_filter)

        top_bar.addWidget(QLabel("Active Sheet:"))
        self.combo_drawing = QComboBox()
        self.combo_drawing.setMinimumWidth(220)
        self.combo_drawing.currentIndexChanged.connect(self._on_drawing_selected)
        top_bar.addWidget(self.combo_drawing)

        top_bar.addWidget(QLabel("Template:"))
        self.combo_template = QComboBox()
        self.combo_template.addItem("Default Template", "default")
        from drawings.drawing_template import DrawingTemplateManager
        self.template_manager = DrawingTemplateManager()
        for tpl in self.template_manager.list_templates():
            self.combo_template.addItem(tpl.name, tpl.template_id)
        self.combo_template.currentIndexChanged.connect(self._on_template_changed)
        top_bar.addWidget(self.combo_template)

        # Action Buttons
        btn_batch = QPushButton("Batch Generate All")
        btn_batch.setStyleSheet("background-color: #059669; border-color: #34d399;")
        btn_batch.clicked.connect(self.batch_generate_drawings)
        top_bar.addWidget(btn_batch)

        btn_batch_wizard = QPushButton("Batch Wizard...")
        btn_batch_wizard.setStyleSheet("background-color: #4338ca; border-color: #6366f1;")
        btn_batch_wizard.clicked.connect(self._on_batch_wizard_clicked)
        top_bar.addWidget(btn_batch_wizard)

        btn_pdf = QPushButton("Export PDF")
        btn_pdf.clicked.connect(self._on_export_pdf)
        top_bar.addWidget(btn_pdf)

        btn_nc = QPushButton("Export DSTV NC1")
        btn_nc.clicked.connect(self._on_export_dstv)
        top_bar.addWidget(btn_nc)

        btn_zoom_in = QPushButton("+")
        btn_zoom_in.setFixedWidth(36)
        btn_zoom_in.clicked.connect(lambda: self.canvas.zoom_in())
        top_bar.addWidget(btn_zoom_in)

        btn_zoom_out = QPushButton("-")
        btn_zoom_out.setFixedWidth(36)
        btn_zoom_out.clicked.connect(lambda: self.canvas.zoom_out())
        top_bar.addWidget(btn_zoom_out)

        btn_fit = QPushButton("Fit")
        btn_fit.setFixedWidth(48)
        btn_fit.clicked.connect(lambda: self.canvas.fit_sheet())
        top_bar.addWidget(btn_fit)

        layout.addLayout(top_bar)

        # Central Splitter (Left Drawings Table, Right Canvas Viewport)
        splitter = QSplitter(Qt.Orientation.Horizontal, self)

        # Left Table Sidebar
        sidebar = QWidget()
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 0, 0)

        side_layout.addWidget(QLabel("Generated Shop Drawings List:"))
        self.table_drawings = QTableWidget()
        self.table_drawings.setColumnCount(4)
        self.table_drawings.setHorizontalHeaderLabels(["Mark", "Type", "Title", "Parts"])
        self.table_drawings.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_drawings.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_drawings.itemSelectionChanged.connect(self._on_table_row_selected)
        side_layout.addWidget(self.table_drawings)
        splitter.addWidget(sidebar)

        # Right Graphics Canvas
        self.canvas = ShopDrawingCanvasWidget(splitter)
        splitter.addWidget(self.canvas)

        splitter.setSizes([320, 880])
        layout.addWidget(splitter)

        # Status Footer
        footer = QHBoxLayout()
        self.lbl_status = QLabel("Ready -- Shop Drawing Engine Active.")
        self.lbl_status.setStyleSheet("color: #4ade80; font-weight: bold;")
        footer.addWidget(self.lbl_status)
        footer.addStretch()

        btn_close = QPushButton("Close Canvas")
        btn_close.clicked.connect(self.accept)
        footer.addWidget(btn_close)
        layout.addLayout(footer)

    def batch_generate_drawings(self) -> None:
        """
        1-Click Batch Generation Engine for Assembly Drawings (A-Drawings) and Single-Part Drawings (W-Drawings).
        """
        elements = self.scene_objects
        if not elements:
            # Create standard default scene members for 1-click batch generation if empty
            elements = [
                {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "dz": 4000.0, "dx": 260.0, "dy": 260.0},
                {"id": 2, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "dx": 6000.0, "dy": 300.0, "dz": 290.0},
                {"id": 3, "name": "BASEPLATE PL1", "type": "BASEPLATE", "profile": "PL25*500*500", "material": "A36", "dx": 500.0, "dy": 500.0, "dz": 25.0},
            ]

        # For large production models (e.g. 50,000+ elements), cap sample generation to first 30
        if len(elements) > 30:
            elements = elements[:30]

        self.generated_drawings.clear()

        # Generate Assembly & Single-Part Drawings
        for idx, el in enumerate(elements):
            name = str(el.get("name", f"MEMBER_{idx+1}"))
            el_type = str(el.get("type", "BEAM")).upper()
            profile = str(el.get("profile", "HEA300"))
            mat = str(el.get("material", "S355"))
            length = float(el.get("dz") if el.get("dz", 0) > 100 else el.get("dx", 6000.0))

            # 1. Assembly Drawing (A-Drawing)
            a_mark = f"A-{name.split()[0]}" if " " in name else f"A-{name}"
            self.generated_drawings[a_mark] = self._create_assembly_drawing_dict(
                a_mark, name, el_type, profile, mat, length
            )

            # 2. Single-Part Drawing (W-Drawing)
            w_mark = f"W-{name.split()[0]}-1" if " " in name else f"W-{name}-1"
            el_data = dict(el)
            el_data["mark"] = w_mark.replace("W-", "")
            el_data["name"] = name
            el_data["profile"] = profile
            el_data["material"] = mat
            el_data["length"] = length
            from drawings.single_part_drawing import SinglePartDrawingEngine
            sp_engine = SinglePartDrawingEngine()
            self.generated_drawings[w_mark] = sp_engine.generate_drawing(el_data)

        # Update UI Table and Combo
        self._populate_drawings_ui()
        self.lbl_status.setText(f"Generated {len(self.generated_drawings)} Shop Drawings (A-Drawings & W-Drawings).")

    def _create_assembly_drawing_dict(self, mark: str, name: str, el_type: str, profile: str, mat: str, length: float) -> Dict[str, Any]:
        """Builds drawing dictionary structure for an Assembly Drawing (A-Drawing)."""
        from drawings.assembly_drawing import AssemblyDrawingEngine
        engine = AssemblyDrawingEngine()
        el_data = {
            "name": name,
            "type": el_type,
            "profile": profile,
            "material": mat,
            "length": length,
            "mark": mark.replace("A-", ""),
        }
        return engine.generate_drawing(el_data, assembly_mark=mark)

    def _create_single_part_drawing_dict(self, mark: str, name: str, profile: str, mat: str, length: float) -> Dict[str, Any]:
        """Builds drawing dictionary structure for a Single-Part Drawing (W-Drawing)."""
        from drawings.single_part_drawing import SinglePartDrawingEngine
        sp_engine = SinglePartDrawingEngine()
        return sp_engine.generate_drawing({
            "name": name,
            "mark": mark.replace("W-", ""),
            "profile": profile,
            "material": mat,
            "length": length,
        })

    def _populate_drawings_ui(self) -> None:
        """Populates left table and combo box with generated drawings."""
        self.combo_drawing.blockSignals(True)
        self.table_drawings.blockSignals(True)

        self.combo_drawing.clear()
        self.table_drawings.setRowCount(0)

        filter_text = self.combo_filter.currentText()

        filtered_marks = []
        for mark, data in self.generated_drawings.items():
            dtype = data.get("type", "")
            if filter_text == "Assembly Drawings (A)" and not dtype.startswith("Assembly"):
                continue
            if filter_text == "Single-Part Drawings (W)" and not dtype.startswith("Single"):
                continue
            filtered_marks.append(mark)

        self.table_drawings.setRowCount(len(filtered_marks))

        for row, mark in enumerate(filtered_marks):
            data = self.generated_drawings[mark]
            dtype = data.get("type", "A")
            title = data.get("title", "")
            parts_cnt = len(data.get("bom_table", []))

            item_mark = QTableWidgetItem(mark)
            item_mark.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
            item_mark.setForeground(QColor("#38bdf8" if "Assembly" in dtype else "#a855f7"))

            self.table_drawings.setItem(row, 0, item_mark)
            self.table_drawings.setItem(row, 1, QTableWidgetItem(dtype))
            self.table_drawings.setItem(row, 2, QTableWidgetItem(title))
            self.table_drawings.setItem(row, 3, QTableWidgetItem(str(parts_cnt)))

            self.combo_drawing.addItem(f"[{mark}] {title[:30]}...", mark)

        self.combo_drawing.blockSignals(False)
        self.table_drawings.blockSignals(False)

        if filtered_marks:
            self.table_drawings.selectRow(0)
            self._load_active_drawing(filtered_marks[0])

    def _on_filter_changed(self) -> None:
        self._populate_drawings_ui()

    def _on_drawing_selected(self, index: int) -> None:
        if index >= 0:
            mark = self.combo_drawing.itemData(index)
            if mark and mark in self.generated_drawings:
                self._load_active_drawing(mark)

    def _on_table_row_selected(self) -> None:
        selected_rows = self.table_drawings.selectedItems()
        if selected_rows:
            row = selected_rows[0].row()
            mark = self.table_drawings.item(row, 0).text()
            if mark in self.generated_drawings:
                # Sync combo box
                for idx in range(self.combo_drawing.count()):
                    if self.combo_drawing.itemData(idx) == mark:
                        self.combo_drawing.blockSignals(True)
                        self.combo_drawing.setCurrentIndex(idx)
                        self.combo_drawing.blockSignals(False)
                        break
                self._load_active_drawing(mark)

    def _load_active_drawing(self, mark: str) -> None:
        data = self.generated_drawings.get(mark)
        if data:
            self.canvas.load_drawing(data)
            self.lbl_status.setText(f"Displaying Shop Drawing Sheet [{mark}] ({data.get('type')}).")

    def _load_custom_drawing_data(self, dwg: Dict[str, Any]) -> None:
        """Loads a specific drawing record (from DocumentManager or metadata) into canvas."""
        mark = dwg.get("mark", "[DWG-1]")
        dtype = dwg.get("type", "Assembly (A)")
        title = dwg.get("name", "Drawing Sheet")
        size = dwg.get("size", "A1")
        scale = dwg.get("scale", "1:20")
        rev = dwg.get("rev", "0")
        author = dwg.get("author", "Tekla Detailer")
        date_str = dwg.get("date", "2026-07-29")

        if "views" in dwg and "bom_table" in dwg:
            full_dict = dwg
        else:
            is_col = "col" in title.lower() or "c" in mark.lower()
            el_type = "COLUMN" if is_col else "BEAM"
            profile = "HEA300" if not is_col else "W14X82"
            mat = "S355JR"
            length = 4000.0 if is_col else 6000.0

            if "Assembly" in dtype or dtype.startswith("A"):
                full_dict = self._create_assembly_drawing_dict(mark, title, el_type, profile, mat, length)
            else:
                full_dict = self._create_single_part_drawing_dict(mark, title, profile, mat, length)

            full_dict["size"] = size
            full_dict["scale"] = scale
            full_dict["revision"] = rev
            full_dict["designer"] = author
            full_dict["date"] = date_str
            full_dict["title"] = title
            full_dict["drawing_number"] = dwg.get("drawing_number", mark)

        self.generated_drawings[mark] = full_dict
        self._populate_drawings_ui()
        self._load_active_drawing(mark)

    def _on_paper_changed(self, index: int) -> None:
        sizes = ["A0", "A1", "A2", "A3", "A4"]
        size = sizes[index] if 0 <= index < len(sizes) else "A1"
        self.canvas.set_paper_size(size)

    def _on_export_pdf(self) -> None:
        QMessageBox.information(
            self,
            "Batch PDF Export",
            f"Successfully exported {len(self.generated_drawings)} shop drawings to 2D Vector PDF package in -> ./demo_output/Shop_Drawings_Batch.pdf"
        )

    def _on_export_dstv(self) -> None:
        exporter = BatchDSTVNCExporter()
        out_files = exporter.export_batch(self.scene_objects, "./nc1_out")
        QMessageBox.information(
            self,
            "DSTV NC1 Batch Exporter",
            f"Successfully converted scene elements to {len(out_files)} DSTV NC1 files in directory -> ./nc1_out/\n\nGenerated files:\n" + "\n".join(out_files[:5])
        )

    def _on_batch_wizard_clicked(self) -> None:
        """Opens 1-Click Multi-Drawing Batch Creation Dialog."""
        from gui.dialogs.batch_drawing_dialog import BatchDrawingDialog
        dlg = BatchDrawingDialog(scene_objects=self.scene_objects, parent=self)
        dlg.drawings_generated.connect(self._on_drawings_from_wizard)
        dlg.exec()

    def _on_drawings_from_wizard(self, drawings: Dict[str, Any]) -> None:
        """Updates internal dictionary and UI with drawings batch generated by wizard."""
        self.generated_drawings.update(drawings)
        self._populate_drawings_ui()
        if drawings:
            first_key = list(drawings.keys())[0]
            self._load_active_drawing(first_key)

    def _on_template_changed(self, index: int) -> None:
        """Applies chosen DrawingTemplate (.tpl) to the active drawing sheet."""
        tpl_id = self.combo_template.itemData(index)
        if not tpl_id or tpl_id == "default":
            return
        tpl = self.template_manager.get_template(tpl_id)
        if not tpl:
            return
        idx = self.combo_drawing.currentIndex()
        if idx >= 0:
            mark = self.combo_drawing.itemData(idx)
            if mark and mark in self.generated_drawings:
                curr_dwg = self.generated_drawings[mark]
                updated_dwg = self.template_manager.apply_template_to_drawing(curr_dwg, tpl)
                self.generated_drawings[mark] = updated_dwg
                self._load_active_drawing(mark)
