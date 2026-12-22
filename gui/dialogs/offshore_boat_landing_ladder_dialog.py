"""
gui/dialogs/offshore_boat_landing_ladder_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Offshore Wind Monopile Boat Landing
Fender Ladder & Shock Absorber System (Tekla Macro S45).
Keyboard Shortcut: Ctrl+Alt+Shift+B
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

from core.offshore_boat_landing_ladder_engine import (
    OffshoreBoatLandingLadderParameters, OffshoreBoatLandingLadderReport,
    OffshoreBoatLandingLadderEngine, BoatLandingArrangement
)


class OffshoreBoatLandingLadderPreviewWidget(QWidget):
    """2D Live CAD preview canvas for Boat Landing & Ladder (Component S45)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreBoatLandingLadderParameters()
        self.engine = OffshoreBoatLandingLadderEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: OffshoreBoatLandingLadderParameters, report: OffshoreBoatLandingLadderReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Offshore Wind Background
        painter.fillRect(0, 0, w, h, QColor("#040f20"))

        # Technical Grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        p = self.params
        r = self.report

        scale = min(w * 0.70 / max(100.0, p.clamp_standoff_distance_mm * 2.8), h * 0.70 / max(100.0, p.fender_tube_height_mm * 0.6))
        cx = w * 0.28
        cy = h * 0.50

        # 1. Monopile Wall Curved Shell Arc (Left Boundary)
        painter.setPen(QPen(QColor("#1e3a8a"), 5))
        painter.drawLine(int(cx), int(15), int(cx), int(h - 25))
        painter.setPen(QColor("#64748b"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(int(cx - 85), int(h * 0.50), f"MONOPILE\n\u00d8{p.monopile_od_mm/1000:.1f}m")

        # 2. Clamping Saddles on Monopile Wall
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#0369a1", 120)))
        num_arms = max(2, p.support_arm_count)
        fender_h_px = p.fender_tube_height_mm * scale
        standoff_px = p.clamp_standoff_distance_mm * scale

        arm_ys = []
        for i in range(num_arms):
            frac = i / (num_arms - 1)
            ay = (cy - fender_h_px * 0.45) + (fender_h_px * 0.90) * frac
            arm_ys.append(ay)
            # Saddle plate
            painter.drawRect(QRectF(cx, ay - 14, 20, 28))

        # 3. Articulated Shock Absorber Support Arms & Elastomeric Dampers
        fender_x = cx + standoff_px
        for ay in arm_ys:
            # Arm tube
            painter.setPen(QPen(QColor("#0284c7"), 3))
            painter.drawLine(int(cx + 20), int(ay), int(fender_x - 30), int(ay))
            # Elastomer damper spring unit
            painter.setPen(QPen(QColor("#10b981"), 2))
            painter.setBrush(QBrush(QColor("#10b981", 180)))
            painter.drawRect(QRectF(fender_x - 30, ay - 8, 30, 16))

        # 4. Vertical Fender Contact Tube Profile
        tube_w_px = max(10.0, p.fender_tube_od_mm * scale)
        painter.setPen(QPen(QColor("#eab308"), 3))
        painter.setBrush(QBrush(QColor("#eab308", 160)))
        painter.drawRect(QRectF(fender_x, cy - fender_h_px * 0.50, tube_w_px, fender_h_px))

        # UHMW-PE Rubbing Wear Strips
        painter.setPen(QPen(QColor("#1e293b"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawRect(QRectF(fender_x + tube_w_px, cy - fender_h_px * 0.45, 8, fender_h_px * 0.90))

        # 5. Central Safety Access Ladder
        ladder_x = fender_x - 45
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.drawLine(int(ladder_x), int(cy - fender_h_px * 0.45), int(ladder_x), int(cy + fender_h_px * 0.45))
        painter.drawLine(int(ladder_x + 14), int(cy - fender_h_px * 0.45), int(ladder_x + 14), int(cy + fender_h_px * 0.45))
        # Rungs
        for y_r in range(int(cy - fender_h_px * 0.45), int(cy + fender_h_px * 0.45), 18):
            painter.drawLine(int(ladder_x), y_r, int(ladder_x + 14), y_r)

        # Fall-Arrest Rail
        painter.setPen(QPen(QColor("#e2e8f0"), 1.5))
        painter.drawLine(int(ladder_x + 7), int(cy - fender_h_px * 0.45), int(ladder_x + 7), int(cy + fender_h_px * 0.45))

        # 6. Intermediate Rest Platform
        plat_y = cy - fender_h_px * 0.10
        painter.setPen(QPen(QColor("#a855f7"), 2))
        painter.setBrush(QBrush(QColor("#a855f7", 120)))
        painter.drawRect(QRectF(cx + 40, plat_y, standoff_px - 85, 12))
        # Handrail
        painter.drawLine(int(cx + 40), int(plat_y - 25), int(fender_x - 45), int(plat_y - 25))
        painter.drawLine(int(cx + 40), int(plat_y), int(cx + 40), int(plat_y - 25))

        # Title & Annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(15, 25, f"ELEVATION: Monopile Boat Landing H={p.fender_tube_height_mm/1000:.1f}m (Impact: {p.ctv_berthing_impact_force_kn:.0f}kN, Standoff: {p.clamp_standoff_distance_mm:.0f}mm)")

        # Status Overlay / Legend at Bottom
        painter.setFont(QFont("Segoe UI", 8))
        color_status = QColor("#10b981") if r.status == "PASS" else QColor("#ef4444")
        painter.setPen(color_status)
        painter.drawText(15, h - 12, f"Status: {r.status} (Util: {r.overall_utilization*100:.1f}%) | Governing: {r.governing_mode}")

        painter.setPen(QColor("#64748b"))
        painter.drawText(w - 230, h - 12, "Tekla S45 | Boat Landing Ladder")


class OffshoreBoatLandingLadderDialog(QDialog):
    """
    Tekla Structures 2022 Parity Interactive Dialog for Offshore Wind Monopile Boat Landing
    Fender Ladder & Shock Absorber System (Tekla Macro S45).
    """

    applied = Signal(object)
    create_elements_requested = Signal(object)
    boat_landing_applied = Signal(object)
    ladder_applied = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreBoatLandingLadderParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Monopile Boat Landing Fender Ladder (Tekla S45) - Parity")
        self.resize(780, 650)

        self.params = params or OffshoreBoatLandingLadderParameters()
        self.engine = OffshoreBoatLandingLadderEngine(self.params)
        self.report = self.engine.calculate()

        self._updating = True
        self._setup_ui()
        self._populate_fields()
        self._updating = False
        self._recalculate()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)

        # 1. 2D Live CAD Preview Widget
        self.preview_widget = OffshoreBoatLandingLadderPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # 2. Tabbed Configuration
        self.tabs = QTabWidget(self)

        # Tab 1: Fender Tubes & Standoff
        tab_fender = QWidget()
        lay_fender = QFormLayout(tab_fender)

        self.cb_arrangement = QComboBox()
        self.cb_arrangement.addItem("Twin Vertical Fender Ladder", BoatLandingArrangement.TWIN_VERTICAL_FENDER_LADDER)
        self.cb_arrangement.addItem("Articulated Heavy Bumper", BoatLandingArrangement.ARTICULATED_HEAVY_BUMPER)
        self.cb_arrangement.addItem("Integrated Step-Over Cage", BoatLandingArrangement.INTEGRATED_STEP_OVER_CAGE)
        self.cb_arrangement.currentIndexChanged.connect(self._on_input_changed)
        lay_fender.addRow("Boat Landing Configuration:", self.cb_arrangement)

        self.sb_monopile_od = QDoubleSpinBox()
        self.sb_monopile_od.setRange(4000.0, 15000.0)
        self.sb_monopile_od.setSingleStep(500.0)
        self.sb_monopile_od.setSuffix(" mm")
        self.sb_monopile_od.valueChanged.connect(self._on_input_changed)
        lay_fender.addRow("Monopile Outer Diameter:", self.sb_monopile_od)

        self.sb_standoff = QDoubleSpinBox()
        self.sb_standoff.setRange(800.0, 3000.0)
        self.sb_standoff.setSingleStep(100.0)
        self.sb_standoff.setSuffix(" mm")
        self.sb_standoff.valueChanged.connect(self._on_input_changed)
        lay_fender.addRow("Clear Standoff Distance:", self.sb_standoff)

        self.sb_fender_od = QDoubleSpinBox()
        self.sb_fender_od.setRange(250.0, 800.0)
        self.sb_fender_od.setSingleStep(25.0)
        self.sb_fender_od.setSuffix(" mm")
        self.sb_fender_od.valueChanged.connect(self._on_input_changed)
        lay_fender.addRow("Fender Tube Outer Diameter:", self.sb_fender_od)

        self.sb_fender_wt = QDoubleSpinBox()
        self.sb_fender_wt.setRange(12.0, 50.0)
        self.sb_fender_wt.setSingleStep(2.0)
        self.sb_fender_wt.setSuffix(" mm")
        self.sb_fender_wt.valueChanged.connect(self._on_input_changed)
        lay_fender.addRow("Fender Tube Wall Thickness:", self.sb_fender_wt)

        self.sb_fender_h = QDoubleSpinBox()
        self.sb_fender_h.setRange(6000.0, 20000.0)
        self.sb_fender_h.setSingleStep(500.0)
        self.sb_fender_h.setSuffix(" mm")
        self.sb_fender_h.valueChanged.connect(self._on_input_changed)
        lay_fender.addRow("Total Fender Height:", self.sb_fender_h)

        self.sb_spacing = QDoubleSpinBox()
        self.sb_spacing.setRange(800.0, 2000.0)
        self.sb_spacing.setSingleStep(50.0)
        self.sb_spacing.setSuffix(" mm")
        self.sb_spacing.valueChanged.connect(self._on_input_changed)
        lay_fender.addRow("Twin Fender Tube Spacing:", self.sb_spacing)

        self.tabs.addTab(tab_fender, "Fender Tubes & Standoff")

        # Tab 2: Vessel Berthing & Shock Arms
        tab_shock = QWidget()
        lay_shock = QFormLayout(tab_shock)

        self.sb_impact = QDoubleSpinBox()
        self.sb_impact.setRange(300.0, 3500.0)
        self.sb_impact.setSingleStep(100.0)
        self.sb_impact.setSuffix(" kN")
        self.sb_impact.valueChanged.connect(self._on_input_changed)
        lay_shock.addRow("CTV Berthing Impact Force:", self.sb_impact)

        self.sb_displacement = QDoubleSpinBox()
        self.sb_displacement.setRange(50.0, 500.0)
        self.sb_displacement.setSingleStep(25.0)
        self.sb_displacement.setSuffix(" t")
        self.sb_displacement.valueChanged.connect(self._on_input_changed)
        lay_shock.addRow("CTV Vessel Full Displacement:", self.sb_displacement)

        self.sb_velocity = QDoubleSpinBox()
        self.sb_velocity.setRange(0.1, 1.5)
        self.sb_velocity.setSingleStep(0.05)
        self.sb_velocity.setSuffix(" m/s")
        self.sb_velocity.valueChanged.connect(self._on_input_changed)
        lay_shock.addRow("Normal Impact Velocity:", self.sb_velocity)

        self.sb_arm_count = QSpinBox()
        self.sb_arm_count.setRange(2, 8)
        self.sb_arm_count.valueChanged.connect(self._on_input_changed)
        lay_shock.addRow("Shock Absorber Arm Levels:", self.sb_arm_count)

        self.sb_arm_od = QDoubleSpinBox()
        self.sb_arm_od.setRange(150.0, 500.0)
        self.sb_arm_od.setSingleStep(20.0)
        self.sb_arm_od.setSuffix(" mm")
        self.sb_arm_od.valueChanged.connect(self._on_input_changed)
        lay_shock.addRow("Support Arm Tube OD:", self.sb_arm_od)

        self.sb_damper_stroke = QDoubleSpinBox()
        self.sb_damper_stroke.setRange(30.0, 200.0)
        self.sb_damper_stroke.setSingleStep(10.0)
        self.sb_damper_stroke.setSuffix(" mm")
        self.sb_damper_stroke.valueChanged.connect(self._on_input_changed)
        lay_shock.addRow("Elastomer Damper Stroke:", self.sb_damper_stroke)

        self.tabs.addTab(tab_shock, "Berthing & Shock Arms")

        # Tab 3: Access Ladder & Rest Platform
        tab_access = QWidget()
        lay_access = QFormLayout(tab_access)

        self.sb_ladder_w = QDoubleSpinBox()
        self.sb_ladder_w.setRange(400.0, 800.0)
        self.sb_ladder_w.setSingleStep(50.0)
        self.sb_ladder_w.setSuffix(" mm")
        self.sb_ladder_w.valueChanged.connect(self._on_input_changed)
        lay_access.addRow("Access Ladder Width:", self.sb_ladder_w)

        self.sb_plat_l = QDoubleSpinBox()
        self.sb_plat_l.setRange(800.0, 2500.0)
        self.sb_plat_l.setSingleStep(100.0)
        self.sb_plat_l.setSuffix(" mm")
        self.sb_plat_l.valueChanged.connect(self._on_input_changed)
        lay_access.addRow("Rest Platform Length:", self.sb_plat_l)

        self.sb_bolt_count = QSpinBox()
        self.sb_bolt_count.setRange(8, 32)
        self.sb_bolt_count.setSingleStep(4)
        self.sb_bolt_count.valueChanged.connect(self._on_input_changed)
        lay_access.addRow("Monopile Clamp Studs Count:", self.sb_bolt_count)

        self.sb_bolt_dia = QDoubleSpinBox()
        self.sb_bolt_dia.setRange(24.0, 64.0)
        self.sb_bolt_dia.setSingleStep(6.0)
        self.sb_bolt_dia.setSuffix(" mm")
        self.sb_bolt_dia.valueChanged.connect(self._on_input_changed)
        lay_access.addRow("Clamp Stud Bolt Diameter:", self.sb_bolt_dia)

        self.sb_anode_count = QSpinBox()
        self.sb_anode_count.setRange(4, 24)
        self.sb_anode_count.setSingleStep(2)
        self.sb_anode_count.valueChanged.connect(self._on_input_changed)
        lay_access.addRow("Sacrificial Zinc Anodes Count:", self.sb_anode_count)

        self.tabs.addTab(tab_access, "Access Ladder & Clamp")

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
        self.sb_monopile_od.setValue(p.monopile_od_mm)
        self.sb_standoff.setValue(p.clamp_standoff_distance_mm)
        self.sb_fender_od.setValue(p.fender_tube_od_mm)
        self.sb_fender_wt.setValue(p.fender_tube_wt_mm)
        self.sb_fender_h.setValue(p.fender_tube_height_mm)
        self.sb_spacing.setValue(p.fender_spacing_mm)

        self.sb_impact.setValue(p.ctv_berthing_impact_force_kn)
        self.sb_displacement.setValue(p.ctv_displacement_tonnes)
        self.sb_velocity.setValue(p.ctv_approach_velocity_mps)
        self.sb_arm_count.setValue(p.support_arm_count)
        self.sb_arm_od.setValue(p.support_arm_od_mm)
        self.sb_damper_stroke.setValue(p.elastomer_damper_deflection_mm)

        self.sb_ladder_w.setValue(p.ladder_width_mm)
        self.sb_plat_l.setValue(p.rest_platform_length_mm)
        self.sb_bolt_count.setValue(p.clamp_bolt_count)
        self.sb_bolt_dia.setValue(p.clamp_bolt_dia_mm)
        self.sb_anode_count.setValue(p.anode_count)

    def _on_input_changed(self):
        if getattr(self, "_updating", False):
            return
        p = self.params
        p.arrangement = self.cb_arrangement.currentData()
        p.monopile_od_mm = self.sb_monopile_od.value()
        p.clamp_standoff_distance_mm = self.sb_standoff.value()
        p.fender_tube_od_mm = self.sb_fender_od.value()
        p.fender_tube_wt_mm = self.sb_fender_wt.value()
        p.fender_tube_height_mm = self.sb_fender_h.value()
        p.fender_spacing_mm = self.sb_spacing.value()

        p.ctv_berthing_impact_force_kn = self.sb_impact.value()
        p.ctv_displacement_tonnes = self.sb_displacement.value()
        p.ctv_approach_velocity_mps = self.sb_velocity.value()
        p.support_arm_count = self.sb_arm_count.value()
        p.support_arm_od_mm = self.sb_arm_od.value()
        p.elastomer_damper_deflection_mm = self.sb_damper_stroke.value()

        p.ladder_width_mm = self.sb_ladder_w.value()
        p.rest_platform_length_mm = self.sb_plat_l.value()
        p.clamp_bolt_count = self.sb_bolt_count.value()
        p.clamp_bolt_dia_mm = self.sb_bolt_dia.value()
        p.anode_count = self.sb_anode_count.value()

        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreBoatLandingLadderEngine(self.params)
        self.report = self.engine.calculate()
        self.preview_widget.set_data(self.params, self.report)

        r = self.report
        status_txt = (
            f"Status: {r.status} (Max Utilization: {r.overall_utilization*100:.1f}% -- Governing: {r.governing_mode})\n"
            f"Berthing Kinetic Energy: {r.berthing_kinetic_energy_kj:.1f} kJ | Absorbed Energy: {r.absorbed_energy_kj:.1f} kJ\n"
            f"Fender Tube Bending: {r.fender_tube_bending_stress_mpa:.1f} MPa (Limit: {r.allowable_fender_stress_mpa:.1f} MPa)\n"
            f"Shock Arm Compression: {r.shock_arm_stress_mpa:.1f} MPa | "
            f"Clamp Bolt Tension: {r.clamp_bolt_tensile_stress_mpa:.1f} MPa\n"
            f"UHMW-PE Rubbing Surface: {r.uhmwpe_contact_pressure_mpa:.1f} MPa"
        )
        self.lbl_status.setText(status_txt)
        bg = "#064e3b" if r.status == "PASS" else "#7f1d1d"
        fg = "#6ee7b7" if r.status == "PASS" else "#fca5a5"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: {fg}; font-weight: bold; padding: 6px; border-radius: 4px;")

    def _on_apply_clicked(self):
        self._recalculate()
        self.applied.emit(self.report)
        self.boat_landing_applied.emit(self.report)
        self.ladder_applied.emit(self.report)

    def _on_create_clicked(self):
        self._recalculate()
        self.create_elements_requested.emit(self.report)

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
