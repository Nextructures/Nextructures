"""
gui/dialogs/penstock_bifurcation_dialog.py

Interactive Tekla-Themed Dialog for Penstock Wye Bifurcations & Internal Sickle Beams
(Tekla Structures Component 1096 / Escher Wyss Theory / AWWA M11 / USBR Parity).
Features live 2D CAD plan preview canvas, crotch hydrostatic splitting force F_split,
curved sickle beam direct tension and bending stresses, and hydraulic minor head loss checks.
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

from core.penstock_bifurcation_engine import (
    PenstockBifurcationParameters, PenstockBifurcationDesignReport,
    PenstockBifurcationEngine, BifurcationType, ReinforcementStiffenerType
)


class PenstockBifurcationPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the plan view of the wye bifurcation and internal sickle beam."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = PenstockBifurcationParameters()
        self.report: Optional[PenstockBifurcationDesignReport] = None
        self.setMinimumSize(540, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: PenstockBifurcationParameters, report: PenstockBifurcationDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#0d1117"))

        # CAD grid
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        cx = w * 0.40
        cy = h * 0.50

        # Draw Wye Bifurcation Plan Geometry
        inlet_w = 60
        inlet_len = 110
        theta_rad = math.radians(self.params.bifurcation_deflection_angle_deg / 2.0)

        # 1. Main Inlet Pipe (Left)
        p_inlet = QPainterPath()
        p_inlet.moveTo(cx - inlet_len, cy - inlet_w/2)
        p_inlet.lineTo(cx, cy - inlet_w/2)
        p_inlet.lineTo(cx, cy + inlet_w/2)
        p_inlet.lineTo(cx - inlet_len, cy + inlet_w/2)
        p_inlet.closeSubpath()

        painter.setPen(QPen(QColor("#ea580c"), 2))
        painter.setBrush(QBrush(QColor(234, 88, 12, 45)))
        painter.drawPath(p_inlet)

        # 2. Branch 1 (Top angled)
        b_len = 130
        b_w = 44
        b1_dx = b_len * math.cos(theta_rad)
        b1_dy = b_len * math.sin(theta_rad)

        p_b1 = QPainterPath()
        p_b1.moveTo(cx, cy - inlet_w/2)
        p_b1.lineTo(cx + b1_dx, cy - inlet_w/2 - b1_dy)
        p_b1.lineTo(cx + b1_dx + b_w * math.sin(theta_rad), cy - inlet_w/2 - b1_dy + b_w * math.cos(theta_rad))
        p_b1.lineTo(cx + 35, cy)
        p_b1.closeSubpath()
        painter.drawPath(p_b1)

        # 3. Branch 2 (Bottom angled)
        p_b2 = QPainterPath()
        p_b2.moveTo(cx, cy + inlet_w/2)
        p_b2.lineTo(cx + b1_dx, cy + inlet_w/2 + b1_dy)
        p_b2.lineTo(cx + b1_dx + b_w * math.sin(theta_rad), cy + inlet_w/2 + b1_dy - b_w * math.cos(theta_rad))
        p_b2.lineTo(cx + 35, cy)
        p_b2.closeSubpath()
        painter.drawPath(p_b2)

        # 4. Internal Curved Sickle Beam (Crotch Heart)
        painter.setPen(QPen(QColor("#eab308"), 3))  # Yellow sickle
        painter.setBrush(QBrush(QColor(234, 179, 8, 80)))
        p_sickle = QPainterPath()
        p_sickle.moveTo(cx + 15, cy - 22)
        p_sickle.cubicTo(cx + 42, cy - 10, cx + 42, cy + 10, cx + 15, cy + 22)
        p_sickle.cubicTo(cx + 28, cy + 8, cx + 28, cy - 8, cx + 15, cy - 22)
        painter.drawPath(p_sickle)

        # 5. Splitter Fairing Nose
        if self.params.has_splitter_nose_fairing:
            painter.setPen(QPen(QColor("#38bdf8"), 2))
            painter.setBrush(QBrush(QColor("#0284c7")))
            p_nose = QPainterPath()
            p_nose.moveTo(cx + 10, cy)
            p_nose.lineTo(cx + 22, cy - 8)
            p_nose.lineTo(cx + 22, cy + 8)
            p_nose.closeSubpath()
            painter.drawPath(p_nose)

        # Splitting Force Arrows in Crotch
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawLine(cx + 32, cy - 6, cx + 32, cy - 26)
        painter.drawLine(cx + 28, cy - 20, cx + 32, cy - 26)
        painter.drawLine(cx + 36, cy - 20, cx + 32, cy - 26)
        painter.drawLine(cx + 32, cy + 6, cx + 32, cy + 26)
        painter.drawLine(cx + 28, cy + 20, cx + 32, cy + 26)
        painter.drawLine(cx + 36, cy + 20, cx + 32, cy + 26)

        # Overlay HUD Dimension Callouts
        painter.setPen(QPen(QColor("#38bdf8"), 1))
        painter.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        painter.drawText(cx - 100, cy - inlet_w/2 - 10, f"INLET: \u00d8{self.params.inlet_main_dia_mm:.0f}mm")
        painter.drawText(cx + b1_dx - 30, cy - b1_dy - 25, f"BRANCH 1: \u00d8{self.params.branch_1_dia_mm:.0f}mm ({self.params.bifurcation_deflection_angle_deg/2:.0f}\u00b0)")
        painter.drawText(cx + b1_dx - 30, cy + b1_dy + 35, f"BRANCH 2: \u00d8{self.params.branch_2_dia_mm:.0f}mm")
        painter.drawText(cx + 45, cy + 4, f"F_split = {self.report.total_crotch_splitting_force_kn:.0f} kN")

        # Top Badge Status
        ok = self.report.is_overall_ok
        status_color = QColor("#22c55e") if ok else QColor("#ef4444")
        painter.setPen(QPen(status_color, 1))
        painter.setBrush(QBrush(QColor(status_color.red(), status_color.green(), status_color.blue(), 35)))
        badge_rect = QRectF(w - 240, 12, 225, 26)
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_txt = f"SICKLE RATIO: {self.report.sickle_stress_ratio:.2f} (p={self.params.design_internal_pressure_mpa:.2f} MPa)"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, status_txt)

        painter.end()


class PenstockBifurcationDialog(QDialog):
    """Tekla-Themed CAD Dialog for Component 1096 Penstock Wye Bifurcation & Sickle Beam."""

    penstock_bifurcation_applied = Signal(dict)

    def __init__(self, params: Optional[PenstockBifurcationParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or PenstockBifurcationParameters()
        self.report: Optional[PenstockBifurcationDesignReport] = None

        self.setWindowTitle("Penstock Wye Bifurcation Branch & Sickle Beam (1096) - Tekla Structures")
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
        title_icon = QLabel("\U0001f531")
        title_icon.setStyleSheet("font-size: 24px;")
        header.addWidget(title_icon)

        title_col = QVBoxLayout()
        title_lbl = QLabel("Penstock Wye Bifurcation Branch & Internal Sickle Beam (Tekla 1096)")
        title_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #f8fafc;")
        sub_lbl = QLabel("Escher Wyss Equilibrium, Crotch Hydrostatic Splitting Force, Sickle Bending & Knuckle Stresses")
        sub_lbl.setStyleSheet("font-size: 10px; color: #94a3b8;")
        title_col.addWidget(title_lbl)
        title_col.addWidget(sub_lbl)
        header.addLayout(title_col)
        header.addStretch()
        main_layout.addLayout(header)

        # Split: Parameters on Left, Live 2D Canvas on Right
        split_layout = QHBoxLayout()
        split_layout.setSpacing(12)

        self.tabs = QTabWidget()
        self.tabs.setFixedWidth(460)

        # Tab 1: Pipe Diameters & Pressure
        tab1 = QWidget()
        lay1 = QVBoxLayout(tab1)
        grp_diam = QGroupBox("Penstock & Branch Diameters")
        g1 = QGridLayout(grp_diam)
        g1.addWidget(QLabel("Inlet Main Dia D_0:"), 0, 0)
        self.sp_d0 = QDoubleSpinBox()
        self.sp_d0.setRange(500.0, 6000.0)
        self.sp_d0.setValue(self.params.inlet_main_dia_mm)
        self.sp_d0.setSuffix(" mm")
        self.sp_d0.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_d0, 0, 1)

        g1.addWidget(QLabel("Inlet Shell Thk:"), 1, 0)
        self.sp_t0 = QDoubleSpinBox()
        self.sp_t0.setRange(8.0, 100.0)
        self.sp_t0.setValue(self.params.inlet_shell_thk_mm)
        self.sp_t0.setSuffix(" mm")
        self.sp_t0.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_t0, 1, 1)

        g1.addWidget(QLabel("Branch 1 & 2 Dia:"), 2, 0)
        self.sp_d1 = QDoubleSpinBox()
        self.sp_d1.setRange(400.0, 5000.0)
        self.sp_d1.setValue(self.params.branch_1_dia_mm)
        self.sp_d1.setSuffix(" mm")
        self.sp_d1.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_d1, 2, 1)

        g1.addWidget(QLabel("Branch Shell Thk:"), 3, 0)
        self.sp_t1 = QDoubleSpinBox()
        self.sp_t1.setRange(8.0, 80.0)
        self.sp_t1.setValue(self.params.branch_shell_thk_mm)
        self.sp_t1.setSuffix(" mm")
        self.sp_t1.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_t1, 3, 1)

        g1.addWidget(QLabel("Deflection Angle 2*\u03b8:"), 4, 0)
        self.sp_ang = QDoubleSpinBox()
        self.sp_ang.setRange(30.0, 90.0)
        self.sp_ang.setValue(self.params.bifurcation_deflection_angle_deg)
        self.sp_ang.setSuffix(" deg")
        self.sp_ang.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_ang, 4, 1)
        lay1.addWidget(grp_diam)

        grp_press = QGroupBox("Design Hydrostatic Pressure")
        g2 = QGridLayout(grp_press)
        g2.addWidget(QLabel("Internal Pressure p:"), 0, 0)
        self.sp_press = QDoubleSpinBox()
        self.sp_press.setRange(0.5, 25.0)
        self.sp_press.setValue(self.params.design_internal_pressure_mpa)
        self.sp_press.setSuffix(" MPa")
        self.sp_press.valueChanged.connect(self._recalculate)
        g2.addWidget(self.sp_press, 0, 1)

        g2.addWidget(QLabel("Steel Grade:"), 1, 0)
        self.cb_grade = QComboBox()
        self.cb_grade.addItems(["S460ML", "S355J2", "S690QL", "ASTM A516-70"])
        self.cb_grade.setCurrentText(self.params.steel_grade)
        self.cb_grade.currentTextChanged.connect(self._recalculate)
        g2.addWidget(self.cb_grade, 1, 1)
        lay1.addWidget(grp_press)
        lay1.addStretch()
        self.tabs.addTab(tab1, "Pipes & Pressure")

        # Tab 2: Crotch Sickle Beam Reinforcement
        tab2 = QWidget()
        lay2 = QVBoxLayout(tab2)
        grp_sickle = QGroupBox("Escher Wyss Sickle Plate")
        g3 = QGridLayout(grp_sickle)
        g3.addWidget(QLabel("Sickle Radial Depth h:"), 0, 0)
        self.sp_sickle_d = QDoubleSpinBox()
        self.sp_sickle_d.setRange(200.0, 2000.0)
        self.sp_sickle_d.setValue(self.params.sickle_web_depth_mm)
        self.sp_sickle_d.setSuffix(" mm")
        self.sp_sickle_d.valueChanged.connect(self._recalculate)
        g3.addWidget(self.sp_sickle_d, 0, 1)

        g3.addWidget(QLabel("Sickle Plate Thk t:"), 1, 0)
        self.sp_sickle_t = QDoubleSpinBox()
        self.sp_sickle_t.setRange(20.0, 200.0)
        self.sp_sickle_t.setValue(self.params.sickle_plate_thk_mm)
        self.sp_sickle_t.setSuffix(" mm")
        self.sp_sickle_t.valueChanged.connect(self._recalculate)
        g3.addWidget(self.sp_sickle_t, 1, 1)

        g3.addWidget(QLabel("Crotch Knuckle Radius:"), 2, 0)
        self.sp_knuckle = QDoubleSpinBox()
        self.sp_knuckle.setRange(100.0, 800.0)
        self.sp_knuckle.setValue(self.params.crotch_knuckle_radius_mm)
        self.sp_knuckle.setSuffix(" mm")
        self.sp_knuckle.valueChanged.connect(self._recalculate)
        g3.addWidget(self.sp_knuckle, 2, 1)

        self.chk_fairing = QCheckBox("Hydrodynamic Splitter Nose Fairing")
        self.chk_fairing.setChecked(self.params.has_splitter_nose_fairing)
        self.chk_fairing.stateChanged.connect(self._recalculate)
        g3.addWidget(self.chk_fairing, 3, 0, 1, 2)
        lay2.addWidget(grp_sickle)
        lay2.addStretch()
        self.tabs.addTab(tab2, "Sickle Beam")

        split_layout.addWidget(self.tabs)

        # Right Panel: 2D Canvas + Analysis Report
        right_panel = QVBoxLayout()
        right_panel.setSpacing(8)

        self.preview_widget = PenstockBifurcationPreviewWidget(self)
        right_panel.addWidget(self.preview_widget, stretch=4)

        # Report Summary Box
        self.report_box = QGroupBox("Escher Wyss & AWWA M11 Crotch Analysis Report")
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

        # Bottom Action Buttons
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
        self.params.inlet_main_dia_mm = self.sp_d0.value()
        self.params.inlet_shell_thk_mm = self.sp_t0.value()
        self.params.branch_1_dia_mm = self.sp_d1.value()
        self.params.branch_2_dia_mm = self.sp_d1.value()
        self.params.branch_shell_thk_mm = self.sp_t1.value()
        self.params.bifurcation_deflection_angle_deg = self.sp_ang.value()
        self.params.design_internal_pressure_mpa = self.sp_press.value()
        self.params.steel_grade = self.cb_grade.currentText()
        if "460" in self.params.steel_grade:
            self.params.steel_yield_mpa = 460.0
        elif "355" in self.params.steel_grade:
            self.params.steel_yield_mpa = 355.0
        elif "690" in self.params.steel_grade:
            self.params.steel_yield_mpa = 690.0
        else:
            self.params.steel_yield_mpa = 260.0

        self.params.sickle_web_depth_mm = self.sp_sickle_d.value()
        self.params.sickle_plate_thk_mm = self.sp_sickle_t.value()
        self.params.crotch_knuckle_radius_mm = self.sp_knuckle.value()
        self.params.has_splitter_nose_fairing = self.chk_fairing.isChecked()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = PenstockBifurcationEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 13px; font-weight: bold;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 13px; font-weight: bold;")

        details = (
            f"SPLITTING FORCE F_split:    {self.report.total_crotch_splitting_force_kn:.1f} kN (Projected Crotch Area: {self.report.crotch_splitting_area_m2:.2f} m2 at {self.params.design_internal_pressure_mpa:.2f} MPa)\n"
            f"SICKLE BEAM STRESS:         sigma = {self.report.sickle_combined_stress_mpa:.1f} MPa <= {self.report.allowable_sickle_stress_mpa:.1f} MPa (Ratio: {self.report.sickle_stress_ratio:.2f}, {'PASS' if self.report.sickle_stress_ok else 'FAIL'})\n"
            f"  * Direct Tension:         N = {self.report.sickle_direct_tension_kn:.1f} kN | Bending Moment: M = {self.report.sickle_bending_moment_knm:.1f} kNm\n"
            f"BRANCH SHELL HOOP STRESS:   sigma_h = {self.report.branch_hoop_stress_mpa:.1f} MPa <= {self.report.allowable_branch_stress_mpa:.1f} MPa (Ratio: {self.report.branch_hoop_stress_ratio:.2f}, {'PASS' if self.report.branch_hoop_ok else 'FAIL'})\n"
            f"HYDRAULIC HEAD LOSS:        h_L = {self.report.hydraulic_head_loss_m:.3f} m (Loss Coeff xi = {self.report.head_loss_coefficient:.2f})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes[:4])
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.penstock_bifurcation_applied.emit({
            "name": self.params.name,
            "inlet_dia_mm": self.params.inlet_main_dia_mm,
            "branch_dia_mm": self.params.branch_1_dia_mm,
            "total_splitting_force_kn": self.report.total_crotch_splitting_force_kn if self.report else 0.0,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
