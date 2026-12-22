"""
gui/dialogs/offshore_tp_monorail_crane_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Wind Jacket
Transition Piece Internal Monorail Crane Girder & Hoist Trolley Run (Tekla Macro S33).
Shortcut: Ctrl+Alt+Shift+T.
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

from core.offshore_tp_monorail_crane_engine import (
    OffshoreTpMonorailCraneParameters, OffshoreTpMonorailCraneReport,
    OffshoreTpMonorailCraneEngine, TpMonorailArrangement
)


class OffshoreTpMonorailCranePreviewWidget(QWidget):
    """
    Real-time 2D CAD plan canvas rendering the Transition Piece circular hull,
    curved monorail runway I-beam, radial suspension outrigger brackets,
    traveling electric chain hoist trolley, track wheels, and end buffer stops.
    """

    def __init__(self, params: OffshoreTpMonorailCraneParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreTpMonorailCraneEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreTpMonorailCraneParameters, report: OffshoreTpMonorailCraneReport):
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
        diam = p.tp_internal_dia_mm + 600.0
        scale = min((w * 0.75) / diam, (h * 0.70) / diam)

        tp_r_px = (p.tp_internal_dia_mm / 2.0) * scale
        mono_r_px = p.monorail_radius_mm * scale
        flange_w_px = p.runway_flange_width_mm * scale

        # 1. Transition Piece Internal Shell Wall Outer Arc
        painter.setPen(QPen(QColor(71, 85, 105), 3))
        painter.setBrush(QBrush(QColor(15, 23, 42)))
        painter.drawEllipse(QPointF(cx, cy), tp_r_px + 8.0 * scale, tp_r_px + 8.0 * scale)

        # 2. Radial Suspension Outrigger Brackets (8 units)
        painter.setPen(QPen(QColor(14, 165, 233), 2))
        painter.setBrush(QBrush(QColor(51, 65, 85)))
        for i in range(p.outrigger_bracket_count):
            angle = (2.0 * math.pi * i) / p.outrigger_bracket_count
            x1 = cx + mono_r_px * math.cos(angle)
            y1 = cy + mono_r_px * math.sin(angle)
            x2 = cx + tp_r_px * math.cos(angle)
            y2 = cy + tp_r_px * math.sin(angle)
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

            # Suspension Hanger Drop Rod Marker
            painter.setPen(QPen(QColor(245, 158, 11), 2))
            painter.setBrush(QBrush(QColor(217, 119, 6)))
            painter.drawEllipse(QPointF(x1, y1), 5.0, 5.0)
            painter.setPen(QPen(QColor(14, 165, 233), 2))

        # 3. Curved Monorail Runway Ring Beam (HE 300 B)
        painter.setPen(QPen(QColor(2, 132, 199), 3))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), mono_r_px, mono_r_px)

        # Flange boundaries
        painter.setPen(QPen(QColor(56, 189, 248), 1, Qt.PenStyle.DashLine))
        painter.drawEllipse(QPointF(cx, cy), mono_r_px - flange_w_px / 2.0, mono_r_px - flange_w_px / 2.0)
        painter.drawEllipse(QPointF(cx, cy), mono_r_px + flange_w_px / 2.0, mono_r_px + flange_w_px / 2.0)

        # 4. Traveling Electric Chain Hoist & Trolley Carriage
        trolley_angle = math.radians(45.0)
        tx = cx + mono_r_px * math.cos(trolley_angle)
        ty = cy + mono_r_px * math.sin(trolley_angle)
        painter.setPen(QPen(QColor(220, 38, 38), 2))
        painter.setBrush(QBrush(QColor(185, 28, 28)))
        trolley_box = QRectF(tx - 25.0, ty - 20.0, 50.0, 40.0)
        painter.drawRect(trolley_box)

        # Track Wheels (4 wheels)
        painter.setPen(QPen(QColor(245, 158, 11), 1.5))
        painter.setBrush(QBrush(QColor(234, 179, 8)))
        painter.drawEllipse(QPointF(tx - 18.0, ty - 15.0), 4.0, 4.0)
        painter.drawEllipse(QPointF(tx + 18.0, ty - 15.0), 4.0, 4.0)
        painter.drawEllipse(QPointF(tx - 18.0, ty + 15.0), 4.0, 4.0)
        painter.drawEllipse(QPointF(tx + 18.0, ty + 15.0), 4.0, 4.0)

        # Swivel Cargo Hook
        painter.setPen(QPen(QColor(251, 191, 36), 2))
        painter.drawEllipse(QPointF(tx, ty), 6.0, 6.0)

        # 5. Travel Buffer Stops (Forward & Aft)
        bx1 = cx + mono_r_px
        by1 = cy
        painter.setPen(QPen(QColor(234, 179, 8), 2))
        painter.setBrush(QBrush(QColor(202, 138, 4)))
        painter.drawRect(QRectF(bx1 - 8.0, by1 - 15.0, 16.0, 30.0))

        # HUD Annotation Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(226, 232, 240))
        painter.drawText(15, 25, "Tekla Macro S33: TP Internal Monorail Crane Girder")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 45, f"TP ID: {p.tp_internal_dia_mm:.0f} mm | Runway Radius: {p.monorail_radius_mm:.0f} mm ({p.runway_profile})")
        painter.drawText(15, 62, f"Hoist WLL: {p.hoist_rated_load_tonnes:.1f} t (DAF={p.dynamic_hoist_factor:.2f}) | P_total = {r.total_factored_hoist_load_kn:.1f} kN")
        painter.drawText(15, 79, f"Wheel Load: {r.wheel_load_kn:.1f} kN | Arc Span: {r.runway_arc_span_mm:.0f} mm ({p.outrigger_bracket_count} Outriggers)")
        painter.drawText(15, 96, f"Flange Bending: {r.local_flange_bending_stress_mpa:.1f} MPa | Hanger Rod T: {r.hanger_rod_tension_kn:.1f} kN")

        # Status badge
        badge_color = QColor(22, 163, 74) if r.status == "PASS" else QColor(220, 38, 38)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 180, 15, 165, 30), 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(w - 180, 15, 165, 30), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")


class OffshoreTpMonorailCraneDialog(QDialog):
    """
    Interactive CAD Dialog for Tekla Macro S33 (Offshore TP Monorail Crane).
    """

    tp_monorail_applied = Signal(dict)

    def __init__(self, params: Optional[OffshoreTpMonorailCraneParameters] = None, target_obj=None, parent=None):
        super().__init__(parent)
        self.params = params or OffshoreTpMonorailCraneParameters()
        self.target_obj = target_obj
        self._updating = False

        self.setWindowTitle("Offshore TP Internal Monorail Crane (Tekla S33) - BS EN 13001 / DNV-ST-0126")
        self.resize(960, 640)
        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Runway & TP
        tab_runway = QWidget()
        form_runway = QFormLayout(tab_runway)

        self.combo_type = QComboBox()
        for t in TpMonorailArrangement:
            self.combo_type.addItem(t.value.replace("_", " ").title(), t)
        self.combo_type.currentIndexChanged.connect(self._on_param_changed)
        form_runway.addRow("Monorail Arrangement:", self.combo_type)

        self.spin_tp_dia = QDoubleSpinBox()
        self.spin_tp_dia.setRange(4000.0, 10000.0)
        self.spin_tp_dia.setSuffix(" mm")
        self.spin_tp_dia.valueChanged.connect(self._on_param_changed)
        form_runway.addRow("TP Internal Diameter:", self.spin_tp_dia)

        self.spin_monorail_r = QDoubleSpinBox()
        self.spin_monorail_r.setRange(1800.0, 4800.0)
        self.spin_monorail_r.setSuffix(" mm")
        self.spin_monorail_r.valueChanged.connect(self._on_param_changed)
        form_runway.addRow("Runway Radius:", self.spin_monorail_r)

        self.spin_depth = QDoubleSpinBox()
        self.spin_depth.setRange(200.0, 500.0)
        self.spin_depth.setSuffix(" mm")
        self.spin_depth.valueChanged.connect(self._on_param_changed)
        form_runway.addRow("Beam Depth:", self.spin_depth)

        self.spin_flange_w = QDoubleSpinBox()
        self.spin_flange_w.setRange(150.0, 400.0)
        self.spin_flange_w.setSuffix(" mm")
        self.spin_flange_w.valueChanged.connect(self._on_param_changed)
        form_runway.addRow("Flange Width:", self.spin_flange_w)

        self.spin_tf = QDoubleSpinBox()
        self.spin_tf.setRange(10.0, 30.0)
        self.spin_tf.setSuffix(" mm")
        self.spin_tf.valueChanged.connect(self._on_param_changed)
        form_runway.addRow("Flange Thickness:", self.spin_tf)

        self.tabs.addTab(tab_runway, "Runway & TP")

        # Tab 2: Hoist & Outriggers
        tab_hoist = QWidget()
        form_hoist = QFormLayout(tab_hoist)

        self.spin_hoist_wll = QDoubleSpinBox()
        self.spin_hoist_wll.setRange(1.0, 20.0)
        self.spin_hoist_wll.setSuffix(" t")
        self.spin_hoist_wll.valueChanged.connect(self._on_param_changed)
        form_hoist.addRow("Hoist Rated WLL:", self.spin_hoist_wll)

        self.spin_hoist_weight = QDoubleSpinBox()
        self.spin_hoist_weight.setRange(2.0, 30.0)
        self.spin_hoist_weight.setSuffix(" kN")
        self.spin_hoist_weight.valueChanged.connect(self._on_param_changed)
        form_hoist.addRow("Hoist Self Weight:", self.spin_hoist_weight)

        self.spin_daf = QDoubleSpinBox()
        self.spin_daf.setRange(1.10, 1.60)
        self.spin_daf.setSingleStep(0.05)
        self.spin_daf.valueChanged.connect(self._on_param_changed)
        form_hoist.addRow("Dynamic Load DAF:", self.spin_daf)

        self.spin_outriggers = QSpinBox()
        self.spin_outriggers.setRange(4, 16)
        self.spin_outriggers.valueChanged.connect(self._on_param_changed)
        form_hoist.addRow("Outrigger Bracket Count:", self.spin_outriggers)

        self.spin_rod_dia = QDoubleSpinBox()
        self.spin_rod_dia.setRange(24.0, 60.0)
        self.spin_rod_dia.setSuffix(" mm")
        self.spin_rod_dia.valueChanged.connect(self._on_param_changed)
        form_hoist.addRow("Drop Hanger Rod Dia:", self.spin_rod_dia)

        self.spin_wheels = QSpinBox()
        self.spin_wheels.setRange(4, 12)
        self.spin_wheels.valueChanged.connect(self._on_param_changed)
        form_hoist.addRow("Trolley Wheel Count:", self.spin_wheels)

        self.tabs.addTab(tab_hoist, "Hoist & Outriggers")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+T)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = OffshoreTpMonorailCranePreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_type.findData(p.monorail_type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self.spin_tp_dia.setValue(p.tp_internal_dia_mm)
        self.spin_monorail_r.setValue(p.monorail_radius_mm)
        self.spin_depth.setValue(p.runway_depth_mm)
        self.spin_flange_w.setValue(p.runway_flange_width_mm)
        self.spin_tf.setValue(p.runway_tf_mm)
        self.spin_hoist_wll.setValue(p.hoist_rated_load_tonnes)
        self.spin_hoist_weight.setValue(p.hoist_self_weight_kn)
        self.spin_daf.setValue(p.dynamic_hoist_factor)
        self.spin_outriggers.setValue(p.outrigger_bracket_count)
        self.spin_rod_dia.setValue(p.hanger_rod_dia_mm)
        self.spin_wheels.setValue(p.trolley_wheel_count)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.monorail_type = self.combo_type.currentData()
        p.tp_internal_dia_mm = self.spin_tp_dia.value()
        p.monorail_radius_mm = self.spin_monorail_r.value()
        p.runway_depth_mm = self.spin_depth.value()
        p.runway_flange_width_mm = self.spin_flange_w.value()
        p.runway_tf_mm = self.spin_tf.value()
        p.hoist_rated_load_tonnes = self.spin_hoist_wll.value()
        p.hoist_self_weight_kn = self.spin_hoist_weight.value()
        p.dynamic_hoist_factor = self.spin_daf.value()
        p.outrigger_bracket_count = self.spin_outriggers.value()
        p.hanger_rod_dia_mm = self.spin_rod_dia.value()
        p.trolley_wheel_count = self.spin_wheels.value()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreTpMonorailCraneEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.tp_monorail_applied.emit({
            "component_type": "OFFSHORE_TP_MONORAIL_CRANE_S33",
            "macro_number": 33,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
