"""
gui/dialogs/cryogenic_lng_tank_dialog.py

Interactive Tekla-Themed Dialog for Cryogenic LNG Full-Containment Storage Tanks
(Tekla Structures Component 1097 / API 620 Appendix Q & R / EN 14620 / NFPA 59A Parity).
Features live 2D CAD cross-section canvas, inner 9% Ni shell sizing, annular perlite buffer,
cellular glass base blocks, suspended ceiling deck, and seismic sloshing freeboard verification.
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

from core.cryogenic_lng_tank_engine import (
    CryogenicLngTankParameters, CryogenicLngTankDesignReport, CryogenicLngTankEngine,
    ContainmentType
)


class CryogenicLngTankPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Cryogenic LNG Tank cross-section, dual shells, and suspended deck."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = CryogenicLngTankParameters()
        self.report: Optional[CryogenicLngTankDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: CryogenicLngTankParameters, report: CryogenicLngTankDesignReport):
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
        painter.drawText(25, int(ground_y) + 15, "FOUNDATION RAFT \u00b10.000m")

        # Dimensions & Scaling
        D_out_mm = self.params.outer_tank_diameter_mm
        H_out_mm = self.params.outer_tank_height_mm
        f_roof_mm = self.params.outer_roof_rise_mm
        total_h_mm = H_out_mm + f_roof_mm + 4000.0

        scale = (h - 90.0) / max(1000.0, total_h_mm)
        scale = min(scale, (w - 80.0) / max(1000.0, D_out_mm * 1.15))

        r_out_px = (D_out_mm / 2.0) * scale
        h_out_px = H_out_mm * scale
        r_in_px = (self.params.inner_tank_diameter_mm / 2.0) * scale
        h_in_px = self.params.inner_tank_height_mm * scale
        f_roof_px = f_roof_mm * scale

        # 1. Cellular Glass (Foamglas) Load-Bearing Base Ring
        t_fg_px = max(4.0, (self.params.bottom_foamglas_thickness_mm * scale))
        fg_w_px = r_in_px * 2.0 + 10.0
        painter.setPen(QPen(QColor("#334155"), 1))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(cx - fg_w_px / 2.0, ground_y - t_fg_px, fg_w_px, t_fg_px))

        # 2. Outer Prestressed Concrete Containment Wall
        wall_t_px = max(4.0, self.params.outer_wall_thickness_mm * scale)
        y_out_top = ground_y - h_out_px
        painter.setPen(QPen(QColor("#475569"), 1.5))
        painter.setBrush(QBrush(QColor(100, 116, 139, 120)))
        # Left wall
        painter.drawRect(QRectF(cx - r_out_px, y_out_top, wall_t_px, h_out_px))
        # Right wall
        painter.drawRect(QRectF(cx + r_out_px - wall_t_px, y_out_top, wall_t_px, h_out_px))

        # Outer Domed Roof Arc
        roof_path = QPainterPath()
        roof_path.moveTo(cx - r_out_px, y_out_top)
        roof_path.quadTo(cx, y_out_top - f_roof_px * 1.8, cx + r_out_px, y_out_top)
        painter.setPen(QPen(QColor("#64748b"), 2.5))
        painter.drawPath(roof_path)

        # 3. Annular Perlite Insulation Space Shading
        y_in_bot = ground_y - t_fg_px
        y_in_top = y_in_bot - h_in_px
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(241, 245, 249, 35)))
        # Left annular buffer
        painter.drawRect(QRectF(cx - r_out_px + wall_t_px, y_in_top, (r_out_px - wall_t_px) - r_in_px, h_in_px))
        # Right annular buffer
        painter.drawRect(QRectF(cx + r_in_px, y_in_top, (r_out_px - wall_t_px) - r_in_px, h_in_px))

        # 4. Inner 9% Ni Steel Primary Cryogenic Tank Shell
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        painter.drawRect(QRectF(cx - r_in_px, y_in_top, r_in_px * 2.0, h_in_px))

        # Liquid LNG Fill Level Shading (-162\u00b0C)
        H_liq_mm = self.params.design_liquid_level_mm
        h_liq_px = H_liq_mm * scale
        y_liq_top = y_in_bot - h_liq_px
        painter.fillRect(QRectF(cx - r_in_px, y_liq_top, r_in_px * 2.0, h_liq_px), QColor(56, 189, 248, 90))

        # Liquid Surface Line with cold wave symbol
        painter.setPen(QPen(QColor("#7dd3fc"), 1.5, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx - r_in_px), int(y_liq_top), int(cx + r_in_px), int(y_liq_top))
        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#7dd3fc"))
        painter.drawText(int(cx - 60), int(y_liq_top - 4), f"LNG LIQUID LEVEL (-162\u00b0C)")

        # 5. Suspended Insulated Aluminum Deck
        y_deck = y_in_top + 10.0
        r_deck_px = (self.params.suspended_deck_diameter_mm / 2.0) * scale
        painter.setPen(QPen(QColor("#e2e8f0"), 2))
        painter.drawLine(int(cx - r_deck_px), int(y_deck), int(cx + r_deck_px), int(y_deck))

        # 6. Stainless Steel Suspension Ceiling Hangers
        painter.setPen(QPen(QColor("#cbd5e1"), 1, Qt.PenStyle.DashLine))
        N_hangers_draw = 10
        for i in range(N_hangers_draw):
            frac = (i + 0.5) / N_hangers_draw
            x_h = (cx - r_deck_px) + frac * (2.0 * r_deck_px)
            # Quadratic roof elevation at x_h:
            r_rel = abs(x_h - cx) / r_out_px
            y_roof_h = y_out_top - f_roof_px * 1.8 * (1.0 - r_rel**2)
            painter.drawLine(int(x_h), int(y_deck), int(x_h), int(y_roof_h))

        # 7. Roof Process Manifolds (BOG & Relief Valves)
        painter.setPen(QPen(QColor("#f59e0b"), 1.5))
        painter.setBrush(QBrush(QColor("#d97706")))
        # BOG Nozzle
        painter.drawRect(QRectF(cx + r_out_px * 0.35 - 5, y_out_top - f_roof_px * 1.2 - 15, 10, 15))
        # Relief Valve
        painter.setPen(QPen(QColor("#ef4444"), 1.5))
        painter.setBrush(QBrush(QColor("#dc2626")))
        painter.drawRect(QRectF(cx - r_out_px * 0.35 - 5, y_out_top - f_roof_px * 1.2 - 20, 10, 20))

        # 8. Annotations & Dimension Markers
        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(cx - r_out_px), int(ground_y + 15), f"Outer \u00d8 {D_out_mm/1000:.0f}m")
        painter.drawText(int(cx + r_out_px - 70), int(ground_y + 15), f"Inner \u00d8 {self.params.inner_tank_diameter_mm/1000:.0f}m")
        painter.drawText(int(cx + r_out_px + 8), int((y_out_top + ground_y) / 2), f"H_out={H_out_mm/1000:.0f}m")

        # 9. Status Watermark Badges
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, "CRYOGENIC LNG TANK 1097 | API 620 APP Q / EN 14620")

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
            painter.drawText(15, 40, f"Cap: {self.report.net_storage_capacity_m3:.0f} m\u00b3 ({self.report.total_lng_mass_tonnes:.0f} t LNG @ -162\u00b0C)")
            painter.drawText(15, 54, f"9% Ni Shell req: {self.report.required_bottom_shell_thickness_mm:.1f} mm (actual {self.params.inner_bottom_course_thickness_mm:.1f} mm, util {self.report.shell_thickness_utilization:.2f})")
            painter.drawText(15, 68, f"Thermal Contraction: {self.report.thermal_radial_contraction_mm:.1f} mm | Hangers ({self.params.num_suspension_hanger_rods}): util {self.report.hanger_rod_utilization:.2f}")


class CryogenicLngTankDialog(QDialog):
    """
    Tekla Structures 2022 Dark Theme CAD Dialog for Cryogenic LNG Storage Tanks (Component 1097).
    """
    tank_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[CryogenicLngTankParameters] = None):
        super().__init__(parent)
        self.params = params or CryogenicLngTankParameters()
        self.report: Optional[CryogenicLngTankDesignReport] = None

        self.setWindowTitle("Cryogenic LNG Full-Containment Tank (1097)")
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

        content_layout = QHBoxLayout()
        content_layout.setSpacing(12)

        self.tabs = QTabWidget()

        # TAB 1: Dual Containment Shells
        tab_shells = QWidget()
        l_shells = QVBoxLayout(tab_shells)

        gb_inner = QGroupBox("Inner 9% Ni Cryogenic Tank (API 620 App Q)")
        grid_inner = QGridLayout(gb_inner)

        grid_inner.addWidget(QLabel("Inner Tank Diameter (mm):"), 0, 0)
        self.spn_in_d = QDoubleSpinBox()
        self.spn_in_d.setRange(20000.0, 120000.0)
        self.spn_in_d.setSingleStep(1000.0)
        self.spn_in_d.setValue(self.params.inner_tank_diameter_mm)
        self.spn_in_d.valueChanged.connect(self._on_param_changed)
        grid_inner.addWidget(self.spn_in_d, 0, 1)

        grid_inner.addWidget(QLabel("Inner Tank Height (mm):"), 1, 0)
        self.spn_in_h = QDoubleSpinBox()
        self.spn_in_h.setRange(10000.0, 60000.0)
        self.spn_in_h.setSingleStep(1000.0)
        self.spn_in_h.setValue(self.params.inner_tank_height_mm)
        self.spn_in_h.valueChanged.connect(self._on_param_changed)
        grid_inner.addWidget(self.spn_in_h, 1, 1)

        grid_inner.addWidget(QLabel("Max Liquid Level (mm):"), 2, 0)
        self.spn_liq_h = QDoubleSpinBox()
        self.spn_liq_h.setRange(8000.0, 58000.0)
        self.spn_liq_h.setSingleStep(1000.0)
        self.spn_liq_h.setValue(self.params.design_liquid_level_mm)
        self.spn_liq_h.valueChanged.connect(self._on_param_changed)
        grid_inner.addWidget(self.spn_liq_h, 2, 1)

        grid_inner.addWidget(QLabel("Bottom Course Plate (mm):"), 3, 0)
        self.spn_in_t = QDoubleSpinBox()
        self.spn_in_t.setRange(10.0, 80.0)
        self.spn_in_t.setValue(self.params.inner_bottom_course_thickness_mm)
        self.spn_in_t.valueChanged.connect(self._on_param_changed)
        grid_inner.addWidget(self.spn_in_t, 3, 1)

        grid_inner.addWidget(QLabel("LNG Density (kg/m\u00b3):"), 4, 0)
        self.spn_lng_rho = QDoubleSpinBox()
        self.spn_lng_rho.setRange(400.0, 600.0)
        self.spn_lng_rho.setValue(self.params.lng_density_kg_m3)
        self.spn_lng_rho.valueChanged.connect(self._on_param_changed)
        grid_inner.addWidget(self.spn_lng_rho, 4, 1)

        l_shells.addWidget(gb_inner)

        gb_outer = QGroupBox("Outer Containment Wall & Domed Roof")
        grid_outer = QGridLayout(gb_outer)

        grid_outer.addWidget(QLabel("Outer Tank Diameter (mm):"), 0, 0)
        self.spn_out_d = QDoubleSpinBox()
        self.spn_out_d.setRange(22000.0, 130000.0)
        self.spn_out_d.setSingleStep(1000.0)
        self.spn_out_d.setValue(self.params.outer_tank_diameter_mm)
        self.spn_out_d.valueChanged.connect(self._on_param_changed)
        grid_outer.addWidget(self.spn_out_d, 0, 1)

        grid_outer.addWidget(QLabel("Outer Wall Height (mm):"), 1, 0)
        self.spn_out_h = QDoubleSpinBox()
        self.spn_out_h.setRange(12000.0, 65000.0)
        self.spn_out_h.setSingleStep(1000.0)
        self.spn_out_h.setValue(self.params.outer_tank_height_mm)
        self.spn_out_h.valueChanged.connect(self._on_param_changed)
        grid_outer.addWidget(self.spn_out_h, 1, 1)

        grid_outer.addWidget(QLabel("Roof Apex Rise (mm):"), 2, 0)
        self.spn_roof_rise = QDoubleSpinBox()
        self.spn_roof_rise.setRange(4000.0, 25000.0)
        self.spn_roof_rise.setValue(self.params.outer_roof_rise_mm)
        self.spn_roof_rise.valueChanged.connect(self._on_param_changed)
        grid_outer.addWidget(self.spn_roof_rise, 2, 1)

        l_shells.addWidget(gb_outer)
        l_shells.addStretch()
        self.tabs.addTab(tab_shells, "Containment Shells")

        # TAB 2: Insulation & Suspended Deck
        tab_insul = QWidget()
        l_insul = QVBoxLayout(tab_insul)

        gb_ins = QGroupBox("Cryogenic Thermal Insulation Systems")
        grid_ins = QGridLayout(gb_ins)

        grid_ins.addWidget(QLabel("Annular Perlite Space (mm):"), 0, 0)
        self.spn_perlite = QDoubleSpinBox()
        self.spn_perlite.setRange(1000.0, 4000.0)
        self.spn_perlite.setValue(self.params.annular_insulation_thickness_mm)
        self.spn_perlite.valueChanged.connect(self._on_param_changed)
        grid_ins.addWidget(self.spn_perlite, 0, 1)

        grid_ins.addWidget(QLabel("Bottom Foamglas Base (mm):"), 1, 0)
        self.spn_fg_t = QDoubleSpinBox()
        self.spn_fg_t.setRange(200.0, 1000.0)
        self.spn_fg_t.setValue(self.params.bottom_foamglas_thickness_mm)
        self.spn_fg_t.valueChanged.connect(self._on_param_changed)
        grid_ins.addWidget(self.spn_fg_t, 1, 1)

        l_insul.addWidget(gb_ins)

        gb_deck = QGroupBox("Suspended Ceiling Deck & Hanger Rods")
        grid_deck = QGridLayout(gb_deck)

        grid_deck.addWidget(QLabel("Ceiling Deck Diameter (mm):"), 0, 0)
        self.spn_deck_d = QDoubleSpinBox()
        self.spn_deck_d.setRange(18000.0, 115000.0)
        self.spn_deck_d.setValue(self.params.suspended_deck_diameter_mm)
        self.spn_deck_d.valueChanged.connect(self._on_param_changed)
        grid_deck.addWidget(self.spn_deck_d, 0, 1)

        grid_deck.addWidget(QLabel("Number of Hanger Rods:"), 1, 0)
        self.spn_num_hangers = QSpinBox()
        self.spn_num_hangers.setRange(24, 300)
        self.spn_num_hangers.setValue(self.params.num_suspension_hanger_rods)
        self.spn_num_hangers.valueChanged.connect(self._on_param_changed)
        grid_deck.addWidget(self.spn_num_hangers, 1, 1)

        grid_deck.addWidget(QLabel("Hanger Rod Diameter (mm):"), 2, 0)
        self.spn_hanger_d = QDoubleSpinBox()
        self.spn_hanger_d.setRange(12.0, 40.0)
        self.spn_hanger_d.setValue(self.params.hanger_rod_diameter_mm)
        self.spn_hanger_d.valueChanged.connect(self._on_param_changed)
        grid_deck.addWidget(self.spn_hanger_d, 2, 1)

        l_insul.addWidget(gb_deck)
        l_insul.addStretch()
        self.tabs.addTab(tab_insul, "Insulation & Deck")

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
        self.preview_widget = CryogenicLngTankPreviewWidget()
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
        self.params.inner_tank_diameter_mm = self.spn_in_d.value()
        self.params.inner_tank_height_mm = self.spn_in_h.value()
        self.params.design_liquid_level_mm = self.spn_liq_h.value()
        self.params.inner_bottom_course_thickness_mm = self.spn_in_t.value()
        self.params.lng_density_kg_m3 = self.spn_lng_rho.value()

        self.params.outer_tank_diameter_mm = self.spn_out_d.value()
        self.params.outer_tank_height_mm = self.spn_out_h.value()
        self.params.outer_roof_rise_mm = self.spn_roof_rise.value()

        self.params.annular_insulation_thickness_mm = self.spn_perlite.value()
        self.params.bottom_foamglas_thickness_mm = self.spn_fg_t.value()
        self.params.suspended_deck_diameter_mm = self.spn_deck_d.value()
        self.params.num_suspension_hanger_rods = self.spn_num_hangers.value()
        self.params.hanger_rod_diameter_mm = self.spn_hanger_d.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = CryogenicLngTankEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        r = self.report
        p = self.params
        audit_text = (
            f"=== API 620 APPENDIX Q & EN 14620 COMPLIANCE AUDIT ===\n\n"
            f"* Storage Capacity: {r.net_storage_capacity_m3:.0f} m\u00b3 | Payload: {r.total_lng_mass_tonnes:.0f} t LNG\n"
            f"* Total Bottom Pressure: {r.total_bottom_design_pressure_kpa:.1f} kPa (Hydrostatic: {r.hydrostatic_bottom_pressure_kpa:.1f} kPa)\n\n"
            f"INNER 9% Ni STEEL SHELL SIZING:\n"
            f"* Required Min Thickness: {r.required_bottom_shell_thickness_mm:.2f} mm\n"
            f"* Actual Plate Thickness: {p.inner_bottom_course_thickness_mm:.2f} mm (util {r.shell_thickness_utilization:.3f})\n"
            f"* Membrane Hoop Stress: {r.membrane_hoop_stress_mpa:.1f} MPa (Allowable: {r.allowable_stress_mpa:.1f} MPa)\n\n"
            f"CRYOGENIC THERMAL COOLDOWN CONTRACTION:\n"
            f"* Radial Thermal Contraction \u0394R: {r.thermal_radial_contraction_mm:.1f} mm\n"
            f"* Circumferential Shrinkage \u0394C: {r.thermal_circumferential_contraction_mm:.1f} mm\n"
            f"* Annular Perlite Status: {r.annular_perlite_clearance_status}\n\n"
            f"SUSPENDED CEILING DECK & HANGERS:\n"
            f"* Total Deck Load: {r.total_deck_load_kn:.1f} kN ({p.num_suspension_hanger_rods} rods)\n"
            f"* Rod Tension: {r.hanger_rod_tension_kn:.1f} kN vs Capacity {r.hanger_rod_capacity_kn:.1f} kN (util {r.hanger_rod_utilization:.3f})\n\n"
            f"SEISMIC SLOSHING & BEARING:\n"
            f"* Sloshing Wave Height: {r.seismic_sloshing_wave_height_mm:.1f} mm vs Freeboard {r.freeboard_available_mm:.1f} mm [{r.freeboard_margin_status}]\n"
            f"* Base Foamglas Bearing: {r.base_compressive_pressure_kpa:.1f} kPa (util {r.base_bearing_utilization:.3f})\n\n"
            f"OVERALL STATUS: {r.adequacy}"
        )
        self.lbl_audit_text.setText(audit_text)

    def _on_param_changed(self):
        self._recalculate()

    def _on_apply(self):
        self._recalculate()
        self.tank_applied.emit({
            "inner_diameter": self.params.inner_tank_diameter_mm,
            "inner_height": self.params.inner_tank_height_mm,
            "outer_diameter": self.params.outer_tank_diameter_mm,
            "outer_height": self.params.outer_tank_height_mm,
            "capacity_m3": self.report.net_storage_capacity_m3 if self.report else 0.0,
            "adequacy": self.report.adequacy if self.report else "UNKNOWN"
        })

    def _on_ok(self):
        self._on_apply()
        self.accept()
