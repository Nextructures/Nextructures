"""
gui/dialogs/offshore_monopile_scour_collar_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore Wind Monopile Seabed Scour Protection Collar & Frond Mat Flange (Tekla S21 / Ctrl+Shift+F4).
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

from core.offshore_monopile_scour_collar_engine import (
    OffshoreMonopileScourCollarParameters, OffshoreMonopileScourCollarEngine,
    OffshoreMonopileScourCollarReport, ScourCollarProfileType
)


class OffshoreMonopileScourCollarPreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Monopile Scour Protection Collar & Frond Mat Flange."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[OffshoreMonopileScourCollarParameters] = None
        self.report: Optional[OffshoreMonopileScourCollarReport] = None

    def update_data(self, params: OffshoreMonopileScourCollarParameters, report: OffshoreMonopileScourCollarReport):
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
        cy = h * 0.48
        scale = min(w / (p.collar_outer_dia_mm * 1.25), h / 3600.0)

        mono_r_px = (p.monopile_dia_mm / 2.0) * scale
        collar_r_px = (p.collar_outer_dia_mm / 2.0) * scale
        cantilever_px = collar_r_px - mono_r_px
        z_col_px = cy

        # 1. Monopile Central Hull Shell (Elevation Cross Section)
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawRect(QRectF(cx - mono_r_px, 30, mono_r_px * 2.0, h - 80))

        # Centerline (Dash-Dot)
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx), 20, int(cx), int(h - 40))

        # 2. Doubler Sleeve Plate on Monopile Exterior
        doub_h_px = p.doubler_sleeve_height_mm * scale
        doub_t_px = max(4.0, p.doubler_thk_mm * scale * 2.5)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        # Left doubler
        painter.drawRect(QRectF(cx - mono_r_px - doub_t_px, z_col_px - doub_h_px / 2.0, doub_t_px, doub_h_px))
        # Right doubler
        painter.drawRect(QRectF(cx + mono_r_px, z_col_px - doub_h_px / 2.0, doub_t_px, doub_h_px))

        # 3. Horizontal Scour Protection Collar Plates (Left & Right Cantilever)
        col_t_px = max(6.0, p.collar_plate_thk_mm * scale * 2.5)
        painter.setBrush(QBrush(QColor("#0284c7")))  # Marine blue collar
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        # Left collar plate
        painter.drawRect(QRectF(cx - collar_r_px, z_col_px, cantilever_px, col_t_px))
        # Right collar plate
        painter.drawRect(QRectF(cx + mono_r_px, z_col_px, cantilever_px, col_t_px))

        # 4. Radial Gusset Stiffeners Underneath Collar
        guss_h_px = p.gusset_height_mm * scale
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.setPen(QPen(QColor("#7dd3fc"), 1.5))
        # Left triangular gusset
        p_left_1 = QPointF(cx - mono_r_px, z_col_px + col_t_px)
        p_left_2 = QPointF(cx - mono_r_px, z_col_px + col_t_px + guss_h_px)
        p_left_3 = QPointF(cx - collar_r_px + 20.0, z_col_px + col_t_px)
        painter.drawPolygon([p_left_1, p_left_2, p_left_3])
        # Right triangular gusset
        p_rt_1 = QPointF(cx + mono_r_px, z_col_px + col_t_px)
        p_rt_2 = QPointF(cx + mono_r_px, z_col_px + col_t_px + guss_h_px)
        p_rt_3 = QPointF(cx + collar_r_px - 20.0, z_col_px + col_t_px)
        painter.drawPolygon([p_rt_1, p_rt_2, p_rt_3])

        # 5. Perimeter Frond Mat Retention Rim Angle Flange
        rim_w_px = max(6.0, p.frond_mat_receptacle_width_mm * scale * 2.0)
        painter.setBrush(QBrush(QColor("#eab308")))  # Gold frond flange
        painter.setPen(QPen(QColor("#fde047"), 1.5))
        painter.drawRect(QRectF(cx - collar_r_px, z_col_px - 14.0, rim_w_px, 14.0))
        painter.drawRect(QRectF(cx + collar_r_px - rim_w_px, z_col_px - 14.0, rim_w_px, 14.0))

        # Frond Mat Tether Tendons (Hatching/Simulated)
        painter.setPen(QPen(QColor("#ca8a04"), 1.0, Qt.PenStyle.DashLine))
        for fx in [cx - collar_r_px + 10.0, cx + collar_r_px - 10.0]:
            painter.drawLine(int(fx), int(z_col_px - 14.0), int(fx + (15.0 if fx > cx else -15.0)), int(z_col_px - 35.0))

        # 6. Seabed Mudline & Scour Vortex Flow Indicators
        seabed_y = z_col_px + (p.collar_height_above_seabed_mm * scale)
        painter.setPen(QPen(QColor("#854d0e"), 2.0, Qt.PenStyle.DashLine))
        painter.drawLine(15, int(seabed_y), int(w - 15), int(seabed_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#a16207"))
        painter.drawText(20, int(seabed_y - 5), "Seabed Mudline")

        # Scour Vortex suppression arrows
        painter.setPen(QPen(QColor("#06b6d4"), 1.2))
        painter.drawArc(QRectF(cx - collar_r_px - 30.0, z_col_px + 15.0, 40.0, 40.0), 30 * 16, 240 * 16)
        painter.drawArc(QRectF(cx + collar_r_px - 10.0, z_col_px + 15.0, 40.0, 40.0), -60 * 16, 240 * 16)

        # 7. Lifting Trunnions & Anodes
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#f8fafc"), 1.2))
        trunnion_w = 16.0
        painter.drawRoundedRect(QRectF(cx - collar_r_px + 40.0, z_col_px - 22.0, trunnion_w, 12.0), 3.0, 3.0)
        painter.drawRoundedRect(QRectF(cx + collar_r_px - 40.0 - trunnion_w, z_col_px - 22.0, trunnion_w, 12.0), 3.0, 3.0)

        # Dimensions & Text Labels
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(QRectF(cx - mono_r_px, 45, mono_r_px * 2.0, 20),
                         Qt.AlignmentFlag.AlignCenter, f"Monopile \u00d8{p.monopile_dia_mm:.0f} mm")
        painter.drawText(QRectF(cx - collar_r_px, z_col_px + col_t_px + guss_h_px + 10, collar_r_px * 2.0, 20),
                         Qt.AlignmentFlag.AlignCenter, f"Scour Collar Outer \u00d8{p.collar_outer_dia_mm:.0f} mm (Cantilever {p.collar_outer_dia_mm - p.monopile_dia_mm:.0f} mm)")

        # 8. HUD Stress & Engineering Data Box
        hud_w = 230
        hud_h = 100
        hud_x = w - hud_w - 15
        hud_y = 15

        painter.setBrush(QBrush(QColor(15, 23, 42, 225)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(QRectF(hud_x, hud_y, hud_w, hud_h), 6.0, 6.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(hud_x + 10, hud_y + 18, f"Dynamic Scour Pres: {r.scour_dynamic_pressure_kpa:.1f} kPa")
        painter.drawText(hud_x + 10, hud_y + 34, f"Plate Bending: {r.collar_plate_bending_stress_mpa:.1f} MPa ({r.collar_plate_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 50, f"Gusset von Mises: {r.gusset_von_mises_stress_mpa:.1f} MPa ({r.gusset_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 66, f"Doubler Weld: {r.doubler_weld_shear_stress_mpa:.1f} MPa ({r.doubler_weld_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 82, f"Frond Tether: {r.frond_mat_tether_check}")

        # 9. Status & Utilization Badge
        badge_color = QColor("#22c55e") if r.status == "PASS" else QColor("#ef4444")
        painter.setBrush(QBrush(badge_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(15, 15, 170, 30), 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(15, 15, 170, 30), Qt.AlignmentFlag.AlignCenter,
                         f"{r.status} (UR: {r.overall_utilization:.3f})")


class OffshoreMonopileScourCollarDialog(QDialog):
    """
    Parameter configuration dialog for Offshore Monopile Scour Protection Collar & Frond Mat Flange (Tekla S21).
    """
    scour_collar_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Wind Monopile Scour Protection Collar & Frond Mat Flange (Macro S21)")
        self.resize(920, 620)
        self.params = OffshoreMonopileScourCollarParameters()
        self.report: Optional[OffshoreMonopileScourCollarReport] = None
        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QHBoxLayout(self)

        # Left Column: Configuration Tabs
        left_layout = QVBoxLayout()
        tabs = QTabWidget()

        # Tab 1: Collar Geometry & Foundation
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_monopile_dia = QDoubleSpinBox()
        self.spin_monopile_dia.setRange(4000.0, 16000.0)
        self.spin_monopile_dia.setValue(self.params.monopile_dia_mm)
        self.spin_monopile_dia.setSuffix(" mm")
        self.spin_monopile_dia.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Monopile Outer Diameter:", self.spin_monopile_dia)

        self.spin_collar_dia = QDoubleSpinBox()
        self.spin_collar_dia.setRange(6000.0, 24000.0)
        self.spin_collar_dia.setValue(self.params.collar_outer_dia_mm)
        self.spin_collar_dia.setSuffix(" mm")
        self.spin_collar_dia.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Scour Collar Outer Diameter:", self.spin_collar_dia)

        self.spin_collar_thk = QDoubleSpinBox()
        self.spin_collar_thk.setRange(20.0, 120.0)
        self.spin_collar_thk.setValue(self.params.collar_plate_thk_mm)
        self.spin_collar_thk.setSuffix(" mm")
        self.spin_collar_thk.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Collar Plate Thickness:", self.spin_collar_thk)

        self.spin_collar_height = QDoubleSpinBox()
        self.spin_collar_height.setRange(200.0, 5000.0)
        self.spin_collar_height.setValue(self.params.collar_height_above_seabed_mm)
        self.spin_collar_height.setSuffix(" mm")
        self.spin_collar_height.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Elevation Above Mudline:", self.spin_collar_height)

        self.spin_doubler_thk = QDoubleSpinBox()
        self.spin_doubler_thk.setRange(15.0, 90.0)
        self.spin_doubler_thk.setValue(self.params.doubler_thk_mm)
        self.spin_doubler_thk.setSuffix(" mm")
        self.spin_doubler_thk.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Doubler Sleeve Thickness:", self.spin_doubler_thk)

        self.spin_doubler_height = QDoubleSpinBox()
        self.spin_doubler_height.setRange(600.0, 4000.0)
        self.spin_doubler_height.setValue(self.params.doubler_sleeve_height_mm)
        self.spin_doubler_height.setSuffix(" mm")
        self.spin_doubler_height.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Doubler Sleeve Height:", self.spin_doubler_height)

        tabs.addTab(tab_geom, "Collar Geometry")

        # Tab 2: Gusset Stiffeners & Frond Mat Flange
        tab_gusset = QWidget()
        form_gusset = QFormLayout(tab_gusset)

        self.spin_gusset_count = QSpinBox()
        self.spin_gusset_count.setRange(4, 48)
        self.spin_gusset_count.setValue(self.params.radial_gusset_count)
        self.spin_gusset_count.valueChanged.connect(self._on_values_changed)
        form_gusset.addRow("Radial Gusset Count:", self.spin_gusset_count)

        self.spin_gusset_thk = QDoubleSpinBox()
        self.spin_gusset_thk.setRange(12.0, 80.0)
        self.spin_gusset_thk.setValue(self.params.gusset_thk_mm)
        self.spin_gusset_thk.setSuffix(" mm")
        self.spin_gusset_thk.valueChanged.connect(self._on_values_changed)
        form_gusset.addRow("Gusset Plate Thickness:", self.spin_gusset_thk)

        self.spin_gusset_height = QDoubleSpinBox()
        self.spin_gusset_height.setRange(300.0, 2500.0)
        self.spin_gusset_height.setValue(self.params.gusset_height_mm)
        self.spin_gusset_height.setSuffix(" mm")
        self.spin_gusset_height.valueChanged.connect(self._on_values_changed)
        form_gusset.addRow("Gusset Vertical Height:", self.spin_gusset_height)

        self.spin_frond_width = QDoubleSpinBox()
        self.spin_frond_width.setRange(100.0, 1000.0)
        self.spin_frond_width.setValue(self.params.frond_mat_receptacle_width_mm)
        self.spin_frond_width.setSuffix(" mm")
        self.spin_frond_width.valueChanged.connect(self._on_values_changed)
        form_gusset.addRow("Frond Flange Rim Width:", self.spin_frond_width)

        tabs.addTab(tab_gusset, "Gussets & Fronds")

        # Tab 3: Seabed Hydrodynamics & Environmental Loads
        tab_hydro = QWidget()
        form_hydro = QFormLayout(tab_hydro)

        self.spin_current_vel = QDoubleSpinBox()
        self.spin_current_vel.setRange(0.2, 8.0)
        self.spin_current_vel.setValue(self.params.current_scour_velocity_ms)
        self.spin_current_vel.setSuffix(" m/s")
        self.spin_current_vel.valueChanged.connect(self._on_values_changed)
        form_hydro.addRow("Tidal Current Velocity:", self.spin_current_vel)

        self.spin_wave_vel = QDoubleSpinBox()
        self.spin_wave_vel.setRange(0.1, 6.0)
        self.spin_wave_vel.setValue(self.params.wave_orbital_velocity_ms)
        self.spin_wave_vel.setSuffix(" m/s")
        self.spin_wave_vel.valueChanged.connect(self._on_values_changed)
        form_hydro.addRow("Wave Orbital Velocity:", self.spin_wave_vel)

        self.spin_lift_load = QDoubleSpinBox()
        self.spin_lift_load.setRange(50.0, 3000.0)
        self.spin_lift_load.setValue(self.params.seabed_hydrodynamic_lift_kn)
        self.spin_lift_load.setSuffix(" kN")
        self.spin_lift_load.valueChanged.connect(self._on_values_changed)
        form_hydro.addRow("Vortex Suction Lift:", self.spin_lift_load)

        self.spin_moment = QDoubleSpinBox()
        self.spin_moment.setRange(100.0, 10000.0)
        self.spin_moment.setValue(self.params.overturning_moment_knm)
        self.spin_moment.setSuffix(" kN.m")
        self.spin_moment.valueChanged.connect(self._on_values_changed)
        form_hydro.addRow("Overturning Moment:", self.spin_moment)

        tabs.addTab(tab_hydro, "Hydrodynamics")

        left_layout.addWidget(tabs)

        # Dialog Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Tekla Macro S21)")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)

        left_layout.addLayout(btn_layout)
        main_layout.addLayout(left_layout, 1)

        # Right Column: 2D Live Preview Canvas
        self.preview = OffshoreMonopileScourCollarPreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _on_values_changed(self):
        self.params.monopile_dia_mm = self.spin_monopile_dia.value()
        self.params.collar_outer_dia_mm = self.spin_collar_dia.value()
        self.params.collar_plate_thk_mm = self.spin_collar_thk.value()
        self.params.collar_height_above_seabed_mm = self.spin_collar_height.value()
        self.params.doubler_thk_mm = self.spin_doubler_thk.value()
        self.params.doubler_sleeve_height_mm = self.spin_doubler_height.value()
        self.params.radial_gusset_count = self.spin_gusset_count.value()
        self.params.gusset_thk_mm = self.spin_gusset_thk.value()
        self.params.gusset_height_mm = self.spin_gusset_height.value()
        self.params.frond_mat_receptacle_width_mm = self.spin_frond_width.value()
        self.params.current_scour_velocity_ms = self.spin_current_vel.value()
        self.params.wave_orbital_velocity_ms = self.spin_wave_vel.value()
        self.params.seabed_hydrodynamic_lift_kn = self.spin_lift_load.value()
        self.params.overturning_moment_knm = self.spin_moment.value()

        self._recalculate()

    def _sync_inputs_from_params(self):
        self.spin_monopile_dia.setValue(self.params.monopile_dia_mm)
        self.spin_collar_dia.setValue(self.params.collar_outer_dia_mm)
        self.spin_collar_thk.setValue(self.params.collar_plate_thk_mm)
        self.spin_collar_height.setValue(self.params.collar_height_above_seabed_mm)
        self.spin_doubler_thk.setValue(self.params.doubler_thk_mm)
        self.spin_doubler_height.setValue(self.params.doubler_sleeve_height_mm)
        self.spin_gusset_count.setValue(self.params.radial_gusset_count)
        self.spin_gusset_thk.setValue(self.params.gusset_thk_mm)
        self.spin_gusset_height.setValue(self.params.gusset_height_mm)
        self.spin_frond_width.setValue(self.params.frond_mat_receptacle_width_mm)
        self.spin_current_vel.setValue(self.params.current_scour_velocity_ms)
        self.spin_wave_vel.setValue(self.params.wave_orbital_velocity_ms)
        self.spin_lift_load.setValue(self.params.seabed_hydrodynamic_lift_kn)
        self.spin_moment.setValue(self.params.overturning_moment_knm)

    def _recalculate(self):
        engine = OffshoreMonopileScourCollarEngine(self.params)
        self.report = engine.calculate()
        self.preview.update_data(self.params, self.report)

    def _on_apply_clicked(self):
        self._recalculate()
        self.scour_collar_applied.emit(self.report)
        self.accept()
