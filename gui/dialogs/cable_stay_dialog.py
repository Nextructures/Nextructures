"""
gui/dialogs/cable_stay_dialog.py

Interactive Tekla-Themed Dialog for Cable-Stayed Bridge Hangers & Anchorages
(Tekla Structures System Component 105 / 205 / PTI DC35.1 Parity).
Features live 2D CAD cross-section & elevation preview canvas, Ernst apparent modulus
catenary sag calculation, and elastomeric vibration damper detailing.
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

from core.cable_stay_anchor import (
    StrandType, AnchorageType, CableStayParameters,
    CableStayDesignReport, CableStayEngine
)


class CableStayPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the inclined stay cable, guide pipe, and anchor socket."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = CableStayParameters()
        self.report: Optional[CableStayDesignReport] = None
        self.setMinimumSize(520, 270)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0f1117; border-radius: 6px;")

    def update_data(self, params: CableStayParameters, report: CableStayDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Background grid
        painter.fillRect(0, 0, w, h, QColor("#0f1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        angle_rad = math.radians(self.params.stay_angle_deg)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)

        # Coordinate origin at anchor working point (bottom-left area)
        ox = 110.0
        oy = h - 70.0

        # Draw Deck / Pylon Anchor Plate
        painter.setPen(QPen(QColor("#64748b"), 6))
        # Plate perpendicular to cable or horizontal deck
        deck_y = oy + 25.0
        painter.drawLine(int(ox - 60), int(deck_y), int(ox + 220), int(deck_y))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(int(ox - 50), int(deck_y + 16), "DECK / TOWER ANCHOR BOX")

        # Bearing Plate (normal to cable axis)
        bp_w = 70.0
        bp_t = 14.0
        nx = -sin_a
        ny = cos_a

        bp_poly = QPainterPath()
        p1 = QPointF(ox - (bp_w / 2.0) * nx, oy - (bp_w / 2.0) * ny)
        p2 = QPointF(ox + (bp_w / 2.0) * nx, oy + (bp_w / 2.0) * ny)
        p3 = QPointF(p2.x() - bp_t * cos_a, p2.y() + bp_t * sin_a)
        p4 = QPointF(p1.x() - bp_t * cos_a, p1.y() + bp_t * sin_a)
        bp_poly.moveTo(p1)
        bp_poly.lineTo(p2)
        bp_poly.lineTo(p3)
        bp_poly.lineTo(p4)
        bp_poly.closeSubpath()

        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.5))
        painter.drawPath(bp_poly)

        # Anchor Head Socket
        soc_len = 50.0
        soc_r = 24.0
        soc_poly = QPainterPath()
        s1 = QPointF(ox - soc_r * nx - bp_t * cos_a, oy - soc_r * ny + bp_t * sin_a)
        s2 = QPointF(ox + soc_r * nx - bp_t * cos_a, oy + soc_r * ny + bp_t * sin_a)
        s3 = QPointF(s2.x() - soc_len * cos_a, s2.y() + soc_len * sin_a)
        s4 = QPointF(s1.x() - soc_len * cos_a, s1.y() + soc_len * sin_a)
        soc_poly.moveTo(s1)
        soc_poly.lineTo(s2)
        soc_poly.lineTo(s3)
        soc_poly.lineTo(s4)
        soc_poly.closeSubpath()

        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.drawPath(soc_poly)

        # Transition Guide Pipe
        gp_len = 160.0
        gp_r = 18.0
        gp_poly = QPainterPath()
        g1 = QPointF(ox - gp_r * nx, oy - gp_r * ny)
        g2 = QPointF(ox + gp_r * nx, oy + gp_r * ny)
        g3 = QPointF(g2.x() + gp_len * cos_a, g2.y() - gp_len * sin_a)
        g4 = QPointF(g1.x() + gp_len * cos_a, g1.y() - gp_len * sin_a)
        gp_poly.moveTo(g1)
        gp_poly.lineTo(g2)
        gp_poly.lineTo(g3)
        gp_poly.lineTo(g4)
        gp_poly.closeSubpath()

        painter.setBrush(QBrush(QColor(30, 41, 59, 140)))
        painter.setPen(QPen(QColor("#64748b"), 1.5, Qt.PenStyle.DashLine))
        painter.drawPath(gp_poly)

        # Internal Neoprene Damper
        if self.params.has_neoprene_damper:
            d_start = 70.0
            d_len = 35.0
            dp_poly = QPainterPath()
            dp1 = QPointF(ox - gp_r * nx + d_start * cos_a, oy - gp_r * ny - d_start * sin_a)
            dp2 = QPointF(ox + gp_r * nx + d_start * cos_a, oy + gp_r * ny - d_start * sin_a)
            dp3 = QPointF(dp2.x() + d_len * cos_a, dp2.y() - d_len * sin_a)
            dp4 = QPointF(dp1.x() + d_len * cos_a, dp1.y() - d_len * sin_a)
            dp_poly.moveTo(dp1)
            dp_poly.lineTo(dp2)
            dp_poly.lineTo(dp3)
            dp_poly.lineTo(dp4)
            dp_poly.closeSubpath()

            painter.setBrush(QBrush(QColor("#d97706")))
            painter.setPen(QPen(QColor("#fbbf24"), 1))
            painter.drawPath(dp_poly)

        # Stay Cable Free Span (HDPE Duct & Strands)
        cable_reach = min(w - ox - 30.0, (oy - 30.0) / max(0.1, sin_a))
        c_end_x = ox + cable_reach * cos_a
        c_end_y = oy - cable_reach * sin_a

        # Outer HDPE Stay Pipe
        painter.setPen(QPen(QColor("#0284c7"), 12))
        painter.drawLine(int(ox + 30 * cos_a), int(oy - 30 * sin_a), int(c_end_x), int(c_end_y))

        # Inner Wire Core Line
        painter.setPen(QPen(QColor("#f8fafc"), 2))
        painter.drawLine(int(ox), int(oy), int(c_end_x), int(c_end_y))

        # Tension Vector Arrow
        arr_x = ox + (cable_reach * 0.55) * cos_a
        arr_y = oy - (cable_reach * 0.55) * sin_a
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawLine(int(arr_x), int(arr_y), int(arr_x + 30 * cos_a), int(arr_y - 30 * sin_a))

        # Labels & Angle Arc
        painter.setPen(QPen(QColor("#fbbf24"), 1.5, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(ox), int(oy), int(ox + 80), int(oy))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#f8fafc")))
        painter.drawText(int(ox + 45), int(oy - 10), f"\u03b8 = {self.params.stay_angle_deg:.1f}\u00b0")
        painter.drawText(int(arr_x + 10), int(arr_y - 12), f"T_uls = {self.params.ultimate_tension_kn:.0f} kN")
        painter.drawText(int(ox - 85), int(oy + 40), f"Anchor: {self.params.name}")

        # Status Badge
        badge_text = "PASS (PTI)" if self.report.is_overall_ok else "LIMIT EXCEEDED"
        badge_bg = QColor("#166534") if self.report.is_overall_ok else QColor("#991b1b")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(w - 120, 12, 108, 24, 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(Qt.GlobalColor.white))
        painter.drawText(w - 114, 28, badge_text)

        painter.end()


class CableStayDialog(QDialog):
    """
    Parametric CAD dialog for Bridge Cable Stays & Anchorages
    (Tekla Structures 105 / 205 / PTI DC35.1 Parity).
    """
    cable_stay_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[CableStayParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Cable-Stayed Bridge Anchorage (105 / 205)")
        self.resize(920, 680)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e222d;
                color: #e6e6e6;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #363c4e;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
                color: #38bdf8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
            QLabel {
                color: #c9d1d9;
            }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f1117;
                border: 1px solid #30363d;
                border-radius: 4px;
                padding: 4px 6px;
                color: #f0f6fc;
                selection-background-color: #0284c7;
            }
            QTabWidget::pane {
                border: 1px solid #30363d;
                background-color: #161b22;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0d1117;
                border: 1px solid #30363d;
                padding: 6px 14px;
                color: #8b949e;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #0284c7;
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton {
                background-color: #21262d;
                border: 1px solid #363c4e;
                border-radius: 4px;
                padding: 6px 14px;
                color: #c9d1d9;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #30363d;
                border-color: #8b949e;
            }
            QPushButton#primary_btn {
                background-color: #238636;
                border-color: #2ea043;
                color: #ffffff;
            }
            QPushButton#primary_btn:hover {
                background-color: #2ea043;
            }
        """)

        self.params = params or CableStayParameters()
        self.report: Optional[CableStayDesignReport] = None

        self._init_ui()
        self._recalculate()

    def set_parameters(self, params: CableStayParameters):
        self.params = params
        self.ed_name.setText(params.name)
        self.sp_len.setValue(params.cable_length_m)
        self.sp_angle.setValue(params.stay_angle_deg)
        self.sp_num_strands.setValue(params.num_strands)
        self.sp_fpu.setValue(params.tensile_strength_mpa)
        self.sp_soc_dia.setValue(params.socket_head_dia_mm)
        self.sp_bp_dia.setValue(params.bearing_plate_dia_mm)
        self.sp_bp_thk.setValue(params.bearing_plate_thk_mm)
        self.chk_washer.setChecked(params.has_spherical_washer)
        self.chk_damper.setChecked(params.has_neoprene_damper)
        self.sp_t_serv.setValue(params.working_tension_kn)
        self.sp_t_uls.setValue(params.ultimate_tension_kn)
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 1. Preview Widget
        self.preview_widget = CableStayPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=2)

        # 2. Tabs
        self.tabs = QTabWidget()

        # Tab 1: Cable & Strands
        tab_cable = QWidget()
        l_cable = QGridLayout(tab_cable)

        l_cable.addWidget(QLabel("Stay Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_cable.addWidget(self.ed_name, 0, 1)

        l_cable.addWidget(QLabel("Unstretched Length (m):"), 0, 2)
        self.sp_len = QDoubleSpinBox()
        self.sp_len.setRange(10.0, 1000.0)
        self.sp_len.setValue(self.params.cable_length_m)
        l_cable.addWidget(self.sp_len, 0, 3)

        l_cable.addWidget(QLabel("Stay Angle (\u00b0):"), 1, 0)
        self.sp_angle = QDoubleSpinBox()
        self.sp_angle.setRange(15.0, 85.0)
        self.sp_angle.setValue(self.params.stay_angle_deg)
        l_cable.addWidget(self.sp_angle, 1, 1)

        l_cable.addWidget(QLabel("Number of Strands:"), 1, 2)
        self.sp_num_strands = QSpinBox()
        self.sp_num_strands.setRange(7, 127)
        self.sp_num_strands.setValue(self.params.num_strands)
        l_cable.addWidget(self.sp_num_strands, 1, 3)

        l_cable.addWidget(QLabel("Strand Type:"), 2, 0)
        self.cb_strand_type = QComboBox()
        self.cb_strand_type.addItem(StrandType.SEVEN_WIRE_STRAND.value, StrandType.SEVEN_WIRE_STRAND)
        self.cb_strand_type.addItem(StrandType.PARALLEL_WIRE_STRAND_PWS.value, StrandType.PARALLEL_WIRE_STRAND_PWS)
        l_cable.addWidget(self.cb_strand_type, 2, 1)

        l_cable.addWidget(QLabel("UTS f_pu (MPa):"), 2, 2)
        self.sp_fpu = QDoubleSpinBox()
        self.sp_fpu.setRange(1400.0, 2100.0)
        self.sp_fpu.setValue(self.params.tensile_strength_mpa)
        l_cable.addWidget(self.sp_fpu, 2, 3)

        self.tabs.addTab(tab_cable, "Cable & Strands")

        # Tab 2: Anchorage Detailing
        tab_anchor = QWidget()
        l_anchor = QGridLayout(tab_anchor)

        l_anchor.addWidget(QLabel("Anchorage Type:"), 0, 0)
        self.cb_anchor_type = QComboBox()
        self.cb_anchor_type.addItem(AnchorageType.CYLINDRICAL_SOCKET_HEAD.value, AnchorageType.CYLINDRICAL_SOCKET_HEAD)
        self.cb_anchor_type.addItem(AnchorageType.TENSION_FORK_CLEVIS.value, AnchorageType.TENSION_FORK_CLEVIS)
        l_anchor.addWidget(self.cb_anchor_type, 0, 1)

        l_anchor.addWidget(QLabel("Socket Head Dia (mm):"), 0, 2)
        self.sp_soc_dia = QDoubleSpinBox()
        self.sp_soc_dia.setRange(150.0, 800.0)
        self.sp_soc_dia.setValue(self.params.socket_head_dia_mm)
        l_anchor.addWidget(self.sp_soc_dia, 0, 3)

        l_anchor.addWidget(QLabel("Bearing Plate Dia (mm):"), 1, 0)
        self.sp_bp_dia = QDoubleSpinBox()
        self.sp_bp_dia.setRange(200.0, 1200.0)
        self.sp_bp_dia.setValue(self.params.bearing_plate_dia_mm)
        l_anchor.addWidget(self.sp_bp_dia, 1, 1)

        l_anchor.addWidget(QLabel("Bearing Plate Thk (mm):"), 1, 2)
        self.sp_bp_thk = QDoubleSpinBox()
        self.sp_bp_thk.setRange(20.0, 150.0)
        self.sp_bp_thk.setValue(self.params.bearing_plate_thk_mm)
        l_anchor.addWidget(self.sp_bp_thk, 1, 3)

        self.chk_washer = QCheckBox("Spherical Alignment Seat Washer")
        self.chk_washer.setChecked(self.params.has_spherical_washer)
        l_anchor.addWidget(self.chk_washer, 2, 0, 1, 2)

        self.chk_damper = QCheckBox("Internal Neoprene Vibration Damper Ring")
        self.chk_damper.setChecked(self.params.has_neoprene_damper)
        l_anchor.addWidget(self.chk_damper, 2, 2, 1, 2)

        self.tabs.addTab(tab_anchor, "Anchorage & Damper")

        # Tab 3: Loads & PTI Limits
        tab_loads = QWidget()
        l_loads = QGridLayout(tab_loads)

        l_loads.addWidget(QLabel("Working Tension Serv (kN):"), 0, 0)
        self.sp_t_serv = QDoubleSpinBox()
        self.sp_t_serv.setRange(100.0, 50000.0)
        self.sp_t_serv.setValue(self.params.working_tension_kn)
        l_loads.addWidget(self.sp_t_serv, 0, 1)

        l_loads.addWidget(QLabel("Ultimate Tension ULS (kN):"), 0, 2)
        self.sp_t_uls = QDoubleSpinBox()
        self.sp_t_uls.setRange(100.0, 80000.0)
        self.sp_t_uls.setValue(self.params.ultimate_tension_kn)
        l_loads.addWidget(self.sp_t_uls, 0, 3)

        self.tabs.addTab(tab_loads, "PTI DC35.1 Loads")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Report Box
        self.grp_report = QGroupBox("PTI DC35.1 / fib 89 Capacity Verification")
        l_rep = QVBoxLayout(self.grp_report)
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setFont(QFont("Segoe UI", 9))
        l_rep.addWidget(self.lbl_status)
        main_layout.addWidget(self.grp_report)

        # 4. Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_modify = QPushButton("Modify")
        self.btn_modify.clicked.connect(self._recalculate)
        btn_layout.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.setObjectName("primary_btn")
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        main_layout.addLayout(btn_layout)

        # Signals
        for widget in [
            self.sp_len, self.sp_angle, self.sp_num_strands, self.sp_fpu,
            self.sp_soc_dia, self.sp_bp_dia, self.sp_bp_thk,
            self.sp_t_serv, self.sp_t_uls
        ]:
            widget.valueChanged.connect(self._recalculate)
        self.chk_washer.toggled.connect(self._recalculate)
        self.chk_damper.toggled.connect(self._recalculate)
        self.cb_strand_type.currentIndexChanged.connect(self._recalculate)
        self.cb_anchor_type.currentIndexChanged.connect(self._recalculate)

    def _sync_params(self):
        self.params.name = self.ed_name.text()
        self.params.cable_length_m = self.sp_len.value()
        self.params.stay_angle_deg = self.sp_angle.value()
        self.params.num_strands = self.sp_num_strands.value()
        self.params.tensile_strength_mpa = self.sp_fpu.value()
        self.params.strand_type = self.cb_strand_type.currentData()
        self.params.anchorage_type = self.cb_anchor_type.currentData()
        self.params.socket_head_dia_mm = self.sp_soc_dia.value()
        self.params.bearing_plate_dia_mm = self.sp_bp_dia.value()
        self.params.bearing_plate_thk_mm = self.sp_bp_thk.value()
        self.params.has_spherical_washer = self.chk_washer.isChecked()
        self.params.has_neoprene_damper = self.chk_damper.isChecked()
        self.params.working_tension_kn = self.sp_t_serv.value()
        self.params.ultimate_tension_kn = self.sp_t_uls.value()

    def _recalculate(self):
        self._sync_params()
        self.report = CableStayEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        color = "#86efac" if self.report.is_overall_ok else "#fca5a5"
        summary = f"<b>{self.report.status_summary}</b> | Breaking Capacity GUTS: {self.report.breaking_capacity_guts_kn:.0f} kN<br>"
        summary += f"Service Demand: {self.params.working_tension_kn:.0f} kN / {self.report.allowable_service_tension_kn:.0f} kN ({self.report.service_tension_ratio*100:.1f}%) | "
        summary += f"ULS Demand: {self.params.ultimate_tension_kn:.0f} kN / {self.report.allowable_uls_tension_kn:.0f} kN ({self.report.uls_tension_ratio*100:.1f}%) | "
        summary += f"Ernst Modulus: {self.report.ernst_equivalent_modulus_gpa:.1f} GPa | Elongation: {self.report.elastic_elongation_mm:.1f} mm"
        self.lbl_status.setText(summary)
        self.lbl_status.setStyleSheet(f"color: {color};")

    def _on_apply(self):
        self._recalculate()
        elements = CableStayEngine.generate_scene_elements(self.params)
        self.cable_stay_applied.emit({
            "component_type": 105,
            "parameters": self.params,
            "report": self.report,
            "scene_elements": elements
        })
