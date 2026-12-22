"""
gui/dialogs/wind_tower_dialog.py

Interactive Tekla-Themed Dialog for Wind Turbine Tubular & Conical Shell Tower Segments
and Internal Bolted Forged Ring Flanges (Tekla Structures Macro S93 / Component 1093 Parity).
Compliant with IEC 61400-6, EN 1993-1-6, and Petersen / Seidel Flange Prying Method.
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

from core.wind_tower_engine import (
    WindTowerParameters, WindTowerDesignReport, WindTowerEngine,
    FlangeType
)


class WindTowerPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the wind tower segment shell and forged ring flange cross-section."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = WindTowerParameters()
        self.report: Optional[WindTowerDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: WindTowerParameters, report: WindTowerDesignReport):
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

        # Split canvas: Left half = Tower Shell Elevation, Right half = Ring Flange Detail
        mid_x = w * 0.42

        # 1. Left View: Conical Tower Elevation
        elev_cx = mid_x / 2.0
        elev_base_y = h - 35.0
        elev_top_y = 45.0
        elev_h = elev_base_y - elev_top_y

        d_bot = max(1.0, float(self.params.bottom_outer_dia_mm))
        d_top = max(1.0, float(self.params.top_outer_dia_mm))
        scale_elev = (elev_h * 0.65) / d_bot

        w_bot = d_bot * scale_elev
        w_top = d_top * scale_elev

        # Draw conical shell outline
        tower_path = QPainterPath()
        tower_path.moveTo(elev_cx - w_bot / 2.0, elev_base_y)
        tower_path.lineTo(elev_cx - w_top / 2.0, elev_top_y)
        tower_path.lineTo(elev_cx + w_top / 2.0, elev_top_y)
        tower_path.lineTo(elev_cx + w_bot / 2.0, elev_base_y)
        tower_path.closeSubpath()

        painter.setBrush(QBrush(QColor(41, 128, 185, 40)))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawPath(tower_path)

        # Flange connection lines at top and bottom
        painter.setPen(QPen(QColor("#f59e0b"), 3))
        painter.drawLine(int(elev_cx - w_bot / 2.0 - 5), int(elev_base_y), int(elev_cx + w_bot / 2.0 + 5), int(elev_base_y))
        painter.drawLine(int(elev_cx - w_top / 2.0 - 5), int(elev_top_y), int(elev_cx + w_top / 2.0 + 5), int(elev_top_y))

        # Centerline
        painter.setPen(QPen(QColor("#94a3b8"), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(elev_cx), int(elev_top_y - 15), int(elev_cx), int(elev_base_y + 15))

        # 2. Divider Line
        painter.setPen(QPen(QColor("#334155"), 1))
        painter.drawLine(int(mid_x), 15, int(mid_x), h - 15)

        # 3. Right View: Forged Ring Flange & Bolt Section Detail
        detail_cx = mid_x + (w - mid_x) * 0.50
        flange_base_y = h * 0.55

        t_shell = float(self.params.shell_wall_thk_mm)
        w_flange = float(self.params.flange_width_mm)
        t_flange = float(self.params.flange_thk_mm)

        scale_flange = 1.35
        sw_flange = w_flange * scale_flange
        st_flange = t_flange * scale_flange
        st_shell = t_shell * scale_flange

        # Flange rect (Internal L-flange extending to left from outer shell wall)
        flange_rect = QRectF(detail_cx - sw_flange, flange_base_y - st_flange, sw_flange, st_flange)
        painter.setBrush(QBrush(QColor(30, 41, 59, 220)))
        painter.setPen(QPen(QColor("#0ea5e9"), 2))
        painter.drawRect(flange_rect)

        # Shell wall going upwards
        shell_path = QPainterPath()
        shell_path.moveTo(detail_cx - st_shell, flange_base_y - st_flange)
        shell_path.lineTo(detail_cx, flange_base_y - st_flange)
        shell_path.lineTo(detail_cx, flange_base_y - st_flange - 70.0)
        shell_path.lineTo(detail_cx - st_shell, flange_base_y - st_flange - 70.0)
        shell_path.closeSubpath()

        painter.setBrush(QBrush(QColor(56, 189, 248, 80)))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawPath(shell_path)

        # Weld bevel between shell and forged flange
        weld_path = QPainterPath()
        weld_path.moveTo(detail_cx - st_shell - 12.0, flange_base_y - st_flange)
        weld_path.lineTo(detail_cx - st_shell, flange_base_y - st_flange - 16.0)
        weld_path.lineTo(detail_cx - st_shell, flange_base_y - st_flange)
        weld_path.closeSubpath()
        painter.setBrush(QBrush(QColor(245, 158, 11, 180)))
        painter.setPen(QPen(QColor("#f59e0b"), 1))
        painter.drawPath(weld_path)

        # High-strength bolt through flange
        d_bolt = float(self.params.bolt_dia_mm) * scale_flange
        bolt_x = detail_cx - (sw_flange * 0.55)
        bolt_rect = QRectF(bolt_x - d_bolt / 2.0, flange_base_y - st_flange - 25.0, d_bolt, st_flange + 50.0)
        painter.setBrush(QBrush(QColor(239, 68, 68, 140)))
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawRect(bolt_rect)

        # Bolt nut
        painter.setBrush(QBrush(QColor(239, 68, 68, 200)))
        painter.drawRect(QRectF(bolt_x - d_bolt * 0.75, flange_base_y - st_flange - 25.0, d_bolt * 1.5, 12.0))
        painter.drawRect(QRectF(bolt_x - d_bolt * 0.75, flange_base_y + 13.0, d_bolt * 1.5, 12.0))

        # Annotations
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 20, f"Tower Height: {self.params.segment_length_m:.1f}m | Bottom Dia: {self.params.bottom_outer_dia_mm:.0f}mm | Top Dia: {self.params.top_outer_dia_mm:.0f}mm")
        painter.drawText(int(mid_x + 15), 25, f"Flange: {self.params.bolt_grade} {self.params.bolt_size} (Qty: {self.params.num_bolts})")
        painter.drawText(int(mid_x + 15), 45, f"Bolt Tensile Demand F_t = {self.report.total_bolt_tensile_demand_kn:.1f} kN (Cap: {self.report.bolt_tensile_capacity_kn:.1f} kN)")
        painter.drawText(int(mid_x + 15), 65, f"Bending Moment M_Ed = {self.params.extreme_bending_moment_knm:.0f} kNm | Util: {self.report.bolt_tensile_ratio:.2f}")


class WindTowerDialog(QDialog):
    """Tekla-Themed Dialog for Wind Turbine Segment & Bolted Flange (Macro S93 / Component 1093)."""

    wind_tower_applied = Signal(dict)

    def __init__(self, params: Optional[WindTowerParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or WindTowerParameters()
        self.report: Optional[WindTowerDesignReport] = None

        self.setWindowTitle("Wind Turbine Tower Segment Flange S93 / 1093 - IEC 61400-6 / EN 1993-1-6")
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

        self.preview_widget = WindTowerPreviewWidget()
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget()

        # Tab 1: Shell Geometry
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Tower Mark:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Flange Type:"), 0, 2)
        self.cb_type = QComboBox()
        for t in FlangeType:
            self.cb_type.addItem(t.value, t)
        l_geom.addWidget(self.cb_type, 0, 3)

        l_geom.addWidget(QLabel("Bottom Outer Dia (mm):"), 1, 0)
        self.sp_bot_dia = QDoubleSpinBox()
        self.sp_bot_dia.setRange(1000.0, 12000.0)
        self.sp_bot_dia.setValue(self.params.bottom_outer_dia_mm)
        l_geom.addWidget(self.sp_bot_dia, 1, 1)

        l_geom.addWidget(QLabel("Top Outer Dia (mm):"), 1, 2)
        self.sp_top_dia = QDoubleSpinBox()
        self.sp_top_dia.setRange(1000.0, 12000.0)
        self.sp_top_dia.setValue(self.params.top_outer_dia_mm)
        l_geom.addWidget(self.sp_top_dia, 1, 3)

        l_geom.addWidget(QLabel("Segment Length (m):"), 2, 0)
        self.sp_height = QDoubleSpinBox()
        self.sp_height.setRange(2.0, 60.0)
        self.sp_height.setValue(self.params.segment_length_m)
        l_geom.addWidget(self.sp_height, 2, 1)

        l_geom.addWidget(QLabel("Shell Wall Thk (mm):"), 2, 2)
        self.sp_wall_thk = QDoubleSpinBox()
        self.sp_wall_thk.setRange(10.0, 120.0)
        self.sp_wall_thk.setValue(self.params.shell_wall_thk_mm)
        l_geom.addWidget(self.sp_wall_thk, 2, 3)

        l_geom.addWidget(QLabel("Steel Grade:"), 3, 0)
        self.ed_steel = QLineEdit(self.params.steel_grade)
        l_geom.addWidget(self.ed_steel, 3, 1)

        l_geom.addWidget(QLabel("Yield Strength Fy (MPa):"), 3, 2)
        self.sp_fy = QDoubleSpinBox()
        self.sp_fy.setRange(200.0, 700.0)
        self.sp_fy.setValue(self.params.yield_strength_mpa)
        l_geom.addWidget(self.sp_fy, 3, 3)

        tab_geom.setLayout(l_geom)
        self.tabs.addTab(tab_geom, "Shell Geometry")

        # Tab 2: Ring Flange & Bolts
        tab_flange = QWidget()
        l_flange = QGridLayout(tab_flange)

        l_flange.addWidget(QLabel("Flange Width (mm):"), 0, 0)
        self.sp_flange_w = QDoubleSpinBox()
        self.sp_flange_w.setRange(80.0, 500.0)
        self.sp_flange_w.setValue(self.params.flange_width_mm)
        l_flange.addWidget(self.sp_flange_w, 0, 1)

        l_flange.addWidget(QLabel("Flange Thickness (mm):"), 0, 2)
        self.sp_flange_t = QDoubleSpinBox()
        self.sp_flange_t.setRange(40.0, 300.0)
        self.sp_flange_t.setValue(self.params.flange_thk_mm)
        l_flange.addWidget(self.sp_flange_t, 0, 3)

        l_flange.addWidget(QLabel("Bolt Count:"), 1, 0)
        self.sp_bolts = QSpinBox()
        self.sp_bolts.setRange(24, 250)
        self.sp_bolts.setValue(self.params.num_bolts)
        l_flange.addWidget(self.sp_bolts, 1, 1)

        l_flange.addWidget(QLabel("Bolt Grade:"), 1, 2)
        self.ed_bolt_grade = QLineEdit(self.params.bolt_grade)
        l_flange.addWidget(self.ed_bolt_grade, 1, 3)

        l_flange.addWidget(QLabel("Bolt Size:"), 2, 0)
        self.ed_bolt_size = QLineEdit(self.params.bolt_size)
        l_flange.addWidget(self.ed_bolt_size, 2, 1)

        l_flange.addWidget(QLabel("Bolt Diameter (mm):"), 2, 2)
        self.sp_bolt_dia = QDoubleSpinBox()
        self.sp_bolt_dia.setRange(20.0, 80.0)
        self.sp_bolt_dia.setValue(self.params.bolt_dia_mm)
        l_flange.addWidget(self.sp_bolt_dia, 2, 3)

        l_flange.addWidget(QLabel("Preload Ratio (0.7-0.9):"), 3, 0)
        self.sp_preload_fac = QDoubleSpinBox()
        self.sp_preload_fac.setRange(0.50, 0.95)
        self.sp_preload_fac.setSingleStep(0.05)
        self.sp_preload_fac.setValue(self.params.bolt_pretension_ratio)
        l_flange.addWidget(self.sp_preload_fac, 3, 1)

        tab_flange.setLayout(l_flange)
        self.tabs.addTab(tab_flange, "Ring Flange & Bolting")

        # Tab 3: Loads & IEC 61400-6
        tab_loads = QWidget()
        l_loads = QGridLayout(tab_loads)

        l_loads.addWidget(QLabel("Extreme Moment M_Ed (kNm):"), 0, 0)
        self.sp_m_ed = QDoubleSpinBox()
        self.sp_m_ed.setRange(100.0, 500000.0)
        self.sp_m_ed.setValue(self.params.extreme_bending_moment_knm)
        l_loads.addWidget(self.sp_m_ed, 0, 1)

        l_loads.addWidget(QLabel("Axial Force N_Ed (kN):"), 0, 2)
        self.sp_n_ed = QDoubleSpinBox()
        self.sp_n_ed.setRange(0.0, 50000.0)
        self.sp_n_ed.setValue(self.params.extreme_axial_compression_kn)
        l_loads.addWidget(self.sp_n_ed, 0, 3)

        l_loads.addWidget(QLabel("Shear Force V_Ed (kN):"), 1, 0)
        self.sp_v_ed = QDoubleSpinBox()
        self.sp_v_ed.setRange(0.0, 50000.0)
        self.sp_v_ed.setValue(self.params.extreme_shear_force_kn)
        l_loads.addWidget(self.sp_v_ed, 1, 1)

        tab_loads.setLayout(l_loads)
        self.tabs.addTab(tab_loads, "Loads & Demands")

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
        self.tabs.addTab(tab_rep, "IEC 61400-6 Report")

        main_layout.addWidget(self.tabs)

        # Bottom Action Buttons
        btn_bar = QHBoxLayout()
        self.btn_recalc = QPushButton("Verify IEC / EN")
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

        # Wire live updates
        self.sp_bot_dia.valueChanged.connect(self._recalculate)
        self.sp_top_dia.valueChanged.connect(self._recalculate)
        self.sp_height.valueChanged.connect(self._recalculate)
        self.sp_wall_thk.valueChanged.connect(self._recalculate)
        self.sp_flange_w.valueChanged.connect(self._recalculate)
        self.sp_flange_t.valueChanged.connect(self._recalculate)
        self.sp_bolts.valueChanged.connect(self._recalculate)
        self.sp_m_ed.valueChanged.connect(self._recalculate)
        self.sp_n_ed.valueChanged.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.flange_type = self.cb_type.currentData()
        self.params.bottom_outer_dia_mm = self.sp_bot_dia.value()
        self.params.top_outer_dia_mm = self.sp_top_dia.value()
        self.params.segment_length_m = self.sp_height.value()
        self.params.shell_wall_thk_mm = self.sp_wall_thk.value()
        self.params.steel_grade = self.ed_steel.text()
        self.params.yield_strength_mpa = self.sp_fy.value()
        self.params.flange_width_mm = self.sp_flange_w.value()
        self.params.flange_thk_mm = self.sp_flange_t.value()
        self.params.num_bolts = self.sp_bolts.value()
        self.params.bolt_grade = self.ed_bolt_grade.text()
        self.params.bolt_size = self.ed_bolt_size.text()
        self.params.bolt_dia_mm = self.sp_bolt_dia.value()
        self.params.bolt_pretension_ratio = self.sp_preload_fac.value()
        self.params.extreme_bending_moment_knm = self.sp_m_ed.value()
        self.params.extreme_axial_compression_kn = self.sp_n_ed.value()
        self.params.extreme_shear_force_kn = self.sp_v_ed.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = WindTowerEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"TOWER SEGMENT WEIGHT:        {self.report.segment_mass_tonnes:.1f} tonnes (Flange: {self.report.flange_steel_weight_kg:.0f} kg)\n"
            f"PEAK SHELL STRESS:           {self.report.peak_compressive_stress_mpa:.1f} MPa (Buckling Res: {self.report.design_buckling_resistance_mpa:.1f} MPa)\n"
            f"SHELL BUCKLING RATIO:        {self.report.shell_buckling_ratio:.2f} ({'PASS' if self.report.shell_buckling_ok else 'FAIL'})\n"
            f"SINGLE BOLT TENSION DEMAND:  {self.report.single_bolt_tension_kn:.1f} kN (Prying: {self.report.prying_force_kn:.1f} kN)\n"
            f"TOTAL BOLT TENSILE FORCE:    {self.report.total_bolt_tensile_demand_kn:.1f} kN / {self.report.bolt_tensile_capacity_kn:.1f} kN (Cap)\n"
            f"BOLT UTILIZATION RATIO:      {self.report.bolt_tensile_ratio:.2f} ({'PASS' if self.report.bolt_tensile_ok else 'FAIL'})\n"
            f"FLANGE CONTACT STRESS:       {self.report.flange_contact_stress_mpa:.1f} MPa ({'PASS' if self.report.flange_contact_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.wind_tower_applied.emit({
            "name": self.params.name,
            "type": self.params.flange_type.value,
            "bottom_dia": self.params.bottom_outer_dia_mm,
            "top_dia": self.params.top_outer_dia_mm,
            "height": self.params.segment_length_m,
            "num_bolts": self.params.num_bolts,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
