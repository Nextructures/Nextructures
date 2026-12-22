"""
gui/dialogs/dolphin_catwalk_dialog.py

Interactive Tekla-Themed Dialog for Berthing Dolphin Catwalk Gangway
(Tekla Structures Component 1089 / PIANC / BS 6349 Parity).
Features live 2D CAD elevation canvas, fixed hinge pivot pin double shear checks,
expansion PTFE sliding shoe travel limits, Warren lattice handrail trusses, and FRP deck.
"""

from __future__ import annotations
import math
from typing import Optional

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QPushButton, QGroupBox, QTabWidget, QWidget, QFrame, QSizePolicy
)
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath
)

from core.dolphin_catwalk_engine import (
    DolphinCatwalkParameters, DolphinCatwalkDesignReport, DolphinCatwalkEngine,
    CatwalkTrussType
)


class DolphinCatwalkPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Dolphin Catwalk elevation, Warren truss, and bearings."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = DolphinCatwalkParameters()
        self.report: Optional[DolphinCatwalkDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: DolphinCatwalkParameters, report: DolphinCatwalkDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Dark CAD background
        painter.fillRect(0, 0, w, h, QColor("#0d1117"))

        # Faint CAD grid
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        deck_y = h * 0.55
        margin_x = 75.0
        span_px = w - 2.0 * margin_x

        left_x = margin_x
        right_x = margin_x + span_px

        # 1. Dolphin Concrete Bases (Left = Breasting, Right = Mooring)
        dolphin_w = 45.0
        dolphin_h = 70.0
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1))
        # Left concrete block
        painter.drawRect(QRectF(left_x - dolphin_w, deck_y, dolphin_w, dolphin_h))
        # Right concrete block
        painter.drawRect(QRectF(right_x, deck_y, dolphin_w, dolphin_h))

        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(left_x - dolphin_w - 5), int(deck_y + dolphin_h + 14), "BREASTING DOLPHIN")
        painter.drawText(int(right_x - 10), int(deck_y + dolphin_h + 14), "MOORING DOLPHIN")

        # 2. Bearings: Left Fixed Hinge Pivot Pin vs Right Sliding PTFE Shoe
        # Left: Pivot Hinge Clevis
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.drawEllipse(QPointF(left_x, deck_y), 5, 5)
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#ef4444"))
        painter.drawText(int(left_x - 30), int(deck_y - 10), "FIXED PIN")

        # Right: Slotted PTFE Expansion Shoe
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.drawRect(QRectF(right_x - 12, deck_y - 4, 24, 8))
        painter.setPen(QColor("#f59e0b"))
        painter.drawText(int(right_x - 20), int(deck_y - 10), "SLIDING SHOE")

        # 3. Catwalk Trusses (Bottom Chord, Top Chord / Handrail, Diagonals)
        truss_h_px = 45.0
        top_y = deck_y - truss_h_px

        # Chords
        painter.setPen(QPen(QColor("#38bdf8"), 3))
        # Bottom chord
        painter.drawLine(QPointF(left_x, deck_y), QPointF(right_x, deck_y))
        # Top chord / Handrail
        painter.setPen(QPen(QColor("#0284c7"), 3))
        painter.drawLine(QPointF(left_x, top_y), QPointF(right_x, top_y))

        # Warren Lattice Diagonals
        N_panels = max(4, self.params.num_panels)
        dx_panel = span_px / N_panels

        painter.setPen(QPen(QColor("#0ea5e9"), 1))
        for p in range(N_panels):
            x0 = left_x + p * dx_panel
            x1 = left_x + (p + 1) * dx_panel
            if p % 2 == 0:
                painter.drawLine(QPointF(x0, deck_y), QPointF(x1, top_y))
            else:
                painter.drawLine(QPointF(x0, top_y), QPointF(x1, deck_y))

        # Intermediate vertical guardrail posts
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        for p in range(N_panels + 1):
            xp = left_x + p * dx_panel
            painter.drawLine(QPointF(xp, deck_y), QPointF(xp, top_y))

        # Green Non-Skid FRP Grating Deck line
        painter.setPen(QPen(QColor("#16a34a"), 2))
        painter.drawLine(QPointF(left_x, deck_y - 2), QPointF(right_x, deck_y - 2))

        # Yellow Toe Kickplate
        painter.setPen(QPen(QColor("#facc15"), 2))
        painter.drawLine(QPointF(left_x, deck_y - 6), QPointF(right_x, deck_y - 6))

        # Midspan Safety Lifebuoy Ring
        mid_x = (left_x + right_x) / 2.0
        painter.setBrush(QBrush(QColor("#f97316")))
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.drawEllipse(QPointF(mid_x, deck_y - truss_h_px / 2.0), 7, 7)

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, f"BERTHING DOLPHIN CATWALK 1089: Span {self.params.walkway_span_m:.0f}m x {self.params.walkway_clear_width_m:.1f}m")

        if self.report:
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(QColor("#e2e8f0"))
            painter.drawText(15, 40, f"Mass: {self.report.total_gangway_mass_tonnes:.1f} t | Service Load: {self.report.total_service_vertical_load_kn:.1f} kN | End Reaction: {self.report.end_reaction_kn:.1f} kN")
            painter.drawText(15, 56, f"Warren Chords Util: {self.report.chord_utilization:.2f} ({self.report.chord_axial_stress_mpa:.1f} MPa) | Live Sag: {self.report.midspan_deflection_mm:.1f}mm (limit {self.report.allowable_deflection_mm:.1f}mm)")
            painter.drawText(15, 72, f"Pivot Pin Util: {self.report.pivot_pin_utilization:.2f} | PTFE Shoe Travel: {self.report.total_expansion_travel_mm:.0f}mm (util {self.report.bearing_pressure_utilization:.2f})")

            # Status badge
            is_ok = self.report.adequacy == "ADEQUATE"
            badge_color = QColor("#16a34a") if is_ok else QColor("#dc2626")
            painter.setBrush(QBrush(badge_color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(QRectF(w - 110, 12, 95, 24), 4, 4)
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.setPen(QColor("#ffffff"))
            painter.drawText(QRectF(w - 110, 12, 95, 24), Qt.AlignmentFlag.AlignCenter, self.report.adequacy)


class DolphinCatwalkDialog(QDialog):
    """Interactive Tekla CAD dialog for Berthing Dolphin Catwalk Gangway (Tekla Component 1089)."""

    component_modified = Signal(dict)
    catwalk_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[DolphinCatwalkParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Berthing Dolphin Catwalk Gangway (Component 1089)")
        self.setMinimumSize(880, 680)
        self.params = params or DolphinCatwalkParameters()
        self.report = DolphinCatwalkEngine.calculate_design(self.params)

        self._init_ui()
        self._load_params_to_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Header Banner
        header = QFrame()
        header.setStyleSheet("background-color: #1e293b; border-radius: 6px; padding: 6px;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(10, 6, 10, 6)
        lbl_title = QLabel("Tekla Structures Component 1089 - Dolphin Catwalk Gangway")
        lbl_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #38bdf8;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        lbl_std = QLabel("PIANC / BS 6349 / AISC 360 / OSHA 1910")
        lbl_std.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_std)
        main_layout.addWidget(header)

        # 2D Preview Widget
        self.preview_widget = DolphinCatwalkPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=3)

        # Tab Widget for Parameters
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #334155; background: #0f172a; }
            QTabBar::tab { background: #1e293b; color: #94a3b8; padding: 6px 14px; margin-right: 2px; }
            QTabBar::tab:selected { background: #0284c7; color: #ffffff; font-weight: bold; }
        """)

        # Tab 1: Geometry & Lattice
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.addWidget(QLabel("Walkway Span (m):"), 0, 0)
        self.spn_span = QDoubleSpinBox()
        self.spn_span.setRange(10.0, 60.0)
        self.spn_span.setSingleStep(2.0)
        l1.addWidget(self.spn_span, 0, 1)

        l1.addWidget(QLabel("Clear Walkway Width (m):"), 0, 2)
        self.spn_width = QDoubleSpinBox()
        self.spn_width.setRange(0.8, 2.5)
        self.spn_width.setSingleStep(0.1)
        l1.addWidget(self.spn_width, 0, 3)

        l1.addWidget(QLabel("Truss / Handrail Height (m):"), 1, 0)
        self.spn_height = QDoubleSpinBox()
        self.spn_height.setRange(1.0, 2.2)
        self.spn_height.setSingleStep(0.1)
        l1.addWidget(self.spn_height, 1, 1)

        l1.addWidget(QLabel("Number of Panels:"), 1, 2)
        self.spn_panels = QSpinBox()
        self.spn_panels.setRange(6, 30)
        l1.addWidget(self.spn_panels, 1, 3)

        l1.addWidget(QLabel("Truss Lattice Type:"), 2, 0)
        self.cmb_truss = QComboBox()
        self.cmb_truss.addItems([e.value for e in CatwalkTrussType])
        l1.addWidget(self.cmb_truss, 2, 1)
        self.tabs.addTab(tab1, "Geometry & Lattice")

        # Tab 2: Chords & End Bearings
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.addWidget(QLabel("SHS Chord Width x Thk (mm):"), 0, 0)
        self.spn_chord_w = QDoubleSpinBox()
        self.spn_chord_w.setRange(60.0, 250.0)
        l2.addWidget(self.spn_chord_w, 0, 1)

        self.spn_chord_t = QDoubleSpinBox()
        self.spn_chord_t.setRange(4.0, 16.0)
        l2.addWidget(self.spn_chord_t, 0, 3)

        l2.addWidget(QLabel("CHS Diagonal Dia x Thk (mm):"), 1, 0)
        self.spn_diag_d = QDoubleSpinBox()
        self.spn_diag_d.setRange(40.0, 150.0)
        l2.addWidget(self.spn_diag_d, 1, 1)

        self.spn_diag_t = QDoubleSpinBox()
        self.spn_diag_t.setRange(3.0, 12.0)
        l2.addWidget(self.spn_diag_t, 1, 3)

        l2.addWidget(QLabel("Pivot Pin Diameter (mm):"), 2, 0)
        self.spn_pin_d = QDoubleSpinBox()
        self.spn_pin_d.setRange(30.0, 150.0)
        l2.addWidget(self.spn_pin_d, 2, 1)

        l2.addWidget(QLabel("Slotted Expansion Slot (mm):"), 2, 2)
        self.spn_slot = QDoubleSpinBox()
        self.spn_slot.setRange(80.0, 350.0)
        l2.addWidget(self.spn_slot, 2, 3)
        self.tabs.addTab(tab2, "Chords & End Bearings")

        # Tab 3: Loads & Deflections
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.addWidget(QLabel("Pedestrian Live Load (kPa):"), 0, 0)
        self.spn_live = QDoubleSpinBox()
        self.spn_live.setRange(2.0, 6.0)
        l3.addWidget(self.spn_live, 0, 1)

        l3.addWidget(QLabel("Storm Wind Pressure (kPa):"), 0, 2)
        self.spn_wind = QDoubleSpinBox()
        self.spn_wind.setRange(0.5, 3.0)
        l3.addWidget(self.spn_wind, 0, 3)

        l3.addWidget(QLabel("Dolphin Berthing Shift (mm):"), 1, 0)
        self.spn_shift = QDoubleSpinBox()
        self.spn_shift.setRange(20.0, 200.0)
        l3.addWidget(self.spn_shift, 1, 1)

        l3.addWidget(QLabel("Thermal Travel (+/- mm):"), 1, 2)
        self.spn_thermal = QDoubleSpinBox()
        self.spn_thermal.setRange(10.0, 80.0)
        l3.addWidget(self.spn_thermal, 1, 3)
        self.tabs.addTab(tab3, "Loads & Displacements")

        # Tab 4: Results & Capacity
        tab4 = QWidget()
        l4 = QVBoxLayout(tab4)
        self.lbl_results = QLabel("Design results will appear here...")
        self.lbl_results.setStyleSheet("font-family: Consolas; font-size: 11px; color: #e2e8f0; background: #0b1329; padding: 10px; border-radius: 4px;")
        l4.addWidget(self.lbl_results)
        self.tabs.addTab(tab4, "Design Results")

        main_layout.addWidget(self.tabs, stretch=2)

        # Status & Action Buttons
        bot_layout = QHBoxLayout()
        self.lbl_status = QLabel("Ready")
        self.lbl_status.setStyleSheet("color: #94a3b8; font-size: 11px;")
        bot_layout.addWidget(self.lbl_status)
        bot_layout.addStretch()

        btn_modify = QPushButton("Modify")
        btn_modify.setStyleSheet("background-color: #0284c7; color: white; padding: 5px 15px; border-radius: 4px; font-weight: bold;")
        btn_modify.clicked.connect(self._on_modify)
        bot_layout.addWidget(btn_modify)

        btn_apply = QPushButton("Apply")
        btn_apply.clicked.connect(self._on_apply)
        bot_layout.addWidget(btn_apply)

        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(self.accept)
        bot_layout.addWidget(btn_ok)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        bot_layout.addWidget(btn_cancel)

        main_layout.addLayout(bot_layout)

        # Signals
        self.spn_span.valueChanged.connect(self._recalculate)
        self.spn_width.valueChanged.connect(self._recalculate)
        self.spn_height.valueChanged.connect(self._recalculate)
        self.spn_panels.valueChanged.connect(self._recalculate)
        self.cmb_truss.currentIndexChanged.connect(self._recalculate)
        self.spn_chord_w.valueChanged.connect(self._recalculate)
        self.spn_chord_t.valueChanged.connect(self._recalculate)
        self.spn_diag_d.valueChanged.connect(self._recalculate)
        self.spn_diag_t.valueChanged.connect(self._recalculate)
        self.spn_pin_d.valueChanged.connect(self._recalculate)
        self.spn_slot.valueChanged.connect(self._recalculate)
        self.spn_live.valueChanged.connect(self._recalculate)
        self.spn_shift.valueChanged.connect(self._recalculate)
        self.spn_thermal.valueChanged.connect(self._recalculate)

    def _load_params_to_ui(self):
        p = self.params
        self.spn_span.setValue(p.walkway_span_m)
        self.spn_width.setValue(p.walkway_clear_width_m)
        self.spn_height.setValue(p.truss_height_m)
        self.spn_panels.setValue(p.num_panels)
        self.cmb_truss.setCurrentText(p.truss_type.value)
        self.spn_chord_w.setValue(p.chord_width_mm)
        self.spn_chord_t.setValue(p.chord_thk_mm)
        self.spn_diag_d.setValue(p.diagonal_dia_mm)
        self.spn_diag_t.setValue(p.diagonal_thk_mm)
        self.spn_pin_d.setValue(p.pivot_pin_dia_mm)
        self.spn_slot.setValue(p.slot_clearance_mm)
        self.spn_live.setValue(p.pedestrian_live_load_kpa)
        self.spn_wind.setValue(p.wind_pressure_kpa)
        self.spn_shift.setValue(p.dolphin_berthing_deflection_mm)
        self.spn_thermal.setValue(p.thermal_displacement_mm)

    def _read_params_from_ui(self) -> DolphinCatwalkParameters:
        return DolphinCatwalkParameters(
            walkway_span_m=self.spn_span.value(),
            walkway_clear_width_m=self.spn_width.value(),
            truss_height_m=self.spn_height.value(),
            num_panels=self.spn_panels.value(),
            truss_type=CatwalkTrussType(self.cmb_truss.currentText()),
            chord_width_mm=self.spn_chord_w.value(),
            chord_thk_mm=self.spn_chord_t.value(),
            diagonal_dia_mm=self.spn_diag_d.value(),
            diagonal_thk_mm=self.spn_diag_t.value(),
            pivot_pin_dia_mm=self.spn_pin_d.value(),
            slot_clearance_mm=self.spn_slot.value(),
            pedestrian_live_load_kpa=self.spn_live.value(),
            wind_pressure_kpa=self.spn_wind.value(),
            dolphin_berthing_deflection_mm=self.spn_shift.value(),
            thermal_displacement_mm=self.spn_thermal.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = DolphinCatwalkEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        res_txt = (
            f"=== PIANC / BS 6349 / AISC 360 STRUCTURAL VERIFICATION ===\n"
            f"Catwalk Geometry:     Span L={self.report.walkway_span_m:.1f} m x Width W={self.report.walkway_width_m:.1f} m | Mass: {self.report.total_gangway_mass_tonnes:.2f} t\n"
            f"Service Vertical:     Total Load: {self.report.total_service_vertical_load_kn:.1f} kN | End Reaction: {self.report.end_reaction_kn:.1f} kN\n"
            f"Warren Chords:        Max Force: {self.report.max_chord_axial_force_kn:.1f} kN | Stress: {self.report.chord_axial_stress_mpa:.1f} MPa (util={self.report.chord_utilization:.2f})\n"
            f"Live Load Deflection: Midspan Sag: {self.report.midspan_deflection_mm:.1f} mm vs Allowable {self.report.allowable_deflection_mm:.1f} mm (Status: {self.report.deflection_status})\n"
            f"Fixed Pivot Pin:      \u00d8{self.params.pivot_pin_dia_mm:.0f} mm Double Shear: {self.report.pivot_pin_shear_stress_mpa:.1f} MPa (util={self.report.pivot_pin_utilization:.2f})\n"
            f"Sliding Expansion:    Displacement: {self.report.total_expansion_travel_mm:.0f} mm <= {self.params.slot_clearance_mm:.0f} mm slot (Status: {self.report.expansion_shoe_status})\n"
            f"PTFE Bearing Pad:     Contact Stress: {self.report.bearing_pad_contact_pressure_mpa:.2f} MPa (util={self.report.bearing_pressure_utilization:.2f})\n"
            f"OVERALL STATUS:       {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Chords Util {self.report.chord_utilization:.2f} | Sag {self.report.midspan_deflection_mm:.1f}mm")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "DOLPHIN_CATWALK_1089", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.catwalk_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "DOLPHIN_CATWALK_1089", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.catwalk_applied.emit(data)
