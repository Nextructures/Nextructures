"""
gui/dialogs/flue_gas_stack_dialog.py

Interactive Tekla-Themed Dialog for Industrial Flue Gas Stacks & Aerodynamic Helical Strakes
(Tekla Structures Macro S94 / ASME STS-1 / CICIND / EN 13084 Parity).
Features live 2D CAD elevation preview canvas, Scruton number and vortex shedding verification,
meridional shell buckling resistance per EN 1993-1-6, and anchor chair bolt tension analysis.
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

from core.flue_gas_stack_engine import (
    FlueGasStackParameters, FlueGasStackDesignReport, FlueGasStackEngine,
    StackBaseType, StrakeConfiguration
)


class FlueGasStackPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the industrial flue gas stack elevation, flared skirt, and helical strakes."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = FlueGasStackParameters()
        self.report: Optional[FlueGasStackDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: FlueGasStackParameters, report: FlueGasStackDesignReport):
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

        cx = w * 0.45
        base_y = h - 35.0
        avail_h = h - 70.0

        h_tot_m = max(15.0, float(self.params.stack_total_height_m))
        d_top_m = max(1.0, float(self.params.stack_outer_dia_mm) * 1e-3)
        h_skirt_m = float(self.params.conical_base_height_m) if self.params.base_type == StackBaseType.CONICAL_FLARED_SKIRT else 0.0
        d_base_m = float(self.params.base_outer_dia_mm) * 1e-3 if self.params.base_type == StackBaseType.CONICAL_FLARED_SKIRT else d_top_m

        scale_y = avail_h / h_tot_m
        scale_x = scale_y * 1.8  # Slight horizontal exaggeration for clear visibility
        scale_x = min(scale_x, 35.0)

        draw_h_tot = h_tot_m * scale_y
        draw_h_skirt = h_skirt_m * scale_y
        draw_w_top = d_top_m * scale_x
        draw_w_base = d_base_m * scale_x

        y_top = base_y - draw_h_tot
        y_skirt_top = base_y - draw_h_skirt

        # 1. Foundation Slab Baseline
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(20, int(base_y), int(w - 20), int(base_y))

        # Base Ring Flange
        flange_w = draw_w_base * 1.25
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawRect(QRectF(cx - flange_w / 2.0, base_y - 6.0, flange_w, 6.0))

        # Anchor Chair Boxes
        if self.params.has_anchor_chairs:
            painter.setBrush(QBrush(QColor("#991b1b")))
            painter.setPen(QPen(QColor("#ef4444"), 1))
            painter.drawRect(QRectF(cx - flange_w / 2.0, base_y - 18.0, 10.0, 12.0))
            painter.drawRect(QRectF(cx + flange_w / 2.0 - 10.0, base_y - 18.0, 10.0, 12.0))

        # 2. Flared Conical Skirt (if enabled)
        shell_path = QPainterPath()
        if h_skirt_m > 0.0:
            shell_path.moveTo(cx - draw_w_base / 2.0, base_y - 6.0)
            shell_path.lineTo(cx - draw_w_top / 2.0, y_skirt_top)
            shell_path.lineTo(cx - draw_w_top / 2.0, y_top)
            shell_path.lineTo(cx + draw_w_top / 2.0, y_top)
            shell_path.lineTo(cx + draw_w_top / 2.0, y_skirt_top)
            shell_path.lineTo(cx + draw_w_base / 2.0, base_y - 6.0)
        else:
            shell_path.moveTo(cx - draw_w_top / 2.0, base_y - 6.0)
            shell_path.lineTo(cx - draw_w_top / 2.0, y_top)
            shell_path.lineTo(cx + draw_w_top / 2.0, y_top)
            shell_path.lineTo(cx + draw_w_top / 2.0, base_y - 6.0)
        shell_path.closeSubpath()

        painter.setBrush(QBrush(QColor(71, 85, 105, 160)))
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.drawPath(shell_path)

        # 3. Circumferential Stiffener Rings
        n_rings = max(1, int(self.params.num_stiffener_rings))
        ring_spacing_px = (base_y - 6.0 - y_top) / (n_rings + 1)
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        for r in range(n_rings):
            ry = y_top + (r + 1) * ring_spacing_px
            # Calculate width at ry
            if ry >= y_skirt_top and h_skirt_m > 0.0:
                frac = (ry - y_skirt_top) / max(1.0, draw_h_skirt)
                rw = draw_w_top + frac * (draw_w_base - draw_w_top)
            else:
                rw = draw_w_top
            painter.drawLine(int(cx - rw / 2.0 - 4.0), int(ry), int(cx + rw / 2.0 + 4.0), int(ry))

        # 4. 3-Start Helical Aerodynamic Strakes (Top 1/3)
        if self.params.strake_config != StrakeConfiguration.NO_STRAKES_TUNED_MASS_DAMPER:
            h_straked_px = draw_h_tot / 3.0 if self.params.strake_config == StrakeConfiguration.THREE_START_HELIX_TOP_THIRD else draw_h_tot / 2.0
            y_strake_start = y_top + h_straked_px

            strake_w = draw_w_top * 0.12
            painter.setPen(QPen(QColor("#f59e0b"), 2))

            # Render 3 winding helical strands as sinusoids
            n_turns = 2
            n_pts = 40
            for start_idx in range(3):
                phase = start_idx * (2.0 * math.pi / 3.0)
                sp_path = QPainterPath()
                first = True
                for p in range(n_pts + 1):
                    frac = p / n_pts
                    py = y_top + frac * h_straked_px
                    theta = frac * n_turns * 2.0 * math.pi + phase
                    px = cx + (draw_w_top / 2.0 + strake_w) * math.cos(theta)
                    if first:
                        sp_path.moveTo(px, py)
                        first = False
                    else:
                        sp_path.lineTo(px, py)
                painter.drawPath(sp_path)

        # 5. Centerline Axis
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx), int(y_top - 15.0), int(cx), int(base_y + 10.0))

        # 6. Status and Engineering Readouts
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_color = QColor("#22c55e") if self.report.is_overall_ok else QColor("#ef4444")
        painter.setPen(status_color)
        painter.drawText(15, 25, f"STATUS: {self.report.status_summary}")

        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 45, f"Stack Height: {self.params.stack_total_height_m:.1f} m | Mass: {self.report.total_stack_mass_tonnes:.1f} t")
        painter.drawText(15, 60, f"Natural Freq f_1: {self.report.first_mode_natural_freq_hz:.2f} Hz | V_crit: {self.report.critical_vortex_wind_speed_m_s:.1f} m/s")
        painter.drawText(15, 75, f"Scruton Number Sc: {self.report.scruton_number:.1f} ({'STRAKES MITIGATED' if self.report.vortex_shedding_mitigated else 'RESONANCE RISK'})")
        painter.drawText(15, 90, f"Design Moment: {self.report.design_overturning_moment_knm:.0f} kNm (Along: {self.report.along_wind_base_moment_knm:.0f}, Cross: {self.report.cross_wind_vortex_moment_knm:.0f})")
        painter.drawText(15, 105, f"Shell Buckling: {self.report.max_meridional_stress_mpa:.1f} / {self.report.allowable_buckling_stress_mpa:.1f} MPa ({'PASS' if self.report.shell_buckling_ok else 'FAIL'})")
        painter.drawText(15, 120, f"Anchor Bolt Tension: {self.report.max_anchor_bolt_tension_kn:.1f} / {self.report.anchor_bolt_tensile_capacity_kn:.1f} kN")

        painter.end()


class FlueGasStackDialog(QDialog):
    """
    Tekla Structures 2022 Parity Dialog: Industrial Flue Gas Stack & Aerodynamic Helical Strakes
    (Macro S94 / ASME STS-1 / CICIND / EN 13084).
    """
    flue_gas_stack_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[FlueGasStackParameters] = None):
        super().__init__(parent)
        self.params = params or FlueGasStackParameters()
        self.report: Optional[FlueGasStackDesignReport] = None

        self.setWindowTitle("Industrial Flue Gas Stack & Aerodynamic Helical Strakes (Macro S94)")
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
        lbl_title = QLabel("SELF-SUPPORTING INDUSTRIAL FLUE GAS STACK (MACRO S94)")
        lbl_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #f8fafc;")
        lbl_sub = QLabel("Tekla Structures Macro Parity | ASME STS-1 & CICIND")
        lbl_sub.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        h_layout.addWidget(lbl_sub)
        main_layout.addWidget(header)

        # Live 2D Preview Widget
        self.preview_widget = FlueGasStackPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # Tabs for Parameter Input & Calculations
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        # --- Tab 1: Stack Geometry & Flared Skirt ---
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Component Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Total Height (m):"), 0, 2)
        self.sp_height = QDoubleSpinBox()
        self.sp_height.setRange(15.0, 200.0)
        self.sp_height.setValue(self.params.stack_total_height_m)
        self.sp_height.setSingleStep(5.0)
        l_geom.addWidget(self.sp_height, 0, 3)

        l_geom.addWidget(QLabel("Shell Outer Diameter (mm):"), 1, 0)
        self.sp_dia = QDoubleSpinBox()
        self.sp_dia.setRange(1000.0, 10000.0)
        self.sp_dia.setValue(self.params.stack_outer_dia_mm)
        self.sp_dia.setSingleStep(200.0)
        l_geom.addWidget(self.sp_dia, 1, 1)

        l_geom.addWidget(QLabel("Base Transition Type:"), 1, 2)
        self.cb_base_type = QComboBox()
        for bt in StackBaseType:
            self.cb_base_type.addItem(bt.value, bt)
        l_geom.addWidget(self.cb_base_type, 1, 3)

        l_geom.addWidget(QLabel("Flared Skirt Height (m):"), 2, 0)
        self.sp_skirt_h = QDoubleSpinBox()
        self.sp_skirt_h.setRange(0.0, 40.0)
        self.sp_skirt_h.setValue(self.params.conical_base_height_m)
        self.sp_skirt_h.setSingleStep(2.0)
        l_geom.addWidget(self.sp_skirt_h, 2, 1)

        l_geom.addWidget(QLabel("Base Outer Diameter (mm):"), 2, 2)
        self.sp_base_dia = QDoubleSpinBox()
        self.sp_base_dia.setRange(1500.0, 14000.0)
        self.sp_base_dia.setValue(self.params.base_outer_dia_mm)
        self.sp_base_dia.setSingleStep(200.0)
        l_geom.addWidget(self.sp_base_dia, 2, 3)

        l_geom.addWidget(QLabel("Shell Wall Thickness (mm):"), 3, 0)
        self.sp_thk = QDoubleSpinBox()
        self.sp_thk.setRange(6.0, 40.0)
        self.sp_thk.setValue(self.params.shell_plate_thk_mm)
        l_geom.addWidget(self.sp_thk, 3, 1)

        l_geom.addWidget(QLabel("Corrosion Allowance (mm):"), 3, 2)
        self.sp_corrosion = QDoubleSpinBox()
        self.sp_corrosion.setRange(0.0, 8.0)
        self.sp_corrosion.setValue(self.params.corrosion_allowance_mm)
        l_geom.addWidget(self.sp_corrosion, 3, 3)

        self.tabs.addTab(tab_geom, "Stack Geometry & Skirt")

        # --- Tab 2: Aerodynamic Strakes & Thermal ---
        tab_strakes = QWidget()
        l_str = QGridLayout(tab_strakes)

        l_str.addWidget(QLabel("Helical Strakes Configuration:"), 0, 0)
        self.cb_strake_config = QComboBox()
        for sc in StrakeConfiguration:
            self.cb_strake_config.addItem(sc.value, sc)
        l_str.addWidget(self.cb_strake_config, 0, 1)

        l_str.addWidget(QLabel("Strake Pitch Ratio (P/D):"), 0, 2)
        self.sp_pitch_r = QDoubleSpinBox()
        self.sp_pitch_r.setRange(3.0, 8.0)
        self.sp_pitch_r.setValue(self.params.strake_pitch_ratio)
        self.sp_pitch_r.setSingleStep(0.5)
        l_str.addWidget(self.sp_pitch_r, 0, 3)

        l_str.addWidget(QLabel("Strake Height Ratio (h/D):"), 1, 0)
        self.sp_height_r = QDoubleSpinBox()
        self.sp_height_r.setRange(0.06, 0.16)
        self.sp_height_r.setValue(self.params.strake_height_ratio)
        self.sp_height_r.setSingleStep(0.01)
        l_str.addWidget(self.sp_height_r, 1, 1)

        l_str.addWidget(QLabel("Strake Plate Thk (mm):"), 1, 2)
        self.sp_strake_t = QDoubleSpinBox()
        self.sp_strake_t.setRange(5.0, 20.0)
        self.sp_strake_t.setValue(self.params.strake_thk_mm)
        l_str.addWidget(self.sp_strake_t, 1, 3)

        l_str.addWidget(QLabel("Flue Gas Operating Temp (\u00b0C):"), 2, 0)
        self.sp_temp = QDoubleSpinBox()
        self.sp_temp.setRange(40.0, 450.0)
        self.sp_temp.setValue(self.params.flue_gas_temp_deg_c)
        l_str.addWidget(self.sp_temp, 2, 1)

        l_str.addWidget(QLabel("Circumferential Rings Count:"), 2, 2)
        self.sp_num_rings = QSpinBox()
        self.sp_num_rings.setRange(1, 16)
        self.sp_num_rings.setValue(self.params.num_stiffener_rings)
        l_str.addWidget(self.sp_num_rings, 2, 3)

        self.tabs.addTab(tab_strakes, "Aerodynamic Strakes & Thermal")

        # --- Tab 3: Wind & Anchor Chairs (ASME STS-1) ---
        tab_wind = QWidget()
        l_wnd = QGridLayout(tab_wind)

        l_wnd.addWidget(QLabel("Basic Wind Speed V_b (m/s):"), 0, 0)
        self.sp_wind = QDoubleSpinBox()
        self.sp_wind.setRange(20.0, 65.0)
        self.sp_wind.setValue(self.params.basic_wind_speed_m_s)
        self.sp_wind.setSingleStep(2.0)
        l_wnd.addWidget(self.sp_wind, 0, 1)

        l_wnd.addWidget(QLabel("Structural Damping Log-Dec:"), 0, 2)
        self.sp_damp = QDoubleSpinBox()
        self.sp_damp.setRange(0.01, 0.10)
        self.sp_damp.setValue(self.params.structural_damping_log_dec)
        self.sp_damp.setSingleStep(0.005)
        l_wnd.addWidget(self.sp_damp, 0, 3)

        l_wnd.addWidget(QLabel("Base Ring Flange Thk (mm):"), 1, 0)
        self.sp_flange_t = QDoubleSpinBox()
        self.sp_flange_t.setRange(25.0, 120.0)
        self.sp_flange_t.setValue(self.params.base_flange_thk_mm)
        l_wnd.addWidget(self.sp_flange_t, 1, 1)

        l_wnd.addWidget(QLabel("Anchor Bolt Count:"), 1, 2)
        self.sp_num_bolts = QSpinBox()
        self.sp_num_bolts.setRange(12, 64)
        self.sp_num_bolts.setValue(self.params.num_anchor_bolts)
        self.sp_num_bolts.setSingleStep(4)
        l_wnd.addWidget(self.sp_num_bolts, 1, 3)

        l_wnd.addWidget(QLabel("Anchor Bolt Diameter (mm):"), 2, 0)
        self.sp_bolt_dia = QDoubleSpinBox()
        self.sp_bolt_dia.setRange(30.0, 90.0)
        self.sp_bolt_dia.setValue(self.params.anchor_bolt_dia_mm)
        l_wnd.addWidget(self.sp_bolt_dia, 2, 1)

        self.chk_chairs = QCheckBox("Stiffened Anchor Chair Boxes")
        self.chk_chairs.setChecked(self.params.has_anchor_chairs)
        l_wnd.addWidget(self.chk_chairs, 2, 2)

        self.tabs.addTab(tab_wind, "Wind & Base Anchors")

        # --- Tab 4: ASME STS-1 & CICIND Report ---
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

        self.tabs.addTab(tab_rep, "ASME STS-1 Report")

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
        self.sp_height.valueChanged.connect(self._recalculate)
        self.sp_dia.valueChanged.connect(self._recalculate)
        self.cb_base_type.currentIndexChanged.connect(self._recalculate)
        self.sp_skirt_h.valueChanged.connect(self._recalculate)
        self.sp_base_dia.valueChanged.connect(self._recalculate)
        self.sp_thk.valueChanged.connect(self._recalculate)
        self.sp_corrosion.valueChanged.connect(self._recalculate)
        self.cb_strake_config.currentIndexChanged.connect(self._recalculate)
        self.sp_pitch_r.valueChanged.connect(self._recalculate)
        self.sp_height_r.valueChanged.connect(self._recalculate)
        self.sp_strake_t.valueChanged.connect(self._recalculate)
        self.sp_num_rings.valueChanged.connect(self._recalculate)
        self.sp_wind.valueChanged.connect(self._recalculate)
        self.sp_damp.valueChanged.connect(self._recalculate)
        self.sp_flange_t.valueChanged.connect(self._recalculate)
        self.sp_num_bolts.valueChanged.connect(self._recalculate)
        self.sp_bolt_dia.valueChanged.connect(self._recalculate)
        self.chk_chairs.toggled.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.stack_total_height_m = self.sp_height.value()
        self.params.stack_outer_dia_mm = self.sp_dia.value()
        self.params.base_type = self.cb_base_type.currentData()
        self.params.conical_base_height_m = self.sp_skirt_h.value()
        self.params.base_outer_dia_mm = self.sp_base_dia.value()
        self.params.shell_plate_thk_mm = self.sp_thk.value()
        self.params.corrosion_allowance_mm = self.sp_corrosion.value()
        self.params.strake_config = self.cb_strake_config.currentData()
        self.params.strake_pitch_ratio = self.sp_pitch_r.value()
        self.params.strake_height_ratio = self.sp_height_r.value()
        self.params.strake_thk_mm = self.sp_strake_t.value()
        self.params.flue_gas_temp_deg_c = self.sp_temp.value()
        self.params.num_stiffener_rings = self.sp_num_rings.value()
        self.params.basic_wind_speed_m_s = self.sp_wind.value()
        self.params.structural_damping_log_dec = self.sp_damp.value()
        self.params.base_flange_thk_mm = self.sp_flange_t.value()
        self.params.num_anchor_bolts = self.sp_num_bolts.value()
        self.params.anchor_bolt_dia_mm = self.sp_bolt_dia.value()
        self.params.has_anchor_chairs = self.chk_chairs.isChecked()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = FlueGasStackEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"TOTAL STACK WEIGHT:         {self.report.total_stack_mass_tonnes:.1f} tonnes\n"
            f"FIRST NATURAL FREQUENCY:    f_1 = {self.report.first_mode_natural_freq_hz:.2f} Hz\n"
            f"CRITICAL VORTEX WIND SPEED: V_crit = {self.report.critical_vortex_wind_speed_m_s:.1f} m/s (Design wind: {self.params.basic_wind_speed_m_s:.1f} m/s)\n"
            f"SCRUTON DAMPING NUMBER:     Sc = {self.report.scruton_number:.1f} ({'VORTEX MITIGATED' if self.report.vortex_shedding_mitigated else 'RESONANCE RISK'})\n"
            f"ALONG-WIND BASE MOMENT:     {self.report.along_wind_base_moment_knm:.1f} kNm\n"
            f"CROSS-WIND VORTEX MOMENT:   {self.report.cross_wind_vortex_moment_knm:.1f} kNm (Mitigated by 3-start strakes)\n"
            f"RESULTANT DESIGN MOMENT:    M_Ed = {self.report.design_overturning_moment_knm:.1f} kNm\n"
            f"SHELL MERIDIONAL STRESS:    {self.report.max_meridional_stress_mpa:.1f} MPa <= {self.report.allowable_buckling_stress_mpa:.1f} MPa (Buckling: {'PASS' if self.report.shell_buckling_ok else 'FAIL'})\n"
            f"ANCHOR BOLT TENSION:        {self.report.max_anchor_bolt_tension_kn:.1f} kN <= {self.report.anchor_bolt_tensile_capacity_kn:.1f} kN ({self.params.num_anchor_bolts}x M{self.params.anchor_bolt_dia_mm:.0f}: {'PASS' if self.report.anchor_bolts_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.flue_gas_stack_applied.emit({
            "name": self.params.name,
            "height_m": self.params.stack_total_height_m,
            "outer_dia_mm": self.params.stack_outer_dia_mm,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
