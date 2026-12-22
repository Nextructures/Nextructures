"""
gui/dialogs/subsea_deh_piggyback_clamp_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Pipeline
Direct Electrical Heating (DEH) Piggyback Cable Guide Clamp (Tekla Component 1036).
Shortcut: Ctrl+Alt+F1.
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

from core.subsea_deh_piggyback_clamp_engine import (
    SubseaDehPiggybackClampParameters, SubseaDehPiggybackClampReport,
    SubseaDehPiggybackClampEngine, ClampFastenerMaterial
)


class SubseaDehPiggybackClampPreviewWidget(QWidget):
    """
    Real-time 2D CAD cross-section canvas rendering the carrier pipeline,
    molded split polyurethane saddle clamp, DEH high-voltage power cable conduit,
    fiber-optic control umbilical, clamping stud fasteners, and zinc bracelet anode.
    """

    def __init__(self, params: SubseaDehPiggybackClampParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaDehPiggybackClampEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaDehPiggybackClampParameters, report: SubseaDehPiggybackClampReport):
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

        # Scale factor
        max_extent = p.pipe_od_mm + p.deh_cable_od_mm + 2.0 * p.clamp_shell_thk_mm + 120.0
        scale = min((w - 80) / max_extent, (h - 140) / max_extent)

        pr = (p.pipe_od_mm / 2.0) * scale
        thk = p.clamp_shell_thk_mm * scale
        deh_r = (p.deh_cable_od_mm / 2.0) * scale
        aux_r = (p.aux_umbilical_od_mm / 2.0) * scale

        # 1. Lower Polyurethane Clamp Half-Shell
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        rect_lower = QRectF(cx - pr - thk, cy - 2.0, 2.0 * (pr + thk), pr + thk + 15.0)
        painter.drawRoundedRect(rect_lower, 8.0, 8.0)

        # 2. Upper Polyurethane Clamp Half-Shell with Piggyback Conduits
        painter.setBrush(QBrush(QColor("#0369a1")))
        rect_upper = QRectF(cx - pr - thk, cy - pr - thk - 2.0 * deh_r - 10.0, 2.0 * (pr + thk), pr + thk + 2.0 * deh_r + 8.0)
        painter.drawRoundedRect(rect_upper, 8.0, 8.0)

        # 3. Main Carrier Flowline Pipe (3LPE Coated)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 2.0))
        painter.drawEllipse(QPointF(cx, cy), pr, pr)

        # Pipe bore inner circle
        inner_r = max(10.0, pr - (p.pipe_wall_thk_mm * scale))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#0f172a"), 1.5))
        painter.drawEllipse(QPointF(cx, cy), inner_r, inner_r)

        # 4. DEH High-Voltage Power Cable (Red Core)
        deh_cx = cx - pr * 0.35
        deh_cy = cy - pr - thk - deh_r
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#fca5a5"), 2.0))
        painter.drawEllipse(QPointF(deh_cx, deh_cy), deh_r, deh_r)

        # DEH copper conductor inner circle
        painter.setBrush(QBrush(QColor("#b91c1c")))
        painter.drawEllipse(QPointF(deh_cx, deh_cy), deh_r * 0.45, deh_r * 0.45)

        # 5. Auxiliary Control Umbilical (Green Core)
        aux_cx = cx + pr * 0.45
        aux_cy = cy - pr - thk - aux_r
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.setPen(QPen(QColor("#6ee7b7"), 1.8))
        painter.drawEllipse(QPointF(aux_cx, aux_cy), aux_r, aux_r)

        # 6. Clamping Studs and Hex Nuts (M24 Super Duplex)
        bolt_x_offset = (pr + thk * 0.5)
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.2))
        bolt_w = max(6.0, p.bolt_dia_mm * scale * 0.5)
        # Left stud
        painter.drawRect(QRectF(cx - bolt_x_offset - bolt_w / 2.0, cy - pr * 0.8, bolt_w, pr * 1.6))
        # Right stud
        painter.drawRect(QRectF(cx + bolt_x_offset - bolt_w / 2.0, cy - pr * 0.8, bolt_w, pr * 1.6))

        # 7. Sacrificial Zinc Anode Block Bottom
        painter.setBrush(QBrush(QColor("#e2e8f0")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.5))
        anode_w = 90.0 * scale
        anode_h = 35.0 * scale
        painter.drawRect(QRectF(cx - anode_w / 2.0, cy + pr + thk + 15.0, anode_w, anode_h))

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Subsea DEH Piggyback Cable Guide Clamp (Tekla 1036)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"Pipe: \u00d8{p.pipe_od_mm:.1f} mm | DEH Cable: \u00d8{p.deh_cable_od_mm:.1f} mm | Aux Umbilical: \u00d8{p.aux_umbilical_od_mm:.1f} mm")
        painter.drawText(20, 64, f"Clamping Force: {r.total_clamping_force_kn:.1f} kN | Slip Resistance: {r.axial_slip_resistance_kn:.1f} kN (Util: {r.axial_slip_utilization:.3f})")
        painter.drawText(20, 80, f"Bolt Tension: {r.bolt_tensile_stress_mpa:.1f} MPa (Util: {r.bolt_tensile_utilization:.3f}) | Hydrodynamic Drag: {r.hydrodynamic_drag_force_kn:.2f} kN")
        painter.drawText(20, 96, f"PU Contact Pressure: {r.pu_contact_pressure_mpa:.2f} MPa (Util: {r.pu_contact_utilization:.3f}) | Fasteners: {p.fastener_material.value}")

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


class SubseaDehPiggybackClampDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Subsea DEH Piggyback Clamp 1036."""

    clamp_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = SubseaDehPiggybackClampParameters()
        self._updating = False

        self.setWindowTitle("Subsea DEH Piggyback Cable Clamp (Tekla 1036) - DNV-ST-F101 / ISO 13628-5")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Pipe & Cables
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(100.0, 800.0)
        self.spin_pipe_od.setSuffix(" mm")
        self.spin_pipe_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Flowline Pipe OD:", self.spin_pipe_od)

        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(8.0, 50.0)
        self.spin_pipe_thk.setSuffix(" mm")
        self.spin_pipe_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Flowline Wall Thk:", self.spin_pipe_thk)

        self.spin_deh_od = QDoubleSpinBox()
        self.spin_deh_od.setRange(40.0, 220.0)
        self.spin_deh_od.setSuffix(" mm")
        self.spin_deh_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("DEH Power Cable OD:", self.spin_deh_od)

        self.spin_aux_od = QDoubleSpinBox()
        self.spin_aux_od.setRange(20.0, 150.0)
        self.spin_aux_od.setSuffix(" mm")
        self.spin_aux_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Aux Control Line OD:", self.spin_aux_od)

        self.spin_clamp_w = QDoubleSpinBox()
        self.spin_clamp_w.setRange(150.0, 600.0)
        self.spin_clamp_w.setSuffix(" mm")
        self.spin_clamp_w.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Clamp Axial Width:", self.spin_clamp_w)

        self.spin_shell_thk = QDoubleSpinBox()
        self.spin_shell_thk.setRange(20.0, 80.0)
        self.spin_shell_thk.setSuffix(" mm")
        self.spin_shell_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Polyurethane Shell Thk:", self.spin_shell_thk)

        self.tabs.addTab(tab_geom, "Pipe & Cable Geometry")

        # Tab 2: Fasteners & Loads
        tab_bolt = QWidget()
        form_bolt = QFormLayout(tab_bolt)

        self.combo_fastener = QComboBox()
        for m in ClampFastenerMaterial:
            self.combo_fastener.addItem(m.value, m)
        self.combo_fastener.currentIndexChanged.connect(self._on_param_changed)
        form_bolt.addRow("Fastener Material:", self.combo_fastener)

        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(16.0, 36.0)
        self.spin_bolt_dia.setSuffix(" mm")
        self.spin_bolt_dia.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("Clamping Stud Dia:", self.spin_bolt_dia)

        self.spin_bolt_preload = QDoubleSpinBox()
        self.spin_bolt_preload.setRange(20.0, 200.0)
        self.spin_bolt_preload.setSuffix(" kN")
        self.spin_bolt_preload.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("Bolt Pre-Tension Load:", self.spin_bolt_preload)

        self.spin_friction = QDoubleSpinBox()
        self.spin_friction.setRange(0.15, 0.60)
        self.spin_friction.setSingleStep(0.02)
        self.spin_friction.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("PU Coating Friction (\u03bc):", self.spin_friction)

        self.spin_current = QDoubleSpinBox()
        self.spin_current.setRange(0.5, 4.0)
        self.spin_current.setSingleStep(0.1)
        self.spin_current.setSuffix(" m/s")
        self.spin_current.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("Hydrodynamic Current:", self.spin_current)

        self.spin_anode_mass = QDoubleSpinBox()
        self.spin_anode_mass.setRange(5.0, 40.0)
        self.spin_anode_mass.setSuffix(" kg")
        self.spin_anode_mass.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("Zinc Anode Mass:", self.spin_anode_mass)

        self.tabs.addTab(tab_bolt, "Fasteners & Environment")

        left_panel.addWidget(self.tabs)

        # Summary HUD Group
        grp_results = QGroupBox("DNV-ST-F101 Engineering Verification")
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
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+F1)")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 8px;")
        self.btn_apply.clicked.connect(self._on_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)

        h_btn.addWidget(self.btn_apply)
        h_btn.addWidget(self.btn_close)
        left_panel.addLayout(h_btn)

        main_layout.addLayout(left_panel, 1)

        # 2D Live Preview Canvas
        self.preview = SubseaDehPiggybackClampPreviewWidget(self.params)
        main_layout.addWidget(self.preview, 2)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_pipe_od.setValue(p.pipe_od_mm)
        self.spin_pipe_thk.setValue(p.pipe_wall_thk_mm)
        self.spin_deh_od.setValue(p.deh_cable_od_mm)
        self.spin_aux_od.setValue(p.aux_umbilical_od_mm)
        self.spin_clamp_w.setValue(p.clamp_axial_width_mm)
        self.spin_shell_thk.setValue(p.clamp_shell_thk_mm)
        self.spin_bolt_dia.setValue(p.bolt_dia_mm)
        self.spin_bolt_preload.setValue(p.bolt_pretension_kn)
        self.spin_friction.setValue(p.pu_friction_coeff)
        self.spin_current.setValue(p.current_velocity_mps)
        self.spin_anode_mass.setValue(p.anode_mass_kg)
        idx = self.combo_fastener.findData(p.fastener_material)
        if idx >= 0:
            self.combo_fastener.setCurrentIndex(idx)
        self._updating = False

    def _sync_params_from_inputs(self):
        p = self.params
        p.pipe_od_mm = self.spin_pipe_od.value()
        p.pipe_wall_thk_mm = self.spin_pipe_thk.value()
        p.deh_cable_od_mm = self.spin_deh_od.value()
        p.aux_umbilical_od_mm = self.spin_aux_od.value()
        p.clamp_axial_width_mm = self.spin_clamp_w.value()
        p.clamp_shell_thk_mm = self.spin_shell_thk.value()
        p.bolt_dia_mm = self.spin_bolt_dia.value()
        p.bolt_pretension_kn = self.spin_bolt_preload.value()
        p.pu_friction_coeff = self.spin_friction.value()
        p.current_velocity_mps = self.spin_current.value()
        p.anode_mass_kg = self.spin_anode_mass.value()
        p.fastener_material = self.combo_fastener.currentData()

    def _on_param_changed(self):
        if self._updating:
            return
        self._sync_params_from_inputs()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaDehPiggybackClampEngine(self.params)
        report = engine.calculate()

        color = "#4ade80" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing: {report.governing_mode} | Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {color};")

        details_txt = (
            f"* Total Clamping Force: {report.total_clamping_force_kn:.1f} kN\n"
            f"* Axial Slip Resistance: {report.axial_slip_resistance_kn:.1f} kN (Util: {report.axial_slip_utilization:.3f})\n"
            f"* Fastener Stud Tension: {report.bolt_tensile_stress_mpa:.1f} MPa (Util: {report.bolt_tensile_utilization:.3f})\n"
            f"* Polyurethane Contact: {report.pu_contact_pressure_mpa:.2f} MPa (Util: {report.pu_contact_utilization:.3f})\n"
            f"* Hydrodynamic Drag Load: {report.hydrodynamic_drag_force_kn:.2f} kN"
        )
        self.lbl_details.setText(details_txt)

        self.preview.update_data(self.params, report)

    def _on_apply(self):
        self._sync_params_from_inputs()
        engine = SubseaDehPiggybackClampEngine(self.params)
        report = engine.calculate()
        self.clamp_applied.emit({"params": self.params, "report": report})
        self.accept()
