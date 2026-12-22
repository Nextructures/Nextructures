"""
gui/dialogs/offshore_turbine_nacelle_bedplate_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore Wind Turbine Nacelle Cast Steel Bedplate & Yaw Bearing Bulkhead (Tekla S19 / Ctrl+Shift+F6).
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

from core.offshore_turbine_nacelle_bedplate_engine import (
    OffshoreTurbineNacelleBedplateParameters, OffshoreTurbineNacelleBedplateEngine,
    OffshoreTurbineNacelleBedplateReport, BedplateStructuralType
)


class OffshoreTurbineNacelleBedplatePreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Offshore WTG Nacelle Bedplate & Yaw Bulkhead."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[OffshoreTurbineNacelleBedplateParameters] = None
        self.report: Optional[OffshoreTurbineNacelleBedplateReport] = None

    def update_data(self, params: OffshoreTurbineNacelleBedplateParameters, report: OffshoreTurbineNacelleBedplateReport):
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

        cx = w * 0.48
        cy = h * 0.55
        scale = min((w - 70) / (p.bedplate_length_mm * 1.15), (h - 90) / 6000.0)

        bl_px = p.bedplate_length_mm * scale
        bh_px = p.bedplate_height_mm * scale
        yaw_r_px = (p.yaw_bearing_outer_dia_mm / 2.0) * scale

        # 1. Circular Yaw Bearing Connection Ring (Bottom Flange)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 2.0))
        painter.drawRect(QRectF(cx - yaw_r_px, cy, yaw_r_px * 2.0, 16.0))

        # Yaw Bearing Studs (Dotted row)
        painter.setPen(QPen(QColor("#94a3b8"), 1.2, Qt.PenStyle.DotLine))
        painter.drawLine(int(cx - yaw_r_px + 8), int(cy + 8), int(cx + yaw_r_px - 8), int(cy + 8))

        # 2. Nacelle Mainframe Longitudinal Box Girder (Side Profile)
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        # Longitudinal bedplate profile: aft lower deck, forward raised pedestal
        front_x = cx + bl_px / 2.0
        rear_x = cx - bl_px / 2.0
        painter.drawRect(QRectF(rear_x, cy - bh_px, bl_px, bh_px))

        # 3. Front Main Rotor Bearing Housing Saddle Pedestal (Raised Boss)
        boss_r_px = (p.main_bearing_boss_dia_mm / 2.0) * scale
        boss_cx = front_x - bl_px * 0.20
        boss_cy = cy - bh_px - (p.shaft_centerline_height_mm * scale * 0.6)
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#94a3b8"), 2.0))
        painter.drawEllipse(QPointF(boss_cx, boss_cy), boss_r_px, boss_r_px)

        # Bore void
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.setPen(QPen(QColor("#64748b"), 1.2))
        painter.drawEllipse(QPointF(boss_cx, boss_cy), boss_r_px * 0.7, boss_r_px * 0.7)

        # Rotor Shaft Centerline
        painter.setPen(QPen(QColor("#f59e0b"), 1.2, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(boss_cx - boss_r_px - 20), int(boss_cy), int(front_x + 30), int(boss_cy))

        # 4. Central Transverse Torque Box Bulkhead
        painter.setBrush(QBrush(QColor("#3b4a5d")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        bulkhead_w_px = max(10.0, 60.0 * scale * 4.0)
        painter.drawRect(QRectF(cx - bulkhead_w_px / 2.0, cy - bh_px, bulkhead_w_px, bh_px))

        # 5. Aft Generator Cantilever Deck
        painter.setBrush(QBrush(QColor("#2c3e50")))
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        gen_l_px = bl_px * 0.35
        painter.drawRect(QRectF(rear_x + 10.0, cy - bh_px - 8.0, gen_l_px, 8.0))

        # Generator Outline (Hatched Box)
        painter.setBrush(QBrush(QColor("#1e3a8a")))
        painter.setPen(QPen(QColor("#3b82f6"), 1.2))
        painter.drawRoundedRect(QRectF(rear_x + 20.0, cy - bh_px - 60.0, gen_l_px - 20.0, 52.0), 4.0, 4.0)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#93c5fd"))
        painter.drawText(QRectF(rear_x + 20.0, cy - bh_px - 60.0, gen_l_px - 20.0, 52.0),
                         Qt.AlignmentFlag.AlignCenter, f"{p.turbine_rating_mw:.0f} MW Generator")

        # 6. Yaw Drive Planetary Motor Housings
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.setPen(QPen(QColor("#fbbf24"), 1.0))
        for mx in [cx - yaw_r_px * 0.75, cx + yaw_r_px * 0.75]:
            painter.drawRect(QRectF(mx - 8.0, cy - 35.0, 16.0, 35.0))

        # 7. Lifting Rigging Trunnions (Front & Aft)
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.setPen(QPen(QColor("#fef08a"), 1.0))
        trunnion_r = 7.0
        painter.drawEllipse(QPointF(front_x - 30.0, cy - bh_px * 0.7), trunnion_r, trunnion_r)
        painter.drawEllipse(QPointF(rear_x + 30.0, cy - bh_px * 0.7), trunnion_r, trunnion_r)

        # Dimension Labels
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(QRectF(rear_x, cy + 24.0, bl_px, 18.0),
                         Qt.AlignmentFlag.AlignCenter, f"Bedplate Length {p.bedplate_length_mm:.0f} mm")
        painter.drawText(QRectF(cx - yaw_r_px, cy + 8.0, yaw_r_px * 2.0, 16.0),
                         Qt.AlignmentFlag.AlignCenter, f"Yaw Bearing \u00d8{p.yaw_bearing_outer_dia_mm:.0f} mm")

        # 8. HUD Engineering Data Box
        hud_w = 230
        hud_h = 95
        hud_x = w - hud_w - 15
        hud_y = 15

        painter.setBrush(QBrush(QColor(15, 23, 42, 225)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(QRectF(hud_x, hud_y, hud_w, hud_h), 6.0, 6.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(hud_x + 10, hud_y + 18, f"Rotor Tilt Moment: {p.rotor_tilt_moment_knm:.0f} kN.m")
        painter.drawText(hud_x + 10, hud_y + 34, f"Pedestal Flexure: {r.pedestal_tilt_bending_stress_mpa:.1f} MPa ({r.pedestal_bending_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 50, f"Yaw Bolt Tension: {r.yaw_bolt_max_tension_kn:.1f} kN ({r.yaw_bolt_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 66, f"Girder Bending: {r.bedplate_girder_bending_stress_mpa:.1f} MPa ({r.girder_bending_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 82, f"Bulkhead Shear: {r.yaw_bulkhead_torsion_shear_mpa:.1f} MPa ({r.yaw_bulkhead_shear_utilization * 100:.1f}%)")

        # 9. Status & Utilization Badge
        badge_color = QColor("#22c55e") if r.status == "PASS" else QColor("#ef4444")
        painter.setBrush(QBrush(badge_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(15, 15, 170, 30), 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(15, 15, 170, 30), Qt.AlignmentFlag.AlignCenter,
                         f"{r.status} (UR: {r.overall_utilization:.3f})")


class OffshoreTurbineNacelleBedplateDialog(QDialog):
    """
    Parameter configuration dialog for Offshore WTG Nacelle Cast Steel Bedplate & Yaw Bulkhead (Tekla S19).
    """
    bedplate_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore WTG Nacelle Cast Bedplate & Yaw Bulkhead (Tekla S19)")
        self.resize(920, 620)
        self.params = OffshoreTurbineNacelleBedplateParameters()
        self.report: Optional[OffshoreTurbineNacelleBedplateReport] = None
        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QHBoxLayout(self)

        # Left Column: Configuration Tabs
        left_layout = QVBoxLayout()
        tabs = QTabWidget()

        # Tab 1: Nacelle Geometry & Structure
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_rating_mw = QDoubleSpinBox()
        self.spin_rating_mw.setRange(2.0, 25.0)
        self.spin_rating_mw.setValue(self.params.turbine_rating_mw)
        self.spin_rating_mw.setSuffix(" MW")
        self.spin_rating_mw.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("WTG Power Rating:", self.spin_rating_mw)

        self.spin_bed_len = QDoubleSpinBox()
        self.spin_bed_len.setRange(6000.0, 25000.0)
        self.spin_bed_len.setValue(self.params.bedplate_length_mm)
        self.spin_bed_len.setSuffix(" mm")
        self.spin_bed_len.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Bedplate Length:", self.spin_bed_len)

        self.spin_bed_width = QDoubleSpinBox()
        self.spin_bed_width.setRange(3000.0, 10000.0)
        self.spin_bed_width.setValue(self.params.bedplate_width_mm)
        self.spin_bed_width.setSuffix(" mm")
        self.spin_bed_width.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Bedplate Width:", self.spin_bed_width)

        self.spin_bed_height = QDoubleSpinBox()
        self.spin_bed_height.setRange(1200.0, 5000.0)
        self.spin_bed_height.setValue(self.params.bedplate_height_mm)
        self.spin_bed_height.setSuffix(" mm")
        self.spin_bed_height.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Mainframe Box Height:", self.spin_bed_height)

        self.combo_type = QComboBox()
        for t in BedplateStructuralType:
            self.combo_type.addItem(t.value, t)
        self.combo_type.currentIndexChanged.connect(self._on_values_changed)
        form_geom.addRow("Structural Type:", self.combo_type)

        tabs.addTab(tab_geom, "Nacelle Geometry")

        # Tab 2: Yaw Bearing & Bolts
        tab_yaw = QWidget()
        form_yaw = QFormLayout(tab_yaw)

        self.spin_yaw_od = QDoubleSpinBox()
        self.spin_yaw_od.setRange(2500.0, 8000.0)
        self.spin_yaw_od.setValue(self.params.yaw_bearing_outer_dia_mm)
        self.spin_yaw_od.setSuffix(" mm")
        self.spin_yaw_od.valueChanged.connect(self._on_values_changed)
        form_yaw.addRow("Yaw Bearing Outer OD:", self.spin_yaw_od)

        self.spin_yaw_pcd = QDoubleSpinBox()
        self.spin_yaw_pcd.setRange(2200.0, 7500.0)
        self.spin_yaw_pcd.setValue(self.params.yaw_bolt_circle_dia_mm)
        self.spin_yaw_pcd.setSuffix(" mm")
        self.spin_yaw_pcd.valueChanged.connect(self._on_values_changed)
        form_yaw.addRow("Bolt Pitch Circle PCD:", self.spin_yaw_pcd)

        self.spin_bolt_count = QSpinBox()
        self.spin_bolt_count.setRange(40, 240)
        self.spin_bolt_count.setValue(self.params.yaw_bolt_count)
        self.spin_bolt_count.valueChanged.connect(self._on_values_changed)
        form_yaw.addRow("Yaw Bolt Count (M42):", self.spin_bolt_count)

        self.spin_yaw_motors = QSpinBox()
        self.spin_yaw_motors.setRange(4, 16)
        self.spin_yaw_motors.setValue(self.params.yaw_motor_count)
        self.spin_yaw_motors.valueChanged.connect(self._on_values_changed)
        form_yaw.addRow("Yaw Drive Motor Count:", self.spin_yaw_motors)

        tabs.addTab(tab_yaw, "Yaw Bearing")

        # Tab 3: Aerodynamic Rotor Loads
        tab_rotor = QWidget()
        form_rotor = QFormLayout(tab_rotor)

        self.spin_thrust = QDoubleSpinBox()
        self.spin_thrust.setRange(500.0, 6000.0)
        self.spin_thrust.setValue(self.params.rotor_thrust_force_kn)
        self.spin_thrust.setSuffix(" kN")
        self.spin_thrust.valueChanged.connect(self._on_values_changed)
        form_rotor.addRow("Aerodynamic Rotor Thrust:", self.spin_thrust)

        self.spin_tilt = QDoubleSpinBox()
        self.spin_tilt.setRange(5000.0, 120000.0)
        self.spin_tilt.setValue(self.params.rotor_tilt_moment_knm)
        self.spin_tilt.setSuffix(" kN.m")
        self.spin_tilt.valueChanged.connect(self._on_values_changed)
        form_rotor.addRow("Rotor Overturning Tilt:", self.spin_tilt)

        self.spin_yaw_mom = QDoubleSpinBox()
        self.spin_yaw_mom.setRange(2000.0, 50000.0)
        self.spin_yaw_mom.setValue(self.params.rotor_yaw_moment_knm)
        self.spin_yaw_mom.setSuffix(" kN.m")
        self.spin_yaw_mom.valueChanged.connect(self._on_values_changed)
        form_rotor.addRow("Aerodynamic Yaw Torque:", self.spin_yaw_mom)

        self.spin_drivetrain_mass = QDoubleSpinBox()
        self.spin_drivetrain_mass.setRange(40.0, 400.0)
        self.spin_drivetrain_mass.setValue(self.params.drivetrain_gravity_tonnes)
        self.spin_drivetrain_mass.setSuffix(" tonnes")
        self.spin_drivetrain_mass.valueChanged.connect(self._on_values_changed)
        form_rotor.addRow("Drivetrain Total Mass:", self.spin_drivetrain_mass)

        tabs.addTab(tab_rotor, "Rotor Loads")

        left_layout.addWidget(tabs)

        # Dialog Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Tekla S19)")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)

        left_layout.addLayout(btn_layout)
        main_layout.addLayout(left_layout, 1)

        # Right Column: Live 2D Preview Canvas
        self.preview = OffshoreTurbineNacelleBedplatePreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _on_values_changed(self):
        self.params.turbine_rating_mw = self.spin_rating_mw.value()
        self.params.bedplate_length_mm = self.spin_bed_len.value()
        self.params.bedplate_width_mm = self.spin_bed_width.value()
        self.params.bedplate_height_mm = self.spin_bed_height.value()
        self.params.structural_type = self.combo_type.currentData()
        self.params.yaw_bearing_outer_dia_mm = self.spin_yaw_od.value()
        self.params.yaw_bolt_circle_dia_mm = self.spin_yaw_pcd.value()
        self.params.yaw_bolt_count = self.spin_bolt_count.value()
        self.params.yaw_motor_count = self.spin_yaw_motors.value()
        self.params.rotor_thrust_force_kn = self.spin_thrust.value()
        self.params.rotor_tilt_moment_knm = self.spin_tilt.value()
        self.params.rotor_yaw_moment_knm = self.spin_yaw_mom.value()
        self.params.drivetrain_gravity_tonnes = self.spin_drivetrain_mass.value()

        self._recalculate()

    def _sync_inputs_from_params(self):
        self.spin_rating_mw.setValue(self.params.turbine_rating_mw)
        self.spin_bed_len.setValue(self.params.bedplate_length_mm)
        self.spin_bed_width.setValue(self.params.bedplate_width_mm)
        self.spin_bed_height.setValue(self.params.bedplate_height_mm)
        idx_t = self.combo_type.findData(self.params.structural_type)
        if idx_t >= 0:
            self.combo_type.setCurrentIndex(idx_t)
        self.spin_yaw_od.setValue(self.params.yaw_bearing_outer_dia_mm)
        self.spin_yaw_pcd.setValue(self.params.yaw_bolt_circle_dia_mm)
        self.spin_bolt_count.setValue(self.params.yaw_bolt_count)
        self.spin_yaw_motors.setValue(self.params.yaw_motor_count)
        self.spin_thrust.setValue(self.params.rotor_thrust_force_kn)
        self.spin_tilt.setValue(self.params.rotor_tilt_moment_knm)
        self.spin_yaw_mom.setValue(self.params.rotor_yaw_moment_knm)
        self.spin_drivetrain_mass.setValue(self.params.drivetrain_gravity_tonnes)

    def _recalculate(self):
        engine = OffshoreTurbineNacelleBedplateEngine(self.params)
        self.report = engine.calculate()
        self.preview.update_data(self.params, self.report)

    def _on_apply_clicked(self):
        self._recalculate()
        self.bedplate_applied.emit(self.report)
        self.accept()
