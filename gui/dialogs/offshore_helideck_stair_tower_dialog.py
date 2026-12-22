"""
gui/dialogs/offshore_helideck_stair_tower_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Topsides
Helideck Access Stair Tower & Cantilever Landing (Tekla Macro S31).
Shortcut: Ctrl+Alt+Shift+Z.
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

from core.offshore_helideck_stair_tower_engine import (
    OffshoreHelideckStairTowerParameters, OffshoreHelideckStairTowerReport,
    OffshoreHelideckStairTowerEngine, StairTowerLayout
)


class OffshoreHelideckStairTowerPreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the 4 vertical tubular column legs,
    multi-tier horizontal ledgers, intermediate cantilever rest landings,
    inclined stair flight stringers, steps, safety handrails, and base anchorage shoes.
    """

    def __init__(self, params: OffshoreHelideckStairTowerParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreHelideckStairTowerEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreHelideckStairTowerParameters, report: OffshoreHelideckStairTowerReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.40
        cy = h * 0.90

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w, h) / (p.tower_total_height_mm + 2000.0)

        tower_h = p.tower_total_height_mm * scale
        tower_w = p.tower_width_mm * scale
        leg_r = (p.column_leg_od_mm / 2.0) * scale

        # 1. Base Deck Mounting Shoes
        base_y = cy
        painter.setBrush(QBrush(QColor("#e11d48")))
        painter.setPen(QPen(QColor("#be123c"), 2))
        painter.drawRect(QRectF(cx - tower_w / 2.0 - 15, base_y - 6, 30, 12))
        painter.drawRect(QRectF(cx + tower_w / 2.0 - 15, base_y - 6, 30, 12))

        # 2. Main Vertical Column Legs (Left & Right Front Projections)
        painter.setPen(QPen(QColor("#0284c7"), 4))
        painter.drawLine(cx - tower_w / 2.0, base_y, cx - tower_w / 2.0, base_y - tower_h)
        painter.drawLine(cx + tower_w / 2.0, base_y, cx + tower_w / 2.0, base_y - tower_h)

        # 3. Horizontal Ledger Tiers & Diagonal Bracing
        num_tiers = 4
        tier_h = tower_h / num_tiers
        painter.setPen(QPen(QColor("#0369a1"), 2))
        for t in range(num_tiers):
            ty = base_y - (t + 1) * tier_h
            painter.drawLine(cx - tower_w / 2.0, ty, cx + tower_w / 2.0, ty)
            # Diagonal X-brace
            ty_prev = base_y - t * tier_h
            painter.setPen(QPen(QColor("#0284c7"), 1.5, Qt.PenStyle.DashLine))
            painter.drawLine(cx - tower_w / 2.0, ty_prev, cx + tower_w / 2.0, ty)
            painter.drawLine(cx + tower_w / 2.0, ty_prev, cx - tower_w / 2.0, ty)
            painter.setPen(QPen(QColor("#0369a1"), 2))

        # 4. Intermediate Cantilever Rest Landings
        land_w = p.landing_length_mm * scale
        num_flights = p.landing_count + 1
        flight_h = tower_h / num_flights
        for i in range(p.landing_count):
            ly = base_y - (i + 1) * flight_h
            painter.setBrush(QBrush(QColor("#f59e0b")))
            painter.setPen(QPen(QColor("#d97706"), 2))
            painter.drawRect(QRectF(cx + tower_w / 2.0, ly - 6, land_w, 12))
            # Handrail on landing
            painter.setPen(QPen(QColor("#eab308"), 2))
            painter.drawLine(cx + tower_w / 2.0 + land_w, ly - 6, cx + tower_w / 2.0 + land_w, ly - 36)
            painter.drawLine(cx + tower_w / 2.0, ly - 36, cx + tower_w / 2.0 + land_w, ly - 36)

        # 5. Inclined Stair Flights & Steps
        painter.setPen(QPen(QColor("#f97316"), 3))
        for f in range(num_flights):
            sy_start = base_y - f * flight_h
            sy_end = base_y - (f + 1) * flight_h
            sx_start = cx - tower_w / 2.0 if f % 2 == 0 else cx + tower_w / 2.0
            sx_end = cx + tower_w / 2.0 if f % 2 == 0 else cx - tower_w / 2.0
            painter.drawLine(sx_start, sy_start, sx_end, sy_end)

            # Draw small step teeth
            painter.setPen(QPen(QColor("#fdba74"), 1))
            steps = 5
            for s in range(steps):
                st_x = sx_start + (s / steps) * (sx_end - sx_start)
                st_y = sy_start + (s / steps) * (sy_end - sy_start)
                painter.drawLine(st_x, st_y, st_x + 8, st_y)
            painter.setPen(QPen(QColor("#f97316"), 3))

        # 6. Elevated Helideck Landing Floor at Top
        top_y = base_y - tower_h
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.setPen(QPen(QColor("#059669"), 2))
        painter.drawRect(QRectF(cx - tower_w / 2.0 - 20, top_y - 10, tower_w + land_w + 30, 16))

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Offshore Helideck Access Stair Tower (Tekla S31)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"Height: {p.tower_total_height_mm:.0f} mm | Width: {p.tower_width_mm:.0f} mm | Leg CHS: \u00d8{p.column_leg_od_mm:.1f}x{p.column_leg_thk_mm:.1f} mm")
        painter.drawText(20, 64, f"Overturning Wind Moment: {r.wind_overturning_moment_knm:.1f} kN.m | Max Leg Comp: {r.max_leg_compression_kn:.1f} kN (Util: {r.column_leg_utilization:.3f})")
        painter.drawText(20, 80, f"Stair Stringer Bending: {r.stringer_bending_stress_mpa:.1f} MPa (Util: {r.stringer_bending_utilization:.3f})")
        painter.drawText(20, 96, f"Landing Cantilever Stress: {r.landing_cantilever_stress_mpa:.1f} MPa | Anchor Shear: {r.base_anchor_shear_stress_mpa:.1f} MPa")

        # Status badge
        is_pass = r.status == "PASS"
        badge_bg = QColor("#10b981") if is_pass else QColor("#ef4444")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 180, 16, 160, 28), 6, 6)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 180, 16, 160, 28), Qt.AlignmentFlag.AlignCenter,
                         f"{r.status}: UTIL {r.overall_utilization:.3f}")


class OffshoreHelideckStairTowerDialog(QDialog):
    """
    Tekla Structures 2022 Parity interactive dialog for Offshore Topsides
    Helideck Access Stair Tower & Cantilever Landing (Macro S31 / Ctrl+Alt+Shift+Z).
    """

    stair_tower_applied = Signal(dict)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj or {}
        self.params = OffshoreHelideckStairTowerParameters()
        self._updating = False

        self.setWindowTitle("Offshore Helideck Stair Tower (Tekla S31) - CAP 437 / ISO 19902")
        self.resize(1020, 660)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Tower Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_layout = QComboBox()
        for l in StairTowerLayout:
            self.combo_layout.addItem(l.value.replace("_", " ").title(), l)
        self.combo_layout.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Tower Layout:", self.combo_layout)

        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(4000.0, 25000.0)
        self.spin_height.setSuffix(" mm")
        self.spin_height.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Tower Total Height:", self.spin_height)

        self.spin_width = QDoubleSpinBox()
        self.spin_width.setRange(1600.0, 5000.0)
        self.spin_width.setSuffix(" mm")
        self.spin_width.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Tower Width:", self.spin_width)

        self.spin_leg_od = QDoubleSpinBox()
        self.spin_leg_od.setRange(140.0, 450.0)
        self.spin_leg_od.setSuffix(" mm")
        self.spin_leg_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Column Leg CHS OD:", self.spin_leg_od)

        self.spin_leg_thk = QDoubleSpinBox()
        self.spin_leg_thk.setRange(8.0, 35.0)
        self.spin_leg_thk.setSuffix(" mm")
        self.spin_leg_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Column Leg Wall Thk:", self.spin_leg_thk)

        self.spin_stair_w = QDoubleSpinBox()
        self.spin_stair_w.setRange(800.0, 2000.0)
        self.spin_stair_w.setSuffix(" mm")
        self.spin_stair_w.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Clear Stair Width:", self.spin_stair_w)

        self.spin_incline = QDoubleSpinBox()
        self.spin_incline.setRange(30.0, 45.0)
        self.spin_incline.setSuffix(" \u00b0")
        self.spin_incline.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Stair Incline Slope:", self.spin_incline)

        self.tabs.addTab(tab_geom, "Tower Geometry")

        # Tab 2: Landings & Wind
        tab_land = QWidget()
        form_land = QFormLayout(tab_land)

        self.spin_landings = QSpinBox()
        self.spin_landings.setRange(1, 6)
        self.spin_landings.valueChanged.connect(self._on_param_changed)
        form_land.addRow("Intermediate Landings:", self.spin_landings)

        self.spin_landing_len = QDoubleSpinBox()
        self.spin_landing_len.setRange(1000.0, 3000.0)
        self.spin_landing_len.setSuffix(" mm")
        self.spin_landing_len.valueChanged.connect(self._on_param_changed)
        form_land.addRow("Landing Projection:", self.spin_landing_len)

        self.spin_wind_speed = QDoubleSpinBox()
        self.spin_wind_speed.setRange(20.0, 70.0)
        self.spin_wind_speed.setSuffix(" m/s")
        self.spin_wind_speed.valueChanged.connect(self._on_param_changed)
        form_land.addRow("Extreme Wind Speed:", self.spin_wind_speed)

        self.spin_live_load = QDoubleSpinBox()
        self.spin_live_load.setRange(2.0, 10.0)
        self.spin_live_load.setSuffix(" kPa")
        self.spin_live_load.valueChanged.connect(self._on_param_changed)
        form_land.addRow("Crowd Egress Live Load:", self.spin_live_load)

        self.spin_handrail_h = QDoubleSpinBox()
        self.spin_handrail_h.setRange(900.0, 1400.0)
        self.spin_handrail_h.setSuffix(" mm")
        self.spin_handrail_h.valueChanged.connect(self._on_param_changed)
        form_land.addRow("Safety Handrail Height:", self.spin_handrail_h)

        self.spin_bracket_thk = QDoubleSpinBox()
        self.spin_bracket_thk.setRange(20.0, 70.0)
        self.spin_bracket_thk.setSuffix(" mm")
        self.spin_bracket_thk.valueChanged.connect(self._on_param_changed)
        form_land.addRow("Base Shoe Plate Thk:", self.spin_bracket_thk)

        self.tabs.addTab(tab_land, "Landings & Wind")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+Z)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = OffshoreHelideckStairTowerPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_layout.findData(p.tower_layout)
        if idx >= 0:
            self.combo_layout.setCurrentIndex(idx)
        self.spin_height.setValue(p.tower_total_height_mm)
        self.spin_width.setValue(p.tower_width_mm)
        self.spin_leg_od.setValue(p.column_leg_od_mm)
        self.spin_leg_thk.setValue(p.column_leg_thk_mm)
        self.spin_stair_w.setValue(p.stair_width_mm)
        self.spin_incline.setValue(p.stair_incline_deg)
        self.spin_landings.setValue(p.landing_count)
        self.spin_landing_len.setValue(p.landing_length_mm)
        self.spin_wind_speed.setValue(p.wind_speed_mps)
        self.spin_live_load.setValue(p.stair_live_load_kpa)
        self.spin_handrail_h.setValue(p.handrail_height_mm)
        self.spin_bracket_thk.setValue(p.base_bracket_thk_mm)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.tower_layout = self.combo_layout.currentData()
        p.tower_total_height_mm = self.spin_height.value()
        p.tower_width_mm = self.spin_width.value()
        p.column_leg_od_mm = self.spin_leg_od.value()
        p.column_leg_thk_mm = self.spin_leg_thk.value()
        p.stair_width_mm = self.spin_stair_w.value()
        p.stair_incline_deg = self.spin_incline.value()
        p.landing_count = self.spin_landings.value()
        p.landing_length_mm = self.spin_landing_len.value()
        p.wind_speed_mps = self.spin_wind_speed.value()
        p.stair_live_load_kpa = self.spin_live_load.value()
        p.handrail_height_mm = self.spin_handrail_h.value()
        p.base_bracket_thk_mm = self.spin_bracket_thk.value()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreHelideckStairTowerEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        is_pass = report.status == "PASS"
        color = "#10b981" if is_pass else "#ef4444"
        self.lbl_status.setText(
            f"Status: {report.status} | Util: {report.overall_utilization:.3f} | Governing: {report.governing_mode}"
        )
        self.lbl_status.setStyleSheet(
            f"padding: 6px; font-weight: bold; border-radius: 4px; background-color: {color}; color: white;"
        )

    def _on_apply(self):
        data = {
            "component": "OffshoreHelideckStairTower",
            "macro": "S31",
            "params": self.params,
            "report": OffshoreHelideckStairTowerEngine(self.params).calculate()
        }
        self.stair_tower_applied.emit(data)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            self.accept()
