"""
gui/dialogs/offshore_monopile_cable_hangoff_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Offshore Wind Turbine Monopile Internal
Cable Hang-Off Deck Node & Air Seal Collar (Tekla Component S47).
Keyboard Shortcut: Ctrl+Alt+Shift+8
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QGroupBox, QFormLayout, QLabel, QDoubleSpinBox, QSpinBox,
    QComboBox, QPushButton
)

from core.offshore_monopile_cable_hangoff_engine import (
    OffshoreMonopileCableHangoffParameters, OffshoreMonopileCableHangoffReport,
    OffshoreMonopileCableHangoffEngine, CableHangoffArrangement
)


class OffshoreMonopileCableHangoffPreviewWidget(QWidget):
    """2D Live CAD preview canvas for Monopile Cable Hang-Off Deck Node (Component S47)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreMonopileCableHangoffParameters()
        self.engine = OffshoreMonopileCableHangoffEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: OffshoreMonopileCableHangoffParameters, report: OffshoreMonopileCableHangoffReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Wind Platform Background
        painter.fillRect(0, 0, w, h, QColor("#050d1a"))

        # Grid lines
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        p = self.params
        r = self.report

        # Two-view layout: Left = Plan View of Platform Deck; Right = Elevation Section of HOB Hang-Off Flange
        left_cx = w * 0.28
        left_cy = h * 0.52
        right_cx = w * 0.72
        right_cy = h * 0.52

        # ----------------- VIEW 1: PLAN VIEW (Platform Deck & Radial Array) -----------------
        deck_scale = min(w * 0.45 / max(100.0, p.monopile_id_mm * 1.2), h * 0.75 / max(100.0, p.monopile_id_mm * 1.2))
        r_deck_px = (p.monopile_id_mm * 0.5) * deck_scale

        # Monopile Outer Shell Wall Ring
        painter.setPen(QPen(QColor("#475569"), 3))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawEllipse(QPointF(left_cx, left_cy), r_deck_px + 8, r_deck_px + 8)

        # Perimeter Support Corbel Ring
        r_corbel_in_px = (p.monopile_id_mm * 0.5 - p.corbel_support_width_mm) * deck_scale
        painter.setPen(QPen(QColor("#38bdf8"), 2, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor("#0369a1", 60)))
        painter.drawEllipse(QPointF(left_cx, left_cy), r_deck_px, r_deck_px)

        # Platform Deck Plating Fill
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        painter.setBrush(QBrush(QColor("#0284c7", 40)))
        painter.drawEllipse(QPointF(left_cx, left_cy), r_corbel_in_px, r_corbel_in_px)

        # Radial Floor Support Beams (HEB 280)
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        num_beams = max(4, p.radial_beam_count)
        for i in range(num_beams):
            angle_rad = 2.0 * math.pi * i / num_beams
            bx = left_cx + r_deck_px * math.cos(angle_rad)
            by = left_cy + r_deck_px * math.sin(angle_rad)
            painter.drawLine(QPointF(left_cx, left_cy), QPointF(bx, by))

        # Cable Penetration Opening & HOB Collar on Deck (Offset from center)
        cable_offset_x = left_cx + r_deck_px * 0.35
        cable_offset_y = left_cy
        r_flange_px = (p.cable_hangoff_flange_dia_mm * 0.5) * deck_scale * 1.8 # Slightly emphasized for visibility
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#f59e0b", 120)))
        painter.drawEllipse(QPointF(cable_offset_x, cable_offset_y), r_flange_px, r_flange_px)

        # Central Cable Core Hole
        r_cable_px = (p.cable_od_mm * 0.5) * deck_scale * 1.8
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawEllipse(QPointF(cable_offset_x, cable_offset_y), r_cable_px, r_cable_px)

        # Airtight Access Manhole (Opposite side)
        manhole_x = left_cx - r_deck_px * 0.45
        manhole_y = left_cy - r_deck_px * 0.25
        painter.setPen(QPen(QColor("#a855f7"), 1.5))
        painter.setBrush(QBrush(QColor("#a855f7", 80)))
        painter.drawRect(QRectF(manhole_x - 12, manhole_y - 12, 24, 24))

        # View 1 Title
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(int(left_cx - 90), int(h * 0.10), f"PLAN: Internal Deck \u00d8{p.monopile_id_mm:.0f}mm")

        # ----------------- VIEW 2: ELEVATION SECTION (HOB & Cable Gripper) -----------------
        hob_scale = min(w * 0.40 / 1200.0, h * 0.65 / 1000.0)

        # Centerline
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(right_cx), int(right_cy - 120), int(right_cx), int(right_cy + 130))

        # Deck Plate Level
        deck_y = right_cy
        painter.setPen(QPen(QColor("#0284c7"), 3))
        painter.drawLine(int(right_cx - 150), int(deck_y), int(right_cx + 150), int(deck_y))

        # HOB Forged Foundation Flange Collar
        flange_w = (p.cable_hangoff_flange_dia_mm * 0.5) * hob_scale
        flange_h = max(8.0, p.cable_hangoff_flange_thk_mm * hob_scale)
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#f59e0b", 160)))
        # Left flange wing
        painter.drawRect(QRectF(right_cx - flange_w, deck_y - flange_h, flange_w - 20, flange_h))
        # Right flange wing
        painter.drawRect(QRectF(right_cx + 20, deck_y - flange_h, flange_w - 20, flange_h))

        # Foundation Studs
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawLine(int(right_cx - flange_w + 12), int(deck_y - flange_h - 15), int(right_cx - flange_w + 12), int(deck_y + 15))
        painter.drawLine(int(right_cx + flange_w - 12), int(deck_y - flange_h - 15), int(right_cx + flange_w - 12), int(deck_y + 15))

        # Submarine Power Cable Core
        cable_r = (p.cable_od_mm * 0.5) * hob_scale
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(right_cx - cable_r, right_cy - 110, cable_r * 2.0, 220))

        # Armor Wire Wedge Collet Gripper (Tapered Cone)
        collet_top_y = deck_y - flange_h - 55
        collet_bot_y = deck_y - flange_h
        painter.setPen(QPen(QColor("#e11d48"), 2))
        painter.setBrush(QBrush(QColor("#e11d48", 180)))
        # Left cone wedge
        left_poly = [
            QPointF(right_cx - cable_r, collet_bot_y),
            QPointF(right_cx - cable_r - 28, collet_top_y),
            QPointF(right_cx - cable_r - 4, collet_top_y),
            QPointF(right_cx - cable_r, collet_bot_y)
        ]
        painter.drawPolygon(left_poly)
        # Right cone wedge
        right_poly = [
            QPointF(right_cx + cable_r, collet_bot_y),
            QPointF(right_cx + cable_r + 28, collet_top_y),
            QPointF(right_cx + cable_r + 4, collet_top_y),
            QPointF(right_cx + cable_r, collet_bot_y)
        ]
        painter.drawPolygon(right_poly)

        # Airtight Viton/EPDM Environmental Gas Seal Sleeve (Under deck)
        seal_h = max(12.0, p.gas_seal_height_mm * hob_scale)
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor("#10b981", 160)))
        painter.drawRect(QRectF(right_cx - cable_r - 14, deck_y, 14, seal_h))
        painter.drawRect(QRectF(right_cx + cable_r, deck_y, 14, seal_h))

        # Underdeck Bellmouth Entry Trumpet
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.drawArc(QRectF(right_cx - cable_r - 35, deck_y + seal_h, 40, 50), 90 * 16, 90 * 16)
        painter.drawArc(QRectF(right_cx + cable_r - 5, deck_y + seal_h, 40, 50), 0, 90 * 16)

        # View 2 Title
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(int(right_cx - 95), int(h * 0.10), f"SECTION: HOB Flange \u00d8{p.cable_hangoff_flange_dia_mm:.0f}mm")

        # Status Overlay / Legend at Bottom
        painter.setFont(QFont("Segoe UI", 8))
        color_status = QColor("#10b981") if r.status == "PASS" else QColor("#ef4444")
        painter.setPen(color_status)
        painter.drawText(15, h - 12, f"Status: {r.status} (Util: {r.overall_utilization*100:.1f}%) | Governing: {r.governing_mode}")

        painter.setPen(QColor("#64748b"))
        painter.drawText(w - 240, h - 12, "Tekla S47 | Cable Hang-Off")


class OffshoreMonopileCableHangoffDialog(QDialog):
    """
    Tekla Structures 2022 Parity Interactive Dialog for Offshore Wind Turbine Monopile Internal
    Cable Hang-Off Deck Node & Air Seal Collar (Tekla Component S47).
    """

    applied = Signal(object)
    create_elements_requested = Signal(object)
    cable_hangoff_applied = Signal(object)
    hangoff_applied = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreMonopileCableHangoffParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Wind Monopile Cable Hang-Off Deck Node (Tekla S47) - Parity")
        self.resize(780, 640)

        self.params = params or OffshoreMonopileCableHangoffParameters()
        self.engine = OffshoreMonopileCableHangoffEngine(self.params)
        self.report = self.engine.calculate()

        self._setup_ui()
        self._populate_fields()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)

        # 1. 2D Live CAD Preview Widget
        self.preview_widget = OffshoreMonopileCableHangoffPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # 2. Tabbed Configuration
        self.tabs = QTabWidget(self)

        # Tab 1: Platform & Deck Geometry
        tab_deck = QWidget()
        lay_deck = QFormLayout(tab_deck)

        self.sb_monopile_id = QDoubleSpinBox()
        self.sb_monopile_id.setRange(3000.0, 15000.0)
        self.sb_monopile_id.setSingleStep(200.0)
        self.sb_monopile_id.setSuffix(" mm")
        self.sb_monopile_id.valueChanged.connect(self._on_input_changed)
        lay_deck.addRow("Monopile Internal ID:", self.sb_monopile_id)

        self.sb_deck_thk = QDoubleSpinBox()
        self.sb_deck_thk.setRange(10.0, 60.0)
        self.sb_deck_thk.setSingleStep(2.0)
        self.sb_deck_thk.setSuffix(" mm")
        self.sb_deck_thk.valueChanged.connect(self._on_input_changed)
        lay_deck.addRow("Deck Plate Thickness:", self.sb_deck_thk)

        self.sb_beam_count = QSpinBox()
        self.sb_beam_count.setRange(4, 32)
        self.sb_beam_count.setSingleStep(2)
        self.sb_beam_count.valueChanged.connect(self._on_input_changed)
        lay_deck.addRow("Radial Floor Beams Count:", self.sb_beam_count)

        self.sb_beam_depth = QDoubleSpinBox()
        self.sb_beam_depth.setRange(150.0, 600.0)
        self.sb_beam_depth.setSingleStep(20.0)
        self.sb_beam_depth.setSuffix(" mm")
        self.sb_beam_depth.valueChanged.connect(self._on_input_changed)
        lay_deck.addRow("Radial Beam Depth (HEB 280):", self.sb_beam_depth)

        self.sb_corbel_w = QDoubleSpinBox()
        self.sb_corbel_w.setRange(100.0, 800.0)
        self.sb_corbel_w.setSingleStep(25.0)
        self.sb_corbel_w.setSuffix(" mm")
        self.sb_corbel_w.valueChanged.connect(self._on_input_changed)
        lay_deck.addRow("Perimeter Support Corbel Width:", self.sb_corbel_w)

        self.sb_corbel_t = QDoubleSpinBox()
        self.sb_corbel_t.setRange(10.0, 60.0)
        self.sb_corbel_t.setSingleStep(2.0)
        self.sb_corbel_t.setSuffix(" mm")
        self.sb_corbel_t.valueChanged.connect(self._on_input_changed)
        lay_deck.addRow("Support Corbel Plate Thickness:", self.sb_corbel_t)

        self.tabs.addTab(tab_deck, "Platform & Deck")

        # Tab 2: Cable & Hang-Off Flange
        tab_cable = QWidget()
        lay_cable = QFormLayout(tab_cable)

        self.cb_arrangement = QComboBox()
        self.cb_arrangement.addItem("Split Cone Armor Collet Wedge", CableHangoffArrangement.SPLIT_CONE_ARMOR_COLLET)
        self.cb_arrangement.addItem("Resin Potted Dynamic Socket", CableHangoffArrangement.RESIN_POTTED_SOCKET)
        self.cb_arrangement.addItem("Dual Friction Band Chuck", CableHangoffArrangement.FRICTION_BAND_CHUCK)
        self.cb_arrangement.currentIndexChanged.connect(self._on_input_changed)
        lay_cable.addRow("Hang-Off Gripper Arrangement:", self.cb_arrangement)

        self.sb_cable_od = QDoubleSpinBox()
        self.sb_cable_od.setRange(50.0, 400.0)
        self.sb_cable_od.setSingleStep(10.0)
        self.sb_cable_od.setSuffix(" mm")
        self.sb_cable_od.valueChanged.connect(self._on_input_changed)
        lay_cable.addRow("Subsea Export Cable OD:", self.sb_cable_od)

        self.sb_flange_dia = QDoubleSpinBox()
        self.sb_flange_dia.setRange(400.0, 2000.0)
        self.sb_flange_dia.setSingleStep(50.0)
        self.sb_flange_dia.setSuffix(" mm")
        self.sb_flange_dia.valueChanged.connect(self._on_input_changed)
        lay_cable.addRow("HOB Flange Outer Diameter:", self.sb_flange_dia)

        self.sb_flange_thk = QDoubleSpinBox()
        self.sb_flange_thk.setRange(20.0, 120.0)
        self.sb_flange_thk.setSingleStep(5.0)
        self.sb_flange_thk.setSuffix(" mm")
        self.sb_flange_thk.valueChanged.connect(self._on_input_changed)
        lay_cable.addRow("HOB Flange Thickness:", self.sb_flange_thk)

        self.sb_armor_wires = QSpinBox()
        self.sb_armor_wires.setRange(12, 120)
        self.sb_armor_wires.setSingleStep(2)
        self.sb_armor_wires.valueChanged.connect(self._on_input_changed)
        lay_cable.addRow("Armor Wire Gripper Count:", self.sb_armor_wires)

        self.sb_armor_dia = QDoubleSpinBox()
        self.sb_armor_dia.setRange(3.0, 12.0)
        self.sb_armor_dia.setSingleStep(0.5)
        self.sb_armor_dia.setSuffix(" mm")
        self.sb_armor_dia.valueChanged.connect(self._on_input_changed)
        lay_cable.addRow("Armor Wire Diameter:", self.sb_armor_dia)

        self.sb_wedge_angle = QDoubleSpinBox()
        self.sb_wedge_angle.setRange(4.0, 20.0)
        self.sb_wedge_angle.setSingleStep(0.5)
        self.sb_wedge_angle.setSuffix(" \u00b0")
        self.sb_wedge_angle.valueChanged.connect(self._on_input_changed)
        lay_cable.addRow("Cone Wedge Taper Angle:", self.sb_wedge_angle)

        self.sb_gas_seal_press = QDoubleSpinBox()
        self.sb_gas_seal_press.setRange(50.0, 500.0)
        self.sb_gas_seal_press.setSingleStep(10.0)
        self.sb_gas_seal_press.setSuffix(" kPa")
        self.sb_gas_seal_press.valueChanged.connect(self._on_input_changed)
        lay_cable.addRow("Gas Seal Pressure Rating:", self.sb_gas_seal_press)

        self.tabs.addTab(tab_cable, "Cable & Hang-Off Flange")

        # Tab 3: Design Loads & Fasteners
        tab_loads = QWidget()
        lay_loads = QFormLayout(tab_loads)

        self.sb_cable_tension = QDoubleSpinBox()
        self.sb_cable_tension.setRange(50.0, 2500.0)
        self.sb_cable_tension.setSingleStep(25.0)
        self.sb_cable_tension.setSuffix(" kN")
        self.sb_cable_tension.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Cable Design Heave Tension:", self.sb_cable_tension)

        self.sb_live_load = QDoubleSpinBox()
        self.sb_live_load.setRange(1.0, 20.0)
        self.sb_live_load.setSingleStep(0.5)
        self.sb_live_load.setSuffix(" kPa")
        self.sb_live_load.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Platform Maintenance Live Load:", self.sb_live_load)

        self.sb_bolt_count = QSpinBox()
        self.sb_bolt_count.setRange(6, 36)
        self.sb_bolt_count.setSingleStep(2)
        self.sb_bolt_count.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Foundation Stud Count (Grade 10.9):", self.sb_bolt_count)

        self.sb_bolt_dia = QDoubleSpinBox()
        self.sb_bolt_dia.setRange(20.0, 64.0)
        self.sb_bolt_dia.setSingleStep(2.0)
        self.sb_bolt_dia.setSuffix(" mm")
        self.sb_bolt_dia.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Foundation Stud Diameter:", self.sb_bolt_dia)

        self.sb_bolt_preload = QDoubleSpinBox()
        self.sb_bolt_preload.setRange(50.0, 1000.0)
        self.sb_bolt_preload.setSingleStep(25.0)
        self.sb_bolt_preload.setSuffix(" kN")
        self.sb_bolt_preload.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Per-Stud Pre-Tension Load:", self.sb_bolt_preload)

        self.tabs.addTab(tab_loads, "Loads & Fasteners")

        main_layout.addWidget(self.tabs)

        # 3. Status & Utilization Display
        self.lbl_status = QLabel(self)
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.lbl_status)

        # 4. Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply Parameters", self)
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_create = QPushButton("Create 3D Component", self)
        self.btn_create.clicked.connect(self._on_create_clicked)
        btn_layout.addWidget(self.btn_create)

        self.btn_close = QPushButton("Close", self)
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

    def _populate_fields(self):
        p = self.params
        self.sb_monopile_id.setValue(p.monopile_id_mm)
        self.sb_deck_thk.setValue(p.deck_plate_thk_mm)
        self.sb_beam_count.setValue(p.radial_beam_count)
        self.sb_beam_depth.setValue(p.radial_beam_depth_mm)
        self.sb_corbel_w.setValue(p.corbel_support_width_mm)
        self.sb_corbel_t.setValue(p.corbel_plate_thk_mm)

        idx = self.cb_arrangement.findData(p.arrangement)
        if idx >= 0:
            self.cb_arrangement.setCurrentIndex(idx)
        self.sb_cable_od.setValue(p.cable_od_mm)
        self.sb_flange_dia.setValue(p.cable_hangoff_flange_dia_mm)
        self.sb_flange_thk.setValue(p.cable_hangoff_flange_thk_mm)
        self.sb_armor_wires.setValue(p.cable_armor_wire_count)
        self.sb_armor_dia.setValue(p.armor_wire_dia_mm)
        self.sb_wedge_angle.setValue(p.wedge_taper_angle_deg)
        self.sb_gas_seal_press.setValue(p.gas_seal_pressure_kpa)

        self.sb_cable_tension.setValue(p.cable_design_tension_kn)
        self.sb_live_load.setValue(p.deck_live_load_kpa)
        self.sb_bolt_count.setValue(p.bolt_count)
        self.sb_bolt_dia.setValue(p.bolt_dia_mm)
        self.sb_bolt_preload.setValue(p.bolt_preload_kn)

    def _on_input_changed(self):
        p = self.params
        p.monopile_id_mm = self.sb_monopile_id.value()
        p.deck_plate_thk_mm = self.sb_deck_thk.value()
        p.radial_beam_count = self.sb_beam_count.value()
        p.radial_beam_depth_mm = self.sb_beam_depth.value()
        p.corbel_support_width_mm = self.sb_corbel_w.value()
        p.corbel_plate_thk_mm = self.sb_corbel_t.value()

        p.arrangement = self.cb_arrangement.currentData()
        p.cable_od_mm = self.sb_cable_od.value()
        p.cable_hangoff_flange_dia_mm = self.sb_flange_dia.value()
        p.cable_hangoff_flange_thk_mm = self.sb_flange_thk.value()
        p.cable_armor_wire_count = self.sb_armor_wires.value()
        p.armor_wire_dia_mm = self.sb_armor_dia.value()
        p.wedge_taper_angle_deg = self.sb_wedge_angle.value()
        p.gas_seal_pressure_kpa = self.sb_gas_seal_press.value()

        p.cable_design_tension_kn = self.sb_cable_tension.value()
        p.deck_live_load_kpa = self.sb_live_load.value()
        p.bolt_count = self.sb_bolt_count.value()
        p.bolt_dia_mm = self.sb_bolt_dia.value()
        p.bolt_preload_kn = self.sb_bolt_preload.value()

        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreMonopileCableHangoffEngine(self.params)
        self.report = self.engine.calculate()
        self.preview_widget.set_data(self.params, self.report)

        r = self.report
        status_txt = (
            f"Status: {r.status} (Max Utilization: {r.overall_utilization*100:.1f}% -- Governing: {r.governing_mode})\n"
            f"HOB Flange Bending: {r.hangoff_flange_bending_stress_mpa:.1f} MPa (Limit: {r.allowable_flange_stress_mpa:.1f} MPa) | "
            f"Armor Collet Slip Cap: {r.armor_collet_slip_capacity_kn:.1f} kN\n"
            f"Radial Beam Bending: {r.deck_radial_beam_bending_stress_mpa:.1f} MPa | "
            f"Deck Plate Bending: {r.deck_plate_stress_mpa:.1f} MPa | "
            f"Airtight Gas Seal: {r.gas_seal_contact_pressure_mpa:.1f} MPa"
        )
        self.lbl_status.setText(status_txt)
        bg = "#064e3b" if r.status == "PASS" else "#7f1d1d"
        fg = "#6ee7b7" if r.status == "PASS" else "#fca5a5"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: {fg}; font-weight: bold; padding: 6px; border-radius: 4px;")

    def _on_apply_clicked(self):
        self._recalculate()
        self.applied.emit(self.report)
        self.cable_hangoff_applied.emit(self.report)
        self.hangoff_applied.emit(self.report)

    def _on_create_clicked(self):
        self._recalculate()
        self.create_elements_requested.emit(self.report)

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
