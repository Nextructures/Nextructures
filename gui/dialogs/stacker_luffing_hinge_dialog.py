"""
gui/dialogs/stacker_luffing_hinge_dialog.py

Interactive Tekla-Themed Dialog for Radial Stacker & Reclaimer Boom Luffing Pivot Hinges & Slewing Rings
(Tekla Structures Component 1084 / DIN 22261 / AS 4324.1 / ISO 5049-1 Parity).
Features live 2D CAD elevation preview canvas, alloy pin double shear and bending analysis,
bronze bushing contact pressure, clevis ear tear-out, and Grade 10.9 slewing bolt tension checks.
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

from core.stacker_luffing_hinge_engine import (
    StackerLuffingHingeParameters, StackerLuffingHingeDesignReport, StackerLuffingHingeEngine,
    LuffingDriveType, BushingType
)


class StackerLuffingHingePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the stacker luffing hinge elevation, clevis, alloy pin, and hydraulic cylinder."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = StackerLuffingHingeParameters()
        self.report: Optional[StackerLuffingHingeDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: StackerLuffingHingeParameters, report: StackerLuffingHingeDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#0d1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        cx = w * 0.40
        base_y = h - 45.0

        # 1. Turntable & Slewing Ring Pedestal
        slew_dia_px = min(w * 0.45, float(self.params.slewing_ring_dia_m) * 35.0)
        ped_rect = QRectF(cx - slew_dia_px / 2.0, base_y - 30.0, slew_dia_px, 30.0)
        painter.setBrush(QBrush(QColor("#2c3e50")))
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawRect(ped_rect)

        # Slewing ring raceway
        ring_rect = QRectF(cx - slew_dia_px * 0.46, base_y - 42.0, slew_dia_px * 0.92, 12.0)
        painter.setBrush(QBrush(QColor("#34495e")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.drawRect(ring_rect)

        # Ground line
        painter.setPen(QPen(QColor("#334155"), 2))
        painter.drawLine(20, int(base_y), int(w - 20), int(base_y))

        # 2. Main Pylon Tower Lug
        pylon_h = 100.0
        pylon_w = 70.0
        pylon_top_y = base_y - 42.0 - pylon_h

        pylon_path = QPainterPath()
        pylon_path.moveTo(cx - pylon_w / 2.0, base_y - 42.0)
        pylon_path.lineTo(cx - pylon_w * 0.35, pylon_top_y)
        pylon_path.arcTo(cx - 30.0, pylon_top_y - 30.0, 60.0, 60.0, 180, -180)
        pylon_path.lineTo(cx + pylon_w / 2.0, base_y - 42.0)
        pylon_path.closeSubpath()

        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.drawPath(pylon_path)

        # Pivot center point
        pin_cy = pylon_top_y
        pin_cx = cx

        # 3. Luffing Hydraulic Cylinder Assembly (Left anchor to boom bottom chord)
        cyl_base_x = cx - slew_dia_px * 0.35
        cyl_base_y = base_y - 45.0
        cyl_rod_x = pin_cx + 110.0
        cyl_rod_y = pin_cy + 30.0

        painter.setPen(QPen(QColor("#991b1b"), 8))
        painter.drawLine(int(cyl_base_x), int(cyl_base_y), int(cyl_rod_x - 30.0), int(cyl_rod_y - 10.0))
        # Cylinder rod
        painter.setPen(QPen(QColor("#cbd5e1"), 4))
        painter.drawLine(int(cyl_rod_x - 30.0), int(cyl_rod_y - 10.0), int(cyl_rod_x), int(cyl_rod_y))
        # Cylinder pins
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#d97706"), 1))
        painter.drawEllipse(QPointF(cyl_base_x, cyl_base_y), 4.0, 4.0)
        painter.drawEllipse(QPointF(cyl_rod_x, cyl_rod_y), 4.0, 4.0)

        # 4. Boom Truss Lattice projecting upwards at elevation angle
        elev_deg = max(-15.0, min(25.0, float(self.params.max_luffing_angle_deg)))
        rad = math.radians(elev_deg)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)

        boom_len_px = 180.0
        bx_end = pin_cx + boom_len_px * cos_a
        by_end = pin_cy - boom_len_px * sin_a

        # Boom chords
        chord_depth = 34.0
        painter.setPen(QPen(QColor("#2563eb"), 4))
        # Top chord
        painter.drawLine(int(pin_cx), int(pin_cy - chord_depth), int(bx_end), int(by_end - chord_depth))
        # Bottom chord
        painter.drawLine(int(pin_cx), int(pin_cy), int(bx_end), int(by_end))

        # Boom lacings
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        n_bays = 5
        dx_bay = (bx_end - pin_cx) / n_bays
        dy_bay = (by_end - pin_cy) / n_bays
        for b in range(n_bays):
            x1 = pin_cx + b * dx_bay
            y1_bot = pin_cy + b * dy_bay
            y1_top = y1_bot - chord_depth

            x2 = pin_cx + (b + 1) * dx_bay
            y2_bot = pin_cy + (b + 1) * dy_bay
            y2_top = y2_bot - chord_depth

            painter.drawLine(int(x1), int(y1_top), int(x2), int(y2_bot))
            painter.drawLine(int(x2), int(y2_top), int(x2), int(y2_bot))

        # 5. Heavy Alloy Forged Pin & Self-Lubricating Bushing at Pivot
        pin_r_px = min(22.0, max(12.0, float(self.params.pin_diameter_mm) * 0.08))
        # Outer bushing ring
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.drawEllipse(QPointF(pin_cx, pin_cy), pin_r_px + 5.0, pin_r_px + 5.0)

        # Alloy Pin core
        painter.setBrush(QBrush(QColor("#ea580c")))
        painter.setPen(QPen(QColor("#ffedd5"), 1.5))
        painter.drawEllipse(QPointF(pin_cx, pin_cy), pin_r_px, pin_r_px)

        # Pin Centerline Crosshair
        painter.setPen(QPen(QColor("#ffffff"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(pin_cx - pin_r_px - 8.0), int(pin_cy), int(pin_cx + pin_r_px + 8.0), int(pin_cy))
        painter.drawLine(int(pin_cx), int(pin_cy - pin_r_px - 8.0), int(pin_cx), int(pin_cy + pin_r_px + 8.0))

        # 6. Status and Dimension Labels
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_color = QColor("#22c55e") if self.report.is_overall_ok else QColor("#ef4444")
        painter.setPen(status_color)
        painter.drawText(15, 25, f"STATUS: {self.report.status_summary}")

        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 45, f"Hinge Reaction R = {self.report.resultant_radial_force_per_hinge_kn:.1f} kN")
        painter.drawText(15, 60, f"Pin Diam: \u2205{self.params.pin_diameter_mm:.0f} mm ({self.params.pin_material_grade})")
        painter.drawText(15, 75, f"Pin Shear: {self.report.pin_shear_stress_mpa:.1f} / {self.report.pin_allowable_shear_mpa:.1f} MPa")
        painter.drawText(15, 90, f"Bushing Press: {self.report.bushing_contact_pressure_mpa:.1f} / {self.report.bushing_allowable_pressure_mpa:.1f} MPa")
        painter.drawText(15, 105, f"Slew Bolts: {self.report.max_slewing_bolt_tension_kn:.1f} / {self.report.slewing_bolt_capacity_kn:.1f} kN")

        painter.end()


class StackerLuffingHingeDialog(QDialog):
    """
    Tekla Structures 2022 Parity Dialog: Radial Stacker & Reclaimer Boom Luffing Pivot Hinge & Slewing Bearing
    (Component 1084 / DIN 22261 / AS 4324.1).
    """
    stacker_luffing_hinge_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[StackerLuffingHingeParameters] = None):
        super().__init__(parent)
        self.params = params or StackerLuffingHingeParameters()
        self.report: Optional[StackerLuffingHingeDesignReport] = None

        self.setWindowTitle("Stacker / Reclaimer Boom Luffing Hinge & Slewing Bearing (Component 1084)")
        self.resize(920, 640)
        self.setObjectName("TeklaCADDialog")

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        # Header Banner
        header = QFrame()
        header.setStyleSheet("background-color: #1e293b; border-radius: 4px; padding: 6px;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(8, 4, 8, 4)
        lbl_title = QLabel("RADIAL STACKER BOOM LUFFING HINGE & SLEWING BEARING (1084 / DIN 22261)")
        lbl_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #f8fafc;")
        lbl_sub = QLabel("Tekla Structures Component Parity | DIN 22261 & AS 4324.1")
        lbl_sub.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        h_layout.addWidget(lbl_sub)
        main_layout.addWidget(header)

        # Live 2D Preview Widget
        self.preview_widget = StackerLuffingHingePreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # Tabs for Parameter Input & Calculations
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        # --- Tab 1: Boom Geometry & Outreach ---
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Component Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Boom Outreach Radius (m):"), 0, 2)
        self.sp_boom_len = QDoubleSpinBox()
        self.sp_boom_len.setRange(10.0, 120.0)
        self.sp_boom_len.setValue(self.params.boom_length_m)
        self.sp_boom_len.setSingleStep(5.0)
        l_geom.addWidget(self.sp_boom_len, 0, 3)

        l_geom.addWidget(QLabel("Lateral Pivot Spacing (mm):"), 1, 0)
        self.sp_pivot_w = QDoubleSpinBox()
        self.sp_pivot_w.setRange(1000.0, 8000.0)
        self.sp_pivot_w.setValue(self.params.boom_width_at_pivot_mm)
        self.sp_pivot_w.setSingleStep(200.0)
        l_geom.addWidget(self.sp_pivot_w, 1, 1)

        l_geom.addWidget(QLabel("Luffing Drive Mechanism:"), 1, 2)
        self.cb_luffing_drive = QComboBox()
        for drive in LuffingDriveType:
            self.cb_luffing_drive.addItem(drive.value, drive)
        l_geom.addWidget(self.cb_luffing_drive, 1, 3)

        l_geom.addWidget(QLabel("Min Luffing Depression (deg):"), 2, 0)
        self.sp_min_angle = QDoubleSpinBox()
        self.sp_min_angle.setRange(-30.0, 0.0)
        self.sp_min_angle.setValue(self.params.min_luffing_angle_deg)
        l_geom.addWidget(self.sp_min_angle, 2, 1)

        l_geom.addWidget(QLabel("Max Luffing Elevation (deg):"), 2, 2)
        self.sp_max_angle = QDoubleSpinBox()
        self.sp_max_angle.setRange(5.0, 35.0)
        self.sp_max_angle.setValue(self.params.max_luffing_angle_deg)
        l_geom.addWidget(self.sp_max_angle, 2, 3)

        self.tabs.addTab(tab_geom, "Boom Geometry & Outreach")

        # --- Tab 2: Luffing Alloy Pin & Bushing ---
        tab_pin = QWidget()
        l_pin = QGridLayout(tab_pin)

        l_pin.addWidget(QLabel("Alloy Pin Diameter (mm):"), 0, 0)
        self.sp_pin_dia = QDoubleSpinBox()
        self.sp_pin_dia.setRange(80.0, 600.0)
        self.sp_pin_dia.setValue(self.params.pin_diameter_mm)
        self.sp_pin_dia.setSingleStep(10.0)
        l_pin.addWidget(self.sp_pin_dia, 0, 1)

        l_pin.addWidget(QLabel("Pin Length through Clevis (mm):"), 0, 2)
        self.sp_pin_len = QDoubleSpinBox()
        self.sp_pin_len.setRange(300.0, 1600.0)
        self.sp_pin_len.setValue(self.params.pin_length_mm)
        self.sp_pin_len.setSingleStep(50.0)
        l_pin.addWidget(self.sp_pin_len, 0, 3)

        l_pin.addWidget(QLabel("Alloy Steel Grade:"), 1, 0)
        self.ed_pin_grade = QLineEdit(self.params.pin_material_grade)
        l_pin.addWidget(self.ed_pin_grade, 1, 1)

        l_pin.addWidget(QLabel("Pin Yield Strength Fy (MPa):"), 1, 2)
        self.sp_pin_fy = QDoubleSpinBox()
        self.sp_pin_fy.setRange(400.0, 1200.0)
        self.sp_pin_fy.setValue(self.params.pin_yield_strength_mpa)
        l_pin.addWidget(self.sp_pin_fy, 1, 3)

        l_pin.addWidget(QLabel("Bushing Type:"), 2, 0)
        self.cb_bushing = QComboBox()
        for bsh in BushingType:
            self.cb_bushing.addItem(bsh.value, bsh)
        l_pin.addWidget(self.cb_bushing, 2, 1)

        l_pin.addWidget(QLabel("Center Lug Thickness (mm):"), 2, 2)
        self.sp_center_lug_t = QDoubleSpinBox()
        self.sp_center_lug_t.setRange(40.0, 300.0)
        self.sp_center_lug_t.setValue(self.params.center_lug_thk_mm)
        l_pin.addWidget(self.sp_center_lug_t, 2, 3)

        l_pin.addWidget(QLabel("Clevis Outer Ear Thk (mm):"), 3, 0)
        self.sp_ear_t = QDoubleSpinBox()
        self.sp_ear_t.setRange(25.0, 200.0)
        self.sp_ear_t.setValue(self.params.clevis_ear_thk_mm)
        l_pin.addWidget(self.sp_ear_t, 3, 1)

        l_pin.addWidget(QLabel("Lug Edge Distance (mm):"), 3, 2)
        self.sp_edge_dist = QDoubleSpinBox()
        self.sp_edge_dist.setRange(100.0, 600.0)
        self.sp_edge_dist.setValue(self.params.lug_edge_distance_mm)
        l_pin.addWidget(self.sp_edge_dist, 3, 3)

        self.tabs.addTab(tab_pin, "Luffing Alloy Pin & Bushing")

        # --- Tab 3: Mechanical Loads (DIN 22261) ---
        tab_loads = QWidget()
        l_loads = QGridLayout(tab_loads)

        l_loads.addWidget(QLabel("Boom Structural Steel (tonnes):"), 0, 0)
        self.sp_boom_w = QDoubleSpinBox()
        self.sp_boom_w.setRange(10.0, 400.0)
        self.sp_boom_w.setValue(self.params.boom_steel_dead_load_tonnes)
        l_loads.addWidget(self.sp_boom_w, 0, 1)

        l_loads.addWidget(QLabel("Conveyor Machinery (tonnes):"), 0, 2)
        self.sp_mach_w = QDoubleSpinBox()
        self.sp_mach_w.setRange(5.0, 150.0)
        self.sp_mach_w.setValue(self.params.belt_and_machinery_load_tonnes)
        l_loads.addWidget(self.sp_mach_w, 0, 3)

        l_loads.addWidget(QLabel("Ore Live Burden (tonnes):"), 1, 0)
        self.sp_ore_w = QDoubleSpinBox()
        self.sp_ore_w.setRange(5.0, 200.0)
        self.sp_ore_w.setValue(self.params.material_burden_tonnes)
        l_loads.addWidget(self.sp_ore_w, 1, 1)

        l_loads.addWidget(QLabel("Counterweight Mass (tonnes):"), 1, 2)
        self.sp_cw_w = QDoubleSpinBox()
        self.sp_cw_w.setRange(20.0, 500.0)
        self.sp_cw_w.setValue(self.params.counterweight_load_tonnes)
        l_loads.addWidget(self.sp_cw_w, 1, 3)

        l_loads.addWidget(QLabel("Dynamic Wind Moment (kNm):"), 2, 0)
        self.sp_wind_m = QDoubleSpinBox()
        self.sp_wind_m.setRange(500.0, 50000.0)
        self.sp_wind_m.setValue(self.params.dynamic_wind_moment_knm)
        self.sp_wind_m.setSingleStep(500.0)
        l_loads.addWidget(self.sp_wind_m, 2, 1)

        l_loads.addWidget(QLabel("Slewing Ring Diameter (m):"), 2, 2)
        self.sp_slew_dia = QDoubleSpinBox()
        self.sp_slew_dia.setRange(2.0, 10.0)
        self.sp_slew_dia.setValue(self.params.slewing_ring_dia_m)
        self.sp_slew_dia.setSingleStep(0.2)
        l_loads.addWidget(self.sp_slew_dia, 2, 3)

        l_loads.addWidget(QLabel("Number of Slewing Bolts:"), 3, 0)
        self.sp_num_bolts = QSpinBox()
        self.sp_num_bolts.setRange(24, 160)
        self.sp_num_bolts.setValue(self.params.num_slewing_bolts)
        self.sp_num_bolts.setSingleStep(4)
        l_loads.addWidget(self.sp_num_bolts, 3, 1)

        l_loads.addWidget(QLabel("Slewing Bolt Diameter (mm):"), 3, 2)
        self.sp_bolt_dia = QDoubleSpinBox()
        self.sp_bolt_dia.setRange(20.0, 64.0)
        self.sp_bolt_dia.setValue(self.params.slewing_bolt_dia_mm)
        l_loads.addWidget(self.sp_bolt_dia, 3, 3)

        self.tabs.addTab(tab_loads, "Mechanical Loads (DIN 22261)")

        # --- Tab 4: DIN 22261 Report ---
        tab_report = QWidget()
        l_rep = QVBoxLayout(tab_report)
        self.lbl_report_status = QLabel("STATUS: CALCULATING...")
        self.lbl_report_status.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px;")
        l_rep.addWidget(self.lbl_report_status)

        self.lbl_report_details = QLabel()
        self.lbl_report_details.setStyleSheet("font-family: Consolas; font-size: 11px; background-color: #0f172a; color: #f1f5f9; padding: 8px; border-radius: 4px;")
        self.lbl_report_details.setWordWrap(True)
        l_rep.addWidget(self.lbl_report_details)
        l_rep.addStretch()

        self.tabs.addTab(tab_report, "DIN 22261 Report")

        main_layout.addWidget(self.tabs)

        # Bottom Button Bar
        btn_bar = QHBoxLayout()
        btn_bar.addStretch()

        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_bar.addWidget(self.btn_close)

        main_layout.addLayout(btn_bar)

        # Live recalculation connections
        self.sp_boom_len.valueChanged.connect(self._recalculate)
        self.sp_pivot_w.valueChanged.connect(self._recalculate)
        self.sp_pin_dia.valueChanged.connect(self._recalculate)
        self.sp_pin_len.valueChanged.connect(self._recalculate)
        self.sp_pin_fy.valueChanged.connect(self._recalculate)
        self.sp_center_lug_t.valueChanged.connect(self._recalculate)
        self.sp_ear_t.valueChanged.connect(self._recalculate)
        self.sp_edge_dist.valueChanged.connect(self._recalculate)
        self.sp_boom_w.valueChanged.connect(self._recalculate)
        self.sp_mach_w.valueChanged.connect(self._recalculate)
        self.sp_ore_w.valueChanged.connect(self._recalculate)
        self.sp_cw_w.valueChanged.connect(self._recalculate)
        self.sp_wind_m.valueChanged.connect(self._recalculate)
        self.sp_slew_dia.valueChanged.connect(self._recalculate)
        self.sp_num_bolts.valueChanged.connect(self._recalculate)
        self.sp_bolt_dia.valueChanged.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.boom_length_m = self.sp_boom_len.value()
        self.params.boom_width_at_pivot_mm = self.sp_pivot_w.value()
        self.params.luffing_drive = self.cb_luffing_drive.currentData()
        self.params.min_luffing_angle_deg = self.sp_min_angle.value()
        self.params.max_luffing_angle_deg = self.sp_max_angle.value()
        self.params.pin_diameter_mm = self.sp_pin_dia.value()
        self.params.pin_length_mm = self.sp_pin_len.value()
        self.params.pin_material_grade = self.ed_pin_grade.text()
        self.params.pin_yield_strength_mpa = self.sp_pin_fy.value()
        self.params.bushing_type = self.cb_bushing.currentData()
        self.params.center_lug_thk_mm = self.sp_center_lug_t.value()
        self.params.clevis_ear_thk_mm = self.sp_ear_t.value()
        self.params.lug_edge_distance_mm = self.sp_edge_dist.value()
        self.params.boom_steel_dead_load_tonnes = self.sp_boom_w.value()
        self.params.belt_and_machinery_load_tonnes = self.sp_mach_w.value()
        self.params.material_burden_tonnes = self.sp_ore_w.value()
        self.params.counterweight_load_tonnes = self.sp_cw_w.value()
        self.params.dynamic_wind_moment_knm = self.sp_wind_m.value()
        self.params.slewing_ring_dia_m = self.sp_slew_dia.value()
        self.params.num_slewing_bolts = self.sp_num_bolts.value()
        self.params.slewing_bolt_dia_mm = self.sp_bolt_dia.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = StackerLuffingHingeEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"TOTAL VERTICAL LOAD:        {self.report.total_vertical_reaction_kn:.1f} kN (Boom + Machinery + Burden + CW)\n"
            f"LATERAL WIND REACTION:      {self.report.total_horizontal_reaction_kn:.1f} kN\n"
            f"RESULTANT LOAD PER HINGE:   {self.report.resultant_radial_force_per_hinge_kn:.1f} kN\n"
            f"PIN DOUBLE SHEAR STRESS:    {self.report.pin_shear_stress_mpa:.1f} MPa <= {self.report.pin_allowable_shear_mpa:.1f} MPa ({'PASS' if self.report.pin_shear_ok else 'FAIL'})\n"
            f"PIN BENDING STRESS:         {self.report.pin_bending_stress_mpa:.1f} MPa (M_pin = {self.report.pin_bending_moment_knm:.2f} kNm, {'PASS' if self.report.pin_bending_ok else 'FAIL'})\n"
            f"BUSHING CONTACT PRESSURE:   {self.report.bushing_contact_pressure_mpa:.1f} MPa <= {self.report.bushing_allowable_pressure_mpa:.1f} MPa ({'PASS' if self.report.bushing_bearing_ok else 'FAIL'})\n"
            f"CLEVIS EAR TEAR-OUT STRESS: {self.report.clevis_tear_out_stress_mpa:.1f} MPa <= {self.report.clevis_tear_out_allowable_mpa:.1f} MPa ({'PASS' if self.report.clevis_tear_out_ok else 'FAIL'})\n"
            f"SLEWING RING OVERTURNING M: {self.report.slewing_overturning_moment_knm:.1f} kNm\n"
            f"MAX SLEWING BOLT TENSION:   {self.report.max_slewing_bolt_tension_kn:.1f} kN <= {self.report.slewing_bolt_capacity_kn:.1f} kN (Grade 10.9: {'PASS' if self.report.slewing_bolts_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.stacker_luffing_hinge_applied.emit({
            "name": self.params.name,
            "boom_length_m": self.params.boom_length_m,
            "pin_diameter_mm": self.params.pin_diameter_mm,
            "resultant_radial_force_per_hinge_kn": self.report.resultant_radial_force_per_hinge_kn if self.report else 0.0,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
