"""
gui/dialogs/offshore_jacket_node_dialog.py

Interactive Tekla-Themed Dialog for Offshore Tubular Jacket Leg & Ring-Stiffened Node Generator
(Tekla Structures Macro S76 / API RP 2A-WSD / ISO 19902 Parity).
Features live 2D CAD elevation & node cross-section preview canvas, thickened joint can detailing,
internal T-ring stiffeners, and API RP 2A-WSD punching shear capacity verification.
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

from core.offshore_jacket_node import (
    JointType, RingStiffenerType, OffshoreJacketNodeParameters,
    OffshoreJacketNodeDesignReport, OffshoreJacketNodeEngine
)


class OffshoreJacketPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the tubular jacket leg, thickened joint can, rings, and braces."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreJacketNodeParameters()
        self.report: Optional[OffshoreJacketNodeDesignReport] = None
        self.setMinimumSize(540, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: OffshoreJacketNodeParameters, report: OffshoreJacketDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Background grid
        painter.fillRect(0, 0, w, h, QColor("#0d1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        cx = w * 0.40
        cy = h / 2.0

        # Scale calculation based on chord length and can length
        chord_len = max(2000.0, float(self.params.chord_length_mm))
        scale = min((h - 60.0) / chord_len, (w - 180.0) / 3000.0)

        d_chord = float(self.params.chord_outer_dia_mm) * scale
        t_chord = max(2.0, float(self.params.chord_nominal_thk_mm) * scale)
        l_can = float(self.params.can_length_mm) * scale
        t_can = max(3.0, float(self.params.can_wall_thk_mm) * scale)

        # 1. Main Tubular Leg (Chord) Body
        leg_half_h = (chord_len / 2.0) * scale
        x_left = cx - d_chord / 2.0
        x_right = cx + d_chord / 2.0
        y_top = cy - leg_half_h
        y_bot = cy + leg_half_h

        # Nominal Leg Wall (upper and lower segments)
        painter.setPen(QPen(QColor("#38bdf8"), t_chord))
        painter.drawLine(int(x_left), int(y_top), int(x_left), int(y_bot))
        painter.drawLine(int(x_right), int(y_top), int(x_right), int(y_bot))

        # 2. Thickened Joint Can Section
        if self.params.has_joint_can:
            y_can_top = cy - l_can / 2.0
            y_can_bot = cy + l_can / 2.0
            can_rect = QRectF(x_left, y_can_top, d_chord, l_can)
            painter.setBrush(QBrush(QColor(14, 165, 233, 30)))
            painter.setPen(QPen(QColor("#38bdf8"), t_can))
            painter.drawRect(can_rect)

            # Joint can transition weld lines
            painter.setPen(QPen(QColor("#f59e0b"), 2, Qt.PenStyle.DashLine))
            painter.drawLine(int(x_left - 15), int(y_can_top), int(x_right + 15), int(y_can_top))
            painter.drawLine(int(x_left - 15), int(y_can_bot), int(x_right + 15), int(y_can_bot))

            painter.setPen(QPen(QColor("#94a3b8"), 1))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(int(x_left - 80), int(cy), "JOINT CAN")

        # 3. Internal Annular Ring Stiffeners
        if self.params.has_internal_rings:
            n_rings = max(1, self.params.num_rings)
            ring_sp = float(self.params.ring_spacing_mm) * scale
            w_flange = float(self.params.ring_flange_width_mm) * scale
            d_web = float(self.params.ring_web_depth_mm) * scale

            start_y = cy - ((n_rings - 1) * ring_sp) / 2.0
            painter.setPen(QPen(QColor("#10b981"), 2))
            painter.setBrush(QBrush(QColor(16, 185, 129, 60)))

            for i in range(n_rings):
                ry = start_y + i * ring_sp
                # Left ring segment
                painter.drawRect(QRectF(x_left, ry - 3, d_web, 6))
                painter.drawRect(QRectF(x_left + d_web - 3, ry - w_flange / 2.0, 6, w_flange))
                # Right ring segment
                painter.drawRect(QRectF(x_right - d_web, ry - 3, d_web, 6))
                painter.drawRect(QRectF(x_right - d_web - 3, ry - w_flange / 2.0, 6, w_flange))

        # 4. Branch Braces
        # Brace 1
        d_b1 = float(self.params.brace1_outer_dia_mm) * scale
        th1_rad = math.radians(float(self.params.brace1_angle_deg))
        l_brace = min(w * 0.45, 1400.0 * scale)

        dx1 = l_brace * math.cos(th1_rad)
        dy1 = -l_brace * math.sin(th1_rad)
        b1_pen = QPen(QColor("#a855f7"), max(2.0, float(self.params.brace1_wall_thk_mm) * scale))

        painter.setPen(b1_pen)
        painter.drawLine(int(x_right), int(cy - 20), int(x_right + dx1), int(cy - 20 + dy1))
        painter.drawLine(int(x_right), int(cy - 20 + d_b1), int(x_right + dx1), int(cy - 20 + dy1 + d_b1))

        # Brace 2 (for K-joint)
        if self.params.joint_type in (JointType.K_JOINT, JointType.CROSS_X_JOINT):
            d_b2 = float(self.params.brace2_outer_dia_mm) * scale
            th2_rad = math.radians(float(self.params.brace2_angle_deg))
            dx2 = l_brace * math.cos(th2_rad)
            dy2 = l_brace * math.sin(th2_rad)
            b2_pen = QPen(QColor("#ec4899"), max(2.0, float(self.params.brace2_wall_thk_mm) * scale))

            painter.setPen(b2_pen)
            painter.drawLine(int(x_right), int(cy + 20), int(x_right + dx2), int(cy + 20 + dy2))
            painter.drawLine(int(x_right), int(cy + 20 + d_b2), int(x_right + dx2), int(cy + 20 + dy2 + d_b2))

        # 5. Working Point & Centerlines
        painter.setPen(QPen(QColor("#e2e8f0"), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx), int(y_top - 15), int(cx), int(y_bot + 15))
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawEllipse(QPointF(cx, cy), 4.0, 4.0)

        # Annotations
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 25, f"Chord: \u00d8{self.params.chord_outer_dia_mm:.0f}x{self.params.chord_nominal_thk_mm:.0f} mm (Can t={self.params.can_wall_thk_mm:.0f}mm)")
        painter.drawText(15, 45, f"Brace 1: \u00d8{self.params.brace1_outer_dia_mm:.0f} @ {self.params.brace1_angle_deg:.0f}\u00b0 | API Vp: {self.report.punching_shear_stress_mpa:.1f} MPa")
        if self.params.has_internal_rings:
            painter.drawText(15, 65, f"Internal Rings: {self.params.num_rings}x {self.params.ring_type.value}")


class OffshoreJacketNodeDialog(QDialog):
    """Tekla-Themed Dialog for Offshore Tubular Jacket Leg & Ring-Stiffened Node (Macro S76)."""

    jacket_node_applied = Signal(dict)

    def __init__(self, params: Optional[OffshoreJacketNodeParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or OffshoreJacketNodeParameters()
        self.report: Optional[OffshoreJacketNodeDesignReport] = None

        self.setWindowTitle("Offshore Tubular Jacket Node S76 - API RP 2A / ISO 19902")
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
                selection-background-color: #0284c7;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {
                border: 1px solid #38bdf8;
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

        # 1. Live CAD Preview Canvas
        self.preview_widget = OffshoreJacketPreviewWidget()
        main_layout.addWidget(self.preview_widget)

        # 2. Tabs
        self.tabs = QTabWidget()

        # Tab 1: Jacket Leg & Can
        tab_can = QWidget()
        l_can = QGridLayout(tab_can)

        l_can.addWidget(QLabel("Node Mark:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_can.addWidget(self.ed_name, 0, 1)

        l_can.addWidget(QLabel("Joint Type:"), 0, 2)
        self.cb_joint_type = QComboBox()
        for jt in JointType:
            self.cb_joint_type.addItem(jt.value, jt)
        self.cb_joint_type.setCurrentText(self.params.joint_type.value)
        l_can.addWidget(self.cb_joint_type, 0, 3)

        l_can.addWidget(QLabel("Chord Outside Dia D (mm):"), 1, 0)
        self.sp_chord_dia = QDoubleSpinBox()
        self.sp_chord_dia.setRange(400.0, 5000.0)
        self.sp_chord_dia.setValue(self.params.chord_outer_dia_mm)
        l_can.addWidget(self.sp_chord_dia, 1, 1)

        l_can.addWidget(QLabel("Chord Wall Thk T_nom (mm):"), 1, 2)
        self.sp_chord_thk = QDoubleSpinBox()
        self.sp_chord_thk.setRange(10.0, 150.0)
        self.sp_chord_thk.setValue(self.params.chord_nominal_thk_mm)
        l_can.addWidget(self.sp_chord_thk, 1, 3)

        l_can.addWidget(QLabel("Can Wall Thk T_can (mm):"), 2, 0)
        self.sp_can_thk = QDoubleSpinBox()
        self.sp_can_thk.setRange(10.0, 200.0)
        self.sp_can_thk.setValue(self.params.can_wall_thk_mm)
        l_can.addWidget(self.sp_can_thk, 2, 1)

        l_can.addWidget(QLabel("Can Length L_can (mm):"), 2, 2)
        self.sp_can_len = QDoubleSpinBox()
        self.sp_can_len.setRange(1000.0, 12000.0)
        self.sp_can_len.setValue(self.params.can_length_mm)
        l_can.addWidget(self.sp_can_len, 2, 3)

        self.tabs.addTab(tab_can, "Jacket Leg & Joint Can")

        # Tab 2: Branch Braces
        tab_braces = QWidget()
        l_braces = QGridLayout(tab_braces)

        l_braces.addWidget(QLabel("Brace 1 Outside Dia d1 (mm):"), 0, 0)
        self.sp_b1_dia = QDoubleSpinBox()
        self.sp_b1_dia.setRange(200.0, 3000.0)
        self.sp_b1_dia.setValue(self.params.brace1_outer_dia_mm)
        l_braces.addWidget(self.sp_b1_dia, 0, 1)

        l_braces.addWidget(QLabel("Brace 1 Wall Thk t1 (mm):"), 0, 2)
        self.sp_b1_thk = QDoubleSpinBox()
        self.sp_b1_thk.setRange(8.0, 120.0)
        self.sp_b1_thk.setValue(self.params.brace1_wall_thk_mm)
        l_braces.addWidget(self.sp_b1_thk, 0, 3)

        l_braces.addWidget(QLabel("Brace 1 Angle \u03b81 (deg):"), 1, 0)
        self.sp_b1_ang = QDoubleSpinBox()
        self.sp_b1_ang.setRange(20.0, 90.0)
        self.sp_b1_ang.setValue(self.params.brace1_angle_deg)
        l_braces.addWidget(self.sp_b1_ang, 1, 1)

        l_braces.addWidget(QLabel("Brace 1 Axial Load (kN):"), 1, 2)
        self.sp_b1_load = QDoubleSpinBox()
        self.sp_b1_load.setRange(100.0, 100000.0)
        self.sp_b1_load.setValue(self.params.brace1_axial_load_kn)
        l_braces.addWidget(self.sp_b1_load, 1, 3)

        l_braces.addWidget(QLabel("Brace 2 Outside Dia d2 (mm):"), 2, 0)
        self.sp_b2_dia = QDoubleSpinBox()
        self.sp_b2_dia.setRange(200.0, 3000.0)
        self.sp_b2_dia.setValue(self.params.brace2_outer_dia_mm)
        l_braces.addWidget(self.sp_b2_dia, 2, 1)

        l_braces.addWidget(QLabel("Brace 2 Angle \u03b82 (deg):"), 2, 2)
        self.sp_b2_ang = QDoubleSpinBox()
        self.sp_b2_ang.setRange(20.0, 90.0)
        self.sp_b2_ang.setValue(self.params.brace2_angle_deg)
        l_braces.addWidget(self.sp_b2_ang, 2, 3)

        self.tabs.addTab(tab_braces, "Branch Braces")

        # Tab 3: Ring Stiffeners
        tab_rings = QWidget()
        l_rings = QGridLayout(tab_rings)

        self.chk_rings = QCheckBox("Enable Internal Annular Ring Stiffeners")
        self.chk_rings.setChecked(self.params.has_internal_rings)
        l_rings.addWidget(self.chk_rings, 0, 0, 1, 2)

        l_rings.addWidget(QLabel("Ring Configuration:"), 1, 0)
        self.cb_ring_type = QComboBox()
        for rt in RingStiffenerType:
            self.cb_ring_type.addItem(rt.value, rt)
        self.cb_ring_type.setCurrentText(self.params.ring_type.value)
        l_rings.addWidget(self.cb_ring_type, 1, 1)

        l_rings.addWidget(QLabel("Number of Rings:"), 1, 2)
        self.sp_num_rings = QSpinBox()
        self.sp_num_rings.setRange(1, 10)
        self.sp_num_rings.setValue(self.params.num_rings)
        l_rings.addWidget(self.sp_num_rings, 1, 3)

        l_rings.addWidget(QLabel("Ring Web Depth (mm):"), 2, 0)
        self.sp_ring_web_d = QDoubleSpinBox()
        self.sp_ring_web_d.setRange(50.0, 800.0)
        self.sp_ring_web_d.setValue(self.params.ring_web_depth_mm)
        l_rings.addWidget(self.sp_ring_web_d, 2, 1)

        l_rings.addWidget(QLabel("Ring Flange Width (mm):"), 2, 2)
        self.sp_ring_flange_w = QDoubleSpinBox()
        self.sp_ring_flange_w.setRange(50.0, 600.0)
        self.sp_ring_flange_w.setValue(self.params.ring_flange_width_mm)
        l_rings.addWidget(self.sp_ring_flange_w, 2, 3)

        self.tabs.addTab(tab_rings, "Internal Rings")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Report Group
        self.grp_report = QGroupBox("API RP 2A-WSD / ISO 19902 Punching Shear & Node Capacity")
        l_rep = QVBoxLayout(self.grp_report)
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setFont(QFont("Segoe UI", 9))
        l_rep.addWidget(self.lbl_status)
        main_layout.addWidget(self.grp_report)

        # 4. Buttons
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

        # Connections
        for widget in [
            self.sp_chord_dia, self.sp_chord_thk, self.sp_can_thk, self.sp_can_len,
            self.sp_b1_dia, self.sp_b1_thk, self.sp_b1_ang, self.sp_b1_load,
            self.sp_b2_dia, self.sp_b2_ang, self.sp_num_rings, self.sp_ring_web_d,
            self.sp_ring_flange_w
        ]:
            widget.valueChanged.connect(self._recalculate)
        self.cb_joint_type.currentIndexChanged.connect(self._recalculate)
        self.cb_ring_type.currentIndexChanged.connect(self._recalculate)
        self.chk_rings.toggled.connect(self._recalculate)

    def _sync_params(self):
        self.params.name = self.ed_name.text()
        self.params.joint_type = self.cb_joint_type.currentData()
        self.params.chord_outer_dia_mm = self.sp_chord_dia.value()
        self.params.chord_nominal_thk_mm = self.sp_chord_thk.value()
        self.params.can_wall_thk_mm = self.sp_can_thk.value()
        self.params.can_length_mm = self.sp_can_len.value()
        self.params.brace1_outer_dia_mm = self.sp_b1_dia.value()
        self.params.brace1_wall_thk_mm = self.sp_b1_thk.value()
        self.params.brace1_angle_deg = self.sp_b1_ang.value()
        self.params.brace1_axial_load_kn = self.sp_b1_load.value()
        self.params.brace2_outer_dia_mm = self.sp_b2_dia.value()
        self.params.brace2_angle_deg = self.sp_b2_ang.value()
        self.params.has_internal_rings = self.chk_rings.isChecked()
        self.params.ring_type = self.cb_ring_type.currentData()
        self.params.num_rings = self.sp_num_rings.value()
        self.params.ring_web_depth_mm = self.sp_ring_web_d.value()
        self.params.ring_flange_width_mm = self.sp_ring_flange_w.value()

    def _recalculate(self):
        self._sync_params()
        engine = OffshoreJacketNodeEngine(self.params)
        self.report = engine.calculate_design()
        self.preview_widget.update_data(self.params, self.report)

        color = "#86efac" if self.report.is_overall_ok else "#fca5a5"
        summary = f"<b>{self.report.status_summary}</b> | Joint: {self.params.joint_type.value}<br>"
        summary += f"Chord Diameter-to-Thk Ratio (\u03b3): {self.report.gamma_ratio:.1f} | Brace-to-Chord Ratio (\u03b2): {self.report.beta1_ratio:.2f}<br>"
        summary += f"Punching Shear Vp: {self.report.punching_shear_stress_mpa:.1f} MPa / {self.report.allowable_punching_shear_mpa:.1f} MPa | "
        summary += f"Capacity Pa: {self.report.allowable_axial_capacity_kn:.0f} kN vs Load {self.params.brace1_axial_load_kn:.0f} kN (Util: {self.report.capacity_utilization:.2f})"
        self.lbl_status.setText(summary)
        self.lbl_status.setStyleSheet(f"color: {color};")

    def _on_apply(self):
        self._recalculate()
        engine = OffshoreJacketNodeEngine(self.params)
        elements = engine.generate_scene_elements()
        self.jacket_node_applied.emit({
            "component_type": 76,
            "parameters": self.params,
            "report": self.report,
            "scene_elements": elements
        })
