"""
gui/dialogs/blast_cladding_dialog.py

Interactive Tekla-Themed Dialog for Blast-Resistant Industrial Cladding & Rebound Support Girts
(Tekla Structures Macro S84 / ASCE 59-11 / PIP STC01015 / API RP 752 Parity).
Features live 2D CAD cross-section preview canvas, SDOF dynamic response verification,
corrugated blast sheet flexure, and slotted rebound clip capacity checks.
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

from core.blast_cladding_engine import (
    BlastCladdingParameters, BlastCladdingDesignReport, BlastCladdingEngine,
    BlastPanelType, BlastProtectionLevel
)


class BlastCladdingPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the blast cladding wall bay, girts, and blast pressure wave."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = BlastCladdingParameters()
        self.report: Optional[BlastCladdingDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: BlastCladdingParameters, report: BlastCladdingDesignReport):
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
        base_y = h - 40.0
        top_y = 50.0
        wall_h = base_y - top_y

        bay_w_m = max(2.0, float(self.params.bay_width_m))
        wall_h_m = max(3.0, float(self.params.wall_height_m))

        scale_x = (w - 220.0) / bay_w_m
        scale_y = wall_h / wall_h_m
        scale = min(scale_x, scale_y)

        draw_w = bay_w_m * scale
        draw_h = wall_h_m * scale

        x_left = cx - draw_w / 2.0
        x_right = cx + draw_w / 2.0
        y_bottom = base_y
        y_top = base_y - draw_h

        # 1. Structural Boundary Columns (Left & Right)
        col_w = 26.0
        painter.setBrush(QBrush(QColor(51, 65, 85, 200)))
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.drawRect(QRectF(x_left - col_w, y_top - 15.0, col_w, draw_h + 30.0))
        painter.drawRect(QRectF(x_right, y_top - 15.0, col_w, draw_h + 30.0))

        # 2. Corrugated Blast Cladding Sheeting (Face)
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.drawRect(QRectF(x_left, y_top, draw_w, draw_h))

        # Vertical ribs representation
        painter.setPen(QPen(QColor(56, 189, 248, 70), 1))
        rib_step = max(10.0, draw_w / 24.0)
        curr_x = x_left + rib_step
        while curr_x < x_right:
            painter.drawLine(int(curr_x), int(y_top), int(curr_x), int(y_bottom))
            curr_x += rib_step

        # 3. Horizontal Girt Beams
        girt_sp_m = max(0.8, float(self.params.girt_spacing_m))
        n_girts = int(wall_h_m / girt_sp_m)
        girt_h_px = 14.0

        for i in range(1, n_girts + 1):
            yg = y_bottom - (i * girt_sp_m * scale)
            if yg < y_top:
                break
            # Girt beam body
            painter.setBrush(QBrush(QColor(245, 158, 11, 200)))
            painter.setPen(QPen(QColor("#f59e0b"), 1.5))
            painter.drawRect(QRectF(x_left, yg - girt_h_px / 2.0, draw_w, girt_h_px))

            # Rebound slotted connection clips at column joints
            painter.setBrush(QBrush(QColor(239, 68, 68, 220)))
            painter.setPen(QPen(QColor("#ef4444"), 1))
            painter.drawRect(QRectF(x_left - 10.0, yg - girt_h_px / 2.0 - 4.0, 12.0, girt_h_px + 8.0))
            painter.drawRect(QRectF(x_right - 2.0, yg - girt_h_px / 2.0 - 4.0, 12.0, girt_h_px + 8.0))

        # 4. Blast Pressure Shockwave Front Arrows (Impinging from left/outside)
        painter.setPen(QPen(QColor("#ef4444"), 2.5))
        painter.setBrush(QBrush(QColor("#ef4444")))
        for y_arrow in [y_top + draw_h * 0.25, y_top + draw_h * 0.50, y_top + draw_h * 0.75]:
            p_start = QPointF(x_left - col_w - 75.0, y_arrow)
            p_end = QPointF(x_left - col_w - 15.0, y_arrow)
            painter.drawLine(p_start, p_end)
            # Arrow head
            head = QPainterPath()
            head.moveTo(p_end)
            head.lineTo(p_end.x() - 12.0, p_end.y() - 6.0)
            head.lineTo(p_end.x() - 12.0, p_end.y() + 6.0)
            head.closeSubpath()
            painter.drawPath(head)

        # 5. Annotations
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 20, f"Blast Threat: P_r = {self.params.peak_reflected_pressure_kpa:.1f} kPa (~{self.params.peak_reflected_pressure_kpa*0.145:.1f} psi) | t_d = {self.params.positive_phase_duration_ms:.0f} ms")
        painter.drawText(15, 38, f"Cladding SDOF: mu = {self.report.cladding_actual_ductility_ratio:.2f} <= {self.params.allowable_ductility_ratio:.1f} | theta = {self.report.cladding_support_rotation_deg:.2f}\u00b0 <= {self.params.allowable_support_rotation_deg:.1f}\u00b0")
        painter.drawText(int(x_right + 35), int(y_top + 25), f"Span W = {self.params.bay_width_m:.1f}m")
        painter.drawText(int(x_right + 35), int(y_top + 45), f"Girt Spacing = {self.params.girt_spacing_m:.2f}m")
        painter.drawText(int(x_right + 35), int(y_top + 65), f"Girt: {self.params.girt_profile}")
        painter.drawText(int(x_right + 35), int(y_top + 85), f"Rebound Pull = {self.report.rebound_tension_demand_kn:.1f} kN")


class BlastCladdingDialog(QDialog):
    """Tekla-Themed Dialog for Blast-Resistant Wall Cladding & Rebound Girts (Macro S84)."""

    blast_cladding_applied = Signal(dict)

    def __init__(self, params: Optional[BlastCladdingParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or BlastCladdingParameters()
        self.report: Optional[BlastCladdingDesignReport] = None

        self.setWindowTitle("Blast-Resistant Cladding & Rebound Support Girts S84 - ASCE 59-11")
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

        self.preview_widget = BlastCladdingPreviewWidget()
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget()

        # Tab 1: Structural Bay & Cladding
        tab_bay = QWidget()
        l_bay = QGridLayout(tab_bay)

        l_bay.addWidget(QLabel("Wall Mark:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_bay.addWidget(self.ed_name, 0, 1)

        l_bay.addWidget(QLabel("Cladding Panel Type:"), 0, 2)
        self.cb_panel_type = QComboBox()
        for pt in BlastPanelType:
            self.cb_panel_type.addItem(pt.value, pt)
        l_bay.addWidget(self.cb_panel_type, 0, 3)

        l_bay.addWidget(QLabel("Column Bay Width (m):"), 1, 0)
        self.sp_bay_w = QDoubleSpinBox()
        self.sp_bay_w.setRange(2.0, 15.0)
        self.sp_bay_w.setValue(self.params.bay_width_m)
        l_bay.addWidget(self.sp_bay_w, 1, 1)

        l_bay.addWidget(QLabel("Wall Total Height (m):"), 1, 2)
        self.sp_wall_h = QDoubleSpinBox()
        self.sp_wall_h.setRange(2.0, 25.0)
        self.sp_wall_h.setValue(self.params.wall_height_m)
        l_bay.addWidget(self.sp_wall_h, 1, 3)

        l_bay.addWidget(QLabel("Girt Vertical Spacing (m):"), 2, 0)
        self.sp_girt_sp = QDoubleSpinBox()
        self.sp_girt_sp.setRange(0.60, 3.50)
        self.sp_girt_sp.setSingleStep(0.10)
        self.sp_girt_sp.setValue(self.params.girt_spacing_m)
        l_bay.addWidget(self.sp_girt_sp, 2, 1)

        l_bay.addWidget(QLabel("Sheet Thickness (mm):"), 2, 2)
        self.sp_sheet_thk = QDoubleSpinBox()
        self.sp_sheet_thk.setRange(0.80, 6.00)
        self.sp_sheet_thk.setValue(self.params.sheet_thk_mm)
        l_bay.addWidget(self.sp_sheet_thk, 2, 3)

        l_bay.addWidget(QLabel("Corrugation Depth (mm):"), 3, 0)
        self.sp_rib_depth = QDoubleSpinBox()
        self.sp_rib_depth.setRange(25.0, 150.0)
        self.sp_rib_depth.setValue(self.params.corrugation_depth_mm)
        l_bay.addWidget(self.sp_rib_depth, 3, 1)

        l_bay.addWidget(QLabel("Steel Yield Fy (MPa):"), 3, 2)
        self.sp_fy_sheet = QDoubleSpinBox()
        self.sp_fy_sheet.setRange(200.0, 650.0)
        self.sp_fy_sheet.setValue(self.params.panel_yield_strength_mpa)
        l_bay.addWidget(self.sp_fy_sheet, 3, 3)

        tab_bay.setLayout(l_bay)
        self.tabs.addTab(tab_bay, "Structural Bay & Cladding")

        # Tab 2: Blast Threat & ASCE 59-11 Demand
        tab_threat = QWidget()
        l_threat = QGridLayout(tab_threat)

        l_threat.addWidget(QLabel("Peak Reflected Pressure P_r (kPa):"), 0, 0)
        self.sp_pr = QDoubleSpinBox()
        self.sp_pr.setRange(5.0, 500.0)
        self.sp_pr.setValue(self.params.peak_reflected_pressure_kpa)
        l_threat.addWidget(self.sp_pr, 0, 1)

        l_threat.addWidget(QLabel("Positive Phase Duration t_d (ms):"), 0, 2)
        self.sp_td = QDoubleSpinBox()
        self.sp_td.setRange(2.0, 150.0)
        self.sp_td.setValue(self.params.positive_phase_duration_ms)
        l_threat.addWidget(self.sp_td, 0, 3)

        l_threat.addWidget(QLabel("Rebound Suction Factor (0.3-0.5):"), 1, 0)
        self.sp_rebound = QDoubleSpinBox()
        self.sp_rebound.setRange(0.10, 0.80)
        self.sp_rebound.setSingleStep(0.05)
        self.sp_rebound.setValue(self.params.rebound_pressure_factor)
        l_threat.addWidget(self.sp_rebound, 1, 1)

        l_threat.addWidget(QLabel("Dynamic Increase Factor DIF:"), 1, 2)
        self.sp_dif = QDoubleSpinBox()
        self.sp_dif.setRange(1.0, 1.5)
        self.sp_dif.setValue(self.params.dynamic_increase_factor_dif)
        l_threat.addWidget(self.sp_dif, 1, 3)

        l_threat.addWidget(QLabel("Protection Level:"), 2, 0)
        self.cb_prot_level = QComboBox()
        for pl in BlastProtectionLevel:
            self.cb_prot_level.addItem(pl.value, pl)
        l_threat.addWidget(self.cb_prot_level, 2, 1)

        l_threat.addWidget(QLabel("Allowable Ductility Ratio mu:"), 2, 2)
        self.sp_mu_allow = QDoubleSpinBox()
        self.sp_mu_allow.setRange(1.0, 12.0)
        self.sp_mu_allow.setValue(self.params.allowable_ductility_ratio)
        l_threat.addWidget(self.sp_mu_allow, 2, 3)

        tab_threat.setLayout(l_threat)
        self.tabs.addTab(tab_threat, "Blast Threat & Criteria")

        # Tab 3: Girt Beams & Rebound Hardware
        tab_girt = QWidget()
        l_girt = QGridLayout(tab_girt)

        l_girt.addWidget(QLabel("Girt Section Profile:"), 0, 0)
        self.ed_girt_prof = QLineEdit(self.params.girt_profile)
        l_girt.addWidget(self.ed_girt_prof, 0, 1)

        l_girt.addWidget(QLabel("Girt Modulus Zx (cm3):"), 0, 2)
        self.sp_girt_zx = QDoubleSpinBox()
        self.sp_girt_zx.setRange(50.0, 3000.0)
        self.sp_girt_zx.setValue(self.params.girt_section_modulus_cm3)
        l_girt.addWidget(self.sp_girt_zx, 0, 3)

        l_girt.addWidget(QLabel("Girt Inertia Ix (cm4):"), 1, 0)
        self.sp_girt_ix = QDoubleSpinBox()
        self.sp_girt_ix.setRange(500.0, 50000.0)
        self.sp_girt_ix.setValue(self.params.girt_inertia_cm4)
        l_girt.addWidget(self.sp_girt_ix, 1, 1)

        l_girt.addWidget(QLabel("Girt Yield Fy (MPa):"), 1, 2)
        self.sp_girt_fy = QDoubleSpinBox()
        self.sp_girt_fy.setRange(200.0, 600.0)
        self.sp_girt_fy.setValue(self.params.girt_yield_strength_mpa)
        l_girt.addWidget(self.sp_girt_fy, 1, 3)

        l_girt.addWidget(QLabel("Rebound Bolt Diameter (mm):"), 2, 0)
        self.sp_bolt_dia = QDoubleSpinBox()
        self.sp_bolt_dia.setRange(12.0, 36.0)
        self.sp_bolt_dia.setValue(self.params.rebound_bolt_dia_mm)
        l_girt.addWidget(self.sp_bolt_dia, 2, 1)

        l_girt.addWidget(QLabel("Bolts Per Rebound Clip:"), 2, 2)
        self.sp_bolts_per_conn = QSpinBox()
        self.sp_bolts_per_conn.setRange(2, 12)
        self.sp_bolts_per_conn.setValue(self.params.num_bolts_per_connection)
        l_girt.addWidget(self.sp_bolts_per_conn, 2, 3)

        tab_girt.setLayout(l_girt)
        self.tabs.addTab(tab_girt, "Girt Beams & Rebound")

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
        self.tabs.addTab(tab_rep, "ASCE 59-11 Report")

        main_layout.addWidget(self.tabs)

        # Bottom Action Buttons
        btn_bar = QHBoxLayout()
        self.btn_recalc = QPushButton("Verify ASCE 59-11")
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
        self.sp_bay_w.valueChanged.connect(self._recalculate)
        self.sp_wall_h.valueChanged.connect(self._recalculate)
        self.sp_girt_sp.valueChanged.connect(self._recalculate)
        self.sp_sheet_thk.valueChanged.connect(self._recalculate)
        self.sp_pr.valueChanged.connect(self._recalculate)
        self.sp_td.valueChanged.connect(self._recalculate)
        self.sp_girt_zx.valueChanged.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.panel_type = self.cb_panel_type.currentData()
        self.params.bay_width_m = self.sp_bay_w.value()
        self.params.wall_height_m = self.sp_wall_h.value()
        self.params.girt_spacing_m = self.sp_girt_sp.value()
        self.params.sheet_thk_mm = self.sp_sheet_thk.value()
        self.params.corrugation_depth_mm = self.sp_rib_depth.value()
        self.params.panel_yield_strength_mpa = self.sp_fy_sheet.value()
        self.params.peak_reflected_pressure_kpa = self.sp_pr.value()
        self.params.positive_phase_duration_ms = self.sp_td.value()
        self.params.rebound_pressure_factor = self.sp_rebound.value()
        self.params.dynamic_increase_factor_dif = self.sp_dif.value()
        self.params.protection_level = self.cb_prot_level.currentData()
        self.params.allowable_ductility_ratio = self.sp_mu_allow.value()
        self.params.girt_profile = self.ed_girt_prof.text()
        self.params.girt_section_modulus_cm3 = self.sp_girt_zx.value()
        self.params.girt_inertia_cm4 = self.sp_girt_ix.value()
        self.params.girt_yield_strength_mpa = self.sp_girt_fy.value()
        self.params.rebound_bolt_dia_mm = self.sp_bolt_dia.value()
        self.params.num_bolts_per_connection = self.sp_bolts_per_conn.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = BlastCladdingEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"BLAST REGIME:               {self.report.dynamic_regime_classification}\n"
            f"REFLECTED IMPULSE (i_r):     {self.report.reflected_impulse_kpa_ms:.1f} kPa-ms\n"
            f"DYNAMIC DESIGN YIELD (F_dy): {self.report.dynamic_design_yield_stress_mpa:.1f} MPa\n"
            f"CLADDING NATURAL PERIOD (Tn):{self.report.cladding_natural_period_ms:.2f} ms\n"
            f"CLADDING DEFLECTION (x_max): {self.report.cladding_max_dynamic_deflection_mm:.1f} mm\n"
            f"CLADDING DUCTILITY RATIO:    {self.report.cladding_actual_ductility_ratio:.2f} <= {self.params.allowable_ductility_ratio:.1f} ({'PASS' if self.report.cladding_ductility_ok else 'FAIL'})\n"
            f"CLADDING SUPPORT ROTATION:   {self.report.cladding_support_rotation_deg:.2f}\u00b0 <= {self.params.allowable_support_rotation_deg:.1f}\u00b0 ({'PASS' if self.report.cladding_rotation_ok else 'FAIL'})\n"
            f"GIRT DYNAMIC DEFLECTION:     {self.report.girt_actual_midspan_deflection_mm:.1f} mm (mu={self.report.girt_ductility_ratio:.2f}, theta={self.report.girt_support_rotation_deg:.2f}\u00b0)\n"
            f"GIRT STRESS CHECK:           {'PASS' if self.report.girt_response_ok else 'FAIL'}\n"
            f"REBOUND PULL DEMAND:         {self.report.rebound_tension_demand_kn:.1f} kN / {self.report.connection_shear_capacity_kn:.1f} kN (Cap)\n"
            f"REBOUND CONNECTION CHECK:    {'PASS' if self.report.connection_rebound_ok else 'FAIL'}\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.blast_cladding_applied.emit({
            "name": self.params.name,
            "panel_type": self.params.panel_type.value,
            "bay_width": self.params.bay_width_m,
            "girt_spacing": self.params.girt_spacing_m,
            "peak_pressure_kpa": self.params.peak_reflected_pressure_kpa,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
