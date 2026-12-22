"""
gui/dialogs/multiview_drawing_dialog.py

Interactive Tekla-Themed Multi-View Drawing Generator & Automated Dimensioning Dialog
(Tekla Structures General Arrangement [GA] & Assembly Drawing Parity / Ctrl+Alt+G).
Features live 2D drawing sheet preview with 4 orthographic views, automated dimension chains,
datum level markers, part mark tags, Title Block metadata editor, and vector PDF/SVG export.
"""

from __future__ import annotations
import os
import math
from typing import Optional, Dict, Any, List

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QPushButton, QGroupBox, QTabWidget, QWidget, QFileDialog, QMessageBox
)
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPolygonF
)

from core.drawing_layout_engine import SheetSize, DrawingWatermark, TitleBlockData
from core.peb_tapered_frame import PEBFrameParameters
from core.drawing_multiview_engine import MultiViewDrawingEngine, DrawingView


class MultiViewDrawingWidget(QWidget):
    """Interactive canvas rendering full multi-view drawing sheet."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.sheet_data: Optional[Dict[str, Any]] = None
        self.setMinimumSize(600, 360)
        self.setStyleSheet("background-color: #1e1e24; border-radius: 6px;")

    def update_sheet(self, sheet_data: Dict[str, Any]):
        self.sheet_data = sheet_data
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#1e1e24"))

        if not self.sheet_data:
            painter.end()
            return

        sheet_w = self.sheet_data["sheet_width_mm"]
        sheet_h = self.sheet_data["sheet_height_mm"]

        # Scale sheet to fit widget with margin
        margin = 25.0
        avail_w = w - 2 * margin
        avail_h = h - 2 * margin

        scale = min(avail_w / sheet_w, avail_h / sheet_h)
        draw_w = sheet_w * scale
        draw_h = sheet_h * scale

        ox = margin + (avail_w - draw_w) / 2.0
        oy = margin + (avail_h - draw_h) / 2.0

        # Draw White Paper Sheet
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        painter.setPen(QPen(QColor("#000000"), 1.0))
        painter.drawRect(QRectF(ox, oy, draw_w, draw_h))

        # Margin Border
        m_s = 15.0 * scale
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#000000"), 0.8))
        painter.drawRect(QRectF(ox + m_s, oy + m_s, draw_w - 2 * m_s, draw_h - 2 * m_s))

        # Render Views
        views: List[DrawingView] = self.sheet_data.get("views", [])
        for v in views:
            vx = ox + v.box_x * scale
            vy = oy + (sheet_h - v.box_y - v.box_h) * scale
            vw = v.box_w * scale
            vh = v.box_h * scale

            # View Boundary (subtle dashed box)
            painter.setPen(QPen(QColor("#D0D0D0"), 0.5, Qt.PenStyle.DashLine))
            painter.drawRect(QRectF(vx, vy, vw, vh))

            # View Title
            painter.setFont(QFont("Arial", max(6, int(10 * scale)), QFont.Weight.Bold))
            painter.setPen(QPen(QColor("#003366"), 1.0))
            painter.drawText(int(vx + 4), int(vy + 12 * scale), f"{v.title} ({v.scale_label})")

            # Lines
            for l in v.lines:
                lx1 = ox + l.x1 * scale
                ly1 = oy + (sheet_h - l.y1) * scale
                lx2 = ox + l.x2 * scale
                ly2 = oy + (sheet_h - l.y2) * scale

                pen = QPen(QColor(l.stroke), max(0.5, l.width * scale))
                if l.dash:
                    pen.setStyle(Qt.PenStyle.DashLine)
                painter.setPen(pen)
                painter.drawLine(int(lx1), int(ly1), int(lx2), int(ly2))

            # Dimensions
            for d in v.dimensions:
                dx1 = ox + d.x1 * scale
                dy1 = oy + (sheet_h - d.y1) * scale
                dx2 = ox + d.x2 * scale
                dy2 = oy + (sheet_h - d.y2) * scale

                painter.setPen(QPen(QColor(d.stroke), 0.7))
                painter.drawLine(int(dx1), int(dy1), int(dx2), int(dy2))

                # Tick Marks
                painter.drawLine(int(dx1 - 2), int(dy1 - 2), int(dx1 + 2), int(dy1 + 2))
                painter.drawLine(int(dx2 - 2), int(dy2 - 2), int(dx2 + 2), int(dy2 + 2))

                # Text
                painter.setFont(QFont("Arial", max(5, int(7 * scale))))
                mx = (dx1 + dx2) / 2.0
                my = (dy1 + dy2) / 2.0 - 2
                painter.drawText(int(mx - 20), int(my), d.dim_text)

            # Datum Level Symbols (Inverted Triangle)
            for dt in v.datums:
                dtx = ox + dt.x * scale
                dty = oy + (sheet_h - dt.y) * scale

                tri = QPolygonF([
                    QPointF(dtx, dty),
                    QPointF(dtx - 4 * scale, dty - 6 * scale),
                    QPointF(dtx + 4 * scale, dty - 6 * scale)
                ])
                painter.setBrush(QBrush(QColor("#333333")))
                painter.setPen(QPen(QColor("#333333"), 0.5))
                painter.drawPolygon(tri)

                painter.setFont(QFont("Arial", max(5, int(7 * scale)), QFont.Weight.Bold))
                painter.drawText(int(dtx + 6 * scale), int(dty - 2 * scale), f"\u25bd +{dt.elevation_m:.3f} {dt.label}")

            # Part Marks
            for pm in v.part_marks:
                tx = ox + pm.target_x * scale
                ty = oy + (sheet_h - pm.target_y) * scale
                lx = ox + pm.tag_x * scale
                ly = oy + (sheet_h - pm.tag_y) * scale

                painter.setPen(QPen(QColor(pm.stroke), 0.6))
                painter.drawLine(int(tx), int(ty), int(lx), int(ly))
                painter.setFont(QFont("Consolas", max(5, int(7 * scale)), QFont.Weight.Bold))
                painter.drawText(int(lx + 2), int(ly), pm.mark_text)

        # Title Block Box
        tb_w = 180.0 * scale
        tb_h = 70.0 * scale
        tb_x = ox + draw_w - m_s - tb_w
        tb_y = oy + draw_h - m_s - tb_h

        painter.setBrush(QBrush(QColor("#F8F9FA")))
        painter.setPen(QPen(QColor("#000000"), 1.0))
        painter.drawRect(QRectF(tb_x, tb_y, tb_w, tb_h))

        meta: TitleBlockData = self.sheet_data["title_metadata"]
        painter.setFont(QFont("Arial", max(6, int(11 * scale)), QFont.Weight.Bold))
        painter.setPen(QColor("#000000"))
        painter.drawText(int(tb_x + 6), int(tb_y + 14 * scale), meta.project_name)

        painter.setFont(QFont("Arial", max(5, int(9 * scale))))
        painter.drawText(int(tb_x + 6), int(tb_y + 28 * scale), meta.drawing_title)

        painter.setFont(QFont("Arial", max(5, int(7.5 * scale))))
        painter.drawText(int(tb_x + 6), int(tb_y + 42 * scale), f"DWG: {meta.drawing_number}  REV: {meta.current_rev}")
        painter.drawText(int(tb_x + 6), int(tb_y + 54 * scale), f"SCALE: {meta.scale_str}  DATE: {meta.date_str}")
        painter.drawText(int(tb_x + 6), int(tb_y + 64 * scale), f"BY: {meta.drawn_by}  CHK: {meta.checked_by}")

        # Watermark Stamp
        wm = self.sheet_data.get("watermark", "")
        if wm and wm != "None":
            painter.save()
            painter.translate(ox + draw_w / 2.0, oy + draw_h / 2.0)
            painter.rotate(-25)
            painter.setFont(QFont("Arial", max(12, int(42 * scale)), QFont.Weight.Bold))
            painter.setPen(QPen(QColor(255, 0, 0, 45), 2.0))
            painter.drawText(QRectF(-250, -30, 500, 60), Qt.AlignmentFlag.AlignCenter, wm)
            painter.restore()

        painter.end()


class MultiViewDrawingDialog(QDialog):
    """
    Automated Multi-View Drawing Generation & Automated Dimensioning Dialog.
    Tekla Structures GA & Assembly Drawing Parity (Ctrl+Alt+G).
    """
    drawing_generated = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Automated Multi-View GA Drawing Generator (Ctrl+Alt+G)")
        self.resize(980, 720)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e222d;
                color: #e6e6e6;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #363c4e;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
                color: #58a6ff;
            }
            QLabel {
                color: #c9d1d9;
            }
            QLineEdit, QComboBox {
                background-color: #0f1117;
                border: 1px solid #30363d;
                border-radius: 4px;
                padding: 4px 6px;
                color: #f0f6fc;
            }
            QPushButton {
                background-color: #21262d;
                border: 1px solid #363c4e;
                border-radius: 4px;
                padding: 6px 14px;
                color: #c9d1d9;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #30363d;
                border-color: #8b949e;
            }
            QPushButton#primary_btn {
                background-color: #238636;
                border-color: #2ea043;
                color: #ffffff;
            }
            QPushButton#primary_btn:hover {
                background-color: #2ea043;
            }
        """)

        self.params = PEBFrameParameters()
        self.title_meta = TitleBlockData(
            project_name="PEB INDUSTRIAL COMPLEX",
            drawing_title="PORTAL FRAME & ROOF FRAMING GA",
            drawing_number="GA-101",
            drawn_by="TEKLA-AI",
            checked_by="QC",
            scale_str="1:100 / 1:20"
        )
        self.sheet_data: Optional[Dict[str, Any]] = None

        self._init_ui()
        self._regenerate_drawing()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 1. Live MultiView Sheet Preview
        self.sheet_widget = MultiViewDrawingWidget(self)
        main_layout.addWidget(self.sheet_widget, stretch=3)

        # 2. Controls & Metadata Form
        ctrl_group = QGroupBox("Drawing Sheet & Title Block Parameters")
        l_ctrl = QGridLayout(ctrl_group)

        l_ctrl.addWidget(QLabel("Sheet Size:"), 0, 0)
        self.cb_sheet = QComboBox()
        self.cb_sheet.addItems([s.value for s in SheetSize])
        l_ctrl.addWidget(self.cb_sheet, 0, 1)

        l_ctrl.addWidget(QLabel("Watermark Stamp:"), 0, 2)
        self.cb_watermark = QComboBox()
        self.cb_watermark.addItems([w.value for w in DrawingWatermark])
        self.cb_watermark.setCurrentText(DrawingWatermark.ISSUED_FOR_FABRICATION.value)
        l_ctrl.addWidget(self.cb_watermark, 0, 3)

        l_ctrl.addWidget(QLabel("Project Name:"), 1, 0)
        self.ed_proj = QLineEdit(self.title_meta.project_name)
        l_ctrl.addWidget(self.ed_proj, 1, 1)

        l_ctrl.addWidget(QLabel("Drawing Title:"), 1, 2)
        self.ed_title = QLineEdit(self.title_meta.drawing_title)
        l_ctrl.addWidget(self.ed_title, 1, 3)

        l_ctrl.addWidget(QLabel("Drawing No:"), 2, 0)
        self.ed_dwg_no = QLineEdit(self.title_meta.drawing_number)
        l_ctrl.addWidget(self.ed_dwg_no, 2, 1)

        l_ctrl.addWidget(QLabel("Drawn / Checked:"), 2, 2)
        drawn_layout = QHBoxLayout()
        self.ed_drawn = QLineEdit(self.title_meta.drawn_by)
        self.ed_chk = QLineEdit(self.title_meta.checked_by)
        drawn_layout.addWidget(self.ed_drawn)
        drawn_layout.addWidget(self.ed_chk)
        l_ctrl.addLayout(drawn_layout, 2, 3)

        main_layout.addWidget(ctrl_group, stretch=1)

        # 3. Action Buttons (Export PDF / SVG / Close)
        btn_layout = QHBoxLayout()
        self.btn_export_pdf = QPushButton("Export Vector PDF...")
        self.btn_export_pdf.setObjectName("primary_btn")
        self.btn_export_svg = QPushButton("Export SVG...")
        self.btn_cancel = QPushButton("Close")

        btn_layout.addWidget(self.btn_export_pdf)
        btn_layout.addWidget(self.btn_export_svg)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_layout)

        # Wire Signals
        self.cb_sheet.currentIndexChanged.connect(self._regenerate_drawing)
        self.cb_watermark.currentIndexChanged.connect(self._regenerate_drawing)
        self.ed_proj.textChanged.connect(self._regenerate_drawing)
        self.ed_title.textChanged.connect(self._regenerate_drawing)
        self.ed_dwg_no.textChanged.connect(self._regenerate_drawing)
        self.ed_drawn.textChanged.connect(self._regenerate_drawing)
        self.ed_chk.textChanged.connect(self._regenerate_drawing)

        self.btn_export_pdf.clicked.connect(self._on_export_pdf)
        self.btn_export_svg.clicked.connect(self._on_export_svg)
        self.btn_cancel.clicked.connect(self.reject)

    def _sync_metadata(self):
        self.title_meta.project_name = self.ed_proj.text()
        self.title_meta.drawing_title = self.ed_title.text()
        self.title_meta.drawing_number = self.ed_dwg_no.text()
        self.title_meta.drawn_by = self.ed_drawn.text()
        self.title_meta.checked_by = self.ed_chk.text()

    def _regenerate_drawing(self):
        self._sync_metadata()

        sheet_txt = self.cb_sheet.currentText()
        sel_sheet = SheetSize.ISO_A1
        for s in SheetSize:
            if s.value == sheet_txt:
                sel_sheet = s
                break

        wm_txt = self.cb_watermark.currentText()
        sel_wm = DrawingWatermark.ISSUED_FOR_FABRICATION
        for w in DrawingWatermark:
            if w.value == wm_txt:
                sel_wm = w
                break

        self.sheet_data = MultiViewDrawingEngine.generate_peb_multiview(
            params=self.params,
            sheet_size=sel_sheet,
            title_meta=self.title_meta,
            watermark=sel_wm
        )
        self.sheet_widget.update_sheet(self.sheet_data)

    def _on_export_pdf(self):
        self._sync_metadata()
        self._regenerate_drawing()
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export Vector PDF Drawing", f"{self.title_meta.drawing_number}.pdf", "PDF Files (*.pdf)"
        )
        if filepath:
            MultiViewDrawingEngine.export_multiview_pdf(self.sheet_data, filepath)
            QMessageBox.information(self, "Export Complete", f"Vector PDF successfully generated:\n{filepath}")

    def _on_export_svg(self):
        self._sync_metadata()
        self._regenerate_drawing()
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export SVG Drawing", f"{self.title_meta.drawing_number}.svg", "SVG Files (*.svg)"
        )
        if filepath:
            svg_content = MultiViewDrawingEngine.export_multiview_svg(self.sheet_data)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(svg_content)
            QMessageBox.information(self, "Export Complete", f"SVG successfully generated:\n{filepath}")
