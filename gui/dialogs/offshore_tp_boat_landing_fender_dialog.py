"""
gui/dialogs/offshore_tp_boat_landing_fender_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Wind Transition Piece
External Boat Landing Shock Cell Fender Buffer (Tekla Macro S29).
Shortcut: Ctrl+Alt+F2.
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

from core.offshore_tp_boat_landing_fender_engine import (
    OffshoreTpBoatLandingFenderParameters, OffshoreTpBoatLandingFenderReport,
    OffshoreTpBoatLandingFenderEngine, ShockCellType
)


class OffshoreTpBoatLandingFenderPreviewWidget(QWidget):
    """
    Real-time 2D CAD plan canvas rendering the TP circular shell,
    HE 280 B standoff cantilever brackets, vulcanized rubber shock cell cylinder,
    outer bumper contact post with UHMWPE rubbing pad, and backup safety arrestor chain.
    """

    def __init__(self, params: OffshoreTpBoatLandingFenderParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreTpBoatLandingFenderEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreTpBoatLandingFenderParameters, report: OffshoreTpBoatLandingFenderReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.35
        cy = h / 2.0

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale
        total_depth = 1200.0 + p.fender_cell_height_mm + p.bumper_tube_od_mm
        scale = min((w - 100) / total_depth, (h - 140) / 1400.0)

        # 1. TP Monopile Hull Arc
        painter.setPen(QPen(QColor("#eab308"), 4.0))  # High-vis yellow
        painter.setBrush(Qt.BrushStyle.NoBrush)
        tp_r_draw = 1400.0 * scale
        tp_center_x = cx - tp_r_draw + 40.0
        painter.drawEllipse(QPointF(tp_center_x, cy), tp_r_draw, tp_r_draw)

        # 2. Backing Standoff Girder (HE 280 B)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#475569"), 1.5))
        b_len = 380.0 * scale
        b_h = 240.0 * scale
        rect_bracket = QRectF(cx + 40.0, cy - b_h / 2.0, b_len, b_h)
        painter.drawRect(rect_bracket)

        # 3. Inner Mounting Plate
        mount_x = cx + 40.0 + b_len
        plate_thk = 35.0 * scale
        plate_h = (p.fender_cell_dia_mm * 1.15) * scale
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawRect(QRectF(mount_x, cy - plate_h / 2.0, plate_thk, plate_h))

        # 4. Cylindrical Vulcanized Rubber Shock Cell
        cell_w = p.fender_cell_height_mm * scale
        cell_dia = p.fender_cell_dia_mm * scale
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        painter.drawRoundedRect(QRectF(mount_x + plate_thk, cy - cell_dia / 2.0, cell_w, cell_dia), 6.0, 6.0)

        # Draw rubber internal shear ribs
        painter.setPen(QPen(QColor("#0f172a"), 2.0))
        painter.drawLine(mount_x + plate_thk + cell_w * 0.33, cy - cell_dia / 2.0, mount_x + plate_thk + cell_w * 0.33, cy + cell_dia / 2.0)
        painter.drawLine(mount_x + plate_thk + cell_w * 0.66, cy - cell_dia / 2.0, mount_x + plate_thk + cell_w * 0.66, cy + cell_dia / 2.0)

        # 5. Front Adapter Face Plate
        front_x = mount_x + plate_thk + cell_w
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawRect(QRectF(front_x, cy - plate_h / 2.0, plate_thk, plate_h))

        # 6. Bumper Guide Tubular Post
        post_r = (p.bumper_tube_od_mm / 2.0) * scale
        post_cx = front_x + plate_thk + post_r
        painter.setBrush(QBrush(QColor("#ca8a04")))  # Offshore yellow tubular
        painter.setPen(QPen(QColor("#facc15"), 2.0))
        painter.drawEllipse(QPointF(post_cx, cy), post_r, post_r)

        # 7. UHMW-PE Rubbing Face Pad (Light blue)
        pad_thk = 30.0 * scale
        pad_h = plate_h * 0.90
        painter.setBrush(QBrush(QColor("#38bdf8")))
        painter.setPen(QPen(QColor("#7dd3fc"), 1.5))
        painter.drawRect(QRectF(post_cx + post_r, cy - pad_h / 2.0, pad_thk, pad_h))

        # 8. Grade 80 Safety Backup Arrestor Chain (Dashed curve)
        painter.setPen(QPen(QColor("#94a3b8"), 2.5, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(mount_x, cy - cell_dia * 0.65, cell_w + plate_thk * 2.0, cell_dia * 0.6), 0, 180 * 16)

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "TP Boat Landing Shock Cell Fender (Tekla Macro S29)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"CTV: {p.ctv_displacement_tonnes:.0f} t @ {p.ctv_berthing_velocity_mps:.2f} m/s | Kinetic Energy: {r.berthing_kinetic_energy_kj:.1f} kJ (Util: {r.energy_absorption_utilization:.3f})")
        painter.drawText(20, 64, f"Max Reaction Force: {r.maximum_reaction_force_kn:.1f} kN (Util: {r.reaction_force_utilization:.3f}) | Shear Deflection: {r.shear_deflection_mm:.1f} mm (Util: {r.deflection_utilization:.3f})")
        painter.drawText(20, 80, f"Mounting Bolt Shear: {r.bolt_shear_stress_mpa:.1f} MPa (Util: {r.bolt_shear_utilization:.3f}) | Standoff Bending: {r.bracket_bending_stress_mpa:.1f} MPa (Util: {r.bracket_bending_utilization:.3f})")
        painter.drawText(20, 96, f"Elastomer: {p.rubber_grade} (\u00d8{p.fender_cell_dia_mm:.0f}x{p.fender_cell_height_mm:.0f} mm) | Bumper: \u00d8{p.bumper_tube_od_mm:.1f}x{p.bumper_tube_thk_mm:.0f} mm")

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


class OffshoreTpBoatLandingFenderDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Offshore TP Boat Landing Fender S29."""

    fender_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = OffshoreTpBoatLandingFenderParameters()
        self._updating = False

        self.setWindowTitle("Offshore Wind TP Boat Landing Shock Cell Fender (Tekla S29) - DNV-ST-0126 / PIANC")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Shock Cell & Bumper
        tab_cell = QWidget()
        form_cell = QFormLayout(tab_cell)

        self.combo_type = QComboBox()
        for t in ShockCellType:
            self.combo_type.addItem(t.value, t)
        self.combo_type.currentIndexChanged.connect(self._on_param_changed)
        form_cell.addRow("Cell Style:", self.combo_type)

        self.spin_cell_dia = QDoubleSpinBox()
        self.spin_cell_dia.setRange(300.0, 1200.0)
        self.spin_cell_dia.setSuffix(" mm")
        self.spin_cell_dia.valueChanged.connect(self._on_param_changed)
        form_cell.addRow("Rubber Cell Dia:", self.spin_cell_dia)

        self.spin_cell_h = QDoubleSpinBox()
        self.spin_cell_h.setRange(250.0, 900.0)
        self.spin_cell_h.setSuffix(" mm")
        self.spin_cell_h.valueChanged.connect(self._on_param_changed)
        form_cell.addRow("Cell Axial Depth:", self.spin_cell_h)

        self.spin_bumper_od = QDoubleSpinBox()
        self.spin_bumper_od.setRange(200.0, 600.0)
        self.spin_bumper_od.setSuffix(" mm")
        self.spin_bumper_od.valueChanged.connect(self._on_param_changed)
        form_cell.addRow("Bumper Post OD:", self.spin_bumper_od)

        self.spin_bumper_thk = QDoubleSpinBox()
        self.spin_bumper_thk.setRange(10.0, 40.0)
        self.spin_bumper_thk.setSuffix(" mm")
        self.spin_bumper_thk.valueChanged.connect(self._on_param_changed)
        form_cell.addRow("Bumper Wall Thk:", self.spin_bumper_thk)

        self.tabs.addTab(tab_cell, "Elastomer Cell & Bumper")

        # Tab 2: Vessel & Environment
        tab_vessel = QWidget()
        form_vessel = QFormLayout(tab_vessel)

        self.spin_ctv_disp = QDoubleSpinBox()
        self.spin_ctv_disp.setRange(40.0, 300.0)
        self.spin_ctv_disp.setSuffix(" tonnes")
        self.spin_ctv_disp.valueChanged.connect(self._on_param_changed)
        form_vessel.addRow("CTV Displacement:", self.spin_ctv_disp)

        self.spin_ctv_vel = QDoubleSpinBox()
        self.spin_ctv_vel.setRange(0.20, 1.50)
        self.spin_ctv_vel.setSingleStep(0.05)
        self.spin_ctv_vel.setSuffix(" m/s")
        self.spin_ctv_vel.valueChanged.connect(self._on_param_changed)
        form_vessel.addRow("Berthing Velocity:", self.spin_ctv_vel)

        self.spin_bolts = QSpinBox()
        self.spin_bolts.setRange(6, 24)
        self.spin_bolts.valueChanged.connect(self._on_param_changed)
        form_vessel.addRow("Mounting Bolts:", self.spin_bolts)

        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(24.0, 56.0)
        self.spin_bolt_dia.setSuffix(" mm")
        self.spin_bolt_dia.valueChanged.connect(self._on_param_changed)
        form_vessel.addRow("Bolt Stud Dia:", self.spin_bolt_dia)

        self.spin_chain_dia = QDoubleSpinBox()
        self.spin_chain_dia.setRange(18.0, 45.0)
        self.spin_chain_dia.setSuffix(" mm")
        self.spin_chain_dia.valueChanged.connect(self._on_param_changed)
        form_vessel.addRow("Backup Chain Dia:", self.spin_chain_dia)

        self.tabs.addTab(tab_vessel, "Vessel & Mounting")

        left_panel.addWidget(self.tabs)

        # Summary HUD Group
        grp_results = QGroupBox("PIANC / DNV-ST-0126 Verification")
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
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+F2)")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 8px;")
        self.btn_apply.clicked.connect(self._on_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)

        h_btn.addWidget(self.btn_apply)
        h_btn.addWidget(self.btn_close)
        left_panel.addLayout(h_btn)

        main_layout.addLayout(left_panel, 1)

        # 2D Live Preview Canvas
        self.preview = OffshoreTpBoatLandingFenderPreviewWidget(self.params)
        main_layout.addWidget(self.preview, 2)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_cell_dia.setValue(p.fender_cell_dia_mm)
        self.spin_cell_h.setValue(p.fender_cell_height_mm)
        self.spin_bumper_od.setValue(p.bumper_tube_od_mm)
        self.spin_bumper_thk.setValue(p.bumper_tube_thk_mm)
        self.spin_ctv_disp.setValue(p.ctv_displacement_tonnes)
        self.spin_ctv_vel.setValue(p.ctv_berthing_velocity_mps)
        self.spin_bolts.setValue(p.bolt_count)
        self.spin_bolt_dia.setValue(p.bolt_dia_mm)
        self.spin_chain_dia.setValue(p.safety_chain_dia_mm)
        idx = self.combo_type.findData(p.cell_type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self._updating = False

    def _sync_params_from_inputs(self):
        p = self.params
        p.fender_cell_dia_mm = self.spin_cell_dia.value()
        p.fender_cell_height_mm = self.spin_cell_h.value()
        p.bumper_tube_od_mm = self.spin_bumper_od.value()
        p.bumper_tube_thk_mm = self.spin_bumper_thk.value()
        p.ctv_displacement_tonnes = self.spin_ctv_disp.value()
        p.ctv_berthing_velocity_mps = self.spin_ctv_vel.value()
        p.bolt_count = self.spin_bolts.value()
        p.bolt_dia_mm = self.spin_bolt_dia.value()
        p.safety_chain_dia_mm = self.spin_chain_dia.value()
        p.cell_type = self.combo_type.currentData()

    def _on_param_changed(self):
        if self._updating:
            return
        self._sync_params_from_inputs()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreTpBoatLandingFenderEngine(self.params)
        report = engine.calculate()

        color = "#4ade80" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing: {report.governing_mode} | Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {color};")

        details_txt = (
            f"* CTV Berthing Energy: {report.berthing_kinetic_energy_kj:.2f} kJ (Util: {report.energy_absorption_utilization:.3f})\n"
            f"* Max Reaction Force: {report.maximum_reaction_force_kn:.1f} kN (Util: {report.reaction_force_utilization:.3f})\n"
            f"* Shear Deflection: {report.shear_deflection_mm:.1f} mm (Util: {report.deflection_utilization:.3f})\n"
            f"* Mounting Stud Shear: {report.bolt_shear_stress_mpa:.1f} MPa (Util: {report.bolt_shear_utilization:.3f})\n"
            f"* Standoff Girder Bending: {report.bracket_bending_stress_mpa:.1f} MPa (Util: {report.bracket_bending_utilization:.3f})"
        )
        self.lbl_details.setText(details_txt)

        self.preview.update_data(self.params, report)

    def _on_apply(self):
        self._sync_params_from_inputs()
        engine = OffshoreTpBoatLandingFenderEngine(self.params)
        report = engine.calculate()
        self.fender_applied.emit({"params": self.params, "report": report})
        self.accept()
