"""
gui/dialogs/offshore_davit_crane_pedestal_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Topsides
Heavy Davit Crane Pedestal Foundation & Slewing Ring Adaptor (Tekla Macro S28).
Shortcut: Ctrl+Alt+F4.
"""

import os
import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.offshore_davit_crane_pedestal_engine import (
    OffshoreDavitCranePedestalParameters, OffshoreDavitCranePedestalReport,
    OffshoreDavitCranePedestalEngine, CraneMountingStyle
)


class OffshoreDavitCranePedestalPreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the cylindrical steel pedestal,
    forged slewing bearing flange, internal stiffener diaphragm cone, topsides
    structural deck plate with radial stiffener gussets, and maintenance access ladder.
    """

    def __init__(self, params: OffshoreDavitCranePedestalParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreDavitCranePedestalEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreDavitCranePedestalParameters, report: OffshoreDavitCranePedestalReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.85

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale
        total_h = p.pedestal_height_mm + p.slewing_flange_thk_mm + 500.0
        scale = min((w - 120) / (p.slewing_flange_od_mm + 800.0), (h - 160) / total_h)

        col_w = p.pedestal_od_mm * scale
        col_h = p.pedestal_height_mm * scale
        flg_w = p.slewing_flange_od_mm * scale
        flg_t = p.slewing_flange_thk_mm * scale

        # 1. Topsides Main Deck Plate
        deck_w = (p.slewing_flange_od_mm + 600.0) * scale
        deck_t = 30.0 * scale
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#334155"), 2.0))
        painter.drawRect(QRectF(cx - deck_w / 2.0, cy, deck_w, deck_t))

        # 2. Main Cylindrical Structural Pedestal Column
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#0284c7"), 2.0))
        rect_col = QRectF(cx - col_w / 2.0, cy - col_h, col_w, col_h)
        painter.drawRect(rect_col)

        # Column inner wall lines
        wall_t = p.pedestal_wall_thk_mm * scale
        painter.setPen(QPen(QColor("#475569"), 1.0, Qt.PenStyle.DashLine))
        painter.drawLine(cx - col_w / 2.0 + wall_t, cy - col_h, cx - col_w / 2.0 + wall_t, cy)
        painter.drawLine(cx + col_w / 2.0 - wall_t, cy - col_h, cx + col_w / 2.0 - wall_t, cy)

        # 3. Forged Slewing Bearing Ring Flange (Gold alloy)
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#fbbf24"), 2.0))
        rect_flg = QRectF(cx - flg_w / 2.0, cy - col_h - flg_t, flg_w, flg_t)
        painter.drawRoundedRect(rect_flg, 4.0, 4.0)

        # Bolt holes / studs indicators across flange
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.0))
        b_w = 6.0
        painter.drawRect(QRectF(cx - flg_w * 0.42, cy - col_h - flg_t - 8.0, b_w, flg_t + 16.0))
        painter.drawRect(QRectF(cx + flg_w * 0.42 - b_w, cy - col_h - flg_t - 8.0, b_w, flg_t + 16.0))
        painter.drawRect(QRectF(cx - flg_w * 0.28, cy - col_h - flg_t - 8.0, b_w, flg_t + 16.0))
        painter.drawRect(QRectF(cx + flg_w * 0.28 - b_w, cy - col_h - flg_t - 8.0, b_w, flg_t + 16.0))

        # 4. Internal Diaphragm Stiffener Cone Ring
        painter.setPen(QPen(QColor("#38bdf8"), 1.8, Qt.PenStyle.DotLine))
        painter.drawLine(cx - col_w / 2.0 + wall_t, cy - col_h + 120.0 * scale,
                         cx + col_w / 2.0 - wall_t, cy - col_h + 120.0 * scale)

        # 5. Radial Deck Reinforcement Gusset Brackets
        gusset_w = 400.0 * scale
        gusset_h = 750.0 * scale
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))

        # Left gusset triangle
        poly_left = QPolygonF([
            QPointF(cx - col_w / 2.0, cy),
            QPointF(cx - col_w / 2.0 - gusset_w, cy),
            QPointF(cx - col_w / 2.0, cy - gusset_h)
        ])
        painter.drawPolygon(poly_left)

        # Right gusset triangle
        poly_right = QPolygonF([
            QPointF(cx + col_w / 2.0, cy),
            QPointF(cx + col_w / 2.0 + gusset_w, cy),
            QPointF(cx + col_w / 2.0, cy - gusset_h)
        ])
        painter.drawPolygon(poly_right)

        # 6. External Vertical Maintenance Ladder & Safety Hoop Cage
        ladder_x = cx + col_w / 2.0 + 15.0
        ladder_w = 40.0 * scale
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.5))
        painter.drawRect(QRectF(ladder_x, cy - col_h * 0.85, ladder_w, col_h * 0.85))

        # Ladder rungs
        for ry in range(int(cy - col_h * 0.85), int(cy), 25):
            painter.drawLine(ladder_x, ry, ladder_x + ladder_w, ry)

        # Safety hoop cage arcs
        cage_r = 30.0 * scale
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for ry in range(int(cy - col_h * 0.80), int(cy - 50), 40):
            painter.drawArc(QRectF(ladder_x - 5.0, ry - cage_r, cage_r * 2.0, cage_r * 2.0), -90 * 16, 180 * 16)

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Offshore Davit Crane Pedestal Foundation (Tekla S28)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"Crane SWL: {p.crane_swl_tonnes:.1f} t @ {p.crane_max_radius_m:.1f} m (DAF={p.dynamic_factor_da:.2f}) | Overturning Moment: {r.overturning_moment_knm:.1f} kN.m")
        painter.drawText(20, 64, f"Peak Bolt Tension: {r.max_slewing_bolt_tension_kn:.1f} kN | Bolt Stress: {r.bolt_tensile_stress_mpa:.1f} MPa (Util: {r.bolt_tensile_utilization:.3f})")
        painter.drawText(20, 80, f"Pedestal Bending: {r.pedestal_bending_stress_mpa:.1f} MPa (Util: {r.pedestal_stress_utilization:.3f}) | Deck Gusset Shear: {r.deck_gusset_shear_stress_mpa:.1f} MPa (Util: {r.deck_gusset_utilization:.3f})")
        painter.drawText(20, 96, f"Pedestal: CHS \u00d8{p.pedestal_od_mm:.0f}x{p.pedestal_wall_thk_mm:.0f} mm (H={p.pedestal_height_mm:.0f} mm) | Slewing Flange: \u00d8{p.slewing_flange_od_mm:.0f}x{p.slewing_flange_thk_mm:.0f} mm ({p.slewing_bolt_count}x M{p.slewing_bolt_dia_mm:.0f})")

        # Status badge
        is_pass = r.status == "PASS"
        badge_color = QColor("#16a34a") if is_pass else QColor("#dc2626")
        painter.setBrush(QBrush(badge_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 110, 16, 90, 26), 4.0, 4.0)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_txt = f"{r.status} {r.overall_utilization:.2f}"
        painter.drawText(QRectF(w - 110, 16, 90, 26), Qt.AlignmentFlag.AlignCenter, status_txt)


class OffshoreDavitCranePedestalDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Offshore Davit Crane Pedestal S28."""

    pedestal_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = OffshoreDavitCranePedestalParameters()
        self._updating = False

        self.setWindowTitle("Offshore Davit Crane Pedestal Foundation (Tekla S28) - EN 13852-1 / API Spec 2C")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Pedestal & Flange
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_ped_od = QDoubleSpinBox()
        self.spin_ped_od.setRange(800.0, 2500.0)
        self.spin_ped_od.setSuffix(" mm")
        self.spin_ped_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Pedestal Column OD:", self.spin_ped_od)

        self.spin_ped_thk = QDoubleSpinBox()
        self.spin_ped_thk.setRange(14.0, 60.0)
        self.spin_ped_thk.setSuffix(" mm")
        self.spin_ped_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Pedestal Wall Thk:", self.spin_ped_thk)

        self.spin_ped_h = QDoubleSpinBox()
        self.spin_ped_h.setRange(1500.0, 8000.0)
        self.spin_ped_h.setSuffix(" mm")
        self.spin_ped_h.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Pedestal Height:", self.spin_ped_h)

        self.spin_flg_od = QDoubleSpinBox()
        self.spin_flg_od.setRange(1000.0, 3000.0)
        self.spin_flg_od.setSuffix(" mm")
        self.spin_flg_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Slewing Flange OD:", self.spin_flg_od)

        self.spin_flg_thk = QDoubleSpinBox()
        self.spin_flg_thk.setRange(60.0, 200.0)
        self.spin_flg_thk.setSuffix(" mm")
        self.spin_flg_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Slewing Flange Thk:", self.spin_flg_thk)

        self.spin_bolts = QSpinBox()
        self.spin_bolts.setRange(16, 72)
        self.spin_bolts.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Slewing Stud Count:", self.spin_bolts)

        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(24.0, 56.0)
        self.spin_bolt_dia.setSuffix(" mm")
        self.spin_bolt_dia.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Slewing Stud Dia:", self.spin_bolt_dia)

        self.tabs.addTab(tab_geom, "Pedestal & Slewing Flange")

        # Tab 2: Crane Loads & Gussets
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_swl = QDoubleSpinBox()
        self.spin_swl.setRange(2.0, 40.0)
        self.spin_swl.setSuffix(" tonnes")
        self.spin_swl.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Crane Rated SWL:", self.spin_swl)

        self.spin_radius = QDoubleSpinBox()
        self.spin_radius.setRange(5.0, 35.0)
        self.spin_radius.setSuffix(" m")
        self.spin_radius.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Maximum Outreach:", self.spin_radius)

        self.spin_daf = QDoubleSpinBox()
        self.spin_daf.setRange(1.10, 2.50)
        self.spin_daf.setSingleStep(0.05)
        self.spin_daf.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Dynamic Amplification DAF:", self.spin_daf)

        self.spin_gussets = QSpinBox()
        self.spin_gussets.setRange(6, 24)
        self.spin_gussets.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Deck Radial Gussets:", self.spin_gussets)

        self.spin_gusset_thk = QDoubleSpinBox()
        self.spin_gusset_thk.setRange(12.0, 50.0)
        self.spin_gusset_thk.setSuffix(" mm")
        self.spin_gusset_thk.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Gusset Plate Thk:", self.spin_gusset_thk)

        self.tabs.addTab(tab_loads, "Crane Loads & Deck Interface")

        left_panel.addWidget(self.tabs)

        # Summary HUD Group
        grp_results = QGroupBox("EN 13852-1 / API Spec 2C Verification")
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
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+F4)")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 8px;")
        self.btn_apply.clicked.connect(self._on_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)

        h_btn.addWidget(self.btn_apply)
        h_btn.addWidget(self.btn_close)
        left_panel.addLayout(h_btn)

        main_layout.addLayout(left_panel, 1)

        # 2D Live Preview Canvas
        self.preview = OffshoreDavitCranePedestalPreviewWidget(self.params)
        main_layout.addWidget(self.preview, 2)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_ped_od.setValue(p.pedestal_od_mm)
        self.spin_ped_thk.setValue(p.pedestal_wall_thk_mm)
        self.spin_ped_h.setValue(p.pedestal_height_mm)
        self.spin_flg_od.setValue(p.slewing_flange_od_mm)
        self.spin_flg_thk.setValue(p.slewing_flange_thk_mm)
        self.spin_bolts.setValue(p.slewing_bolt_count)
        self.spin_bolt_dia.setValue(p.slewing_bolt_dia_mm)
        self.spin_swl.setValue(p.crane_swl_tonnes)
        self.spin_radius.setValue(p.crane_max_radius_m)
        self.spin_daf.setValue(p.dynamic_factor_da)
        self.spin_gussets.setValue(p.radial_gusset_count)
        self.spin_gusset_thk.setValue(p.radial_gusset_thk_mm)
        self._updating = False

    def _sync_params_from_inputs(self):
        p = self.params
        p.pedestal_od_mm = self.spin_ped_od.value()
        p.pedestal_wall_thk_mm = self.spin_ped_thk.value()
        p.pedestal_height_mm = self.spin_ped_h.value()
        p.slewing_flange_od_mm = self.spin_flg_od.value()
        p.slewing_flange_thk_mm = self.spin_flg_thk.value()
        p.slewing_bolt_count = self.spin_bolts.value()
        p.slewing_bolt_dia_mm = self.spin_bolt_dia.value()
        p.crane_swl_tonnes = self.spin_swl.value()
        p.crane_max_radius_m = self.spin_radius.value()
        p.dynamic_factor_da = self.spin_daf.value()
        p.radial_gusset_count = self.spin_gussets.value()
        p.radial_gusset_thk_mm = self.spin_gusset_thk.value()

    def _on_param_changed(self):
        if self._updating:
            return
        self._sync_params_from_inputs()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreDavitCranePedestalEngine(self.params)
        report = engine.calculate()

        color = "#4ade80" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing: {report.governing_mode} | Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {color};")

        details_txt = (
            f"* Overturning Moment: {report.overturning_moment_knm:.1f} kN.m (Factored Hoist: {report.factored_hoist_load_kn:.1f} kN)\n"
            f"* Max Slewing Bolt Tension: {report.max_slewing_bolt_tension_kn:.1f} kN (Util: {report.bolt_tensile_utilization:.3f})\n"
            f"* Pedestal Bending Stress: {report.pedestal_bending_stress_mpa:.1f} MPa (Util: {report.pedestal_stress_utilization:.3f})\n"
            f"* Deck Gusset Shear: {report.deck_gusset_shear_stress_mpa:.1f} MPa (Util: {report.deck_gusset_utilization:.3f})\n"
            f"* Total Axial Vertical Thrust: {report.total_axial_thrust_kn:.1f} kN"
        )
        self.lbl_details.setText(details_txt)

        self.preview.update_data(self.params, report)

    def _on_apply(self):
        self._sync_params_from_inputs()
        engine = OffshoreDavitCranePedestalEngine(self.params)
        report = engine.calculate()
        self.pedestal_applied.emit({"params": self.params, "report": report})
        self.accept()
