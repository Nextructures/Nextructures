"""
gui/dialogs/subsea_mudmat_retractable_skirt_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Mudmat
Retractable Mud Skirt & Geotechnical Suction Relief Port (Tekla Component 1035).
Shortcut: Ctrl+Alt+F3.
"""

import os
import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.subsea_mudmat_retractable_skirt_engine import (
    SubseaMudmatRetractableSkirtParameters, SubseaMudmatRetractableSkirtReport,
    SubseaMudmatRetractableSkirtEngine, MudmatSkirtArrangement
)


class SubseaMudmatRetractableSkirtPreviewWidget(QWidget):
    """
    Real-time 2D CAD plan canvas rendering the mudmat structural baseplate,
    perimeter blade penetration skirts, internal cruciform suction bulkheads,
    top venting relief ports with ROV butterfly valves, lifting padeyes, and anodes.
    """

    def __init__(self, params: SubseaMudmatRetractableSkirtParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaMudmatRetractableSkirtEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaMudmatRetractableSkirtParameters, report: SubseaMudmatRetractableSkirtReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0 + 30.0

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale
        max_dim = max(p.mudmat_length_mm, p.mudmat_width_mm) + 600.0
        scale = min((w - 80) / max_dim, (h - 140) / max_dim)

        lw = p.mudmat_length_mm * scale
        lh = p.mudmat_width_mm * scale

        # 1. Mudmat Base Deck Plate
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#0284c7"), 2.5))
        rect_deck = QRectF(cx - lw / 2.0, cy - lh / 2.0, lw, lh)
        painter.drawRoundedRect(rect_deck, 6.0, 6.0)

        # 2. Perimeter Blade Skirt Offset Indicator (Dashed blue)
        painter.setPen(QPen(QColor("#38bdf8"), 1.8, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(cx - lw / 2.0 + 6.0, cy - lh / 2.0 + 6.0, lw - 12.0, lh - 12.0))

        # 3. Internal Cruciform Divider Skirts
        if p.compartment_arrangement != MudmatSkirtArrangement.PERIMETER_ONLY:
            painter.setPen(QPen(QColor("#0284c7"), 2.0))
            painter.drawLine(cx - lw / 2.0, cy, cx + lw / 2.0, cy)
            painter.drawLine(cx, cy - lh / 2.0, cx, cy + lh / 2.0)

        # 4. Four Suction Venting Relief Ports and ROV Butterfly Valves
        vr = (p.vent_port_dia_mm / 2.0) * scale
        qx = lw * 0.25
        qy = lh * 0.25
        for vx, vy in [(-qx, -qy), (qx, -qy), (-qx, qy), (qx, qy)]:
            # Vent nozzle circular flange
            painter.setBrush(QBrush(QColor("#475569")))
            painter.setPen(QPen(QColor("#94a3b8"), 1.5))
            painter.drawEllipse(QPointF(cx + vx, cy + vy), vr, vr)

            # Central relief aperture hole
            painter.setBrush(QBrush(QColor("#0f172a")))
            painter.drawEllipse(QPointF(cx + vx, cy + vy), vr * 0.65, vr * 0.65)

            # ROV Quarter-Turn Butterfly Valve Paddle (High-vis yellow)
            painter.setBrush(QBrush(QColor("#eab308")))
            painter.setPen(QPen(QColor("#ca8a04"), 1.2))
            painter.drawRect(QRectF(cx + vx - 10.0, cy + vy - 3.0, 20.0, 6.0))

        # 5. Four Corner Rigging Lifting Padeyes
        pad_size = 28.0 * scale
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        for px, py in [(-lw * 0.44, -lh * 0.44), (lw * 0.44, -lh * 0.44),
                       (-lw * 0.44, lh * 0.44), (lw * 0.44, lh * 0.44)]:
            painter.drawEllipse(QPointF(cx + px, cy + py), pad_size, pad_size)
            painter.setBrush(QBrush(QColor("#0f172a")))
            painter.drawEllipse(QPointF(cx + px, cy + py), pad_size * 0.45, pad_size * 0.45)
            painter.setBrush(QBrush(QColor("#0284c7")))

        # 6. Sacrificial Zinc Anodes
        painter.setBrush(QBrush(QColor("#e2e8f0")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.5))
        anode_w = 40.0 * scale
        anode_h = 25.0 * scale
        painter.drawRect(QRectF(cx - anode_w / 2.0, cy - lh / 2.0 - 15.0, anode_w, anode_h))
        painter.drawRect(QRectF(cx - anode_w / 2.0, cy + lh / 2.0 + 5.0, anode_w, anode_h))

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Subsea Mudmat Retractable Mud Skirt (Tekla 1035)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"Mudmat: {p.mudmat_length_mm:.0f}x{p.mudmat_width_mm:.0f} mm | Skirt Depth: {p.skirt_depth_mm:.0f} mm (t={p.skirt_thk_mm:.0f} mm) | Soil: su = {p.soil_undrained_shear_su_kpa:.1f} kPa")
        painter.drawText(20, 64, f"Penetration Resistance: {r.total_penetration_resistance_kn:.1f} kN (Tip: {r.skirt_tip_resistance_kn:.1f} kN, Side: {r.skirt_side_friction_kn:.1f} kN) | Ballast: {p.ballast_submerged_weight_kn:.1f} kN")
        painter.drawText(20, 80, f"Penetration Ratio: {r.penetration_weight_ratio:.2f}x (Util: {r.penetration_utilization:.3f}) | Vent Differential: {r.vent_differential_head_kpa:.2f} kPa (Util: {r.vent_pressure_utilization:.3f})")
        painter.drawText(20, 96, f"Top Plate Bending: {r.top_plate_bending_stress_mpa:.1f} MPa (Util: {r.plate_bending_utilization:.3f}) | Suction Cells: {p.compartment_arrangement.value}")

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


class SubseaMudmatRetractableSkirtDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Subsea Mudmat Retractable Skirt 1035."""

    skirt_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = SubseaMudmatRetractableSkirtParameters()
        self._updating = False

        self.setWindowTitle("Subsea Mudmat Retractable Mud Skirt (Tekla 1035) - ISO 19901-4 / DNV-RP-C212")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Mudmat & Skirt
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_len = QDoubleSpinBox()
        self.spin_len.setRange(1500.0, 8000.0)
        self.spin_len.setSuffix(" mm")
        self.spin_len.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Mudmat Length:", self.spin_len)

        self.spin_wid = QDoubleSpinBox()
        self.spin_wid.setRange(1200.0, 6000.0)
        self.spin_wid.setSuffix(" mm")
        self.spin_wid.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Mudmat Width:", self.spin_wid)

        self.spin_deck_thk = QDoubleSpinBox()
        self.spin_deck_thk.setRange(12.0, 50.0)
        self.spin_deck_thk.setSuffix(" mm")
        self.spin_deck_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Deck Plate Thk:", self.spin_deck_thk)

        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(500.0, 3000.0)
        self.spin_skirt_d.setSuffix(" mm")
        self.spin_skirt_d.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Blade Skirt Depth:", self.spin_skirt_d)

        self.spin_skirt_thk = QDoubleSpinBox()
        self.spin_skirt_thk.setRange(10.0, 40.0)
        self.spin_skirt_thk.setSuffix(" mm")
        self.spin_skirt_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Skirt Blade Thk:", self.spin_skirt_thk)

        self.combo_arrangement = QComboBox()
        for a in MudmatSkirtArrangement:
            self.combo_arrangement.addItem(a.value, a)
        self.combo_arrangement.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Compartment Grid:", self.combo_arrangement)

        self.tabs.addTab(tab_geom, "Mudmat & Skirt Geometry")

        # Tab 2: Geotechnics & Venting
        tab_geo = QWidget()
        form_geo = QFormLayout(tab_geo)

        self.spin_su = QDoubleSpinBox()
        self.spin_su.setRange(5.0, 80.0)
        self.spin_su.setSuffix(" kPa")
        self.spin_su.valueChanged.connect(self._on_param_changed)
        form_geo.addRow("Undrained Clay Shear su:", self.spin_su)

        self.spin_ballast = QDoubleSpinBox()
        self.spin_ballast.setRange(100.0, 1500.0)
        self.spin_ballast.setSuffix(" kN")
        self.spin_ballast.valueChanged.connect(self._on_param_changed)
        form_geo.addRow("Submerged Ballast Wt:", self.spin_ballast)

        self.spin_vent_count = QSpinBox()
        self.spin_vent_count.setRange(2, 8)
        self.spin_vent_count.valueChanged.connect(self._on_param_changed)
        form_geo.addRow("Suction Vent Ports:", self.spin_vent_count)

        self.spin_vent_dia = QDoubleSpinBox()
        self.spin_vent_dia.setRange(150.0, 450.0)
        self.spin_vent_dia.setSuffix(" mm")
        self.spin_vent_dia.valueChanged.connect(self._on_param_changed)
        form_geo.addRow("Vent Nozzle Dia:", self.spin_vent_dia)

        self.spin_pen_rate = QDoubleSpinBox()
        self.spin_pen_rate.setRange(5.0, 50.0)
        self.spin_pen_rate.setSuffix(" mm/s")
        self.spin_pen_rate.valueChanged.connect(self._on_param_changed)
        form_geo.addRow("Penetration Rate:", self.spin_pen_rate)

        self.tabs.addTab(tab_geo, "Geotechnics & Vent Relief")

        left_panel.addWidget(self.tabs)

        # Summary HUD Group
        grp_results = QGroupBox("ISO 19901-4 Geotechnical Verification")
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
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+F3)")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 8px;")
        self.btn_apply.clicked.connect(self._on_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)

        h_btn.addWidget(self.btn_apply)
        h_btn.addWidget(self.btn_close)
        left_panel.addLayout(h_btn)

        main_layout.addLayout(left_panel, 1)

        # 2D Live Preview Canvas
        self.preview = SubseaMudmatRetractableSkirtPreviewWidget(self.params)
        main_layout.addWidget(self.preview, 2)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_len.setValue(p.mudmat_length_mm)
        self.spin_wid.setValue(p.mudmat_width_mm)
        self.spin_deck_thk.setValue(p.top_plate_thk_mm)
        self.spin_skirt_d.setValue(p.skirt_depth_mm)
        self.spin_skirt_thk.setValue(p.skirt_thk_mm)
        self.spin_su.setValue(p.soil_undrained_shear_su_kpa)
        self.spin_ballast.setValue(p.ballast_submerged_weight_kn)
        self.spin_vent_count.setValue(p.vent_port_count)
        self.spin_vent_dia.setValue(p.vent_port_dia_mm)
        self.spin_pen_rate.setValue(p.penetration_velocity_mm_s)
        idx = self.combo_arrangement.findData(p.compartment_arrangement)
        if idx >= 0:
            self.combo_arrangement.setCurrentIndex(idx)
        self._updating = False

    def _sync_params_from_inputs(self):
        p = self.params
        p.mudmat_length_mm = self.spin_len.value()
        p.mudmat_width_mm = self.spin_wid.value()
        p.top_plate_thk_mm = self.spin_deck_thk.value()
        p.skirt_depth_mm = self.spin_skirt_d.value()
        p.skirt_thk_mm = self.spin_skirt_thk.value()
        p.soil_undrained_shear_su_kpa = self.spin_su.value()
        p.ballast_submerged_weight_kn = self.spin_ballast.value()
        p.vent_port_count = self.spin_vent_count.value()
        p.vent_port_dia_mm = self.spin_vent_dia.value()
        p.penetration_velocity_mm_s = self.spin_pen_rate.value()
        p.compartment_arrangement = self.combo_arrangement.currentData()

    def _on_param_changed(self):
        if self._updating:
            return
        self._sync_params_from_inputs()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaMudmatRetractableSkirtEngine(self.params)
        report = engine.calculate()

        color = "#4ade80" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing: {report.governing_mode} | Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {color};")

        details_txt = (
            f"* Penetration Resistance: {report.total_penetration_resistance_kn:.1f} kN (Util: {report.penetration_utilization:.3f})\n"
            f"* Skirt Tip Bearing: {report.skirt_tip_resistance_kn:.1f} kN | Side Remolded Friction: {report.skirt_side_friction_kn:.1f} kN\n"
            f"* Penetration Gravity Ratio: {report.penetration_weight_ratio:.2f}x\n"
            f"* Vent Relief Suction Head: {report.vent_differential_head_kpa:.2f} kPa (Util: {report.vent_pressure_utilization:.3f})\n"
            f"* Deck Plate Bending: {report.top_plate_bending_stress_mpa:.1f} MPa (Util: {report.plate_bending_utilization:.3f})"
        )
        self.lbl_details.setText(details_txt)

        self.preview.update_data(self.params, report)

    def _on_apply(self):
        self._sync_params_from_inputs()
        engine = SubseaMudmatRetractableSkirtEngine(self.params)
        report = engine.calculate()
        self.skirt_applied.emit({"params": self.params, "report": report})
        self.accept()
