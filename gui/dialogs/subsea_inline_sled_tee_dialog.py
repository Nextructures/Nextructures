"""
gui/dialogs/subsea_inline_sled_tee_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Pipeline Inline Sled (ILS) & Branch Tee Module (Tekla 1030 / Ctrl+Shift+F1).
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

from core.subsea_inline_sled_tee_engine import (
    SubseaInlineSledTeeParameters, SubseaInlineSledTeeEngine,
    SubseaInlineSledTeeReport, TeeBarredType
)


class SubseaInlineSledTeePreviewWidget(QWidget):
    """Real-time 2D CAD elevation canvas rendering the subsea inline sled (ILS) & branch tee module."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[SubseaInlineSledTeeParameters] = None
        self.report: Optional[SubseaInlineSledTeeReport] = None

    def update_data(self, params: SubseaInlineSledTeeParameters, report: SubseaInlineSledTeeReport):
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
        cy = h * 0.76
        scale = min(w / (p.sled_length_mm * 1.15), h / 2800.0)

        sled_l_px = p.sled_length_mm * scale
        pipe_r_px = (p.main_pipe_od_mm / 2.0) * scale

        # 1. Seabed Mudline
        painter.setPen(QPen(QColor("#b45309"), 2.0, Qt.PenStyle.DashLine))
        painter.drawLine(20, int(cy), w - 20, int(cy))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#d97706"))
        painter.drawText(25, int(cy + 14), "Seabed Soft Marine Clay")

        # 2. Mudmat Baseplate & Penetration Skirts
        skirt_d_px = 350.0 * scale
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        # Skirt blades
        painter.drawRect(QRectF(cx - sled_l_px / 2.0, cy, 6.0, skirt_d_px))
        painter.drawRect(QRectF(cx + sled_l_px / 2.0 - 6.0, cy, 6.0, skirt_d_px))
        # Baseplate
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        painter.drawRoundedRect(QRectF(cx - sled_l_px / 2.0, cy - 8.0, sled_l_px, 8.0), 2.0, 2.0)

        # 3. Longitudinal Slide Guide Rails
        rail_h_px = 120.0 * scale
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.5))
        painter.drawRect(QRectF(cx - sled_l_px * 0.42, cy - 8.0 - rail_h_px, sled_l_px * 0.84, rail_h_px))

        # 4. Main Carrier Pipeline Run
        pipe_y = cy - 8.0 - rail_h_px - pipe_r_px
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#64748b"), 2.0))
        painter.drawRect(QRectF(cx - sled_l_px * 0.48, pipe_y - pipe_r_px, sled_l_px * 0.96, pipe_r_px * 2.0))

        # 5. Extruded Barred Tee Body Junction
        tee_w_px = max(28.0, p.branch_tee_od_mm * 1.8 * scale)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#94a3b8"), 2.0))
        painter.drawRect(QRectF(cx - tee_w_px / 2.0, pipe_y - pipe_r_px - 4.0, tee_w_px, pipe_r_px * 2.0 + 8.0))

        # 6. Branch Neck Riser & DBB Valve Block
        branch_w_px = max(14.0, p.branch_tee_od_mm * scale)
        branch_h_px = 180.0 * scale
        branch_top_y = pipe_y - pipe_r_px - branch_h_px
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.5))
        painter.drawRect(QRectF(cx - branch_w_px / 2.0, branch_top_y, branch_w_px, branch_h_px))

        # DBB Valve Block
        valve_sz_px = max(24.0, (p.branch_tee_od_mm + 90.0) * scale)
        valve_y = branch_top_y - valve_sz_px
        painter.setBrush(QBrush(QColor("#0284c7")))  # Deep marine blue
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        painter.drawRoundedRect(QRectF(cx - valve_sz_px / 2.0, valve_y, valve_sz_px, valve_sz_px), 3.0, 3.0)

        # 7. Vertical Collet Tie-In Hub Porch Collar
        hub_w_px = valve_sz_px * 1.2
        hub_h_px = max(12.0, 80.0 * scale)
        hub_y = valve_y - hub_h_px
        painter.setBrush(QBrush(QColor("#e2e8f0")))
        painter.setPen(QPen(QColor("#ffffff"), 1.8))
        painter.drawRoundedRect(QRectF(cx - hub_w_px / 2.0, hub_y, hub_w_px, hub_h_px), 2.0, 2.0)

        # 8. Protective Tubular Roll-Cage Arch
        cage_top_y = hub_y - 25.0
        painter.setPen(QPen(QColor("#f59e0b"), 2.5))
        painter.drawLine(int(cx - sled_l_px * 0.35), int(cy - 8.0), int(cx - sled_l_px * 0.35), int(cage_top_y))
        painter.drawLine(int(cx + sled_l_px * 0.35), int(cy - 8.0), int(cx + sled_l_px * 0.35), int(cage_top_y))
        painter.drawLine(int(cx - sled_l_px * 0.35), int(cage_top_y), int(cx + sled_l_px * 0.35), int(cage_top_y))

        # Technical Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 25, f"Subsea ILS Mudmat Sled: {p.sled_length_mm:.0f} x {p.sled_width_mm:.0f} mm ({p.steel_grade})")
        painter.drawText(15, 42, f"Carrier Pipeline: OD {p.main_pipe_od_mm:.0f} mm | Branch Barred Tee: OD {p.branch_tee_od_mm:.1f} mm")
        painter.drawText(15, 59, f"Pressure: {p.design_pressure_mpa:.1f} MPa | Expansion Stroke: \u00b1{p.pipeline_expansion_stroke_mm:.0f} mm")

        # HUD Stress Box
        hud_rect = QRectF(15, h - 85, 340, 70)
        painter.setBrush(QBrush(QColor(15, 23, 42, 210)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(hud_rect, 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(22, int(h - 68), f"Carrier Pipe Stress: {r.main_pipe_hoop_stress_mpa:.1f} MPa (Util: {r.main_pipe_stress_utilization:.3f})")
        painter.drawText(22, int(h - 52), f"Barred Tee Stress: {r.branch_tee_hoop_stress_mpa:.1f} MPa (Util: {r.branch_tee_stress_utilization:.3f})")
        painter.drawText(22, int(h - 36), f"Mudmat Bearing: {r.sled_bearing_pressure_kpa:.1f} kPa (Util: {r.bearing_utilization:.3f})")
        painter.drawText(22, int(h - 20), f"Thermal Slide Resistance: {r.thermal_sliding_resistance_kn:.1f} kN (Util: {r.sliding_utilization:.3f})")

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


class SubseaInlineSledTeeDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Subsea Inline Sled & Branch Tee (Tekla 1030 / Ctrl+Shift+F1)."""

    sled_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = SubseaInlineSledTeeParameters()
        self._updating = False

        self.setWindowTitle("Subsea Pipeline Inline Sled (ILS) & Branch Tee Module (Tekla 1030) - DNV-ST-F101 / ISO 13628-15")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Pipeline & Barred Tee
        tab_pipe = QWidget()
        form_pipe = QFormLayout(tab_pipe)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(200.0, 1400.0)
        self.spin_pipe_od.setSuffix(" mm")
        self.spin_pipe_od.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Carrier Pipe OD:", self.spin_pipe_od)

        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(10.0, 60.0)
        self.spin_pipe_thk.setSuffix(" mm")
        self.spin_pipe_thk.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Pipe Wall Thickness:", self.spin_pipe_thk)

        self.spin_branch_od = QDoubleSpinBox()
        self.spin_branch_od.setRange(100.0, 800.0)
        self.spin_branch_od.setSuffix(" mm")
        self.spin_branch_od.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Branch Tee OD:", self.spin_branch_od)

        self.spin_branch_thk = QDoubleSpinBox()
        self.spin_branch_thk.setRange(8.0, 45.0)
        self.spin_branch_thk.setSuffix(" mm")
        self.spin_branch_thk.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Branch Wall Thickness:", self.spin_branch_thk)

        self.combo_tee = QComboBox()
        for t in TeeBarredType:
            self.combo_tee.addItem(t.value, t)
        self.combo_tee.currentIndexChanged.connect(self._on_param_changed)
        form_pipe.addRow("Barred Tee Design:", self.combo_tee)

        self.tabs.addTab(tab_pipe, "Pipeline & Barred Tee")

        # Tab 2: Mudmat Foundation & Geotechnics
        tab_mat = QWidget()
        form_mat = QFormLayout(tab_mat)

        self.spin_sled_l = QDoubleSpinBox()
        self.spin_sled_l.setRange(3000.0, 12000.0)
        self.spin_sled_l.setSuffix(" mm")
        self.spin_sled_l.valueChanged.connect(self._on_param_changed)
        form_mat.addRow("Mudmat Sled Length:", self.spin_sled_l)

        self.spin_sled_w = QDoubleSpinBox()
        self.spin_sled_w.setRange(2000.0, 6000.0)
        self.spin_sled_w.setSuffix(" mm")
        self.spin_sled_w.valueChanged.connect(self._on_param_changed)
        form_mat.addRow("Mudmat Sled Width:", self.spin_sled_w)

        self.spin_bearing_cap = QDoubleSpinBox()
        self.spin_bearing_cap.setRange(20.0, 200.0)
        self.spin_bearing_cap.setSuffix(" kPa")
        self.spin_bearing_cap.valueChanged.connect(self._on_param_changed)
        form_mat.addRow("Soil Bearing Capacity:", self.spin_bearing_cap)

        self.spin_soil_fric = QDoubleSpinBox()
        self.spin_soil_fric.setRange(0.15, 0.65)
        self.spin_soil_fric.setSingleStep(0.05)
        self.spin_soil_fric.valueChanged.connect(self._on_param_changed)
        form_mat.addRow("Soil Interface Friction:", self.spin_soil_fric)

        self.tabs.addTab(tab_mat, "Mudmat & Geotechnics")

        # Tab 3: Pressure & Thermal Expansion
        tab_press = QWidget()
        form_press = QFormLayout(tab_press)

        self.spin_pressure = QDoubleSpinBox()
        self.spin_pressure.setRange(5.0, 69.0)
        self.spin_pressure.setSuffix(" MPa")
        self.spin_pressure.valueChanged.connect(self._on_param_changed)
        form_press.addRow("Internal Design Pressure:", self.spin_pressure)

        self.spin_stroke = QDoubleSpinBox()
        self.spin_stroke.setRange(50.0, 600.0)
        self.spin_stroke.setSuffix(" mm")
        self.spin_stroke.valueChanged.connect(self._on_param_changed)
        form_press.addRow("Expansion Slide Stroke:", self.spin_stroke)

        self.spin_thrust = QDoubleSpinBox()
        self.spin_thrust.setRange(50.0, 1000.0)
        self.spin_thrust.setSuffix(" kN")
        self.spin_thrust.valueChanged.connect(self._on_param_changed)
        form_press.addRow("Thermal Expansion Thrust:", self.spin_thrust)

        self.combo_flange = QComboBox()
        self.combo_flange.addItems(["ANSI 900# RTJ", "ANSI 1500# RTJ", "ANSI 2500# RTJ", "API 10K"])
        self.combo_flange.currentIndexChanged.connect(self._on_param_changed)
        form_press.addRow("Tie-In Flange Rating:", self.combo_flange)

        self.spin_anode = QDoubleSpinBox()
        self.spin_anode.setRange(10.0, 120.0)
        self.spin_anode.setSuffix(" kg")
        self.spin_anode.valueChanged.connect(self._on_param_changed)
        form_press.addRow("Zinc Anode Mass:", self.spin_anode)

        self.tabs.addTab(tab_press, "Pressure & Thermal Travel")

        left_panel.addWidget(self.tabs)

        # Status & Results Group
        grp_results = QGroupBox("Engineering Code Compliance (DNV-ST-F101 / ISO 13628-15)")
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
        self.preview = SubseaInlineSledTeePreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_pipe_od.setValue(p.main_pipe_od_mm)
        self.spin_pipe_thk.setValue(p.main_pipe_wall_thk_mm)
        self.spin_branch_od.setValue(p.branch_tee_od_mm)
        self.spin_branch_thk.setValue(p.branch_wall_thk_mm)
        idx_t = self.combo_tee.findData(p.tee_type)
        if idx_t >= 0:
            self.combo_tee.setCurrentIndex(idx_t)
        self.spin_sled_l.setValue(p.sled_length_mm)
        self.spin_sled_w.setValue(p.sled_width_mm)
        self.spin_bearing_cap.setValue(p.mudmat_bearing_capacity_kpa)
        self.spin_soil_fric.setValue(p.soil_friction_coeff)
        self.spin_pressure.setValue(p.design_pressure_mpa)
        self.spin_stroke.setValue(p.pipeline_expansion_stroke_mm)
        self.spin_thrust.setValue(p.pipeline_thermal_thrust_kn)
        idx_flg = self.combo_flange.findText(p.valve_rating_class)
        if idx_flg >= 0:
            self.combo_flange.setCurrentIndex(idx_flg)
        self.spin_anode.setValue(p.anode_mass_kg)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.main_pipe_od_mm = self.spin_pipe_od.value()
        p.main_pipe_wall_thk_mm = self.spin_pipe_thk.value()
        p.branch_tee_od_mm = self.spin_branch_od.value()
        p.branch_wall_thk_mm = self.spin_branch_thk.value()
        p.tee_type = self.combo_tee.currentData()
        p.sled_length_mm = self.spin_sled_l.value()
        p.sled_width_mm = self.spin_sled_w.value()
        p.mudmat_bearing_capacity_kpa = self.spin_bearing_cap.value()
        p.soil_friction_coeff = self.spin_soil_fric.value()
        p.design_pressure_mpa = self.spin_pressure.value()
        p.pipeline_expansion_stroke_mm = self.spin_stroke.value()
        p.pipeline_thermal_thrust_kn = self.spin_thrust.value()
        p.valve_rating_class = self.combo_flange.currentText()
        p.anode_mass_kg = self.spin_anode.value()

        self._recalculate()

    def _recalculate(self):
        engine = SubseaInlineSledTeeEngine(self.params)
        report = engine.calculate()

        # Update HUD
        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Carrier Pipe Hoop Stress: {report.main_pipe_hoop_stress_mpa:.1f} MPa (Util: {report.main_pipe_stress_utilization:.3f})\n"
            f"Barred Tee Branch Stress: {report.branch_tee_hoop_stress_mpa:.1f} MPa (Util: {report.branch_tee_stress_utilization:.3f})\n"
            f"Mudmat Bearing Pressure: {report.sled_bearing_pressure_kpa:.1f} kPa (Util: {report.bearing_utilization:.3f})\n"
            f"Thermal Slide Resistance: {report.thermal_sliding_resistance_kn:.1f} kN (Util: {report.sliding_utilization:.3f})\n"
            f"Governing Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.sled_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
