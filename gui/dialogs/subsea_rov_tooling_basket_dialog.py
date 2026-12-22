"""
gui/dialogs/subsea_rov_tooling_basket_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Subsea ROV Tooling Deployment
Basket & Skid Frame (Tekla Component 1056).
Keyboard Shortcut: Ctrl+Alt+Shift+9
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

from core.subsea_rov_tooling_basket_engine import (
    SubseaRovToolingBasketParameters, SubseaRovToolingBasketReport,
    SubseaRovToolingBasketEngine, RovBasketArrangement
)


class SubseaRovToolingBasketPreviewWidget(QWidget):
    """2D Live CAD preview canvas for Subsea ROV Tooling Basket (Component 1056)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = SubseaRovToolingBasketParameters()
        self.engine = SubseaRovToolingBasketEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: SubseaRovToolingBasketParameters, report: SubseaRovToolingBasketReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Subsea Intervention CAD Background
        painter.fillRect(0, 0, w, h, QColor("#081528"))

        # Technical Grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        p = self.params
        r = self.report

        scale = min(w * 0.75 / max(100.0, p.basket_length_mm * 1.2), h * 0.55 / max(100.0, p.basket_height_mm * 1.5))
        cx = w * 0.50
        cy = h * 0.60

        frame_len_px = p.basket_length_mm * scale
        frame_h_px = p.basket_height_mm * scale

        x_left = cx - frame_len_px * 0.5
        x_right = cx + frame_len_px * 0.5
        y_bot = cy
        y_top = cy - frame_h_px

        # 1. Soft-Landing Seabed Damper Pads (4 Feet)
        damper_w_px = max(16.0, p.damper_pad_dia_mm * scale)
        damper_h_px = max(6.0, p.damper_pad_thk_mm * scale)
        painter.setPen(QPen(QColor("#06b6d4"), 2))
        painter.setBrush(QBrush(QColor("#06b6d4", 180)))
        painter.drawRect(QRectF(x_left + 10, y_bot, damper_w_px, damper_h_px))
        painter.drawRect(QRectF(x_right - 10 - damper_w_px, y_bot, damper_w_px, damper_h_px))

        # 2. Outer Crash Frame RHS Box Boundary
        painter.setPen(QPen(QColor("#eab308"), 3))
        painter.setBrush(QBrush(QColor("#0f172a", 160)))
        painter.drawRect(QRectF(x_left, y_top, frame_len_px, frame_h_px))

        # Internal Intermediate Vertical Posts
        post_x1 = x_left + frame_len_px * 0.33
        post_x2 = x_left + frame_len_px * 0.66
        painter.setPen(QPen(QColor("#eab308"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(int(post_x1), int(y_top), int(post_x1), int(y_bot))
        painter.drawLine(int(post_x2), int(y_top), int(post_x2), int(y_bot))

        # 3. Heavy FRP Drain Grating Deck
        grate_h_px = max(4.0, p.grating_thk_mm * scale)
        painter.setPen(QPen(QColor("#15803d"), 1.5))
        painter.setBrush(QBrush(QColor("#15803d", 140)))
        painter.drawRect(QRectF(x_left + 8, y_bot - grate_h_px - 8, frame_len_px - 16, grate_h_px))

        # 4. Internal Tooling Slide Rails (Unistrut)
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.drawLine(int(x_left + 15), int(y_bot - grate_h_px - 14), int(x_right - 15), int(y_bot - grate_h_px - 14))

        # 5. ROV Docking Latch Receiver Funnels
        dock_w_px = max(18.0, p.docking_probe_dia_mm * scale)
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor("#0284c7", 160)))
        poly_dock = [
            QPointF(x_left - 15, y_top + frame_h_px * 0.40),
            QPointF(x_left, y_top + frame_h_px * 0.35),
            QPointF(x_left, y_top + frame_h_px * 0.45),
            QPointF(x_left - 15, y_top + frame_h_px * 0.40)
        ]
        painter.drawPolygon(poly_dock)

        # 6. API 17D ROV Hot-Stab Manifold Panel
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor("#f97316", 180)))
        painter.drawRect(QRectF(x_right - 8, y_top + frame_h_px * 0.30, 16, 32))

        # 7. Corner Dynamic Lifting Padeyes with 4-Leg Bridle Slings
        painter.setPen(QPen(QColor("#ef4444"), 2.5))
        painter.setBrush(QBrush(QColor("#ef4444", 200)))
        # Left padeye
        painter.drawRoundedRect(QRectF(x_left - 5, y_top - 20, 24, 20), 4.0, 4.0)
        # Right padeye
        painter.drawRoundedRect(QRectF(x_right - 19, y_top - 20, 24, 20), 4.0, 4.0)

        # Sling Bridle Legs Converging to Master Link
        crane_hook_x = cx
        crane_hook_y = y_top - 80
        painter.setPen(QPen(QColor("#f87171"), 1.5, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(x_left + 7), int(y_top - 20), int(crane_hook_x), int(crane_hook_y))
        painter.drawLine(int(x_right - 7), int(y_top - 20), int(crane_hook_x), int(crane_hook_y))
        # Master link ring
        painter.setPen(QPen(QColor("#fbbf24"), 3))
        painter.drawEllipse(QPointF(crane_hook_x, crane_hook_y), 10, 10)

        # 8. Anode Ingot Blocks
        painter.setPen(QPen(QColor("#cbd5e1"), 1))
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.drawRect(QRectF(x_left + 25, y_bot - 24, 18, 8))
        painter.drawRect(QRectF(x_right - 43, y_bot - 24, 18, 8))

        # Title & Annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(15, 25, f"ELEVATION: ROV Tooling Basket {p.basket_length_mm:.0f}x{p.basket_width_mm:.0f}x{p.basket_height_mm:.0f}mm (Payload: {p.payload_capacity_kg:.0f}kg)")

        # Status Overlay / Legend at Bottom
        painter.setFont(QFont("Segoe UI", 8))
        color_status = QColor("#10b981") if r.status == "PASS" else QColor("#ef4444")
        painter.setPen(color_status)
        painter.drawText(15, h - 12, f"Status: {r.status} (Util: {r.overall_utilization*100:.1f}%) | Governing: {r.governing_mode}")

        painter.setPen(QColor("#64748b"))
        painter.drawText(w - 230, h - 12, "Tekla 1056 | Subsea ROV Basket")


class SubseaRovToolingBasketDialog(QDialog):
    """
    Tekla Structures 2022 Parity Interactive Dialog for Subsea ROV Tooling Deployment
    Basket & Skid Frame (Tekla Component 1056).
    """

    applied = Signal(object)
    create_elements_requested = Signal(object)
    basket_applied = Signal(object)
    rov_applied = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SubseaRovToolingBasketParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea ROV Tooling Deployment Basket & Skid (Tekla 1056) - Parity")
        self.resize(780, 650)

        self.params = params or SubseaRovToolingBasketParameters()
        self.engine = SubseaRovToolingBasketEngine(self.params)
        self.report = self.engine.calculate()

        self._updating = True
        self._setup_ui()
        self._populate_fields()
        self._updating = False
        self._recalculate()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)

        # 1. 2D Live CAD Preview Widget
        self.preview_widget = SubseaRovToolingBasketPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # 2. Tabbed Configuration
        self.tabs = QTabWidget(self)

        # Tab 1: Basket Frame & Payload
        tab_geom = QWidget()
        lay_geom = QFormLayout(tab_geom)

        self.cb_arrangement = QComboBox()
        self.cb_arrangement.addItem("Heavy Intervention Skid", RovBasketArrangement.RECTANGULAR_HEAVY_INTERVENTION)
        self.cb_arrangement.addItem("Extended Flowline Pull-In Skid", RovBasketArrangement.EXTENDED_FLOWLINE_PULLIN_SKID)
        self.cb_arrangement.addItem("Compact Flying Lead Carrier", RovBasketArrangement.COMPACT_FLYING_LEAD_CARRIER)
        self.cb_arrangement.currentIndexChanged.connect(self._on_input_changed)
        lay_geom.addRow("Skid Deployment Style:", self.cb_arrangement)

        self.sb_length = QDoubleSpinBox()
        self.sb_length.setRange(1500.0, 8000.0)
        self.sb_length.setSingleStep(100.0)
        self.sb_length.setSuffix(" mm")
        self.sb_length.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Basket Length:", self.sb_length)

        self.sb_width = QDoubleSpinBox()
        self.sb_width.setRange(1200.0, 4000.0)
        self.sb_width.setSingleStep(100.0)
        self.sb_width.setSuffix(" mm")
        self.sb_width.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Basket Width:", self.sb_width)

        self.sb_height = QDoubleSpinBox()
        self.sb_height.setRange(1000.0, 3500.0)
        self.sb_height.setSingleStep(50.0)
        self.sb_height.setSuffix(" mm")
        self.sb_height.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Basket Height:", self.sb_height)

        self.sb_payload = QDoubleSpinBox()
        self.sb_payload.setRange(500.0, 25000.0)
        self.sb_payload.setSingleStep(500.0)
        self.sb_payload.setSuffix(" kg")
        self.sb_payload.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Tooling Payload Capacity:", self.sb_payload)

        self.sb_tare = QDoubleSpinBox()
        self.sb_tare.setRange(500.0, 10000.0)
        self.sb_tare.setSingleStep(100.0)
        self.sb_tare.setSuffix(" kg")
        self.sb_tare.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Structure Dry Tare Weight:", self.sb_tare)

        self.tabs.addTab(tab_geom, "Frame & Payload")

        # Tab 2: Lifting Padeyes & Slings
        tab_lift = QWidget()
        lay_lift = QFormLayout(tab_lift)

        self.sb_daf = QDoubleSpinBox()
        self.sb_daf.setRange(1.2, 3.5)
        self.sb_daf.setSingleStep(0.1)
        self.sb_daf.valueChanged.connect(self._on_input_changed)
        lay_lift.addRow("Dynamic Amplification Factor (DAF):", self.sb_daf)

        self.sb_consequence = QDoubleSpinBox()
        self.sb_consequence.setRange(1.0, 2.0)
        self.sb_consequence.setSingleStep(0.05)
        self.sb_consequence.valueChanged.connect(self._on_input_changed)
        lay_lift.addRow("Consequence Factor (gamma_c):", self.sb_consequence)

        self.sb_sling_angle = QDoubleSpinBox()
        self.sb_sling_angle.setRange(30.0, 85.0)
        self.sb_sling_angle.setSingleStep(5.0)
        self.sb_sling_angle.setSuffix(" \u00b0")
        self.sb_sling_angle.valueChanged.connect(self._on_input_changed)
        lay_lift.addRow("Sling Bridle Angle:", self.sb_sling_angle)

        self.sb_padeye_main_thk = QDoubleSpinBox()
        self.sb_padeye_main_thk.setRange(15.0, 80.0)
        self.sb_padeye_main_thk.setSingleStep(5.0)
        self.sb_padeye_main_thk.setSuffix(" mm")
        self.sb_padeye_main_thk.valueChanged.connect(self._on_input_changed)
        lay_lift.addRow("Padeye Main Plate Thickness:", self.sb_padeye_main_thk)

        self.sb_padeye_cheek_thk = QDoubleSpinBox()
        self.sb_padeye_cheek_thk.setRange(8.0, 40.0)
        self.sb_padeye_cheek_thk.setSingleStep(2.0)
        self.sb_padeye_cheek_thk.setSuffix(" mm")
        self.sb_padeye_cheek_thk.valueChanged.connect(self._on_input_changed)
        lay_lift.addRow("Cheek Doubler Plate Thickness:", self.sb_padeye_cheek_thk)

        self.sb_padeye_pin = QDoubleSpinBox()
        self.sb_padeye_pin.setRange(25.0, 100.0)
        self.sb_padeye_pin.setSingleStep(5.0)
        self.sb_padeye_pin.setSuffix(" mm")
        self.sb_padeye_pin.valueChanged.connect(self._on_input_changed)
        lay_lift.addRow("Shackle Pin Diameter:", self.sb_padeye_pin)

        self.tabs.addTab(tab_lift, "Lifting & Padeyes")

        # Tab 3: Deck Grating & ROV Features
        tab_sub = QWidget()
        lay_sub = QFormLayout(tab_sub)

        self.sb_grating_thk = QDoubleSpinBox()
        self.sb_grating_thk.setRange(20.0, 60.0)
        self.sb_grating_thk.setSingleStep(2.0)
        self.sb_grating_thk.setSuffix(" mm")
        self.sb_grating_thk.valueChanged.connect(self._on_input_changed)
        lay_sub.addRow("FRP Drain Grating Thickness:", self.sb_grating_thk)

        self.sb_dock_probe = QDoubleSpinBox()
        self.sb_dock_probe.setRange(80.0, 250.0)
        self.sb_dock_probe.setSingleStep(10.0)
        self.sb_dock_probe.setSuffix(" mm")
        self.sb_dock_probe.valueChanged.connect(self._on_input_changed)
        lay_sub.addRow("ROV Docking Socket Diameter:", self.sb_dock_probe)

        self.sb_damper_thk = QDoubleSpinBox()
        self.sb_damper_thk.setRange(30.0, 150.0)
        self.sb_damper_thk.setSingleStep(10.0)
        self.sb_damper_thk.setSuffix(" mm")
        self.sb_damper_thk.valueChanged.connect(self._on_input_changed)
        lay_sub.addRow("Soft Landing Damper Thickness:", self.sb_damper_thk)

        self.sb_anode_count = QSpinBox()
        self.sb_anode_count.setRange(4, 24)
        self.sb_anode_count.setSingleStep(2)
        self.sb_anode_count.valueChanged.connect(self._on_input_changed)
        lay_sub.addRow("Sacrificial Anodes Count:", self.sb_anode_count)

        self.tabs.addTab(tab_sub, "Deck & ROV Interface")

        main_layout.addWidget(self.tabs)

        # 3. Status Display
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
        idx = self.cb_arrangement.findData(p.arrangement)
        if idx >= 0:
            self.cb_arrangement.setCurrentIndex(idx)
        self.sb_length.setValue(p.basket_length_mm)
        self.sb_width.setValue(p.basket_width_mm)
        self.sb_height.setValue(p.basket_height_mm)
        self.sb_payload.setValue(p.payload_capacity_kg)
        self.sb_tare.setValue(p.tare_weight_kg)

        self.sb_daf.setValue(p.dynamic_amplification_factor)
        self.sb_consequence.setValue(p.consequence_factor)
        self.sb_sling_angle.setValue(p.sling_angle_deg)
        self.sb_padeye_main_thk.setValue(p.padeye_main_thk_mm)
        self.sb_padeye_cheek_thk.setValue(p.padeye_cheek_thk_mm)
        self.sb_padeye_pin.setValue(p.padeye_pin_dia_mm)

        self.sb_grating_thk.setValue(p.grating_thk_mm)
        self.sb_dock_probe.setValue(p.docking_probe_dia_mm)
        self.sb_damper_thk.setValue(p.damper_pad_thk_mm)
        self.sb_anode_count.setValue(p.anode_count)

    def _on_input_changed(self):
        if getattr(self, "_updating", False):
            return
        p = self.params
        p.arrangement = self.cb_arrangement.currentData()
        p.basket_length_mm = self.sb_length.value()
        p.basket_width_mm = self.sb_width.value()
        p.basket_height_mm = self.sb_height.value()
        p.payload_capacity_kg = self.sb_payload.value()
        p.tare_weight_kg = self.sb_tare.value()

        p.dynamic_amplification_factor = self.sb_daf.value()
        p.consequence_factor = self.sb_consequence.value()
        p.sling_angle_deg = self.sb_sling_angle.value()
        p.padeye_main_thk_mm = self.sb_padeye_main_thk.value()
        p.padeye_cheek_thk_mm = self.sb_padeye_cheek_thk.value()
        p.padeye_pin_dia_mm = self.sb_padeye_pin.value()

        p.grating_thk_mm = self.sb_grating_thk.value()
        p.docking_probe_dia_mm = self.sb_dock_probe.value()
        p.damper_pad_thk_mm = self.sb_damper_thk.value()
        p.anode_count = self.sb_anode_count.value()

        self._recalculate()

    def _recalculate(self):
        self.engine = SubseaRovToolingBasketEngine(self.params)
        self.report = self.engine.calculate()
        self.preview_widget.set_data(self.params, self.report)

        r = self.report
        status_txt = (
            f"Status: {r.status} (Max Utilization: {r.overall_utilization*100:.1f}% -- Governing: {r.governing_mode})\n"
            f"Factored Dynamic Lift: {r.total_factored_lift_force_kn:.1f} kN | Corner Sling Load: {r.corner_sling_load_kn:.1f} kN\n"
            f"Padeye Pin Bearing: {r.padeye_bearing_stress_mpa:.1f} MPa (Limit: {r.allowable_bearing_stress_mpa:.1f} MPa) | "
            f"Padeye Shear Tearout: {r.padeye_tearout_stress_mpa:.1f} MPa\n"
            f"Bottom RHS Bending: {r.bottom_beam_bending_stress_mpa:.1f} MPa | "
            f"FRP Grating Bending: {r.grating_bending_stress_mpa:.1f} MPa | "
            f"Damper Bearing: {r.damper_bearing_pressure_kpa:.1f} kPa"
        )
        self.lbl_status.setText(status_txt)
        bg = "#064e3b" if r.status == "PASS" else "#7f1d1d"
        fg = "#6ee7b7" if r.status == "PASS" else "#fca5a5"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: {fg}; font-weight: bold; padding: 6px; border-radius: 4px;")

    def _on_apply_clicked(self):
        self._recalculate()
        self.applied.emit(self.report)
        self.basket_applied.emit(self.report)
        self.rov_applied.emit(self.report)

    def _on_create_clicked(self):
        self._recalculate()
        self.create_elements_requested.emit(self.report)

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
