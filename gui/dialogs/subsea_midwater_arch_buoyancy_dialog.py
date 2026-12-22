"""
gui/dialogs/subsea_midwater_arch_buoyancy_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Mid-Water Arch (MWA)
Buoyancy Tank Saddle Clamp & Tether Linkage (Tekla Component 1045).
Shortcut: Ctrl+Alt+Shift+O.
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

from core.subsea_midwater_arch_buoyancy_engine import (
    SubseaMidwaterArchBuoyancyParameters, SubseaMidwaterArchBuoyancyReport,
    SubseaMidwaterArchBuoyancyEngine, MidwaterArchType
)


class SubseaMidwaterArchBuoyancyPreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the cylindrical buoyancy tank barrel,
    torispherical closure bulkheads, curved polyurethane riser gutters, internal ring stiffeners,
    lower tether clevis bracket, alloy pivot pin, and bracelet anodes.
    """

    def __init__(self, params: SubseaMidwaterArchBuoyancyParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaMidwaterArchBuoyancyEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaMidwaterArchBuoyancyParameters, report: SubseaMidwaterArchBuoyancyReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.44

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        total_len = p.arch_barrel_length_mm + 600.0
        total_h = p.arch_barrel_dia_mm + 1200.0
        scale = min((w * 0.78) / total_len, (h * 0.68) / total_h)

        tank_l_px = p.arch_barrel_length_mm * scale
        tank_d_px = p.arch_barrel_dia_mm * scale
        barrel_x = cx - tank_l_px / 2.0
        barrel_y = cy - tank_d_px / 2.0

        # 1. Torispherical End Bulkheads (Elliptical heads on each end)
        head_w = 200.0 * scale
        painter.setPen(QPen(QColor(14, 165, 233), 2))
        painter.setBrush(QBrush(QColor(30, 41, 59)))
        painter.drawPie(QRectF(barrel_x - head_w, barrel_y, head_w * 2.0, tank_d_px), 90 * 16, 180 * 16)
        painter.drawPie(QRectF(barrel_x + tank_l_px - head_w, barrel_y, head_w * 2.0, tank_d_px), 270 * 16, 180 * 16)

        # 2. Cylindrical Buoyancy Shell Barrel
        painter.setPen(QPen(QColor(56, 189, 248), 2))
        painter.setBrush(QBrush(QColor(30, 58, 95)))
        painter.drawRect(QRectF(barrel_x, barrel_y, tank_l_px, tank_d_px))

        # 3. Internal Ring Stiffeners (Dashed vertical lines)
        painter.setPen(QPen(QColor(148, 163, 184), 1.5, Qt.PenStyle.DashLine))
        ring_spacing = tank_l_px / (p.diaphragm_ring_count + 1)
        for i in range(1, p.diaphragm_ring_count + 1):
            rx = barrel_x + i * ring_spacing
            painter.drawLine(rx, barrel_y, rx, barrel_y + tank_d_px)

        # 4. Top Polyurethane Curved Riser Gutters (Arched cradles)
        gutter_w_px = p.riser_gutter_width_mm * scale
        painter.setPen(QPen(QColor(245, 158, 11), 2))
        painter.setBrush(QBrush(QColor(217, 119, 6, 200)))
        step_gutter = (tank_l_px - 300.0 * scale) / max(p.riser_gutter_count - 1, 1)
        for i in range(p.riser_gutter_count):
            gx = (barrel_x + 150.0 * scale) + i * step_gutter - gutter_w_px / 2.0
            gy = barrel_y - 80.0 * scale
            # Draw curved gutter cradle
            cradle_poly = QPolygonF([
                QPointF(gx, gy + 80.0 * scale),
                QPointF(gx - 20.0 * scale, gy),
                QPointF(gx + gutter_w_px + 20.0 * scale, gy),
                QPointF(gx + gutter_w_px, gy + 80.0 * scale),
            ])
            painter.drawPolygon(cradle_poly)

        # 5. Lower Anchor Tether Clevis Bracket & Pivot Pin
        lug_w_px = 300.0 * scale
        lug_h_px = 400.0 * scale
        lug_x = cx - lug_w_px / 2.0
        lug_y = barrel_y + tank_d_px
        painter.setPen(QPen(QColor(2, 132, 199), 2))
        painter.setBrush(QBrush(QColor(51, 65, 85)))
        painter.drawRect(QRectF(lug_x, lug_y, lug_w_px, lug_h_px))

        # Pivot Pin
        pin_r_px = (p.tether_pin_dia_mm / 2.0) * scale
        pin_cy = lug_y + lug_h_px * 0.70
        painter.setPen(QPen(QColor(234, 179, 8), 2))
        painter.setBrush(QBrush(QColor(251, 191, 36)))
        painter.drawEllipse(QPointF(cx, pin_cy), pin_r_px, pin_r_px)

        # Dropped Mooring Tether Link (Lines down)
        painter.setPen(QPen(QColor(168, 85, 247), 3))
        painter.drawLine(cx - 30.0 * scale, pin_cy, cx - 40.0 * scale, h - 30)
        painter.drawLine(cx + 30.0 * scale, pin_cy, cx + 40.0 * scale, h - 30)

        # 6. Sacrificial Zinc Bracelet Anodes
        anode_w_px = 120.0 * scale
        anode_h_px = 50.0 * scale
        painter.setPen(QPen(QColor(148, 163, 184), 1.5))
        painter.setBrush(QBrush(QColor(203, 213, 225)))
        for i in range(2):
            ax = (barrel_x + 80.0 * scale) if i == 0 else (barrel_x + tank_l_px - 80.0 * scale - anode_w_px)
            painter.drawRect(QRectF(ax, barrel_y - anode_h_px, anode_w_px, anode_h_px))

        # HUD Annotation Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(226, 232, 240))
        painter.drawText(15, 25, f"Tekla Component 1045: Subsea Mid-Water Arch (MWA)")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 45, f"Barrel: OD {p.arch_barrel_dia_mm:.0f} mm x L {p.arch_barrel_length_mm:.0f} mm (t={p.barrel_wall_thk_mm:.0f} mm)")
        painter.drawText(15, 62, f"Water Depth: {p.water_depth_m:.0f} m (P_ext = {r.external_pressure_mpa:.2f} MPa)")
        painter.drawText(15, 79, f"Tether Tension: {p.tether_tension_kn:.0f} kN | Pin: dia {p.tether_pin_dia_mm:.0f} mm")
        painter.drawText(15, 96, f"Riser Gutters: {p.riser_gutter_count}x @ MBR {p.riser_gutter_radius_mm:.0f} mm")

        # Status badge
        badge_color = QColor(22, 163, 74) if r.status == "PASS" else QColor(220, 38, 38)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 180, 15, 165, 30), 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(w - 180, 15, 165, 30), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")


class SubseaMidwaterArchBuoyancyDialog(QDialog):
    """
    Interactive CAD Dialog for Tekla Component 1045 (Subsea Mid-Water Arch Buoyancy).
    """

    mwa_buoyancy_applied = Signal(dict)

    def __init__(self, params: Optional[SubseaMidwaterArchBuoyancyParameters] = None, target_obj=None, parent=None):
        super().__init__(parent)
        self.params = params or SubseaMidwaterArchBuoyancyParameters()
        self.target_obj = target_obj
        self._updating = False

        self.setWindowTitle("Subsea Mid-Water Arch Buoyancy Tank (Tekla 1045) - API 17L1 / DNV-ST-F101")
        self.resize(960, 640)
        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Tank & Gutters
        tab_tank = QWidget()
        form_tank = QFormLayout(tab_tank)

        self.combo_type = QComboBox()
        for t in MidwaterArchType:
            self.combo_type.addItem(t.value.replace("_", " ").title(), t)
        self.combo_type.currentIndexChanged.connect(self._on_param_changed)
        form_tank.addRow("Arch Arch-Type:", self.combo_type)

        self.spin_barrel_dia = QDoubleSpinBox()
        self.spin_barrel_dia.setRange(1000.0, 3500.0)
        self.spin_barrel_dia.setSuffix(" mm")
        self.spin_barrel_dia.valueChanged.connect(self._on_param_changed)
        form_tank.addRow("Buoyancy Tank Shell OD:", self.spin_barrel_dia)

        self.spin_barrel_len = QDoubleSpinBox()
        self.spin_barrel_len.setRange(1500.0, 8000.0)
        self.spin_barrel_len.setSuffix(" mm")
        self.spin_barrel_len.valueChanged.connect(self._on_param_changed)
        form_tank.addRow("Tank Shell Length:", self.spin_barrel_len)

        self.spin_wall_thk = QDoubleSpinBox()
        self.spin_wall_thk.setRange(12.0, 60.0)
        self.spin_wall_thk.setSuffix(" mm")
        self.spin_wall_thk.valueChanged.connect(self._on_param_changed)
        form_tank.addRow("Pressure Wall Thk:", self.spin_wall_thk)

        self.spin_gutter_count = QSpinBox()
        self.spin_gutter_count.setRange(1, 8)
        self.spin_gutter_count.valueChanged.connect(self._on_param_changed)
        form_tank.addRow("Riser Gutter Count:", self.spin_gutter_count)

        self.spin_gutter_radius = QDoubleSpinBox()
        self.spin_gutter_radius.setRange(2000.0, 10000.0)
        self.spin_gutter_radius.setSuffix(" mm")
        self.spin_gutter_radius.valueChanged.connect(self._on_param_changed)
        form_tank.addRow("Gutter MBR Radius:", self.spin_gutter_radius)

        self.spin_gutter_width = QDoubleSpinBox()
        self.spin_gutter_width.setRange(200.0, 800.0)
        self.spin_gutter_width.setSuffix(" mm")
        self.spin_gutter_width.valueChanged.connect(self._on_param_changed)
        form_tank.addRow("Gutter Trough Width:", self.spin_gutter_width)

        self.spin_diaphragm_count = QSpinBox()
        self.spin_diaphragm_count.setRange(2, 10)
        self.spin_diaphragm_count.valueChanged.connect(self._on_param_changed)
        form_tank.addRow("Internal Stiffener Rings:", self.spin_diaphragm_count)

        self.tabs.addTab(tab_tank, "Tank & Gutters")

        # Tab 2: Tether & Loads
        tab_tether = QWidget()
        form_tether = QFormLayout(tab_tether)

        self.spin_tether_tension = QDoubleSpinBox()
        self.spin_tether_tension.setRange(500.0, 8000.0)
        self.spin_tether_tension.setSuffix(" kN")
        self.spin_tether_tension.valueChanged.connect(self._on_param_changed)
        form_tether.addRow("Net Tether Upward Tension:", self.spin_tether_tension)

        self.spin_drag = QDoubleSpinBox()
        self.spin_drag.setRange(50.0, 1500.0)
        self.spin_drag.setSuffix(" kN")
        self.spin_drag.valueChanged.connect(self._on_param_changed)
        form_tether.addRow("Hydrodynamic Drag Load:", self.spin_drag)

        self.spin_pin_dia = QDoubleSpinBox()
        self.spin_pin_dia.setRange(80.0, 300.0)
        self.spin_pin_dia.setSuffix(" mm")
        self.spin_pin_dia.valueChanged.connect(self._on_param_changed)
        form_tether.addRow("Tether Pin Dia (42CrMo4):", self.spin_pin_dia)

        self.spin_lug_thk = QDoubleSpinBox()
        self.spin_lug_thk.setRange(30.0, 150.0)
        self.spin_lug_thk.setSuffix(" mm")
        self.spin_lug_thk.valueChanged.connect(self._on_param_changed)
        form_tether.addRow("Tether Lug Plate Thk:", self.spin_lug_thk)

        self.spin_water_depth = QDoubleSpinBox()
        self.spin_water_depth.setRange(50.0, 2000.0)
        self.spin_water_depth.setSuffix(" m")
        self.spin_water_depth.valueChanged.connect(self._on_param_changed)
        form_tether.addRow("Subsea Water Depth:", self.spin_water_depth)

        self.spin_anode_count = QSpinBox()
        self.spin_anode_count.setRange(2, 16)
        self.spin_anode_count.valueChanged.connect(self._on_param_changed)
        form_tether.addRow("Zinc Bracelet Anodes:", self.spin_anode_count)

        self.tabs.addTab(tab_tether, "Tether & Environment")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+O)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = SubseaMidwaterArchBuoyancyPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_type.findData(p.arch_type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self.spin_barrel_dia.setValue(p.arch_barrel_dia_mm)
        self.spin_barrel_len.setValue(p.arch_barrel_length_mm)
        self.spin_wall_thk.setValue(p.barrel_wall_thk_mm)
        self.spin_gutter_count.setValue(p.riser_gutter_count)
        self.spin_gutter_radius.setValue(p.riser_gutter_radius_mm)
        self.spin_gutter_width.setValue(p.riser_gutter_width_mm)
        self.spin_diaphragm_count.setValue(p.diaphragm_ring_count)
        self.spin_tether_tension.setValue(p.tether_tension_kn)
        self.spin_drag.setValue(p.hydrodynamic_drag_kn)
        self.spin_pin_dia.setValue(p.tether_pin_dia_mm)
        self.spin_lug_thk.setValue(p.tether_lug_thk_mm)
        self.spin_water_depth.setValue(p.water_depth_m)
        self.spin_anode_count.setValue(p.anode_count)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.arch_type = self.combo_type.currentData()
        p.arch_barrel_dia_mm = self.spin_barrel_dia.value()
        p.arch_barrel_length_mm = self.spin_barrel_len.value()
        p.barrel_wall_thk_mm = self.spin_wall_thk.value()
        p.riser_gutter_count = self.spin_gutter_count.value()
        p.riser_gutter_radius_mm = self.spin_gutter_radius.value()
        p.riser_gutter_width_mm = self.spin_gutter_width.value()
        p.diaphragm_ring_count = self.spin_diaphragm_count.value()
        p.tether_tension_kn = self.spin_tether_tension.value()
        p.hydrodynamic_drag_kn = self.spin_drag.value()
        p.tether_pin_dia_mm = self.spin_pin_dia.value()
        p.tether_lug_thk_mm = self.spin_lug_thk.value()
        p.water_depth_m = self.spin_water_depth.value()
        p.anode_count = self.spin_anode_count.value()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaMidwaterArchBuoyancyEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.mwa_buoyancy_applied.emit({
            "component_type": "SUBSEA_MIDWATER_ARCH_BUOYANCY_1045",
            "macro_number": 1045,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
