"""
gui/dialogs/marine_jetty_trestle_dialog.py

Interactive Tekla-Themed Dialog for Marine Jetty Loading Trestle Pipe Rack
(Tekla Structures Macro S85 / OCIMF / PIANC / BS 6349 Parity).
Features live 2D CAD elevation canvas, Morison hydrodynamic wave loads,
42" battered marine tubular piles, 2-tier space truss superstructure, and process pipes.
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

from core.marine_jetty_trestle_engine import (
    MarineJettyTrestleParameters, MarineJettyTrestleDesignReport, MarineJettyTrestleEngine,
    TrestleDeckType
)


class MarineJettyTrestlePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Marine Jetty Trestle elevation, battered piles, and pipe tiers."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = MarineJettyTrestleParameters()
        self.report: Optional[MarineJettyTrestleDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: MarineJettyTrestleParameters, report: MarineJettyTrestleDesignReport):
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

        # Vertical layout: Seabed mudline, Water level (MSL), Deck elevation
        mudline_y = h - 35.0
        water_y = h * 0.58
        deck_y = h * 0.28

        # 1. Water Plane (Blue translucent fill)
        painter.fillRect(QRectF(0, water_y, w, mudline_y - water_y), QColor(2, 132, 199, 45))
        painter.setPen(QPen(QColor("#0284c7"), 2))
        # Sine wave line at water level
        wave_path = QPainterPath()
        wave_path.moveTo(0, water_y)
        for x in range(0, w, 20):
            wave_path.lineTo(x, water_y + 3.0 * math.sin(x * 0.10))
        painter.drawPath(wave_path)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#0284c7"))
        painter.drawText(20, int(water_y) - 6, f"MEAN SEA LEVEL (Depth {self.params.water_depth_m:.0f}m)")

        # 2. Seabed Mudline
        painter.setPen(QPen(QColor("#78716c"), 3))
        painter.drawLine(0, int(mudline_y), w, int(mudline_y))
        painter.setPen(QColor("#a8a29e"))
        painter.drawText(20, int(mudline_y) + 16, "SEABED MUDLINE")

        # 3. Marine Bents across canvas
        L_total = self.params.total_trestle_length_m
        L_span = self.params.bent_span_m
        num_bays = max(1, int(round(L_total / L_span)))
        num_bents = num_bays + 1

        margin_x = 60.0
        span_px = (w - 2.0 * margin_x) / max(1, num_bays)

        bent_xs = [margin_x + i * span_px for i in range(num_bents)]

        # Draw Piles for each bent
        for bx in bent_xs:
            # 2 battered piles visible in 2D elevation
            pile_pen = QPen(QColor("#64748b"), 3)
            painter.setPen(pile_pen)

            # Left battered pile (1:4 rake)
            dx_batter = (mudline_y - deck_y) * 0.12
            painter.drawLine(QPointF(bx - 10, deck_y), QPointF(bx - 10 - dx_batter, mudline_y + 15))
            # Right battered pile
            painter.drawLine(QPointF(bx + 10, deck_y), QPointF(bx + 10 + dx_batter, mudline_y + 15))

            # Transom Box Girder Pile Cap
            cap_w = 40.0
            painter.setBrush(QBrush(QColor("#475569")))
            painter.setPen(QPen(QColor("#94a3b8"), 1))
            painter.drawRect(QRectF(bx - cap_w / 2.0, deck_y - 8, cap_w, 14))

        # 4. Superstructure Bridge Truss & Pipe Tiers
        truss_h_px = 35.0
        top_tier_y = deck_y - truss_h_px

        # Longitudinal Girders / Chords
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        # Lower tier chord
        painter.drawLine(QPointF(bent_xs[0], deck_y - 8), QPointF(bent_xs[-1], deck_y - 8))
        # Upper tier chord
        painter.drawLine(QPointF(bent_xs[0], top_tier_y), QPointF(bent_xs[-1], top_tier_y))

        # Web verticals and diagonals along bridge truss
        painter.setPen(QPen(QColor("#0284c7"), 1))
        for i in range(num_bays):
            x0 = bent_xs[i]
            x1 = bent_xs[i + 1]
            # 3 sub-panels per bay
            dx_sub = (x1 - x0) / 3.0
            for s in range(4):
                xs = x0 + s * dx_sub
                painter.drawLine(QPointF(xs, deck_y - 8), QPointF(xs, top_tier_y))
                if s < 3:
                    painter.drawLine(QPointF(xs, deck_y - 8), QPointF(xs + dx_sub, top_tier_y))

        # 5. Process Product Pipes (Colored Lines)
        # Lower tier: 24" Crude Oil (slate/black), 16" LNG (cyan)
        painter.setPen(QPen(QColor("#1e293b"), 4))
        painter.drawLine(QPointF(bent_xs[0], deck_y - 12), QPointF(bent_xs[-1], deck_y - 12))
        painter.setPen(QPen(QColor("#06b6d4"), 3))
        painter.drawLine(QPointF(bent_xs[0], deck_y - 18), QPointF(bent_xs[-1], deck_y - 18))

        # Upper tier: 10" Vapor Return (yellow), 8" Firewater (red)
        painter.setPen(QPen(QColor("#eab308"), 3))
        painter.drawLine(QPointF(bent_xs[0], top_tier_y - 6), QPointF(bent_xs[-1], top_tier_y - 6))
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawLine(QPointF(bent_xs[0], top_tier_y - 12), QPointF(bent_xs[-1], top_tier_y - 12))

        # Catwalk Yellow Handrail along top
        painter.setPen(QPen(QColor("#facc15"), 2))
        painter.drawLine(QPointF(bent_xs[0], top_tier_y - 20), QPointF(bent_xs[-1], top_tier_y - 20))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, f"MARINE JETTY TRESTLE S85: {L_total:.0f}m ({num_bents} Bents @ {L_span:.0f}m)")

        if self.report:
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(QColor("#e2e8f0"))
            painter.drawText(15, 40, f"Morison Bent Shear: {self.report.total_lateral_wave_shear_per_bent_kn:.0f} kN | 42in Pile Axial: {self.report.governing_pile_axial_compression_kn:.0f} kN (util={self.report.pile_axial_utilization:.2f})")
            painter.drawText(15, 56, f"Pile Interaction: {self.report.pile_combined_interaction_ratio:.2f} | Truss Chords Util: {self.report.girder_flexure_utilization:.2f} | Span Sag: {self.report.girder_midspan_deflection_mm:.1f}mm (limit {self.report.allowable_deflection_mm:.1f}mm)")

            # Status badge
            is_ok = self.report.adequacy == "ADEQUATE"
            badge_color = QColor("#16a34a") if is_ok else QColor("#dc2626")
            painter.setBrush(QBrush(badge_color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(QRectF(w - 110, 12, 95, 24), 4, 4)
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.setPen(QColor("#ffffff"))
            painter.drawText(QRectF(w - 110, 12, 95, 24), Qt.AlignmentFlag.AlignCenter, self.report.adequacy)


class MarineJettyTrestleDialog(QDialog):
    """Interactive Tekla CAD dialog for Marine Jetty Loading Trestle Pipe Rack (Macro S85)."""

    component_modified = Signal(dict)
    trestle_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[MarineJettyTrestleParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Marine Jetty Loading Trestle Pipe Rack (Macro S85)")
        self.setMinimumSize(880, 680)
        self.params = params or MarineJettyTrestleParameters()
        self.report = MarineJettyTrestleEngine.calculate_design(self.params)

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
        lbl_title = QLabel("Tekla Structures Macro S85 - Marine Jetty Loading Trestle")
        lbl_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #38bdf8;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        lbl_std = QLabel("OCIMF / PIANC / BS 6349 / API RP 2A")
        lbl_std.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_std)
        main_layout.addWidget(header)

        # 2D Preview Widget
        self.preview_widget = MarineJettyTrestlePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=3)

        # Tab Widget for Parameters
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #334155; background: #0f172a; }
            QTabBar::tab { background: #1e293b; color: #94a3b8; padding: 6px 14px; margin-right: 2px; }
            QTabBar::tab:selected { background: #0284c7; color: #ffffff; font-weight: bold; }
        """)

        # Tab 1: Layout & Span
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.addWidget(QLabel("Total Trestle Length (m):"), 0, 0)
        self.spn_total_l = QDoubleSpinBox()
        self.spn_total_l.setRange(30.0, 500.0)
        self.spn_total_l.setSingleStep(12.0)
        l1.addWidget(self.spn_total_l, 0, 1)

        l1.addWidget(QLabel("Bent Span (m):"), 0, 2)
        self.spn_span = QDoubleSpinBox()
        self.spn_span.setRange(12.0, 36.0)
        self.spn_span.setSingleStep(2.0)
        l1.addWidget(self.spn_span, 0, 3)

        l1.addWidget(QLabel("Bent Width (m):"), 1, 0)
        self.spn_w = QDoubleSpinBox()
        self.spn_w.setRange(4.0, 15.0)
        l1.addWidget(self.spn_w, 1, 1)

        l1.addWidget(QLabel("Deck Clearance above MSL (m):"), 1, 2)
        self.spn_clear_elev = QDoubleSpinBox()
        self.spn_clear_elev.setRange(3.0, 15.0)
        l1.addWidget(self.spn_clear_elev, 1, 3)

        l1.addWidget(QLabel("Deck Layout Type:"), 2, 0)
        self.cmb_deck = QComboBox()
        self.cmb_deck.addItems([e.value for e in TrestleDeckType])
        l1.addWidget(self.cmb_deck, 2, 1)
        self.tabs.addTab(tab1, "Layout & Spans")

        # Tab 2: Foundation Piles & Wave
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.addWidget(QLabel("Piles per Bent:"), 0, 0)
        self.spn_piles = QSpinBox()
        self.spn_piles.setRange(2, 8)
        l2.addWidget(self.spn_piles, 0, 1)

        l2.addWidget(QLabel("Pile Dia x Wall (mm):"), 0, 2)
        self.spn_pile_dia = QDoubleSpinBox()
        self.spn_pile_dia.setRange(600.0, 2000.0)
        l2.addWidget(self.spn_pile_dia, 0, 3)

        self.spn_pile_thk = QDoubleSpinBox()
        self.spn_pile_thk.setRange(12.0, 50.0)
        l2.addWidget(self.spn_pile_thk, 1, 3)

        l2.addWidget(QLabel("Water Depth (m):"), 1, 0)
        self.spn_w_depth = QDoubleSpinBox()
        self.spn_w_depth.setRange(5.0, 35.0)
        l2.addWidget(self.spn_w_depth, 1, 1)

        l2.addWidget(QLabel("100-Yr Wave Height (m):"), 2, 0)
        self.spn_wave_h = QDoubleSpinBox()
        self.spn_wave_h.setRange(1.0, 12.0)
        l2.addWidget(self.spn_wave_h, 2, 1)

        l2.addWidget(QLabel("Current Speed (m/s):"), 2, 2)
        self.spn_curr = QDoubleSpinBox()
        self.spn_curr.setRange(0.5, 4.0)
        l2.addWidget(self.spn_curr, 2, 3)
        self.tabs.addTab(tab2, "Marine Foundation & Waves")

        # Tab 3: Process Pipes & Superstructure
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.addWidget(QLabel("Piping + Contents Load (kN/m):"), 0, 0)
        self.spn_pipe_q = QDoubleSpinBox()
        self.spn_pipe_q.setRange(10.0, 120.0)
        l3.addWidget(self.spn_pipe_q, 0, 1)

        l3.addWidget(QLabel("Bridge Truss Depth (mm):"), 0, 2)
        self.spn_truss_d = QDoubleSpinBox()
        self.spn_truss_d.setRange(2000.0, 6000.0)
        l3.addWidget(self.spn_truss_d, 0, 3)

        l3.addWidget(QLabel("Walkway Width (m):"), 1, 0)
        self.spn_walk_w = QDoubleSpinBox()
        self.spn_walk_w.setRange(0.8, 2.5)
        l3.addWidget(self.spn_walk_w, 1, 1)

        l3.addWidget(QLabel("Walkway Live Load (kPa):"), 1, 2)
        self.spn_walk_live = QDoubleSpinBox()
        self.spn_walk_live.setRange(1.5, 5.0)
        l3.addWidget(self.spn_walk_live, 1, 3)
        self.tabs.addTab(tab3, "Piping & Superstructure")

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
        self.spn_total_l.valueChanged.connect(self._recalculate)
        self.spn_span.valueChanged.connect(self._recalculate)
        self.spn_w.valueChanged.connect(self._recalculate)
        self.spn_clear_elev.valueChanged.connect(self._recalculate)
        self.cmb_deck.currentIndexChanged.connect(self._recalculate)
        self.spn_piles.valueChanged.connect(self._recalculate)
        self.spn_pile_dia.valueChanged.connect(self._recalculate)
        self.spn_pile_thk.valueChanged.connect(self._recalculate)
        self.spn_w_depth.valueChanged.connect(self._recalculate)
        self.spn_wave_h.valueChanged.connect(self._recalculate)
        self.spn_curr.valueChanged.connect(self._recalculate)
        self.spn_pipe_q.valueChanged.connect(self._recalculate)
        self.spn_truss_d.valueChanged.connect(self._recalculate)
        self.spn_walk_w.valueChanged.connect(self._recalculate)

    def _load_params_to_ui(self):
        p = self.params
        self.spn_total_l.setValue(p.total_trestle_length_m)
        self.spn_span.setValue(p.bent_span_m)
        self.spn_w.setValue(p.bent_width_m)
        self.spn_clear_elev.setValue(p.trestle_clear_elevation_m)
        self.cmb_deck.setCurrentText(p.deck_type.value)
        self.spn_piles.setValue(p.piles_per_bent)
        self.spn_pile_dia.setValue(p.pile_outer_dia_mm)
        self.spn_pile_thk.setValue(p.pile_wall_thk_mm)
        self.spn_w_depth.setValue(p.water_depth_m)
        self.spn_wave_h.setValue(p.wave_height_h_m)
        self.spn_curr.setValue(p.current_velocity_ms)
        self.spn_pipe_q.setValue(p.pipe_dead_and_contents_kn_m)
        self.spn_truss_d.setValue(p.bridge_truss_depth_mm)
        self.spn_walk_w.setValue(p.walkway_width_m)
        self.spn_walk_live.setValue(p.walkway_live_load_kpa)

    def _read_params_from_ui(self) -> MarineJettyTrestleParameters:
        return MarineJettyTrestleParameters(
            total_trestle_length_m=self.spn_total_l.value(),
            bent_span_m=self.spn_span.value(),
            bent_width_m=self.spn_w.value(),
            trestle_clear_elevation_m=self.spn_clear_elev.value(),
            deck_type=TrestleDeckType(self.cmb_deck.currentText()),
            piles_per_bent=self.spn_piles.value(),
            pile_outer_dia_mm=self.spn_pile_dia.value(),
            pile_wall_thk_mm=self.spn_pile_thk.value(),
            water_depth_m=self.spn_w_depth.value(),
            wave_height_h_m=self.spn_wave_h.value(),
            current_velocity_ms=self.spn_curr.value(),
            pipe_dead_and_contents_kn_m=self.spn_pipe_q.value(),
            bridge_truss_depth_mm=self.spn_truss_d.value(),
            walkway_width_m=self.spn_walk_w.value(),
            walkway_live_load_kpa=self.spn_walk_live.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = MarineJettyTrestleEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        res_txt = (
            f"=== OCIMF / PIANC / BS 6349 STRUCTURAL VERIFICATION ===\n"
            f"Trestle Superstructure: Total L={self.report.total_length_m:.1f} m ({self.report.num_bents} bents @ {self.report.bent_span_m:.1f} m span)\n"
            f"Hydrodynamic Wave:      H={self.params.wave_height_h_m:.1f} m, T={self.params.wave_period_t_s:.1f} s -> Bent Wave Shear: {self.report.total_lateral_wave_shear_per_bent_kn:.0f} kN\n"
            f"Marine Foundation Piles:42in Steel Piles ({self.params.piles_per_bent}x) Governing Axial: {self.report.governing_pile_axial_compression_kn:.0f} kN (util={self.report.pile_axial_utilization:.2f})\n"
            f"Pile Combined Stress:   Axial + Morison Lateral Bending Interaction: {self.report.pile_combined_interaction_ratio:.2f} <= 1.00\n"
            f"Bridge 2-Tier Chords:   Moment: {self.report.girder_midspan_moment_knm:.0f} kNm | Stress: {self.report.girder_bending_stress_mpa:.1f} MPa (util={self.report.girder_flexure_utilization:.2f})\n"
            f"Midspan Deflection:     Sag: {self.report.girder_midspan_deflection_mm:.1f} mm vs Allowable {self.report.allowable_deflection_mm:.1f} mm (Status: {self.report.deflection_status})\n"
            f"OVERALL STATUS:         {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Pile Interaction {self.report.pile_combined_interaction_ratio:.2f} | Sag {self.report.girder_midspan_deflection_mm:.1f}mm")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "MARINE_JETTY_TRESTLE_S85", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.trestle_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "MARINE_JETTY_TRESTLE_S85", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.trestle_applied.emit(data)
