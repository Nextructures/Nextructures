"""
gui/dialogs/telescopic_w2w_gangway_dialog.py

Interactive Tekla-Themed Dialog for Marine Walk-to-Work (W2W) Telescopic Gangway & Pedestal
(Tekla Structures Component 1083 / DNV-ST-0358 / EN 13852 / ISO 19901-6 Parity).
Features live 2D CAD elevation canvas, slewing pedestal tower, dual hydraulic luffing cylinders,
outer boom, inner telescopic extending boom at luffing angle, personnel passage, and docking bumper.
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

from core.telescopic_w2w_gangway_engine import (
    TelescopicW2WGangwayParameters, TelescopicW2WGangwayDesignReport,
    TelescopicW2WGangwayEngine, GangwayMotionType
)


class TelescopicW2WGangwayPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Walk-to-Work Telescopic Gangway & Slewing Pedestal."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = TelescopicW2WGangwayParameters()
        self.report: Optional[TelescopicW2WGangwayDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: TelescopicW2WGangwayParameters, report: TelescopicW2WGangwayDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Dark CAD background
        painter.fillRect(0, 0, w, h, QColor("#0d1117"))

        # Faint CAD grid
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        origin_x = 75.0
        ground_y = h - 55.0

        L_ret = self.params.retracted_length_m
        L_ext = self.params.extended_length_m
        ang_deg = self.params.luffing_angle_deg
        ang_rad = math.radians(ang_deg)

        H_ped = self.params.pedestal_height_m
        total_horiz = (self.params.pedestal_outer_dia_mm / 2000.0) + L_ext * math.cos(ang_rad) + 4.0
        total_vert = H_ped + L_ext * max(0.1, math.sin(ang_rad)) + 3.0

        scale_x = (w - origin_x - 70.0) / max(25.0, total_horiz)
        scale_y = (ground_y - 50.0) / max(10.0, total_vert)
        scale = min(scale_x, scale_y)

        # SOV / Crew Vessel Deck
        painter.setPen(QPen(QColor("#475569"), 3))
        painter.drawLine(15, int(ground_y), int(origin_x + 80), int(ground_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(20, int(ground_y + 16), "SOV VESSEL DECK")

        # Slewing Pedestal Tower
        d_ped_px = (self.params.pedestal_outer_dia_mm / 1000.0) * scale
        h_ped_px = H_ped * scale
        ped_x = origin_x
        ped_top_y = ground_y - h_ped_px

        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.drawRect(QRectF(ped_x - d_ped_px / 2.0, ped_top_y, d_ped_px, h_ped_px))

        # Slewing Ring Bearing Flange
        painter.fillRect(QRectF(ped_x - d_ped_px / 2.0 - 4, ped_top_y - 6, d_ped_px + 8, 6), QColor("#0284c7"))

        # Main Luffing Pivot Hinge Pin
        pivot_x = ped_x
        pivot_y = ped_top_y - 12.0
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.drawEllipse(QPointF(pivot_x, pivot_y), 6, 6)

        # Hydraulic Luffing Cylinder
        cyl_arm_x = pivot_x + (self.params.cylinder_lever_arm_m * scale) * math.cos(ang_rad)
        cyl_arm_y = pivot_y - (self.params.cylinder_lever_arm_m * scale) * math.sin(ang_rad)
        cyl_base_x = ped_x + d_ped_px * 0.45
        cyl_base_y = ped_top_y + h_ped_px * 0.40

        # Cylinder barrel & chrome rod
        painter.setPen(QPen(QColor("#38bdf8"), 5))
        painter.drawLine(int(cyl_base_x), int(cyl_base_y), int((cyl_base_x + cyl_arm_x) / 2.0), int((cyl_base_y + cyl_arm_y) / 2.0))
        painter.setPen(QPen(QColor("#cbd5e1"), 3))
        painter.drawLine(int((cyl_base_x + cyl_arm_x) / 2.0), int((cyl_base_y + cyl_arm_y) / 2.0), int(cyl_arm_x), int(cyl_arm_y))

        # Outer Fixed Boom (Box Truss)
        px_L_ret = L_ret * scale
        d_boom_px = self.params.boom_depth_m * scale
        outer_end_x = pivot_x + px_L_ret * math.cos(ang_rad)
        outer_end_y = pivot_y - px_L_ret * math.sin(ang_rad)

        painter.setPen(QPen(QColor("#0284c7"), max(3.0, d_boom_px)))
        painter.drawLine(int(pivot_x), int(pivot_y), int(outer_end_x), int(outer_end_y))

        # Inner Telescopic Extending Boom
        px_L_ext = L_ext * scale
        ext_end_x = pivot_x + px_L_ext * math.cos(ang_rad)
        ext_end_y = pivot_y - px_L_ext * math.sin(ang_rad)

        painter.setPen(QPen(QColor("#38bdf8"), max(2.0, d_boom_px * 0.70)))
        painter.drawLine(int(outer_end_x), int(outer_end_y), int(ext_end_x), int(ext_end_y))

        # Walkway Handrails along top of boom
        hr_h = 1.1 * scale
        hr_start_y = pivot_y - hr_h
        hr_end_y = ext_end_y - hr_h
        painter.setPen(QPen(QColor("#22c55e"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(pivot_x), int(hr_start_y), int(ext_end_x), int(hr_end_y))

        # Flexible Tip Docking Bumper
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.drawRoundedRect(QRectF(ext_end_x - 4, ext_end_y - 8, 12, 16), 3, 3)

        # Target Offshore Platform Landing Cone (Ghost reference)
        landing_x = ext_end_x + 8.0
        landing_y = ext_end_y
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.drawLine(int(landing_x), int(landing_y - 20), int(landing_x), int(landing_y + 20))
        painter.drawLine(int(landing_x), int(landing_y), int(landing_x + 20), int(landing_y))
        painter.drawText(int(landing_x + 8), int(landing_y - 10), "LANDING CONE")

        # Heave Compensation Arc (+/- 2.5m)
        painter.setPen(QPen(QColor("#ef4444"), 1, Qt.PenStyle.DotLine))
        heave_px = self.params.heave_compensation_stroke_m * scale
        painter.drawLine(int(ext_end_x - 10), int(ext_end_y - heave_px), int(ext_end_x - 10), int(ext_end_y + heave_px))
        painter.setFont(QFont("Segoe UI", 7))
        painter.drawText(int(ext_end_x - 55), int(ext_end_y + 4), f"\u00b1{self.params.heave_compensation_stroke_m:.1f}m Heave")

        # Annotations & Dimension Labels
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(pivot_x + 15), int(pivot_y - 15), f"Luffing {ang_deg:.1f} deg")
        painter.drawText(int((pivot_x + ext_end_x) / 2.0 - 40), int((pivot_y + ext_end_y) / 2.0 + 20), f"Reach {L_ext:.1f} m (Stroke {L_ext - L_ret:.1f} m)")
        painter.drawText(int(ped_x - d_ped_px / 2.0 - 55), int(ground_y - h_ped_px / 2.0), f"Pedestal {H_ped:.1f} m")

        # Top Overlay Summary
        if self.report:
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            badge_color = QColor("#22c55e") if self.report.adequacy == "ADEQUATE" else QColor("#ef4444")
            painter.setPen(badge_color)
            painter.drawText(20, 25, f"STATUS: {self.report.adequacy} | Cylinder Thrust: {self.report.single_cylinder_thrust_kn:.0f} kN | Pin Util: {self.report.pivot_pin_utilization:.2f}")
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(QColor("#94a3b8"))
            painter.drawText(20, 42, f"Reach: {self.report.extended_reach_m:.1f} m | Boom Tare: {self.report.total_boom_tare_mass_tonnes:.1f} t | Live Sag: {self.report.tip_vertical_sag_mm:.1f} mm vs Allowable {self.report.allowable_tip_sag_mm:.1f} mm ({self.report.deflection_status})")


class TelescopicW2WGangwayDialog(QDialog):
    """Interactive CAD dialog for Tekla Component 1083 - Marine Walk-to-Work (W2W) Telescopic Gangway."""

    component_modified = Signal(dict)
    gangway_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[TelescopicW2WGangwayParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Component 1083 - Marine Walk-to-Work (W2W) Telescopic Gangway")
        self.resize(860, 710)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; font-family: 'Segoe UI', Arial, sans-serif; }
            QLabel { color: #cbd5e1; font-size: 11px; }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #1e293b; color: #f8fafc; border: 1px solid #334155;
                border-radius: 4px; padding: 4px 6px; font-size: 11px;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {
                border: 1px solid #38bdf8;
            }
            QPushButton {
                background-color: #0284c7; color: white; border: none;
                border-radius: 4px; padding: 6px 14px; font-weight: bold; font-size: 11px;
            }
            QPushButton:hover { background-color: #0369a1; }
            QPushButton#btnClose { background-color: #334155; }
            QPushButton#btnClose:hover { background-color: #475569; }
        """)

        self.params = params or TelescopicW2WGangwayParameters()
        self.report = TelescopicW2WGangwayEngine.calculate_design(self.params)

        self._init_ui()
        self._load_params_to_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Header Banner
        header = QFrame()
        header.setStyleSheet("background-color: #1e293b; border-radius: 6px; padding: 6px;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(10, 6, 10, 6)
        lbl_title = QLabel("Tekla Structures Component 1083 - Marine Walk-to-Work (W2W) Telescopic Gangway")
        lbl_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #38bdf8;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        lbl_std = QLabel("DNV-ST-0358 / EN 13852 / ISO 19901-6")
        lbl_std.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_std)
        main_layout.addWidget(header)

        # 2D Preview Widget
        self.preview_widget = TelescopicW2WGangwayPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=3)

        # Tab Widget for Parameters
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #334155; background: #0f172a; }
            QTabBar::tab { background: #1e293b; color: #94a3b8; padding: 6px 14px; margin-right: 2px; }
            QTabBar::tab:selected { background: #0284c7; color: #ffffff; font-weight: bold; }
        """)

        # Tab 1: Reach & Telescopic Boom
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.addWidget(QLabel("Retracted Length (m):"), 0, 0)
        self.spn_ret_len = QDoubleSpinBox()
        self.spn_ret_len.setRange(10.0, 30.0)
        self.spn_ret_len.setSingleStep(1.0)
        l1.addWidget(self.spn_ret_len, 0, 1)

        l1.addWidget(QLabel("Extended Length (m):"), 0, 2)
        self.spn_ext_len = QDoubleSpinBox()
        self.spn_ext_len.setRange(15.0, 50.0)
        self.spn_ext_len.setSingleStep(1.0)
        l1.addWidget(self.spn_ext_len, 0, 3)

        l1.addWidget(QLabel("Walkway Clear Width (m):"), 1, 0)
        self.spn_walk_w = QDoubleSpinBox()
        self.spn_walk_w.setRange(0.8, 2.5)
        self.spn_walk_w.setSingleStep(0.1)
        l1.addWidget(self.spn_walk_w, 1, 1)

        l1.addWidget(QLabel("Boom Depth (m):"), 1, 2)
        self.spn_boom_d = QDoubleSpinBox()
        self.spn_boom_d.setRange(1.0, 3.0)
        self.spn_boom_d.setSingleStep(0.1)
        l1.addWidget(self.spn_boom_d, 1, 3)

        l1.addWidget(QLabel("Luffing Angle (deg):"), 2, 0)
        self.spn_luff_ang = QDoubleSpinBox()
        self.spn_luff_ang.setRange(-20.0, 45.0)
        self.spn_luff_ang.setSingleStep(2.0)
        l1.addWidget(self.spn_luff_ang, 2, 1)

        l1.addWidget(QLabel("Motion Comp Type:"), 2, 2)
        self.cmb_motion = QComboBox()
        self.cmb_motion.addItems([e.value for e in GangwayMotionType])
        l1.addWidget(self.cmb_motion, 2, 3)

        self.tabs.addTab(tab1, "Reach & Telescopic Boom")

        # Tab 2: Slewing Pedestal Tower
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.addWidget(QLabel("Pedestal Outer Dia (mm):"), 0, 0)
        self.spn_ped_dia = QDoubleSpinBox()
        self.spn_ped_dia.setRange(1200.0, 4000.0)
        self.spn_ped_dia.setSingleStep(100.0)
        l2.addWidget(self.spn_ped_dia, 0, 1)

        l2.addWidget(QLabel("Pedestal Wall Thk (mm):"), 0, 2)
        self.spn_ped_thk = QDoubleSpinBox()
        self.spn_ped_thk.setRange(15.0, 80.0)
        self.spn_ped_thk.setSingleStep(5.0)
        l2.addWidget(self.spn_ped_thk, 0, 3)

        l2.addWidget(QLabel("Pedestal Height (m):"), 1, 0)
        self.spn_ped_h = QDoubleSpinBox()
        self.spn_ped_h.setRange(2.0, 15.0)
        self.spn_ped_h.setSingleStep(0.5)
        l2.addWidget(self.spn_ped_h, 1, 1)

        l2.addWidget(QLabel("Slewing Ring Pitch Dia (mm):"), 1, 2)
        self.spn_slew_dia = QDoubleSpinBox()
        self.spn_slew_dia.setRange(1000.0, 3500.0)
        self.spn_slew_dia.setSingleStep(100.0)
        l2.addWidget(self.spn_slew_dia, 1, 3)

        self.tabs.addTab(tab2, "Slewing Pedestal Tower")

        # Tab 3: Hydraulic Luffing & Pins
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.addWidget(QLabel("Cylinder Bore Dia (mm):"), 0, 0)
        self.spn_cyl_bore = QDoubleSpinBox()
        self.spn_cyl_bore.setRange(150.0, 450.0)
        self.spn_cyl_bore.setSingleStep(25.0)
        l3.addWidget(self.spn_cyl_bore, 0, 1)

        l3.addWidget(QLabel("Cylinder Rod Dia (mm):"), 0, 2)
        self.spn_cyl_rod = QDoubleSpinBox()
        self.spn_cyl_rod.setRange(90.0, 300.0)
        self.spn_cyl_rod.setSingleStep(10.0)
        l3.addWidget(self.spn_cyl_rod, 0, 3)

        l3.addWidget(QLabel("Cylinder Moment Arm (m):"), 1, 0)
        self.spn_arm = QDoubleSpinBox()
        self.spn_arm.setRange(1.5, 5.0)
        self.spn_arm.setSingleStep(0.1)
        l3.addWidget(self.spn_arm, 1, 1)

        l3.addWidget(QLabel("Luffing Pin Dia (mm):"), 1, 2)
        self.spn_pin_dia = QDoubleSpinBox()
        self.spn_pin_dia.setRange(70.0, 250.0)
        self.spn_pin_dia.setSingleStep(5.0)
        l3.addWidget(self.spn_pin_dia, 1, 3)

        l3.addWidget(QLabel("Pin Yield fy (MPa):"), 2, 0)
        self.spn_pin_yield = QDoubleSpinBox()
        self.spn_pin_yield.setRange(400.0, 1000.0)
        self.spn_pin_yield.setSingleStep(50.0)
        l3.addWidget(self.spn_pin_yield, 2, 1)

        self.tabs.addTab(tab3, "Hydraulic Luffing & Pins")

        # Tab 4: Personnel & Marine Environment
        tab4 = QWidget()
        l4 = QGridLayout(tab4)
        l4.addWidget(QLabel("Pedestrian Live Load (kPa):"), 0, 0)
        self.spn_live_load = QDoubleSpinBox()
        self.spn_live_load.setRange(1.0, 5.0)
        self.spn_live_load.setSingleStep(0.5)
        l4.addWidget(self.spn_live_load, 0, 1)

        l4.addWidget(QLabel("Transfer Wind Speed (m/s):"), 0, 2)
        self.spn_wind = QDoubleSpinBox()
        self.spn_wind.setRange(10.0, 35.0)
        self.spn_wind.setSingleStep(2.0)
        l4.addWidget(self.spn_wind, 0, 3)

        l4.addWidget(QLabel("Docking Push Force (kN):"), 1, 0)
        self.spn_push = QDoubleSpinBox()
        self.spn_push.setRange(10.0, 100.0)
        self.spn_push.setSingleStep(5.0)
        l4.addWidget(self.spn_push, 1, 1)

        l4.addWidget(QLabel("Heave Comp Stroke (\u00b1m):"), 1, 2)
        self.spn_heave = QDoubleSpinBox()
        self.spn_heave.setRange(0.5, 5.0)
        self.spn_heave.setSingleStep(0.5)
        l4.addWidget(self.spn_heave, 1, 3)

        self.tabs.addTab(tab4, "Personnel & Environment")

        main_layout.addWidget(self.tabs, stretch=2)

        # Calculation Summary Results Box
        grp_results = QGroupBox("DNV-ST-0358 Offshore Gangway Structural Verification")
        grp_results.setStyleSheet("QGroupBox { font-weight: bold; color: #38bdf8; border: 1px solid #334155; margin-top: 6px; padding-top: 10px; }")
        res_layout = QVBoxLayout(grp_results)

        self.lbl_results = QLabel()
        self.lbl_results.setFont(QFont("Consolas", 9))
        self.lbl_results.setStyleSheet("color: #e2e8f0; background: #020617; padding: 8px; border-radius: 4px;")
        res_layout.addWidget(self.lbl_results)

        self.lbl_status = QLabel()
        self.lbl_status.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        res_layout.addWidget(self.lbl_status)

        main_layout.addWidget(grp_results)

        # Dialog Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply")
        self.btn_modify = QPushButton("Modify")
        self.btn_get = QPushButton("Get")
        self.btn_close = QPushButton("Close")
        self.btn_close.setObjectName("btnClose")

        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_modify)
        btn_layout.addWidget(self.btn_get)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

        # Connect signals
        self.btn_close.clicked.connect(self.reject)
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_modify.clicked.connect(self._on_modify)
        self.btn_get.clicked.connect(self._load_params_to_ui)

        self.spn_ret_len.valueChanged.connect(self._recalculate)
        self.spn_ext_len.valueChanged.connect(self._recalculate)
        self.spn_walk_w.valueChanged.connect(self._recalculate)
        self.spn_boom_d.valueChanged.connect(self._recalculate)
        self.spn_luff_ang.valueChanged.connect(self._recalculate)
        self.cmb_motion.currentIndexChanged.connect(self._recalculate)
        self.spn_ped_dia.valueChanged.connect(self._recalculate)
        self.spn_ped_thk.valueChanged.connect(self._recalculate)
        self.spn_ped_h.valueChanged.connect(self._recalculate)
        self.spn_slew_dia.valueChanged.connect(self._recalculate)
        self.spn_cyl_bore.valueChanged.connect(self._recalculate)
        self.spn_cyl_rod.valueChanged.connect(self._recalculate)
        self.spn_arm.valueChanged.connect(self._recalculate)
        self.spn_pin_dia.valueChanged.connect(self._recalculate)
        self.spn_pin_yield.valueChanged.connect(self._recalculate)
        self.spn_live_load.valueChanged.connect(self._recalculate)
        self.spn_wind.valueChanged.connect(self._recalculate)
        self.spn_push.valueChanged.connect(self._recalculate)
        self.spn_heave.valueChanged.connect(self._recalculate)

    def _load_params_to_ui(self):
        p = self.params
        self.spn_ret_len.setValue(p.retracted_length_m)
        self.spn_ext_len.setValue(p.extended_length_m)
        self.spn_walk_w.setValue(p.walkway_clear_width_m)
        self.spn_boom_d.setValue(p.boom_depth_m)
        self.spn_luff_ang.setValue(p.luffing_angle_deg)
        self.cmb_motion.setCurrentText(p.motion_type.value)
        self.spn_ped_dia.setValue(p.pedestal_outer_dia_mm)
        self.spn_ped_thk.setValue(p.pedestal_wall_thk_mm)
        self.spn_ped_h.setValue(p.pedestal_height_m)
        self.spn_slew_dia.setValue(p.slewing_ring_pitch_dia_mm)
        self.spn_cyl_bore.setValue(p.cylinder_bore_dia_mm)
        self.spn_cyl_rod.setValue(p.cylinder_rod_dia_mm)
        self.spn_arm.setValue(p.cylinder_lever_arm_m)
        self.spn_pin_dia.setValue(p.luffing_pin_dia_mm)
        self.spn_pin_yield.setValue(p.pin_yield_strength_mpa)
        self.spn_live_load.setValue(p.pedestrian_live_load_kpa)
        self.spn_wind.setValue(p.transfer_wind_speed_ms)
        self.spn_push.setValue(p.docking_axial_push_kn)
        self.spn_heave.setValue(p.heave_compensation_stroke_m)

    def _read_params_from_ui(self) -> TelescopicW2WGangwayParameters:
        return TelescopicW2WGangwayParameters(
            retracted_length_m=self.spn_ret_len.value(),
            extended_length_m=self.spn_ext_len.value(),
            walkway_clear_width_m=self.spn_walk_w.value(),
            boom_depth_m=self.spn_boom_d.value(),
            luffing_angle_deg=self.spn_luff_ang.value(),
            motion_type=GangwayMotionType(self.cmb_motion.currentText()),
            pedestal_outer_dia_mm=self.spn_ped_dia.value(),
            pedestal_wall_thk_mm=self.spn_ped_thk.value(),
            pedestal_height_m=self.spn_ped_h.value(),
            slewing_ring_pitch_dia_mm=self.spn_slew_dia.value(),
            cylinder_bore_dia_mm=self.spn_cyl_bore.value(),
            cylinder_rod_dia_mm=self.spn_cyl_rod.value(),
            cylinder_lever_arm_m=self.spn_arm.value(),
            luffing_pin_dia_mm=self.spn_pin_dia.value(),
            pin_yield_strength_mpa=self.spn_pin_yield.value(),
            pedestrian_live_load_kpa=self.spn_live_load.value(),
            transfer_wind_speed_ms=self.spn_wind.value(),
            docking_axial_push_kn=self.spn_push.value(),
            heave_compensation_stroke_m=self.spn_heave.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = TelescopicW2WGangwayEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        res_txt = (
            f"=== DNV-ST-0358 WALK-TO-WORK GANGWAY VERIFICATION ===\n"
            f"Boom Geometry:     Reach = {self.report.extended_reach_m:.1f} m (Retracted {self.params.retracted_length_m:.1f} m, Stroke {self.params.extended_length_m - self.params.retracted_length_m:.1f} m) | Angle {self.params.luffing_angle_deg:.1f} deg\n"
            f"Telescopic Mass:   Boom Tare = {self.report.total_boom_tare_mass_tonnes:.1f} t | Live Load = {self.report.personnel_live_load_kn:.0f} kN | Total W = {self.report.total_extended_gravity_load_kn:.0f} kN\n"
            f"Luffing Hinge:     Pivot M = {self.report.pivot_overturning_moment_knm:.0f} kNm | Cylinder Thrust (each) = {self.report.single_cylinder_thrust_kn:.0f} kN\n"
            f"Pivot Pin Shear:   \u00d8{self.params.luffing_pin_dia_mm:.0f} mm Double Shear: \u03c4 = {self.report.pivot_pin_shear_stress_mpa:.1f} MPa (allowable {self.report.pivot_pin_allowable_shear_mpa:.1f} MPa, util={self.report.pivot_pin_utilization:.2f})\n"
            f"Outer Boom Stress: \u03c3_b = {self.report.outer_boom_bending_stress_mpa:.1f} MPa (util={self.report.outer_boom_flexure_utilization:.2f})\n"
            f"Cantilever Sag:    Deflection = {self.report.tip_vertical_sag_mm:.1f} mm vs Allowable {self.report.allowable_tip_sag_mm:.1f} mm ({self.report.deflection_status})\n"
            f"Pedestal Tower:    Base \u03c3 = {self.report.pedestal_combined_stress_mpa:.1f} MPa (util={self.report.pedestal_utilization:.2f})\n"
            f"OVERALL STATUS:    {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        status_color = "#22c55e" if self.report.adequacy == "ADEQUATE" else "#ef4444"
        self.lbl_status.setStyleSheet(f"color: {status_color};")
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Cylinder: {self.report.single_cylinder_thrust_kn:.0f} kN | Pin Util: {self.report.pivot_pin_utilization:.2f}")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "TELESCOPIC_W2W_GANGWAY_1083", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.gangway_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "TELESCOPIC_W2W_GANGWAY_1083", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.gangway_applied.emit(data)
