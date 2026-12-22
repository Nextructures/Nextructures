"""
gui/dialogs/subsea_inline_tee_skid_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Subsea Pipeline In-Line Tee (ILT) & Valve Skid Foundation
(Tekla Component 1063).
Shortcut: Ctrl+Alt+7.
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.subsea_inline_tee_skid_engine import (
    SubseaInLineTeeSkidParameters, SubseaInLineTeeSkidReport,
    SubseaInLineTeeSkidEngine, InLineTeePattern
)


class SubseaInLineTeeSkidPreviewWidget(QFrame):
    """Live 2D CAD elevation/plan preview canvas for Subsea In-Line Tee Skid 1063."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(440, 270)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = SubseaInLineTeeSkidParameters()
        self.engine = SubseaInLineTeeSkidEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: SubseaInLineTeeSkidParameters, report: SubseaInLineTeeSkidReport):
        self.params = params
        self.report = report
        self.update()

    def update_data(self, params: SubseaInLineTeeSkidParameters, report: SubseaInLineTeeSkidReport):
        self.set_data(params, report)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Seabed Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.48
        cy = h * 0.54

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 11000.0, h / 7000.0)

        # 1. Mudmat Foundation Stiffened Base Frame
        mat_len_px = max(130.0, min(280.0, self.params.skid_length_mm * scale))
        mat_h_px = 16.0
        mat_y = cy + 25.0
        half_len = mat_len_px * 0.5

        painter.setPen(QPen(QColor("#1e3a8a"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawRect(QRectF(cx - half_len, mat_y, mat_len_px, mat_h_px))

        # Seabed Penetration Skirts (Downwards)
        skirt_d_px = max(8.0, min(24.0, self.params.skirt_depth_mm * scale))
        painter.setPen(QPen(QColor("#334155"), 1))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(cx - half_len, mat_y + mat_h_px, mat_len_px, skirt_d_px))

        # 2. Crash Frame Tubular Cage
        cage_h_px = max(60.0, min(140.0, self.params.skid_height_mm * scale))
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(cx - half_len + 10, mat_y - cage_h_px, mat_len_px - 20, cage_h_px))

        # Internal diagonal crash bracing
        painter.setPen(QPen(QColor("#b45309"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(cx - half_len + 10, mat_y), QPointF(cx - half_len + 45, mat_y - cage_h_px))
        painter.drawLine(QPointF(cx + half_len - 10, mat_y), QPointF(cx + half_len - 45, mat_y - cage_h_px))

        # 3. Mainline Pipeline Spool (Horizontal through center)
        pipe_od_px = max(14.0, min(36.0, self.params.mainline_od_mm * scale))
        pipe_y = mat_y - 35.0
        painter.setPen(QPen(QColor("#0284c7"), 3))
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        painter.drawRect(QRectF(cx - half_len - 25, pipe_y - pipe_od_px * 0.5, mat_len_px + 50, pipe_od_px))

        # 4. Forged Split-Sleeve Branch Tee (Vertical takeoff)
        branch_od_px = max(10.0, min(24.0, self.params.branch_od_mm * scale))
        tee_h_px = 45.0
        tee_x = cx - 20.0
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(56, 189, 248, 80)))
        painter.drawRect(QRectF(tee_x - branch_od_px * 0.5, pipe_y - pipe_od_px * 0.5 - tee_h_px, branch_od_px, tee_h_px))

        # Forged reinforcing collar pad
        collar_w_px = branch_od_px * 1.6
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.drawRoundedRect(QRectF(tee_x - collar_w_px * 0.5, pipe_y - pipe_od_px * 0.5 - 10, collar_w_px, 16), 2, 2)

        # 5. Isolation Valve Actuator Support Yoke
        yoke_y = pipe_y - pipe_od_px * 0.5 - tee_h_px - 25
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11, 70)))
        painter.drawRect(QRectF(tee_x - 14, yoke_y, 28, 25))

        # Valve wheel / ROV receptacle
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawEllipse(QPointF(tee_x, yoke_y - 6), 8, 8)

        # 6. Branch Tie-In Collet Hub Porch (Cantilever right)
        porch_x = cx + 45.0
        porch_w = 40.0
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor(16, 185, 129, 60)))
        painter.drawRect(QRectF(porch_x, pipe_y - 20, porch_w, 20))
        painter.setPen(QColor("#34d399"))
        painter.drawText(QPointF(porch_x - 5, pipe_y - 26), "HUB PORCH")

        # 7. ROV Hot-Stab Panel (Far Right)
        rov_x = cx + half_len - 35.0
        painter.setPen(QPen(QColor("#ec4899"), 2))
        painter.setBrush(QBrush(QColor(236, 72, 153, 80)))
        painter.drawRect(QRectF(rov_x, mat_y - 65, 25, 45))
        painter.setPen(QColor("#f472b6"))
        painter.setFont(QFont("Segoe UI", 6))
        painter.drawText(QPointF(rov_x - 8, mat_y - 70), "ROV PANEL")

        # 8. Sacrificial Galvanic Anodes
        painter.setPen(QPen(QColor("#cbd5e1"), 1))
        painter.setBrush(QBrush(QColor("#94a3b8")))
        anode_pts = [
            (cx - half_len * 0.7, mat_y - 6), (cx - half_len * 0.4, mat_y - 6),
            (cx + half_len * 0.4, mat_y - 6), (cx + half_len * 0.7, mat_y - 6)
        ]
        for ax, ay in anode_pts:
            painter.drawRect(QRectF(ax - 5, ay, 10, 5))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "SUBSEA IN-LINE TEE (ILT) & VALVE SKID (1063)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Mainline \u00d8{self.params.mainline_od_mm:.1f}x{self.params.mainline_wt_mm:.1f}mm (250 bar) | Branch \u00d8{self.params.branch_od_mm:.1f}mm | Mudmat {self.params.skid_length_mm/1000:.1f}mx{self.params.skid_width_mm/1000:.1f}m")
        painter.drawText(12, 54, f"Sliding Util: {self.report.sliding_utilization:.2f} | Tee Reinforcement Util: {self.report.tee_reinforcement_utilization:.2f} | Bearing Util: {self.report.bearing_utilization:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class SubseaInLineTeeSkidDialog(QDialog):
    """Tekla Structures Dialog for Subsea In-Line Tee Skid (Component 1063)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    inline_tee_applied = Signal(object)
    ilt_applied = Signal(object)

    def __init__(self, params: Optional[SubseaInLineTeeSkidParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or SubseaInLineTeeSkidParameters()
        self.setWindowTitle("Subsea Pipeline In-Line Tee & Valve Skid (1063) [Ctrl+Alt+7]")
        self.resize(890, 640)
        self.setStyleSheet("""
            QDialog { background-color: #1e293b; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #0f172a; }
            QTabBar::tab { background-color: #1e293b; color: #94a3b8; padding: 8px 16px; border: 1px solid #334155; }
            QTabBar::tab:selected { background-color: #0f172a; color: #38bdf8; font-weight: bold; }
            QGroupBox { border: 1px solid #334155; border-radius: 4px; margin-top: 10px; font-weight: bold; color: #38bdf8; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 4px; }
            QLabel { color: #f8fafc; font-size: 11px; }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f172a; border: 1px solid #334155; color: #f8fafc;
                border-radius: 3px; padding: 3px 6px; font-size: 11px;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
            QPushButton {
                background-color: #0284c7; color: white; border-radius: 4px;
                padding: 6px 14px; font-weight: bold; font-size: 11px;
            }
            QPushButton:hover { background-color: #0369a1; }
            QPushButton#secondaryBtn { background-color: #334155; }
            QPushButton#secondaryBtn:hover { background-color: #475569; }
        """)

        self._build_ui()
        self._recalculate()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 2D Live Preview Canvas
        self.preview_widget = SubseaInLineTeeSkidPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Mainline & Branch Tee
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Mainline Pipe OD (mm):"), 0, 0)
        self.spin_main_od = QDoubleSpinBox()
        self.spin_main_od.setRange(200.0, 1200.0)
        self.spin_main_od.setValue(self.params.mainline_od_mm)
        self.spin_main_od.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_main_od, 0, 1)

        l1.addWidget(QLabel("Mainline Wall Thk (mm):"), 0, 2)
        self.spin_main_wt = QDoubleSpinBox()
        self.spin_main_wt.setRange(10.0, 60.0)
        self.spin_main_wt.setValue(self.params.mainline_wt_mm)
        self.spin_main_wt.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_main_wt, 0, 3)

        l1.addWidget(QLabel("Branch Lateral OD (mm):"), 1, 0)
        self.spin_branch_od = QDoubleSpinBox()
        self.spin_branch_od.setRange(100.0, 600.0)
        self.spin_branch_od.setValue(self.params.branch_od_mm)
        self.spin_branch_od.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_branch_od, 1, 1)

        l1.addWidget(QLabel("Branch Wall Thk (mm):"), 1, 2)
        self.spin_branch_wt = QDoubleSpinBox()
        self.spin_branch_wt.setRange(8.0, 45.0)
        self.spin_branch_wt.setValue(self.params.branch_wt_mm)
        self.spin_branch_wt.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_branch_wt, 1, 3)

        l1.addWidget(QLabel("Design Pressure (MPa):"), 2, 0)
        self.spin_press = QDoubleSpinBox()
        self.spin_press.setRange(5.0, 60.0)
        self.spin_press.setValue(self.params.design_pressure_mpa)
        self.spin_press.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_press, 2, 1)

        l1.addWidget(QLabel("Tee Neck Reinf Thk (mm):"), 2, 2)
        self.spin_reinf_t = QDoubleSpinBox()
        self.spin_reinf_t.setRange(15.0, 75.0)
        self.spin_reinf_t.setValue(self.params.tee_reinforcement_thk_mm)
        self.spin_reinf_t.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_reinf_t, 2, 3)

        self.tabs.addTab(tab1, "Mainline & Forged Branch Tee")

        # Tab 2: Mudmat & Seabed Skirts
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Skid Length (mm):"), 0, 0)
        self.spin_len = QDoubleSpinBox()
        self.spin_len.setRange(4000.0, 15000.0)
        self.spin_len.setValue(self.params.skid_length_mm)
        self.spin_len.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_len, 0, 1)

        l2.addWidget(QLabel("Skid Width (mm):"), 0, 2)
        self.spin_w = QDoubleSpinBox()
        self.spin_w.setRange(2500.0, 8000.0)
        self.spin_w.setValue(self.params.skid_width_mm)
        self.spin_w.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_w, 0, 3)

        l2.addWidget(QLabel("Skid Cage Height (mm):"), 1, 0)
        self.spin_h = QDoubleSpinBox()
        self.spin_h.setRange(1500.0, 4500.0)
        self.spin_h.setValue(self.params.skid_height_mm)
        self.spin_h.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_h, 1, 1)

        l2.addWidget(QLabel("Skirt Depth (mm):"), 1, 2)
        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(200.0, 1000.0)
        self.spin_skirt_d.setValue(self.params.skirt_depth_mm)
        self.spin_skirt_d.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_skirt_d, 1, 3)

        l2.addWidget(QLabel("Soil Shear Strength Su (kPa):"), 2, 0)
        self.spin_soil_su = QDoubleSpinBox()
        self.spin_soil_su.setRange(10.0, 100.0)
        self.spin_soil_su.setValue(self.params.soil_undrained_shear_kpa)
        self.spin_soil_su.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_soil_su, 2, 1)

        self.tabs.addTab(tab2, "Mudmat Foundation & Skirts")

        # Tab 3: Valve Actuator & Metocean Loads
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("In-Line Tee Pattern:"), 0, 0)
        self.combo_pattern = QComboBox()
        self.combo_pattern.addItems([p.value for p in InLineTeePattern])
        self.combo_pattern.setCurrentText(self.params.tee_pattern.value)
        self.combo_pattern.currentTextChanged.connect(self._on_param_change)
        l3.addWidget(self.combo_pattern, 0, 1)

        l3.addWidget(QLabel("Valve Torque Demand (kNm):"), 0, 2)
        self.spin_torque = QDoubleSpinBox()
        self.spin_torque.setRange(10.0, 120.0)
        self.spin_torque.setValue(self.params.valve_actuator_torque_knm)
        self.spin_torque.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_torque, 0, 3)

        l3.addWidget(QLabel("Pipeline Thermal Thrust (kN):"), 1, 0)
        self.spin_thrust = QDoubleSpinBox()
        self.spin_thrust.setRange(100.0, 1200.0)
        self.spin_thrust.setValue(self.params.pipeline_thermal_thrust_kn)
        self.spin_thrust.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_thrust, 1, 1)

        l3.addWidget(QLabel("Submerged Deadweight (kN):"), 1, 2)
        self.spin_sub_wt = QDoubleSpinBox()
        self.spin_sub_wt.setRange(100.0, 900.0)
        self.spin_sub_wt.setValue(self.params.submerged_weight_kn)
        self.spin_sub_wt.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_sub_wt, 1, 3)

        l3.addWidget(QLabel("Anodes Count:"), 2, 0)
        self.spin_anode_cnt = QSpinBox()
        self.spin_anode_cnt.setRange(4, 32)
        self.spin_anode_cnt.setValue(self.params.anode_count)
        self.spin_anode_cnt.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_anode_cnt, 2, 1)

        l3.addWidget(QLabel("Single Anode Mass (kg):"), 2, 2)
        self.spin_anode_m = QDoubleSpinBox()
        self.spin_anode_m.setRange(50.0, 350.0)
        self.spin_anode_m.setValue(self.params.anode_mass_kg)
        self.spin_anode_m.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_anode_m, 2, 3)

        self.tabs.addTab(tab3, "Valves, Thermal Thrust & Anodes")

        # Bottom Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_create = QPushButton("Create Elements (3D)")
        self.btn_create.clicked.connect(self._on_create_clicked)
        btn_layout.addWidget(self.btn_create)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.setObjectName("secondaryBtn")
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

    def _on_param_change(self):
        self.params.tee_pattern = InLineTeePattern(self.combo_pattern.currentText())
        self.params.mainline_od_mm = self.spin_main_od.value()
        self.params.mainline_wt_mm = self.spin_main_wt.value()
        self.params.branch_od_mm = self.spin_branch_od.value()
        self.params.branch_wt_mm = self.spin_branch_wt.value()
        self.params.design_pressure_mpa = self.spin_press.value()
        self.params.tee_reinforcement_thk_mm = self.spin_reinf_t.value()
        self.params.skid_length_mm = self.spin_len.value()
        self.params.skid_width_mm = self.spin_w.value()
        self.params.skid_height_mm = self.spin_h.value()
        self.params.skirt_depth_mm = self.spin_skirt_d.value()
        self.params.soil_undrained_shear_kpa = self.spin_soil_su.value()
        self.params.valve_actuator_torque_knm = self.spin_torque.value()
        self.params.pipeline_thermal_thrust_kn = self.spin_thrust.value()
        self.params.submerged_weight_kn = self.spin_sub_wt.value()
        self.params.anode_count = self.spin_anode_cnt.value()
        self.params.anode_mass_kg = self.spin_anode_m.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = SubseaInLineTeeSkidEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.inline_tee_applied.emit(self.params)
        self.ilt_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.inline_tee_applied.emit(self.params)
        self.ilt_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
