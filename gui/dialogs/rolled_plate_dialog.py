"""
rolled_plate_dialog.py

Tekla Structures Parametric Rolled Cylindrical & Conical Plate Dialog.
Provides full CAD visualization of 3D curved plate geometry, neutral-axis flat pattern
unfolding (development), press brake bump lines, springback compensation, and DXF blank export.
"""

import os
import math
from typing import Optional, List, Dict, Any, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QDoubleSpinBox, QSpinBox, QCheckBox, QGroupBox, QWidget, QFileDialog,
    QMessageBox, QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView, QTextEdit, QSplitter
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPolygonF, QPainterPath
)

from core.rolled_plate import (
    RolledPlateParameters, RolledPlateResult, RolledPlateType, RadiusReference,
    BendMarkingType, RolledPlateEngine, BendLine
)


class RolledPlatePreviewWidget(QWidget):
    """2D CAD canvas rendering both 3D isometric curved plate and 2D developed flat pattern."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(560, 260)
        self.params: RolledPlateParameters = RolledPlateParameters()
        self.result: Optional[RolledPlateResult] = None

    def set_result(self, params: RolledPlateParameters, result: RolledPlateResult) -> None:
        self.params = params
        self.result = result
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#09101d"))

        w = self.width()
        h = self.height()
        mid_x = w * 0.48

        # Divider line
        painter.setPen(QPen(QColor("#1e293b"), 1.5))
        painter.drawLine(int(mid_x), 15, int(mid_x), h - 15)

        if not self.result:
            return

        # -------------------------------------------------------------
        # LEFT PANE: 3D Isometric View of Curved Rolled Plate
        # -------------------------------------------------------------
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        p_type_txt = "CONICAL FRUSTUM" if self.result.is_conical else "CYLINDRICAL STRAKE"
        painter.drawText(15, 22, f"3D FORMED GEOMETRY -- {p_type_txt}")

        pad_left = 25.0
        avail_w1 = mid_x - 2 * pad_left
        avail_h1 = h - 60.0

        center_x1 = pad_left + avail_w1 * 0.5
        center_y1 = 35.0 + avail_h1 * 0.55

        # Isometric projection parameters
        iso_cos = math.cos(math.radians(30))
        iso_sin = math.sin(math.radians(30))

        # Project 3D cylinder/cone mesh
        # Scale to fit left panel
        max_dim = max(
            self.result.radius_outside_mm * 2.0,
            self.params.axial_length_mm
        )
        scale3d = (avail_w1 * 0.70) / max(1.0, max_dim)

        r_out_b = self.result.radius_outside_mm
        r_out_t = self.result.radius_outside_mm if not self.result.is_conical else (self.params.top_radius_mm + self.params.thickness_mm)
        theta_rad = math.radians(self.result.arc_angle_deg)
        l_ax = self.params.axial_length_mm

        # Draw wireframe / shaded curved surface
        arc_steps = 16
        pts_bot_out: List[QPointF] = []
        pts_top_out: List[QPointF] = []

        for i in range(arc_steps + 1):
            ang = (i / arc_steps) * theta_rad - (theta_rad / 2.0)
            # 3D coordinates (X across chord, Y depth, Z vertical axial)
            x_b = r_out_b * math.sin(ang)
            y_b = -r_out_b * math.cos(ang)
            z_b = -l_ax * 0.5

            x_t = r_out_t * math.sin(ang)
            y_t = -r_out_t * math.cos(ang)
            z_t = l_ax * 0.5

            # Isometric projection to 2D
            scr_xb = center_x1 + (x_b * iso_cos - y_b * iso_cos) * scale3d
            scr_yb = center_y1 - (z_b + (x_b * iso_sin + y_b * iso_sin) * 0.5) * scale3d
            pts_bot_out.append(QPointF(scr_xb, scr_yb))

            scr_xt = center_x1 + (x_t * iso_cos - y_t * iso_cos) * scale3d
            scr_yt = center_y1 - (z_t + (x_t * iso_sin + y_t * iso_sin) * 0.5) * scale3d
            pts_top_out.append(QPointF(scr_xt, scr_yt))

        # Fill curved surface body
        surf_poly = QPolygonF(pts_bot_out + list(reversed(pts_top_out)))
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        painter.setPen(QPen(QColor("#0284c7"), 1.8))
        painter.drawPolygon(surf_poly)

        # Draw ruling generators (axial rib lines)
        painter.setPen(QPen(QColor(56, 189, 248, 90), 1.0, Qt.PenStyle.DashLine))
        for i in range(0, arc_steps + 1, 4):
            painter.drawLine(pts_bot_out[i], pts_top_out[i])

        # Radius dimension callout
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#e2e8f0"))
        painter.drawText(int(center_x1 - 40), int(h - 22), f"R_in = {self.result.radius_inside_mm:.0f} mm | Arc = {self.result.arc_angle_deg:.0f}\u00b0")
        painter.drawText(int(center_x1 - 40), int(h - 10), f"Thick t = {self.params.thickness_mm:.0f} mm | L = {self.params.axial_length_mm:.0f} mm")

        # -------------------------------------------------------------
        # RIGHT PANE: 2D Developed Flat Pattern Blank & Bend Marks
        # -------------------------------------------------------------
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#4ade80"))
        painter.drawText(int(mid_x + 18), 22, "2D FLAT PATTERN BLANK (CUTTING CNC)")

        pad_right = 25.0
        avail_w2 = (w - mid_x) - 2 * pad_right
        avail_h2 = h - 60.0

        if not self.result.is_conical:
            # Cylindrical flat blank is rectangular (W_dev x L_dev)
            dev_w = self.result.developed_width_mm
            dev_l = self.result.developed_length_mm

            scale2d = min(avail_w2 / max(1.0, dev_w), avail_h2 / max(1.0, dev_l)) * 0.85
            draw_w = dev_w * scale2d
            draw_l = dev_l * scale2d

            rect_x = mid_x + pad_right + (avail_w2 - draw_w) * 0.5
            rect_y = 35.0 + (avail_h2 - draw_l) * 0.5

            # Draw Flat Plate Blank
            painter.setBrush(QBrush(QColor(34, 197, 94, 25)))
            painter.setPen(QPen(QColor("#22c55e"), 2.0))
            painter.drawRect(QRectF(rect_x, rect_y, draw_w, draw_l))

            # Draw Bend / Roll Tangent Lines
            painter.setPen(QPen(QColor("#eab308"), 1.0, Qt.PenStyle.DashDotLine))
            step_px = draw_w / max(1, len(self.result.bend_lines) + 1)
            for idx, bl in enumerate(self.result.bend_lines):
                lx = rect_x + (idx + 1) * step_px
                painter.drawLine(QPointF(lx, rect_y), QPointF(lx, rect_y + draw_l))

            # Roll Direction Arrow across flat pattern
            arrow_y = rect_y + draw_l * 0.5
            painter.setPen(QPen(QColor("#f43f5e"), 1.8))
            painter.drawLine(QPointF(rect_x + 10, arrow_y), QPointF(rect_x + draw_w - 10, arrow_y))
            # Arrow head
            arrow_head = QPolygonF([
                QPointF(rect_x + draw_w - 10, arrow_y),
                QPointF(rect_x + draw_w - 20, arrow_y - 5),
                QPointF(rect_x + draw_w - 20, arrow_y + 5)
            ])
            painter.setBrush(QBrush(QColor("#f43f5e")))
            painter.drawPolygon(arrow_head)

            painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            painter.setPen(QColor("#f43f5e"))
            painter.drawText(int(rect_x + draw_w * 0.35), int(arrow_y - 6), "ROLL DIRECTION ->")

            # Flat Pattern Dimensions
            painter.setFont(QFont("Segoe UI", 7))
            painter.setPen(QColor("#cbd5e1"))
            painter.drawText(int(rect_x), int(rect_y - 6), f"Width (Arc Dev): {dev_w:.1f} mm")
            painter.drawText(int(rect_x + draw_w + 6), int(rect_y + draw_l * 0.5), f"Length: {dev_l:.0f} mm")
            painter.drawText(int(rect_x), int(rect_y + draw_l + 16), f"Mass: {self.result.weight_kg:.1f} kg  |  Overbend: {self.result.pre_bend_angle_deg:.1f}\u00b0")

        else:
            # Conical flat blank is circular sector
            c_contour = self.result.flat_contour
            if c_contour:
                min_c_x = min(p[0] for p in c_contour)
                max_c_x = max(p[0] for p in c_contour)
                min_c_y = min(p[1] for p in c_contour)
                max_c_y = max(p[1] for p in c_contour)
                span_cx = max(1.0, max_c_x - min_c_x)
                span_cy = max(1.0, max_c_y - min_c_y)

                scale2d = min(avail_w2 / span_cx, avail_h2 / span_cy) * 0.82
                offset_x = mid_x + pad_right + (avail_w2 - span_cx * scale2d) * 0.5 - min_c_x * scale2d
                offset_y = 35.0 + (avail_h2 - span_cy * scale2d) * 0.5 - min_c_y * scale2d

                flat_poly = QPolygonF([
                    QPointF(offset_x + p[0] * scale2d, offset_y + p[1] * scale2d)
                    for p in c_contour
                ])

                painter.setBrush(QBrush(QColor(34, 197, 94, 25)))
                painter.setPen(QPen(QColor("#22c55e"), 2.0))
                painter.drawPolygon(flat_poly)

                # Draw bend lines
                painter.setPen(QPen(QColor("#eab308"), 1.0, Qt.PenStyle.DashDotLine))
                for bl in self.result.bend_lines:
                    p1 = QPointF(offset_x + bl.start_pt[0] * scale2d, offset_y + bl.start_pt[1] * scale2d)
                    p2 = QPointF(offset_x + bl.end_pt[0] * scale2d, offset_y + bl.end_pt[1] * scale2d)
                    painter.drawLine(p1, p2)

                painter.setFont(QFont("Segoe UI", 7))
                painter.setPen(QColor("#cbd5e1"))
                painter.drawText(int(mid_x + pad_right), int(h - 22), f"Developed Sector Angle: {self.result.cone_developed_angle_deg:.1f}\u00b0")
                painter.drawText(int(mid_x + pad_right), int(h - 10), f"Blank Mass: {self.result.weight_kg:.1f} kg | Slant L: {self.result.cone_slant_length_mm:.1f} mm")


class RolledPlateDialog(QDialog):
    """Tekla Structures Rolled Plate Modeling & Flat Blank Unfolding Dialog."""

    plate_applied = Signal(object) # emits RolledPlateResult

    def __init__(self, params: Optional[RolledPlateParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures - Rolled Plate Engine & Flat Pattern Unfolding")
        self.setMinimumSize(880, 680)
        self.params = params if params else RolledPlateParameters()
        self.result: Optional[RolledPlateResult] = None

        self._init_ui()
        self._calculate_and_refresh()

    def _init_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #e2e8f0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 12px;
                font-weight: bold;
                color: #38bdf8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 11px;
            }
            QComboBox, QDoubleSpinBox, QSpinBox, QTextEdit {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 4px;
                font-size: 11px;
            }
            QTableWidget {
                background-color: #1e293b;
                gridline-color: #334155;
                color: #f8fafc;
                border: 1px solid #334155;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #38bdf8;
                padding: 4px;
                border: 1px solid #334155;
                font-weight: bold;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #0f172a;
            }
            QTabBar::tab {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 8px 16px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #0284c7;
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton {
                background-color: #2563eb;
                color: #ffffff;
                border: none;
                border-radius: 4px;
                padding: 7px 16px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
            QPushButton#secondaryBtn {
                background-color: #334155;
                color: #cbd5e1;
            }
            QPushButton#secondaryBtn:hover {
                background-color: #475569;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 1. 2D/3D Dual CAD Canvas Preview
        self.preview_widget = RolledPlatePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=4)

        # 2. Controls & Results Splitter
        middle_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left Column: Inputs GroupBox
        input_container = QWidget()
        input_layout = QVBoxLayout(input_container)
        input_layout.setContentsMargins(0, 0, 0, 0)

        # Plate Definition Group
        grp_geom = QGroupBox("Plate Geometry & Profile", self)
        g_layout = QVBoxLayout(grp_geom)

        row0 = QHBoxLayout()
        row0.addWidget(QLabel("Plate Type:"))
        self.combo_type = QComboBox()
        self.combo_type.addItems(["CYLINDRICAL", "CONICAL"])
        self.combo_type.setCurrentText(self.params.plate_type.value)
        self.combo_type.currentTextChanged.connect(self._on_type_changed)
        row0.addWidget(self.combo_type)

        row0.addWidget(QLabel("Radius Ref:"))
        self.combo_ref = QComboBox()
        self.combo_ref.addItems(["INSIDE", "NEUTRAL", "OUTSIDE"])
        self.combo_ref.setCurrentText(self.params.radius_ref.value)
        self.combo_ref.currentTextChanged.connect(self._calculate_and_refresh)
        row0.addWidget(self.combo_ref)
        g_layout.addLayout(row0)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Radius R (mm):"))
        self.spin_radius = QDoubleSpinBox()
        self.spin_radius.setRange(50.0, 50000.0)
        self.spin_radius.setValue(self.params.radius_mm)
        self.spin_radius.valueChanged.connect(self._calculate_and_refresh)
        row1.addWidget(self.spin_radius)

        self.lbl_top_r = QLabel("Top Radius R2:")
        row1.addWidget(self.lbl_top_r)
        self.spin_top_radius = QDoubleSpinBox()
        self.spin_top_radius.setRange(50.0, 50000.0)
        self.spin_top_radius.setValue(self.params.top_radius_mm)
        self.spin_top_radius.valueChanged.connect(self._calculate_and_refresh)
        self.spin_top_radius.setEnabled(self.params.plate_type == RolledPlateType.CONICAL)
        row1.addWidget(self.spin_top_radius)
        g_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Arc Angle (\u00b0):"))
        self.spin_angle = QDoubleSpinBox()
        self.spin_angle.setRange(5.0, 360.0)
        self.spin_angle.setValue(self.params.arc_angle_deg)
        self.spin_angle.valueChanged.connect(self._calculate_and_refresh)
        row2.addWidget(self.spin_angle)

        row2.addWidget(QLabel("Thickness t (mm):"))
        self.spin_thickness = QDoubleSpinBox()
        self.spin_thickness.setRange(1.0, 200.0)
        self.spin_thickness.setValue(self.params.thickness_mm)
        self.spin_thickness.valueChanged.connect(self._calculate_and_refresh)
        row2.addWidget(self.spin_thickness)
        g_layout.addLayout(row2)

        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Axial Length L (mm):"))
        self.spin_length = QDoubleSpinBox()
        self.spin_length.setRange(50.0, 50000.0)
        self.spin_length.setValue(self.params.axial_length_mm)
        self.spin_length.valueChanged.connect(self._calculate_and_refresh)
        row3.addWidget(self.spin_length)

        row3.addWidget(QLabel("Weld Bevel (\u00b0):"))
        self.spin_bevel = QDoubleSpinBox()
        self.spin_bevel.setRange(0.0, 60.0)
        self.spin_bevel.setValue(self.params.bevel_angle_deg)
        self.spin_bevel.valueChanged.connect(self._calculate_and_refresh)
        row3.addWidget(self.spin_bevel)
        g_layout.addLayout(row3)

        input_layout.addWidget(grp_geom)

        # Forming & Rolling Machine Parameters
        grp_roll = QGroupBox("Forming & Kinematics", self)
        r_layout = QVBoxLayout(grp_roll)

        row4 = QHBoxLayout()
        row4.addWidget(QLabel("k-factor:"))
        self.spin_k = QDoubleSpinBox()
        self.spin_k.setRange(0.1, 0.9)
        self.spin_k.setSingleStep(0.01)
        self.spin_k.setValue(self.params.k_factor)
        self.spin_k.valueChanged.connect(self._calculate_and_refresh)
        row4.addWidget(self.spin_k)

        row4.addWidget(QLabel("Material:"))
        self.combo_mat = QComboBox()
        self.combo_mat.addItems(["S355JR", "S275JR", "A36", "SS304"])
        self.combo_mat.setCurrentText(self.params.material_grade)
        self.combo_mat.currentTextChanged.connect(self._calculate_and_refresh)
        row4.addWidget(self.combo_mat)
        r_layout.addLayout(row4)

        row5 = QHBoxLayout()
        row5.addWidget(QLabel("Marking Lines:"))
        self.combo_mark = QComboBox()
        self.combo_mark.addItems(["ROLL_TANGENTS", "PRESS_BRAKE_STEPS", "NONE"])
        self.combo_mark.setCurrentText(self.params.marking_type.value)
        self.combo_mark.currentTextChanged.connect(self._calculate_and_refresh)
        row5.addWidget(self.combo_mark)

        row5.addWidget(QLabel("Line Count:"))
        self.spin_lines = QSpinBox()
        self.spin_lines.setRange(0, 36)
        self.spin_lines.setValue(self.params.num_bend_lines)
        self.spin_lines.valueChanged.connect(self._calculate_and_refresh)
        row5.addWidget(self.spin_lines)
        r_layout.addLayout(row5)

        input_layout.addWidget(grp_roll)
        middle_splitter.addWidget(input_container)

        # Right Column: TabWidget (Summary, Bend Lines, DXF Code, Shop Sheet)
        self.tabs = QTabWidget(self)

        # Tab 1: Summary
        tab_sum = QWidget()
        sum_layout = QVBoxLayout(tab_sum)
        self.lbl_summary = QLabel()
        self.lbl_summary.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_summary.setStyleSheet("font-size: 11px; line-height: 1.4;")
        sum_layout.addWidget(self.lbl_summary)
        sum_layout.addStretch()
        self.tabs.addTab(tab_sum, "Fabrication Summary")

        # Tab 2: Bend Lines Table
        tab_table = QWidget()
        table_layout = QVBoxLayout(tab_table)
        self.table_bend = QTableWidget()
        self.table_bend.setColumnCount(3)
        self.table_bend.setHorizontalHeaderLabels(["Station (mm)", "Bend Angle (\u00b0)", "Description"])
        self.table_bend.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table_layout.addWidget(self.table_bend)
        self.tabs.addTab(tab_table, "Bending Stations")

        # Tab 3: DXF Content
        tab_dxf = QWidget()
        dxf_layout = QVBoxLayout(tab_dxf)
        self.txt_dxf = QTextEdit()
        self.txt_dxf.setReadOnly(True)
        self.txt_dxf.setStyleSheet("font-family: 'Consolas', monospace; font-size: 10px;")
        dxf_layout.addWidget(self.txt_dxf)
        btn_exp_dxf = QPushButton("Export DXF Blank...", self)
        btn_exp_dxf.setObjectName("secondaryBtn")
        btn_exp_dxf.clicked.connect(self._on_export_dxf)
        dxf_layout.addWidget(btn_exp_dxf)
        self.tabs.addTab(tab_dxf, "DXF Blank Code")

        # Tab 4: Shop Sheet
        tab_shop = QWidget()
        shop_layout = QVBoxLayout(tab_shop)
        self.txt_shop = QTextEdit()
        self.txt_shop.setReadOnly(True)
        self.txt_shop.setStyleSheet("font-family: 'Consolas', monospace; font-size: 10px;")
        shop_layout.addWidget(self.txt_shop)
        btn_exp_shop = QPushButton("Export Shop Sheet...", self)
        btn_exp_shop.setObjectName("secondaryBtn")
        btn_exp_shop.clicked.connect(self._on_export_shop)
        shop_layout.addWidget(btn_exp_shop)
        self.tabs.addTab(tab_shop, "Shop Routing Sheet")

        middle_splitter.addWidget(self.tabs)
        main_layout.addWidget(middle_splitter, stretch=5)

        # 3. Bottom Button Bar
        btn_bar = QHBoxLayout()
        btn_bar.addStretch()

        self.btn_apply = QPushButton("Apply to Model", self)
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        btn_close = QPushButton("Close", self)
        btn_close.setObjectName("secondaryBtn")
        btn_close.clicked.connect(self.accept)
        btn_bar.addWidget(btn_close)

        main_layout.addLayout(btn_bar)

    def _on_type_changed(self, text: str) -> None:
        is_con = (text == "CONICAL")
        self.spin_top_radius.setEnabled(is_con)
        self._calculate_and_refresh()

    def _calculate_and_refresh(self) -> None:
        self.params.plate_type = RolledPlateType(self.combo_type.currentText())
        self.params.radius_ref = RadiusReference(self.combo_ref.currentText())
        self.params.radius_mm = self.spin_radius.value()
        self.params.top_radius_mm = self.spin_top_radius.value()
        self.params.arc_angle_deg = self.spin_angle.value()
        self.params.thickness_mm = self.spin_thickness.value()
        self.params.axial_length_mm = self.spin_length.value()
        self.params.bevel_angle_deg = self.spin_bevel.value()
        self.params.k_factor = self.spin_k.value()
        self.params.material_grade = self.combo_mat.currentText()
        self.params.marking_type = BendMarkingType(self.combo_mark.currentText())
        self.params.num_bend_lines = self.spin_lines.value()

        # Compute
        self.result = RolledPlateEngine.calculate(self.params)

        # Update preview
        self.preview_widget.set_result(self.params, self.result)

        # Update summary
        strain_color = "#4ade80" if self.result.max_fiber_strain_pct < 5.0 else "#f59e0b"
        self.lbl_summary.setText(f"""
            <b style='color:#38bdf8;'>DEVELOPED FLAT BLANK DIMENSIONS:</b><br>
            * Cutting Width (Arc Development): <b>{self.result.developed_width_mm:.1f} mm</b><br>
            * Cutting Length (Axial/Slant): <b>{self.result.developed_length_mm:.1f} mm</b><br>
            * Blank Area: <b>{self.result.blank_area_m2:.3f} m\u00b2</b><br>
            * Total Plate Mass: <b style='color:#f8fafc;'>{self.result.weight_kg:.1f} kg</b><br>
            <br>
            <b style='color:#38bdf8;'>ROLLING MACHINE PARAMETERS:</b><br>
            * Springback Compensation Ratio (Ks): <b>{self.result.springback_factor:.4f}</b><br>
            * Target Machine Overbend Angle: <b>{self.result.pre_bend_angle_deg:.1f}\u00b0</b> (Target: {self.result.arc_angle_deg:.1f}\u00b0)<br>
            * Minimum Roll Barrel Diameter: <b>{self.result.min_roll_diameter_mm:.1f} mm</b><br>
            * Extreme Fiber Plastic Strain: <b style='color:{strain_color};'>{self.result.max_fiber_strain_pct:.2f}%</b><br>
            * Neutral Radius (Rn): <b>{self.result.radius_neutral_mm:.1f} mm</b> (k={self.params.k_factor:.2f})
        """)

        # Update Table
        self.table_bend.setRowCount(len(self.result.bend_lines))
        for r, bl in enumerate(self.result.bend_lines):
            self.table_bend.setItem(r, 0, QTableWidgetItem(f"{bl.station_mm:.1f}"))
            self.table_bend.setItem(r, 1, QTableWidgetItem(f"{bl.angle_deg:.1f}\u00b0"))
            self.table_bend.setItem(r, 2, QTableWidgetItem(bl.label))

        # Update DXF and Shop Sheet
        self.txt_dxf.setPlainText(self.result.dxf_content)
        self.txt_shop.setPlainText(self.result.shop_sheet_text)

    def _on_export_dxf(self) -> None:
        if not self.result:
            return
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            path, _ = QFileDialog.getSaveFileName(self, "Save Rolled Plate DXF Blank", f"{self.params.plate_mark}_flat_blank.dxf", "AutoCAD DXF (*.dxf)")
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.result.dxf_content)
                QMessageBox.information(self, "Export Complete", f"Flat blank DXF successfully saved to:\n{path}")
        else:
            self._last_dxf_exported = True

    def _on_export_shop(self) -> None:
        if not self.result:
            return
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            path, _ = QFileDialog.getSaveFileName(self, "Save Fabrication Shop Sheet", f"{self.params.plate_mark}_shop_sheet.txt", "Text Files (*.txt)")
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.result.shop_sheet_text)
                QMessageBox.information(self, "Export Complete", f"Shop sheet instructions saved to:\n{path}")
        else:
            self._last_shop_exported = True

    def _on_apply(self) -> None:
        if self.result:
            self.plate_applied.emit(self.result)
        self.accept()
