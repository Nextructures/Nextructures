"""
gui/dialogs/subsea_eprs_repair_clamp_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Subsea Pipeline Emergency Repair
System (EPRS) Mechanical Structural Clamp & Hydraulic Gripper (Tekla Component 1058).
Keyboard Shortcut: Ctrl+Alt+Shift+5
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QGroupBox, QFormLayout, QLabel, QDoubleSpinBox, QSpinBox,
    QComboBox, QPushButton
)

from core.subsea_eprs_repair_clamp_engine import (
    SubseaEprsRepairClampParameters, SubseaEprsRepairClampReport,
    SubseaEprsRepairClampEngine, EprsClampSealingPattern
)


class SubseaEprsRepairClampPreviewWidget(QWidget):
    """2D Live CAD preview canvas for Subsea EPRS Repair Clamp (Component 1058)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = SubseaEprsRepairClampParameters()
        self.engine = SubseaEprsRepairClampEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: SubseaEprsRepairClampParameters, report: SubseaEprsRepairClampReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Seabed Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.48
        cy = h * 0.52

        # Grid lines
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 6500.0, h / 4500.0)

        # 1. Soft-Landing Mudmat Frame
        mat_w = self.params.mudmat_length_mm * scale
        mat_h = self.params.mudmat_height_mm * scale * 0.4
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.setBrush(QBrush(QColor(71, 85, 105, 50)))
        painter.drawRect(QRectF(cx - mat_w * 0.5, cy + 30.0, mat_w, mat_h))

        # 2. Parent Pipeline Running Through Clamp
        pipe_w = w * 0.95
        pipe_h = self.params.pipeline_od_mm * scale
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(56, 189, 248, 60)))
        painter.drawRect(QRectF(cx - pipe_w * 0.5, cy - pipe_h * 0.5, pipe_w, pipe_h))

        # 3. Forged Clamp Body Shell Outer Profile
        body_l = self.params.clamp_body_length_mm * scale
        body_od = self.params.clamp_body_od_mm * scale
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 130)))
        painter.drawRoundedRect(QRectF(cx - body_l * 0.5, cy - body_od * 0.5, body_l, body_od), 6.0, 6.0)

        # 4. Entry Guide Nose Cones
        nose_l = 450.0 * scale
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor(100, 116, 139, 100)))
        # Left nose cone
        painter.drawPolygon([
            QPointF(cx - body_l * 0.5, cy - body_od * 0.5),
            QPointF(cx - body_l * 0.5 - nose_l, cy - pipe_h * 0.6),
            QPointF(cx - body_l * 0.5 - nose_l, cy + pipe_h * 0.6),
            QPointF(cx - body_l * 0.5, cy + body_od * 0.5),
        ])
        # Right nose cone
        painter.drawPolygon([
            QPointF(cx + body_l * 0.5, cy - body_od * 0.5),
            QPointF(cx + body_l * 0.5 + nose_l, cy - pipe_h * 0.6),
            QPointF(cx + body_l * 0.5 + nose_l, cy + pipe_h * 0.6),
            QPointF(cx + body_l * 0.5, cy + body_od * 0.5),
        ])

        # 5. Elastomeric Seal Rings
        seal_w = self.params.seal_width_mm * scale * 2.0
        seal_h = body_od * 0.8
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor(16, 185, 129, 200)))
        # Left & Right seal rings
        painter.drawRect(QRectF(cx - body_l * 0.35, cy - seal_h * 0.5, seal_w, seal_h))
        painter.drawRect(QRectF(cx + body_l * 0.35 - seal_w, cy - seal_h * 0.5, seal_w, seal_h))

        # 6. Collet Gripper Segments
        collet_w = 400.0 * scale
        painter.setPen(QPen(QColor("#e11d48"), 2))
        painter.setBrush(QBrush(QColor(225, 29, 72, 180)))
        painter.drawRect(QRectF(cx - collet_w * 0.5, cy - pipe_h * 0.7, collet_w, pipe_h * 1.4))

        # 7. Clamping Stud Bolts
        painter.setPen(QPen(QColor("#f8fafc"), 2))
        painter.setBrush(QBrush(QColor("#e2e8f0")))
        bolt_spacing = body_l / (self.params.bolt_count / 2.0 + 1)
        for i in range(int(self.params.bolt_count / 2.0)):
            bx = cx - body_l * 0.5 + bolt_spacing * (i + 1)
            painter.drawRect(QRectF(bx - 3.0, cy - body_od * 0.5 - 12.0, 6.0, 24.0))
            painter.drawRect(QRectF(bx - 3.0, cy + body_od * 0.5 - 12.0, 6.0, 24.0))

        # 8. Hydraulic Actuation Hinge Cylinders
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11, 200)))
        cyl_w = 450.0 * scale
        cyl_h = 180.0 * scale
        painter.drawRect(QRectF(cx - cyl_w * 0.5, cy - body_od * 0.65, cyl_w, cyl_h))

        # 9. ROV Hot-Stab Panel
        painter.setPen(QPen(QColor("#8b5cf6"), 2))
        painter.setBrush(QBrush(QColor(139, 92, 246, 200)))
        painter.drawRect(QRectF(cx + body_l * 0.15, cy - body_od * 0.8, 60.0 * scale * 4.0, 40.0 * scale * 3.0))

        # Engineering Dimensions & Status Overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(12, 20, f"Subsea EPRS Clamp 1058 -- Pipeline \u00d8{self.params.pipeline_od_mm:.0f}mm (P={self.params.design_pressure_mpa:.1f}MPa)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Shell Hoop: {self.report.clamp_shell_hoop_stress_mpa:.1f} MPa | Seal Contact: {self.report.seal_contact_pressure_mpa:.1f} MPa")
        painter.drawText(12, 54, f"Collet Grip: {self.report.collet_axial_retention_capacity_kn:.0f} kN | Stud Stress: {self.report.bolt_tensile_stress_mpa:.1f} MPa")

        # Status badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 110, 10, 95, 26), 4.0, 4.0)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 110, 10, 95, 26), Qt.AlignmentFlag.AlignCenter, f"{self.report.status} ({self.report.overall_utilization*100:.0f}%)")


class SubseaEprsRepairClampDialog(QDialog):
    """Tekla Structures interactive dialog for Subsea EPRS Repair Clamp (Component 1058)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    eprs_applied = Signal(object)
    clamp_applied = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SubseaEprsRepairClampParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Pipeline Emergency Repair System (EPRS) Clamp (1058)")
        self.resize(760, 680)
        self.params = params or SubseaEprsRepairClampParameters()
        self.engine = SubseaEprsRepairClampEngine(self.params)
        self.report = self.engine.calculate()

        self._updating = True
        self._init_ui()
        self._sync_inputs_from_params()
        self._updating = False
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        self.preview_widget = SubseaEprsRepairClampPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget(self)

        # Tab 1: Pipeline & Clamp Shell
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.cb_pattern = QComboBox()
        for pat in EprsClampSealingPattern:
            self.cb_pattern.addItem(pat.value.replace("_", " ").title(), pat)
        self.cb_pattern.currentIndexChanged.connect(self._on_input_changed)
        form_geom.addRow("Sealing Pattern:", self.cb_pattern)

        self.sb_pipe_od = QDoubleSpinBox()
        self.sb_pipe_od.setRange(100.0, 2000.0)
        self.sb_pipe_od.setSuffix(" mm")
        self.sb_pipe_od.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Pipeline Outer Diameter:", self.sb_pipe_od)

        self.sb_pipe_wt = QDoubleSpinBox()
        self.sb_pipe_wt.setRange(5.0, 80.0)
        self.sb_pipe_wt.setSuffix(" mm")
        self.sb_pipe_wt.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Pipeline Wall Thickness:", self.sb_pipe_wt)

        self.sb_body_len = QDoubleSpinBox()
        self.sb_body_len.setRange(1000.0, 10000.0)
        self.sb_body_len.setSuffix(" mm")
        self.sb_body_len.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Clamp Body Length:", self.sb_body_len)

        self.sb_body_od = QDoubleSpinBox()
        self.sb_body_od.setRange(300.0, 3000.0)
        self.sb_body_od.setSuffix(" mm")
        self.sb_body_od.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Clamp Shell Outer Diameter:", self.sb_body_od)

        self.sb_shell_thk = QDoubleSpinBox()
        self.sb_shell_thk.setRange(15.0, 200.0)
        self.sb_shell_thk.setSuffix(" mm")
        self.sb_shell_thk.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Forged Shell Thickness:", self.sb_shell_thk)

        self.tabs.addTab(tab_geom, "Pipeline & Shell")

        # Tab 2: Seal & Collet Gripper
        tab_seal = QWidget()
        form_seal = QFormLayout(tab_seal)

        self.sb_seal_width = QDoubleSpinBox()
        self.sb_seal_width.setRange(20.0, 250.0)
        self.sb_seal_width.setSuffix(" mm")
        self.sb_seal_width.valueChanged.connect(self._on_input_changed)
        form_seal.addRow("Elastomer Seal Width:", self.sb_seal_width)

        self.sb_seal_thk = QDoubleSpinBox()
        self.sb_seal_thk.setRange(10.0, 80.0)
        self.sb_seal_thk.setSuffix(" mm")
        self.sb_seal_thk.valueChanged.connect(self._on_input_changed)
        form_seal.addRow("Elastomer Seal Radial Thk:", self.sb_seal_thk)

        self.sb_collet_teeth = QSpinBox()
        self.sb_collet_teeth.setRange(8, 64)
        self.sb_collet_teeth.valueChanged.connect(self._on_input_changed)
        form_seal.addRow("Collet Gripper Segments Count:", self.sb_collet_teeth)

        self.sb_collet_angle = QDoubleSpinBox()
        self.sb_collet_angle.setRange(5.0, 30.0)
        self.sb_collet_angle.setSuffix(" \u00b0")
        self.sb_collet_angle.valueChanged.connect(self._on_input_changed)
        form_seal.addRow("Collet Self-Locking Wedge Angle:", self.sb_collet_angle)

        self.sb_cyl_count = QSpinBox()
        self.sb_cyl_count.setRange(2, 12)
        self.sb_cyl_count.valueChanged.connect(self._on_input_changed)
        form_seal.addRow("Hydraulic Hinge Cylinders:", self.sb_cyl_count)

        self.sb_cyl_bore = QDoubleSpinBox()
        self.sb_cyl_bore.setRange(80.0, 400.0)
        self.sb_cyl_bore.setSuffix(" mm")
        self.sb_cyl_bore.valueChanged.connect(self._on_input_changed)
        form_seal.addRow("Cylinder Bore Diameter:", self.sb_cyl_bore)

        self.tabs.addTab(tab_seal, "Seal & Gripper")

        # Tab 3: Loads & Bolting
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.sb_pressure = QDoubleSpinBox()
        self.sb_pressure.setRange(1.0, 70.0)
        self.sb_pressure.setSuffix(" MPa")
        self.sb_pressure.valueChanged.connect(self._on_input_changed)
        form_loads.addRow("Design Internal Pressure:", self.sb_pressure)

        self.sb_axial_force = QDoubleSpinBox()
        self.sb_axial_force.setRange(100.0, 10000.0)
        self.sb_axial_force.setSuffix(" kN")
        self.sb_axial_force.valueChanged.connect(self._on_input_changed)
        form_loads.addRow("Axial Pull-Out Tension Force:", self.sb_axial_force)

        self.sb_bolt_count = QSpinBox()
        self.sb_bolt_count.setRange(8, 48)
        self.sb_bolt_count.valueChanged.connect(self._on_input_changed)
        form_loads.addRow("Clamping Stud Bolts Count:", self.sb_bolt_count)

        self.sb_bolt_dia = QDoubleSpinBox()
        self.sb_bolt_dia.setRange(24.0, 90.0)
        self.sb_bolt_dia.setSuffix(" mm")
        self.sb_bolt_dia.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Bolt Stud Diameter:", self.sb_bolt_dia)

        self.sb_bolt_preload = QDoubleSpinBox()
        self.sb_bolt_preload.setRange(100.0, 2000.0)
        self.sb_bolt_preload.setSuffix(" kN")
        self.sb_bolt_preload.valueChanged.connect(self._on_input_changed)
        form_loads.addRow("Specified Bolt Preload:", self.sb_bolt_preload)

        self.tabs.addTab(tab_loads, "Loads & Bolting")
        main_layout.addWidget(self.tabs)

        # Status & Capacity Display
        self.lbl_status = QLabel()
        self.lbl_status.setStyleSheet("font-weight: bold; padding: 6px; border-radius: 4px;")
        main_layout.addWidget(self.lbl_status)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_create_3d = QPushButton("Create 3D Elements")
        self.btn_create_3d.clicked.connect(self._on_create_clicked)
        btn_layout.addWidget(self.btn_create_3d)

        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+5)")
        self.btn_apply.setDefault(True)
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

    def _sync_inputs_from_params(self):
        p = self.params
        idx = self.cb_pattern.findData(p.clamp_pattern)
        if idx >= 0:
            self.cb_pattern.setCurrentIndex(idx)
        self.sb_pipe_od.setValue(p.pipeline_od_mm)
        self.sb_pipe_wt.setValue(p.pipeline_wt_mm)
        self.sb_body_len.setValue(p.clamp_body_length_mm)
        self.sb_body_od.setValue(p.clamp_body_od_mm)
        self.sb_shell_thk.setValue(p.clamp_shell_thk_mm)

        self.sb_seal_width.setValue(p.seal_width_mm)
        self.sb_seal_thk.setValue(p.seal_thk_mm)
        self.sb_collet_teeth.setValue(p.collet_segment_count)
        self.sb_collet_angle.setValue(p.collet_wedge_angle_deg)
        self.sb_cyl_count.setValue(p.hydraulic_cylinder_count)
        self.sb_cyl_bore.setValue(p.hydraulic_cylinder_bore_mm)

        self.sb_pressure.setValue(p.design_pressure_mpa)
        self.sb_axial_force.setValue(p.axial_pull_force_kn)
        self.sb_bolt_count.setValue(p.bolt_count)
        self.sb_bolt_dia.setValue(p.bolt_dia_mm)
        self.sb_bolt_preload.setValue(p.bolt_preload_kn)

    def _on_input_changed(self):
        if getattr(self, "_updating", False):
            return
        p = self.params
        p.clamp_pattern = self.cb_pattern.currentData()
        p.pipeline_od_mm = self.sb_pipe_od.value()
        p.pipeline_wt_mm = self.sb_pipe_wt.value()
        p.clamp_body_length_mm = self.sb_body_len.value()
        p.clamp_body_od_mm = self.sb_body_od.value()
        p.clamp_shell_thk_mm = self.sb_shell_thk.value()

        p.seal_width_mm = self.sb_seal_width.value()
        p.seal_thk_mm = self.sb_seal_thk.value()
        p.collet_segment_count = self.sb_collet_teeth.value()
        p.collet_wedge_angle_deg = self.sb_collet_angle.value()
        p.hydraulic_cylinder_count = self.sb_cyl_count.value()
        p.hydraulic_cylinder_bore_mm = self.sb_cyl_bore.value()

        p.design_pressure_mpa = self.sb_pressure.value()
        p.axial_pull_force_kn = self.sb_axial_force.value()
        p.bolt_count = self.sb_bolt_count.value()
        p.bolt_dia_mm = self.sb_bolt_dia.value()
        p.bolt_preload_kn = self.sb_bolt_preload.value()

        self._recalculate()

    def _recalculate(self):
        self.engine = SubseaEprsRepairClampEngine(self.params)
        self.report = self.engine.calculate()
        self.preview_widget.set_data(self.params, self.report)

        r = self.report
        status_txt = (
            f"Status: {r.status} (Max Utilization: {r.overall_utilization*100:.1f}% -- Governing: {r.governing_mode})\n"
            f"Shell Hoop Stress: {r.clamp_shell_hoop_stress_mpa:.1f} MPa (Limit: {r.allowable_shell_hoop_mpa:.1f} MPa) | "
            f"Seal Contact: {r.seal_contact_pressure_mpa:.1f} MPa (Req: {r.required_seal_pressure_mpa:.1f} MPa)\n"
            f"Collet Grip Capacity: {r.collet_axial_retention_capacity_kn:.0f} kN (Req: {r.applied_axial_force_kn*1.5:.0f} kN) | "
            f"Bolt Stress: {r.bolt_tensile_stress_mpa:.1f} MPa"
        )
        self.lbl_status.setText(status_txt)
        bg = "#064e3b" if r.status == "PASS" else "#7f1d1d"
        fg = "#6ee7b7" if r.status == "PASS" else "#fca5a5"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: {fg}; font-weight: bold; padding: 6px; border-radius: 4px;")

    def _on_apply_clicked(self):
        self._recalculate()
        self.applied.emit(self.report)
        self.eprs_applied.emit(self.report)
        self.clamp_applied.emit(self.report)

    def _on_create_clicked(self):
        self._recalculate()
        self.create_elements_requested.emit(self.report)

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
