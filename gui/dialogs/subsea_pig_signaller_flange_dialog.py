"""
gui/dialogs/subsea_pig_signaller_flange_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Pipeline Intrusive Pig Signaller Branch Nozzle & DBB Valve (Tekla 1032 / Ctrl+Alt+F9).
"""

from typing import Optional
import math
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPaintEvent
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QDoubleSpinBox, QSpinBox, QComboBox,
    QPushButton, QGroupBox, QFormLayout
)

from core.subsea_pig_signaller_flange_engine import (
    SubseaPigSignallerFlangeParameters, SubseaPigSignallerFlangeEngine,
    SubseaPigSignallerFlangeReport, PigSignallerIndicatorType
)


class SubseaPigSignallerFlangePreviewWidget(QWidget):
    """Real-time 2D CAD cross-section & elevation canvas rendering intrusive pig signaller assembly."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[SubseaPigSignallerFlangeParameters] = None
        self.report: Optional[SubseaPigSignallerFlangeReport] = None

    def update_data(self, params: SubseaPigSignallerFlangeParameters, report: SubseaPigSignallerFlangeReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Canvas background (dark modern CAD theme)
        painter.fillRect(0, 0, w, h, QColor("#0f172a"))

        # Grid lines
        painter.setPen(QPen(QColor("#1e293b"), 1.0, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        if not self.params or not self.report:
            painter.setPen(QColor("#94a3b8"))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, "No Parameters Loaded")
            return

        p = self.params
        r = self.report

        cx = w / 2.0
        cy = h * 0.72
        scale = min(w / (p.pipe_od_mm * 1.5), h / (p.branch_standoff_h_mm * 1.7))

        pipe_r_px = (p.pipe_od_mm / 2.0) * scale
        pipe_id_px = ((p.pipe_od_mm / 2.0) - p.pipe_wall_thk_mm) * scale

        # 1. Carrier Pipeline Section
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawEllipse(QPointF(cx, cy), pipe_r_px, pipe_r_px)

        painter.setBrush(QBrush(QColor("#090d16")))
        painter.setPen(QPen(QColor("#334155"), 1.2, Qt.PenStyle.DashLine))
        painter.drawEllipse(QPointF(cx, cy), pipe_id_px, pipe_id_px)

        # 2. Intrusive Trigger Paddle inside bore
        paddle_w = max(6.0, 14.0 * scale)
        paddle_len = p.paddle_intrusion_depth_mm * scale
        paddle_top = cy - pipe_r_px
        painter.setBrush(QBrush(QColor("#f97316")))  # Orange trigger paddle
        painter.setPen(QPen(QColor("#ea580c"), 1.5))
        painter.drawRect(QRectF(cx - paddle_w / 2.0, paddle_top, paddle_w, paddle_len))

        # 3. Weldolet / Sweepolet Branch Boss
        boss_w = max(18.0, (p.branch_bore_dia_mm + 50.0) * scale)
        boss_h = 110.0 * scale
        boss_y = cy - pipe_r_px - boss_h
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        painter.drawRect(QRectF(cx - boss_w / 2.0, boss_y, boss_w, boss_h))

        # 4. DBB Valve Body Block
        valve_w = max(24.0, (p.branch_bore_dia_mm + 90.0) * scale)
        valve_h = 240.0 * scale
        valve_y = boss_y - valve_h
        painter.setBrush(QBrush(QColor("#0284c7")))  # Marine blue valve
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        painter.drawRoundedRect(QRectF(cx - valve_w / 2.0, valve_y, valve_w, valve_h), 3.0, 3.0)

        # 5. ANSI 1500# RTJ Flange
        flg_w = max(32.0, (p.branch_bore_dia_mm + 150.0) * scale)
        flg_h = max(8.0, 48.0 * scale)
        flg_y = valve_y - flg_h
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#94a3b8"), 2.0))
        painter.drawRect(QRectF(cx - flg_w / 2.0, flg_y, flg_w, flg_h))

        # Flange Stud Bolts
        painter.setBrush(QBrush(QColor("#e2e8f0")))
        painter.setPen(QPen(QColor("#ffffff"), 1.0))
        bolt_w = 4.0
        painter.drawRect(QRectF(cx - flg_w * 0.42 - bolt_w / 2.0, flg_y - 4.0, bolt_w, flg_h + 8.0))
        painter.drawRect(QRectF(cx + flg_w * 0.42 - bolt_w / 2.0, flg_y - 4.0, bolt_w, flg_h + 8.0))

        # 6. Upper Pressure Housing Cap
        cap_w = max(16.0, 80.0 * scale)
        cap_h = 120.0 * scale
        cap_y = flg_y - cap_h
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawRoundedRect(QRectF(cx - cap_w / 2.0, cap_y, cap_w, cap_h), 2.0, 2.0)

        # 7. ROV Visual Magnetic Flag Target Indicator
        flag_sz = max(18.0, 70.0 * scale)
        flag_y = cap_y - flag_sz * 0.8
        painter.setBrush(QBrush(QColor("#eab308")))  # Bright yellow
        painter.setPen(QPen(QColor("#ca8a04"), 2.0))
        painter.drawRoundedRect(QRectF(cx + cap_w * 0.3, flag_y, flag_sz, flag_sz * 0.75), 3.0, 3.0)

        # 8. Protective Tubular Roll-Cage Stanchions
        cage_hw = (p.cage_width_mm / 2.0) * scale
        cage_top_y = cap_y - 20.0
        painter.setPen(QPen(QColor("#64748b"), 2.5))
        # Left cage leg
        painter.drawLine(int(cx - cage_hw), int(cy - pipe_r_px * 0.8), int(cx - cage_hw), int(cage_top_y))
        # Right cage leg
        painter.drawLine(int(cx + cage_hw), int(cy - pipe_r_px * 0.8), int(cx + cage_hw), int(cage_top_y))
        # Top protective bumper bar
        painter.drawLine(int(cx - cage_hw - 10), int(cage_top_y), int(cx + cage_hw + 10), int(cage_top_y))

        # 9. Sacrificial Zinc Anode
        anode_w = 24.0 * scale * 1.5
        anode_h = 16.0 * scale * 1.5
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.2))
        painter.drawRect(QRectF(cx + cage_hw - 8.0, cy - pipe_r_px - 40.0, anode_w, anode_h))

        # Technical Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 25, f"Subsea Carrier: OD {p.pipe_od_mm:.0f} mm x {p.pipe_wall_thk_mm:.1f} mm")
        painter.drawText(15, 42, f"Branch Rating: {p.flange_rating_class} (Bore {p.branch_bore_dia_mm:.1f} mm)")
        painter.drawText(15, 59, f"Intrusive Depth: {p.paddle_intrusion_depth_mm:.0f} mm | Design P: {p.design_pressure_mpa:.1f} MPa")

        # HUD Stress Box
        hud_rect = QRectF(15, h - 85, 340, 70)
        painter.setBrush(QBrush(QColor(15, 23, 42, 210)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(hud_rect, 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(22, int(h - 68), f"Branch Stress: {r.branch_hoop_stress_mpa:.1f} MPa (Util: {r.branch_stress_utilization:.3f})")
        painter.drawText(22, int(h - 52), f"Bolt Stud Stress: {r.flange_bolt_tensile_stress_mpa:.1f} MPa (Util: {r.bolt_tensile_utilization:.3f})")
        painter.drawText(22, int(h - 36), f"Trigger Paddle Stem: {r.paddle_stem_shear_stress_mpa:.1f} MPa (Util: {r.paddle_stem_utilization:.3f})")
        painter.drawText(22, int(h - 20), f"Roll-Cage Snag Resistance: {r.cage_snag_load_resistance_kn:.1f} kN (Util: {r.cage_snag_utilization:.3f})")

        # Status badge
        is_pass = (r.status == "PASS")
        badge_color = QColor("#16a34a") if is_pass else QColor("#dc2626")
        painter.setBrush(QBrush(badge_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 110, 16, 90, 26), 4.0, 4.0)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_txt = f"{r.status} {r.overall_utilization:.2f}"
        painter.drawText(QRectF(w - 110, 16, 90, 26), Qt.AlignmentFlag.AlignCenter, status_txt)


class SubseaPigSignallerFlangeDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Subsea Pig Signaller Flange (Tekla 1032 / Ctrl+Alt+F9)."""

    signaller_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = SubseaPigSignallerFlangeParameters()
        self._updating = False

        self.setWindowTitle("Subsea Pig Signaller Branch Nozzle & DBB Valve (Tekla 1032) - API 6D / DNV-ST-F101")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Carrier Pipe & Branch Nozzle
        tab_pipe = QWidget()
        form_pipe = QFormLayout(tab_pipe)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(150.0, 1400.0)
        self.spin_pipe_od.setSuffix(" mm")
        self.spin_pipe_od.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Carrier Pipe OD:", self.spin_pipe_od)

        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(10.0, 60.0)
        self.spin_pipe_thk.setSuffix(" mm")
        self.spin_pipe_thk.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Pipe Wall Thickness:", self.spin_pipe_thk)

        self.spin_branch_bore = QDoubleSpinBox()
        self.spin_branch_bore.setRange(25.0, 150.0)
        self.spin_branch_bore.setSuffix(" mm")
        self.spin_branch_bore.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Branch Bore Diameter:", self.spin_branch_bore)

        self.spin_standoff = QDoubleSpinBox()
        self.spin_standoff.setRange(300.0, 1200.0)
        self.spin_standoff.setSuffix(" mm")
        self.spin_standoff.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Branch Standoff Height:", self.spin_standoff)

        self.combo_flange_class = QComboBox()
        self.combo_flange_class.addItems(["ANSI 600# RTJ", "ANSI 900# RTJ", "ANSI 1500# RTJ", "ANSI 2500# RTJ", "API 10K"])
        self.combo_flange_class.currentIndexChanged.connect(self._on_param_changed)
        form_pipe.addRow("Flange Rating Class:", self.combo_flange_class)

        self.tabs.addTab(tab_pipe, "Pipe & Branch Rating")

        # Tab 2: Pressure & Trigger Mechanism
        tab_mech = QWidget()
        form_mech = QFormLayout(tab_mech)

        self.spin_pressure = QDoubleSpinBox()
        self.spin_pressure.setRange(5.0, 69.0)
        self.spin_pressure.setSuffix(" MPa")
        self.spin_pressure.valueChanged.connect(self._on_param_changed)
        form_mech.addRow("Internal Design Pressure:", self.spin_pressure)

        self.spin_paddle_intrusion = QDoubleSpinBox()
        self.spin_paddle_intrusion.setRange(20.0, 100.0)
        self.spin_paddle_intrusion.setSuffix(" mm")
        self.spin_paddle_intrusion.valueChanged.connect(self._on_param_changed)
        form_mech.addRow("Paddle Intrusion Depth:", self.spin_paddle_intrusion)

        self.spin_pig_vel = QDoubleSpinBox()
        self.spin_pig_vel.setRange(0.5, 12.0)
        self.spin_pig_vel.setSuffix(" m/s")
        self.spin_pig_vel.valueChanged.connect(self._on_param_changed)
        form_mech.addRow("Max Pig Transit Velocity:", self.spin_pig_vel)

        self.combo_indicator = QComboBox()
        for ind in PigSignallerIndicatorType:
            self.combo_indicator.addItem(ind.value, ind)
        self.combo_indicator.currentIndexChanged.connect(self._on_param_changed)
        form_mech.addRow("Indicator Type:", self.combo_indicator)

        self.tabs.addTab(tab_mech, "Pressure & Trigger Paddle")

        # Tab 3: Fasteners & Roll-Cage Protection
        tab_prot = QWidget()
        form_prot = QFormLayout(tab_prot)

        self.spin_bolt_count = QSpinBox()
        self.spin_bolt_count.setRange(4, 24)
        self.spin_bolt_count.valueChanged.connect(self._on_param_changed)
        form_prot.addRow("Flange Bolt Count:", self.spin_bolt_count)

        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(16.0, 50.0)
        self.spin_bolt_dia.setSuffix(" mm")
        self.spin_bolt_dia.valueChanged.connect(self._on_param_changed)
        form_prot.addRow("Flange Bolt Dia:", self.spin_bolt_dia)

        self.spin_cage_w = QDoubleSpinBox()
        self.spin_cage_w.setRange(300.0, 800.0)
        self.spin_cage_w.setSuffix(" mm")
        self.spin_cage_w.valueChanged.connect(self._on_param_changed)
        form_prot.addRow("Roll-Cage Frame Width:", self.spin_cage_w)

        self.spin_anode = QDoubleSpinBox()
        self.spin_anode.setRange(2.0, 40.0)
        self.spin_anode.setSuffix(" kg")
        self.spin_anode.valueChanged.connect(self._on_param_changed)
        form_prot.addRow("Zinc Anode Mass:", self.spin_anode)

        self.tabs.addTab(tab_prot, "Roll-Cage & Anode")

        left_panel.addWidget(self.tabs)

        # Status & Results Group
        grp_results = QGroupBox("Engineering Code Compliance (API 6D / DNV-ST-F101)")
        res_layout = QVBoxLayout(grp_results)

        self.lbl_status = QLabel("STATUS: CALCULATING...")
        self.lbl_details = QLabel()
        self.lbl_details.setStyleSheet("font-family: Consolas, monospace; font-size: 11px;")
        res_layout.addWidget(self.lbl_status)
        res_layout.addWidget(self.lbl_details)
        left_panel.addWidget(grp_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, 1)

        # Right Panel: 2D Live Preview Canvas
        self.preview = SubseaPigSignallerFlangePreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_pipe_od.setValue(p.pipe_od_mm)
        self.spin_pipe_thk.setValue(p.pipe_wall_thk_mm)
        self.spin_branch_bore.setValue(p.branch_bore_dia_mm)
        self.spin_standoff.setValue(p.branch_standoff_h_mm)
        idx_flg = self.combo_flange_class.findText(p.flange_rating_class)
        if idx_flg >= 0:
            self.combo_flange_class.setCurrentIndex(idx_flg)
        self.spin_pressure.setValue(p.design_pressure_mpa)
        self.spin_paddle_intrusion.setValue(p.paddle_intrusion_depth_mm)
        self.spin_pig_vel.setValue(p.pig_velocity_mps)
        idx_ind = self.combo_indicator.findData(p.indicator_type)
        if idx_ind >= 0:
            self.combo_indicator.setCurrentIndex(idx_ind)
        self.spin_bolt_count.setValue(p.flange_bolt_count)
        self.spin_bolt_dia.setValue(p.flange_bolt_dia_mm)
        self.spin_cage_w.setValue(p.cage_width_mm)
        self.spin_anode.setValue(p.anode_mass_kg)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.pipe_od_mm = self.spin_pipe_od.value()
        p.pipe_wall_thk_mm = self.spin_pipe_thk.value()
        p.branch_bore_dia_mm = self.spin_branch_bore.value()
        p.branch_standoff_h_mm = self.spin_standoff.value()
        p.flange_rating_class = self.combo_flange_class.currentText()
        p.design_pressure_mpa = self.spin_pressure.value()
        p.paddle_intrusion_depth_mm = self.spin_paddle_intrusion.value()
        p.pig_velocity_mps = self.spin_pig_vel.value()
        p.indicator_type = self.combo_indicator.currentData()
        p.flange_bolt_count = self.spin_bolt_count.value()
        p.flange_bolt_dia_mm = self.spin_bolt_dia.value()
        p.cage_width_mm = self.spin_cage_w.value()
        p.anode_mass_kg = self.spin_anode.value()

        self._recalculate()

    def _recalculate(self):
        engine = SubseaPigSignallerFlangeEngine(self.params)
        report = engine.calculate()

        # Update HUD
        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Branch Hoop Stress: {report.branch_hoop_stress_mpa:.1f} MPa (Util: {report.branch_stress_utilization:.3f})\n"
            f"Flange Bolt Tensile Stress: {report.flange_bolt_tensile_stress_mpa:.1f} MPa (Util: {report.bolt_tensile_utilization:.3f})\n"
            f"Paddle Stem Shear: {report.paddle_stem_shear_stress_mpa:.1f} MPa (Util: {report.paddle_stem_utilization:.3f})\n"
            f"Roll-Cage Snag Load Resistance: {report.cage_snag_load_resistance_kn:.1f} kN (Util: {report.cage_snag_utilization:.3f})\n"
            f"Governing Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.signaller_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
