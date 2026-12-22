"""
gui/dialogs/offshore_turbine_transformer_deck_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore WTG Monopile Internal Suspended Transformer Deck & Elastomeric Shear Mounts (Tekla S15 / Ctrl+Alt+Shift+F2).
"""

from typing import Optional
import math
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPaintEvent
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QDoubleSpinBox, QSpinBox, QComboBox,
    QPushButton, QGroupBox, QFormLayout
)

from core.offshore_turbine_transformer_deck_engine import (
    OffshoreTurbineTransformerDeckParameters, OffshoreTurbineTransformerDeckEngine,
    OffshoreTurbineTransformerDeckReport, TransformerDeckSupportType
)


class OffshoreTurbineTransformerDeckPreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Offshore Monopile Suspended Transformer Deck."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[OffshoreTurbineTransformerDeckParameters] = None
        self.report: Optional[OffshoreTurbineTransformerDeckReport] = None

    def update_data(self, params: OffshoreTurbineTransformerDeckParameters, report: OffshoreTurbineTransformerDeckReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Canvas background (dark modern CAD theme)
        painter.fillRect(0, 0, w, h, QColor("#0f172a"))

        # Grid lines
        painter.setPen(QPen(QColor("#1e293b"), 1.0, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        if not self.params or not self.report:
            painter.setPen(QColor("#94a3b8"))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, "No Parameters Loaded")
            return

        p = self.params
        r = self.report

        cx = w * 0.50
        cy = h * 0.58
        scale = min((w - 80) / (p.monopile_inner_dia_mm * 1.15), (h - 100) / 4800.0)

        mono_dia_px = p.monopile_inner_dia_mm * scale
        deck_w_px = p.deck_width_mm * scale
        g_depth_px = p.girder_depth_mm * scale
        curb_h_px = p.coaming_curb_height_mm * scale

        # Monopile/TP Shell Walls (Outer Curved Boundary)
        left_wall_x = cx - mono_dia_px / 2.0
        right_wall_x = cx + mono_dia_px / 2.0
        wall_thk_px = max(6.0, 75.0 * scale)

        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawRect(QRectF(left_wall_x - wall_thk_px, 60, wall_thk_px, h - 80))
        painter.drawRect(QRectF(right_wall_x, 60, wall_thk_px, h - 80))

        # Centerline
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx), 50, int(cx), int(h - 20))

        # 1. Monopile Ring Flange Suspension Hanger Brackets
        hanger_w_px = (mono_dia_px - deck_w_px) / 2.0
        hanger_y = cy - 250.0 * scale

        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        # Left hanger bracket
        painter.drawRect(QRectF(left_wall_x, hanger_y, hanger_w_px, 35.0 * scale))
        # Right hanger bracket
        painter.drawRect(QRectF(cx + deck_w_px / 2.0, hanger_y, hanger_w_px, 35.0 * scale))

        # Suspension Tension Tie Rods
        painter.setPen(QPen(QColor("#38bdf8"), 3.0))
        painter.drawLine(QPointF(cx - deck_w_px / 2.0 + 30 * scale, hanger_y + 35 * scale),
                         QPointF(cx - deck_w_px / 2.0 + 30 * scale, cy))
        painter.drawLine(QPointF(cx + deck_w_px / 2.0 - 30 * scale, hanger_y + 35 * scale),
                         QPointF(cx + deck_w_px / 2.0 - 30 * scale, cy))

        # 2. Heavy Primary HE 400 B Cross-Transom Girders
        left_deck_x = cx - deck_w_px / 2.0
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#0369a1"), 2.0))
        painter.drawRect(QRectF(left_deck_x, cy, deck_w_px, g_depth_px))

        # 3. Non-Slip Galvanized Floor Grating & Bund Floor Plate
        plate_thk_px = max(4.0, 12.0 * scale)
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.0))
        painter.drawRect(QRectF(left_deck_x, cy - plate_thk_px, deck_w_px, plate_thk_px))

        # 4. Perimeter Oil Spill Containment Coaming Curb Bund
        curb_w_px = max(4.0, 15.0 * scale)
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#d97706"), 1.5))
        painter.drawRect(QRectF(left_deck_x, cy - plate_thk_px - curb_h_px, curb_w_px, curb_h_px))
        painter.drawRect(QRectF(cx + deck_w_px / 2.0 - curb_w_px, cy - plate_thk_px - curb_h_px, curb_w_px, curb_h_px))

        # 5. Elastomeric Vibration / Acoustic Decoupling Shear Mounts (4 Units)
        iso_w_px = 350.0 * scale
        iso_h_px = 180.0 * scale
        iso_y = cy - plate_thk_px - iso_h_px
        left_iso_x = cx - deck_w_px * 0.30 - iso_w_px / 2.0
        right_iso_x = cx + deck_w_px * 0.30 - iso_w_px / 2.0

        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#ef4444"), 2.0))
        painter.drawRect(QRectF(left_iso_x, iso_y, iso_w_px, iso_h_px))
        painter.drawRect(QRectF(right_iso_x, iso_y, iso_w_px, iso_h_px))

        # 6. High-Voltage Step-Up Transformer Unit
        trans_w_px = deck_w_px * 0.68
        trans_h_px = 1800.0 * scale
        trans_y = iso_y - trans_h_px
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.setPen(QPen(QColor("#059669"), 2.0))
        painter.drawRoundedRect(QRectF(cx - trans_w_px / 2.0, trans_y, trans_w_px, trans_h_px), 8.0, 8.0)

        # Transformer HV Bushings (Top 3 Terminals)
        bushing_w_px = 25.0 * scale
        bushing_h_px = 80.0 * scale
        painter.setBrush(QBrush(QColor("#f8fafc")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.0))
        for offset in [-0.25, 0.0, 0.25]:
            bx = cx + trans_w_px * offset - bushing_w_px / 2.0
            painter.drawRect(QRectF(bx, trans_y - bushing_h_px, bushing_w_px, bushing_h_px))

        # 7. Safety Perimeter Handrails
        hr_h_px = p.handrail_height_mm * scale
        painter.setPen(QPen(QColor("#eab308"), 2.0))
        painter.drawLine(QPointF(left_deck_x + curb_w_px + 10, cy - plate_thk_px),
                         QPointF(left_deck_x + curb_w_px + 10, cy - plate_thk_px - hr_h_px))
        painter.drawLine(QPointF(cx + deck_w_px / 2.0 - curb_w_px - 10, cy - plate_thk_px),
                         QPointF(cx + deck_w_px / 2.0 - curb_w_px - 10, cy - plate_thk_px - hr_h_px))

        # Title & Info
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(20, 26, "Monopile Transformer Deck (Tekla S15)")
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 44, f"IEC 61400-1 / DNV-ST-0126 | {p.main_girder_profile} | {p.steel_grade}")

        # Status Badge Pill
        badge_bg = QColor("#059669") if r.status == "PASS" else QColor("#dc2626")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 185, 18, 170, 42), 6, 6)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 185, 20, 170, 22), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#cbd5e1"))
        painter.drawText(QRectF(w - 185, 42, 170, 18), Qt.AlignmentFlag.AlignCenter, r.governing_mode)


class OffshoreTurbineTransformerDeckDialog(QDialog):
    """Configuration Dialog for Offshore Monopile Suspended Transformer Deck (Tekla S15)."""
    applied = Signal(object)
    transformer_deck_applied = applied

    def __init__(self, initial_params: Optional[OffshoreTurbineTransformerDeckParameters] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Offshore WTG Monopile Internal Suspended Transformer Deck (Tekla S15)")
        self.resize(950, 580)
        self.params = initial_params or OffshoreTurbineTransformerDeckParameters()
        self.engine = OffshoreTurbineTransformerDeckEngine(self.params)
        self.current_report = self.engine.calculate()

        self._setup_ui()
        self.preview = self.canvas
        self._on_values_changed = self._update_calculation
        self._on_apply_clicked = self._on_apply
        self._update_calculation()

    @property
    def report(self):
        return self.current_report

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        # Left Column: Inputs & Controls
        left_layout = QVBoxLayout()
        tabs = QTabWidget()

        # Tab 1: Monopile & Deck Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_type = QComboBox()
        for t in TransformerDeckSupportType:
            self.combo_type.addItem(t.value, t)
        form_geom.addRow("Deck Support Architecture:", self.combo_type)

        self.spin_mono_dia = QDoubleSpinBox()
        self.spin_mono_dia.setRange(4500.0, 12000.0)
        self.spin_mono_dia.setSingleStep(200.0)
        self.spin_mono_dia.setValue(self.params.monopile_inner_dia_mm)
        self.spin_mono_dia.setSuffix(" mm")
        form_geom.addRow("Monopile Inner Shell Dia:", self.spin_mono_dia)

        self.spin_deck_len = QDoubleSpinBox()
        self.spin_deck_len.setRange(2000.0, 8000.0)
        self.spin_deck_len.setSingleStep(100.0)
        self.spin_deck_len.setValue(self.params.deck_length_mm)
        self.spin_deck_len.setSuffix(" mm")
        form_geom.addRow("Deck Girder Span Length:", self.spin_deck_len)

        self.spin_deck_w = QDoubleSpinBox()
        self.spin_deck_w.setRange(1500.0, 7000.0)
        self.spin_deck_w.setSingleStep(100.0)
        self.spin_deck_w.setValue(self.params.deck_width_mm)
        self.spin_deck_w.setSuffix(" mm")
        form_geom.addRow("Transverse Deck Width:", self.spin_deck_w)

        self.spin_curb_h = QDoubleSpinBox()
        self.spin_curb_h.setRange(150.0, 800.0)
        self.spin_curb_h.setSingleStep(25.0)
        self.spin_curb_h.setValue(self.params.coaming_curb_height_mm)
        self.spin_curb_h.setSuffix(" mm")
        form_geom.addRow("Bund Coaming Curb Height:", self.spin_curb_h)

        self.spin_handrail_h = QDoubleSpinBox()
        self.spin_handrail_h.setRange(900.0, 1400.0)
        self.spin_handrail_h.setSingleStep(50.0)
        self.spin_handrail_h.setValue(self.params.handrail_height_mm)
        self.spin_handrail_h.setSuffix(" mm")
        form_geom.addRow("Handrail Height:", self.spin_handrail_h)

        tabs.addTab(tab_geom, "Monopile & Deck")

        # Tab 2: Primary Girders & Isolation
        tab_girder = QWidget()
        form_girder = QFormLayout(tab_girder)

        self.spin_g_depth = QDoubleSpinBox()
        self.spin_g_depth.setRange(200.0, 900.0)
        self.spin_g_depth.setSingleStep(20.0)
        self.spin_g_depth.setValue(self.params.girder_depth_mm)
        self.spin_g_depth.setSuffix(" mm")
        form_girder.addRow("Main Girder Depth:", self.spin_g_depth)

        self.spin_g_flange_w = QDoubleSpinBox()
        self.spin_g_flange_w.setRange(150.0, 450.0)
        self.spin_g_flange_w.setSingleStep(10.0)
        self.spin_g_flange_w.setValue(self.params.girder_flange_w_mm)
        self.spin_g_flange_w.setSuffix(" mm")
        form_girder.addRow("Girder Flange Width:", self.spin_g_flange_w)

        self.spin_g_flange_thk = QDoubleSpinBox()
        self.spin_g_flange_thk.setRange(10.0, 50.0)
        self.spin_g_flange_thk.setSingleStep(1.0)
        self.spin_g_flange_thk.setValue(self.params.girder_flange_thk_mm)
        self.spin_g_flange_thk.setSuffix(" mm")
        form_girder.addRow("Girder Flange Thickness:", self.spin_g_flange_thk)

        self.spin_g_web_thk = QDoubleSpinBox()
        self.spin_g_web_thk.setRange(6.0, 30.0)
        self.spin_g_web_thk.setSingleStep(0.5)
        self.spin_g_web_thk.setValue(self.params.girder_web_thk_mm)
        self.spin_g_web_thk.setSuffix(" mm")
        form_girder.addRow("Girder Web Thickness:", self.spin_g_web_thk)

        self.spin_iso_count = QSpinBox()
        self.spin_iso_count.setRange(4, 12)
        self.spin_iso_count.setSingleStep(2)
        self.spin_iso_count.setValue(self.params.isolator_count)
        form_girder.addRow("Elastomeric Mount Count:", self.spin_iso_count)

        self.spin_iso_stiff = QDoubleSpinBox()
        self.spin_iso_stiff.setRange(2.0, 50.0)
        self.spin_iso_stiff.setSingleStep(1.0)
        self.spin_iso_stiff.setValue(self.params.isolator_stiffness_kn_per_mm)
        self.spin_iso_stiff.setSuffix(" kN/mm")
        form_girder.addRow("Mount Shear Stiffness:", self.spin_iso_stiff)

        tabs.addTab(tab_girder, "Girders & Dampers")

        # Tab 3: Transformer & Dynamics
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_trans_mass = QDoubleSpinBox()
        self.spin_trans_mass.setRange(5.0, 100.0)
        self.spin_trans_mass.setSingleStep(2.0)
        self.spin_trans_mass.setValue(self.params.transformer_operating_mass_tonnes)
        self.spin_trans_mass.setSuffix(" tonnes")
        form_loads.addRow("Transformer Operating Mass:", self.spin_trans_mass)

        self.spin_oil_vol = QDoubleSpinBox()
        self.spin_oil_vol.setRange(1000.0, 20000.0)
        self.spin_oil_vol.setSingleStep(500.0)
        self.spin_oil_vol.setValue(self.params.transformer_oil_volume_liters)
        self.spin_oil_vol.setSuffix(" L")
        form_loads.addRow("Transformer Oil Volume:", self.spin_oil_vol)

        self.spin_freq = QDoubleSpinBox()
        self.spin_freq.setRange(20.0, 300.0)
        self.spin_freq.setSingleStep(10.0)
        self.spin_freq.setValue(self.params.transformer_forcing_freq_hz)
        self.spin_freq.setSuffix(" Hz")
        form_loads.addRow("Excitation Hum Frequency:", self.spin_freq)

        self.spin_wave_accel = QDoubleSpinBox()
        self.spin_wave_accel.setRange(0.5, 10.0)
        self.spin_wave_accel.setSingleStep(0.5)
        self.spin_wave_accel.setValue(self.params.wave_heave_accel_m_s2)
        self.spin_wave_accel.setSuffix(" m/s\u00b2")
        form_loads.addRow("Wave Heave Acceleration:", self.spin_wave_accel)

        tabs.addTab(tab_loads, "Transformer & Waves")

        left_layout.addWidget(tabs)

        # Engineering Report Group
        grp_report = QGroupBox("IEC 61400-1 / DNV-ST-0126 Verification")
        lay_rep = QGridLayout(grp_report)

        self.lbl_girder_stress = QLabel("-")
        self.lbl_deflection = QLabel("-")
        self.lbl_vibration = QLabel("-")
        self.lbl_bund = QLabel("-")
        self.lbl_dynamic_load = QLabel("-")

        lay_rep.addWidget(QLabel("Girder Bending Stress:"), 0, 0)
        lay_rep.addWidget(self.lbl_girder_stress, 0, 1)
        lay_rep.addWidget(QLabel("Girder Deflection (SLS):"), 1, 0)
        lay_rep.addWidget(self.lbl_deflection, 1, 1)
        lay_rep.addWidget(QLabel("Vibration Isolation Eff.:"), 2, 0)
        lay_rep.addWidget(self.lbl_vibration, 2, 1)
        lay_rep.addWidget(QLabel("Spill Bund Capacity:"), 3, 0)
        lay_rep.addWidget(self.lbl_bund, 3, 1)
        lay_rep.addWidget(QLabel("Dynamic Heave Load:"), 4, 0)
        lay_rep.addWidget(self.lbl_dynamic_load, 4, 1)

        left_layout.addWidget(grp_report)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_apply = QPushButton("Apply to Model")
        btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        btn_apply.clicked.connect(self._on_apply)
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(btn_apply)
        btn_layout.addWidget(btn_close)
        left_layout.addLayout(btn_layout)

        main_layout.addLayout(left_layout, 1)

        # Right Column: Live 2D CAD Canvas
        self.canvas = OffshoreTurbineTransformerDeckPreviewWidget(self)
        main_layout.addWidget(self.canvas, 2)

        # Wire inputs to live recalculation
        self.combo_type.currentIndexChanged.connect(self._update_calculation)
        self.spin_mono_dia.valueChanged.connect(self._update_calculation)
        self.spin_deck_len.valueChanged.connect(self._update_calculation)
        self.spin_deck_w.valueChanged.connect(self._update_calculation)
        self.spin_curb_h.valueChanged.connect(self._update_calculation)
        self.spin_handrail_h.valueChanged.connect(self._update_calculation)
        self.spin_g_depth.valueChanged.connect(self._update_calculation)
        self.spin_g_flange_w.valueChanged.connect(self._update_calculation)
        self.spin_g_flange_thk.valueChanged.connect(self._update_calculation)
        self.spin_g_web_thk.valueChanged.connect(self._update_calculation)
        self.spin_iso_count.valueChanged.connect(self._update_calculation)
        self.spin_iso_stiff.valueChanged.connect(self._update_calculation)
        self.spin_trans_mass.valueChanged.connect(self._update_calculation)
        self.spin_oil_vol.valueChanged.connect(self._update_calculation)
        self.spin_freq.valueChanged.connect(self._update_calculation)
        self.spin_wave_accel.valueChanged.connect(self._update_calculation)

    def _update_calculation(self):
        p = self.params
        p.support_type = self.combo_type.currentData()
        p.monopile_inner_dia_mm = self.spin_mono_dia.value()
        p.deck_length_mm = self.spin_deck_len.value()
        p.deck_width_mm = self.spin_deck_w.value()
        p.coaming_curb_height_mm = self.spin_curb_h.value()
        p.handrail_height_mm = self.spin_handrail_h.value()
        p.girder_depth_mm = self.spin_g_depth.value()
        p.girder_flange_w_mm = self.spin_g_flange_w.value()
        p.girder_flange_thk_mm = self.spin_g_flange_thk.value()
        p.girder_web_thk_mm = self.spin_g_web_thk.value()
        p.isolator_count = self.spin_iso_count.value()
        p.isolator_stiffness_kn_per_mm = self.spin_iso_stiff.value()
        p.transformer_operating_mass_tonnes = self.spin_trans_mass.value()
        p.transformer_oil_volume_liters = self.spin_oil_vol.value()
        p.transformer_forcing_freq_hz = self.spin_freq.value()
        p.wave_heave_accel_m_s2 = self.spin_wave_accel.value()

        self.engine.params = p
        self.current_report = self.engine.calculate()
        r = self.current_report

        self.lbl_girder_stress.setText(f"{r.girder_bending_stress_mpa:.1f} MPa (Util: {r.girder_bending_utilization:.3f})")
        self.lbl_deflection.setText(f"{r.girder_deflection_mm:.1f} mm (Util: {r.deflection_utilization:.3f})")
        self.lbl_vibration.setText(f"{r.vibration_isolation_efficiency:.1f}% (Util: {r.vibration_utilization:.3f})")
        self.lbl_bund.setText(f"{r.oil_bund_capacity_liters:.0f} L (Util: {r.oil_bund_utilization:.3f})")
        self.lbl_dynamic_load.setText(f"{r.dynamic_vertical_load_kn:.1f} kN")

        self.canvas.update_data(p, r)

    def _on_apply(self):
        self._update_calculation()
        self.applied.emit(self.params)
