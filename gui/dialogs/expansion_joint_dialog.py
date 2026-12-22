"""
gui/dialogs/expansion_joint_dialog.py

Interactive Tekla-Themed Dialog for High-Temperature Flue Ductwork Expansion Joints & Baffles
(Tekla Structures Component 1088 / EJMA 10th Edition / ASCE Power Plant Ductwork Parity).
Features live 2D CAD cross-section preview canvas, EJMA bellows convolution stress analysis,
cyclic fatigue life estimation (Nc >= 5000 cycles), pressure thrust, and tie rod restraints.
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

from core.expansion_joint_engine import (
    ExpansionJointParameters, ExpansionJointDesignReport, ExpansionJointEngine,
    ExpansionJointShape, BellowsMaterialType
)


class ExpansionJointPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the expansion joint cross-section, bellows convolutions, and tie rods."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = ExpansionJointParameters()
        self.report: Optional[ExpansionJointDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: ExpansionJointParameters, report: ExpansionJointDesignReport):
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

        cx = w * 0.48
        cy = h * 0.52

        l_joint_m = max(0.40, float(self.params.face_to_face_length_mm) * 1e-3)
        h_duct_m = max(1.0, float(self.params.duct_height_mm) * 1e-3)

        scale_x = (w * 0.45) / l_joint_m
        scale_y = (h * 0.55) / h_duct_m
        scale = min(scale_x, scale_y)

        draw_l = l_joint_m * scale
        draw_h = h_duct_m * scale

        x_left = cx - draw_l / 2.0
        x_right = cx + draw_l / 2.0
        y_top = cy - draw_h / 2.0
        y_bot = cy + draw_h / 2.0

        # 1. Connecting Duct Shell Walls (Inlet & Outlet)
        painter.setPen(QPen(QColor("#64748b"), 3))
        # Inlet duct
        painter.drawLine(int(x_left - 45.0), int(y_top), int(x_left), int(y_top))
        painter.drawLine(int(x_left - 45.0), int(y_bot), int(x_left), int(y_bot))
        # Outlet duct
        painter.drawLine(int(x_right), int(y_top), int(x_right + 45.0), int(y_top))
        painter.drawLine(int(x_right), int(y_bot), int(x_right + 45.0), int(y_bot))

        # Companion Angle Flanges
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.5))
        # Left flange
        painter.drawRect(QRectF(x_left - 8.0, y_top - 20.0, 8.0, 20.0))
        painter.drawRect(QRectF(x_left - 8.0, y_bot, 8.0, 20.0))
        # Right flange
        painter.drawRect(QRectF(x_right, y_top - 20.0, 8.0, 20.0))
        painter.drawRect(QRectF(x_right, y_bot, 8.0, 20.0))

        # 2. Corrugated Bellows Convolutions (U-Profile Waves Top and Bottom)
        n_conv = max(2, int(self.params.num_convolutions))
        conv_depth_px = min(25.0, float(self.params.convolution_depth_mm) * 0.18)
        dx_conv = draw_l / n_conv

        painter.setPen(QPen(QColor("#f59e0b"), 2.5))
        for side in [-1, 1]:  # -1 for top, +1 for bottom
            y_base = y_top if side == -1 else y_bot
            y_peak = y_base + (side * conv_depth_px)

            b_path = QPainterPath()
            b_path.moveTo(x_left, y_base)
            for c in range(n_conv):
                x1 = x_left + c * dx_conv
                x_mid = x1 + dx_conv * 0.50
                x2 = x1 + dx_conv
                b_path.cubicTo(x1 + dx_conv * 0.25, y_peak, x_mid, y_peak, x_mid, y_peak)
                b_path.cubicTo(x_mid, y_peak, x2 - dx_conv * 0.25, y_peak, x2, y_base)
            painter.drawPath(b_path)

        # 3. Internal Flow Liner Guide Plate Baffle
        if self.params.has_internal_flow_liner:
            painter.setPen(QPen(QColor("#38bdf8"), 2))
            painter.drawLine(int(x_left), int(y_top + 6.0), int(x_right - 15.0), int(y_top + 6.0))
            painter.drawLine(int(x_left), int(y_bot - 6.0), int(x_right - 15.0), int(y_bot - 6.0))

            # Gas Flow Arrow inside duct
            painter.setPen(QPen(QColor("#0284c7"), 2))
            painter.drawLine(int(cx - 30.0), int(cy), int(cx + 30.0), int(cy))
            painter.drawLine(int(cx + 30.0), int(cy), int(cx + 18.0), int(cy - 8.0))
            painter.drawLine(int(cx + 30.0), int(cy), int(cx + 18.0), int(cy + 8.0))

        # 4. External Perimeter Tie Rods with Limit Stop Nuts
        if self.params.has_external_tie_rods:
            painter.setPen(QPen(QColor("#ef4444"), 2.5))
            y_tie_top = y_top - 28.0
            y_tie_bot = y_bot + 28.0
            painter.drawLine(int(x_left - 18.0), int(y_tie_top), int(x_right + 18.0), int(y_tie_top))
            painter.drawLine(int(x_left - 18.0), int(y_tie_bot), int(x_right + 18.0), int(y_tie_bot))

            # Stop nuts
            painter.setBrush(QBrush(QColor("#dc2626")))
            painter.setPen(QPen(QColor("#fca5a5"), 1))
            painter.drawRect(QRectF(x_left - 16.0, y_tie_top - 4.0, 6.0, 8.0))
            painter.drawRect(QRectF(x_right + 10.0, y_tie_top - 4.0, 6.0, 8.0))
            painter.drawRect(QRectF(x_left - 16.0, y_tie_bot - 4.0, 6.0, 8.0))
            painter.drawRect(QRectF(x_right + 10.0, y_tie_bot - 4.0, 6.0, 8.0))

        # 5. Status and Engineering Readouts
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_color = QColor("#22c55e") if self.report.is_overall_ok else QColor("#ef4444")
        painter.setPen(status_color)
        painter.drawText(15, 25, f"STATUS: {self.report.status_summary}")

        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 45, f"Duct: {self.params.duct_width_mm:.0f} x {self.params.duct_height_mm:.0f} mm ({self.params.bellows_material.name})")
        painter.drawText(15, 60, f"Design Temp: {self.params.operating_temp_deg_c:.0f} \u00b0C | Draft Press: {self.params.operating_pressure_kpa:.1f} kPa")
        painter.drawText(15, 75, f"Axial Rate K_ax: {self.report.total_axial_spring_rate_kn_per_mm:.3f} kN/mm | Thrust F_p: {self.report.internal_pressure_thrust_kn:.1f} kN")
        painter.drawText(15, 90, f"Stress Range S_t: {self.report.total_cyclic_stress_range_mpa:.1f} MPa (P_stress: {self.report.meridional_pressure_stress_mpa:.1f}, Defl: {self.report.meridional_deflection_stress_mpa:.1f})")
        painter.drawText(15, 105, f"Fatigue Cycle Life: {self.report.predicted_fatigue_cycles:,} cycles (EJMA Target >= 5,000: {'PASS' if self.report.fatigue_life_ok else 'FAIL'})")
        painter.drawText(15, 120, f"Tie Rod Tension: {self.report.tie_rod_tension_kn:.1f} kN / rod ({self.report.tie_rod_stress_mpa:.1f} MPa <= 210 MPa, {'PASS' if self.report.tie_rods_ok else 'FAIL'})")

        painter.end()


class ExpansionJointDialog(QDialog):
    """
    Tekla Structures 2022 Parity Dialog: High-Temperature Flue Ductwork Expansion Joints & Baffles
    (Component 1088 / EJMA 10th Edition / ASCE Power Plant Ductwork).
    """
    expansion_joint_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[ExpansionJointParameters] = None):
        super().__init__(parent)
        self.params = params or ExpansionJointParameters()
        self.report: Optional[ExpansionJointDesignReport] = None

        self.setWindowTitle("High-Temperature Flue Ductwork Expansion Joint & Baffles (Component 1088)")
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
        lbl_title = QLabel("HIGH-TEMPERATURE DUCTWORK EXPANSION JOINT (COMPONENT 1088)")
        lbl_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #f8fafc;")
        lbl_sub = QLabel("Tekla Structures Component Parity | EJMA 10th Ed. & ASCE Ductwork")
        lbl_sub.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        h_layout.addWidget(lbl_sub)
        main_layout.addWidget(header)

        # Live 2D Preview Widget
        self.preview_widget = ExpansionJointPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # Tabs for Parameter Input & Calculations
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        # --- Tab 1: Duct Geometry & Flanges ---
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Component Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Joint Shape:"), 0, 2)
        self.cb_shape = QComboBox()
        for s in ExpansionJointShape:
            self.cb_shape.addItem(s.value, s)
        l_geom.addWidget(self.cb_shape, 0, 3)

        l_geom.addWidget(QLabel("Clear Duct Width (mm):"), 1, 0)
        self.sp_width = QDoubleSpinBox()
        self.sp_width.setRange(500.0, 10000.0)
        self.sp_width.setValue(self.params.duct_width_mm)
        self.sp_width.setSingleStep(100.0)
        l_geom.addWidget(self.sp_width, 1, 1)

        l_geom.addWidget(QLabel("Clear Duct Height (mm):"), 1, 2)
        self.sp_height = QDoubleSpinBox()
        self.sp_height.setRange(500.0, 10000.0)
        self.sp_height.setValue(self.params.duct_height_mm)
        self.sp_height.setSingleStep(100.0)
        l_geom.addWidget(self.sp_height, 1, 3)

        l_geom.addWidget(QLabel("Face-to-Face Length (mm):"), 2, 0)
        self.sp_len = QDoubleSpinBox()
        self.sp_len.setRange(300.0, 2500.0)
        self.sp_len.setValue(self.params.face_to_face_length_mm)
        self.sp_len.setSingleStep(50.0)
        l_geom.addWidget(self.sp_len, 2, 1)

        l_geom.addWidget(QLabel("Companion Mating Flange:"), 2, 2)
        self.ed_flange = QLineEdit(self.params.companion_flange_profile)
        l_geom.addWidget(self.ed_flange, 2, 3)

        self.tabs.addTab(tab_geom, "Duct Geometry & Flanges")

        # --- Tab 2: Bellows Convolutions & Materials (EJMA) ---
        tab_bellows = QWidget()
        l_bel = QGridLayout(tab_bellows)

        l_bel.addWidget(QLabel("Bellows Alloy Material:"), 0, 0)
        self.cb_material = QComboBox()
        for mat in BellowsMaterialType:
            self.cb_material.addItem(mat.value, mat)
        l_bel.addWidget(self.cb_material, 0, 1)

        l_bel.addWidget(QLabel("Flue Gas Design Temp (\u00b0C):"), 0, 2)
        self.sp_temp = QDoubleSpinBox()
        self.sp_temp.setRange(50.0, 750.0)
        self.sp_temp.setValue(self.params.operating_temp_deg_c)
        self.sp_temp.setSingleStep(25.0)
        l_bel.addWidget(self.sp_temp, 0, 3)

        l_bel.addWidget(QLabel("Internal Draft Pressure (kPa):"), 1, 0)
        self.sp_press = QDoubleSpinBox()
        self.sp_press.setRange(0.5, 80.0)
        self.sp_press.setValue(self.params.operating_pressure_kpa)
        self.sp_press.setSingleStep(1.0)
        l_bel.addWidget(self.sp_press, 1, 1)

        l_bel.addWidget(QLabel("Number of Convolutions:"), 1, 2)
        self.sp_num_conv = QSpinBox()
        self.sp_num_conv.setRange(2, 10)
        self.sp_num_conv.setValue(self.params.num_convolutions)
        l_bel.addWidget(self.sp_num_conv, 1, 3)

        l_bel.addWidget(QLabel("Convolution Depth w (mm):"), 2, 0)
        self.sp_conv_w = QDoubleSpinBox()
        self.sp_conv_w.setRange(40.0, 250.0)
        self.sp_conv_w.setValue(self.params.convolution_depth_mm)
        l_bel.addWidget(self.sp_conv_w, 2, 1)

        l_bel.addWidget(QLabel("Number of Sheet Plies:"), 2, 2)
        self.sp_plies = QSpinBox()
        self.sp_plies.setRange(1, 4)
        self.sp_plies.setValue(self.params.num_plies)
        l_bel.addWidget(self.sp_plies, 2, 3)

        l_bel.addWidget(QLabel("Single Ply Thickness (mm):"), 3, 0)
        self.sp_ply_t = QDoubleSpinBox()
        self.sp_ply_t.setRange(0.5, 4.0)
        self.sp_ply_t.setValue(self.params.bellows_ply_thickness_mm)
        self.sp_ply_t.setSingleStep(0.25)
        l_bel.addWidget(self.sp_ply_t, 3, 1)

        self.tabs.addTab(tab_bellows, "Bellows Convolutions (EJMA)")

        # --- Tab 3: Thermal Movements & Tie Rods ---
        tab_therm = QWidget()
        l_thm = QGridLayout(tab_therm)

        l_thm.addWidget(QLabel("Axial Thermal Movement (mm):"), 0, 0)
        self.sp_axial_exp = QDoubleSpinBox()
        self.sp_axial_exp.setRange(5.0, 150.0)
        self.sp_axial_exp.setValue(self.params.axial_thermal_expansion_mm)
        self.sp_axial_exp.setSingleStep(5.0)
        l_thm.addWidget(self.sp_axial_exp, 0, 1)

        l_thm.addWidget(QLabel("Lateral Shear Offset (mm):"), 0, 2)
        self.sp_lat_exp = QDoubleSpinBox()
        self.sp_lat_exp.setRange(0.0, 60.0)
        self.sp_lat_exp.setValue(self.params.lateral_shear_offset_mm)
        self.sp_lat_exp.setSingleStep(2.0)
        l_thm.addWidget(self.sp_lat_exp, 0, 3)

        self.chk_flow_liner = QCheckBox("Internal Stainless Flow Guide Baffle")
        self.chk_flow_liner.setChecked(self.params.has_internal_flow_liner)
        l_thm.addWidget(self.chk_flow_liner, 1, 0)

        self.chk_bolster = QCheckBox("Ceramic Fiber Insulation Pillow Bolster")
        self.chk_bolster.setChecked(self.params.has_insulation_bolster)
        l_thm.addWidget(self.chk_bolster, 1, 2)

        self.chk_tie_rods = QCheckBox("External Limit Stops & Thrust Tie Rods")
        self.chk_tie_rods.setChecked(self.params.has_external_tie_rods)
        l_thm.addWidget(self.chk_tie_rods, 2, 0)

        l_thm.addWidget(QLabel("Number of Tie Rods:"), 2, 2)
        self.sp_num_rods = QSpinBox()
        self.sp_num_rods.setRange(2, 8)
        self.sp_num_rods.setValue(self.params.num_tie_rods)
        self.sp_num_rods.setSingleStep(2)
        l_thm.addWidget(self.sp_num_rods, 2, 3)

        l_thm.addWidget(QLabel("Tie Rod Diameter (mm):"), 3, 0)
        self.sp_rod_dia = QDoubleSpinBox()
        self.sp_rod_dia.setRange(20.0, 64.0)
        self.sp_rod_dia.setValue(self.params.tie_rod_dia_mm)
        l_thm.addWidget(self.sp_rod_dia, 3, 1)

        self.tabs.addTab(tab_therm, "Thermal Movements & Tie Rods")

        # --- Tab 4: EJMA 10th Ed. Report ---
        tab_rep = QWidget()
        l_rep = QVBoxLayout(tab_rep)
        self.lbl_report_status = QLabel("STATUS: CALCULATING...")
        self.lbl_report_status.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px;")
        l_rep.addWidget(self.lbl_report_status)

        self.lbl_report_details = QLabel()
        self.lbl_report_details.setStyleSheet("font-family: Consolas; font-size: 11px; background-color: #0f172a; color: #f1f5f9; padding: 8px; border-radius: 4px;")
        self.lbl_report_details.setWordWrap(True)
        l_rep.addWidget(self.lbl_report_details)
        l_rep.addStretch()

        self.tabs.addTab(tab_rep, "EJMA 10th Ed. Report")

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
        self.sp_width.valueChanged.connect(self._recalculate)
        self.sp_height.valueChanged.connect(self._recalculate)
        self.sp_len.valueChanged.connect(self._recalculate)
        self.cb_material.currentIndexChanged.connect(self._recalculate)
        self.sp_temp.valueChanged.connect(self._recalculate)
        self.sp_press.valueChanged.connect(self._recalculate)
        self.sp_num_conv.valueChanged.connect(self._recalculate)
        self.sp_conv_w.valueChanged.connect(self._recalculate)
        self.sp_plies.valueChanged.connect(self._recalculate)
        self.sp_ply_t.valueChanged.connect(self._recalculate)
        self.sp_axial_exp.valueChanged.connect(self._recalculate)
        self.sp_lat_exp.valueChanged.connect(self._recalculate)
        self.chk_flow_liner.toggled.connect(self._recalculate)
        self.chk_bolster.toggled.connect(self._recalculate)
        self.chk_tie_rods.toggled.connect(self._recalculate)
        self.sp_num_rods.valueChanged.connect(self._recalculate)
        self.sp_rod_dia.valueChanged.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.joint_shape = self.cb_shape.currentData()
        self.params.duct_width_mm = self.sp_width.value()
        self.params.duct_height_mm = self.sp_height.value()
        self.params.face_to_face_length_mm = self.sp_len.value()
        self.params.companion_flange_profile = self.ed_flange.text()
        self.params.bellows_material = self.cb_material.currentData()
        self.params.operating_temp_deg_c = self.sp_temp.value()
        self.params.operating_pressure_kpa = self.sp_press.value()
        self.params.num_convolutions = self.sp_num_conv.value()
        self.params.convolution_depth_mm = self.sp_conv_w.value()
        self.params.num_plies = self.sp_plies.value()
        self.params.bellows_ply_thickness_mm = self.sp_ply_t.value()
        self.params.axial_thermal_expansion_mm = self.sp_axial_exp.value()
        self.params.lateral_shear_offset_mm = self.sp_lat_exp.value()
        self.params.has_internal_flow_liner = self.chk_flow_liner.isChecked()
        self.params.has_insulation_bolster = self.chk_bolster.isChecked()
        self.params.has_external_tie_rods = self.chk_tie_rods.isChecked()
        self.params.num_tie_rods = self.sp_num_rods.value()
        self.params.tie_rod_dia_mm = self.sp_rod_dia.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = ExpansionJointEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"TOTAL ASSEMBLY WEIGHT:      {self.report.total_joint_weight_kg:.1f} kg (Bellows + Flanges + Liner + Bolster)\n"
            f"AXIAL SPRING RATE:          K_ax = {self.report.total_axial_spring_rate_kn_per_mm:.3f} kN/mm\n"
            f"LATERAL SHEAR SPRING RATE:  K_lat = {self.report.total_lateral_spring_rate_kn_per_mm:.3f} kN/mm\n"
            f"INTERNAL PRESSURE THRUST:   F_thrust = {self.report.internal_pressure_thrust_kn:.1f} kN (at {self.params.operating_pressure_kpa:.1f} kPa)\n"
            f"THERMAL EXPANSION LOAD:     F_thermal = {self.report.axial_thermal_reaction_force_kn:.1f} kN ({self.params.axial_thermal_expansion_mm:.1f} mm)\n"
            f"PRESSURE BENDING STRESS:    S_3 = {self.report.meridional_pressure_stress_mpa:.1f} MPa\n"
            f"DEFLECTION BENDING STRESS:  S_4 = {self.report.meridional_deflection_stress_mpa:.1f} MPa\n"
            f"TOTAL CYCLIC STRESS RANGE:  S_t = {self.report.total_cyclic_stress_range_mpa:.1f} MPa\n"
            f"PREDICTED FATIGUE CYCLES:   {self.report.predicted_fatigue_cycles:,} cycles (EJMA Target >= 5,000: {'PASS' if self.report.fatigue_life_ok else 'FAIL'})\n"
            f"TIE ROD TENSILE STRESS:     {self.report.tie_rod_stress_mpa:.1f} MPa <= 210 MPa (T = {self.report.tie_rod_tension_kn:.1f} kN/rod, {'PASS' if self.report.tie_rods_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.expansion_joint_applied.emit({
            "name": self.params.name,
            "duct_width_mm": self.params.duct_width_mm,
            "duct_height_mm": self.params.duct_height_mm,
            "num_convolutions": self.params.num_convolutions,
            "predicted_fatigue_cycles": self.report.predicted_fatigue_cycles if self.report else 0,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
