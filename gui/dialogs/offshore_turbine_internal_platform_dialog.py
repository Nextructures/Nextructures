"""
gui/dialogs/offshore_turbine_internal_platform_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Wind
Turbine Monopile Internal Cable Deck & Access Air-Tight Platform (Tekla Macro S49).
Shortcut: Ctrl+Alt+Shift+R.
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

from core.offshore_turbine_internal_platform_engine import (
    OffshoreTurbineInternalPlatformParameters, OffshoreTurbineInternalPlatformReport,
    OffshoreTurbineInternalPlatformEngine, InternalPlatformType
)


class OffshoreTurbineInternalPlatformPreviewWidget(QWidget):
    """
    Real-time 2D CAD plan canvas rendering the circular monopile interior,
    welded perimeter ring girder, 8 radial spoke girders, central hub drum node,
    continuous airtight deck plate, array cable conduits, winch mounting skid,
    and sealed personnel access hatch.
    """

    def __init__(self, params: OffshoreTurbineInternalPlatformParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreTurbineInternalPlatformEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreTurbineInternalPlatformParameters, report: OffshoreTurbineInternalPlatformReport):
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
        diam = p.monopile_internal_dia_mm + 600.0
        scale = min((w * 0.75) / diam, (h * 0.70) / diam)

        mono_r_px = (p.monopile_internal_dia_mm / 2.0) * scale
        ring_d_px = p.ring_girder_depth_mm * scale
        hub_r_px = (p.central_hub_dia_mm / 2.0) * scale

        # 1. Monopile Shell Wall Outer Boundary
        painter.setPen(QPen(QColor(71, 85, 105), 3))
        painter.setBrush(QBrush(QColor(30, 41, 59)))
        painter.drawEllipse(QPointF(cx, cy), mono_r_px + 12.0 * scale, mono_r_px + 12.0 * scale)

        # 2. Airtight Deck Plate Membrane Face
        painter.setPen(QPen(QColor(56, 189, 248), 1.5))
        painter.setBrush(QBrush(QColor(15, 23, 42)))
        painter.drawEllipse(QPointF(cx, cy), mono_r_px, mono_r_px)

        # 3. Perimeter Ring Girder Flange
        painter.setPen(QPen(QColor(14, 165, 233), 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), mono_r_px - ring_d_px, mono_r_px - ring_d_px)

        # 4. Central Hub Drum Node
        painter.setPen(QPen(QColor(2, 132, 199), 2))
        painter.setBrush(QBrush(QColor(30, 58, 95)))
        painter.drawEllipse(QPointF(cx, cy), hub_r_px, hub_r_px)

        # 5. Radial Spoke Girders (8 beams)
        painter.setPen(QPen(QColor(56, 189, 248), 3))
        for i in range(p.spoke_beam_count):
            angle = (2.0 * math.pi * i) / p.spoke_beam_count
            x1 = cx + hub_r_px * math.cos(angle)
            y1 = cy + hub_r_px * math.sin(angle)
            x2 = cx + (mono_r_px - ring_d_px) * math.cos(angle)
            y2 = cy + (mono_r_px - ring_d_px) * math.sin(angle)
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        # 6. Winch Mounting Foundation Skid Grillage Beams (Left sector)
        winch_w_px = 1400.0 * scale
        winch_d_px = 800.0 * scale
        painter.setPen(QPen(QColor(220, 38, 38), 2))
        painter.setBrush(QBrush(QColor(153, 27, 27, 140)))
        painter.drawRect(QRectF(cx - mono_r_px * 0.65, cy - winch_d_px / 2.0, winch_w_px, winch_d_px))

        # 7. Airtight Personnel Access Hatch (Lower right quadrant)
        hatch_size_px = p.access_hatch_size_mm * scale
        hatch_x = cx + mono_r_px * 0.28
        hatch_y = cy + mono_r_px * 0.28
        painter.setPen(QPen(QColor(234, 179, 8), 2))
        painter.setBrush(QBrush(QColor(202, 138, 4, 180)))
        painter.drawRect(QRectF(hatch_x, hatch_y, hatch_size_px, hatch_size_px))

        # 8. Array Cable Penetration Aperture Conduits (3 units)
        c_r_px = (p.cable_aperture_dia_mm / 2.0) * scale
        for i in range(p.cable_hangoff_aperture_count):
            angle_rad = math.radians(45.0 + i * 35.0)
            c_dist = mono_r_px * 0.65
            c_x = cx + c_dist * math.cos(angle_rad)
            c_y = cy - c_dist * math.sin(angle_rad)
            painter.setPen(QPen(QColor(13, 148, 136), 2))
            painter.setBrush(QBrush(QColor(15, 118, 110)))
            painter.drawEllipse(QPointF(c_x, c_y), c_r_px, c_r_px)
            # Inner hole
            painter.setPen(QPen(QColor(245, 158, 11), 1.5))
            painter.drawEllipse(QPointF(c_x, c_y), c_r_px * 0.6, c_r_px * 0.6)

        # 9. Copper Earthing Ring Busbar (Dashed gold ring)
        painter.setPen(QPen(QColor(217, 119, 6), 1.5, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        busbar_r_px = mono_r_px - ring_d_px - 30.0 * scale
        painter.drawEllipse(QPointF(cx, cy), busbar_r_px, busbar_r_px)

        # HUD Annotation Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(226, 232, 240))
        painter.drawText(15, 25, "Tekla Macro S49: Offshore Turbine Monopile Internal Cable Deck")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 45, f"Monopile ID: {p.monopile_internal_dia_mm:.0f} mm | Perimeter Ring: D {p.ring_girder_depth_mm:.0f} mm x t {p.ring_girder_thk_mm:.0f} mm")
        painter.drawText(15, 62, f"Radial Spokes: {p.spoke_beam_count}x {p.spoke_beam_profile} | Hub: OD {p.central_hub_dia_mm:.0f} mm")
        painter.drawText(15, 79, f"Airtight Seal Differential: {p.internal_pressure_differential_kpa:.1f} kPa | Winch Pull: {p.winch_pull_load_kn:.0f} kN")
        painter.drawText(15, 96, f"Cable Conduits: {p.cable_hangoff_aperture_count}x OD {p.cable_aperture_dia_mm:.0f} mm | Hatch: {p.access_hatch_size_mm:.0f}x{p.access_hatch_size_mm:.0f} mm")

        # Status badge
        badge_color = QColor(22, 163, 74) if r.status == "PASS" else QColor(220, 38, 38)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 180, 15, 165, 30), 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(w - 180, 15, 165, 30), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")


class OffshoreTurbineInternalPlatformDialog(QDialog):
    """
    Interactive CAD Dialog for Tekla Macro S49 (Offshore Turbine Internal Platform).
    """

    internal_platform_applied = Signal(dict)

    def __init__(self, params: Optional[OffshoreTurbineInternalPlatformParameters] = None, target_obj=None, parent=None):
        super().__init__(parent)
        self.params = params or OffshoreTurbineInternalPlatformParameters()
        self.target_obj = target_obj
        self._updating = False

        self.setWindowTitle("Offshore Turbine Internal Platform (Tekla S49) - DNV-ST-0126 / ISO 19902")
        self.resize(960, 640)
        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Platform & Girders
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_type = QComboBox()
        for t in InternalPlatformType:
            self.combo_type.addItem(t.value.replace("_", " ").title(), t)
        self.combo_type.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Platform Deck Type:", self.combo_type)

        self.spin_monopile_dia = QDoubleSpinBox()
        self.spin_monopile_dia.setRange(4000.0, 12000.0)
        self.spin_monopile_dia.setSuffix(" mm")
        self.spin_monopile_dia.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Monopile Internal Dia:", self.spin_monopile_dia)

        self.spin_ring_depth = QDoubleSpinBox()
        self.spin_ring_depth.setRange(250.0, 800.0)
        self.spin_ring_depth.setSuffix(" mm")
        self.spin_ring_depth.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Perimeter Ring Depth:", self.spin_ring_depth)

        self.spin_ring_thk = QDoubleSpinBox()
        self.spin_ring_thk.setRange(15.0, 60.0)
        self.spin_ring_thk.setSuffix(" mm")
        self.spin_ring_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Perimeter Ring Thk:", self.spin_ring_thk)

        self.spin_spoke_count = QSpinBox()
        self.spin_spoke_count.setRange(4, 16)
        self.spin_spoke_count.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Radial Spoke Count:", self.spin_spoke_count)

        self.spin_membrane_thk = QDoubleSpinBox()
        self.spin_membrane_thk.setRange(8.0, 30.0)
        self.spin_membrane_thk.setSuffix(" mm")
        self.spin_membrane_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Airtight Membrane Thk:", self.spin_membrane_thk)

        self.spin_hub_dia = QDoubleSpinBox()
        self.spin_hub_dia.setRange(400.0, 1500.0)
        self.spin_hub_dia.setSuffix(" mm")
        self.spin_hub_dia.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Central Hub Drum Dia:", self.spin_hub_dia)

        self.tabs.addTab(tab_geom, "Platform & Girders")

        # Tab 2: Penetrations & Loads
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_cable_count = QSpinBox()
        self.spin_cable_count.setRange(1, 8)
        self.spin_cable_count.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Cable Conduit Count:", self.spin_cable_count)

        self.spin_cable_dia = QDoubleSpinBox()
        self.spin_cable_dia.setRange(200.0, 600.0)
        self.spin_cable_dia.setSuffix(" mm")
        self.spin_cable_dia.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Cable Conduit OD:", self.spin_cable_dia)

        self.spin_winch_pull = QDoubleSpinBox()
        self.spin_winch_pull.setRange(100.0, 1000.0)
        self.spin_winch_pull.setSuffix(" kN")
        self.spin_winch_pull.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Dynamic Winch Pull:", self.spin_winch_pull)

        self.spin_live_load = QDoubleSpinBox()
        self.spin_live_load.setRange(2.0, 15.0)
        self.spin_live_load.setSuffix(" kPa")
        self.spin_live_load.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Deck Live Load:", self.spin_live_load)

        self.spin_diff_pressure = QDoubleSpinBox()
        self.spin_diff_pressure.setRange(5.0, 50.0)
        self.spin_diff_pressure.setSuffix(" kPa")
        self.spin_diff_pressure.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Differential Pressure:", self.spin_diff_pressure)

        self.spin_hatch_size = QDoubleSpinBox()
        self.spin_hatch_size.setRange(600.0, 1500.0)
        self.spin_hatch_size.setSuffix(" mm")
        self.spin_hatch_size.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Access Hatch Size:", self.spin_hatch_size)

        self.tabs.addTab(tab_loads, "Penetrations & Loads")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+R)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = OffshoreTurbineInternalPlatformPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_type.findData(p.platform_type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self.spin_monopile_dia.setValue(p.monopile_internal_dia_mm)
        self.spin_ring_depth.setValue(p.ring_girder_depth_mm)
        self.spin_ring_thk.setValue(p.ring_girder_thk_mm)
        self.spin_spoke_count.setValue(p.spoke_beam_count)
        self.spin_membrane_thk.setValue(p.membrane_plate_thk_mm)
        self.spin_hub_dia.setValue(p.central_hub_dia_mm)
        self.spin_cable_count.setValue(p.cable_hangoff_aperture_count)
        self.spin_cable_dia.setValue(p.cable_aperture_dia_mm)
        self.spin_winch_pull.setValue(p.winch_pull_load_kn)
        self.spin_live_load.setValue(p.deck_live_load_kpa)
        self.spin_diff_pressure.setValue(p.internal_pressure_differential_kpa)
        self.spin_hatch_size.setValue(p.access_hatch_size_mm)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.platform_type = self.combo_type.currentData()
        p.monopile_internal_dia_mm = self.spin_monopile_dia.value()
        p.ring_girder_depth_mm = self.spin_ring_depth.value()
        p.ring_girder_thk_mm = self.spin_ring_thk.value()
        p.spoke_beam_count = self.spin_spoke_count.value()
        p.membrane_plate_thk_mm = self.spin_membrane_thk.value()
        p.central_hub_dia_mm = self.spin_hub_dia.value()
        p.cable_hangoff_aperture_count = self.spin_cable_count.value()
        p.cable_aperture_dia_mm = self.spin_cable_dia.value()
        p.winch_pull_load_kn = self.spin_winch_pull.value()
        p.deck_live_load_kpa = self.spin_live_load.value()
        p.internal_pressure_differential_kpa = self.spin_diff_pressure.value()
        p.access_hatch_size_mm = self.spin_hatch_size.value()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreTurbineInternalPlatformEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.internal_platform_applied.emit({
            "component_type": "OFFSHORE_TURBINE_INTERNAL_PLATFORM_S49",
            "macro_number": 49,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
