"""
gui/dialogs/guyed_mast_dialog.py

Interactive Tekla-Themed Dialog for Guyed Communication & Flare Masts with Cable Stays & Turnbuckles
(Tekla Structures Component S39 / TIA-222-H / EN 1993-3-1 / BS 8100 Parity).
Features live 2D CAD elevation preview canvas, TIA-222-H guy stay tension verification (FOS >= 2.00),
P-Delta downward mast compression, lattice leg buckling, and top sway deflection checks.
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

from core.guyed_mast_engine import (
    GuyedMastParameters, GuyedMastDesignReport, GuyedMastEngine,
    MastLegType, MastCrossSection
)


class GuyedMastPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the guyed lattice mast elevation, multi-tier stays, and ground anchors."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = GuyedMastParameters()
        self.report: Optional[GuyedMastDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: GuyedMastParameters, report: GuyedMastDesignReport):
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

        cx = w * 0.50
        base_y = h - 35.0
        avail_h = h - 75.0

        h_tot_m = max(20.0, float(self.params.mast_total_height_m))
        r_anch_m = max(10.0, float(self.params.guy_anchor_radius_m))

        scale_y = avail_h / h_tot_m
        scale_x = (w * 0.42) / r_anch_m

        draw_h_tot = h_tot_m * scale_y
        draw_r_anch = r_anch_m * scale_x
        y_top = base_y - draw_h_tot

        # 1. Ground Level Baseline & Anchor Deadman Blocks
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(20, int(base_y), int(w - 20), int(base_y))

        # Anchor blocks left and right
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1))
        painter.drawRect(QRectF(cx - draw_r_anch - 10.0, base_y - 8.0, 20.0, 10.0))
        painter.drawRect(QRectF(cx + draw_r_anch - 10.0, base_y - 8.0, 20.0, 10.0))

        # Base Rocker Pivot Shoe
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.drawPolygon([
            QPointF(cx - 12.0, base_y),
            QPointF(cx + 12.0, base_y),
            QPointF(cx, base_y - 12.0),
        ])

        # 2. Lattice Mast Body
        mast_w_px = max(6.0, float(self.params.mast_face_width_m) * 12.0)
        x_left = cx - mast_w_px / 2.0
        x_right = cx + mast_w_px / 2.0

        # Corner vertical legs
        painter.setPen(QPen(QColor("#2563eb"), 3))
        painter.drawLine(int(x_left), int(base_y - 12.0), int(x_left), int(y_top))
        painter.drawLine(int(x_right), int(base_y - 12.0), int(x_right), int(y_top))

        # Zigzag lacing diagonals
        n_panels = max(5, int(draw_h_tot / 18.0))
        dy_panel = (draw_h_tot - 12.0) / n_panels
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        for p in range(n_panels):
            py1 = base_y - 12.0 - p * dy_panel
            py2 = py1 - dy_panel
            if p % 2 == 0:
                painter.drawLine(int(x_left), int(py1), int(x_right), int(py2))
            else:
                painter.drawLine(int(x_right), int(py1), int(x_left), int(py2))
            painter.drawLine(int(x_left), int(py2), int(x_right), int(py2))

        # 3. Multi-Level Guy Stay Cables radiating to ground anchors
        n_levels = max(1, int(self.params.num_guy_levels))
        guy_elevations = [h_tot_m * (0.35 + 0.60 * (i / max(1, n_levels - 1))) if n_levels > 1 else h_tot_m * 0.80 for i in range(n_levels)]

        painter.setPen(QPen(QColor("#f59e0b"), 1.8))
        for z_stay in guy_elevations:
            sy = base_y - z_stay * scale_y

            # Left guy cable
            painter.drawLine(int(x_left), int(sy), int(cx - draw_r_anch), int(base_y - 8.0))
            # Right guy cable
            painter.drawLine(int(x_right), int(sy), int(cx + draw_r_anch), int(base_y - 8.0))

            # Turnbuckle markers near anchors
            if self.params.has_turnbuckles:
                painter.setBrush(QBrush(QColor("#ea580c")))
                painter.setPen(QPen(QColor("#ffedd5"), 1))
                painter.drawEllipse(QPointF(cx - draw_r_anch * 0.88, base_y - 12.0), 3.0, 3.0)
                painter.drawEllipse(QPointF(cx + draw_r_anch * 0.88, base_y - 12.0), 3.0, 3.0)

        # 4. Top Antenna / Lightning Spire
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawLine(int(cx), int(y_top), int(cx), int(y_top - 18.0))
        painter.setBrush(QBrush(QColor("#dc2626")))
        painter.drawEllipse(QPointF(cx, y_top - 18.0), 2.5, 2.5)

        # 5. Status and Dimension Labels
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_color = QColor("#22c55e") if self.report.is_overall_ok else QColor("#ef4444")
        painter.setPen(status_color)
        painter.drawText(15, 25, f"STATUS: {self.report.status_summary}")

        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 45, f"Mast Height: {self.params.mast_total_height_m:.1f} m | Anchor Radius: {self.params.guy_anchor_radius_m:.1f} m")
        painter.drawText(15, 60, f"Guy Tiers: {self.params.num_guy_levels} | Cable Diam: \u2205{self.params.guy_cable_dia_mm:.0f} mm (UTS: {self.params.guy_cable_uts_kn:.0f} kN)")
        painter.drawText(15, 75, f"Max Cable Tension: {self.report.max_windward_cable_tension_kn:.1f} kN (FOS = {self.report.cable_factor_of_safety:.2f} >= 2.00, {'PASS' if self.report.cable_tension_ok else 'FAIL'})")
        painter.drawText(15, 90, f"Mast Total Compression: {self.report.total_mast_axial_load_kn:.1f} kN (Cables: {self.report.cable_vertical_reaction_kn:.1f} kN)")
        painter.drawText(15, 105, f"Leg Buckling: {self.report.leg_axial_compression_kn:.1f} / {self.report.leg_design_capacity_kn:.1f} kN ({'PASS' if self.report.leg_buckling_ok else 'FAIL'})")
        painter.drawText(15, 120, f"Top Sway: {self.report.top_mast_lateral_sway_mm:.1f} / {self.report.allowable_lateral_sway_mm:.1f} mm (H/100 limit, {'PASS' if self.report.lateral_sway_ok else 'FAIL'})")

        painter.end()


class GuyedMastDialog(QDialog):
    """
    Tekla Structures 2022 Parity Dialog: Guyed Communication & Flare Mast with Cable Stays & Turnbuckles
    (Component S39 / TIA-222-H / EN 1993-3-1).
    """
    guyed_mast_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[GuyedMastParameters] = None):
        super().__init__(parent)
        self.params = params or GuyedMastParameters()
        self.report: Optional[GuyedMastDesignReport] = None

        self.setWindowTitle("Guyed Communication & Flare Mast with Cable Stays & Turnbuckles (Component S39)")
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
        lbl_title = QLabel("GUYED COMMUNICATION & FLARE MAST WITH CABLE STAYS (COMPONENT S39)")
        lbl_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #f8fafc;")
        lbl_sub = QLabel("Tekla Structures Component Parity | TIA-222-H & EN 1993-3-1")
        lbl_sub.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        h_layout.addWidget(lbl_sub)
        main_layout.addWidget(header)

        # Live 2D Preview Widget
        self.preview_widget = GuyedMastPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # Tabs for Parameter Input & Calculations
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        # --- Tab 1: Mast Tower Geometry ---
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Component Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Mast Total Height (m):"), 0, 2)
        self.sp_height = QDoubleSpinBox()
        self.sp_height.setRange(20.0, 250.0)
        self.sp_height.setValue(self.params.mast_total_height_m)
        self.sp_height.setSingleStep(10.0)
        l_geom.addWidget(self.sp_height, 0, 3)

        l_geom.addWidget(QLabel("Mast Face Width (m):"), 1, 0)
        self.sp_face_w = QDoubleSpinBox()
        self.sp_face_w.setRange(0.40, 4.0)
        self.sp_face_w.setValue(self.params.mast_face_width_m)
        self.sp_face_w.setSingleStep(0.10)
        l_geom.addWidget(self.sp_face_w, 1, 1)

        l_geom.addWidget(QLabel("Cross-Section Shape:"), 1, 2)
        self.cb_cross_sect = QComboBox()
        for cs in MastCrossSection:
            self.cb_cross_sect.addItem(cs.value, cs)
        l_geom.addWidget(self.cb_cross_sect, 1, 3)

        l_geom.addWidget(QLabel("Mast Corner Leg Type:"), 2, 0)
        self.cb_leg_type = QComboBox()
        for lt in MastLegType:
            self.cb_leg_type.addItem(lt.value, lt)
        l_geom.addWidget(self.cb_leg_type, 2, 1)

        l_geom.addWidget(QLabel("Leg Outer Diameter (mm):"), 2, 2)
        self.sp_leg_dia = QDoubleSpinBox()
        self.sp_leg_dia.setRange(30.0, 250.0)
        self.sp_leg_dia.setValue(self.params.leg_diameter_mm)
        self.sp_leg_dia.setSingleStep(5.0)
        l_geom.addWidget(self.sp_leg_dia, 2, 3)

        l_geom.addWidget(QLabel("Lacing Panel Bay Height (m):"), 3, 0)
        self.sp_bay_h = QDoubleSpinBox()
        self.sp_bay_h.setRange(0.80, 4.0)
        self.sp_bay_h.setValue(self.params.panel_bay_height_m)
        l_geom.addWidget(self.sp_bay_h, 3, 1)

        l_geom.addWidget(QLabel("Steel Yield Strength Fy (MPa):"), 3, 2)
        self.sp_fy = QDoubleSpinBox()
        self.sp_fy.setRange(235.0, 500.0)
        self.sp_fy.setValue(self.params.steel_yield_mpa)
        l_geom.addWidget(self.sp_fy, 3, 3)

        self.tabs.addTab(tab_geom, "Mast Tower Geometry")

        # --- Tab 2: Guy Stay Cables & Rigging ---
        tab_stays = QWidget()
        l_sty = QGridLayout(tab_stays)

        l_sty.addWidget(QLabel("Number of Guy Stay Levels:"), 0, 0)
        self.sp_num_levels = QSpinBox()
        self.sp_num_levels.setRange(1, 8)
        self.sp_num_levels.setValue(self.params.num_guy_levels)
        l_sty.addWidget(self.sp_num_levels, 0, 1)

        l_sty.addWidget(QLabel("Ground Anchor Radius (m):"), 0, 2)
        self.sp_anch_radius = QDoubleSpinBox()
        self.sp_anch_radius.setRange(10.0, 150.0)
        self.sp_anch_radius.setValue(self.params.guy_anchor_radius_m)
        self.sp_anch_radius.setSingleStep(5.0)
        l_sty.addWidget(self.sp_anch_radius, 0, 3)

        l_sty.addWidget(QLabel("Guy Cable Diameter (mm):"), 1, 0)
        self.sp_cable_dia = QDoubleSpinBox()
        self.sp_cable_dia.setRange(12.0, 60.0)
        self.sp_cable_dia.setValue(self.params.guy_cable_dia_mm)
        self.sp_cable_dia.setSingleStep(2.0)
        l_sty.addWidget(self.sp_cable_dia, 1, 1)

        l_sty.addWidget(QLabel("Cable Minimum Breaking UTS (kN):"), 1, 2)
        self.sp_cable_uts = QDoubleSpinBox()
        self.sp_cable_uts.setRange(100.0, 2500.0)
        self.sp_cable_uts.setValue(self.params.guy_cable_uts_kn)
        self.sp_cable_uts.setSingleStep(50.0)
        l_sty.addWidget(self.sp_cable_uts, 1, 3)

        l_sty.addWidget(QLabel("Rigging Initial Pretension (% UTS):"), 2, 0)
        self.sp_pretension_pct = QDoubleSpinBox()
        self.sp_pretension_pct.setRange(5.0, 20.0)
        self.sp_pretension_pct.setValue(self.params.initial_tension_pct_uts)
        l_sty.addWidget(self.sp_pretension_pct, 2, 1)

        self.chk_turnbuckles = QCheckBox("Install Forged Rigging Turnbuckles")
        self.chk_turnbuckles.setChecked(self.params.has_turnbuckles)
        l_sty.addWidget(self.chk_turnbuckles, 2, 2)

        l_sty.addWidget(QLabel("Turnbuckle Thread Size (mm):"), 3, 0)
        self.sp_tb_size = QDoubleSpinBox()
        self.sp_tb_size.setRange(20.0, 72.0)
        self.sp_tb_size.setValue(self.params.turnbuckle_thread_dia_mm)
        l_sty.addWidget(self.sp_tb_size, 3, 1)

        self.tabs.addTab(tab_stays, "Guy Stays & Rigging")

        # --- Tab 3: Wind & Ice Loads (TIA-222-H) ---
        tab_loads = QWidget()
        l_ld = QGridLayout(tab_loads)

        l_ld.addWidget(QLabel("Basic Wind Speed V_b (m/s):"), 0, 0)
        self.sp_wind = QDoubleSpinBox()
        self.sp_wind.setRange(20.0, 65.0)
        self.sp_wind.setValue(self.params.basic_wind_speed_m_s)
        self.sp_wind.setSingleStep(2.0)
        l_ld.addWidget(self.sp_wind, 0, 1)

        l_ld.addWidget(QLabel("Radial Ice Accretion (mm):"), 0, 2)
        self.sp_ice = QDoubleSpinBox()
        self.sp_ice.setRange(0.0, 50.0)
        self.sp_ice.setValue(self.params.radial_ice_thk_mm)
        l_ld.addWidget(self.sp_ice, 0, 3)

        l_ld.addWidget(QLabel("Top Antenna Drag Area (m2):"), 1, 0)
        self.sp_antenna_area = QDoubleSpinBox()
        self.sp_antenna_area.setRange(0.5, 25.0)
        self.sp_antenna_area.setValue(self.params.top_antenna_drag_area_m2)
        l_ld.addWidget(self.sp_antenna_area, 1, 1)

        self.chk_ladder = QCheckBox("Internal Fall-Arrest Climber Ladder")
        self.chk_ladder.setChecked(self.params.has_climbing_ladder)
        l_ld.addWidget(self.chk_ladder, 1, 2)

        self.tabs.addTab(tab_loads, "Wind & Ice Demands")

        # --- Tab 4: TIA-222-H & EN 1993-3-1 Report ---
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

        self.tabs.addTab(tab_rep, "TIA-222-H Report")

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
        self.sp_height.valueChanged.connect(self._recalculate)
        self.sp_face_w.valueChanged.connect(self._recalculate)
        self.cb_cross_sect.currentIndexChanged.connect(self._recalculate)
        self.cb_leg_type.currentIndexChanged.connect(self._recalculate)
        self.sp_leg_dia.valueChanged.connect(self._recalculate)
        self.sp_bay_h.valueChanged.connect(self._recalculate)
        self.sp_fy.valueChanged.connect(self._recalculate)
        self.sp_num_levels.valueChanged.connect(self._recalculate)
        self.sp_anch_radius.valueChanged.connect(self._recalculate)
        self.sp_cable_dia.valueChanged.connect(self._recalculate)
        self.sp_cable_uts.valueChanged.connect(self._recalculate)
        self.sp_pretension_pct.valueChanged.connect(self._recalculate)
        self.chk_turnbuckles.toggled.connect(self._recalculate)
        self.sp_tb_size.valueChanged.connect(self._recalculate)
        self.sp_wind.valueChanged.connect(self._recalculate)
        self.sp_ice.valueChanged.connect(self._recalculate)
        self.sp_antenna_area.valueChanged.connect(self._recalculate)
        self.chk_ladder.toggled.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.mast_total_height_m = self.sp_height.value()
        self.params.mast_face_width_m = self.sp_face_w.value()
        self.params.mast_cross_section = self.cb_cross_sect.currentData()
        self.params.leg_type = self.cb_leg_type.currentData()
        self.params.leg_diameter_mm = self.sp_leg_dia.value()
        self.params.panel_bay_height_m = self.sp_bay_h.value()
        self.params.steel_yield_mpa = self.sp_fy.value()
        self.params.num_guy_levels = self.sp_num_levels.value()
        self.params.guy_anchor_radius_m = self.sp_anch_radius.value()
        self.params.guy_cable_dia_mm = self.sp_cable_dia.value()
        self.params.guy_cable_uts_kn = self.sp_cable_uts.value()
        self.params.initial_tension_pct_uts = self.sp_pretension_pct.value()
        self.params.has_turnbuckles = self.chk_turnbuckles.isChecked()
        self.params.turnbuckle_thread_dia_mm = self.sp_tb_size.value()
        self.params.basic_wind_speed_m_s = self.sp_wind.value()
        self.params.radial_ice_thk_mm = self.sp_ice.value()
        self.params.top_antenna_drag_area_m2 = self.sp_antenna_area.value()
        self.params.has_climbing_ladder = self.chk_ladder.isChecked()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = GuyedMastEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"TOTAL MAST WEIGHT:          {self.report.total_structure_mass_tonnes:.1f} tonnes (Steel: {self.report.mast_steel_mass_tonnes:.1f} t, Cables: {self.report.guy_cables_total_mass_tonnes:.2f} t)\n"
            f"INITIAL CABLE PRETENSION:   T_0 = {self.report.initial_pretension_kn:.1f} kN ({self.params.initial_tension_pct_uts:.1f}% UTS)\n"
            f"MAX WINDWARD CABLE TENSION: T_max = {self.report.max_windward_cable_tension_kn:.1f} kN <= {self.params.guy_cable_uts_kn/2.0:.1f} kN (FOS = {self.report.cable_factor_of_safety:.2f} >= 2.00, {'PASS' if self.report.cable_tension_ok else 'FAIL'})\n"
            f"MIN LEEWARD CABLE TENSION:  T_min = {self.report.min_leeward_cable_tension_kn:.1f} kN (Slack Prevention)\n"
            f"MAST TOTAL AXIAL FORCE:     N_Ed = {self.report.total_mast_axial_load_kn:.1f} kN (Cables: {self.report.cable_vertical_reaction_kn:.1f} kN, Grav+Ice: {self.report.gravity_and_ice_load_kn:.1f} kN)\n"
            f"CORNER LEG COMPRESSION:     {self.report.leg_axial_compression_kn:.1f} kN / {self.report.leg_design_capacity_kn:.1f} kN (Cap, {'PASS' if self.report.leg_buckling_ok else 'FAIL'})\n"
            f"TOP MAST LATERAL SWAY:      {self.report.top_mast_lateral_sway_mm:.1f} mm <= {self.report.allowable_lateral_sway_mm:.1f} mm (H/100 Telecom Limit, {'PASS' if self.report.lateral_sway_ok else 'FAIL'})\n"
            f"TURNBUCKLE PROOF CAPACITY:  {self.report.turnbuckle_proof_load_kn:.1f} kN >= {self.report.max_windward_cable_tension_kn:.1f} kN ({'PASS' if self.report.turnbuckle_stress_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.guyed_mast_applied.emit({
            "name": self.params.name,
            "height_m": self.params.mast_total_height_m,
            "anchor_radius_m": self.params.guy_anchor_radius_m,
            "num_guy_levels": self.params.num_guy_levels,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
