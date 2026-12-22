"""
gui/dialogs/pot_bearing_dialog.py

Interactive Tekla-Themed Dialog for Heavy Structural Bridge Pot Bearings
(Tekla Structures System Component 1051 / 1052 / EN 1337-5 / AASHTO Parity).
Features live 2D CAD cross-section preview canvas, elastomer hydrostatic confinement,
PTFE sliding plate, and pier cap anchor bolt calculations.
"""

from __future__ import annotations
import math
from typing import Optional

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QPushButton, QGroupBox, QTabWidget, QWidget, QFrame, QSizePolicy
)
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath
)

from core.pot_bearing import (
    BearingType, PotBearingParameters,
    PotBearingDesignReport, PotBearingEngine
)


class PotBearingPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the pot bearing cross-section and internal components."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = PotBearingParameters()
        self.report: Optional[PotBearingDesignReport] = None
        self.setMinimumSize(520, 270)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0f1117; border-radius: 6px;")

    def update_data(self, params: PotBearingParameters, report: PotBearingDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Background grid
        painter.fillRect(0, 0, w, h, QColor("#0f1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        cx = w / 2.0
        cy = h / 2.0 + 10.0

        # Geometry scaling
        d_outer = max(300.0, self.params.pot_outer_dia_mm)
        d_inner = max(200.0, self.params.pot_inner_dia_mm)
        w_top = max(400.0, self.params.top_sliding_plate_length_mm)
        tot_h = max(100.0, self.report.total_bearing_height_mm)

        margin_x = 70.0
        draw_w = w - 2 * margin_x
        scale = min(draw_w / max(1.0, w_top), 130.0 / max(1.0, tot_h))

        # Bottom datum (Pier cap top surface)
        pier_top_y = cy + 45.0

        # 1. Concrete Pier Cap
        painter.setPen(QPen(QColor("#475569"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(int(cx - draw_w / 2.0), int(pier_top_y), int(cx + draw_w / 2.0), int(pier_top_y))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(int(cx - draw_w / 2.0 + 10), int(pier_top_y + 14), "CONCRETE PIER CAP")

        # 2. Masonry Baseplate
        mb_w = self.params.masonry_base_plate_length_mm * scale
        mb_t = self.params.masonry_base_plate_thk_mm * scale
        mb_rect = QRectF(cx - mb_w / 2.0, pier_top_y - mb_t, mb_w, mb_t)
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.drawRect(mb_rect)

        # 3. Anchor Bolts (Left & Right)
        bolt_d = max(4.0, self.params.anchor_bolt_dia_mm * scale * 0.7)
        bolt_len = min(60.0, self.params.anchor_embedment_depth_mm * scale * 0.3)
        painter.setPen(QPen(QColor("#f59e0b"), bolt_d))
        painter.drawLine(int(cx - mb_w / 2.0 + 20), int(pier_top_y - mb_t - 8), int(cx - mb_w / 2.0 + 20), int(pier_top_y + bolt_len))
        painter.drawLine(int(cx + mb_w / 2.0 - 20), int(pier_top_y - mb_t - 8), int(cx + mb_w / 2.0 - 20), int(pier_top_y + bolt_len))

        # 4. Steel Pot Cylinder
        pot_base_y = pier_top_y - mb_t
        pot_base_t = self.params.pot_base_thk_mm * scale
        pot_depth = self.params.pot_depth_mm * scale
        r_outer = (d_outer / 2.0) * scale
        r_inner = (d_inner / 2.0) * scale

        pot_path = QPainterPath()
        pot_path.moveTo(cx - r_outer, pot_base_y)
        pot_path.lineTo(cx + r_outer, pot_base_y)
        pot_path.lineTo(cx + r_outer, pot_base_y - pot_depth - pot_base_t)
        pot_path.lineTo(cx + r_inner, pot_base_y - pot_depth - pot_base_t)
        pot_path.lineTo(cx + r_inner, pot_base_y - pot_base_t)
        pot_path.lineTo(cx - r_inner, pot_base_y - pot_base_t)
        pot_path.lineTo(cx - r_inner, pot_base_y - pot_depth - pot_base_t)
        pot_path.lineTo(cx - r_outer, pot_base_y - pot_depth - pot_base_t)
        pot_path.closeSubpath()

        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.drawPath(pot_path)

        # 5. Confined Elastomer Pad
        pad_t = self.params.elastomer_pad_thk_mm * scale
        pad_rect = QRectF(cx - r_inner + 1, pot_base_y - pot_base_t - pad_t, 2 * r_inner - 2, pad_t)
        painter.setBrush(QBrush(QColor("#047857")))
        painter.setPen(QPen(QColor("#10b981"), 1))
        painter.drawRect(pad_rect)

        # Brass Seal Rings (top edge of pad)
        painter.setPen(QPen(QColor("#fbbf24"), 2))
        painter.drawLine(int(cx - r_inner + 2), int(pot_base_y - pot_base_t - pad_t), int(cx - r_inner + 12), int(pot_base_t - pad_t))
        painter.drawLine(int(cx + r_inner - 12), int(pot_base_y - pot_base_t - pad_t), int(cx + r_inner - 2), int(pot_base_t - pad_t))

        # 6. Steel Piston
        piston_d = self.params.piston_depth_mm * scale
        piston_proj = self.params.piston_projection_mm * scale
        piston_top_y = pot_base_y - pot_base_t - pot_depth - piston_proj
        piston_rect = QRectF(cx - r_inner + 2, piston_top_y, 2 * r_inner - 4, piston_d)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawRect(piston_rect)

        # 7. Sliding Plate & PTFE (if sliding type)
        is_sliding = self.params.bearing_type != BearingType.FIXED_POT_BEARING
        if is_sliding:
            # PTFE Disc
            ptfe_t = max(2.0, self.params.ptfe_disc_thk_mm * scale)
            ptfe_rect = QRectF(cx - r_inner * 0.9, piston_top_y - ptfe_t, 2 * r_inner * 0.9, ptfe_t)
            painter.setBrush(QBrush(QColor("#f8fafc")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRect(ptfe_rect)

            # Top Sliding Sole Plate
            top_w = self.params.top_sliding_plate_length_mm * scale
            top_t = self.params.top_sliding_plate_thk_mm * scale
            top_rect = QRectF(cx - top_w / 2.0, piston_top_y - ptfe_t - top_t, top_w, top_t)
            painter.setBrush(QBrush(QColor("#1e3a8a")))
            painter.setPen(QPen(QColor("#60a5fa"), 1.5))
            painter.drawRect(top_rect)

            # Guide Bars
            if self.params.bearing_type == BearingType.GUIDED_SLIDING_POT_BEARING:
                gb_w = self.params.guide_bar_width_mm * scale
                gb_t = self.params.guide_bar_thk_mm * scale
                painter.setBrush(QBrush(QColor("#f59e0b")))
                painter.setPen(QPen(QColor("#d97706"), 1))
                painter.drawRect(QRectF(cx - r_inner - gb_w, piston_top_y - ptfe_t, gb_w, gb_t))
                painter.drawRect(QRectF(cx + r_inner, piston_top_y - ptfe_t, gb_w, gb_t))

        # 8. Vertical & Horizontal Load Vectors
        painter.setPen(QPen(QColor("#ef4444"), 2.5))
        # Vertical load arrow N_Ed
        arr_y_top = cy - 85.0
        painter.drawLine(int(cx), int(arr_y_top), int(cx), int(arr_y_top + 25))
        painter.drawLine(int(cx), int(arr_y_top + 25), int(cx - 5), int(arr_y_top + 18))
        painter.drawLine(int(cx), int(arr_y_top + 25), int(cx + 5), int(arr_y_top + 18))

        # Horizontal load arrow V_Ed
        painter.drawLine(int(cx - 70), int(cy - 20), int(cx - 30), int(cy - 20))
        painter.drawLine(int(cx - 30), int(cy - 20), int(cx - 37), int(cy - 25))
        painter.drawLine(int(cx - 30), int(cy - 20), int(cx - 37), int(cy - 15))

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#f8fafc")))
        painter.drawText(int(cx + 8), int(arr_y_top + 15), f"N_Ed = {self.params.design_vertical_load_kn:.0f} kN")
        painter.drawText(int(cx - 100), int(cy - 26), f"V_Ed = {self.params.design_horizontal_load_kn:.0f} kN")
        painter.drawText(int(cx - 75), int(pot_base_y - pot_base_t - pad_t / 2.0 + 3), "ELASTOMER PAD")

        # Status Badge
        badge_text = "PASS (EN 1337)" if self.report.is_overall_ok else "LIMIT EXCEEDED"
        badge_bg = QColor("#166534") if self.report.is_overall_ok else QColor("#991b1b")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(w - 130, 12, 118, 24, 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(Qt.GlobalColor.white))
        painter.drawText(w - 124, 28, badge_text)

        painter.end()


class PotBearingDialog(QDialog):
    """
    Parametric CAD dialog for Heavy Structural Bridge Pot Bearings
    (Tekla Structures 1051 / 1052 / EN 1337-5 Parity).
    """
    pot_bearing_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Structural Pot Bearing (1051 / 1052)")
        self.resize(920, 680)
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
                color: #38bdf8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
            QLabel {
                color: #c9d1d9;
            }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f1117;
                border: 1px solid #30363d;
                border-radius: 4px;
                padding: 4px 6px;
                color: #f0f6fc;
                selection-background-color: #0284c7;
            }
            QTabWidget::pane {
                border: 1px solid #30363d;
                background-color: #161b22;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0d1117;
                border: 1px solid #30363d;
                padding: 6px 14px;
                color: #8b949e;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #0284c7;
                color: #ffffff;
                font-weight: bold;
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

        self.params = PotBearingParameters()
        self.report: Optional[PotBearingDesignReport] = None

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 1. Preview Widget
        self.preview_widget = PotBearingPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=2)

        # 2. Tabs
        self.tabs = QTabWidget()

        # Tab 1: Type & Pot Cylinder
        tab_pot = QWidget()
        l_pot = QGridLayout(tab_pot)

        l_pot.addWidget(QLabel("Bearing Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_pot.addWidget(self.ed_name, 0, 1)

        l_pot.addWidget(QLabel("Bearing Type:"), 0, 2)
        self.cb_type = QComboBox()
        self.cb_type.addItem(BearingType.GUIDED_SLIDING_POT_BEARING.value, BearingType.GUIDED_SLIDING_POT_BEARING)
        self.cb_type.addItem(BearingType.FIXED_POT_BEARING.value, BearingType.FIXED_POT_BEARING)
        self.cb_type.addItem(BearingType.FREE_SLIDING_POT_BEARING.value, BearingType.FREE_SLIDING_POT_BEARING)
        l_pot.addWidget(self.cb_type, 0, 3)

        l_pot.addWidget(QLabel("Pot Outer Dia (mm):"), 1, 0)
        self.sp_d_out = QDoubleSpinBox()
        self.sp_d_out.setRange(200.0, 2000.0)
        self.sp_d_out.setValue(self.params.pot_outer_dia_mm)
        l_pot.addWidget(self.sp_d_out, 1, 1)

        l_pot.addWidget(QLabel("Cavity Dia D_pad (mm):"), 1, 2)
        self.sp_d_in = QDoubleSpinBox()
        self.sp_d_in.setRange(150.0, 1800.0)
        self.sp_d_in.setValue(self.params.pot_inner_dia_mm)
        l_pot.addWidget(self.sp_d_in, 1, 3)

        l_pot.addWidget(QLabel("Cavity Depth (mm):"), 2, 0)
        self.sp_depth = QDoubleSpinBox()
        self.sp_depth.setRange(40.0, 300.0)
        self.sp_depth.setValue(self.params.pot_depth_mm)
        l_pot.addWidget(self.sp_depth, 2, 1)

        l_pot.addWidget(QLabel("Pot Wall Thk (mm):"), 2, 2)
        self.sp_t_wall = QDoubleSpinBox()
        self.sp_t_wall.setRange(15.0, 150.0)
        self.sp_t_wall.setValue(self.params.pot_wall_thk_mm)
        l_pot.addWidget(self.sp_t_wall, 2, 3)

        l_pot.addWidget(QLabel("Elastomer Pad Thk (mm):"), 3, 0)
        self.sp_t_pad = QDoubleSpinBox()
        self.sp_t_pad.setRange(15.0, 150.0)
        self.sp_t_pad.setValue(self.params.elastomer_pad_thk_mm)
        l_pot.addWidget(self.sp_t_pad, 3, 1)

        l_pot.addWidget(QLabel("Brass Seal Rings:"), 3, 2)
        self.sp_rings = QSpinBox()
        self.sp_rings.setRange(1, 5)
        self.sp_rings.setValue(self.params.seal_rings_count)
        l_pot.addWidget(self.sp_rings, 3, 3)

        self.tabs.addTab(tab_pot, "Pot & Elastomer Pad")

        # Tab 2: Sliding Plate & Guide Bars
        tab_slide = QWidget()
        l_slide = QGridLayout(tab_slide)

        l_slide.addWidget(QLabel("Top Sole Plate Length (mm):"), 0, 0)
        self.sp_top_len = QDoubleSpinBox()
        self.sp_top_len.setRange(300.0, 3000.0)
        self.sp_top_len.setValue(self.params.top_sliding_plate_length_mm)
        l_slide.addWidget(self.sp_top_len, 0, 1)

        l_slide.addWidget(QLabel("Top Sole Plate Width (mm):"), 0, 2)
        self.sp_top_w = QDoubleSpinBox()
        self.sp_top_w.setRange(300.0, 2500.0)
        self.sp_top_w.setValue(self.params.top_sliding_plate_width_mm)
        l_slide.addWidget(self.sp_top_w, 0, 3)

        l_slide.addWidget(QLabel("Top Plate Thk (mm):"), 1, 0)
        self.sp_top_t = QDoubleSpinBox()
        self.sp_top_t.setRange(20.0, 150.0)
        self.sp_top_t.setValue(self.params.top_sliding_plate_thk_mm)
        l_slide.addWidget(self.sp_top_t, 1, 1)

        l_slide.addWidget(QLabel("PTFE Sheet Thk (mm):"), 1, 2)
        self.sp_ptfe_t = QDoubleSpinBox()
        self.sp_ptfe_t.setRange(3.0, 12.0)
        self.sp_ptfe_t.setValue(self.params.ptfe_disc_thk_mm)
        l_slide.addWidget(self.sp_ptfe_t, 1, 3)

        l_slide.addWidget(QLabel("Guide Bar Width (mm):"), 2, 0)
        self.sp_gb_w = QDoubleSpinBox()
        self.sp_gb_w.setRange(30.0, 200.0)
        self.sp_gb_w.setValue(self.params.guide_bar_width_mm)
        l_slide.addWidget(self.sp_gb_w, 2, 1)

        l_slide.addWidget(QLabel("Guide Bar Thk (mm):"), 2, 2)
        self.sp_gb_t = QDoubleSpinBox()
        self.sp_gb_t.setRange(15.0, 100.0)
        self.sp_gb_t.setValue(self.params.guide_bar_thk_mm)
        l_slide.addWidget(self.sp_gb_t, 2, 3)

        self.tabs.addTab(tab_slide, "Sliding & Guides")

        # Tab 3: Anchorage & Pier Cap
        tab_anch = QWidget()
        l_anch = QGridLayout(tab_anch)

        l_anch.addWidget(QLabel("Masonry Base Length (mm):"), 0, 0)
        self.sp_mb_len = QDoubleSpinBox()
        self.sp_mb_len.setRange(300.0, 3000.0)
        self.sp_mb_len.setValue(self.params.masonry_base_plate_length_mm)
        l_anch.addWidget(self.sp_mb_len, 0, 1)

        l_anch.addWidget(QLabel("Anchor Bolt Dia (mm):"), 0, 2)
        self.sp_bolt_dia = QDoubleSpinBox()
        self.sp_bolt_dia.setRange(20.0, 80.0)
        self.sp_bolt_dia.setValue(self.params.anchor_bolt_dia_mm)
        l_anch.addWidget(self.sp_bolt_dia, 0, 3)

        l_anch.addWidget(QLabel("Anchor Bolt Count:"), 1, 0)
        self.sp_bolt_cnt = QSpinBox()
        self.sp_bolt_cnt.setRange(2, 12)
        self.sp_bolt_cnt.setValue(self.params.anchor_bolt_count)
        l_anch.addWidget(self.sp_bolt_cnt, 1, 1)

        l_anch.addWidget(QLabel("Bolt Embedment (mm):"), 1, 2)
        self.sp_embed = QDoubleSpinBox()
        self.sp_embed.setRange(200.0, 1500.0)
        self.sp_embed.setValue(self.params.anchor_embedment_depth_mm)
        l_anch.addWidget(self.sp_embed, 1, 3)

        self.tabs.addTab(tab_anch, "Anchorage & Pier")

        # Tab 4: Design Loads & Limits
        tab_loads = QWidget()
        l_loads = QGridLayout(tab_loads)

        l_loads.addWidget(QLabel("Vertical Load N_Ed (kN):"), 0, 0)
        self.sp_ned = QDoubleSpinBox()
        self.sp_ned.setRange(100.0, 100000.0)
        self.sp_ned.setValue(self.params.design_vertical_load_kn)
        l_loads.addWidget(self.sp_ned, 0, 1)

        l_loads.addWidget(QLabel("Horizontal Load V_Ed (kN):"), 0, 2)
        self.sp_ved = QDoubleSpinBox()
        self.sp_ved.setRange(10.0, 20000.0)
        self.sp_ved.setValue(self.params.design_horizontal_load_kn)
        l_loads.addWidget(self.sp_ved, 0, 3)

        l_loads.addWidget(QLabel("Design Rotation \u03b8 (mrad):"), 1, 0)
        self.sp_rot = QDoubleSpinBox()
        self.sp_rot.setRange(5.0, 50.0)
        self.sp_rot.setValue(self.params.design_rotation_mrad)
        l_loads.addWidget(self.sp_rot, 1, 1)

        l_loads.addWidget(QLabel("Long. Travel \u00b1\u0394x (mm):"), 1, 2)
        self.sp_travel = QDoubleSpinBox()
        self.sp_travel.setRange(0.0, 500.0)
        self.sp_travel.setValue(self.params.design_translation_long_mm)
        l_loads.addWidget(self.sp_travel, 1, 3)

        self.tabs.addTab(tab_loads, "EN 1337-5 Loads")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Report Box
        self.grp_report = QGroupBox("EN 1337-5 / AASHTO LRFD Design Verification")
        l_rep = QVBoxLayout(self.grp_report)
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setFont(QFont("Segoe UI", 9))
        l_rep.addWidget(self.lbl_status)
        main_layout.addWidget(self.grp_report)

        # 4. Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_modify = QPushButton("Modify")
        self.btn_modify.clicked.connect(self._recalculate)
        btn_layout.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.setObjectName("primary_btn")
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        main_layout.addLayout(btn_layout)

        # Signals
        for widget in [
            self.sp_d_out, self.sp_d_in, self.sp_depth, self.sp_t_wall,
            self.sp_t_pad, self.sp_rings, self.sp_top_len, self.sp_top_w,
            self.sp_top_t, self.sp_ptfe_t, self.sp_gb_w, self.sp_gb_t,
            self.sp_mb_len, self.sp_bolt_dia, self.sp_bolt_cnt, self.sp_embed,
            self.sp_ned, self.sp_ved, self.sp_rot, self.sp_travel
        ]:
            widget.valueChanged.connect(self._recalculate)
        self.cb_type.currentIndexChanged.connect(self._recalculate)

    def _sync_params(self):
        self.params.name = self.ed_name.text()
        self.params.bearing_type = self.cb_type.currentData()
        self.params.pot_outer_dia_mm = self.sp_d_out.value()
        self.params.pot_inner_dia_mm = self.sp_d_in.value()
        self.params.pot_depth_mm = self.sp_depth.value()
        self.params.pot_wall_thk_mm = self.sp_t_wall.value()
        self.params.elastomer_pad_thk_mm = self.sp_t_pad.value()
        self.params.seal_rings_count = self.sp_rings.value()
        self.params.top_sliding_plate_length_mm = self.sp_top_len.value()
        self.params.top_sliding_plate_width_mm = self.sp_top_w.value()
        self.params.top_sliding_plate_thk_mm = self.sp_top_t.value()
        self.params.ptfe_disc_thk_mm = self.sp_ptfe_t.value()
        self.params.guide_bar_width_mm = self.sp_gb_w.value()
        self.params.guide_bar_thk_mm = self.sp_gb_t.value()
        self.params.masonry_base_plate_length_mm = self.sp_mb_len.value()
        self.params.anchor_bolt_dia_mm = self.sp_bolt_dia.value()
        self.params.anchor_bolt_count = self.sp_bolt_cnt.value()
        self.params.anchor_embedment_depth_mm = self.sp_embed.value()
        self.params.design_vertical_load_kn = self.sp_ned.value()
        self.params.design_horizontal_load_kn = self.sp_ved.value()
        self.params.design_rotation_mrad = self.sp_rot.value()
        self.params.design_translation_long_mm = self.sp_travel.value()

    def _recalculate(self):
        self._sync_params()
        self.report = PotBearingEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        color = "#86efac" if self.report.is_overall_ok else "#fca5a5"
        summary = f"<b>{self.report.status_summary}</b> | Bearing Mass: {self.report.total_bearing_weight_kg:.0f} kg | Height: {self.report.total_bearing_height_mm:.0f} mm<br>"
        summary += f"Hydrostatic Pressure: {self.report.elastomer_pressure_mpa:.1f} MPa / {self.report.elastomer_pressure_limit_mpa:.1f} MPa | "
        summary += f"Pot Hoop Stress: {self.report.pot_wall_hoop_stress_mpa:.1f} MPa / {self.report.pot_wall_capacity_mpa:.1f} MPa | "
        summary += f"Min Pad Thk: {self.report.min_required_pad_thk_mm:.1f} mm | Guide Shear Util: {self.report.guide_bar_shear_utilization*100:.1f}% | Anchor Util: {self.report.anchor_shear_utilization*100:.1f}%"
        self.lbl_status.setText(summary)
        self.lbl_status.setStyleSheet(f"color: {color};")

    def _on_apply(self):
        self._recalculate()
        elements = PotBearingEngine.generate_scene_elements(self.params)
        self.pot_bearing_applied.emit({
            "component_type": 1051,
            "parameters": self.params,
            "report": self.report,
            "scene_elements": elements
        })
