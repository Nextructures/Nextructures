"""
gui/dialogs/roller_gate_dialog.py

Interactive Tekla-Themed Dialog for Vertical Lift Roller Sluice Gates & Wheel Carriages
(Tekla Structures Macro S87 / DIN 19704 / USACE EM 1110-2-2607 Parity).
Features live 2D CAD cross-section preview canvas, hydrostatic thrust distribution across wheels,
Hertzian contact stress on track rail, wheel axle double shear, and hydrodynamic downpull hoist pull.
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

from core.roller_gate_engine import (
    RollerGateParameters, RollerGateDesignReport,
    RollerGateEngine, RollerCarriageType, BottomLipProfile
)


class RollerGatePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the elevation profile of the vertical roller gate, girders, and wheels."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = RollerGateParameters()
        self.report: Optional[RollerGateDesignReport] = None
        self.setMinimumSize(540, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: RollerGateParameters, report: RollerGateDesignReport):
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

        cx_gate = w * 0.45
        cy_bot = h * 0.85
        gate_h_px = 160.0
        cy_top = cy_bot - gate_h_px

        # Sluice Concrete Intake Chamber & Floor Sill
        painter.setPen(QPen(QColor("#475569"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(30, cy_bot, w - 30, cy_bot)
        # Stainless Steel Guide Track Rail (Right side)
        rail_x = cx_gate + 70
        painter.setPen(QPen(QColor("#94a3b8"), 3))
        painter.drawLine(rail_x, 30, rail_x, cy_bot)

        # Reservoir Water fill (Left / Upstream)
        h_water_px = gate_h_px * (self.params.operating_water_head_m / max(1.0, self.params.gate_leaf_height_m))
        water_top_y = cy_bot - h_water_px
        water_rect = QRectF(30, water_top_y, cx_gate - 30, h_water_px)
        painter.fillRect(water_rect, QColor(2, 132, 199, 45))
        painter.setPen(QPen(QColor("#38bdf8"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(30, water_top_y, cx_gate, water_top_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#38bdf8"), 1))
        painter.drawText(40, water_top_y - 8, f"Head H_w = {self.params.operating_water_head_m:.1f}m")

        # Planar Vertical Steel Skin Plate
        painter.setPen(QPen(QColor("#0284c7"), 3))
        painter.drawLine(cx_gate, cy_top, cx_gate, cy_bot)

        # 4 Horizontal Backing Wide-Flange Girders
        painter.setPen(QPen(QColor("#ea580c"), 2))
        painter.setBrush(QBrush(QColor("#ea580c")))
        for g_rel in [0.15, 0.40, 0.65, 0.90]:
            gy = cy_bot - gate_h_px * g_rel
            painter.drawRect(QRectF(cx_gate + 3, gy - 6, 26, 12))

        # End Diaphragm framing to Wheel Carriage
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.drawLine(cx_gate + 29, cy_top + 10, cx_gate + 50, cy_top + 10)
        painter.drawLine(cx_gate + 29, cy_bot - 10, cx_gate + 50, cy_bot - 10)
        painter.drawLine(cx_gate + 50, cy_top + 10, cx_gate + 50, cy_bot - 10)

        # Wheel Carriage Assemblies (Forged Steel Flanged Wheels)
        num_wheels = self.params.num_wheels_per_side
        wheel_step = (gate_h_px - 30) / max(1, num_wheels - 1)
        for i in range(num_wheels):
            wy = cy_top + 15 + i * wheel_step
            # Wheel Circle
            painter.setPen(QPen(QColor("#fbbf24"), 2))
            painter.setBrush(QBrush(QColor("#d97706")))
            painter.drawEllipse(QPointF(rail_x - 10, wy), 11, 11)
            # Axle Pin
            painter.setPen(QPen(QColor("#f8fafc"), 1))
            painter.setBrush(QBrush(QColor("#1e293b")))
            painter.drawEllipse(QPointF(rail_x - 10, wy), 4, 4)

        # Bottom Aerated Knife-Edge Lip
        painter.setPen(QPen(QColor("#ec4899"), 2))
        p_lip = QPainterPath()
        p_lip.moveTo(cx_gate, cy_bot)
        p_lip.lineTo(cx_gate - 12, cy_bot - 10)
        p_lip.lineTo(cx_gate, cy_bot - 10)
        p_lip.closeSubpath()
        painter.drawPath(p_lip)

        # Top Hoist Cable
        painter.setPen(QPen(QColor("#22c55e"), 2, Qt.PenStyle.DashDotLine))
        painter.drawLine(cx_gate + 15, cy_top, cx_gate + 15, cy_top - 40)

        # Overlay HUD Dimension Callouts
        painter.setPen(QPen(QColor("#38bdf8"), 1))
        painter.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        painter.drawText(cx_gate - 120, cy_top + 30, f"SPAN W = {self.params.sluice_clear_span_m:.1f}m")
        painter.drawText(cx_gate - 120, cy_top + 45, f"LEAF H = {self.params.gate_leaf_height_m:.1f}m")
        painter.drawText(rail_x + 10, cy_top + 40, f"TRACK: {self.params.track_rail_profile}")
        painter.drawText(rail_x + 10, cy_top + 60, f"HERTZ: {self.report.hertzian_contact_stress_mpa:.0f} MPa")
        painter.drawText(rail_x + 10, cy_top + 80, f"R_wheel: {self.report.single_wheel_reaction_kn:.1f} kN")
        painter.drawText(cx_gate - 20, cy_top - 46, f"HOIST: {self.report.operating_hoist_capacity_kn:.0f} kN")

        # Top Badge Status
        ok = self.report.is_overall_ok
        status_color = QColor("#22c55e") if ok else QColor("#ef4444")
        painter.setPen(QPen(status_color, 1))
        painter.setBrush(QBrush(QColor(status_color.red(), status_color.green(), status_color.blue(), 35)))
        badge_rect = QRectF(w - 240, 12, 225, 26)
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_txt = f"ROLLER GATE: {'ADEQUATE' if ok else 'REVISE'}"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, status_txt)

        painter.end()


class RollerGateDialog(QDialog):
    """Tekla-Themed CAD Dialog for Macro S87 Vertical Lift Roller Sluice Gates."""

    roller_gate_applied = Signal(dict)

    def __init__(self, params: Optional[RollerGateParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or RollerGateParameters()
        self.report: Optional[RollerGateDesignReport] = None

        self.setWindowTitle("Vertical Lift Roller Sluice Gate & Wheel Carriages (S87) - Tekla Structures")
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
        title_icon = QLabel("\U0001f6aa")
        title_icon.setStyleSheet("font-size: 24px;")
        header.addWidget(title_icon)

        title_col = QVBoxLayout()
        title_lbl = QLabel("Vertical Lift Roller Sluice Gate & Wheel Carriages (Tekla S87)")
        title_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #f8fafc;")
        sub_lbl = QLabel("DIN 19704 & USACE EM 1110-2-2607 Hydrostatic Thrust, Hertz Contact Stress, Wheel Axle Shear & Downpull")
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

        # Tab 1: Sluice Bay & Water Head
        tab1 = QWidget()
        lay1 = QVBoxLayout(tab1)
        grp_bay = QGroupBox("Sluice Intake Geometry")
        g1 = QGridLayout(grp_bay)
        g1.addWidget(QLabel("Clear Sluice Span W:"), 0, 0)
        self.sp_span = QDoubleSpinBox()
        self.sp_span.setRange(2.0, 25.0)
        self.sp_span.setValue(self.params.sluice_clear_span_m)
        self.sp_span.setSuffix(" m")
        self.sp_span.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_span, 0, 1)

        g1.addWidget(QLabel("Leaf Height H_leaf:"), 1, 0)
        self.sp_height = QDoubleSpinBox()
        self.sp_height.setRange(2.0, 20.0)
        self.sp_height.setValue(self.params.gate_leaf_height_m)
        self.sp_height.setSuffix(" m")
        self.sp_height.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_height, 1, 1)

        g1.addWidget(QLabel("Operating Water Head:"), 2, 0)
        self.sp_head = QDoubleSpinBox()
        self.sp_head.setRange(1.0, 25.0)
        self.sp_head.setValue(self.params.operating_water_head_m)
        self.sp_head.setSuffix(" m")
        self.sp_head.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_head, 2, 1)

        g1.addWidget(QLabel("Skin Plate Thk:"), 3, 0)
        self.sp_thk = QDoubleSpinBox()
        self.sp_thk.setRange(8.0, 50.0)
        self.sp_thk.setValue(self.params.skin_plate_thk_mm)
        self.sp_thk.setSuffix(" mm")
        self.sp_thk.valueChanged.connect(self._recalculate)
        g1.addWidget(self.sp_thk, 3, 1)

        g1.addWidget(QLabel("Steel Grade:"), 4, 0)
        self.cb_grade = QComboBox()
        self.cb_grade.addItems(["S355J2", "S460ML", "S275JR", "ASTM A36"])
        self.cb_grade.setCurrentText(self.params.steel_grade)
        self.cb_grade.currentTextChanged.connect(self._recalculate)
        g1.addWidget(self.cb_grade, 4, 1)
        lay1.addWidget(grp_bay)
        lay1.addStretch()
        self.tabs.addTab(tab1, "Span & Head")

        # Tab 2: Wheels & Track Rail
        tab2 = QWidget()
        lay2 = QVBoxLayout(tab2)
        grp_wheels = QGroupBox("Forged Wheel Carriages")
        g2 = QGridLayout(grp_wheels)
        g2.addWidget(QLabel("Wheels per Side:"), 0, 0)
        self.sp_num_w = QSpinBox()
        self.sp_num_w.setRange(2, 8)
        self.sp_num_w.setValue(self.params.num_wheels_per_side)
        self.sp_num_w.valueChanged.connect(self._recalculate)
        g2.addWidget(self.sp_num_w, 0, 1)

        g2.addWidget(QLabel("Wheel Tread Dia:"), 1, 0)
        self.sp_wdia = QDoubleSpinBox()
        self.sp_wdia.setRange(300.0, 1000.0)
        self.sp_wdia.setValue(self.params.wheel_tread_dia_mm)
        self.sp_wdia.setSuffix(" mm")
        self.sp_wdia.valueChanged.connect(self._recalculate)
        g2.addWidget(self.sp_wdia, 1, 1)

        g2.addWidget(QLabel("Wheel Rim Width b:"), 2, 0)
        self.sp_rim = QDoubleSpinBox()
        self.sp_rim.setRange(60.0, 250.0)
        self.sp_rim.setValue(self.params.wheel_rim_width_mm)
        self.sp_rim.setSuffix(" mm")
        self.sp_rim.valueChanged.connect(self._recalculate)
        g2.addWidget(self.sp_rim, 2, 1)

        g2.addWidget(QLabel("Axle Pin Dia:"), 3, 0)
        self.sp_axle = QDoubleSpinBox()
        self.sp_axle.setRange(80.0, 300.0)
        self.sp_axle.setValue(self.params.wheel_axle_dia_mm)
        self.sp_axle.setSuffix(" mm")
        self.sp_axle.valueChanged.connect(self._recalculate)
        g2.addWidget(self.sp_axle, 3, 1)

        g2.addWidget(QLabel("Guide Track Rail:"), 4, 0)
        self.ed_track = QLineEdit(self.params.track_rail_profile)
        self.ed_track.textChanged.connect(self._recalculate)
        g2.addWidget(self.ed_track, 4, 1)
        lay2.addWidget(grp_wheels)

        grp_lip = QGroupBox("Bottom Lip Deflector")
        g3 = QGridLayout(grp_lip)
        g3.addWidget(QLabel("Lip Profile:"), 0, 0)
        self.cb_lip = QComboBox()
        self.cb_lip.addItem("Aerated Knife-Edge (Suppresses Downpull)", BottomLipProfile.KNIFE_EDGE_DOWNPULL_DEFLECTOR)
        self.cb_lip.addItem("Flat Timber Sill", BottomLipProfile.FLAT_BOTTOM_TIMBER_SILL)
        self.cb_lip.currentIndexChanged.connect(self._recalculate)
        g3.addWidget(self.cb_lip, 0, 1)
        lay2.addWidget(grp_lip)
        lay2.addStretch()
        self.tabs.addTab(tab2, "Wheels & Track")

        split_layout.addWidget(self.tabs)

        # Right Panel: 2D Canvas + Analysis Report
        right_panel = QVBoxLayout()
        right_panel.setSpacing(8)

        self.preview_widget = RollerGatePreviewWidget(self)
        right_panel.addWidget(self.preview_widget, stretch=4)

        self.report_box = QGroupBox("DIN 19704 & USACE Analysis Report")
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
        self.params.sluice_clear_span_m = self.sp_span.value()
        self.params.gate_leaf_height_m = self.sp_height.value()
        self.params.operating_water_head_m = self.sp_head.value()
        self.params.skin_plate_thk_mm = self.sp_thk.value()
        self.params.steel_grade = self.cb_grade.currentText()
        self.params.num_wheels_per_side = self.sp_num_w.value()
        self.params.wheel_tread_dia_mm = self.sp_wdia.value()
        self.params.wheel_rim_width_mm = self.sp_rim.value()
        self.params.wheel_axle_dia_mm = self.sp_axle.value()
        self.params.track_rail_profile = self.ed_track.text()
        self.params.bottom_lip = self.cb_lip.currentData()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = RollerGateEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 13px; font-weight: bold;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 13px; font-weight: bold;")

        details = (
            f"DESIGN HYDROSTATIC THRUST:  F_thrust = {self.report.design_thrust_kn:.1f} kN (W = {self.params.sluice_clear_span_m:.1f} m, H_w = {self.params.operating_water_head_m:.1f} m)\n"
            f"WHEEL REACTION LOAD:        R_wheel = {self.report.single_wheel_reaction_kn:.1f} kN per wheel ({self.params.num_wheels_per_side * 2} wheels total)\n"
            f"HERTZ CONTACT STRESS:       sigma_H = {self.report.hertzian_contact_stress_mpa:.1f} MPa <= {self.report.allowable_hertz_stress_mpa:.1f} MPa ({'PASS' if self.report.hertz_contact_ok else 'FAIL'})\n"
            f"WHEEL AXLE DOUBLE SHEAR:    tau = {self.report.axle_double_shear_stress_mpa:.1f} MPa <= {self.params.wheel_yield_mpa * 0.40:.1f} MPa ({'PASS' if self.report.axle_shear_ok else 'FAIL'})\n"
            f"HORIZONTAL GIRDERS:         sigma_b = {self.report.girder_bending_stress_mpa:.1f} MPa <= {self.params.steel_yield_mpa * 0.67:.1f} MPa ({self.report.num_horizontal_girders}x HEB 600, {'PASS' if self.report.girder_stress_ok else 'FAIL'})\n"
            f"TOTAL HOISTING PULL:        F_hoist = {self.report.operating_hoist_capacity_kn:.1f} kN (Downpull: {self.report.hydrodynamic_downpull_kn:.1f} kN, Roll: {self.report.total_wheel_rolling_resistance_kn:.1f} kN)\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes[:4])
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.roller_gate_applied.emit({
            "name": self.params.name,
            "span_m": self.params.sluice_clear_span_m,
            "head_m": self.params.operating_water_head_m,
            "wheel_load_kn": self.report.single_wheel_reaction_kn if self.report else 0.0,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
