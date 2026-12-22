"""
gui/dialogs/offshore_cellar_deck_drain_sump_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore Topsides Cellar Deck Open Drain Caisson Sump (Tekla S26 / Ctrl+Alt+F8).
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPaintEvent
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QDoubleSpinBox, QSpinBox, QComboBox,
    QPushButton, QGroupBox, QFormLayout
)

from core.offshore_cellar_deck_drain_sump_engine import (
    OffshoreCellarDeckDrainSumpParameters, OffshoreCellarDeckDrainSumpEngine,
    OffshoreCellarDeckDrainSumpReport, SumpDischargeMode
)


class OffshoreCellarDeckDrainSumpPreviewWidget(QWidget):
    """Real-time 2D CAD elevation canvas rendering the cellar deck drain sump caisson."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 400)
        self.params: Optional[OffshoreCellarDeckDrainSumpParameters] = None
        self.report: Optional[OffshoreCellarDeckDrainSumpReport] = None

    def update_data(self, params: OffshoreCellarDeckDrainSumpParameters, report: OffshoreCellarDeckDrainSumpReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#0f172a"))

        # CAD grid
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

        cx = w / 2.0
        cy = h * 0.28
        scale = min(w / (p.caisson_od_mm * 2.4), h / (p.caisson_length_mm * 1.35))

        c_w = p.caisson_od_mm * scale
        c_h = p.caisson_length_mm * scale
        collar_w = c_w * 1.5
        dp_h = max(8.0, p.deck_plate_thk_mm * scale * 2.0)

        # 1. Cellar Deck Structure Horizon
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#64748b"), 2.0))
        painter.drawRect(QRectF(20, cy - dp_h, w - 40, dp_h))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(25, int(cy - dp_h - 6), "Topsides Cellar Deck Level (EL +16.50 m)")

        # 2. Main Caisson Sump Shell Body Below Deck
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#0284c7"), 2.0))
        painter.drawRect(QRectF(cx - c_w / 2.0, cy, c_w, c_h))

        # Liquid level in sump (blue fill)
        liq_h = c_h * 0.75
        painter.setBrush(QBrush(QColor(2, 132, 199, 120)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(QRectF(cx - c_w / 2.0 + 3.0, cy + c_h - liq_h, c_w - 6.0, liq_h))

        # Dished bottom head
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#0284c7"), 2.0))
        painter.drawChord(QRectF(cx - c_w / 2.0, cy + c_h - 20.0, c_w, 40.0), 180 * 16, 180 * 16)

        # 3. Radial Suspension Gussets
        g_w = 40.0 * scale
        g_h = 50.0 * scale
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        # Left gusset
        painter.drawPolygon([
            QPointF(cx - c_w / 2.0, cy),
            QPointF(cx - c_w / 2.0 - g_w, cy),
            QPointF(cx - c_w / 2.0, cy + g_h)
        ])
        # Right gusset
        painter.drawPolygon([
            QPointF(cx + c_w / 2.0, cy),
            QPointF(cx + c_w / 2.0 + g_w, cy),
            QPointF(cx + c_w / 2.0, cy + g_h)
        ])

        # 4. Internal Submerged Pump Guide Casing Tube
        pump_w = p.pump_casing_od_mm * scale
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.drawRect(QRectF(cx + c_w * 0.15, cy - dp_h - 15.0, pump_w, c_h * 0.95))

        # 5. Flush Bolted Cellar Deck Maintenance Hatch
        hatch_w = max(24.0, p.manway_aperture_mm * scale * 0.6)
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#fbbf24"), 1.5))
        painter.drawRect(QRectF(cx - c_w * 0.35 - hatch_w / 2.0, cy - dp_h - 8.0, hatch_w, 8.0))

        # 6. Breather Vent Pipe Nozzle with Flame Arrestor
        vent_w = max(10.0, p.vent_nozzle_dia_mm * scale)
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.setPen(QPen(QColor("#6ee7b7"), 1.5))
        painter.drawRect(QRectF(cx + c_w * 0.35, cy - dp_h - 40.0, vent_w, 40.0))
        # Flame arrestor head
        painter.drawRoundedRect(QRectF(cx + c_w * 0.35 - 4.0, cy - dp_h - 52.0, vent_w + 8.0, 12.0), 3.0, 3.0)

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Offshore Topsides Cellar Deck Drain Caisson Sump (Tekla S26)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"Caisson: \u00d8{p.caisson_od_mm:.0f}x{p.shell_wall_thk_mm:.0f} mm | Length: {p.caisson_length_mm:.0f} mm | Volume: {r.caisson_internal_volume_m3:.1f} m\u00b3")
        painter.drawText(20, 64, f"Flooded Weight: {r.total_flooded_weight_kn:.1f} kN | Deck Gusset Shear: {r.deck_gusset_shear_stress_mpa:.1f} MPa (Util: {r.gusset_shear_utilization:.3f})")
        painter.drawText(20, 80, f"Hoop Stress: {r.shell_hoop_stress_mpa:.1f} MPa (Util: {r.shell_pressure_utilization:.3f}) | Wave Flexure: {r.caisson_bending_stress_mpa:.1f} MPa")
        painter.drawText(20, 96, f"Discharge: {p.discharge_mode.value} | Governed By: {r.governing_mode}")

        # Status badge
        is_pass = (r.status == "PASS")
        badge_color = QColor("#16a34a") if is_pass else QColor("#dc2626")
        painter.setBrush(QBrush(badge_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 110, 16, 90, 26), 4.0, 4.0)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_txt = f"{r.status} {r.overall_utilization:.2f}"
        painter.drawText(QRectF(w - 110, 16, 90, 26), Qt.AlignmentFlag.AlignCenter, status_txt)


class OffshoreCellarDeckDrainSumpDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Offshore Cellar Deck Drain Sump S26."""

    sump_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = OffshoreCellarDeckDrainSumpParameters()
        self._updating = False

        self.setWindowTitle("Offshore Cellar Deck Drain Caisson Sump (Tekla S26) - API RP 14E / ASME VIII")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Sump Caisson Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_dia = QDoubleSpinBox()
        self.spin_dia.setRange(800.0, 2500.0)
        self.spin_dia.setSuffix(" mm")
        self.spin_dia.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Caisson Outer Dia:", self.spin_dia)

        self.spin_len = QDoubleSpinBox()
        self.spin_len.setRange(2000.0, 8000.0)
        self.spin_len.setSuffix(" mm")
        self.spin_len.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Caisson Depth / Length:", self.spin_len)

        self.spin_thk = QDoubleSpinBox()
        self.spin_thk.setRange(10.0, 40.0)
        self.spin_thk.setSuffix(" mm")
        self.spin_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Shell Wall Thickness:", self.spin_thk)

        self.spin_ca = QDoubleSpinBox()
        self.spin_ca.setRange(1.5, 6.0)
        self.spin_ca.setSuffix(" mm")
        self.spin_ca.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Corrosion Allowance:", self.spin_ca)

        self.spin_deck_thk = QDoubleSpinBox()
        self.spin_deck_thk.setRange(15.0, 50.0)
        self.spin_deck_thk.setSuffix(" mm")
        self.spin_deck_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Cellar Deck Doubler Thk:", self.spin_deck_thk)

        self.tabs.addTab(tab_geom, "Caisson Dimensions")

        # Tab 2: Process Loads & Pump
        tab_proc = QWidget()
        form_proc = QFormLayout(tab_proc)

        self.spin_surge_p = QDoubleSpinBox()
        self.spin_surge_p.setRange(100.0, 1000.0)
        self.spin_surge_p.setSuffix(" kPa")
        self.spin_surge_p.valueChanged.connect(self._on_param_changed)
        form_proc.addRow("Design Surge Pressure:", self.spin_surge_p)

        self.spin_sg = QDoubleSpinBox()
        self.spin_sg.setRange(0.80, 1.30)
        self.spin_sg.setSingleStep(0.05)
        self.spin_sg.valueChanged.connect(self._on_param_changed)
        form_proc.addRow("Liquid Specific Gravity:", self.spin_sg)

        self.spin_wave_drag = QDoubleSpinBox()
        self.spin_wave_drag.setRange(10.0, 150.0)
        self.spin_wave_drag.setSuffix(" kN")
        self.spin_wave_drag.valueChanged.connect(self._on_param_changed)
        form_proc.addRow("Wave Slam / Wind Drag:", self.spin_wave_drag)

        self.combo_mode = QComboBox()
        for m in SumpDischargeMode:
            self.combo_mode.addItem(m.value, m)
        self.combo_mode.currentIndexChanged.connect(self._on_param_changed)
        form_proc.addRow("Discharge Pumping Mode:", self.combo_mode)

        self.spin_gussets = QSpinBox()
        self.spin_gussets.setRange(4, 16)
        self.spin_gussets.valueChanged.connect(self._on_param_changed)
        form_proc.addRow("Radial Deck Gussets:", self.spin_gussets)

        self.tabs.addTab(tab_proc, "Process & Pumping")

        left_panel.addWidget(self.tabs)

        # Summary HUD Group
        grp_results = QGroupBox("API RP 14E / ASME VIII Verification")
        vbox_res = QVBoxLayout(grp_results)

        self.lbl_status = QLabel("STATUS: CALCULATING...")
        self.lbl_status.setStyleSheet("font-weight: bold; font-size: 13px; color: #38bdf8;")
        vbox_res.addWidget(self.lbl_status)

        self.lbl_details = QLabel()
        self.lbl_details.setStyleSheet("font-size: 11px; color: #cbd5e1;")
        vbox_res.addWidget(self.lbl_details)

        left_panel.addWidget(grp_results)

        # Buttons
        h_btn = QHBoxLayout()
        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        h_btn.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        h_btn.addWidget(self.btn_close)

        left_panel.addLayout(h_btn)
        main_layout.addLayout(left_panel, 1)

        # Right 2D live preview canvas
        self.preview = OffshoreCellarDeckDrainSumpPreviewWidget(self)
        main_layout.addWidget(self.preview, 2)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_dia.setValue(p.caisson_od_mm)
        self.spin_len.setValue(p.caisson_length_mm)
        self.spin_thk.setValue(p.shell_wall_thk_mm)
        self.spin_ca.setValue(p.corrosion_allowance_mm)
        self.spin_deck_thk.setValue(p.deck_plate_thk_mm)
        self.spin_surge_p.setValue(p.design_surge_pressure_kpa)
        self.spin_sg.setValue(p.liquid_specific_gravity)
        self.spin_wave_drag.setValue(p.wave_slam_drag_kn)
        idx = self.combo_mode.findData(p.discharge_mode)
        if idx >= 0:
            self.combo_mode.setCurrentIndex(idx)
        self.spin_gussets.setValue(p.gusset_count)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.caisson_od_mm = self.spin_dia.value()
        p.caisson_length_mm = self.spin_len.value()
        p.shell_wall_thk_mm = self.spin_thk.value()
        p.corrosion_allowance_mm = self.spin_ca.value()
        p.deck_plate_thk_mm = self.spin_deck_thk.value()
        p.design_surge_pressure_kpa = self.spin_surge_p.value()
        p.liquid_specific_gravity = self.spin_sg.value()
        p.wave_slam_drag_kn = self.spin_wave_drag.value()
        p.discharge_mode = self.combo_mode.currentData()
        p.gusset_count = self.spin_gussets.value()

        self._recalculate()

    def _recalculate(self):
        engine = OffshoreCellarDeckDrainSumpEngine(self.params)
        report = engine.calculate()

        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Suspension Gusset Weld: {report.deck_gusset_shear_stress_mpa:.1f} MPa (Util: {report.gusset_shear_utilization:.3f})\n"
            f"Shell Hoop Tensile Stress: {report.shell_hoop_stress_mpa:.1f} MPa (Util: {report.shell_pressure_utilization:.3f})\n"
            f"Caisson Overturning Bending: {report.caisson_bending_stress_mpa:.1f} MPa (Util: {report.caisson_bending_utilization:.3f})\n"
            f"Required Net Shell Thk: {report.required_shell_thickness_mm:.2f} mm (Provided: {self.params.shell_wall_thk_mm:.1f} mm)\n"
            f"Governing Failure Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.sump_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
