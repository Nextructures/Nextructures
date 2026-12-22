"""
gui/dialogs/horton_sphere_dialog.py

Interactive Tekla-Themed Dialog for Horton Spherical Pressure Storage Vessels & Support Legs
(Tekla Structures Macro S97 / ASME BPVC Section VIII Div 1 & 2 / PD 5500 / API 620 Parity).
Features live 2D CAD elevation canvas, ASME shell plate thickness sizing, equatorial tubular legs,
seismic cross-tie rod bracing, and baseplate anchor bolt capacity verification.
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

from core.horton_sphere_engine import (
    HortonSphereParameters, HortonSphereDesignReport, HortonSphereEngine,
    SphereSupportType
)


class HortonSpherePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Horton Sphere elevation, column legs, and cross-ties."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = HortonSphereParameters()
        self.report: Optional[HortonSphereDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: HortonSphereParameters, report: HortonSphereDesignReport):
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

        cx = w * 0.50
        ground_y = h - 45.0

        # Ground line
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(20, int(ground_y), w - 20, int(ground_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(25, int(ground_y) + 15, "GROUND EL \u00b10.000m")

        # Scaling: total height = leg_height + sphere_radius + margin
        D_mm = self.params.sphere_diameter_mm
        R_mm = D_mm / 2.0
        H_leg_mm = self.params.leg_height_mm
        total_h_mm = H_leg_mm + R_mm + 2000.0

        scale = (h - 90.0) / max(1000.0, total_h_mm)
        scale = min(scale, (w - 80.0) / max(1000.0, D_mm * 1.3))

        cy_sphere = ground_y - (H_leg_mm * scale)
        r_px = R_mm * scale

        # 1. Column Legs (Equatorial Tangential Posts)
        N_legs = max(4, self.params.num_support_legs)
        leg_xs = []
        for i in range(N_legs):
            theta = i * (2.0 * math.pi / N_legs)
            # 2D projection on X axis
            x_leg = cx + r_px * math.cos(theta)
            leg_xs.append(x_leg)

        # Draw legs from ground to cy_sphere
        leg_w_px = max(4.0, (self.params.leg_diameter_mm * scale))
        for x_leg in leg_xs:
            # Column tubular pipe
            painter.setPen(QPen(QColor("#d97706"), 1))
            painter.setBrush(QBrush(QColor(245, 158, 11, 160)))
            painter.drawRect(QRectF(x_leg - leg_w_px / 2.0, cy_sphere, leg_w_px, ground_y - cy_sphere))

            # Baseplate
            bp_w = leg_w_px * 1.8
            painter.setBrush(QBrush(QColor("#334155")))
            painter.drawRect(QRectF(x_leg - bp_w / 2.0, ground_y - 4, bp_w, 4))

            # Wrapper Reinforcement Pad at Equator
            pad_h_px = (self.params.reinforcement_pad_height_mm * scale)
            pad_w_px = leg_w_px * 1.4
            painter.setBrush(QBrush(QColor("#b45309")))
            painter.drawRect(QRectF(x_leg - pad_w_px / 2.0, cy_sphere - pad_h_px / 2.0, pad_w_px, pad_h_px))

        # 2. Diagonal Seismic Bracing (X-Bracing between outer visible columns)
        sorted_legs = sorted(list(set([round(x, 1) for x in leg_xs])))
        painter.setPen(QPen(QColor("#ef4444"), 1, Qt.PenStyle.DashLine))
        for i in range(len(sorted_legs) - 1):
            x1 = sorted_legs[i]
            x2 = sorted_legs[i + 1]
            if abs(x2 - x1) > 15:
                y_bot = ground_y - 10
                y_top = cy_sphere + 10
                painter.drawLine(int(x1), int(y_bot), int(x2), int(y_top))
                painter.drawLine(int(x1), int(y_top), int(x2), int(y_bot))
                # Central turnbuckle diamond
                mid_x = (x1 + x2) / 2.0
                mid_y = (y_bot + y_top) / 2.0
                painter.setBrush(QBrush(QColor("#fca5a5")))
                painter.drawEllipse(QPointF(mid_x, mid_y), 3.0, 3.0)

        # 3. Main Spherical Pressure Shell
        sphere_rect = QRectF(cx - r_px, cy_sphere - r_px, r_px * 2.0, r_px * 2.0)
        painter.setPen(QPen(QColor("#38bdf8"), 2.5))
        painter.setBrush(QBrush(QColor(14, 165, 233, 45)))
        painter.drawEllipse(sphere_rect)

        # Liquid level fill shading if report present
        fill_ratio = self.params.liquid_fill_ratio
        if fill_ratio > 0.05:
            liquid_h_px = r_px * 2.0 * fill_ratio
            liquid_top_y = (cy_sphere + r_px) - liquid_h_px
            liq_path = QPainterPath()
            liq_path.addEllipse(sphere_rect)
            painter.save()
            painter.setClipPath(liq_path)
            painter.fillRect(QRectF(cx - r_px, liquid_top_y, r_px * 2.0, liquid_h_px), QColor(56, 189, 248, 80))
            painter.setPen(QPen(QColor("#7dd3fc"), 1, Qt.PenStyle.DashDotLine))
            painter.drawLine(int(cx - r_px), int(liquid_top_y), int(cx + r_px), int(liquid_top_y))
            painter.restore()

        # Equator Datum Line
        painter.setPen(QPen(QColor(255, 255, 255, 70), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(cx - r_px), int(cy_sphere), int(cx + r_px), int(cy_sphere))

        # Top Process Nozzle / Manifold
        nozzle_h = 15.0
        nozzle_w = 10.0
        painter.setPen(QPen(QColor("#e0f2fe"), 1.5))
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.drawRect(QRectF(cx - nozzle_w / 2.0, cy_sphere - r_px - nozzle_h, nozzle_w, nozzle_h))
        painter.drawRect(QRectF(cx - nozzle_w, cy_sphere - r_px - nozzle_h - 3, nozzle_w * 2.0, 3))

        # Bottom Drain Nozzle
        painter.drawRect(QRectF(cx - nozzle_w / 2.0, cy_sphere + r_px, nozzle_w, nozzle_h))

        # 4. Dimension Annotations
        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))

        # Diameter label
        painter.drawText(int(cx - 50), int(cy_sphere - 8), f"\u00d8 {D_mm/1000:.1f}m Sphere")
        # Leg height label
        painter.drawText(int(cx + r_px + 12), int((cy_sphere + ground_y) / 2), f"H_leg={H_leg_mm/1000:.1f}m")

        # 5. Status Watermark Badges
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, "HORTON SPHERE S97 | ASME BPVC SEC VIII DIV 1")

        if self.report:
            is_ok = (self.report.adequacy == "ADEQUATE")
            badge_color = QColor("#10b981") if is_ok else QColor("#ef4444")
            painter.setPen(QPen(badge_color, 1.5))
            painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 40)))
            painter.drawRoundedRect(QRectF(w - 145, 12, 130, 26), 4, 4)
            painter.setPen(badge_color)
            painter.drawText(w - 135, 29, f"STATUS: {self.report.adequacy}")

            painter.setFont(QFont("Consolas", 8))
            painter.setPen(QColor("#cbd5e1"))
            painter.drawText(15, 40, f"Vol: {self.report.total_sphere_volume_m3:.0f} m\u00b3 | Liq: {self.report.operating_liquid_volume_m3:.0f} m\u00b3 ({self.report.liquid_mass_tonnes:.0f} t)")
            painter.drawText(15, 54, f"ASME t_req: {self.report.asme_min_required_thickness_mm:.1f} mm (actual {self.params.shell_thickness_mm:.1f} mm, util {self.report.shell_thickness_utilization:.2f})")
            painter.drawText(15, 68, f"Legs ({self.params.num_support_legs}): util {self.report.leg_axial_utilization:.2f} | Ties util {self.report.tie_rod_utilization:.2f}")


class HortonSphereDialog(QDialog):
    """
    Tekla Structures 2022 Dark Theme CAD Dialog for Horton Spherical Pressure Storage Vessels (S97).
    """
    sphere_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[HortonSphereParameters] = None):
        super().__init__(parent)
        self.params = params or HortonSphereParameters()
        self.report: Optional[HortonSphereDesignReport] = None

        self.setWindowTitle("Horton Spherical Pressure Vessel & Support Legs (S97)")
        self.resize(1020, 680)
        self.setStyleSheet("""
            QDialog { background-color: #1e293b; color: #f8fafc; font-family: 'Segoe UI'; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #0f172a; border-radius: 4px; }
            QTabBar::tab { background-color: #1e293b; color: #94a3b8; padding: 8px 16px; border-top-left-radius: 4px; border-top-right-radius: 4px; margin-right: 2px; }
            QTabBar::tab:selected { background-color: #0f172a; color: #38bdf8; font-weight: bold; border: 1px solid #334155; border-bottom: none; }
            QGroupBox { border: 1px solid #334155; border-radius: 6px; margin-top: 10px; font-weight: bold; color: #38bdf8; padding-top: 14px; }
            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 6px; }
            QLabel { color: #cbd5e1; font-size: 11px; }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox { background-color: #1e293b; border: 1px solid #475569; border-radius: 4px; color: #f8fafc; padding: 4px; min-height: 20px; font-size: 11px; }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
            QPushButton { background-color: #0284c7; color: white; border: none; border-radius: 4px; padding: 6px 14px; font-weight: bold; font-size: 11px; }
            QPushButton:hover { background-color: #0369a1; }
            QPushButton#cancelBtn { background-color: #475569; }
            QPushButton#cancelBtn:hover { background-color: #334155; }
        """)

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Split: Left Controls Tabs, Right Live 2D Preview Canvas
        content_layout = QHBoxLayout()
        content_layout.setSpacing(12)

        # Tab Widget for Inputs
        self.tabs = QTabWidget()

        # TAB 1: Sphere & Shell Parameters
        tab_sphere = QWidget()
        l_sphere = QVBoxLayout(tab_sphere)

        gb_geom = QGroupBox("Spherical Shell Geometry (ASME Section VIII Div 1)")
        grid_geom = QGridLayout(gb_geom)

        grid_geom.addWidget(QLabel("Sphere Diameter (mm):"), 0, 0)
        self.spn_diam = QDoubleSpinBox()
        self.spn_diam.setRange(4000.0, 40000.0)
        self.spn_diam.setSingleStep(500.0)
        self.spn_diam.setValue(self.params.sphere_diameter_mm)
        self.spn_diam.valueChanged.connect(self._on_param_changed)
        grid_geom.addWidget(self.spn_diam, 0, 1)

        grid_geom.addWidget(QLabel("Shell Thickness (mm):"), 1, 0)
        self.spn_thick = QDoubleSpinBox()
        self.spn_thick.setRange(10.0, 150.0)
        self.spn_thick.setSingleStep(1.0)
        self.spn_thick.setValue(self.params.shell_thickness_mm)
        self.spn_thick.valueChanged.connect(self._on_param_changed)
        grid_geom.addWidget(self.spn_thick, 1, 1)

        grid_geom.addWidget(QLabel("Design Pressure (MPa):"), 2, 0)
        self.spn_pres = QDoubleSpinBox()
        self.spn_pres.setRange(0.10, 10.0)
        self.spn_pres.setSingleStep(0.10)
        self.spn_pres.setValue(self.params.design_pressure_mpa)
        self.spn_pres.valueChanged.connect(self._on_param_changed)
        grid_geom.addWidget(self.spn_pres, 2, 1)

        grid_geom.addWidget(QLabel("Corrosion Allowance (mm):"), 3, 0)
        self.spn_ca = QDoubleSpinBox()
        self.spn_ca.setRange(0.0, 20.0)
        self.spn_ca.setValue(self.params.corrosion_allowance_mm)
        self.spn_ca.valueChanged.connect(self._on_param_changed)
        grid_geom.addWidget(self.spn_ca, 3, 1)

        grid_geom.addWidget(QLabel("Material Plate Grade:"), 4, 0)
        self.cmb_mat = QComboBox()
        self.cmb_mat.addItems(["SA-516 Gr 70", "SA-537 Cl 1", "SA-285 Gr C", "P355NL2"])
        self.cmb_mat.setCurrentText(self.params.material_grade)
        self.cmb_mat.currentTextChanged.connect(self._on_param_changed)
        grid_geom.addWidget(self.cmb_mat, 4, 1)

        grid_geom.addWidget(QLabel("Liquid Density (kg/m\u00b3):"), 5, 0)
        self.spn_rho = QDoubleSpinBox()
        self.spn_rho.setRange(400.0, 1200.0)
        self.spn_rho.setValue(self.params.operating_liquid_density_kg_m3)
        self.spn_rho.valueChanged.connect(self._on_param_changed)
        grid_geom.addWidget(self.spn_rho, 5, 1)

        grid_geom.addWidget(QLabel("Liquid Fill Fraction:"), 6, 0)
        self.spn_fill = QDoubleSpinBox()
        self.spn_fill.setRange(0.10, 0.98)
        self.spn_fill.setSingleStep(0.05)
        self.spn_fill.setValue(self.params.liquid_fill_ratio)
        self.spn_fill.valueChanged.connect(self._on_param_changed)
        grid_geom.addWidget(self.spn_fill, 6, 1)

        l_sphere.addWidget(gb_geom)
        l_sphere.addStretch()
        self.tabs.addTab(tab_sphere, "Shell & Process")

        # TAB 2: Column Legs & Bracing
        tab_legs = QWidget()
        l_legs = QVBoxLayout(tab_legs)

        gb_legs = QGroupBox("Equatorial Tubular Column Legs")
        grid_legs = QGridLayout(gb_legs)

        grid_legs.addWidget(QLabel("Number of Legs:"), 0, 0)
        self.spn_num_legs = QSpinBox()
        self.spn_num_legs.setRange(4, 24)
        self.spn_num_legs.setValue(self.params.num_support_legs)
        self.spn_num_legs.valueChanged.connect(self._on_param_changed)
        grid_legs.addWidget(self.spn_num_legs, 0, 1)

        grid_legs.addWidget(QLabel("Leg Pipe OD (mm):"), 1, 0)
        self.spn_leg_d = QDoubleSpinBox()
        self.spn_leg_d.setRange(300.0, 1500.0)
        self.spn_leg_d.setSingleStep(50.0)
        self.spn_leg_d.setValue(self.params.leg_diameter_mm)
        self.spn_leg_d.valueChanged.connect(self._on_param_changed)
        grid_legs.addWidget(self.spn_leg_d, 1, 1)

        grid_legs.addWidget(QLabel("Leg Wall Thickness (mm):"), 2, 0)
        self.spn_leg_t = QDoubleSpinBox()
        self.spn_leg_t.setRange(8.0, 60.0)
        self.spn_leg_t.setValue(self.params.leg_thickness_mm)
        self.spn_leg_t.valueChanged.connect(self._on_param_changed)
        grid_legs.addWidget(self.spn_leg_t, 2, 1)

        grid_legs.addWidget(QLabel("Leg Height to Center (mm):"), 3, 0)
        self.spn_leg_h = QDoubleSpinBox()
        self.spn_leg_h.setRange(3000.0, 25000.0)
        self.spn_leg_h.setSingleStep(500.0)
        self.spn_leg_h.setValue(self.params.leg_height_mm)
        self.spn_leg_h.valueChanged.connect(self._on_param_changed)
        grid_legs.addWidget(self.spn_leg_h, 3, 1)

        grid_legs.addWidget(QLabel("Seismic Tie Diameter (mm):"), 4, 0)
        self.spn_tie_d = QDoubleSpinBox()
        self.spn_tie_d.setRange(20.0, 100.0)
        self.spn_tie_d.setValue(self.params.seismic_cross_tie_diameter_mm)
        self.spn_tie_d.valueChanged.connect(self._on_param_changed)
        grid_legs.addWidget(self.spn_tie_d, 4, 1)

        grid_legs.addWidget(QLabel("Wrapper Pad Thickness (mm):"), 5, 0)
        self.spn_pad_t = QDoubleSpinBox()
        self.spn_pad_t.setRange(10.0, 80.0)
        self.spn_pad_t.setValue(self.params.reinforcement_pad_thickness_mm)
        self.spn_pad_t.valueChanged.connect(self._on_param_changed)
        grid_legs.addWidget(self.spn_pad_t, 5, 1)

        grid_legs.addWidget(QLabel("Anchor Bolts Per Leg:"), 6, 0)
        self.spn_bolts = QSpinBox()
        self.spn_bolts.setRange(2, 16)
        self.spn_bolts.setValue(self.params.num_anchor_bolts_per_leg)
        self.spn_bolts.valueChanged.connect(self._on_param_changed)
        grid_legs.addWidget(self.spn_bolts, 6, 1)

        l_legs.addWidget(gb_legs)
        l_legs.addStretch()
        self.tabs.addTab(tab_legs, "Columns & Bracing")

        # TAB 3: Design Audit Report
        tab_audit = QWidget()
        l_audit = QVBoxLayout(tab_audit)
        self.lbl_audit_text = QLabel("Calculating...")
        self.lbl_audit_text.setStyleSheet("font-family: 'Consolas'; font-size: 11px; color: #cbd5e1; background: #0f172a; padding: 10px; border-radius: 4px;")
        self.lbl_audit_text.setWordWrap(True)
        l_audit.addWidget(self.lbl_audit_text)
        l_audit.addStretch()
        self.tabs.addTab(tab_audit, "Design Audit")

        content_layout.addWidget(self.tabs, stretch=4)

        # Right Preview Canvas
        self.preview_widget = HortonSpherePreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=6)

        main_layout.addLayout(content_layout)

        # Bottom Action Bar
        btn_bar = QHBoxLayout()
        btn_bar.addStretch()

        self.btn_apply = QPushButton("Apply (Modify)")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self._on_ok)
        btn_bar.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setObjectName("cancelBtn")
        self.btn_cancel.clicked.connect(self.reject)
        btn_bar.addWidget(self.btn_cancel)

        main_layout.addLayout(btn_bar)

    def _sync_params_from_ui(self):
        self.params.sphere_diameter_mm = self.spn_diam.value()
        self.params.shell_thickness_mm = self.spn_thick.value()
        self.params.design_pressure_mpa = self.spn_pres.value()
        self.params.corrosion_allowance_mm = self.spn_ca.value()
        self.params.material_grade = self.cmb_mat.currentText()
        self.params.operating_liquid_density_kg_m3 = self.spn_rho.value()
        self.params.liquid_fill_ratio = self.spn_fill.value()

        self.params.num_support_legs = self.spn_num_legs.value()
        self.params.leg_diameter_mm = self.spn_leg_d.value()
        self.params.leg_thickness_mm = self.spn_leg_t.value()
        self.params.leg_height_mm = self.spn_leg_h.value()
        self.params.seismic_cross_tie_diameter_mm = self.spn_tie_d.value()
        self.params.reinforcement_pad_thickness_mm = self.spn_pad_t.value()
        self.params.num_anchor_bolts_per_leg = self.spn_bolts.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = HortonSphereEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        # Update text audit
        r = self.report
        p = self.params
        audit_text = (
            f"=== ASME BPVC SECTION VIII DIV 1 / MACRO S97 AUDIT ===\n\n"
            f"* Sphere Diameter: {p.sphere_diameter_mm/1000:.1f} m | Volume: {r.total_sphere_volume_m3:.1f} m\u00b3\n"
            f"* Operating Liquid Mass: {r.liquid_mass_tonnes:.1f} t ({p.liquid_fill_ratio*100:.0f}% fill)\n"
            f"* Total Gravity Weight: {r.total_operating_weight_kn:.0f} kN\n\n"
            f"SHELL THICKNESS VERIFICATION:\n"
            f"* Required Min Thickness t_req: {r.asme_min_required_thickness_mm:.2f} mm\n"
            f"* Actual Nominal Thickness: {p.shell_thickness_mm:.2f} mm (Corroded: {r.actual_corroded_thickness_mm:.2f} mm)\n"
            f"* Shell Thickness Utilization: {r.shell_thickness_utilization:.3f} [{ 'PASS' if r.shell_thickness_utilization <= 1.0 else 'FAIL' }]\n"
            f"* Membrane Hoop Stress: {r.membrane_hoop_stress_mpa:.1f} MPa (Allowable: {r.allowable_stress_mpa:.1f} MPa)\n\n"
            f"COLUMN LEGS ({p.num_support_legs}x PIPES \u00d8{p.leg_diameter_mm:.0f}x{p.leg_thickness_mm:.0f} mm):\n"
            f"* Max Axial Compression: {r.max_leg_compression_kn:.1f} kN\n"
            f"* Euler Buckling Capacity: {r.leg_euler_buckling_capacity_kn:.1f} kN\n"
            f"* Column Utilization: {r.leg_axial_utilization:.3f} [{ 'PASS' if r.leg_axial_utilization <= 1.0 else 'FAIL' }]\n\n"
            f"SEISMIC CROSS-TIES & ANCHORAGE:\n"
            f"* Tie Rod Max Tension: {r.tie_rod_tension_kn:.1f} kN (Capacity: {r.tie_rod_capacity_kn:.1f} kN, util {r.tie_rod_utilization:.3f})\n"
            f"* Anchor Bolt Uplift: {r.net_uplift_per_leg_kn:.1f} kN (Capacity: {r.anchor_bolt_tension_kn:.1f} kN, util {r.anchor_bolt_utilization:.3f})\n\n"
            f"OVERALL STATUS: {r.adequacy}"
        )
        self.lbl_audit_text.setText(audit_text)

    def _on_param_changed(self):
        self._recalculate()

    def _on_apply(self):
        self._recalculate()
        self.sphere_applied.emit({
            "diameter": self.params.sphere_diameter_mm,
            "shell_thickness": self.params.shell_thickness_mm,
            "design_pressure": self.params.design_pressure_mpa,
            "num_legs": self.params.num_support_legs,
            "leg_height": self.params.leg_height_mm,
            "adequacy": self.report.adequacy if self.report else "UNKNOWN"
        })

    def _on_ok(self):
        self._on_apply()
        self.accept()
