"""
gui/dialogs/subsea_riser_base_foundation_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Subsea Riser Base (SRB) Foundation & Articulated Gooseneck Porch
(Tekla Component S55).
Shortcut: Ctrl+Alt+1.
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.subsea_riser_base_foundation_engine import (
    SubseaRiserBaseFoundationParameters, SubseaRiserBaseFoundationReport,
    SubseaRiserBaseFoundationEngine, SrbPorchType
)


class SubseaRiserBaseFoundationPreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Subsea Riser Base S55."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = SubseaRiserBaseFoundationParameters()
        self.engine = SubseaRiserBaseFoundationEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: SubseaRiserBaseFoundationParameters, report: SubseaRiserBaseFoundationReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Seabed Mudline Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        seabed_y = int(h * 0.78)
        painter.fillRect(0, seabed_y, w, h - seabed_y, QColor("#1e293b"))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, seabed_y, w, seabed_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, seabed_y + 15, "Deepwater Seabed Clay Mudline")

        cx = w * 0.44
        scale = min(w / 12000.0, h / 7000.0)

        mat_l_px = max(130.0, min(240.0, self.params.mudmat_length_mm * scale))
        mat_h_px = max(24.0, min(48.0, self.params.mudmat_height_mm * scale))
        mat_top_y = seabed_y - mat_h_px

        # 1. Penetration Skirts
        skirt_d_px = max(8.0, min(22.0, self.params.skirt_depth_mm * scale * 1.8))
        painter.setPen(QPen(QColor("#0f172a"), 2))
        painter.setBrush(QBrush(QColor("#020617")))
        painter.drawRect(QRectF(cx - mat_l_px*0.5, seabed_y, mat_l_px, skirt_d_px))

        # 2. Mudmat Base Foundation Frame
        painter.setPen(QPen(QColor("#334155"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(cx - mat_l_px*0.5, mat_top_y, mat_l_px, mat_h_px))

        # 3. Central Riser Clamp & Trunnion Collar
        clamp_w_px = max(24.0, min(48.0, self.params.clamp_length_mm * scale * 0.4))
        clamp_h_px = max(35.0, min(70.0, self.params.riser_od_mm * scale * 2.5))
        clamp_x = cx - clamp_w_px * 0.5
        clamp_y = mat_top_y - clamp_h_px
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.drawRoundedRect(QRectF(clamp_x, clamp_y, clamp_w_px, clamp_h_px), 4, 4)

        # Catenary Riser pipe line exiting at angle
        dep_rad = math.radians(self.params.departure_angle_deg)
        riser_dx = math.sin(dep_rad) * 110.0
        riser_dy = math.cos(dep_rad) * 110.0
        painter.setPen(QPen(QColor("#38bdf8"), 4))
        painter.drawLine(int(cx), int(clamp_y + clamp_h_px*0.5), int(cx + riser_dx), int(clamp_y - riser_dy))

        # 4. Diagonal Tubular Bracing
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.drawLine(int(cx - mat_l_px*0.35), int(mat_top_y), int(cx), int(clamp_y + 10))
        painter.drawLine(int(cx + mat_l_px*0.35), int(mat_top_y), int(cx), int(clamp_y + 10))

        # 5. API 17D 4-Post Guide Posts (Left & Right posts shown in elevation)
        post_h_px = max(50.0, min(95.0, self.params.guide_post_height_mm * scale))
        post_spacing_px = max(60.0, min(120.0, self.params.guide_post_spacing_x_mm * scale))
        painter.setPen(QPen(QColor("#16a34a"), 2))
        painter.setBrush(QBrush(QColor("#15803d")))
        for px in [cx - post_spacing_px*0.5, cx + post_spacing_px*0.5]:
            painter.drawRect(QRectF(px - 3.0, mat_top_y - post_h_px, 6.0, post_h_px))
            # Top flared guide cone
            painter.setPen(QPen(QColor("#eab308"), 1))
            painter.setBrush(QBrush(QColor("#ca8a04")))
            cone_w = 16.0
            cone_h = 12.0
            top_y = mat_top_y - post_h_px
            painter.drawPolygon([
                QRectF(px - cone_w*0.5, top_y - cone_h, cone_w, cone_h).topLeft(),
                QRectF(px - cone_w*0.5, top_y - cone_h, cone_w, cone_h).topRight(),
                QRectF(px - 3.0, top_y, 6.0, 2.0).bottomRight(),
                QRectF(px - 3.0, top_y, 6.0, 2.0).bottomLeft()
            ])
            painter.setPen(QPen(QColor("#16a34a"), 2))
            painter.setBrush(QBrush(QColor("#15803d")))

        # 6. Tie-In Spool Porch Cantilever
        porch_reach_px = max(30.0, min(65.0, self.params.porch_projection_mm * scale))
        porch_x = cx + mat_l_px * 0.5
        porch_y = mat_top_y + mat_h_px * 0.3
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRect(QRectF(porch_x, porch_y - 6.0, porch_reach_px, 12.0))
        # Collet Hub circle
        painter.setPen(QPen(QColor("#fbbf24"), 2))
        painter.setBrush(QBrush(QColor("#b45309")))
        painter.drawEllipse(QRectF(porch_x + porch_reach_px - 8.0, porch_y - 12.0, 16.0, 24.0))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "SUBSEA RISER BASE FOUNDATION (S55)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Mudmat {self.params.mudmat_length_mm:.0f}x{self.params.mudmat_width_mm:.0f}mm | Riser Tension: {self.params.catenary_riser_tension_kn:.0f} kN @ {self.params.departure_angle_deg:.0f}\u00b0")

        # Status badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 110, 10, 98, 26), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 100, 27, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class SubseaRiserBaseFoundationDialog(QDialog):
    """Full-featured Tekla-parity modal dialog for Subsea Riser Base Foundation S55."""

    srb_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SubseaRiserBaseFoundationParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Riser Base (SRB) Foundation (S55) [Ctrl+Alt+1]")
        self.resize(880, 680)

        self.params = params or SubseaRiserBaseFoundationParameters()
        self.engine = SubseaRiserBaseFoundationEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Top Preview Canvas
        self.preview_widget = SubseaRiserBaseFoundationPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # Tab Widget
        self.tabs = QTabWidget(self)
        self._create_tab_mudmat_base()
        self._create_tab_clamp_porch()
        self._create_tab_guide_frame()
        self._create_tab_metocean_anodes()
        main_layout.addWidget(self.tabs)

        # Results summary label
        self.lbl_results = QLabel(self)
        self.lbl_results.setStyleSheet("background-color: #0f172a; color: #f8fafc; padding: 10px; border-radius: 6px; font-family: Segoe UI;")
        main_layout.addWidget(self.lbl_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply", self)
        self.btn_apply.clicked.connect(self._apply)
        self.btn_create = QPushButton("Create 3D Elements", self)
        self.btn_create.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold;")
        self.btn_create.clicked.connect(self._create_3d)
        self.btn_close = QPushButton("Close", self)
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_create)
        btn_layout.addWidget(self.btn_close)
        main_layout.addLayout(btn_layout)

    def _create_tab_mudmat_base(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Mudmat Length (mm):"), 0, 0)
        self.spin_mat_l = QDoubleSpinBox()
        self.spin_mat_l.setRange(4000.0, 20000.0)
        self.spin_mat_l.setValue(self.params.mudmat_length_mm)
        self.spin_mat_l.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_mat_l, 0, 1)

        grid.addWidget(QLabel("Mudmat Width (mm):"), 1, 0)
        self.spin_mat_w = QDoubleSpinBox()
        self.spin_mat_w.setRange(3000.0, 15000.0)
        self.spin_mat_w.setValue(self.params.mudmat_width_mm)
        self.spin_mat_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_mat_w, 1, 1)

        grid.addWidget(QLabel("Girder Depth (mm):"), 2, 0)
        self.spin_mat_h = QDoubleSpinBox()
        self.spin_mat_h.setRange(600.0, 3000.0)
        self.spin_mat_h.setValue(self.params.mudmat_height_mm)
        self.spin_mat_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_mat_h, 2, 1)

        grid.addWidget(QLabel("Skirt Depth (mm):"), 3, 0)
        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(200.0, 3000.0)
        self.spin_skirt_d.setValue(self.params.skirt_depth_mm)
        self.spin_skirt_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_skirt_d, 3, 1)

        grid.addWidget(QLabel("Soil Shear Strength su (kPa):"), 4, 0)
        self.spin_su = QDoubleSpinBox()
        self.spin_su.setRange(5.0, 150.0)
        self.spin_su.setValue(self.params.soil_undrained_shear_kpa)
        self.spin_su.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_su, 4, 1)

        grid.setRowStretch(5, 1)
        self.tabs.addTab(tab, "Mudmat Base & Skirts")

    def _create_tab_clamp_porch(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Tie-In Porch Type:"), 0, 0)
        self.combo_porch = QComboBox()
        self.combo_porch.addItems([e.value for e in SrbPorchType])
        self.combo_porch.setCurrentText(self.params.porch_type.value)
        self.combo_porch.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_porch, 0, 1)

        grid.addWidget(QLabel("Riser Outer Dia (mm):"), 1, 0)
        self.spin_riser_od = QDoubleSpinBox()
        self.spin_riser_od.setRange(200.0, 1000.0)
        self.spin_riser_od.setValue(self.params.riser_od_mm)
        self.spin_riser_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_riser_od, 1, 1)

        grid.addWidget(QLabel("Clamp Stud Bolt Count:"), 2, 0)
        self.spin_bolts = QDoubleSpinBox()
        self.spin_bolts.setRange(4, 24)
        self.spin_bolts.setDecimals(0)
        self.spin_bolts.setValue(self.params.clamp_bolt_count)
        self.spin_bolts.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_bolts, 2, 1)

        grid.addWidget(QLabel("Bolt Preload (kN/bolt):"), 3, 0)
        self.spin_preload = QDoubleSpinBox()
        self.spin_preload.setRange(200.0, 2000.0)
        self.spin_preload.setValue(self.params.clamp_bolt_preload_kn)
        self.spin_preload.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_preload, 3, 1)

        grid.addWidget(QLabel("Porch Cantilever (mm):"), 4, 0)
        self.spin_reach = QDoubleSpinBox()
        self.spin_reach.setRange(800.0, 4000.0)
        self.spin_reach.setValue(self.params.porch_projection_mm)
        self.spin_reach.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_reach, 4, 1)

        grid.setRowStretch(5, 1)
        self.tabs.addTab(tab, "Riser Clamp & Porch")

    def _create_tab_guide_frame(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Guide Post Spacing X (mm):"), 0, 0)
        self.spin_post_x = QDoubleSpinBox()
        self.spin_post_x.setRange(1500.0, 5000.0)
        self.spin_post_x.setValue(self.params.guide_post_spacing_x_mm)
        self.spin_post_x.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_post_x, 0, 1)

        grid.addWidget(QLabel("Guide Post Height (mm):"), 1, 0)
        self.spin_post_h = QDoubleSpinBox()
        self.spin_post_h.setRange(1200.0, 4500.0)
        self.spin_post_h.setValue(self.params.guide_post_height_mm)
        self.spin_post_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_post_h, 1, 1)

        grid.addWidget(QLabel("Accidental ROV Impact Force (kN):"), 2, 0)
        self.spin_impact = QDoubleSpinBox()
        self.spin_impact.setRange(10.0, 200.0)
        self.spin_impact.setValue(self.params.rov_impact_force_kn)
        self.spin_impact.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_impact, 2, 1)

        grid.addWidget(QLabel("Brace Pipe OD (mm):"), 3, 0)
        self.spin_brace_od = QDoubleSpinBox()
        self.spin_brace_od.setRange(150.0, 500.0)
        self.spin_brace_od.setValue(self.params.brace_od_mm)
        self.spin_brace_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_brace_od, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "API 17D Guide Frame & Braces")

    def _create_tab_metocean_anodes(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Peak Riser Tension (kN):"), 0, 0)
        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(500.0, 15000.0)
        self.spin_tension.setValue(self.params.catenary_riser_tension_kn)
        self.spin_tension.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tension, 0, 1)

        grid.addWidget(QLabel("Departure Angle (deg):"), 1, 0)
        self.spin_dep_ang = QDoubleSpinBox()
        self.spin_dep_ang.setRange(0.0, 45.0)
        self.spin_dep_ang.setValue(self.params.departure_angle_deg)
        self.spin_dep_ang.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_dep_ang, 1, 1)

        grid.addWidget(QLabel("Submerged Deadweight (kN):"), 2, 0)
        self.spin_deadw = QDoubleSpinBox()
        self.spin_deadw.setRange(1000.0, 25000.0)
        self.spin_deadw.setValue(self.params.submerged_deadweight_kn)
        self.spin_deadw.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_deadw, 2, 1)

        grid.addWidget(QLabel("Sacrificial Anodes Count:"), 3, 0)
        self.spin_anodes = QDoubleSpinBox()
        self.spin_anodes.setRange(4, 64)
        self.spin_anodes.setDecimals(0)
        self.spin_anodes.setValue(self.params.anode_count)
        self.spin_anodes.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_anodes, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Metocean & Cathodic Protection")

    def _update_params(self):
        self.params.mudmat_length_mm = self.spin_mat_l.value()
        self.params.mudmat_width_mm = self.spin_mat_w.value()
        self.params.mudmat_height_mm = self.spin_mat_h.value()
        self.params.skirt_depth_mm = self.spin_skirt_d.value()
        self.params.soil_undrained_shear_kpa = self.spin_su.value()

        self.params.porch_type = SrbPorchType(self.combo_porch.currentText())
        self.params.riser_od_mm = self.spin_riser_od.value()
        self.params.clamp_bolt_count = int(self.spin_bolts.value())
        self.params.clamp_bolt_preload_kn = self.spin_preload.value()
        self.params.porch_projection_mm = self.spin_reach.value()

        self.params.guide_post_spacing_x_mm = self.spin_post_x.value()
        self.params.guide_post_height_mm = self.spin_post_h.value()
        self.params.rov_impact_force_kn = self.spin_impact.value()
        self.params.brace_od_mm = self.spin_brace_od.value()

        self.params.catenary_riser_tension_kn = self.spin_tension.value()
        self.params.departure_angle_deg = self.spin_dep_ang.value()
        self.params.submerged_deadweight_kn = self.spin_deadw.value()
        self.params.anode_count = int(self.spin_anodes.value())

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.status == "PASS" else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color}; font-weight:bold;'>{self.report.status}</span> "
            f"(Governing: {self.report.governing_mode} | Util: {self.report.overall_utilization:.2f})<br>"
            f"* Uplift Stability: {self.report.vertical_uplift_kn:.1f} kN (Util: {self.report.uplift_stability_utilization:.2f}) | Sliding: {self.report.horizontal_drag_kn:.1f} kN / {self.report.sliding_capacity_kn:.1f} kN (Util: {self.report.sliding_utilization:.2f})<br>"
            f"* Riser Clamp Grip: {self.report.clamp_slip_capacity_kn:.1f} kN (Util: {self.report.clamp_grip_utilization:.2f}) | Brace Buckling: {self.report.brace_axial_load_kn:.1f} kN / {self.report.brace_buckling_capacity_kn:.1f} kN (Util: {self.report.brace_buckling_utilization:.2f})<br>"
            f"* API Guide Post: {self.report.guide_post_impact_moment_knm:.1f} kNm (Util: {self.report.guide_post_impact_utilization:.2f}) | Anodes: {self.report.installed_anode_mass_kg:.0f} kg (Util: {self.report.anode_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.srb_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
