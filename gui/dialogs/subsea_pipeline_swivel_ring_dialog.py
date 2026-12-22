"""
gui/dialogs/subsea_pipeline_swivel_ring_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Pipeline Dual-Flange
Swivel Misalignment Ring & Tie-In Ball Joint (Tekla Component 1046).
Shortcut: Ctrl+Alt+Shift+M.
"""

import os
import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.subsea_pipeline_swivel_ring_engine import (
    SubseaPipelineSwivelRingParameters, SubseaPipelineSwivelRingReport,
    SubseaPipelineSwivelRingEngine, SwivelRingJointType
)


class SubseaPipelineSwivelRingPreviewWidget(QWidget):
    """
    Real-time 2D CAD cross-section canvas rendering the Subsea Pipeline Swivel Ring assembly,
    welding hub neck, spherical ball seat, rotating swivel flange ring, split retaining collars,
    BX metal seal gasket, and high-strength studs.
    """

    def __init__(self, params: SubseaPipelineSwivelRingParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaPipelineSwivelRingEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaPipelineSwivelRingParameters, report: SubseaPipelineSwivelRingReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.45
        cy = h * 0.52

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        scale = min(
            (w * 0.70) / max(100.0, 900.0),
            (h * 0.65) / max(100.0, p.swivel_ring_od_mm * 1.1)
        )

        d_pipe_px = p.pipe_od_mm * scale
        t_wall_px = p.pipe_wall_thk_mm * scale
        d_in_px = d_pipe_px - 2.0 * t_wall_px
        od_flange_px = p.swivel_ring_od_mm * scale
        t_flange_px = p.swivel_ring_thk_mm * scale
        pcd_px = p.bolt_circle_dia_mm * scale

        # Centerline (pipeline axis)
        painter.setPen(QPen(QColor("#ef4444"), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx - 220), int(cy), int(cx + 220), int(cy))

        # 1. Pipeline Inner Bore / Through Flow Hole (Hatched dark channel)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor("#090d16")))
        painter.drawRect(QRectF(cx - 200, cy - d_in_px / 2.0, 400, d_in_px))

        # 2. Inner Welded Hub Neck Pipe Wall (Top & Bottom)
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        # Top wall
        painter.drawRect(QRectF(cx - 180, cy - d_pipe_px / 2.0, 180, t_wall_px))
        # Bottom wall
        painter.drawRect(QRectF(cx - 180, cy + d_in_px / 2.0, 180, t_wall_px))

        # 3. Spherical Swivel Seat Contour (on hub shoulder)
        seat_r_px = (p.split_retainer_od_mm / 2.0) * scale
        painter.setPen(QPen(QColor("#0ea5e9"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        # Top shoulder
        painter.drawRect(QRectF(cx - 30, cy - seat_r_px, 50, seat_r_px - d_in_px / 2.0))
        # Bottom shoulder
        painter.drawRect(QRectF(cx - 30, cy + d_in_px / 2.0, 50, seat_r_px - d_in_px / 2.0))

        # 4. Outer Rotating Swivel Flange Ring (Top and Bottom halves)
        flange_half_h_px = (od_flange_px - p.split_retainer_od_mm * scale) / 2.0
        painter.setPen(QPen(QColor("#0284c7"), 2.5))
        painter.setBrush(QBrush(QColor(2, 132, 199, 180)))
        # Top flange chunk
        painter.drawRect(QRectF(cx + 20, cy - od_flange_px / 2.0, t_flange_px, flange_half_h_px))
        # Bottom flange chunk
        painter.drawRect(QRectF(cx + 20, cy + od_flange_px / 2.0 - flange_half_h_px, t_flange_px, flange_half_h_px))

        # 5. Mating Companion Welding Neck Flange (Facing the Swivel Ring)
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.setBrush(QBrush(QColor(71, 85, 105, 180)))
        comp_x = cx + 20 + t_flange_px + 10.0
        painter.drawRect(QRectF(comp_x, cy - od_flange_px / 2.0, t_flange_px * 0.85, flange_half_h_px))
        painter.drawRect(QRectF(comp_x, cy + od_flange_px / 2.0 - flange_half_h_px, t_flange_px * 0.85, flange_half_h_px))

        # 6. High-Pressure Metal Seal Ring (BX-158) in Recessed Gasket Groove
        gasket_w_px = 16.0
        gasket_h_px = 24.0
        gasket_x = cx + 20 + t_flange_px + 2.0
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawRect(QRectF(gasket_x, cy - (d_pipe_px / 2.0 + 15), gasket_w_px, gasket_h_px))
        painter.drawRect(QRectF(gasket_x, cy + (d_pipe_px / 2.0 - 5), gasket_w_px, gasket_h_px))

        # 7. Stud Bolt & Heavy Hex Nut Lines (Top & Bottom PCD)
        bolt_d_px = p.bolt_dia_mm * scale * 1.2
        stud_l_px = t_flange_px * 2.3
        bolt_start_x = cx + 10
        painter.setPen(QPen(QColor("#e2e8f0"), 2))
        painter.setBrush(QBrush(QColor("#f8fafc")))
        # Top stud
        painter.drawRect(QRectF(bolt_start_x, cy - pcd_px / 2.0 - bolt_d_px / 2.0, stud_l_px, bolt_d_px))
        # Bottom stud
        painter.drawRect(QRectF(bolt_start_x, cy + pcd_px / 2.0 - bolt_d_px / 2.0, stud_l_px, bolt_d_px))

        # 8. Angular Misalignment Cone Lines (Showing 3.5 deg Articulation)
        painter.setPen(QPen(QColor("#10b981"), 1.5, Qt.PenStyle.DashLine))
        misalign_len = 180.0
        ang_rad = math.radians(p.max_misalignment_deg)
        painter.drawLine(int(cx), int(cy), int(cx - misalign_len * math.cos(ang_rad)), int(cy - misalign_len * math.sin(ang_rad)))
        painter.drawLine(int(cx), int(cy), int(cx - misalign_len * math.cos(ang_rad)), int(cy + misalign_len * math.sin(ang_rad)))

        # 9. ROV Guide Pin Stub & Hydrotest Port
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRect(QRectF(cx + 20 + t_flange_px / 2.0 - 8, cy - od_flange_px / 2.0 - 24, 16, 24))

        # Dimension / Info HUD
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(16, 26, "Subsea Pipeline Swivel Ring & Ball Joint (Tekla 1046)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(16, 44, f"ASME B31.8 / API 17D / DNV-ST-F101 | 16\" Sch ({p.pipe_od_mm:.1f}x{p.pipe_wall_thk_mm:.1f}mm {p.steel_grade})")
        painter.drawText(16, 60, f"Design Pressure: {p.design_pressure_mpa:.1f} MPa ({p.design_pressure_mpa * 10:.0f} bar) | Deflection \u00b1{p.max_misalignment_deg}\u00b0")
        painter.drawText(16, 76, f"Flange OD \u00d8{p.swivel_ring_od_mm:.0f}mm | {p.bolt_count}x M{p.bolt_dia_mm:.0f} Studs ({p.bolt_steel_grade})")

        # Result badge
        status_bg = QColor("#15803d") if r.status == "PASS" else QColor("#b91c1c")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(status_bg))
        painter.drawRoundedRect(QRectF(w - 180, 16, 164, 48), 6, 6)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(int(w - 170), 34, f"{r.status}: Util {r.overall_utilization:.3f}")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(int(w - 170), 52, f"Gov: {r.governing_mode[:14]}")


class SubseaPipelineSwivelRingDialog(QDialog):
    """
    Parametric dialog for Subsea Pipeline Swivel Ring & Tie-In Ball Joint (Tekla Component 1046).
    Shortcut: Ctrl+Alt+Shift+M.
    """
    swivel_ring_applied = Signal(dict)

    def __init__(self, target_obj=None, parent=None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = SubseaPipelineSwivelRingParameters()
        self._updating = False

        self.setWindowTitle("Subsea Pipeline Swivel Ring (Component 1046)")
        self.resize(1020, 680)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        # Left panel: Input controls
        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Pipe & Flange Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_joint = QComboBox()
        for t in SwivelRingJointType:
            self.combo_joint.addItem(t.value.replace("_", " ").title(), t)
        self.combo_joint.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Swivel Joint Type:", self.combo_joint)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(200.0, 1000.0)
        self.spin_pipe_od.setSuffix(" mm")
        self.spin_pipe_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Pipe Nominal OD:", self.spin_pipe_od)

        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(12.0, 65.0)
        self.spin_pipe_thk.setSuffix(" mm")
        self.spin_pipe_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Pipe Wall Thickness:", self.spin_pipe_thk)

        self.spin_flange_od = QDoubleSpinBox()
        self.spin_flange_od.setRange(500.0, 1600.0)
        self.spin_flange_od.setSuffix(" mm")
        self.spin_flange_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Swivel Flange OD:", self.spin_flange_od)

        self.spin_flange_thk = QDoubleSpinBox()
        self.spin_flange_thk.setRange(70.0, 300.0)
        self.spin_flange_thk.setSuffix(" mm")
        self.spin_flange_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Swivel Flange Thk:", self.spin_flange_thk)

        self.spin_ball_r = QDoubleSpinBox()
        self.spin_ball_r.setRange(250.0, 800.0)
        self.spin_ball_r.setSuffix(" mm")
        self.spin_ball_r.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Spherical Ball Radius:", self.spin_ball_r)

        self.spin_misalign = QDoubleSpinBox()
        self.spin_misalign.setRange(1.0, 10.0)
        self.spin_misalign.setSuffix(" deg")
        self.spin_misalign.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Max Deflection Angle:", self.spin_misalign)

        self.tabs.addTab(tab_geom, "Pipe & Flange")

        # Tab 2: Pressure, Studs & Loads
        tab_load = QWidget()
        form_load = QFormLayout(tab_load)

        self.spin_press = QDoubleSpinBox()
        self.spin_press.setRange(5.0, 60.0)
        self.spin_press.setSuffix(" MPa")
        self.spin_press.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Design Pressure:", self.spin_press)

        self.spin_bolt_pcd = QDoubleSpinBox()
        self.spin_bolt_pcd.setRange(400.0, 1400.0)
        self.spin_bolt_pcd.setSuffix(" mm")
        self.spin_bolt_pcd.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Bolt Circle PCD:", self.spin_bolt_pcd)

        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(24.0, 80.0)
        self.spin_bolt_dia.setSuffix(" mm")
        self.spin_bolt_dia.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Stud Bolt Dia:", self.spin_bolt_dia)

        self.spin_bolt_count = QSpinBox()
        self.spin_bolt_count.setRange(8, 36)
        self.spin_bolt_count.setSingleStep(2)
        self.spin_bolt_count.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Stud Bolt Count:", self.spin_bolt_count)

        self.spin_bending = QDoubleSpinBox()
        self.spin_bending.setRange(50.0, 1500.0)
        self.spin_bending.setSuffix(" kNm")
        self.spin_bending.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Tie-In Bending Moment:", self.spin_bending)

        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(100.0, 3000.0)
        self.spin_tension.setSuffix(" kN")
        self.spin_tension.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Axial Tension Force:", self.spin_tension)

        self.tabs.addTab(tab_load, "Pressure & Bolts")
        left_panel.addWidget(self.tabs)

        # Status and Action Buttons
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+M)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        # Right panel: 2D Live Preview Canvas
        self.preview = SubseaPipelineSwivelRingPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_joint.findData(p.joint_type)
        if idx >= 0:
            self.combo_joint.setCurrentIndex(idx)
        self.spin_pipe_od.setValue(p.pipe_od_mm)
        self.spin_pipe_thk.setValue(p.pipe_wall_thk_mm)
        self.spin_flange_od.setValue(p.swivel_ring_od_mm)
        self.spin_flange_thk.setValue(p.swivel_ring_thk_mm)
        self.spin_ball_r.setValue(p.hub_spherical_radius_mm)
        self.spin_misalign.setValue(p.max_misalignment_deg)
        self.spin_press.setValue(p.design_pressure_mpa)
        self.spin_bolt_pcd.setValue(p.bolt_circle_dia_mm)
        self.spin_bolt_dia.setValue(p.bolt_dia_mm)
        self.spin_bolt_count.setValue(p.bolt_count)
        self.spin_bending.setValue(p.external_bending_knm)
        self.spin_tension.setValue(p.axial_tension_kn)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.joint_type = self.combo_joint.currentData()
        p.pipe_od_mm = self.spin_pipe_od.value()
        p.pipe_wall_thk_mm = self.spin_pipe_thk.value()
        p.swivel_ring_od_mm = self.spin_flange_od.value()
        p.swivel_ring_thk_mm = self.spin_flange_thk.value()
        p.hub_spherical_radius_mm = self.spin_ball_r.value()
        p.max_misalignment_deg = self.spin_misalign.value()
        p.design_pressure_mpa = self.spin_press.value()
        p.bolt_circle_dia_mm = self.spin_bolt_pcd.value()
        p.bolt_dia_mm = self.spin_bolt_dia.value()
        p.bolt_count = self.spin_bolt_count.value()
        p.external_bending_knm = self.spin_bending.value()
        p.axial_tension_kn = self.spin_tension.value()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaPipelineSwivelRingEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.swivel_ring_applied.emit({
            "component_type": "SUBSEA_PIPELINE_SWIVEL_RING_1046",
            "macro_number": 1046,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
