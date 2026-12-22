"""
gui/dialogs/substation_gantry_dialog.py

Interactive Tekla-Themed Dialog for High-Voltage Electrical Substation Gantry Structures
(Tekla Structures Macro S43 / IEEE 605 / ASCE MOP 113 / NESC Parity).
Features live 2D CAD elevation preview canvas, electrical flashover clearance verification,
short-circuit electrodynamic forces, crossbeam box truss capacity, and A-frame buckling checks.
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

from core.substation_gantry_engine import (
    SubstationGantryParameters, SubstationGantryDesignReport, SubstationGantryEngine,
    VoltageClass, StructureType
)


class SubstationGantryPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the substation gantry A-frame towers, crossbeam, and insulators."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = SubstationGantryParameters()
        self.report: Optional[SubstationGantryDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: SubstationGantryParameters, report: SubstationGantryDesignReport):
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

        cx = w * 0.50
        base_y = h - 35.0
        avail_h = h - 75.0

        span_m = max(6.0, float(self.params.gantry_span_m))
        h_col_m = max(6.0, float(self.params.column_height_m))
        d_beam_m = max(0.8, float(self.params.crossbeam_depth_m))
        h_mast_m = max(1.0, float(self.params.peak_mast_height_m))
        tot_h_m = h_col_m + d_beam_m + h_mast_m

        scale_x = (w - 180.0) / span_m
        scale_y = avail_h / tot_h_m
        scale = min(scale_x, scale_y)

        draw_span = span_m * scale
        draw_h_col = h_col_m * scale
        draw_d_beam = d_beam_m * scale
        draw_h_mast = h_mast_m * scale

        xl = cx - draw_span / 2.0
        xr = cx + draw_span / 2.0
        y_beam_bot = base_y - draw_h_col
        y_beam_top = y_beam_bot - draw_d_beam
        y_mast_tip = y_beam_top - draw_h_mast

        # 1. Ground Baseline
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(20, int(base_y), int(w - 20), int(base_y))

        # 2. A-Frame Column Legs (Left & Right)
        spread_px = float(self.params.a_frame_base_spread_m) * scale * 0.8
        painter.setPen(QPen(QColor("#64748b"), 3))
        # Left A-frame legs
        painter.drawLine(int(xl - spread_px / 2.0), int(base_y), int(xl), int(y_beam_bot))
        painter.drawLine(int(xl + spread_px / 2.0), int(base_y), int(xl), int(y_beam_bot))
        # Right A-frame legs
        painter.drawLine(int(xr - spread_px / 2.0), int(base_y), int(xr), int(y_beam_bot))
        painter.drawLine(int(xr + spread_px / 2.0), int(base_y), int(xr), int(y_beam_bot))

        # Base plates
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.drawRect(QRectF(xl - spread_px / 2.0 - 8.0, base_y - 4.0, 16.0, 6.0))
        painter.drawRect(QRectF(xl + spread_px / 2.0 - 8.0, base_y - 4.0, 16.0, 6.0))
        painter.drawRect(QRectF(xr - spread_px / 2.0 - 8.0, base_y - 4.0, 16.0, 6.0))
        painter.drawRect(QRectF(xr + spread_px / 2.0 - 8.0, base_y - 4.0, 16.0, 6.0))

        # 3. Crossbeam Box Truss
        beam_rect = QRectF(xl, y_beam_top, draw_span, draw_d_beam)
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.drawRect(beam_rect)

        # Diagonal lacing pattern in crossbeam
        n_bays = max(4, int(span_m / 2.0))
        bay_w = draw_span / n_bays
        painter.setPen(QPen(QColor("#0284c7"), 1, Qt.PenStyle.DotLine))
        for b in range(n_bays):
            bx = xl + b * bay_w
            painter.drawLine(int(bx), int(y_beam_top), int(bx + bay_w), int(y_beam_bot))

        # 4. Lightning Shield Peak Masts (OHGW peaks)
        painter.setPen(QPen(QColor("#e67e22"), 2.5))
        painter.drawLine(int(xl), int(y_beam_top), int(xl), int(y_mast_tip))
        painter.drawLine(int(xr), int(y_beam_top), int(xr), int(y_mast_tip))

        # Shield wire indicators at tips
        painter.setBrush(QBrush(QColor("#e67e22")))
        painter.drawEllipse(QPointF(xl, y_mast_tip), 4.0, 4.0)
        painter.drawEllipse(QPointF(xr, y_mast_tip), 4.0, 4.0)

        # 5. Electrical Phase Strain Insulators (Hanging under crossbeam)
        n_phases = int(self.params.num_electrical_phases)
        spacing_ph_m = float(self.params.phase_spacing_m)
        draw_sp_ph = spacing_ph_m * scale
        x_phase_start = cx - (n_phases - 1) * draw_sp_ph / 2.0

        ins_len_px = float(self.params.insulator_string_length_m) * scale * 0.9

        for p in range(n_phases):
            xp = x_phase_start + p * draw_sp_ph
            # Insulator string (vertical/inclined discs)
            painter.setPen(QPen(QColor("#2ecc71"), 3))
            painter.drawLine(int(xp), int(y_beam_bot), int(xp), int(y_beam_bot + ins_len_px))

            # Conductor clamp clamp
            painter.setBrush(QBrush(QColor("#f1c40f")))
            painter.setPen(QPen(QColor("#f1c40f"), 1))
            painter.drawEllipse(QPointF(xp, y_beam_bot + ins_len_px), 5.0, 5.0)

            # Phase label
            painter.setPen(QPen(QColor("#e2e8f0"), 1))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(int(xp - 8), int(y_beam_bot + ins_len_px + 16), f"Ph {p+1}")

        # 6. Annotations
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 20, f"Voltage Class: {self.params.nominal_voltage_kv:.0f} kV (BIL: {self.params.basic_impulse_level_bil_kv:.0f} kV) | Span: {self.params.gantry_span_m:.1f}m | H = {self.params.column_height_m:.1f}m")
        painter.drawText(15, 38, f"Clearances: Ph-Ph = {self.params.phase_spacing_m:.2f}m >= {self.report.required_phase_to_phase_clearance_m:.2f}m | Ph-Grd = {self.params.insulator_string_length_m:.2f}m >= {self.report.required_phase_to_ground_clearance_m:.2f}m")
        painter.drawText(int(w - 230), 20, f"Beam Moment Util: {self.report.crossbeam_moment_ratio:.2f}")
        painter.drawText(int(w - 230), 38, f"Column Buckling Util: {self.report.column_buckling_ratio:.2f}")
        painter.drawText(int(w - 230), 56, f"Short-Circuit Force: {self.report.short_circuit_force_n_per_m:.1f} N/m")


class SubstationGantryDialog(QDialog):
    """Tekla-Themed Dialog for High-Voltage Substation Gantry Structures (Macro S43)."""

    substation_gantry_applied = Signal(dict)

    def __init__(self, params: Optional[SubstationGantryParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or SubstationGantryParameters()
        self.report: Optional[SubstationGantryDesignReport] = None

        self.setWindowTitle("High-Voltage Substation Gantry S43 - IEEE 605 / ASCE MOP 113")
        self.setMinimumSize(880, 680)
        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #1e222b;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e222b;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 7px 16px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #1e222b;
                color: #38bdf8;
                font-weight: bold;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 4px;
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
            }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 3px;
                color: #f8fafc;
                padding: 4px 6px;
            }
            QPushButton {
                background-color: #334155;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 14px;
                min-width: 75px;
            }
            QPushButton:hover {
                background-color: #475569;
            }
            QPushButton#primary_btn {
                background-color: #0284c7;
                border: 1px solid #0369a1;
            }
            QPushButton#primary_btn:hover {
                background-color: #0369a1;
            }
        """)

        main_layout = QVBoxLayout(self)

        self.preview_widget = SubstationGantryPreviewWidget()
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget()

        # Tab 1: Geometry & Clearances
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Gantry Mark:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Voltage Class:"), 0, 2)
        self.cb_volt = QComboBox()
        for v in VoltageClass:
            self.cb_volt.addItem(v.value, v)
        l_geom.addWidget(self.cb_volt, 0, 3)

        l_geom.addWidget(QLabel("Nominal Voltage (kV):"), 1, 0)
        self.sp_volt_kv = QDoubleSpinBox()
        self.sp_volt_kv.setRange(33.0, 1100.0)
        self.sp_volt_kv.setValue(self.params.nominal_voltage_kv)
        l_geom.addWidget(self.sp_volt_kv, 1, 1)

        l_geom.addWidget(QLabel("BIL Surge Withstand (kV):"), 1, 2)
        self.sp_bil = QDoubleSpinBox()
        self.sp_bil.setRange(200.0, 3000.0)
        self.sp_bil.setValue(self.params.basic_impulse_level_bil_kv)
        l_geom.addWidget(self.sp_bil, 1, 3)

        l_geom.addWidget(QLabel("Gantry Span (m):"), 2, 0)
        self.sp_span = QDoubleSpinBox()
        self.sp_span.setRange(6.0, 40.0)
        self.sp_span.setValue(self.params.gantry_span_m)
        l_geom.addWidget(self.sp_span, 2, 1)

        l_geom.addWidget(QLabel("Column Clear Height (m):"), 2, 2)
        self.sp_height = QDoubleSpinBox()
        self.sp_height.setRange(6.0, 35.0)
        self.sp_height.setValue(self.params.column_height_m)
        l_geom.addWidget(self.sp_height, 2, 3)

        l_geom.addWidget(QLabel("Phase Spacing (m):"), 3, 0)
        self.sp_ph_space = QDoubleSpinBox()
        self.sp_ph_space.setRange(2.0, 12.0)
        self.sp_ph_space.setValue(self.params.phase_spacing_m)
        l_geom.addWidget(self.sp_ph_space, 3, 1)

        l_geom.addWidget(QLabel("Insulator Length (m):"), 3, 2)
        self.sp_ins_len = QDoubleSpinBox()
        self.sp_ins_len.setRange(1.0, 8.0)
        self.sp_ins_len.setValue(self.params.insulator_string_length_m)
        l_geom.addWidget(self.sp_ins_len, 3, 3)

        tab_geom.setLayout(l_geom)
        self.tabs.addTab(tab_geom, "Geometry & Clearances")

        # Tab 2: Electrical & Environmental Loads
        tab_loads = QWidget()
        l_loads = QGridLayout(tab_loads)

        l_loads.addWidget(QLabel("Conductor Tension/Phase (kN):"), 0, 0)
        self.sp_cond_t = QDoubleSpinBox()
        self.sp_cond_t.setRange(5.0, 150.0)
        self.sp_cond_t.setValue(self.params.conductor_tension_per_phase_kn)
        l_loads.addWidget(self.sp_cond_t, 0, 1)

        l_loads.addWidget(QLabel("Shield Wire Tension (kN):"), 0, 2)
        self.sp_shield_t = QDoubleSpinBox()
        self.sp_shield_t.setRange(2.0, 80.0)
        self.sp_shield_t.setValue(self.params.shield_wire_tension_kn)
        l_loads.addWidget(self.sp_shield_t, 0, 3)

        l_loads.addWidget(QLabel("Short-Circuit Fault I_sc (kA):"), 1, 0)
        self.sp_isc = QDoubleSpinBox()
        self.sp_isc.setRange(10.0, 100.0)
        self.sp_isc.setValue(self.params.short_circuit_current_ka)
        l_loads.addWidget(self.sp_isc, 1, 1)

        l_loads.addWidget(QLabel("Radial Ice Thickness (mm):"), 1, 2)
        self.sp_ice = QDoubleSpinBox()
        self.sp_ice.setRange(0.0, 50.0)
        self.sp_ice.setValue(self.params.radial_ice_thickness_mm)
        l_loads.addWidget(self.sp_ice, 1, 3)

        l_loads.addWidget(QLabel("Design Wind Speed (m/s):"), 2, 0)
        self.sp_wind = QDoubleSpinBox()
        self.sp_wind.setRange(20.0, 60.0)
        self.sp_wind.setValue(self.params.basic_wind_speed_m_s)
        l_loads.addWidget(self.sp_wind, 2, 1)

        l_loads.addWidget(QLabel("Peak Mast Height (m):"), 2, 2)
        self.sp_mast = QDoubleSpinBox()
        self.sp_mast.setRange(1.0, 10.0)
        self.sp_mast.setValue(self.params.peak_mast_height_m)
        l_loads.addWidget(self.sp_mast, 2, 3)

        tab_loads.setLayout(l_loads)
        self.tabs.addTab(tab_loads, "Electrical & Environmental Demands")

        # Tab 3: Steel Sections & Base Bolts
        tab_sec = QWidget()
        l_sec = QGridLayout(tab_sec)

        l_sec.addWidget(QLabel("Column Tube Outer Dia (mm):"), 0, 0)
        self.sp_col_dia = QDoubleSpinBox()
        self.sp_col_dia.setRange(200.0, 1000.0)
        self.sp_col_dia.setValue(self.params.column_tube_dia_mm)
        l_sec.addWidget(self.sp_col_dia, 0, 1)

        l_sec.addWidget(QLabel("Column Tube Wall Thk (mm):"), 0, 2)
        self.sp_col_thk = QDoubleSpinBox()
        self.sp_col_thk.setRange(6.0, 50.0)
        self.sp_col_thk.setValue(self.params.column_tube_thk_mm)
        l_sec.addWidget(self.sp_col_thk, 0, 3)

        l_sec.addWidget(QLabel("Chord Angle Size (mm):"), 1, 0)
        self.sp_chord_sz = QDoubleSpinBox()
        self.sp_chord_sz.setRange(60.0, 250.0)
        self.sp_chord_sz.setValue(self.params.chord_angle_size_mm)
        l_sec.addWidget(self.sp_chord_sz, 1, 1)

        l_sec.addWidget(QLabel("Chord Angle Thk (mm):"), 1, 2)
        self.sp_chord_t = QDoubleSpinBox()
        self.sp_chord_t.setRange(5.0, 30.0)
        self.sp_chord_t.setValue(self.params.chord_angle_thk_mm)
        l_sec.addWidget(self.sp_chord_t, 1, 3)

        l_sec.addWidget(QLabel("Base Anchor Bolt Dia (mm):"), 2, 0)
        self.sp_bolt_dia = QDoubleSpinBox()
        self.sp_bolt_dia.setRange(20.0, 64.0)
        self.sp_bolt_dia.setValue(self.params.anchor_bolt_dia_mm)
        l_sec.addWidget(self.sp_bolt_dia, 2, 1)

        l_sec.addWidget(QLabel("Bolts Per Leg Base:"), 2, 2)
        self.sp_bolts_per_leg = QSpinBox()
        self.sp_bolts_per_leg.setRange(2, 16)
        self.sp_bolts_per_leg.setValue(self.params.num_anchor_bolts_per_leg)
        l_sec.addWidget(self.sp_bolts_per_leg, 2, 3)

        tab_sec.setLayout(l_sec)
        self.tabs.addTab(tab_sec, "Steel Profiles & Base Bolts")

        # Tab 4: Design Report
        tab_rep = QWidget()
        l_rep = QVBoxLayout(tab_rep)
        self.lbl_report_status = QLabel("STATUS: CALCULATING...")
        self.lbl_report_status.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px;")
        l_rep.addWidget(self.lbl_report_status)

        self.lbl_report_details = QLabel()
        self.lbl_report_details.setWordWrap(True)
        self.lbl_report_details.setStyleSheet("font-family: 'Consolas', monospace; font-size: 11px; background-color: #0f172a; padding: 8px; border-radius: 4px;")
        l_rep.addWidget(self.lbl_report_details)

        tab_rep.setLayout(l_rep)
        self.tabs.addTab(tab_rep, "IEEE 605 / ASCE Report")

        main_layout.addWidget(self.tabs)

        # Bottom Action Buttons
        btn_bar = QHBoxLayout()
        self.btn_recalc = QPushButton("Verify IEEE / ASCE")
        self.btn_recalc.clicked.connect(self._recalculate)
        btn_bar.addWidget(self.btn_recalc)

        btn_bar.addStretch()

        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_bar.addWidget(self.btn_close)

        main_layout.addLayout(btn_bar)

        # Live update hooks
        self.sp_span.valueChanged.connect(self._recalculate)
        self.sp_height.valueChanged.connect(self._recalculate)
        self.sp_ph_space.valueChanged.connect(self._recalculate)
        self.sp_ins_len.valueChanged.connect(self._recalculate)
        self.sp_cond_t.valueChanged.connect(self._recalculate)
        self.sp_isc.valueChanged.connect(self._recalculate)
        self.sp_col_dia.valueChanged.connect(self._recalculate)
        self.sp_col_thk.valueChanged.connect(self._recalculate)
        self.sp_chord_sz.valueChanged.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.voltage_class = self.cb_volt.currentData()
        self.params.nominal_voltage_kv = self.sp_volt_kv.value()
        self.params.basic_impulse_level_bil_kv = self.sp_bil.value()
        self.params.gantry_span_m = self.sp_span.value()
        self.params.column_height_m = self.sp_height.value()
        self.params.phase_spacing_m = self.sp_ph_space.value()
        self.params.insulator_string_length_m = self.sp_ins_len.value()
        self.params.conductor_tension_per_phase_kn = self.sp_cond_t.value()
        self.params.shield_wire_tension_kn = self.sp_shield_t.value()
        self.params.short_circuit_current_ka = self.sp_isc.value()
        self.params.radial_ice_thickness_mm = self.sp_ice.value()
        self.params.basic_wind_speed_m_s = self.sp_wind.value()
        self.params.peak_mast_height_m = self.sp_mast.value()
        self.params.column_tube_dia_mm = self.sp_col_dia.value()
        self.params.column_tube_thk_mm = self.sp_col_thk.value()
        self.params.chord_angle_size_mm = self.sp_chord_sz.value()
        self.params.chord_angle_thk_mm = self.sp_chord_t.value()
        self.params.anchor_bolt_dia_mm = self.sp_bolt_dia.value()
        self.params.num_anchor_bolts_per_leg = self.sp_bolts_per_leg.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = SubstationGantryEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"PHASE-TO-PHASE CLEARANCE:  {self.report.actual_phase_to_phase_clearance_m:.2f} m >= {self.report.required_phase_to_phase_clearance_m:.2f} m (Req)\n"
            f"PHASE-TO-GROUND CLEARANCE: {self.report.actual_phase_to_ground_clearance_m:.2f} m >= {self.report.required_phase_to_ground_clearance_m:.2f} m (Req)\n"
            f"CLEARANCE VERIFICATION:    {'PASS' if self.report.clearance_ok else 'FAIL'}\n"
            f"SHORT-CIRCUIT REPULSION:   {self.report.short_circuit_force_n_per_m:.1f} N/m\n"
            f"TOTAL LONGITUDINAL PULL:   {self.report.total_longitudinal_pull_kn:.1f} kN\n"
            f"CROSSBEAM MOMENT DEMAND:   {self.report.crossbeam_max_moment_knm:.1f} kNm / {self.report.crossbeam_moment_capacity_knm:.1f} kNm (Cap)\n"
            f"CROSSBEAM MOMENT RATIO:    {self.report.crossbeam_moment_ratio:.2f} <= 1.00 ({'PASS' if self.report.crossbeam_stress_ok else 'FAIL'})\n"
            f"COLUMN COMPRESSION N_Ed:   {self.report.column_axial_compression_kn:.1f} kN / {self.report.column_buckling_capacity_kn:.1f} kN (Cap)\n"
            f"COLUMN BUCKLING RATIO:     {self.report.column_buckling_ratio:.2f} <= 1.00 ({'PASS' if self.report.column_stability_ok else 'FAIL'})\n"
            f"ANCHOR BOLT TENSION:       {self.report.base_bolt_tension_kn:.1f} kN <= {self.report.base_bolt_capacity_kn:.1f} kN ({'PASS' if self.report.base_bolts_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.substation_gantry_applied.emit({
            "name": self.params.name,
            "voltage_kv": self.params.nominal_voltage_kv,
            "span_m": self.params.gantry_span_m,
            "column_height_m": self.params.column_height_m,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
