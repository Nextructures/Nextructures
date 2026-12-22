"""
gui/dialogs/offshore_turbine_blade_rack_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore WTIV Deck Turbine Blade Rack & Modular Stacking Grillage (Tekla S25 / Ctrl+Alt+F10).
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

from core.offshore_turbine_blade_rack_engine import (
    OffshoreTurbineBladeRackParameters, OffshoreTurbineBladeRackEngine,
    OffshoreTurbineBladeRackReport, BladeClampType
)


class OffshoreTurbineBladeRackPreviewWidget(QWidget):
    """Real-time 2D CAD elevation canvas rendering the WTIV blade rack stacking tower."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[OffshoreTurbineBladeRackParameters] = None
        self.report: Optional[OffshoreTurbineBladeRackReport] = None

    def update_data(self, params: OffshoreTurbineBladeRackParameters, report: OffshoreTurbineBladeRackReport):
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

        cx = w / 2.0
        cy = h * 0.88
        scale = min(w / (p.rack_width_mm * 1.35), h / (p.tower_height_mm * 1.15))

        # 1. WTIV Vessel Deck Plate
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawLine(15, int(cy), w - 15, int(cy))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(20, int(cy + 14), "WTIV Cargo Main Deck Surface")

        # 2. Deck Grillage Foundation Beams (HE 400 B)
        grillage_w = p.rack_width_mm * scale
        grillage_h = max(8.0, 400.0 * scale)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        painter.drawRect(QRectF(cx - grillage_w / 2.0, cy - grillage_h, grillage_w, grillage_h))

        # 3. Vertical Tower Columns (HE 300 B)
        col_w = max(10.0, 300.0 * scale)
        tower_h = p.tower_height_mm * scale
        tower_top_y = cy - grillage_h - tower_h

        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#94a3b8"), 2.0))
        # Left column
        col_lx = cx - grillage_w * 0.44
        painter.drawRect(QRectF(col_lx - col_w / 2.0, tower_top_y, col_w, tower_h))
        # Right column
        col_rx = cx + grillage_w * 0.44
        painter.drawRect(QRectF(col_rx - col_w / 2.0, tower_top_y, col_w, tower_h))

        # 4. Diagonal Bracing Truss Lines
        painter.setPen(QPen(QColor("#0284c7"), 1.8, Qt.PenStyle.DashDotLine))
        tier_pitch = p.tier_vertical_spacing_mm * scale
        for i in range(p.blade_count):
            y_bot = cy - grillage_h - i * tier_pitch
            y_top = y_bot - tier_pitch
            if i % 2 == 0:
                painter.drawLine(int(col_lx), int(y_bot), int(col_rx), int(y_top))
            else:
                painter.drawLine(int(col_rx), int(y_bot), int(col_lx), int(y_top))

        # 5. Horizontal Stacking Shelf Beams & Blades
        root_r_px = (p.blade_root_dia_mm / 2.0) * scale * 0.55
        for i in range(p.blade_count):
            shelf_y = cy - grillage_h - (i + 1) * tier_pitch + tier_pitch * 0.25

            # Shelf cross-beam
            painter.setBrush(QBrush(QColor("#0369a1")))
            painter.setPen(QPen(QColor("#38bdf8"), 1.5))
            painter.drawRect(QRectF(col_lx, shelf_y, col_rx - col_lx, max(6.0, 260.0 * scale)))

            # Blade root circle profile
            blade_cy = shelf_y - root_r_px - 4.0
            painter.setBrush(QBrush(QColor("#f8fafc")))
            painter.setPen(QPen(QColor("#94a3b8"), 2.0))
            painter.drawEllipse(QPointF(cx, blade_cy), root_r_px, root_r_px)

            # Hydraulic clamp saddles
            painter.setBrush(QBrush(QColor("#eab308")))
            painter.setPen(QPen(QColor("#ca8a04"), 1.2))
            painter.drawRect(QRectF(cx - root_r_px - 8.0, blade_cy - 6.0, 8.0, 12.0))
            painter.drawRect(QRectF(cx + root_r_px, blade_cy - 6.0, 8.0, 12.0))

            # Blade label
            painter.setFont(QFont("Segoe UI", 7))
            painter.setPen(QColor("#0f172a"))
            painter.drawText(QRectF(cx - root_r_px, blade_cy - root_r_px, root_r_px * 2, root_r_px * 2),
                             Qt.AlignmentFlag.AlignCenter, f"BLADE #{i+1}\n{p.blade_mass_tonnes:.0f}t")

        # Technical Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 25, f"WTIV Blade Rack: {p.blade_count} Blades | Root Dia {p.blade_root_dia_mm:.0f} mm")
        painter.drawText(15, 42, f"Total Payload: {r.total_blades_payload_kn:.1f} kN | Dynamic Shear: {r.dynamic_lateral_shear_kn:.1f} kN")
        painter.drawText(15, 59, f"Overturning Moment: {r.overturning_moment_knm:.1f} kNm | Roll: \u00b1{p.design_roll_angle_deg:.1f}\u00b0")

        # HUD Stress Box
        hud_rect = QRectF(15, h - 85, 340, 70)
        painter.setBrush(QBrush(QColor(15, 23, 42, 210)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(hud_rect, 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(22, int(h - 68), f"Shelf Beam Flexure: {r.shelf_beam_bending_stress_mpa:.1f} MPa (Util: {r.shelf_beam_utilization:.3f})")
        painter.drawText(22, int(h - 52), f"Tower Column Axial: {r.tower_column_axial_stress_mpa:.1f} MPa (Util: {r.tower_column_utilization:.3f})")
        painter.drawText(22, int(h - 36), f"Root Pin Shear: {r.clamp_pin_shear_stress_mpa:.1f} MPa (Util: {r.clamp_pin_utilization:.3f})")
        painter.drawText(22, int(h - 20), f"Deck Grillage Weld: {r.deck_weld_shear_stress_mpa:.1f} MPa (Util: {r.deck_weld_utilization:.3f})")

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


class OffshoreTurbineBladeRackDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Offshore WTIV Turbine Blade Rack (Tekla S25 / Ctrl+Alt+F10)."""

    rack_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = OffshoreTurbineBladeRackParameters()
        self._updating = False

        self.setWindowTitle("Offshore WTIV Deck Turbine Blade Rack & Modular Stacking Grillage (Tekla S25) - DNV-ST-N001")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Turbine Blade Specs & Stacking
        tab_blades = QWidget()
        form_blades = QFormLayout(tab_blades)

        self.spin_blade_count = QSpinBox()
        self.spin_blade_count.setRange(1, 5)
        self.spin_blade_count.valueChanged.connect(self._on_param_changed)
        form_blades.addRow("Blades Count per Rack:", self.spin_blade_count)

        self.spin_root_dia = QDoubleSpinBox()
        self.spin_root_dia.setRange(2000.0, 6500.0)
        self.spin_root_dia.setSuffix(" mm")
        self.spin_root_dia.valueChanged.connect(self._on_param_changed)
        form_blades.addRow("Blade Root Outer Dia:", self.spin_root_dia)

        self.spin_blade_mass = QDoubleSpinBox()
        self.spin_blade_mass.setRange(15.0, 120.0)
        self.spin_blade_mass.setSuffix(" t")
        self.spin_blade_mass.valueChanged.connect(self._on_param_changed)
        form_blades.addRow("Single Blade Mass:", self.spin_blade_mass)

        self.spin_tier_pitch = QDoubleSpinBox()
        self.spin_tier_pitch.setRange(2500.0, 6000.0)
        self.spin_tier_pitch.setSuffix(" mm")
        self.spin_tier_pitch.valueChanged.connect(self._on_param_changed)
        form_blades.addRow("Stacking Tier Pitch:", self.spin_tier_pitch)

        self.combo_clamp = QComboBox()
        for ct in BladeClampType:
            self.combo_clamp.addItem(ct.value, ct)
        self.combo_clamp.currentIndexChanged.connect(self._on_param_changed)
        form_blades.addRow("Root Clamp Mechanism:", self.combo_clamp)

        self.tabs.addTab(tab_blades, "Blade & Stacking Tiers")

        # Tab 2: Frame Geometry & Profiles
        tab_frame = QWidget()
        form_frame = QFormLayout(tab_frame)

        self.spin_rack_w = QDoubleSpinBox()
        self.spin_rack_w.setRange(4000.0, 10000.0)
        self.spin_rack_w.setSuffix(" mm")
        self.spin_rack_w.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Overall Rack Width:", self.spin_rack_w)

        self.spin_tower_h = QDoubleSpinBox()
        self.spin_tower_h.setRange(6000.0, 20000.0)
        self.spin_tower_h.setSuffix(" mm")
        self.spin_tower_h.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Total Tower Height:", self.spin_tower_h)

        self.combo_col_profile = QComboBox()
        self.combo_col_profile.addItems(["HE 260 B", "HE 300 B", "HE 360 B", "HE 400 B"])
        self.combo_col_profile.currentIndexChanged.connect(self._on_param_changed)
        form_frame.addRow("Main Column Profile:", self.combo_col_profile)

        self.combo_shelf_profile = QComboBox()
        self.combo_shelf_profile.addItems(["HE 220 B", "HE 260 B", "HE 300 B", "IPE 360"])
        self.combo_shelf_profile.currentIndexChanged.connect(self._on_param_changed)
        form_frame.addRow("Tier Shelf Profile:", self.combo_shelf_profile)

        self.combo_grillage_profile = QComboBox()
        self.combo_grillage_profile.addItems(["HE 360 B", "HE 400 B", "HE 450 B", "HE 500 B"])
        self.combo_grillage_profile.currentIndexChanged.connect(self._on_param_changed)
        form_frame.addRow("Deck Grillage Profile:", self.combo_grillage_profile)

        self.tabs.addTab(tab_frame, "Frame & Structural Profiles")

        # Tab 3: Dynamic Marine Metocean Motion
        tab_marine = QWidget()
        form_marine = QFormLayout(tab_marine)

        self.spin_roll_angle = QDoubleSpinBox()
        self.spin_roll_angle.setRange(3.0, 30.0)
        self.spin_roll_angle.setSuffix(" deg")
        self.spin_roll_angle.valueChanged.connect(self._on_param_changed)
        form_marine.addRow("Transit Roll Amplitude:", self.spin_roll_angle)

        self.spin_roll_period = QDoubleSpinBox()
        self.spin_roll_period.setRange(5.0, 25.0)
        self.spin_roll_period.setSuffix(" s")
        self.spin_roll_period.valueChanged.connect(self._on_param_changed)
        form_marine.addRow("Natural Roll Period:", self.spin_roll_period)

        self.spin_heave = QDoubleSpinBox()
        self.spin_heave.setRange(0.05, 0.80)
        self.spin_heave.setSingleStep(0.05)
        self.spin_heave.valueChanged.connect(self._on_param_changed)
        form_marine.addRow("Dynamic Heave Factor (g):", self.spin_heave)

        self.spin_pin_dia = QDoubleSpinBox()
        self.spin_pin_dia.setRange(40.0, 140.0)
        self.spin_pin_dia.setSuffix(" mm")
        self.spin_pin_dia.valueChanged.connect(self._on_param_changed)
        form_marine.addRow("Hydraulic Pin Diameter:", self.spin_pin_dia)

        self.tabs.addTab(tab_marine, "Marine Transit Dynamics")

        left_panel.addWidget(self.tabs)

        # Status & Results Group
        grp_results = QGroupBox("Engineering Code Compliance (DNV-ST-N001 / ISO 19902)")
        res_layout = QVBoxLayout(grp_results)

        self.lbl_status = QLabel("STATUS: CALCULATING...")
        self.lbl_details = QLabel()
        self.lbl_details.setStyleSheet("font-family: Consolas, monospace; font-size: 11px;")
        res_layout.addWidget(self.lbl_status)
        res_layout.addWidget(self.lbl_details)
        left_panel.addWidget(grp_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, 1)

        # Right Panel: 2D Live Preview Canvas
        self.preview = OffshoreTurbineBladeRackPreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_blade_count.setValue(p.blade_count)
        self.spin_root_dia.setValue(p.blade_root_dia_mm)
        self.spin_blade_mass.setValue(p.blade_mass_tonnes)
        self.spin_tier_pitch.setValue(p.tier_vertical_spacing_mm)
        idx_c = self.combo_clamp.findData(p.clamp_type)
        if idx_c >= 0:
            self.combo_clamp.setCurrentIndex(idx_c)
        self.spin_rack_w.setValue(p.rack_width_mm)
        self.spin_tower_h.setValue(p.tower_height_mm)
        idx_col = self.combo_col_profile.findText(p.main_column_profile)
        if idx_col >= 0:
            self.combo_col_profile.setCurrentIndex(idx_col)
        idx_sh = self.combo_shelf_profile.findText(p.tier_beam_profile)
        if idx_sh >= 0:
            self.combo_shelf_profile.setCurrentIndex(idx_sh)
        idx_gr = self.combo_grillage_profile.findText(p.deck_grillage_profile)
        if idx_gr >= 0:
            self.combo_grillage_profile.setCurrentIndex(idx_gr)
        self.spin_roll_angle.setValue(p.design_roll_angle_deg)
        self.spin_roll_period.setValue(p.design_roll_period_s)
        self.spin_heave.setValue(p.heave_accel_g)
        self.spin_pin_dia.setValue(p.clamp_pin_dia_mm)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.blade_count = self.spin_blade_count.value()
        p.blade_root_dia_mm = self.spin_root_dia.value()
        p.blade_mass_tonnes = self.spin_blade_mass.value()
        p.tier_vertical_spacing_mm = self.spin_tier_pitch.value()
        p.clamp_type = self.combo_clamp.currentData()
        p.rack_width_mm = self.spin_rack_w.value()
        p.tower_height_mm = self.spin_tower_h.value()
        p.main_column_profile = self.combo_col_profile.currentText()
        p.tier_beam_profile = self.combo_shelf_profile.currentText()
        p.deck_grillage_profile = self.combo_grillage_profile.currentText()
        p.design_roll_angle_deg = self.spin_roll_angle.value()
        p.design_roll_period_s = self.spin_roll_period.value()
        p.heave_accel_g = self.spin_heave.value()
        p.clamp_pin_dia_mm = self.spin_pin_dia.value()

        self._recalculate()

    def _recalculate(self):
        engine = OffshoreTurbineBladeRackEngine(self.params)
        report = engine.calculate()

        # Update HUD
        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Shelf Beam Bending Stress: {report.shelf_beam_bending_stress_mpa:.1f} MPa (Util: {report.shelf_beam_utilization:.3f})\n"
            f"Tower Column Axial Stress: {report.tower_column_axial_stress_mpa:.1f} MPa (Util: {report.tower_column_utilization:.3f})\n"
            f"Clamp Pin Shear Stress: {report.clamp_pin_shear_stress_mpa:.1f} MPa (Util: {report.clamp_pin_utilization:.3f})\n"
            f"Deck Weld Shear Stress: {report.deck_weld_shear_stress_mpa:.1f} MPa (Util: {report.deck_weld_utilization:.3f})\n"
            f"Governing Failure Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.rack_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
