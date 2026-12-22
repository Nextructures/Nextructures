"""
gui/dialogs/hydro_penstock_dialog.py

Interactive Tekla-Themed Dialog for High-Head Hydroelectric Steel Penstocks & Slip Joints
(Tekla Structures Macro S96 / USBR / AWWA M11 / EN 13480 / ASME BPVC VIII Parity).
Features live 2D CAD elevation canvas, Joukowsky water hammer surge, hoop tensile stress,
beam bending on concrete saddle piers, and thermal expansion joint travel stroke verification.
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

from core.hydro_penstock_engine import (
    HydroPenstockParameters, HydroPenstockDesignReport, HydroPenstockEngine,
    PenstockSupportType, ExpansionJointType
)


class HydroPenstockPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the penstock pipe elevation, concrete saddle piers, and slip joint."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = HydroPenstockParameters()
        self.report: Optional[HydroPenstockDesignReport] = None
        self.setMinimumSize(540, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: HydroPenstockParameters, report: HydroPenstockDesignReport):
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

        if not self.report:
            painter.end()
            return

        cx = w * 0.50
        cy = h * 0.48

        # Ground / Slope Line
        painter.setPen(QPen(QColor("#475569"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(30, cy + 55, w - 30, cy + 55)

        # Draw Penstock Run (Horizontal Cylinder Elevation)
        p_len_px = w - 120
        p_dia_px = 55
        p_left = 60
        p_top = cy - p_dia_px / 2.0

        # Steel Shell Body
        pen_shell = QPen(QColor("#ea580c"), 2)  # Tekla Orange / Pressure Steel
        brush_shell = QBrush(QColor(234, 88, 12, 45))
        painter.setPen(pen_shell)
        painter.setBrush(brush_shell)
        painter.drawRect(QRectF(p_left, p_top, p_len_px, p_dia_px))

        # Water Flow Wave hatching
        painter.setPen(QPen(QColor(56, 189, 248, 140), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(p_left + 10, cy, p_left + p_len_px - 10, cy)

        # Flow Direction Arrow
        arrow_x = p_left + p_len_px * 0.40
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawLine(arrow_x, cy, arrow_x + 30, cy)
        painter.drawLine(arrow_x + 22, cy - 6, arrow_x + 30, cy)
        painter.drawLine(arrow_x + 22, cy + 6, arrow_x + 30, cy)

        # Concrete Saddle Piers along run
        num_piers = 4
        pier_spacing = (p_len_px - 40) / (num_piers - 1)
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.setBrush(QBrush(QColor("#334155")))
        for i in range(num_piers):
            px = p_left + 20 + i * pier_spacing
            pier_w = 26
            # Saddle cradle
            painter.drawRect(QRectF(px - pier_w/2, p_top + p_dia_px - 4, pier_w, 32))
            # Low-friction PTFE pad
            painter.fillRect(QRectF(px - pier_w/2 + 2, p_top + p_dia_px - 5, pier_w - 4, 3), QColor("#06b6d4"))

        # Stiffener Rings along Penstock
        painter.setPen(QPen(QColor("#fbbf24"), 2))
        for r_x in [p_left + p_len_px * 0.22, p_left + p_len_px * 0.50, p_left + p_len_px * 0.75]:
            painter.drawLine(r_x, p_top - 6, r_x, p_top + p_dia_px + 6)

        # Downstream Telescopic Packing Gland Expansion Slip Joint
        sj_x = p_left + p_len_px - 55
        painter.setPen(QPen(QColor("#a855f7"), 2))
        painter.setBrush(QBrush(QColor(168, 85, 247, 60)))
        painter.drawRect(QRectF(sj_x, p_top - 5, 45, p_dia_px + 10))
        # Gland Follower Ring & Tie Rods
        painter.setPen(QPen(QColor("#ec4899"), 2))
        painter.drawLine(sj_x + 22, p_top - 10, sj_x + 22, p_top + p_dia_px + 10)

        # Overlay HUD Dimension Callouts
        painter.setPen(QPen(QColor("#38bdf8"), 1))
        painter.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        painter.drawText(p_left + 10, p_top - 12, f"\u00d8{self.params.penstock_internal_dia_mm:.0f}mm x {self.params.shell_plate_thk_mm:.0f}mm ({self.params.steel_grade})")
        painter.drawText(sj_x - 40, p_top + p_dia_px + 24, f"SLIP JOINT: {self.report.thermal_axial_expansion_mm:.1f}mm / {self.params.slip_joint_travel_capacity_mm:.0f}mm")

        # Top Badge Status
        ok = self.report.is_overall_ok
        status_color = QColor("#22c55e") if ok else QColor("#ef4444")
        painter.setPen(QPen(status_color, 1))
        painter.setBrush(QBrush(QColor(status_color.red(), status_color.green(), status_color.blue(), 35)))
        badge_rect = QRectF(w - 240, 12, 225, 26)
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_txt = f"H={self.report.total_design_head_m:.1f}m ({self.report.design_internal_pressure_mpa:.2f} MPa)"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, status_txt)

        painter.end()


class HydroPenstockDialog(QDialog):
    """Tekla-Themed CAD Dialog for Macro S96 Hydroelectric Penstocks & Slip Joints."""

    hydro_penstock_applied = Signal(dict)

    def __init__(self, params: Optional[HydroPenstockParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or HydroPenstockParameters()
        self.report: Optional[HydroPenstockDesignReport] = None

        self.setWindowTitle("High-Head Hydroelectric Steel Penstock & Slip Joint (S96) - Tekla Structures")
        self.setObjectName("TeklaCADDialog")
        self.resize(1050, 680)
        self._apply_theme()
        self._init_ui()
        self._recalculate()

    def _apply_theme(self):
        self.setStyleSheet("""
            QDialog#TeklaCADDialog {
                background-color: #12141a;
                color: #e2e8f0;
                font-family: 'Segoe UI', Tahoma, sans-serif;
            }
            QGroupBox {
                background-color: #1a1e27;
                border: 1px solid #2d3748;
                border-radius: 6px;
                margin-top: 14px;
                font-size: 11px;
                font-weight: bold;
                color: #38bdf8;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 4px;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 11px;
            }
            QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f8fafc;
                padding: 3px 6px;
                font-size: 11px;
                min-height: 22px;
            }
            QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus {
                border: 1px solid #38bdf8;
            }
            QTabWidget::pane {
                border: 1px solid #2d3748;
                background-color: #1a1e27;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 6px 14px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                font-size: 11px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background-color: #1a1e27;
                color: #38bdf8;
                border: 1px solid #2d3748;
                border-bottom: none;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #334155;
                color: #f1f5f9;
                padding: 6px 16px;
                border-radius: 4px;
                font-size: 11px;
                font-weight: bold;
                min-width: 75px;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #475569;
            }
            QPushButton#primaryBtn {
                background-color: #0284c7;
                border-color: #0369a1;
                color: #ffffff;
            }
            QPushButton#primaryBtn:hover {
                background-color: #0369a1;
            }
        """)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(10)

        # Header Title
        header = QHBoxLayout()
        title_icon = QLabel("\U0001f30a")
        title_icon.setStyleSheet("font-size: 24px;")
        header.addWidget(title_icon)

        title_col = QVBoxLayout()
        title_lbl = QLabel("High-Head Hydroelectric Steel Penstock & Telescopic Slip Joint (Tekla S96)")
        title_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #f8fafc;")
        sub_lbl = QLabel("USBR, AWWA M11 & EN 13480 High-Pressure Water Conduit, Surge Head, Saddle Piers & Expansion Stroke")
        sub_lbl.setStyleSheet("font-size: 10px; color: #94a3b8;")
        title_col.addWidget(title_lbl)
        title_col.addWidget(sub_lbl)
        header.addLayout(title_col)
        header.addStretch()
        main_layout.addLayout(header)

        # Split: Parameters on Left, Live 2D CAD Canvas on Right
        split_layout = QHBoxLayout()
        split_layout.setSpacing(12)

        # Left Tab Widget
        self.tabs = QTabWidget()
        self.tabs.setFixedWidth(460)

        # Tab 1: Shell & Hydraulic Demands
        tab1 = QWidget()
        lay1 = QVBoxLayout(tab1)
        lay1.setContentsMargins(10, 10, 10, 10)

        grp_geom = QGroupBox("Penstock Shell Geometry")
        g1 = QGridLayout(grp_geom)
        g1.addWidget(QLabel("Inner Diameter D_i:"), 0, 0)
        self.sp_dia = QDoubleSpinBox()
        self.sp_dia.setRange(500.0, 8000.0)
        self.sp_dia.setValue(self.params.penstock_internal_dia_mm)
        self.sp_dia.setSuffix(" mm")
        self.sp_dia.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_dia, 0, 1)

        g1.addWidget(QLabel("Shell Plate Thk t:"), 1, 0)
        self.sp_thk = QDoubleSpinBox()
        self.sp_thk.setRange(6.0, 120.0)
        self.sp_thk.setValue(self.params.shell_plate_thk_mm)
        self.sp_thk.setSuffix(" mm")
        self.sp_thk.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_thk, 1, 1)

        g1.addWidget(QLabel("Penstock Run Length L:"), 2, 0)
        self.sp_len = QDoubleSpinBox()
        self.sp_len.setRange(10.0, 2000.0)
        self.sp_len.setValue(self.params.penstock_total_length_m)
        self.sp_len.setSuffix(" m")
        self.sp_len.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_len, 2, 1)

        g1.addWidget(QLabel("Steel Grade:"), 3, 0)
        self.cb_grade = QComboBox()
        self.cb_grade.addItems(["S460ML", "S355J2", "S690QL", "ASTM A516-70"])
        self.cb_grade.setCurrentText(self.params.steel_grade)
        self.cb_grade.currentTextChanged.connect(self._recalculate)
        g1.addWidget(self.cb_grade, 3, 1)
        lay1.addWidget(grp_geom)

        grp_hydro = QGroupBox("Hydraulic Demands & Surge")
        g2 = QGridLayout(grp_hydro)
        g2.addWidget(QLabel("Static Water Head:"), 0, 0)
        self.sp_head = QDoubleSpinBox()
        self.sp_head.setRange(10.0, 1800.0)
        self.sp_head.setValue(self.params.static_water_head_m)
        self.sp_head.setSuffix(" m")
        self.sp_head.valueChanged.connect(self._recalculate)
        g2.addWidget(self.sp_head, 0, 1)

        g2.addWidget(QLabel("Water Hammer Surge:"), 1, 0)
        self.sp_surge = QDoubleSpinBox()
        self.sp_surge.setRange(0.0, 100.0)
        self.sp_surge.setValue(self.params.water_hammer_surge_pct)
        self.sp_surge.setSuffix(" %")
        self.sp_surge.valueChanged.connect(self._recalculate)
        g2.addWidget(self.sp_surge, 1, 1)

        g2.addWidget(QLabel("Turbine Discharge Q:"), 2, 0)
        self.sp_flow = QDoubleSpinBox()
        self.sp_flow.setRange(0.5, 300.0)
        self.sp_flow.setValue(self.params.design_flow_discharge_m3_s)
        self.sp_flow.setSuffix(" m3/s")
        self.sp_flow.valueChanged.connect(self._recalculate)
        g2.addWidget(self.sp_flow, 2, 1)
        lay1.addWidget(grp_hydro)
        lay1.addStretch()
        self.tabs.addTab(tab1, "Shell & Hydraulics")

        # Tab 2: Supports & Stiffener Rings
        tab2 = QWidget()
        lay2 = QVBoxLayout(tab2)
        grp_supp = QGroupBox("Saddle Pier Supports")
        g3 = QGridLayout(grp_supp)
        g3.addWidget(QLabel("Support Pitch:"), 0, 0)
        self.sp_span = QDoubleSpinBox()
        self.sp_span.setRange(4.0, 40.0)
        self.sp_span.setValue(self.params.support_pier_spacing_m)
        self.sp_span.setSuffix(" m")
        self.sp_span.valueChanged.connect(self._recalculate)
        g3.addWidget(self.sp_span, 0, 1)

        g3.addWidget(QLabel("Cradle Contact Arc:"), 1, 0)
        self.sp_arc = QDoubleSpinBox()
        self.sp_arc.setRange(60.0, 180.0)
        self.sp_arc.setValue(self.params.saddle_enclosure_angle_deg)
        self.sp_arc.setSuffix(" deg")
        self.sp_arc.valueChanged.connect(self._recalculate)
        g3.addWidget(self.sp_arc, 1, 1)
        lay2.addWidget(grp_supp)

        grp_rings = QGroupBox("Vacuum Anti-Ovalling Rings")
        g4 = QGridLayout(grp_rings)
        g4.addWidget(QLabel("Rings per Span:"), 0, 0)
        self.sp_num_rings = QSpinBox()
        self.sp_num_rings.setRange(0, 8)
        self.sp_num_rings.setValue(self.params.num_stiffener_rings_per_span)
        self.sp_num_rings.valueChanged.connect(self._recalculate)
        g4.addWidget(self.sp_num_rings, 0, 1)

        g4.addWidget(QLabel("Ring Flange Width:"), 1, 0)
        self.sp_ring_w = QDoubleSpinBox()
        self.sp_ring_w.setRange(50.0, 400.0)
        self.sp_ring_w.setValue(self.params.ring_stiffener_flange_width_mm)
        self.sp_ring_w.setSuffix(" mm")
        self.sp_ring_w.valueChanged.connect(self._recalculate)
        g4.addWidget(self.sp_ring_w, 1, 1)
        lay2.addWidget(grp_rings)
        lay2.addStretch()
        self.tabs.addTab(tab2, "Supports & Rings")

        # Tab 3: Expansion Slip Joint
        tab3 = QWidget()
        lay3 = QVBoxLayout(tab3)
        grp_sj = QGroupBox("Telescopic Packing Gland Joint")
        g5 = QGridLayout(grp_sj)
        g5.addWidget(QLabel("Joint Type:"), 0, 0)
        self.cb_sj = QComboBox()
        self.cb_sj.addItem("Telescopic Slip Joint", ExpansionJointType.PACKING_GLAND_SLIP_JOINT)
        self.cb_sj.addItem("Metal Bellows", ExpansionJointType.BELLOWS_METALLIC_EXPANSION)
        self.cb_sj.currentIndexChanged.connect(self._recalculate)
        g5.addWidget(self.cb_sj, 0, 1)

        g5.addWidget(QLabel("Stroke Travel Capacity:"), 1, 0)
        self.sp_stroke = QDoubleSpinBox()
        self.sp_stroke.setRange(50.0, 600.0)
        self.sp_stroke.setValue(self.params.slip_joint_travel_capacity_mm)
        self.sp_stroke.setSuffix(" mm")
        self.sp_stroke.valueChanged.connect(self._recalculate)
        g5.addWidget(self.sp_stroke, 1, 1)

        g5.addWidget(QLabel("Thermal Swing Delta T:"), 2, 0)
        self.sp_dtemp = QDoubleSpinBox()
        self.sp_dtemp.setRange(5.0, 100.0)
        self.sp_dtemp.setValue(self.params.temperature_range_delta_c)
        self.sp_dtemp.setSuffix(" \u00b0C")
        self.sp_dtemp.valueChanged.connect(self._recalculate)
        g5.addWidget(self.sp_dtemp, 2, 1)
        lay3.addWidget(grp_sj)
        lay3.addStretch()
        self.tabs.addTab(tab3, "Expansion Joint")

        split_layout.addWidget(self.tabs)

        # Right Panel: 2D Canvas + Analysis Report
        right_panel = QVBoxLayout()
        right_panel.setSpacing(8)

        self.preview_widget = HydroPenstockPreviewWidget(self)
        right_panel.addWidget(self.preview_widget, stretch=4)

        # Report Summary Box
        self.report_box = QGroupBox("USBR & AWWA M11 Engineering Analysis Report")
        rep_lay = QVBoxLayout(self.report_box)
        rep_lay.setContentsMargins(10, 8, 10, 8)

        self.lbl_report_status = QLabel("STATUS: CALCULATING...")
        self.lbl_report_status.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        rep_lay.addWidget(self.lbl_report_status)

        self.lbl_report_details = QLabel()
        self.lbl_report_details.setStyleSheet("font-family: 'Consolas', monospace; font-size: 10px; color: #cbd5e1;")
        self.lbl_report_details.setWordWrap(True)
        rep_lay.addWidget(self.lbl_report_details)

        right_panel.addWidget(self.report_box, stretch=3)
        split_layout.addLayout(right_panel, stretch=1)
        main_layout.addLayout(split_layout)

        # Bottom CAD Action Buttons
        btn_bar = QHBoxLayout()
        btn_bar.addStretch()

        btn_modify = QPushButton("Modify")
        btn_modify.clicked.connect(self._recalculate)
        btn_bar.addWidget(btn_modify)

        btn_apply = QPushButton("Apply")
        btn_apply.setObjectName("primaryBtn")
        btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(btn_apply)

        btn_ok = QPushButton("OK")
        btn_ok.setObjectName("primaryBtn")
        btn_ok.clicked.connect(self._on_apply)
        btn_bar.addWidget(btn_ok)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_bar.addWidget(btn_cancel)

        main_layout.addLayout(btn_bar)

    def _sync_params_from_ui(self):
        self.params.penstock_internal_dia_mm = self.sp_dia.value()
        self.params.shell_plate_thk_mm = self.sp_thk.value()
        self.params.penstock_total_length_m = self.sp_len.value()
        self.params.steel_grade = self.cb_grade.currentText()
        if "460" in self.params.steel_grade:
            self.params.steel_yield_mpa = 460.0
            self.params.steel_tensile_mpa = 550.0
        elif "355" in self.params.steel_grade:
            self.params.steel_yield_mpa = 355.0
            self.params.steel_tensile_mpa = 490.0
        elif "690" in self.params.steel_grade:
            self.params.steel_yield_mpa = 690.0
            self.params.steel_tensile_mpa = 770.0
        else:
            self.params.steel_yield_mpa = 260.0
            self.params.steel_tensile_mpa = 485.0

        self.params.static_water_head_m = self.sp_head.value()
        self.params.water_hammer_surge_pct = self.sp_surge.value()
        self.params.design_flow_discharge_m3_s = self.sp_flow.value()
        self.params.support_pier_spacing_m = self.sp_span.value()
        self.params.saddle_enclosure_angle_deg = self.sp_arc.value()
        self.params.num_stiffener_rings_per_span = self.sp_num_rings.value()
        self.params.ring_stiffener_flange_width_mm = self.sp_ring_w.value()
        self.params.expansion_joint_type = self.cb_sj.currentData()
        self.params.slip_joint_travel_capacity_mm = self.sp_stroke.value()
        self.params.temperature_range_delta_c = self.sp_dtemp.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = HydroPenstockEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 13px; font-weight: bold;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 13px; font-weight: bold;")

        details = (
            f"DESIGN HEAD & SURGE:        H_tot = {self.report.total_design_head_m:.1f} m (p = {self.report.design_internal_pressure_mpa:.2f} MPa, V_flow = {self.report.water_flow_velocity_m_s:.2f} m/s)\n"
            f"HOOP TENSILE STRESS:        sigma_h = {self.report.hoop_tensile_stress_mpa:.1f} MPa <= {self.report.allowable_hoop_stress_mpa:.1f} MPa (Ratio: {self.report.hoop_stress_ratio:.2f}, {'PASS' if self.report.hoop_stress_ok else 'FAIL'})\n"
            f"BEAM BENDING ON PIERS:      sigma_b = {self.report.midspan_beam_bending_stress_mpa:.1f} MPa (w = {self.report.self_weight_per_m_kn:.1f} kN/m, R_saddle = {self.report.saddle_reaction_load_kn:.1f} kN)\n"
            f"THERMAL EXPANSION SLIP:     Delta_L = {self.report.thermal_axial_expansion_mm:.1f} mm <= {self.params.slip_joint_travel_capacity_mm:.0f} mm (Stroke: {'PASS' if self.report.expansion_joint_stroke_ok else 'FAIL'})\n"
            f"VACUUM COLLAPSE RESISTANCE: P_crit = {self.report.critical_external_collapse_kpa:.1f} kPa >= 101.3 kPa (Vacuum: {'PASS' if self.report.external_buckling_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes[:4])
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.hydro_penstock_applied.emit({
            "name": self.params.name,
            "diameter_mm": self.params.penstock_internal_dia_mm,
            "total_length_m": self.params.penstock_total_length_m,
            "design_head_m": self.report.total_design_head_m if self.report else 0.0,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
