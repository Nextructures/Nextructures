"""
gui/dialogs/suction_pile_dialog.py

Interactive Tekla-Themed Dialog for Deepwater Subsea Suction Pile / Suction Caisson Anchors
(Tekla Structures Component 1079 / Macro S79 / ISO 19901-4 / API RP 2SK Parity).
Features live 2D CAD cross-section preview canvas, geotechnical clay holding capacity,
installation suction buckling verification, and mooring padeye stress analysis.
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

from core.suction_pile_engine import (
    SuctionPileParameters, SuctionPileDesignReport, SuctionPileEngine,
    SoilProfileType
)


class SuctionPilePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the subsea suction caisson, mudline, internal rings, and mooring line."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = SuctionPileParameters()
        self.report: Optional[SuctionPileDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: SuctionPileParameters, report: SuctionPileDesignReport):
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

        cx = w * 0.44
        top_y = 65.0
        mudline_y = top_y + 15.0

        d_m = max(1.0, float(self.params.diameter_m))
        l_m = max(2.0, float(self.params.length_m))

        avail_h = h - top_y - 35.0
        scale = avail_h / l_m
        draw_w = d_m * scale
        draw_l = l_m * scale
        tip_y = top_y + draw_l

        # 1. Mudline & Soil Shading (Below mudline)
        painter.setBrush(QBrush(QColor(44, 62, 80, 70)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(QRectF(0, mudline_y, w, h - mudline_y))

        # Mudline line
        painter.setPen(QPen(QColor("#78909c"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(15, int(mudline_y), int(w - 15), int(mudline_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#90a4ae"), 1))
        painter.drawText(20, int(mudline_y - 5), "SEABED MUDLINE (z = 0.0m)")

        # 2. Suction Pile Cylindrical Shell Body
        pile_rect = QRectF(cx - draw_w / 2.0, top_y, draw_w, draw_l)
        painter.setBrush(QBrush(QColor(30, 58, 138, 140)))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRect(pile_rect)

        # 3. Top Suction Head Lid Plate & Vent Valve
        lid_h = 8.0
        painter.setBrush(QBrush(QColor(56, 189, 248, 180)))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRect(QRectF(cx - draw_w / 2.0, top_y - lid_h, draw_w, lid_h))

        # Vent valve flange
        painter.setBrush(QBrush(QColor(230, 126, 34, 220)))
        painter.setPen(QPen(QColor("#e67e22"), 1.5))
        painter.drawRect(QRectF(cx - 15.0, top_y - lid_h - 14.0, 30.0, 14.0))

        # ROV hot stab block
        painter.setBrush(QBrush(QColor(241, 196, 15, 220)))
        painter.setPen(QPen(QColor("#f1c40f"), 1.5))
        painter.drawRect(QRectF(cx + draw_w / 4.0 - 10.0, top_y - lid_h - 10.0, 20.0, 10.0))

        # 4. Internal Circumferential Ring Stiffeners
        spacing_stiff_m = max(0.5, float(self.params.stiffener_ring_spacing_m))
        num_rings = int(l_m / spacing_stiff_m)
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        for i in range(1, num_rings):
            zr = top_y + (i * spacing_stiff_m * scale)
            if zr < tip_y - 5:
                painter.drawLine(int(cx - draw_w / 2.0 + 4), int(zr), int(cx + draw_w / 2.0 - 4), int(zr))

        # 5. Mooring Pad Eye & Cheek Plates at Optimal Depth
        depth_ratio = float(self.params.padeye_depth_ratio)
        padeye_y = top_y + (draw_l * depth_ratio)
        padeye_x = cx + draw_w / 2.0

        # Lug plate sticking out to the right
        lug_w = 26.0
        lug_h = 36.0
        painter.setBrush(QBrush(QColor(211, 84, 0, 230)))
        painter.setPen(QPen(QColor("#d35400"), 2))
        painter.drawRect(QRectF(padeye_x, padeye_y - lug_h / 2.0, lug_w, lug_h))

        # Cheek doubler plate (circle)
        if self.params.has_cheek_plates:
            painter.setBrush(QBrush(QColor(186, 74, 0, 180)))
            painter.setPen(QPen(QColor("#ba4a00"), 1.5))
            painter.drawEllipse(QPointF(padeye_x + lug_w * 0.60, padeye_y), 11.0, 11.0)

        # Pin hole
        pin_cx = padeye_x + lug_w * 0.60
        painter.setBrush(QBrush(QColor("#0d1117")))
        painter.setPen(QPen(QColor("#e2e8f0"), 1.5))
        painter.drawEllipse(QPointF(pin_cx, padeye_y), 5.5, 5.5)

        # 6. Inclined Mooring Line Pull Vector Arrow
        ang_deg = float(self.params.mooring_line_angle_deg)
        ang_rad = math.radians(ang_deg)
        line_len = 110.0
        end_x = pin_cx + line_len * math.cos(ang_rad)
        end_y = padeye_y - line_len * math.sin(ang_rad)

        painter.setPen(QPen(QColor("#f59e0b"), 2.5))
        painter.drawLine(int(pin_cx), int(padeye_y), int(end_x), int(end_y))

        # Mooring pull arrow head
        tip = QPointF(end_x, end_y)
        tip_ang = math.atan2(end_y - padeye_y, end_x - pin_cx)
        p1 = QPointF(end_x - 14 * math.cos(tip_ang - 0.35), end_y - 14 * math.sin(tip_ang - 0.35))
        p2 = QPointF(end_x - 14 * math.cos(tip_ang + 0.35), end_y - 14 * math.sin(tip_ang + 0.35))
        arr_path = QPainterPath()
        arr_path.moveTo(tip)
        arr_path.lineTo(p1)
        arr_path.lineTo(p2)
        arr_path.closeSubpath()
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawPath(arr_path)

        # 7. Annotations
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 20, f"Suction Caisson: Dia D = {self.params.diameter_m:.1f}m | Length L = {self.params.length_m:.1f}m | Wall t = {self.params.wall_thickness_mm:.0f}mm")
        painter.drawText(15, 38, f"Geotechnical Holding FS = {self.report.safety_factor_holding:.2f} >= 1.60 | Suction Buckling FS = {self.report.safety_factor_buckling:.2f} >= 1.50")
        painter.drawText(int(end_x + 8), int(end_y + 4), f"Mooring Line ({self.params.mooring_line_angle_deg:.0f}\u00b0)")
        painter.drawText(int(end_x + 8), int(end_y + 18), f"T = {self.params.mooring_tension_kn:.0f} kN")
        painter.drawText(int(cx + draw_w / 2.0 + 35), int(padeye_y + 25), f"Padeye Depth: {self.params.padeye_depth_ratio*100:.0f}% L")
        painter.drawText(int(cx + draw_w / 2.0 + 35), int(padeye_y + 40), f"Pin Bearing: {self.report.padeye_bearing_stress_mpa:.1f} MPa")


class SuctionPileDialog(QDialog):
    """Tekla-Themed Dialog for Subsea Suction Pile Anchors (Component 1079 / Macro S79)."""

    suction_pile_applied = Signal(dict)

    def __init__(self, params: Optional[SuctionPileParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or SuctionPileParameters()
        self.report: Optional[SuctionPileDesignReport] = None

        self.setWindowTitle("Subsea Suction Pile Mooring Anchor 1079 - ISO 19901-4 / API RP 2SK")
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

        self.preview_widget = SuctionPilePreviewWidget()
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget()

        # Tab 1: Caisson & Stiffeners
        tab_caisson = QWidget()
        l_caisson = QGridLayout(tab_caisson)

        l_caisson.addWidget(QLabel("Anchor Mark:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_caisson.addWidget(self.ed_name, 0, 1)

        l_caisson.addWidget(QLabel("Steel Grade:"), 0, 2)
        self.ed_steel = QLineEdit(self.params.steel_grade)
        l_caisson.addWidget(self.ed_steel, 0, 3)

        l_caisson.addWidget(QLabel("Outer Diameter (m):"), 1, 0)
        self.sp_dia = QDoubleSpinBox()
        self.sp_dia.setRange(2.0, 12.0)
        self.sp_dia.setValue(self.params.diameter_m)
        l_caisson.addWidget(self.sp_dia, 1, 1)

        l_caisson.addWidget(QLabel("Embedment Length (m):"), 1, 2)
        self.sp_len = QDoubleSpinBox()
        self.sp_len.setRange(4.0, 45.0)
        self.sp_len.setValue(self.params.length_m)
        l_caisson.addWidget(self.sp_len, 1, 3)

        l_caisson.addWidget(QLabel("Wall Thickness (mm):"), 2, 0)
        self.sp_wall = QDoubleSpinBox()
        self.sp_wall.setRange(15.0, 80.0)
        self.sp_wall.setValue(self.params.wall_thickness_mm)
        l_caisson.addWidget(self.sp_wall, 2, 1)

        l_caisson.addWidget(QLabel("Top Lid Thickness (mm):"), 2, 2)
        self.sp_lid = QDoubleSpinBox()
        self.sp_lid.setRange(20.0, 100.0)
        self.sp_lid.setValue(self.params.top_lid_thickness_mm)
        l_caisson.addWidget(self.sp_lid, 2, 3)

        l_caisson.addWidget(QLabel("Ring Stiffener Spacing (m):"), 3, 0)
        self.sp_stiff_sp = QDoubleSpinBox()
        self.sp_stiff_sp.setRange(0.5, 5.0)
        self.sp_stiff_sp.setValue(self.params.stiffener_ring_spacing_m)
        l_caisson.addWidget(self.sp_stiff_sp, 3, 1)

        l_caisson.addWidget(QLabel("Installation Suction (kPa):"), 3, 2)
        self.sp_suction_kpa = QDoubleSpinBox()
        self.sp_suction_kpa.setRange(20.0, 1000.0)
        self.sp_suction_kpa.setValue(self.params.installation_suction_kpa)
        l_caisson.addWidget(self.sp_suction_kpa, 3, 3)

        tab_caisson.setLayout(l_caisson)
        self.tabs.addTab(tab_caisson, "Caisson Shell & Rings")

        # Tab 2: Mooring & Padeye
        tab_mooring = QWidget()
        l_mooring = QGridLayout(tab_mooring)

        l_mooring.addWidget(QLabel("Factored Line Tension (kN):"), 0, 0)
        self.sp_tension = QDoubleSpinBox()
        self.sp_tension.setRange(100.0, 30000.0)
        self.sp_tension.setValue(self.params.mooring_tension_kn)
        l_mooring.addWidget(self.sp_tension, 0, 1)

        l_mooring.addWidget(QLabel("Mooring Line Angle (deg):"), 0, 2)
        self.sp_angle = QDoubleSpinBox()
        self.sp_angle.setRange(15.0, 75.0)
        self.sp_angle.setValue(self.params.mooring_line_angle_deg)
        l_mooring.addWidget(self.sp_angle, 0, 3)

        l_mooring.addWidget(QLabel("Padeye Depth Ratio (z/L):"), 1, 0)
        self.sp_depth_ratio = QDoubleSpinBox()
        self.sp_depth_ratio.setRange(0.50, 0.85)
        self.sp_depth_ratio.setSingleStep(0.02)
        self.sp_depth_ratio.setValue(self.params.padeye_depth_ratio)
        l_mooring.addWidget(self.sp_depth_ratio, 1, 1)

        l_mooring.addWidget(QLabel("Padeye Plate Thk (mm):"), 1, 2)
        self.sp_padeye_thk = QDoubleSpinBox()
        self.sp_padeye_thk.setRange(30.0, 180.0)
        self.sp_padeye_thk.setValue(self.params.padeye_plate_thickness_mm)
        l_mooring.addWidget(self.sp_padeye_thk, 1, 3)

        l_mooring.addWidget(QLabel("Pin Hole Diameter (mm):"), 2, 0)
        self.sp_pin_hole = QDoubleSpinBox()
        self.sp_pin_hole.setRange(80.0, 350.0)
        self.sp_pin_hole.setValue(self.params.pin_hole_dia_mm)
        l_mooring.addWidget(self.sp_pin_hole, 2, 1)

        l_mooring.addWidget(QLabel("Cheek Plate Thk (mm):"), 2, 2)
        self.sp_cheek_thk = QDoubleSpinBox()
        self.sp_cheek_thk.setRange(10.0, 80.0)
        self.sp_cheek_thk.setValue(self.params.cheek_plate_thickness_mm)
        l_mooring.addWidget(self.sp_cheek_thk, 2, 3)

        tab_mooring.setLayout(l_mooring)
        self.tabs.addTab(tab_mooring, "Mooring & Padeye")

        # Tab 3: Geotechnical Soil Profile
        tab_soil = QWidget()
        l_soil = QGridLayout(tab_soil)

        l_soil.addWidget(QLabel("Soil Profile:"), 0, 0)
        self.cb_soil = QComboBox()
        for s in SoilProfileType:
            self.cb_soil.addItem(s.value, s)
        l_soil.addWidget(self.cb_soil, 0, 1)

        l_soil.addWidget(QLabel("Mudline Shear Strength su0 (kPa):"), 0, 2)
        self.sp_su0 = QDoubleSpinBox()
        self.sp_su0.setRange(0.5, 50.0)
        self.sp_su0.setValue(self.params.clay_mudline_su_kpa)
        l_soil.addWidget(self.sp_su0, 0, 3)

        l_soil.addWidget(QLabel("Strength Gradient k (kPa/m):"), 1, 0)
        self.sp_k_su = QDoubleSpinBox()
        self.sp_k_su.setRange(0.2, 10.0)
        self.sp_k_su.setValue(self.params.clay_strength_gradient_kpa_m)
        l_soil.addWidget(self.sp_k_su, 1, 1)

        l_soil.addWidget(QLabel("Adhesion Factor alpha:"), 1, 2)
        self.sp_alpha = QDoubleSpinBox()
        self.sp_alpha.setRange(0.20, 1.00)
        self.sp_alpha.setSingleStep(0.05)
        self.sp_alpha.setValue(self.params.adhesion_factor_alpha)
        l_soil.addWidget(self.sp_alpha, 1, 3)

        l_soil.addWidget(QLabel("End Bearing Factor Nc:"), 2, 0)
        self.sp_nc = QDoubleSpinBox()
        self.sp_nc.setRange(6.0, 12.0)
        self.sp_nc.setValue(self.params.end_bearing_nc)
        l_soil.addWidget(self.sp_nc, 2, 1)

        l_soil.addWidget(QLabel("Sacrificial Anodes:"), 2, 2)
        self.sp_anodes = QSpinBox()
        self.sp_anodes.setRange(4, 48)
        self.sp_anodes.setValue(self.params.sacrificial_anodes_count)
        l_soil.addWidget(self.sp_anodes, 2, 3)

        tab_soil.setLayout(l_soil)
        self.tabs.addTab(tab_soil, "Geotechnical Clay Profile")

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
        self.tabs.addTab(tab_rep, "ISO 19901-4 Report")

        main_layout.addWidget(self.tabs)

        # Bottom Action Buttons
        btn_bar = QHBoxLayout()
        self.btn_recalc = QPushButton("Verify ISO / API")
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
        self.sp_dia.valueChanged.connect(self._recalculate)
        self.sp_len.valueChanged.connect(self._recalculate)
        self.sp_wall.valueChanged.connect(self._recalculate)
        self.sp_tension.valueChanged.connect(self._recalculate)
        self.sp_angle.valueChanged.connect(self._recalculate)
        self.sp_depth_ratio.valueChanged.connect(self._recalculate)
        self.sp_su0.valueChanged.connect(self._recalculate)
        self.sp_k_su.valueChanged.connect(self._recalculate)
        self.sp_suction_kpa.valueChanged.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.steel_grade = self.ed_steel.text()
        self.params.diameter_m = self.sp_dia.value()
        self.params.length_m = self.sp_len.value()
        self.params.wall_thickness_mm = self.sp_wall.value()
        self.params.top_lid_thickness_mm = self.sp_lid.value()
        self.params.stiffener_ring_spacing_m = self.sp_stiff_sp.value()
        self.params.installation_suction_kpa = self.sp_suction_kpa.value()
        self.params.mooring_tension_kn = self.sp_tension.value()
        self.params.mooring_line_angle_deg = self.sp_angle.value()
        self.params.padeye_depth_ratio = self.sp_depth_ratio.value()
        self.params.padeye_plate_thickness_mm = self.sp_padeye_thk.value()
        self.params.pin_hole_dia_mm = self.sp_pin_hole.value()
        self.params.cheek_plate_thickness_mm = self.sp_cheek_thk.value()
        self.params.soil_type = self.cb_soil.currentData()
        self.params.clay_mudline_su_kpa = self.sp_su0.value()
        self.params.clay_strength_gradient_kpa_m = self.sp_k_su.value()
        self.params.adhesion_factor_alpha = self.sp_alpha.value()
        self.params.end_bearing_nc = self.sp_nc.value()
        self.params.sacrificial_anodes_count = self.sp_anodes.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = SuctionPileEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"SUBMERGED WEIGHT:           {self.report.pile_submerged_weight_kn:.1f} kN\n"
            f"SOIL UNDRAINED STRENGTH:    Mudline su0={self.params.clay_mudline_su_kpa:.1f} kPa | Mid={self.report.mean_undrained_shear_strength_kpa:.1f} kPa | Tip={self.report.tip_undrained_shear_strength_kpa:.1f} kPa\n"
            f"OUTER SKIN FRICTION:        {self.report.outer_skin_friction_kn:.1f} kN\n"
            f"REVERSE END BEARING:        {self.report.reverse_end_bearing_kn:.1f} kN\n"
            f"ULTIMATE VERTICAL HOLDING:  {self.report.total_ultimate_vertical_holding_kn:.1f} kN\n"
            f"COMBINED RESULTANT CAPACITY:{self.report.combined_holding_capacity_kn:.1f} kN\n"
            f"HOLDING SAFETY FACTOR:      FS = {self.report.safety_factor_holding:.2f} >= 1.60 ({'PASS' if self.report.holding_capacity_ok else 'FAIL'})\n"
            f"SUCTION BUCKLING PRESSURE:  P_crit = {self.report.critical_elastic_buckling_pressure_kpa:.1f} kPa (Demand: {self.params.installation_suction_kpa:.1f} kPa)\n"
            f"BUCKLING SAFETY FACTOR:     FS = {self.report.safety_factor_buckling:.2f} >= 1.50 ({'PASS' if self.report.buckling_ok else 'FAIL'})\n"
            f"PADEYE BEARING STRESS:      {self.report.padeye_bearing_stress_mpa:.1f} MPa <= {self.report.padeye_allowable_stress_mpa:.1f} MPa ({'PASS' if self.report.padeye_stress_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.suction_pile_applied.emit({
            "name": self.params.name,
            "diameter_m": self.params.diameter_m,
            "length_m": self.params.length_m,
            "holding_fs": self.report.safety_factor_holding if self.report else 0.0,
            "buckling_fs": self.report.safety_factor_buckling if self.report else 0.0,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
