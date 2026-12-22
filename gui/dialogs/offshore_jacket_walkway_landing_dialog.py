"""
gui/dialogs/offshore_jacket_walkway_landing_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Jacket Cantilever
Access Walkway Landing & Intermediate Rest Platform (Tekla Macro S34).
Shortcut: Ctrl+Alt+Shift+P.
"""

import os
import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.offshore_jacket_walkway_landing_engine import (
    OffshoreJacketWalkwayLandingParameters, OffshoreJacketWalkwayLandingReport,
    OffshoreJacketWalkwayLandingEngine, PlatformArrangement
)


class OffshoreJacketWalkwayLandingPreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the offshore jacket leg,
    curved doubler wrapper backing pads, cantilever outrigger arm, diagonal knee brace strut,
    galvanized bar grating deck, perimeter kickplate, and industrial handrails.
    """

    def __init__(self, params: OffshoreJacketWalkwayLandingParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreJacketWalkwayLandingEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreJacketWalkwayLandingParameters, report: OffshoreJacketWalkwayLandingReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.28
        cy = h * 0.45

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        span_horiz = p.platform_width_mm + 800.0
        span_vert = 2200.0
        scale = min((w * 0.65) / span_horiz, (h * 0.65) / span_vert)

        leg_r_px = (p.jacket_leg_dia_mm / 2.0) * scale
        outrig_l_px = p.platform_width_mm * scale
        outrig_d_px = p.outrigger_depth_mm * scale
        handrail_h_px = p.handrail_height_mm * scale

        # 1. Main Jacket Battered Leg (Tubular chord on left)
        leg_x = cx - leg_r_px
        painter.setPen(QPen(QColor(71, 85, 105), 2))
        painter.setBrush(QBrush(QColor(30, 41, 59)))
        painter.drawRect(QRectF(leg_x - 40.0, 30, leg_r_px + 40.0, h - 60))

        # 2. Curved Jacket Leg Doubler Wrapper Backing Pads
        pad_t_px = p.backing_doubler_thk_mm * scale
        pad_h_px = (p.outrigger_depth_mm + 150.0) * scale
        painter.setPen(QPen(QColor(14, 165, 233), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199)))
        # Upper outrigger pad
        painter.drawRect(QRectF(cx, cy - pad_h_px / 2.0, pad_t_px + 4.0, pad_h_px))
        # Lower knee brace pad
        knee_drop_px = (p.platform_width_mm * 0.75 * math.tan(math.radians(p.knee_brace_angle_deg))) * scale
        knee_pad_y = cy + knee_drop_px
        painter.drawRect(QRectF(cx, knee_pad_y - 80.0 * scale, pad_t_px + 4.0, 160.0 * scale))

        # 3. Horizontal Cantilever Outrigger Arm (HE 200 A)
        outrig_x = cx + pad_t_px + 4.0
        painter.setPen(QPen(QColor(56, 189, 248), 2))
        painter.setBrush(QBrush(QColor(51, 65, 85)))
        painter.drawRect(QRectF(outrig_x, cy - outrig_d_px / 2.0, outrig_l_px, outrig_d_px))

        # 4. Diagonal Tubular Knee Brace Strut
        brace_start_x = outrig_x + outrig_l_px * 0.75
        brace_start_y = cy + outrig_d_px / 2.0
        brace_end_x = cx + pad_t_px + 4.0
        brace_end_y = knee_pad_y

        painter.setPen(QPen(QColor(245, 158, 11), 5))
        painter.drawLine(QPointF(brace_start_x, brace_start_y), QPointF(brace_end_x, brace_end_y))

        # Gusset connection shoes
        painter.setPen(QPen(QColor(217, 119, 6), 1.5))
        painter.setBrush(QBrush(QColor(245, 158, 11)))
        painter.drawPolygon(QPolygonF([
            QPointF(brace_start_x - 30.0 * scale, brace_start_y),
            QPointF(brace_start_x + 30.0 * scale, brace_start_y),
            QPointF(brace_start_x, brace_start_y + 40.0 * scale)
        ]))

        # 5. Galvanized Bar Grating Deck
        grate_h_px = p.grating_depth_mm * scale
        painter.setPen(QPen(QColor(148, 163, 184), 1.5))
        painter.setBrush(QBrush(QColor(100, 116, 139)))
        painter.drawRect(QRectF(outrig_x, cy - outrig_d_px / 2.0 - grate_h_px, outrig_l_px, grate_h_px))

        # 6. Perimeter Kickplate (150 mm)
        kick_h_px = p.kickplate_height_mm * scale
        painter.setPen(QPen(QColor(234, 179, 8), 1.5))
        painter.setBrush(QBrush(QColor(250, 204, 21)))
        painter.drawRect(QRectF(outrig_x + outrig_l_px - 8.0, cy - outrig_d_px / 2.0 - grate_h_px - kick_h_px, 8.0, kick_h_px))

        # 7. Industrial Safety Handrails
        deck_surf_y = cy - outrig_d_px / 2.0 - grate_h_px
        rail_top_y = deck_surf_y - handrail_h_px
        rail_mid_y = deck_surf_y - handrail_h_px * 0.50

        painter.setPen(QPen(QColor(241, 245, 249), 2))
        # Top rail and mid rail
        painter.drawLine(outrig_x, rail_top_y, outrig_x + outrig_l_px, rail_top_y)
        painter.drawLine(outrig_x, rail_mid_y, outrig_x + outrig_l_px, rail_mid_y)

        # Vertical Stanchion Posts
        stanchion_step = outrig_l_px / max(p.handrail_stanchion_count - 1, 1)
        for i in range(p.handrail_stanchion_count):
            sx = outrig_x + i * stanchion_step
            painter.drawLine(sx, deck_surf_y, sx, rail_top_y)

        # HUD Annotation Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(226, 232, 240))
        painter.drawText(15, 25, "Tekla Macro S34: Offshore Jacket Walkway Landing")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 45, f"Platform: L {p.platform_length_mm:.0f} mm x Projection {p.platform_width_mm:.0f} mm")
        painter.drawText(15, 62, f"Outrigger: {p.outrigger_profile} | Leg OD: {p.jacket_leg_dia_mm:.0f} mm")
        painter.drawText(15, 79, f"Knee Brace: OD {p.knee_brace_od_mm:.1f}x{p.knee_brace_thk_mm:.1f} mm @ {p.knee_brace_angle_deg:.0f} deg")
        painter.drawText(15, 96, f"Factored Load: {r.factored_vertical_load_kn:.1f} kN | Brace Axial: {r.knee_brace_axial_force_kn:.1f} kN")

        # Status badge
        badge_color = QColor(22, 163, 74) if r.status == "PASS" else QColor(220, 38, 38)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 180, 15, 165, 30), 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(w - 180, 15, 165, 30), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")


class OffshoreJacketWalkwayLandingDialog(QDialog):
    """
    Interactive CAD Dialog for Tekla Macro S34 (Offshore Jacket Walkway Landing).
    """

    walkway_landing_applied = Signal(dict)

    def __init__(self, params: Optional[OffshoreJacketWalkwayLandingParameters] = None, target_obj=None, parent=None):
        super().__init__(parent)
        self.params = params or OffshoreJacketWalkwayLandingParameters()
        self.target_obj = target_obj
        self._updating = False

        self.setWindowTitle("Offshore Jacket Walkway Landing (Tekla S34) - ISO 19902 / DNV-ST-N001")
        self.resize(960, 640)
        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Cantilever Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_arrangement = QComboBox()
        for a in PlatformArrangement:
            self.combo_arrangement.addItem(a.value.replace("_", " ").title(), a)
        self.combo_arrangement.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Platform Arrangement:", self.combo_arrangement)

        self.spin_leg_dia = QDoubleSpinBox()
        self.spin_leg_dia.setRange(800.0, 3500.0)
        self.spin_leg_dia.setSuffix(" mm")
        self.spin_leg_dia.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Jacket Leg Diameter:", self.spin_leg_dia)

        self.spin_plat_len = QDoubleSpinBox()
        self.spin_plat_len.setRange(1200.0, 6000.0)
        self.spin_plat_len.setSuffix(" mm")
        self.spin_plat_len.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Platform Length:", self.spin_plat_len)

        self.spin_plat_wid = QDoubleSpinBox()
        self.spin_plat_wid.setRange(800.0, 3000.0)
        self.spin_plat_wid.setSuffix(" mm")
        self.spin_plat_wid.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Cantilever Projection:", self.spin_plat_wid)

        self.spin_outrigger_depth = QDoubleSpinBox()
        self.spin_outrigger_depth.setRange(140.0, 360.0)
        self.spin_outrigger_depth.setSuffix(" mm")
        self.spin_outrigger_depth.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Outrigger Beam Depth:", self.spin_outrigger_depth)

        self.spin_doubler_thk = QDoubleSpinBox()
        self.spin_doubler_thk.setRange(12.0, 50.0)
        self.spin_doubler_thk.setSuffix(" mm")
        self.spin_doubler_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Leg Wrapper Doubler Thk:", self.spin_doubler_thk)

        self.tabs.addTab(tab_geom, "Cantilever Geometry")

        # Tab 2: Bracing & Loads
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_knee_od = QDoubleSpinBox()
        self.spin_knee_od.setRange(80.0, 250.0)
        self.spin_knee_od.setSuffix(" mm")
        self.spin_knee_od.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Knee Brace OD:", self.spin_knee_od)

        self.spin_knee_thk = QDoubleSpinBox()
        self.spin_knee_thk.setRange(5.0, 20.0)
        self.spin_knee_thk.setSuffix(" mm")
        self.spin_knee_thk.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Knee Brace Wall Thk:", self.spin_knee_thk)

        self.spin_knee_angle = QDoubleSpinBox()
        self.spin_knee_angle.setRange(30.0, 60.0)
        self.spin_knee_angle.setSuffix(" deg")
        self.spin_knee_angle.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Knee Brace Slope Angle:", self.spin_knee_angle)

        self.spin_live_load = QDoubleSpinBox()
        self.spin_live_load.setRange(2.0, 15.0)
        self.spin_live_load.setSuffix(" kPa")
        self.spin_live_load.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Deck Live Load:", self.spin_live_load)

        self.spin_point_load = QDoubleSpinBox()
        self.spin_point_load.setRange(1.0, 10.0)
        self.spin_point_load.setSuffix(" kN")
        self.spin_point_load.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Point Live Load:", self.spin_point_load)

        self.spin_handrail_h = QDoubleSpinBox()
        self.spin_handrail_h.setRange(900.0, 1300.0)
        self.spin_handrail_h.setSuffix(" mm")
        self.spin_handrail_h.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Handrail Height:", self.spin_handrail_h)

        self.tabs.addTab(tab_loads, "Bracing & Loads")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+P)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = OffshoreJacketWalkwayLandingPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_arrangement.findData(p.arrangement)
        if idx >= 0:
            self.combo_arrangement.setCurrentIndex(idx)
        self.spin_leg_dia.setValue(p.jacket_leg_dia_mm)
        self.spin_plat_len.setValue(p.platform_length_mm)
        self.spin_plat_wid.setValue(p.platform_width_mm)
        self.spin_outrigger_depth.setValue(p.outrigger_depth_mm)
        self.spin_doubler_thk.setValue(p.backing_doubler_thk_mm)
        self.spin_knee_od.setValue(p.knee_brace_od_mm)
        self.spin_knee_thk.setValue(p.knee_brace_thk_mm)
        self.spin_knee_angle.setValue(p.knee_brace_angle_deg)
        self.spin_live_load.setValue(p.live_load_kpa)
        self.spin_point_load.setValue(p.point_load_kn)
        self.spin_handrail_h.setValue(p.handrail_height_mm)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.arrangement = self.combo_arrangement.currentData()
        p.jacket_leg_dia_mm = self.spin_leg_dia.value()
        p.platform_length_mm = self.spin_plat_len.value()
        p.platform_width_mm = self.spin_plat_wid.value()
        p.outrigger_depth_mm = self.spin_outrigger_depth.value()
        p.backing_doubler_thk_mm = self.spin_doubler_thk.value()
        p.knee_brace_od_mm = self.spin_knee_od.value()
        p.knee_brace_thk_mm = self.spin_knee_thk.value()
        p.knee_brace_angle_deg = self.spin_knee_angle.value()
        p.live_load_kpa = self.spin_live_load.value()
        p.point_load_kn = self.spin_point_load.value()
        p.handrail_height_mm = self.spin_handrail_h.value()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreJacketWalkwayLandingEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.walkway_landing_applied.emit({
            "component_type": "OFFSHORE_JACKET_WALKWAY_LANDING_S34",
            "macro_number": 34,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
