"""
gui/dialogs/offshore_flare_rest_platform_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Topsides Modular
Flare Stack Intermediate Rest Platform & Ladder Safety Cage (Tekla Macro S32).
Shortcut: Ctrl+Alt+Shift+V.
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

from core.offshore_flare_rest_platform_engine import (
    OffshoreFlareRestPlatformParameters, OffshoreFlareRestPlatformReport,
    OffshoreFlareRestPlatformEngine, FlarePlatformShape
)


class OffshoreFlareRestPlatformPreviewWidget(QWidget):
    """
    Real-time 2D CAD plan canvas rendering the central flare riser column,
    inner mounting collar, 6 radial cantilever beams, hexagonal outer fascia chords,
    bar grating deck, corrugated stainless thermal heat shield, and safety ladder with hoop cage.
    """

    def __init__(self, params: OffshoreFlareRestPlatformParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreFlareRestPlatformEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreFlareRestPlatformParameters, report: OffshoreFlareRestPlatformReport):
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
        diam = p.platform_span_mm + 500.0
        scale = min((w * 0.75) / diam, (h * 0.70) / diam)

        riser_r_px = (p.flare_riser_od_mm / 2.0) * scale
        outer_r_px = (p.platform_span_mm / 2.0) * scale
        inner_r_px = riser_r_px + 20.0 * scale

        # 1. Hexagonal Outer Perimeter Envelope & Heat Shield Wall
        hex_points = []
        for i in range(6):
            angle = (2.0 * math.pi * i) / 6.0
            hx = cx + outer_r_px * math.cos(angle)
            hy = cy + outer_r_px * math.sin(angle)
            hex_points.append(QPointF(hx, hy))

        painter.setPen(QPen(QColor(226, 232, 240), 3))
        painter.setBrush(QBrush(QColor(30, 41, 59)))
        painter.drawPolygon(QPolygonF(hex_points))

        # Bar Grating Floor Fill Pattern
        painter.setPen(QPen(QColor(71, 85, 105), 1, Qt.PenStyle.DotLine))
        painter.setBrush(QBrush(QColor(15, 23, 42)))
        painter.drawEllipse(QPointF(cx, cy), outer_r_px - 8.0, outer_r_px - 8.0)

        # 2. Six Radial Cantilever Outrigger Beams (HE 180 A)
        painter.setPen(QPen(QColor(2, 132, 199), 3))
        for i in range(p.radial_spoke_count):
            angle = (2.0 * math.pi * i) / p.radial_spoke_count
            x1 = cx + inner_r_px * math.cos(angle)
            y1 = cy + inner_r_px * math.sin(angle)
            x2 = cx + outer_r_px * math.cos(angle)
            y2 = cy + outer_r_px * math.sin(angle)
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        # 3. Inner Circumferential Collar Clamped to Flare Riser
        painter.setPen(QPen(QColor(14, 165, 233), 2))
        painter.setBrush(QBrush(QColor(51, 65, 85)))
        painter.drawEllipse(QPointF(cx, cy), inner_r_px, inner_r_px)

        # 4. Central Flare Riser Column (Center core)
        painter.setPen(QPen(QColor(245, 158, 11), 2))
        painter.setBrush(QBrush(QColor(217, 119, 6)))
        painter.drawEllipse(QPointF(cx, cy), riser_r_px, riser_r_px)

        # 5. Stainless Steel Thermal Heat Shield / Wind Wall Outer Rim
        painter.setPen(QPen(QColor(241, 245, 249), 2, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), outer_r_px + 8.0 * scale, outer_r_px + 8.0 * scale)

        # 6. Vertical Access Safety Ladder & Circular Safety Hoop Cage
        lad_dist = inner_r_px + (outer_r_px - inner_r_px) * 0.50
        lad_cx = cx + lad_dist
        lad_cy = cy

        # Ladder Stringers
        painter.setPen(QPen(QColor(234, 179, 8), 2))
        painter.setBrush(QBrush(QColor(202, 138, 4)))
        painter.drawRect(QRectF(lad_cx - 8.0, lad_cy - 18.0, 16.0, 36.0))

        # Circular Safety Hoop Cage Ring
        cage_r_px = 25.0 * scale
        painter.setPen(QPen(QColor(251, 191, 36), 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(lad_cx + 10.0, lad_cy), cage_r_px, cage_r_px)

        # Self-Closing Safety Gate
        painter.setPen(QPen(QColor(239, 68, 68), 2))
        painter.drawLine(lad_cx - 15.0, lad_cy - 18.0, lad_cx - 15.0, lad_cy + 18.0)

        # HUD Annotation Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(226, 232, 240))
        painter.drawText(15, 25, "Tekla Macro S32: Offshore Flare Stack Rest Platform")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 45, f"Riser OD: {p.flare_riser_od_mm:.0f} mm | Span: {p.platform_span_mm:.0f} mm ({p.platform_shape.value})")
        painter.drawText(15, 62, f"Cantilevers: {p.radial_spoke_count}x {p.primary_beam_profile} | Walkway: {p.walkway_clear_width_mm:.0f} mm clear")
        painter.drawText(15, 79, f"Heat Shield: H={p.heat_shield_height_mm:.0f} mm ({p.heat_shield_grade}) | Wind: {p.wind_drag_speed_mps:.0f} m/s ({r.wind_pressure_kpa:.2f} kPa)")
        painter.drawText(15, 96, f"Outrigger M: {r.outrigger_cantilever_moment_knm:.1f} kNm | Slide Stroke: {r.thermal_slide_stroke_mm:.1f} mm")

        # Status badge
        badge_color = QColor(22, 163, 74) if r.status == "PASS" else QColor(220, 38, 38)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 180, 15, 165, 30), 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(w - 180, 15, 165, 30), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")


class OffshoreFlareRestPlatformDialog(QDialog):
    """
    Interactive CAD Dialog for Tekla Macro S32 (Offshore Flare Rest Platform).
    """

    flare_platform_applied = Signal(dict)

    def __init__(self, params: Optional[OffshoreFlareRestPlatformParameters] = None, target_obj=None, parent=None):
        super().__init__(parent)
        self.params = params or OffshoreFlareRestPlatformParameters()
        self.target_obj = target_obj
        self._updating = False

        self.setWindowTitle("Offshore Flare Rest Platform (Tekla S32) - ISO 19902 / API RP 521")
        self.resize(960, 640)
        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Platform Framing
        tab_frame = QWidget()
        form_frame = QFormLayout(tab_frame)

        self.combo_shape = QComboBox()
        for s in FlarePlatformShape:
            self.combo_shape.addItem(s.value.replace("_", " ").title(), s)
        self.combo_shape.currentIndexChanged.connect(self._on_param_changed)
        form_frame.addRow("Platform Shape:", self.combo_shape)

        self.spin_riser_od = QDoubleSpinBox()
        self.spin_riser_od.setRange(600.0, 3000.0)
        self.spin_riser_od.setSuffix(" mm")
        self.spin_riser_od.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Flare Riser Outer Dia:", self.spin_riser_od)

        self.spin_platform_span = QDoubleSpinBox()
        self.spin_platform_span.setRange(2000.0, 6000.0)
        self.spin_platform_span.setSuffix(" mm")
        self.spin_platform_span.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Platform Outer Span:", self.spin_platform_span)

        self.spin_walkway_w = QDoubleSpinBox()
        self.spin_walkway_w.setRange(600.0, 1800.0)
        self.spin_walkway_w.setSuffix(" mm")
        self.spin_walkway_w.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Walkway Clear Width:", self.spin_walkway_w)

        self.spin_beam_depth = QDoubleSpinBox()
        self.spin_beam_depth.setRange(120.0, 300.0)
        self.spin_beam_depth.setSuffix(" mm")
        self.spin_beam_depth.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Outrigger Beam Depth:", self.spin_beam_depth)

        self.spin_spoke_count = QSpinBox()
        self.spin_spoke_count.setRange(4, 12)
        self.spin_spoke_count.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Radial Outrigger Count:", self.spin_spoke_count)

        self.tabs.addTab(tab_frame, "Platform Framing")

        # Tab 2: Shield & Ladder
        tab_shield = QWidget()
        form_shield = QFormLayout(tab_shield)

        self.spin_shield_h = QDoubleSpinBox()
        self.spin_shield_h.setRange(1000.0, 3500.0)
        self.spin_shield_h.setSuffix(" mm")
        self.spin_shield_h.valueChanged.connect(self._on_param_changed)
        form_shield.addRow("Heat Shield Height:", self.spin_shield_h)

        self.spin_wind_speed = QDoubleSpinBox()
        self.spin_wind_speed.setRange(20.0, 70.0)
        self.spin_wind_speed.setSuffix(" m/s")
        self.spin_wind_speed.valueChanged.connect(self._on_param_changed)
        form_shield.addRow("Extreme Wind Speed:", self.spin_wind_speed)

        self.spin_live_load = QDoubleSpinBox()
        self.spin_live_load.setRange(2.0, 10.0)
        self.spin_live_load.setSuffix(" kPa")
        self.spin_live_load.valueChanged.connect(self._on_param_changed)
        form_shield.addRow("Maintenance Live Load:", self.spin_live_load)

        self.spin_ladder_h = QDoubleSpinBox()
        self.spin_ladder_h.setRange(1500.0, 6000.0)
        self.spin_ladder_h.setSuffix(" mm")
        self.spin_ladder_h.valueChanged.connect(self._on_param_changed)
        form_shield.addRow("Safety Ladder Height:", self.spin_ladder_h)

        self.spin_slide_clearance = QDoubleSpinBox()
        self.spin_slide_clearance.setRange(10.0, 100.0)
        self.spin_slide_clearance.setSuffix(" mm")
        self.spin_slide_clearance.valueChanged.connect(self._on_param_changed)
        form_shield.addRow("Thermal Expansion Stroke:", self.spin_slide_clearance)

        self.tabs.addTab(tab_shield, "Shield & Ladder")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+V)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = OffshoreFlareRestPlatformPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_shape.findData(p.platform_shape)
        if idx >= 0:
            self.combo_shape.setCurrentIndex(idx)
        self.spin_riser_od.setValue(p.flare_riser_od_mm)
        self.spin_platform_span.setValue(p.platform_span_mm)
        self.spin_walkway_w.setValue(p.walkway_clear_width_mm)
        self.spin_beam_depth.setValue(p.primary_beam_depth_mm)
        self.spin_spoke_count.setValue(p.radial_spoke_count)
        self.spin_shield_h.setValue(p.heat_shield_height_mm)
        self.spin_wind_speed.setValue(p.wind_drag_speed_mps)
        self.spin_live_load.setValue(p.live_load_kpa)
        self.spin_ladder_h.setValue(p.ladder_cage_height_mm)
        self.spin_slide_clearance.setValue(p.sliding_shoe_clearance_mm)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.platform_shape = self.combo_shape.currentData()
        p.flare_riser_od_mm = self.spin_riser_od.value()
        p.platform_span_mm = self.spin_platform_span.value()
        p.walkway_clear_width_mm = self.spin_walkway_w.value()
        p.primary_beam_depth_mm = self.spin_beam_depth.value()
        p.radial_spoke_count = self.spin_spoke_count.value()
        p.heat_shield_height_mm = self.spin_shield_h.value()
        p.wind_drag_speed_mps = self.spin_wind_speed.value()
        p.live_load_kpa = self.spin_live_load.value()
        p.ladder_cage_height_mm = self.spin_ladder_h.value()
        p.sliding_shoe_clearance_mm = self.spin_slide_clearance.value()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreFlareRestPlatformEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.flare_platform_applied.emit({
            "component_type": "OFFSHORE_FLARE_REST_PLATFORM_S32",
            "macro_number": 32,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
