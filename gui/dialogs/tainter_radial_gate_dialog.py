"""
gui/dialogs/tainter_radial_gate_dialog.py

Interactive Tekla-Themed Dialog for Spillway Tainter / Radial Crest Gates & Trunnion Hubs
(Tekla Structures Component 1098 / DIN 19704 / USACE EM 1110-2-2101 Parity).
Features live 2D CAD elevation preview canvas, hydrostatic thrust vector through trunnion center,
trunnion pin 42CrMo4-QT double shear stress, radial strut arm Euler column buckling, and hoist pull.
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

from core.tainter_radial_gate_engine import (
    TainterRadialGateParameters, TainterRadialGateDesignReport,
    TainterRadialGateEngine, GateArmConfiguration, TrunnionBearingType
)


class TainterRadialGatePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the elevation profile of the radial gate, strut arms, and trunnion pin."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = TainterRadialGateParameters()
        self.report: Optional[TainterRadialGateDesignReport] = None
        self.setMinimumSize(540, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: TainterRadialGateParameters, report: TainterRadialGateDesignReport):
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

        cx_pin = w - 90
        cy_pin = h * 0.45

        # Concrete Spillway Crest Ogee profile
        painter.setPen(QPen(QColor("#475569"), 2, Qt.PenStyle.DashLine))
        p_ogee = QPainterPath()
        p_ogee.moveTo(30, cy_pin + 85)
        p_ogee.quadTo(cx_pin - 180, cy_pin + 85, cx_pin - 80, cy_pin + 115)
        painter.drawPath(p_ogee)

        # Reservoir Water fill (Upstream / Left)
        water_rect = QRectF(30, cy_pin - 40, cx_pin - 220, 125)
        painter.fillRect(water_rect, QColor(2, 132, 199, 45))
        painter.setPen(QPen(QColor("#38bdf8"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(30, cy_pin - 40, cx_pin - 220, cy_pin - 40)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#38bdf8"), 1))
        painter.drawText(40, cy_pin - 46, f"Reservoir WL (H={self.params.crest_water_head_m:.1f}m)")

        # Radial Curved Skin Plate Arc
        r_scale = 210.0
        r_arc = r_scale
        skin_left_x = cx_pin - r_arc
        skin_top_y = cy_pin - 75
        skin_bot_y = cy_pin + 85

        p_skin = QPainterPath()
        p_skin.moveTo(skin_left_x + 15, skin_top_y)
        p_skin.quadTo(skin_left_x - 5, cy_pin, skin_left_x + 20, skin_bot_y)
        painter.setPen(QPen(QColor("#0284c7"), 4))  # Thick curved skin plate
        painter.drawPath(p_skin)

        # Main Backing Girders
        painter.setPen(QPen(QColor("#ea580c"), 2))
        painter.setBrush(QBrush(QColor("#ea580c")))
        g1_pt = QPointF(skin_left_x + 10, skin_top_y + 35)
        g2_pt = QPointF(skin_left_x + 10, skin_bot_y - 35)
        painter.drawRect(QRectF(g1_pt.x(), g1_pt.y() - 6, 16, 12))
        painter.drawRect(QRectF(g2_pt.x(), g2_pt.y() - 6, 16, 12))

        # Radial Strut Arms (HEB 400 converging to Trunnion Pin)
        painter.setPen(QPen(QColor("#cbd5e1"), 3))
        painter.drawLine(g1_pt.x() + 16, g1_pt.y(), cx_pin - 10, cy_pin - 6)
        painter.drawLine(g2_pt.x() + 16, g2_pt.y(), cx_pin - 10, cy_pin + 6)

        # Diagonal K-brace between arms
        painter.setPen(QPen(QColor("#94a3b8"), 1, Qt.PenStyle.DashLine))
        painter.drawLine((g1_pt.x() + cx_pin) * 0.45, g1_pt.y() + 15, (g2_pt.x() + cx_pin) * 0.45, g2_pt.y() - 15)

        # Trunnion Casting Hub & Pivot Pin
        painter.setPen(QPen(QColor("#a855f7"), 2))
        painter.setBrush(QBrush(QColor("#581c87")))
        painter.drawEllipse(QPointF(cx_pin, cy_pin), 16, 16)
        # Inner alloy pin
        painter.setPen(QPen(QColor("#fbbf24"), 2))
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawEllipse(QPointF(cx_pin, cy_pin), 8, 8)

        # Hydrostatic Thrust Vector Arrow (Passes straight through pin)
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawLine(cx_pin - 65, cy_pin, cx_pin - 20, cy_pin)
        painter.drawLine(cx_pin - 28, cy_pin - 5, cx_pin - 20, cy_pin)
        painter.drawLine(cx_pin - 28, cy_pin + 5, cx_pin - 20, cy_pin)

        # Hoisting Wire Rope Line
        painter.setPen(QPen(QColor("#22c55e"), 2, Qt.PenStyle.DashDotLine))
        painter.drawLine(skin_left_x + 15, skin_top_y, skin_left_x + 15, skin_top_y - 45)

        # Dimensions & Text
        painter.setPen(QPen(QColor("#38bdf8"), 1))
        painter.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        painter.drawText(skin_left_x - 30, skin_top_y - 10, f"R={self.params.skin_plate_radius_m:.1f}m (W={self.params.gate_clear_width_m:.1f}m)")
        painter.drawText(cx_pin - 35, cy_pin + 35, f"\u00d8{self.params.trunnion_pin_dia_mm:.0f}mm PIN")
        painter.drawText(cx_pin - 110, cy_pin - 12, f"F_thrust={self.report.total_design_thrust_kn:.0f}kN")
        painter.drawText(skin_left_x - 40, skin_top_y - 50, f"HOIST: {self.report.operating_hoist_capacity_kn:.0f} kN")

        # Top Badge Status
        ok = self.report.is_overall_ok
        status_color = QColor("#22c55e") if ok else QColor("#ef4444")
        painter.setPen(QPen(status_color, 1))
        painter.setBrush(QBrush(QColor(status_color.red(), status_color.green(), status_color.blue(), 35)))
        badge_rect = QRectF(w - 240, 12, 225, 26)
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_txt = f"TAINTER GATE: {'ADEQUATE' if ok else 'REVISE'}"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, status_txt)

        painter.end()


class TainterRadialGateDialog(QDialog):
    """Tekla-Themed CAD Dialog for Component 1098 Spillway Tainter / Radial Crest Gates."""

    tainter_radial_gate_applied = Signal(dict)

    def __init__(self, params: Optional[TainterRadialGateParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or TainterRadialGateParameters()
        self.report: Optional[TainterRadialGateDesignReport] = None

        self.setWindowTitle("Spillway Tainter / Radial Crest Gate & Trunnion Hub (1098) - Tekla Structures")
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
        title_lbl = QLabel("Spillway Tainter / Radial Crest Gate & Trunnion Hub Assembly (Tekla 1098)")
        title_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #f8fafc;")
        sub_lbl = QLabel("DIN 19704 & USACE EM 1110-2-2101 Hydrostatic Thrust, Trunnion Pin Shear, Strut Arm Euler Buckling & Hoist Pull")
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

        # Tab 1: Crest Bay & Water Head
        tab1 = QWidget()
        lay1 = QVBoxLayout(tab1)
        grp_bay = QGroupBox("Spillway Bay Geometry")
        g1 = QGridLayout(grp_bay)
        g1.addWidget(QLabel("Clear Bay Width W:"), 0, 0)
        self.sp_width = QDoubleSpinBox()
        self.sp_width.setRange(2.0, 30.0)
        self.sp_width.setValue(self.params.gate_clear_width_m)
        self.sp_width.setSuffix(" m")
        self.sp_width.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_width, 0, 1)

        g1.addWidget(QLabel("Crest Water Head H_w:"), 1, 0)
        self.sp_head = QDoubleSpinBox()
        self.sp_head.setRange(1.0, 25.0)
        self.sp_head.setValue(self.params.crest_water_head_m)
        self.sp_head.setSuffix(" m")
        self.sp_head.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_head, 1, 1)

        g1.addWidget(QLabel("Skin Plate Radius R:"), 2, 0)
        self.sp_radius = QDoubleSpinBox()
        self.sp_radius.setRange(2.0, 35.0)
        self.sp_radius.setValue(self.params.skin_plate_radius_m)
        self.sp_radius.setSuffix(" m")
        self.sp_radius.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_radius, 2, 1)

        g1.addWidget(QLabel("Skin Plate Thk:"), 3, 0)
        self.sp_thk = QDoubleSpinBox()
        self.sp_thk.setRange(8.0, 60.0)
        self.sp_thk.setValue(self.params.skin_plate_thk_mm)
        self.sp_thk.setSuffix(" mm")
        self.sp_thk.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_thk, 3, 1)

        g1.addWidget(QLabel("Steel Grade:"), 4, 0)
        self.cb_grade = QComboBox()
        self.cb_grade.addItems(["S355J2W", "S355J2", "S460ML", "ASTM A588"])
        self.cb_grade.setCurrentText(self.params.steel_grade)
        self.cb_grade.currentTextChanged.connect(self._recalculate)
        g1.addWidget(self.cb_grade, 4, 1)
        lay1.addWidget(grp_bay)
        lay1.addStretch()
        self.tabs.addTab(tab1, "Bay & Water Head")

        # Tab 2: Trunnion Assembly & Arms
        tab2 = QWidget()
        lay2 = QVBoxLayout(tab2)
        grp_trunnion = QGroupBox("Trunnion Hub & Pin")
        g2 = QGridLayout(grp_trunnion)
        g2.addWidget(QLabel("Trunnion Pin Dia:"), 0, 0)
        self.sp_pin = QDoubleSpinBox()
        self.sp_pin.setRange(100.0, 600.0)
        self.sp_pin.setValue(self.params.trunnion_pin_dia_mm)
        self.sp_pin.setSuffix(" mm")
        self.sp_pin.valueChanged.connect(self._recalculate)
        g2.addWidget(self.sp_pin, 0, 1)

        g2.addWidget(QLabel("Pin Material:"), 1, 0)
        self.cb_pin_mat = QComboBox()
        self.cb_pin_mat.addItems(["42CrMo4-QT (Fy=650)", "34CrNiMo6 (Fy=800)", "AISI 4140 (Fy=600)"])
        self.cb_pin_mat.currentIndexChanged.connect(self._recalculate)
        g2.addWidget(self.cb_pin_mat, 1, 1)

        g2.addWidget(QLabel("Bearing Type:"), 2, 0)
        self.cb_bearing = QComboBox()
        self.cb_bearing.addItem("Spherical Roller", TrunnionBearingType.SELF_ALIGNING_SPHERICAL_ROLLER)
        self.cb_bearing.addItem("Aluminum Bronze", TrunnionBearingType.GREASED_ALUMINUM_BRONZE_BUSHING)
        self.cb_bearing.currentIndexChanged.connect(self._recalculate)
        g2.addWidget(self.cb_bearing, 2, 1)
        lay2.addWidget(grp_trunnion)

        grp_strut = QGroupBox("Radial Strut Arms")
        g3 = QGridLayout(grp_strut)
        g3.addWidget(QLabel("Strut Arm Profile:"), 0, 0)
        self.ed_strut_prof = QLineEdit(self.params.strut_arm_profile)
        self.ed_strut_prof.textChanged.connect(self._recalculate)
        g3.addWidget(self.ed_strut_prof, 0, 1)

        g3.addWidget(QLabel("Total Strut Arms:"), 1, 0)
        self.sp_num_arms = QSpinBox()
        self.sp_num_arms.setRange(2, 8)
        self.sp_num_arms.setValue(self.params.num_radial_strut_arms)
        self.sp_num_arms.valueChanged.connect(self._recalculate)
        g3.addWidget(self.sp_num_arms, 1, 1)
        lay2.addWidget(grp_strut)
        lay2.addStretch()
        self.tabs.addTab(tab2, "Trunnion & Arms")

        split_layout.addWidget(self.tabs)

        # Right Panel: 2D Canvas + Analysis Report
        right_panel = QVBoxLayout()
        right_panel.setSpacing(8)

        self.preview_widget = TainterRadialGatePreviewWidget(self)
        right_panel.addWidget(self.preview_widget, stretch=4)

        self.report_box = QGroupBox("DIN 19704 & USACE Engineering Report")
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

        # Bottom Buttons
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
        self.params.gate_clear_width_m = self.sp_width.value()
        self.params.crest_water_head_m = self.sp_head.value()
        self.params.skin_plate_radius_m = self.sp_radius.value()
        self.params.skin_plate_thk_mm = self.sp_thk.value()
        self.params.steel_grade = self.cb_grade.currentText()
        self.params.trunnion_pin_dia_mm = self.sp_pin.value()
        self.params.strut_arm_profile = self.ed_strut_prof.text()
        self.params.num_radial_strut_arms = self.sp_num_arms.value()
        self.params.bearing_type = self.cb_bearing.currentData()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = TainterRadialGateEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 13px; font-weight: bold;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 13px; font-weight: bold;")

        details = (
            f"DESIGN HYDROSTATIC THRUST:  F_thrust = {self.report.total_design_thrust_kn:.1f} kN (Per Pier: R = {self.report.single_trunnion_reaction_kn:.1f} kN)\n"
            f"TRUNNION PIN DOUBLE SHEAR:  tau = {self.report.trunnion_pin_double_shear_stress_mpa:.1f} MPa <= {self.params.trunnion_pin_yield_mpa * 0.40:.1f} MPa ({'PASS' if self.report.trunnion_pin_shear_ok else 'FAIL'})\n"
            f"RADIAL STRUT ARM BUCKLING:  N_arm = {self.report.strut_axial_compression_kn:.1f} kN / Cap = {self.report.strut_euler_buckling_capacity_kn:.1f} kN (Ratio: {self.report.strut_buckling_ratio:.2f}, {'PASS' if self.report.strut_buckling_ok else 'FAIL'})\n"
            f"SKIN PLATE BENDING STRESS:  sigma_b = {self.report.skin_plate_bending_stress_mpa:.1f} MPa <= {self.params.steel_yield_mpa * 0.67:.1f} MPa ({'PASS' if self.report.skin_plate_stress_ok else 'FAIL'})\n"
            f"OPERATING HOIST PULL:       F_hoist = {self.report.operating_hoist_capacity_kn:.1f} kN (Torque: M_f = {self.report.trunnion_friction_moment_knm:.1f} kNm)\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes[:4])
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.tainter_radial_gate_applied.emit({
            "name": self.params.name,
            "width_m": self.params.gate_clear_width_m,
            "head_m": self.params.crest_water_head_m,
            "thrust_kn": self.report.total_design_thrust_kn if self.report else 0.0,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
