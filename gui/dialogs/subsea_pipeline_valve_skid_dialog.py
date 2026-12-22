"""
gui/dialogs/subsea_pipeline_valve_skid_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea ROV-Operated
Pipeline Isolation Valve Skid & Actuator Protection Cage (Tekla Component 1039).
Shortcut: Ctrl+Alt+Shift+U.
"""

import os
import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.subsea_pipeline_valve_skid_engine import (
    SubseaPipelineValveSkidParameters, SubseaPipelineValveSkidReport,
    SubseaPipelineValveSkidEngine, SubseaValveType
)


class SubseaPipelineValveSkidPreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the protective roll-cage chassis,
    central forged ball valve body, flanged tie-in necks, dual hydraulic actuators,
    API 17D ROV torque bucket, 4 lifting padeyes, and zinc anodes.
    """

    def __init__(self, params: SubseaPipelineValveSkidParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaPipelineValveSkidEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaPipelineValveSkidParameters, report: SubseaPipelineValveSkidReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.52

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        frame_l = p.chassis_length_mm + 500.0
        frame_h = p.chassis_height_mm + 500.0
        scale = min((w * 0.78) / frame_l, (h * 0.70) / frame_h)

        l_px = p.chassis_length_mm * scale
        h_px = p.chassis_height_mm * scale
        t_px = p.chassis_tube_size_mm * scale

        fx = cx - l_px / 2.0
        fy = cy - h_px / 2.0

        # 1. Base Skid Runner Frame (Lower chord)
        painter.setPen(QPen(QColor(56, 189, 248), 2))
        painter.setBrush(QBrush(QColor(30, 41, 59)))
        painter.drawRect(QRectF(fx, fy + h_px - t_px, l_px, t_px))

        # 2. Upper Roof Framing Chord
        painter.drawRect(QRectF(fx, fy, l_px, t_px))

        # 3. Four Corner Protection Posts (Left & Right)
        painter.setPen(QPen(QColor(14, 165, 233), 2))
        painter.setBrush(QBrush(QColor(51, 65, 85)))
        painter.drawRect(QRectF(fx, fy + t_px, t_px, h_px - 2 * t_px))
        painter.drawRect(QRectF(fx + l_px - t_px, fy + t_px, t_px, h_px - 2 * t_px))

        # Diagonal Bracing Chords (Dashed lines)
        painter.setPen(QPen(QColor(71, 85, 105), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(fx + t_px, fy + t_px, fx + l_px - t_px, fy + h_px - t_px)
        painter.drawLine(fx + t_px, fy + h_px - t_px, fx + l_px - t_px, fy + t_px)

        # 4. Central Forged Subsea Ball Valve Body
        valve_r_px = (p.valve_body_od_mm / 2.0) * scale
        valve_cy = cy + 20.0 * scale
        painter.setPen(QPen(QColor(2, 132, 199), 2))
        painter.setBrush(QBrush(QColor(30, 58, 95)))
        painter.drawEllipse(QPointF(cx, valve_cy), valve_r_px, valve_r_px)

        # 5. Inflow & Outflow Tie-In Flanged Necks
        neck_r_px = (p.pipeline_od_mm / 2.0) * scale
        painter.setPen(QPen(QColor(13, 148, 136), 2))
        painter.setBrush(QBrush(QColor(15, 118, 110)))
        # Left neck
        painter.drawRect(QRectF(fx + t_px, valve_cy - neck_r_px, (cx - valve_r_px) - (fx + t_px), neck_r_px * 2.0))
        # Right neck
        painter.drawRect(QRectF(cx + valve_r_px, valve_cy - neck_r_px, (fx + l_px - t_px) - (cx + valve_r_px), neck_r_px * 2.0))

        # Flange rings at frame edges
        painter.setPen(QPen(QColor(245, 158, 11), 2))
        painter.setBrush(QBrush(QColor(217, 119, 6)))
        painter.drawRect(QRectF(fx + t_px - 8.0, valve_cy - neck_r_px - 10.0, 16.0, (neck_r_px + 10.0) * 2.0))
        painter.drawRect(QRectF(fx + l_px - t_px - 8.0, valve_cy - neck_r_px - 10.0, 16.0, (neck_r_px + 10.0) * 2.0))

        # 6. Dual Hydraulic Actuator Cylinders
        act_r_px = (p.actuator_dia_mm / 2.0) * scale
        painter.setPen(QPen(QColor(220, 38, 38), 2))
        painter.setBrush(QBrush(QColor(185, 28, 28)))
        # Left actuator barrel
        painter.drawRect(QRectF(cx - valve_r_px - 50.0 * scale, valve_cy - act_r_px, 45.0 * scale, act_r_px * 2.0))
        # Right actuator barrel
        painter.drawRect(QRectF(cx + valve_r_px + 5.0 * scale, valve_cy - act_r_px, 45.0 * scale, act_r_px * 2.0))

        # 7. Top ROV Torque Tool Receptacle Bucket
        bucket_w_px = 75.0 * scale
        bucket_h_px = 90.0 * scale
        bucket_poly = QPolygonF([
            QPointF(cx - bucket_w_px / 2.0, valve_cy - valve_r_px - bucket_h_px),
            QPointF(cx + bucket_w_px / 2.0, valve_cy - valve_r_px - bucket_h_px),
            QPointF(cx + bucket_w_px * 0.35, valve_cy - valve_r_px),
            QPointF(cx - bucket_w_px * 0.35, valve_cy - valve_r_px),
        ])
        painter.setPen(QPen(QColor(251, 191, 36), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11)))
        painter.drawPolygon(bucket_poly)

        # 8. Rigging Lifting Padeyes (4 units)
        for px in [fx + 10.0, fx + l_px - 35.0 * scale]:
            painter.setPen(QPen(QColor(249, 115, 22), 2))
            painter.setBrush(QBrush(QColor(234, 88, 12)))
            painter.drawRect(QRectF(px, fy - 45.0 * scale, 25.0 * scale, 45.0 * scale))
            painter.setPen(QPen(QColor(255, 255, 255), 1.5))
            painter.drawEllipse(QPointF(px + 12.5 * scale, fy - 22.5 * scale), 6.0 * scale, 6.0 * scale)

        # 9. Sacrificial Zinc Anodes
        anode_w_px = 65.0 * scale
        anode_h_px = 25.0 * scale
        painter.setPen(QPen(QColor(148, 163, 184), 1.5))
        painter.setBrush(QBrush(QColor(203, 213, 225)))
        painter.drawRect(QRectF(fx + 60.0 * scale, fy + h_px - t_px - anode_h_px, anode_w_px, anode_h_px))
        painter.drawRect(QRectF(fx + l_px - 60.0 * scale - anode_w_px, fy + h_px - t_px - anode_h_px, anode_w_px, anode_h_px))

        # HUD Annotation Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(226, 232, 240))
        painter.drawText(15, 25, "Tekla Component 1039: Subsea Pipeline Isolation Valve Skid")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 45, f"Chassis: {p.chassis_length_mm:.0f} x {p.chassis_width_mm:.0f} x {p.chassis_height_mm:.0f} mm (RHS {p.chassis_tube_size_mm:.0f}x{p.chassis_tube_thk_mm:.0f})")
        painter.drawText(15, 62, f"Valve: {p.nominal_pipe_size_inch:.0f}\" NB ({p.valve_body_material}) | Design P: {p.design_pressure_mpa:.0f} MPa ({p.design_pressure_mpa*10:.0f} bar)")
        painter.drawText(15, 79, f"Actuator: {p.actuator_count}x Spring-Return (OD {p.actuator_dia_mm:.0f} mm) | ROV: {p.rov_bucket_standard}")
        painter.drawText(15, 96, f"Hoop Stress: {r.valve_hoop_stress_mpa:.1f} MPa | Snag Bending: {r.cage_snag_stress_mpa:.1f} MPa ({p.rov_snag_load_kn:.0f} kN)")

        # Status badge
        badge_color = QColor(22, 163, 74) if r.status == "PASS" else QColor(220, 38, 38)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 180, 15, 165, 30), 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(w - 180, 15, 165, 30), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")


class SubseaPipelineValveSkidDialog(QDialog):
    """
    Interactive CAD Dialog for Tekla Component 1039 (Subsea Pipeline Valve Skid).
    """

    valve_skid_applied = Signal(dict)

    def __init__(self, params: Optional[SubseaPipelineValveSkidParameters] = None, target_obj=None, parent=None):
        super().__init__(parent)
        self.params = params or SubseaPipelineValveSkidParameters()
        self.target_obj = target_obj
        self._updating = False

        self.setWindowTitle("Subsea Pipeline Valve Skid (Tekla 1039) - API 6D SS / ISO 13628-15")
        self.resize(960, 640)
        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Chassis & Valve
        tab_valve = QWidget()
        form_valve = QFormLayout(tab_valve)

        self.combo_type = QComboBox()
        for t in SubseaValveType:
            self.combo_type.addItem(t.value.replace("_", " ").title(), t)
        self.combo_type.currentIndexChanged.connect(self._on_param_changed)
        form_valve.addRow("Valve Type:", self.combo_type)

        self.spin_chassis_len = QDoubleSpinBox()
        self.spin_chassis_len.setRange(1600.0, 5000.0)
        self.spin_chassis_len.setSuffix(" mm")
        self.spin_chassis_len.valueChanged.connect(self._on_param_changed)
        form_valve.addRow("Chassis Length:", self.spin_chassis_len)

        self.spin_chassis_wid = QDoubleSpinBox()
        self.spin_chassis_wid.setRange(1200.0, 4000.0)
        self.spin_chassis_wid.setSuffix(" mm")
        self.spin_chassis_wid.valueChanged.connect(self._on_param_changed)
        form_valve.addRow("Chassis Width:", self.spin_chassis_wid)

        self.spin_chassis_h = QDoubleSpinBox()
        self.spin_chassis_h.setRange(1200.0, 3500.0)
        self.spin_chassis_h.setSuffix(" mm")
        self.spin_chassis_h.valueChanged.connect(self._on_param_changed)
        form_valve.addRow("Chassis Height:", self.spin_chassis_h)

        self.spin_tube_size = QDoubleSpinBox()
        self.spin_tube_size.setRange(80.0, 200.0)
        self.spin_tube_size.setSuffix(" mm")
        self.spin_tube_size.valueChanged.connect(self._on_param_changed)
        form_valve.addRow("Chassis RHS Size:", self.spin_tube_size)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(200.0, 900.0)
        self.spin_pipe_od.setSuffix(" mm")
        self.spin_pipe_od.valueChanged.connect(self._on_param_changed)
        form_valve.addRow("Pipeline Outer Dia:", self.spin_pipe_od)

        self.spin_valve_od = QDoubleSpinBox()
        self.spin_valve_od.setRange(400.0, 1500.0)
        self.spin_valve_od.setSuffix(" mm")
        self.spin_valve_od.valueChanged.connect(self._on_param_changed)
        form_valve.addRow("Valve Body OD:", self.spin_valve_od)

        self.spin_valve_thk = QDoubleSpinBox()
        self.spin_valve_thk.setRange(25.0, 120.0)
        self.spin_valve_thk.setSuffix(" mm")
        self.spin_valve_thk.valueChanged.connect(self._on_param_changed)
        form_valve.addRow("Valve Wall Thk:", self.spin_valve_thk)

        self.tabs.addTab(tab_valve, "Chassis & Valve")

        # Tab 2: Actuator & Loads
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_pressure = QDoubleSpinBox()
        self.spin_pressure.setRange(10.0, 69.0)
        self.spin_pressure.setSuffix(" MPa")
        self.spin_pressure.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Design Pressure:", self.spin_pressure)

        self.spin_actuator_dia = QDoubleSpinBox()
        self.spin_actuator_dia.setRange(250.0, 800.0)
        self.spin_actuator_dia.setSuffix(" mm")
        self.spin_actuator_dia.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Actuator Barrel Dia:", self.spin_actuator_dia)

        self.spin_snag_load = QDoubleSpinBox()
        self.spin_snag_load.setRange(20.0, 150.0)
        self.spin_snag_load.setSuffix(" kN")
        self.spin_snag_load.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("ROV Snag Load:", self.spin_snag_load)

        self.spin_torque = QDoubleSpinBox()
        self.spin_torque.setRange(500.0, 10000.0)
        self.spin_torque.setSuffix(" Nm")
        self.spin_torque.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("ROV Torque Limit:", self.spin_torque)

        self.spin_skid_weight = QDoubleSpinBox()
        self.spin_skid_weight.setRange(30.0, 400.0)
        self.spin_skid_weight.setSuffix(" kN")
        self.spin_skid_weight.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Skid Dry Weight:", self.spin_skid_weight)

        self.spin_anode_count = QSpinBox()
        self.spin_anode_count.setRange(2, 16)
        self.spin_anode_count.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Sacrificial Zinc Anodes:", self.spin_anode_count)

        self.tabs.addTab(tab_loads, "Actuator & Loads")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+U)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = SubseaPipelineValveSkidPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_type.findData(p.valve_type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self.spin_chassis_len.setValue(p.chassis_length_mm)
        self.spin_chassis_wid.setValue(p.chassis_width_mm)
        self.spin_chassis_h.setValue(p.chassis_height_mm)
        self.spin_tube_size.setValue(p.chassis_tube_size_mm)
        self.spin_pipe_od.setValue(p.pipeline_od_mm)
        self.spin_valve_od.setValue(p.valve_body_od_mm)
        self.spin_valve_thk.setValue(p.valve_wall_thk_mm)
        self.spin_pressure.setValue(p.design_pressure_mpa)
        self.spin_actuator_dia.setValue(p.actuator_dia_mm)
        self.spin_snag_load.setValue(p.rov_snag_load_kn)
        self.spin_torque.setValue(p.rov_torque_limit_nm)
        self.spin_skid_weight.setValue(p.skid_dry_weight_kn)
        self.spin_anode_count.setValue(p.anode_count)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.valve_type = self.combo_type.currentData()
        p.chassis_length_mm = self.spin_chassis_len.value()
        p.chassis_width_mm = self.spin_chassis_wid.value()
        p.chassis_height_mm = self.spin_chassis_h.value()
        p.chassis_tube_size_mm = self.spin_tube_size.value()
        p.pipeline_od_mm = self.spin_pipe_od.value()
        p.valve_body_od_mm = self.spin_valve_od.value()
        p.valve_wall_thk_mm = self.spin_valve_thk.value()
        p.design_pressure_mpa = self.spin_pressure.value()
        p.actuator_dia_mm = self.spin_actuator_dia.value()
        p.rov_snag_load_kn = self.spin_snag_load.value()
        p.rov_torque_limit_nm = self.spin_torque.value()
        p.skid_dry_weight_kn = self.spin_skid_weight.value()
        p.anode_count = self.spin_anode_count.value()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaPipelineValveSkidEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.valve_skid_applied.emit({
            "component_type": "SUBSEA_PIPELINE_VALVE_SKID_1039",
            "macro_number": 1039,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
