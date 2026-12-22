"""
gui/dialogs/offshore_monopile_anode_cage_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Wind Monopile Anode Cage
& Bracelet Grounding Boss (Tekla Macro S38).
Shortcut: Ctrl+Alt+Shift+L.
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

from core.offshore_monopile_anode_cage_engine import (
    OffshoreMonopileAnodeCageParameters, OffshoreMonopileAnodeCageReport,
    OffshoreMonopileAnodeCageEngine, MonopileAnodeCageType
)


class OffshoreMonopileAnodeCagePreviewWidget(QWidget):
    """
    Real-time 2D CAD plan / cross-section canvas rendering the Monopile Anode Cage frame,
    curved chords, anode ingots, radial standoff hull brackets, and grounding bosses.
    """

    def __init__(self, params: OffshoreMonopileAnodeCageParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreMonopileAnodeCageEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreMonopileAnodeCageParameters, report: OffshoreMonopileAnodeCageReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.40
        cy = h * 0.52

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        r_mono = p.monopile_dia_mm / 2.0
        r_cage = p.cage_radius_mm
        scale = (w * 0.45) / max(100.0, r_cage * 1.15)

        r_mono_px = r_mono * scale
        r_cage_px = r_cage * scale
        arc_half_deg = p.cage_arc_deg / 2.0

        # 1. Monopile Outer Hull Shell Arc
        painter.setPen(QPen(QColor("#475569"), 3, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        rect_mono = QRectF(cx - r_mono_px, cy - r_mono_px, 2.0 * r_mono_px, 2.0 * r_mono_px)
        # Span arc in degrees * 16 for QPainter
        start_angle = int((-arc_half_deg - 10.0) * 16)
        span_angle = int((p.cage_arc_deg + 20.0) * 16)
        painter.drawArc(rect_mono, start_angle, span_angle)

        # 2. Outer Curved Anode Cage Tubular Chord Arc
        painter.setPen(QPen(QColor("#0284c7"), 3.5))
        rect_cage = QRectF(cx - r_cage_px, cy - r_cage_px, 2.0 * r_cage_px, 2.0 * r_cage_px)
        start_cage_angle = int(-arc_half_deg * 16)
        span_cage_angle = int(p.cage_arc_deg * 16)
        painter.drawArc(rect_cage, start_cage_angle, span_cage_angle)

        # 3. Radial Standoff Clamping Brackets (Hull to Cage)
        bracket_angles = [-arc_half_deg * 0.8, 0.0, arc_half_deg * 0.8]
        painter.setPen(QPen(QColor("#38bdf8"), 2.5))
        painter.setBrush(QBrush(QColor("#0369a1")))
        for b_ang in bracket_angles:
            rad = math.radians(b_ang)
            x_m = cx + r_mono_px * math.cos(rad)
            y_m = cy - r_mono_px * math.sin(rad)
            x_c = cx + r_cage_px * math.cos(rad)
            y_c = cy - r_cage_px * math.sin(rad)
            painter.drawLine(int(x_m), int(y_m), int(x_c), int(y_c))
            # Buffer pad at hull
            painter.drawRect(QRectF(x_m - 5, y_m - 8, 10, 16))

        # 4. Sacrificial Anode Bar Ingots mounted on outer circumference
        anode_angles = [-arc_half_deg * 0.65, -arc_half_deg * 0.25, arc_half_deg * 0.25, arc_half_deg * 0.65]
        anode_w_px = 14.0
        anode_l_px = 32.0
        for idx, a_ang in enumerate(anode_angles):
            rad = math.radians(a_ang)
            x_a = cx + (r_cage_px + 12.0) * math.cos(rad)
            y_a = cy - (r_cage_px + 12.0) * math.sin(rad)
            painter.save()
            painter.translate(x_a, y_a)
            painter.rotate(-a_ang)
            painter.setPen(QPen(QColor("#94a3b8"), 1.5))
            painter.setBrush(QBrush(QColor("#cbd5e1")))
            painter.drawRoundedRect(QRectF(-anode_l_px / 2.0, -anode_w_px / 2.0, anode_l_px, anode_w_px), 3, 3)
            # Steel core pipe
            painter.setPen(QPen(QColor("#475569"), 1))
            painter.drawLine(int(-anode_l_px / 2.0 - 4), 0, int(anode_l_px / 2.0 + 4), 0)
            painter.restore()

        # 5. Continuity Bonding Grounding Boss Studs
        ground_ang = -arc_half_deg * 0.4
        rad_g = math.radians(ground_ang)
        x_g = cx + r_mono_px * math.cos(rad_g)
        y_g = cy - r_mono_px * math.sin(rad_g)
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawEllipse(QPointF(x_g, y_g), 6, 6)
        # Copper jumper lead
        painter.setPen(QPen(QColor("#b45309"), 2, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(x_g), int(y_g), int(cx + r_cage_px * math.cos(rad_g)), int(cy - r_cage_px * math.sin(rad_g)))

        # Dimension / Info HUD
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(16, 26, "Monopile Sacrificial Anode Cage (Tekla S38)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(16, 44, f"DNV-RP-B401 / DNV-ST-0126 | Monopile \u00d8{p.monopile_dia_mm:.0f}mm | Cage R{p.cage_radius_mm:.0f}mm")
        painter.drawText(16, 60, f"Anodes: {p.anode_count}x {p.anode_mass_kg:.0f}kg Al-Zn-In ({r.total_anode_mass_kg:.0f}kg total)")
        painter.drawText(16, 76, f"Current: {r.available_protective_current_a:.1f}A avail vs {r.required_protective_current_a:.1f}A req (25yr life)")

        # Result badge
        status_bg = QColor("#15803d") if r.status == "PASS" else QColor("#b91c1c")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(status_bg))
        painter.drawRoundedRect(QRectF(w - 180, 16, 164, 48), 6, 6)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(int(w - 170), 34, f"{r.status}: Util {r.overall_utilization:.3f}")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(int(w - 170), 52, f"Gov: {r.governing_mode[:14]}")


class OffshoreMonopileAnodeCageDialog(QDialog):
    """
    Parametric dialog for Offshore Wind Monopile Anode Cage (Tekla Macro S38).
    Shortcut: Ctrl+Alt+Shift+L.
    """
    anode_cage_applied = Signal(dict)

    def __init__(self, target_obj=None, parent=None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = OffshoreMonopileAnodeCageParameters()
        self._updating = False

        self.setWindowTitle("Offshore Wind Monopile Anode Cage (Macro S38)")
        self.resize(1020, 680)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        # Left panel: Input controls
        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Monopile & Cage Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_type = QComboBox()
        for t in MonopileAnodeCageType:
            self.combo_type.addItem(t.value.replace("_", " ").title(), t)
        self.combo_type.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Cage Configuration:", self.combo_type)

        self.spin_mono_dia = QDoubleSpinBox()
        self.spin_mono_dia.setRange(4000.0, 12000.0)
        self.spin_mono_dia.setSuffix(" mm")
        self.spin_mono_dia.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Monopile Outer Dia:", self.spin_mono_dia)

        self.spin_cage_rad = QDoubleSpinBox()
        self.spin_cage_rad.setRange(2200.0, 6500.0)
        self.spin_cage_rad.setSuffix(" mm")
        self.spin_cage_rad.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Cage Standoff Radius:", self.spin_cage_rad)

        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(1500.0, 5000.0)
        self.spin_height.setSuffix(" mm")
        self.spin_height.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Cage Frame Height:", self.spin_height)

        self.spin_arc = QDoubleSpinBox()
        self.spin_arc.setRange(45.0, 360.0)
        self.spin_arc.setSuffix(" deg")
        self.spin_arc.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Angular Arc Segment:", self.spin_arc)

        self.spin_tube_od = QDoubleSpinBox()
        self.spin_tube_od.setRange(114.3, 323.9)
        self.spin_tube_od.setSuffix(" mm")
        self.spin_tube_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Frame Tubular OD:", self.spin_tube_od)

        self.spin_tube_thk = QDoubleSpinBox()
        self.spin_tube_thk.setRange(6.0, 25.0)
        self.spin_tube_thk.setSuffix(" mm")
        self.spin_tube_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Frame Tubular Wall:", self.spin_tube_thk)

        self.tabs.addTab(tab_geom, "Cage Geometry")

        # Tab 2: CP Anodes & Environment
        tab_cp = QWidget()
        form_cp = QFormLayout(tab_cp)

        self.spin_anode_count = QSpinBox()
        self.spin_anode_count.setRange(2, 24)
        self.spin_anode_count.valueChanged.connect(self._on_param_changed)
        form_cp.addRow("Anode Bars Count:", self.spin_anode_count)

        self.spin_anode_mass = QDoubleSpinBox()
        self.spin_anode_mass.setRange(100.0, 600.0)
        self.spin_anode_mass.setSuffix(" kg")
        self.spin_anode_mass.valueChanged.connect(self._on_param_changed)
        form_cp.addRow("Mass per Anode Ingot:", self.spin_anode_mass)

        self.spin_life = QDoubleSpinBox()
        self.spin_life.setRange(10.0, 40.0)
        self.spin_life.setSuffix(" yrs")
        self.spin_life.valueChanged.connect(self._on_param_changed)
        form_cp.addRow("Design Service Life:", self.spin_life)

        self.spin_drag = QDoubleSpinBox()
        self.spin_drag.setRange(50.0, 800.0)
        self.spin_drag.setSuffix(" kN")
        self.spin_drag.valueChanged.connect(self._on_param_changed)
        form_cp.addRow("Wave/Current Drag Force:", self.spin_drag)

        self.tabs.addTab(tab_cp, "CP & Hydrodynamics")
        left_panel.addWidget(self.tabs)

        # Status and Action Buttons
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+L)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        # Right panel: 2D Live Preview Canvas
        self.preview = OffshoreMonopileAnodeCagePreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_type.findData(p.cage_type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self.spin_mono_dia.setValue(p.monopile_dia_mm)
        self.spin_cage_rad.setValue(p.cage_radius_mm)
        self.spin_height.setValue(p.cage_height_mm)
        self.spin_arc.setValue(p.cage_arc_deg)
        self.spin_tube_od.setValue(p.frame_tube_od_mm)
        self.spin_tube_thk.setValue(p.frame_tube_thk_mm)
        self.spin_anode_count.setValue(p.anode_count)
        self.spin_anode_mass.setValue(p.anode_mass_kg)
        self.spin_life.setValue(p.design_life_years)
        self.spin_drag.setValue(p.wave_current_drag_kn)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.cage_type = self.combo_type.currentData()
        p.monopile_dia_mm = self.spin_mono_dia.value()
        p.cage_radius_mm = self.spin_cage_rad.value()
        p.cage_height_mm = self.spin_height.value()
        p.cage_arc_deg = self.spin_arc.value()
        p.frame_tube_od_mm = self.spin_tube_od.value()
        p.frame_tube_thk_mm = self.spin_tube_thk.value()
        p.anode_count = self.spin_anode_count.value()
        p.anode_mass_kg = self.spin_anode_mass.value()
        p.design_life_years = self.spin_life.value()
        p.wave_current_drag_kn = self.spin_drag.value()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreMonopileAnodeCageEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.anode_cage_applied.emit({
            "component_type": "OFFSHORE_MONOPILE_ANODE_CAGE_S38",
            "macro_number": 38,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
