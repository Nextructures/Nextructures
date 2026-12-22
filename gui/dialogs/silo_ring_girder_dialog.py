"""
gui/dialogs/silo_ring_girder_dialog.py

Interactive Tekla-Themed Dialog for Bulk Storage Silo Transition Ring Girders & Column Supports
(Tekla Structures Component 1095 / EN 1993-4-1 / DIN 18800 / Janssen Theory Parity).
Features live 2D CAD elevation preview canvas, Janssen granular solid pressure distribution,
transition junction pinch thrust, ring girder hoop stress and buckling safety factor (FS >= 1.75).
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

from core.silo_ring_girder_engine import (
    SiloRingGirderParameters, SiloRingGirderDesignReport, SiloRingGirderEngine,
    RingGirderProfile, SiloSupportType
)


class SiloRingGirderPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the cylindrical silo shell, transition ring girder, hopper, and columns."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = SiloRingGirderParameters()
        self.report: Optional[SiloRingGirderDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: SiloRingGirderParameters, report: SiloRingGirderDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#0d1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        cx = w * 0.48
        base_y = h - 35.0
        avail_h = h - 70.0

        d_silo_m = max(3.0, float(self.params.silo_diameter_m))
        h_cyl_m = max(4.0, float(self.params.cylinder_height_m))
        h_cols_m = max(2.0, float(self.params.column_height_m))
        alpha_rad = math.radians(float(self.params.hopper_apex_half_angle_deg))
        d_out_m = max(0.40, float(self.params.discharge_gate_dia_m))
        h_cone_m = (d_silo_m / 2.0 - d_out_m / 2.0) / math.tan(alpha_rad)

        tot_h_m = h_cols_m + h_cyl_m
        scale = min(avail_h / tot_h_m, (w * 0.50) / d_silo_m)

        draw_d_silo = d_silo_m * scale
        draw_d_out = d_out_m * scale
        draw_h_cyl = h_cyl_m * scale
        draw_h_cols = h_cols_m * scale
        draw_h_cone = h_cone_m * scale

        y_ring = base_y - draw_h_cols
        y_top = y_ring - draw_h_cyl
        y_gate = y_ring + draw_h_cone

        # 1. Foundation Slab Baseline
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(20, int(base_y), int(w - 20), int(base_y))

        # 2. Support Columns (Left and Right perimeter posts)
        col_spread = draw_d_silo * 1.05
        painter.setPen(QPen(QColor("#2563eb"), 4))
        painter.drawLine(int(cx - col_spread / 2.0), int(base_y), int(cx - col_spread / 2.0), int(y_ring))
        painter.drawLine(int(cx + col_spread / 2.0), int(base_y), int(cx + col_spread / 2.0), int(y_ring))

        # Column Baseplates
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.drawRect(QRectF(cx - col_spread / 2.0 - 8.0, base_y - 4.0, 16.0, 6.0))
        painter.drawRect(QRectF(cx + col_spread / 2.0 - 8.0, base_y - 4.0, 16.0, 6.0))

        # 3. Conical Hopper Bottom Shell (Discharging downwards)
        cone_path = QPainterPath()
        cone_path.moveTo(cx - draw_d_silo / 2.0, y_ring)
        cone_path.lineTo(cx - draw_d_out / 2.0, y_gate)
        cone_path.lineTo(cx + draw_d_out / 2.0, y_gate)
        cone_path.lineTo(cx + draw_d_silo / 2.0, y_ring)
        cone_path.closeSubpath()

        painter.setBrush(QBrush(QColor(30, 41, 59, 220)))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.drawPath(cone_path)

        # Discharge Gate Flange
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#fca5a5"), 1))
        painter.drawRect(QRectF(cx - draw_d_out / 2.0 - 4.0, y_gate, draw_d_out + 8.0, 5.0))

        # 4. Cylindrical Silo Shell Body
        cyl_rect = QRectF(cx - draw_d_silo / 2.0, y_top, draw_d_silo, draw_h_cyl)
        painter.setBrush(QBrush(QColor(51, 65, 85, 180)))
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.drawRect(cyl_rect)

        # 5. Heavy Transition Ring Girder at Junction
        ring_h_px = min(16.0, float(self.params.ring_web_depth_mm) * 0.02)
        ring_w_px = min(14.0, float(self.params.ring_flange_width_mm) * 0.025)

        painter.setBrush(QBrush(QColor("#ea580c")))
        painter.setPen(QPen(QColor("#fed7aa"), 1.5))
        # Left ring section
        painter.drawRect(QRectF(cx - draw_d_silo / 2.0 - ring_w_px, y_ring - ring_h_px / 2.0, ring_w_px + 2.0, ring_h_px))
        # Right ring section
        painter.drawRect(QRectF(cx + draw_d_silo / 2.0 - 2.0, y_ring - ring_h_px / 2.0, ring_w_px + 2.0, ring_h_px))

        # Bracket Stiffener Gussets connecting ring to column
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 1))
        painter.drawPolygon([
            QPointF(cx - col_spread / 2.0, y_ring),
            QPointF(cx - draw_d_silo / 2.0, y_ring),
            QPointF(cx - col_spread / 2.0, y_ring + 18.0),
        ])
        painter.drawPolygon([
            QPointF(cx + col_spread / 2.0, y_ring),
            QPointF(cx + draw_d_silo / 2.0, y_ring),
            QPointF(cx + col_spread / 2.0, y_ring + 18.0),
        ])

        # 6. Status and Readouts
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_color = QColor("#22c55e") if self.report.is_overall_ok else QColor("#ef4444")
        painter.setPen(status_color)
        painter.drawText(15, 25, f"STATUS: {self.report.status_summary}")

        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 45, f"Silo Diam: \u2205{self.params.silo_diameter_m:.1f} m | Volume: {self.report.silo_storage_volume_m3:.0f} m3 ({self.report.total_bulk_payload_tonnes:.0f} t payload)")
        painter.drawText(15, 60, f"Total Vertical Load: {self.report.total_vertical_load_kn:.1f} kN ({self.params.num_support_columns}x {self.params.column_profile})")
        painter.drawText(15, 75, f"Pinch Force Delta_q: {self.report.radial_inward_pinch_force_kn_per_m:.1f} kN/m | Hoop Force N_ring: {self.report.ring_circumferential_hoop_force_kn:.1f} kN")
        painter.drawText(15, 90, f"Ring Combined Stress: {self.report.ring_combined_stress_mpa:.1f} / {self.params.steel_yield_mpa * 0.90:.1f} MPa ({'PASS' if self.report.ring_stress_ok else 'FAIL'})")
        painter.drawText(15, 105, f"Ring Buckling Safety: FS = {self.report.ring_buckling_safety_factor:.2f} >= 1.75 (EN 1993-4-1: {'PASS' if self.report.ring_buckling_ok else 'FAIL'})")
        painter.drawText(15, 120, f"Column Leg Compression: {self.report.single_column_vertical_load_kn:.1f} / {self.report.column_axial_capacity_kn:.1f} kN ({'PASS' if self.report.columns_ok else 'FAIL'})")

        painter.end()


class SiloRingGirderDialog(QDialog):
    """
    Tekla Structures 2022 Parity Dialog: Bulk Storage Silo Transition Ring Girder & Skirt
    (Component 1095 / EN 1993-4-1 / DIN 18800).
    """
    silo_ring_girder_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SiloRingGirderParameters] = None):
        super().__init__(parent)
        self.params = params or SiloRingGirderParameters()
        self.report: Optional[SiloRingGirderDesignReport] = None

        self.setWindowTitle("Bulk Storage Silo Transition Ring Girder & Skirt (Component 1095)")
        self.resize(920, 640)
        self.setObjectName("TeklaCADDialog")

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        # Header Banner
        header = QFrame()
        header.setStyleSheet("background-color: #1e293b; border-radius: 4px; padding: 6px;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(8, 4, 8, 4)
        lbl_title = QLabel("BULK STORAGE SILO TRANSITION RING GIRDER (COMPONENT 1095)")
        lbl_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #f8fafc;")
        lbl_sub = QLabel("Tekla Structures Component Parity | EN 1993-4-1 & Janssen Theory")
        lbl_sub.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        h_layout.addWidget(lbl_sub)
        main_layout.addWidget(header)

        # Live 2D Preview Widget
        self.preview_widget = SiloRingGirderPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # Tabs for Parameter Input & Calculations
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        # --- Tab 1: Silo & Hopper Geometry ---
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Component Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Silo Internal Diameter (m):"), 0, 2)
        self.sp_dia = QDoubleSpinBox()
        self.sp_dia.setRange(2.0, 30.0)
        self.sp_dia.setValue(self.params.silo_diameter_m)
        self.sp_dia.setSingleStep(0.50)
        l_geom.addWidget(self.sp_dia, 0, 3)

        l_geom.addWidget(QLabel("Cylinder Wall Height (m):"), 1, 0)
        self.sp_cyl_h = QDoubleSpinBox()
        self.sp_cyl_h.setRange(3.0, 50.0)
        self.sp_cyl_h.setValue(self.params.cylinder_height_m)
        self.sp_cyl_h.setSingleStep(1.0)
        l_geom.addWidget(self.sp_cyl_h, 1, 1)

        l_geom.addWidget(QLabel("Hopper Apex Half-Angle (deg):"), 1, 2)
        self.sp_cone_angle = QDoubleSpinBox()
        self.sp_cone_angle.setRange(15.0, 60.0)
        self.sp_cone_angle.setValue(self.params.hopper_apex_half_angle_deg)
        l_geom.addWidget(self.sp_cone_angle, 1, 3)

        l_geom.addWidget(QLabel("Discharge Gate Diameter (m):"), 2, 0)
        self.sp_gate_dia = QDoubleSpinBox()
        self.sp_gate_dia.setRange(0.30, 3.0)
        self.sp_gate_dia.setValue(self.params.discharge_gate_dia_m)
        self.sp_gate_dia.setSingleStep(0.10)
        l_geom.addWidget(self.sp_gate_dia, 2, 1)

        l_geom.addWidget(QLabel("Cylinder Shell Thk (mm):"), 2, 2)
        self.sp_cyl_t = QDoubleSpinBox()
        self.sp_cyl_t.setRange(6.0, 35.0)
        self.sp_cyl_t.setValue(self.params.cyl_shell_thk_mm)
        l_geom.addWidget(self.sp_cyl_t, 2, 3)

        l_geom.addWidget(QLabel("Hopper Shell Thk (mm):"), 3, 0)
        self.sp_cone_t = QDoubleSpinBox()
        self.sp_cone_t.setRange(6.0, 40.0)
        self.sp_cone_t.setValue(self.params.hopper_plate_thk_mm)
        l_geom.addWidget(self.sp_cone_t, 3, 1)

        l_geom.addWidget(QLabel("Steel Yield Strength Fy (MPa):"), 3, 2)
        self.sp_fy = QDoubleSpinBox()
        self.sp_fy.setRange(235.0, 500.0)
        self.sp_fy.setValue(self.params.steel_yield_mpa)
        l_geom.addWidget(self.sp_fy, 3, 3)

        self.tabs.addTab(tab_geom, "Silo & Hopper Geometry")

        # --- Tab 2: Bulk Granular Solids (Janssen) ---
        tab_bulk = QWidget()
        l_blk = QGridLayout(tab_bulk)

        l_blk.addWidget(QLabel("Bulk Loose Density (t/m3):"), 0, 0)
        self.sp_rho = QDoubleSpinBox()
        self.sp_rho.setRange(0.40, 3.50)
        self.sp_rho.setValue(self.params.bulk_material_density_t_m3)
        self.sp_rho.setSingleStep(0.10)
        l_blk.addWidget(self.sp_rho, 0, 1)

        l_blk.addWidget(QLabel("Internal Angle of Friction (deg):"), 0, 2)
        self.sp_phi = QDoubleSpinBox()
        self.sp_phi.setRange(20.0, 45.0)
        self.sp_phi.setValue(self.params.material_internal_friction_deg)
        l_blk.addWidget(self.sp_phi, 0, 3)

        l_blk.addWidget(QLabel("Wall Friction Coeff against Steel:"), 1, 0)
        self.sp_mu = QDoubleSpinBox()
        self.sp_mu.setRange(0.20, 0.60)
        self.sp_mu.setValue(self.params.wall_friction_coeff)
        self.sp_mu.setSingleStep(0.02)
        l_blk.addWidget(self.sp_mu, 1, 1)

        self.tabs.addTab(tab_bulk, "Bulk Solids (Janssen)")

        # --- Tab 3: Transition Ring & Columns ---
        tab_ring = QWidget()
        l_rng = QGridLayout(tab_ring)

        l_rng.addWidget(QLabel("Ring Girder Profile Type:"), 0, 0)
        self.cb_ring_profile = QComboBox()
        for rp in RingGirderProfile:
            self.cb_ring_profile.addItem(rp.value, rp)
        l_rng.addWidget(self.cb_ring_profile, 0, 1)

        l_rng.addWidget(QLabel("Ring Flange Width (mm):"), 0, 2)
        self.sp_flange_w = QDoubleSpinBox()
        self.sp_flange_w.setRange(200.0, 1200.0)
        self.sp_flange_w.setValue(self.params.ring_flange_width_mm)
        self.sp_flange_w.setSingleStep(50.0)
        l_rng.addWidget(self.sp_flange_w, 0, 3)

        l_rng.addWidget(QLabel("Ring Flange Thickness (mm):"), 1, 0)
        self.sp_flange_t = QDoubleSpinBox()
        self.sp_flange_t.setRange(15.0, 60.0)
        self.sp_flange_t.setValue(self.params.ring_flange_thk_mm)
        l_rng.addWidget(self.sp_flange_t, 1, 1)

        l_rng.addWidget(QLabel("Ring Web Depth (mm):"), 1, 2)
        self.sp_web_d = QDoubleSpinBox()
        self.sp_web_d.setRange(300.0, 1500.0)
        self.sp_web_d.setValue(self.params.ring_web_depth_mm)
        self.sp_web_d.setSingleStep(50.0)
        l_rng.addWidget(self.sp_web_d, 1, 3)

        l_rng.addWidget(QLabel("Number of Columns:"), 2, 0)
        self.sp_num_cols = QSpinBox()
        self.sp_num_cols.setRange(4, 24)
        self.sp_num_cols.setValue(self.params.num_support_columns)
        self.sp_num_cols.setSingleStep(2)
        l_rng.addWidget(self.sp_num_cols, 2, 1)

        l_rng.addWidget(QLabel("Column Clear Height (m):"), 2, 2)
        self.sp_col_h = QDoubleSpinBox()
        self.sp_col_h.setRange(3.0, 20.0)
        self.sp_col_h.setValue(self.params.column_height_m)
        self.sp_col_h.setSingleStep(0.50)
        l_rng.addWidget(self.sp_col_h, 2, 3)

        l_rng.addWidget(QLabel("Column Section Profile:"), 3, 0)
        self.ed_col_prof = QLineEdit(self.params.column_profile)
        l_rng.addWidget(self.ed_col_prof, 3, 1)

        self.tabs.addTab(tab_ring, "Transition Ring & Columns")

        # --- Tab 4: EN 1993-4-1 Report ---
        tab_rep = QWidget()
        l_rep = QVBoxLayout(tab_rep)
        self.lbl_report_status = QLabel("STATUS: CALCULATING...")
        self.lbl_report_status.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px;")
        l_rep.addWidget(self.lbl_report_status)

        self.lbl_report_details = QLabel()
        self.lbl_report_details.setStyleSheet("font-family: Consolas; font-size: 11px; background-color: #0f172a; color: #f1f5f9; padding: 8px; border-radius: 4px;")
        self.lbl_report_details.setWordWrap(True)
        l_rep.addWidget(self.lbl_report_details)
        l_rep.addStretch()

        self.tabs.addTab(tab_rep, "EN 1993-4-1 Report")

        main_layout.addWidget(self.tabs)

        # Bottom Button Bar
        btn_bar = QHBoxLayout()
        btn_bar.addStretch()

        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_bar.addWidget(self.btn_close)

        main_layout.addLayout(btn_bar)

        # Live recalculation connections
        self.sp_dia.valueChanged.connect(self._recalculate)
        self.sp_cyl_h.valueChanged.connect(self._recalculate)
        self.sp_cone_angle.valueChanged.connect(self._recalculate)
        self.sp_gate_dia.valueChanged.connect(self._recalculate)
        self.sp_cyl_t.valueChanged.connect(self._recalculate)
        self.sp_cone_t.valueChanged.connect(self._recalculate)
        self.sp_fy.valueChanged.connect(self._recalculate)
        self.sp_rho.valueChanged.connect(self._recalculate)
        self.sp_phi.valueChanged.connect(self._recalculate)
        self.sp_mu.valueChanged.connect(self._recalculate)
        self.cb_ring_profile.currentIndexChanged.connect(self._recalculate)
        self.sp_flange_w.valueChanged.connect(self._recalculate)
        self.sp_flange_t.valueChanged.connect(self._recalculate)
        self.sp_web_d.valueChanged.connect(self._recalculate)
        self.sp_num_cols.valueChanged.connect(self._recalculate)
        self.sp_col_h.valueChanged.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.silo_diameter_m = self.sp_dia.value()
        self.params.cylinder_height_m = self.sp_cyl_h.value()
        self.params.hopper_apex_half_angle_deg = self.sp_cone_angle.value()
        self.params.discharge_gate_dia_m = self.sp_gate_dia.value()
        self.params.cyl_shell_thk_mm = self.sp_cyl_t.value()
        self.params.hopper_plate_thk_mm = self.sp_cone_t.value()
        self.params.steel_yield_mpa = self.sp_fy.value()
        self.params.bulk_material_density_t_m3 = self.sp_rho.value()
        self.params.material_internal_friction_deg = self.sp_phi.value()
        self.params.wall_friction_coeff = self.sp_mu.value()
        self.params.ring_profile = self.cb_ring_profile.currentData()
        self.params.ring_flange_width_mm = self.sp_flange_w.value()
        self.params.ring_flange_thk_mm = self.sp_flange_t.value()
        self.params.ring_web_depth_mm = self.sp_web_d.value()
        self.params.num_support_columns = self.sp_num_cols.value()
        self.params.column_height_m = self.sp_col_h.value()
        self.params.column_profile = self.ed_col_prof.text()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = SiloRingGirderEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"STORAGE VOLUME:             {self.report.silo_storage_volume_m3:.0f} m3 (Payload: {self.report.total_bulk_payload_tonnes:.0f} tonnes at {self.params.bulk_material_density_t_m3:.2f} t/m3)\n"
            f"TOTAL VERTICAL ULS LOAD:    {self.report.total_vertical_load_kn:.1f} kN\n"
            f"HOPPER MERIDIONAL TENSION:  n_s_phi = {self.report.hopper_meridional_tension_kn_per_m:.1f} kN/m\n"
            f"RADIAL INWARD PINCH FORCE:  Delta_q = {self.report.radial_inward_pinch_force_kn_per_m:.1f} kN/m\n"
            f"RING HOOP COMPRESSIVE LOAD: N_ring = {self.report.ring_circumferential_hoop_force_kn:.1f} kN\n"
            f"RING COMBINED STRESS:       {self.report.ring_combined_stress_mpa:.1f} MPa <= {self.params.steel_yield_mpa * 0.90:.1f} MPa (Ratio: {self.report.ring_stress_ratio:.2f}, {'PASS' if self.report.ring_stress_ok else 'FAIL'})\n"
            f"RING ELASTIC BUCKLING FS:   FS = {self.report.ring_buckling_safety_factor:.2f} >= 1.75 (EN 1993-4-1 limit: {'PASS' if self.report.ring_buckling_ok else 'FAIL'})\n"
            f"COLUMN POST AXIAL LOAD:     {self.report.single_column_vertical_load_kn:.1f} kN / {self.report.column_axial_capacity_kn:.1f} kN ({self.params.num_support_columns}x {self.params.column_profile}: {'PASS' if self.report.columns_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.silo_ring_girder_applied.emit({
            "name": self.params.name,
            "silo_diameter_m": self.params.silo_diameter_m,
            "total_bulk_payload_tonnes": self.report.total_bulk_payload_tonnes if self.report else 0.0,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
