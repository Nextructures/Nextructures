"""
gui/dialogs/cable_stayed_tower_saddle_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Cable-Stayed Bridge Tower Cable Saddle Casing & Friction Anchor Head
(Tekla Component 1066).
Shortcut: Ctrl+Alt+2.
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.cable_stayed_tower_saddle_engine import (
    CableStayedTowerSaddleParameters, CableStayedTowerSaddleReport,
    CableStayedTowerSaddleEngine, SaddleFrictionType
)


class CableStayedTowerSaddlePreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Tower Cable Saddle 1066."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = CableStayedTowerSaddleParameters()
        self.engine = CableStayedTowerSaddleEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: CableStayedTowerSaddleParameters, report: CableStayedTowerSaddleReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Bridge Pylon Concrete Core Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        pylon_box = QRectF(w * 0.15, h * 0.12, w * 0.70, h * 0.80)
        painter.setPen(QPen(QColor("#334155"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(pylon_box)

        # Concrete hatching lines
        painter.setPen(QPen(QColor("#475569"), 1, Qt.PenStyle.DotLine))
        painter.drawLine(int(pylon_box.left()), int(pylon_box.top()), int(pylon_box.left() + 40), int(pylon_box.top() + 40))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(pylon_box.left() + 10), int(pylon_box.bottom() - 10), f"Pylon Core C{self.params.pylon_concrete_fck_mpa:.0f}/67")

        cx = w * 0.5
        cy = h * 0.90
        scale = min(w / 7000.0, h / 6500.0)

        # Curved Saddle Conduit Casing Arch
        r_px = max(120.0, min(240.0, self.params.saddle_radius_mm * scale))
        arc_deg = self.params.saddle_arc_angle_deg
        start_ang_deg = 90.0 - (arc_deg * 0.5)

        casing_t_px = max(6.0, min(14.0, self.params.conduit_casing_od_mm * scale * 0.5))

        # Draw curved saddle path
        path_casing = QPainterPath()
        path_casing.arcMoveTo(cx - r_px, cy - r_px, 2*r_px, 2*r_px, start_ang_deg)
        path_casing.arcTo(cx - r_px, cy - r_px, 2*r_px, 2*r_px, start_ang_deg, arc_deg)

        painter.setPen(QPen(QColor("#0284c7"), casing_t_px * 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        painter.drawPath(path_casing)

        # Draw internal strand bundle
        painter.setPen(QPen(QColor("#cbd5e1"), casing_t_px * 0.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        painter.drawPath(path_casing)

        # Entry & Exit Anchor Head Bearing Plates
        left_ang_rad = math.radians(start_ang_deg)
        right_ang_rad = math.radians(start_ang_deg + arc_deg)

        lx = cx + r_px * math.cos(left_ang_rad)
        ly = cy - r_px * math.sin(left_ang_rad)
        rx = cx + r_px * math.cos(right_ang_rad)
        ry = cy - r_px * math.sin(right_ang_rad)

        painter.setPen(QPen(QColor("#b45309"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRoundedRect(QRectF(lx - 12, ly - 18, 24, 36), 3, 3)
        painter.drawRoundedRect(QRectF(rx - 12, ry - 18, 24, 36), 3, 3)

        # Transverse Prestressing Tie-Rods (Red vertical clamping lines)
        painter.setPen(QPen(QColor("#dc2626"), 2, Qt.PenStyle.DashLine))
        tie_offsets = [-35.0, -12.0, 12.0, 35.0]
        for tx in tie_offsets:
            painter.drawLine(int(cx + tx), int(cy - r_px - 25), int(cx + tx), int(cy - r_px + 25))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "CABLE-STAYED TOWER CABLE SADDLE & ANCHOR (1066)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Radius R={self.params.saddle_radius_mm:.0f}mm | {self.params.strand_count}x 0.6\" Strands | Max Tension: {self.params.max_stay_tension_kn:.0f} kN")

        # Status badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 110, 10, 98, 26), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 100, 27, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class CableStayedTowerSaddleDialog(QDialog):
    """Full-featured Tekla-parity modal dialog for Tower Cable Saddle 1066."""

    saddle_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[CableStayedTowerSaddleParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Cable-Stayed Bridge Tower Cable Saddle (1066) [Ctrl+Alt+2]")
        self.resize(880, 680)

        self.params = params or CableStayedTowerSaddleParameters()
        self.engine = CableStayedTowerSaddleEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Top Preview Canvas
        self.preview_widget = CableStayedTowerSaddlePreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # Tab Widget
        self.tabs = QTabWidget(self)
        self._create_tab_saddle_casing()
        self._create_tab_strands_plates()
        self._create_tab_tierods_diaphragms()
        self._create_tab_tension_loads()
        main_layout.addWidget(self.tabs)

        # Results summary label
        self.lbl_results = QLabel(self)
        self.lbl_results.setStyleSheet("background-color: #0f172a; color: #f8fafc; padding: 10px; border-radius: 6px; font-family: Segoe UI;")
        main_layout.addWidget(self.lbl_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply", self)
        self.btn_apply.clicked.connect(self._apply)
        self.btn_create = QPushButton("Create 3D Elements", self)
        self.btn_create.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold;")
        self.btn_create.clicked.connect(self._create_3d)
        self.btn_close = QPushButton("Close", self)
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_create)
        btn_layout.addWidget(self.btn_close)
        main_layout.addLayout(btn_layout)

    def _create_tab_saddle_casing(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Saddle Friction Type:"), 0, 0)
        self.combo_type = QComboBox()
        self.combo_type.addItems([e.value for e in SaddleFrictionType])
        self.combo_type.setCurrentText(self.params.saddle_type.value)
        self.combo_type.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_type, 0, 1)

        grid.addWidget(QLabel("Saddle Radius (mm):"), 1, 0)
        self.spin_radius = QDoubleSpinBox()
        self.spin_radius.setRange(2000.0, 15000.0)
        self.spin_radius.setValue(self.params.saddle_radius_mm)
        self.spin_radius.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_radius, 1, 1)

        grid.addWidget(QLabel("Deviation Arc Angle (deg):"), 2, 0)
        self.spin_arc = QDoubleSpinBox()
        self.spin_arc.setRange(15.0, 90.0)
        self.spin_arc.setValue(self.params.saddle_arc_angle_deg)
        self.spin_arc.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_arc, 2, 1)

        grid.addWidget(QLabel("Casing Conduit OD (mm):"), 3, 0)
        self.spin_casing_od = QDoubleSpinBox()
        self.spin_casing_od.setRange(300.0, 1200.0)
        self.spin_casing_od.setValue(self.params.conduit_casing_od_mm)
        self.spin_casing_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_casing_od, 3, 1)

        grid.addWidget(QLabel("Casing Wall Thickness (mm):"), 4, 0)
        self.spin_casing_wt = QDoubleSpinBox()
        self.spin_casing_wt.setRange(15.0, 80.0)
        self.spin_casing_wt.setValue(self.params.conduit_casing_wt_mm)
        self.spin_casing_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_casing_wt, 4, 1)

        grid.setRowStretch(5, 1)
        self.tabs.addTab(tab, "Saddle Casing & Curvature")

    def _create_tab_strands_plates(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Stay Strand Count:"), 0, 0)
        self.spin_strands = QDoubleSpinBox()
        self.spin_strands.setRange(12, 127)
        self.spin_strands.setDecimals(0)
        self.spin_strands.setValue(self.params.strand_count)
        self.spin_strands.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_strands, 0, 1)

        grid.addWidget(QLabel("Strand Friction Coeff:"), 1, 0)
        self.spin_friction = QDoubleSpinBox()
        self.spin_friction.setRange(0.10, 0.60)
        self.spin_friction.setValue(self.params.friction_coefficient)
        self.spin_friction.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_friction, 1, 1)

        grid.addWidget(QLabel("Anchor Bearing Plate OD (mm):"), 2, 0)
        self.spin_plate_od = QDoubleSpinBox()
        self.spin_plate_od.setRange(600.0, 2000.0)
        self.spin_plate_od.setValue(self.params.bearing_plate_od_mm)
        self.spin_plate_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_plate_od, 2, 1)

        grid.addWidget(QLabel("Anchor Bearing Plate Thk (mm):"), 3, 0)
        self.spin_plate_t = QDoubleSpinBox()
        self.spin_plate_t.setRange(40.0, 150.0)
        self.spin_plate_t.setValue(self.params.bearing_plate_thk_mm)
        self.spin_plate_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_plate_t, 3, 1)

        grid.addWidget(QLabel("Bearing Plate Yield fy (MPa):"), 4, 0)
        self.spin_forg_fy = QDoubleSpinBox()
        self.spin_forg_fy.setRange(400.0, 1000.0)
        self.spin_forg_fy.setValue(self.params.forging_yield_mpa)
        self.spin_forg_fy.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_forg_fy, 4, 1)

        grid.setRowStretch(5, 1)
        self.tabs.addTab(tab, "Strands & Anchor Plates")

    def _create_tab_tierods_diaphragms(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Transverse Tie-Rod Count:"), 0, 0)
        self.spin_tie_cnt = QDoubleSpinBox()
        self.spin_tie_cnt.setRange(2, 12)
        self.spin_tie_cnt.setDecimals(0)
        self.spin_tie_cnt.setValue(self.params.tie_rod_count)
        self.spin_tie_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tie_cnt, 0, 1)

        grid.addWidget(QLabel("Tie-Rod Diameter (mm):"), 1, 0)
        self.spin_tie_dia = QDoubleSpinBox()
        self.spin_tie_dia.setRange(24.0, 75.0)
        self.spin_tie_dia.setValue(self.params.tie_rod_dia_mm)
        self.spin_tie_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tie_dia, 1, 1)

        grid.addWidget(QLabel("Tie-Rod Preload (kN/rod):"), 2, 0)
        self.spin_tie_f = QDoubleSpinBox()
        self.spin_tie_f.setRange(100.0, 1500.0)
        self.spin_tie_f.setValue(self.params.tie_rod_preload_kn)
        self.spin_tie_f.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tie_f, 2, 1)

        grid.addWidget(QLabel("Pylon Concrete fck (MPa):"), 3, 0)
        self.spin_pylon_fck = QDoubleSpinBox()
        self.spin_pylon_fck.setRange(30.0, 100.0)
        self.spin_pylon_fck.setValue(self.params.pylon_concrete_fck_mpa)
        self.spin_pylon_fck.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pylon_fck, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Tie-Rods & Diaphragms")

    def _create_tab_tension_loads(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Peak Stay Tension T_max (kN):"), 0, 0)
        self.spin_tmax = QDoubleSpinBox()
        self.spin_tmax.setRange(2000.0, 40000.0)
        self.spin_tmax.setValue(self.params.max_stay_tension_kn)
        self.spin_tmax.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tmax, 0, 1)

        grid.addWidget(QLabel("Asymmetric Differential \u0394T (kN):"), 1, 0)
        self.spin_dt = QDoubleSpinBox()
        self.spin_dt.setRange(200.0, 10000.0)
        self.spin_dt.setValue(self.params.differential_tension_kn)
        self.spin_dt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_dt, 1, 1)

        grid.addWidget(QLabel("Casing Steel Yield fy (MPa):"), 2, 0)
        self.spin_casing_fy = QDoubleSpinBox()
        self.spin_casing_fy.setRange(250.0, 690.0)
        self.spin_casing_fy.setValue(self.params.casing_yield_mpa)
        self.spin_casing_fy.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_casing_fy, 2, 1)

        grid.setRowStretch(3, 1)
        self.tabs.addTab(tab, "Tension & Live Loads")

    def _update_params(self):
        self.params.saddle_type = SaddleFrictionType(self.combo_type.currentText())
        self.params.saddle_radius_mm = self.spin_radius.value()
        self.params.saddle_arc_angle_deg = self.spin_arc.value()
        self.params.conduit_casing_od_mm = self.spin_casing_od.value()
        self.params.conduit_casing_wt_mm = self.spin_casing_wt.value()

        self.params.strand_count = int(self.spin_strands.value())
        self.params.friction_coefficient = self.spin_friction.value()
        self.params.bearing_plate_od_mm = self.spin_plate_od.value()
        self.params.bearing_plate_thk_mm = self.spin_plate_t.value()
        self.params.forging_yield_mpa = self.spin_forg_fy.value()

        self.params.tie_rod_count = int(self.spin_tie_cnt.value())
        self.params.tie_rod_dia_mm = self.spin_tie_dia.value()
        self.params.tie_rod_preload_kn = self.spin_tie_f.value()
        self.params.pylon_concrete_fck_mpa = self.spin_pylon_fck.value()

        self.params.max_stay_tension_kn = self.spin_tmax.value()
        self.params.differential_tension_kn = self.spin_dt.value()
        self.params.casing_yield_mpa = self.spin_casing_fy.value()

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.status == "PASS" else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color}; font-weight:bold;'>{self.report.status}</span> "
            f"(Governing: {self.report.governing_mode} | Util: {self.report.overall_utilization:.2f})<br>"
            f"* Radial Thrust: {self.report.radial_line_load_kn_per_m:.1f} kN/m | Concrete Bedding Bearing: {self.report.concrete_bearing_stress_mpa:.1f} MPa (Util: {self.report.concrete_bearing_utilization:.2f})<br>"
            f"* Differential Slip Cap: {self.report.friction_slip_capacity_kn:.1f} kN (Util: {self.report.differential_slip_utilization:.2f}) | Casing Flexure: {self.report.casing_bending_stress_mpa:.1f} MPa (Util: {self.report.casing_utilization:.2f})<br>"
            f"* Anchor Plate Stress: {self.report.bearing_plate_stress_mpa:.1f} MPa (Util: {self.report.bearing_plate_utilization:.2f}) | Transverse Tie-Rods: {self.report.tie_rod_stress_mpa:.1f} MPa (Util: {self.report.tie_rod_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.saddle_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
