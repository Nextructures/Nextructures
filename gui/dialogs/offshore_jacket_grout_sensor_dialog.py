"""
gui/dialogs/offshore_jacket_grout_sensor_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore Jacket Grout Monitoring Sensor Bracket & Infill Tubing Clamp (Tekla S23 / Ctrl+Shift+F2).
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

from core.offshore_jacket_grout_sensor_engine import (
    OffshoreJacketGroutSensorParameters, OffshoreJacketGroutSensorEngine,
    OffshoreJacketGroutSensorReport, GroutSensorTechnology
)


class OffshoreJacketGroutSensorPreviewWidget(QWidget):
    """Real-time 2D CAD elevation canvas rendering jacket grout monitoring sensor bracket & clamp."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[OffshoreJacketGroutSensorParameters] = None
        self.report: Optional[OffshoreJacketGroutSensorReport] = None

    def update_data(self, params: OffshoreJacketGroutSensorParameters, report: OffshoreJacketGroutSensorReport):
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

        cx = w * 0.40
        cy = h * 0.50
        scale = min(w / 1400.0, h / (p.bracket_height_mm * 1.4))

        bh_px = p.bracket_height_mm * scale
        so_px = p.bracket_standoff_mm * scale
        top_y = cy - bh_px / 2.0
        bot_y = cy + bh_px / 2.0

        # 1. Jacket Pile Sleeve Outer Hull Wall (Vertical Section)
        sleeve_x = cx + so_px + 40.0
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#334155"), 2.0))
        painter.drawRect(QRectF(sleeve_x, 15, 30.0, h - 30))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(int(sleeve_x + 5), 35, "Pile Sleeve")
        painter.drawText(int(sleeve_x + 5), 48, f"OD {p.pile_sleeve_od_mm:.0f}")

        # 2. Mounting Backing Baseplate
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        painter.drawRect(QRectF(sleeve_x - 12.0, top_y, 12.0, bh_px))

        # 3. Upper and Lower Cantilever Standoff Arms
        arm_thk = max(6.0, 20.0 * scale)
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.5))
        # Upper arm
        painter.drawRect(QRectF(cx, top_y + bh_px * 0.15, sleeve_x - cx, arm_thk))
        # Lower arm
        painter.drawRect(QRectF(cx, bot_y - bh_px * 0.15 - arm_thk, sleeve_x - cx, arm_thk))

        # 4. Grout Infill Riser Pipes
        # Primary 4" NB Pipe
        p1_r_px = max(6.0, (p.grout_infill_pipe_od_mm / 2.0) * scale)
        p1_x = cx - 35.0
        painter.setBrush(QBrush(QColor("#0284c7")))  # Marine blue
        painter.setPen(QPen(QColor("#38bdf8"), 1.8))
        painter.drawRect(QRectF(p1_x - p1_r_px, top_y - 25.0, p1_r_px * 2.0, bh_px + 50.0))

        # Backup 3" NB Pipe
        p2_r_px = max(5.0, (p.backup_infill_pipe_od_mm / 2.0) * scale)
        p2_x = cx + 35.0
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.drawRect(QRectF(p2_x - p2_r_px, top_y - 25.0, p2_r_px * 2.0, bh_px + 50.0))

        # 5. Split Saddle Clamp Collars
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.2))
        painter.drawRoundedRect(QRectF(cx - 55.0, cy - 12.0, 110.0, 24.0), 3.0, 3.0)

        # 6. Triplicated Grout Monitoring Transducer Sensor Canisters
        sensor_r_px = max(10.0, (p.sensor_housing_dia_mm / 2.0) * scale)
        for i in range(p.sensor_count):
            sy = top_y + (i + 1) * (bh_px / (p.sensor_count + 1))
            painter.setBrush(QBrush(QColor("#eab308")))  # Bright amber sensor
            painter.setPen(QPen(QColor("#ca8a04"), 2.0))
            painter.drawEllipse(QPointF(cx + 80.0, sy), sensor_r_px, sensor_r_px)
            # Sensor index label
            painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            painter.setPen(QColor("#0f172a"))
            painter.drawText(QRectF(cx + 80.0 - sensor_r_px, sy - sensor_r_px, sensor_r_px * 2, sensor_r_px * 2),
                             Qt.AlignmentFlag.AlignCenter, f"S{i+1}")

        # 7. Sacrificial Zinc Anode Block
        anode_w = 30.0
        anode_h = 45.0
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.2))
        painter.drawRect(QRectF(sleeve_x - anode_w - 4.0, top_y - anode_h - 10.0, anode_w, anode_h))

        # Technical Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 25, f"Jacket Grout Sensor Bracket: Height {p.bracket_height_mm:.0f} mm | Standoff {p.bracket_standoff_mm:.0f} mm")
        painter.drawText(15, 42, f"Lines: Primary 4\" (\u00d8{p.grout_infill_pipe_od_mm:.1f} mm) + Backup 3\" (\u00d8{p.backup_infill_pipe_od_mm:.1f} mm)")
        painter.drawText(15, 59, f"Sensors: {p.sensor_count}x {p.sensor_type.value} | Slurry P: {p.grouting_pressure_mpa:.1f} MPa")

        # HUD Stress Box
        hud_rect = QRectF(15, h - 85, 340, 70)
        painter.setBrush(QBrush(QColor(15, 23, 42, 210)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(hud_rect, 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(22, int(h - 68), f"Bracket Arm Flexure: {r.bracket_bending_stress_mpa:.1f} MPa (Util: {r.bracket_flexure_utilization:.3f})")
        painter.drawText(22, int(h - 52), f"Baseplate Fillet Weld: {r.bracket_weld_stress_mpa:.1f} MPa (Util: {r.bracket_weld_utilization:.3f})")
        painter.drawText(22, int(h - 36), f"Grout Pipe Pumping Stress: {r.grout_pipe_hoop_stress_mpa:.1f} MPa (Util: {r.grout_pipe_utilization:.3f})")
        painter.drawText(22, int(h - 20), f"Clamp Stud Dynamic Tension: {r.clamp_bolt_tensile_stress_mpa:.1f} MPa (Util: {r.clamp_bolt_utilization:.3f})")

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


class OffshoreJacketGroutSensorDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Jacket Grout Monitoring Sensor (Tekla S23 / Ctrl+Shift+F2)."""

    sensor_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = OffshoreJacketGroutSensorParameters()
        self._updating = False

        self.setWindowTitle("Offshore Jacket Grout Monitoring Sensor Bracket & Infill Tubing Clamp (Tekla S23) - DNV-ST-0126")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Bracket & Pile Sleeve Leg
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_sleeve_od = QDoubleSpinBox()
        self.spin_sleeve_od.setRange(1500.0, 6000.0)
        self.spin_sleeve_od.setSuffix(" mm")
        self.spin_sleeve_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Pile Sleeve Leg OD:", self.spin_sleeve_od)

        self.spin_standoff = QDoubleSpinBox()
        self.spin_standoff.setRange(150.0, 600.0)
        self.spin_standoff.setSuffix(" mm")
        self.spin_standoff.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Bracket Standoff:", self.spin_standoff)

        self.spin_bracket_h = QDoubleSpinBox()
        self.spin_bracket_h.setRange(600.0, 2400.0)
        self.spin_bracket_h.setSuffix(" mm")
        self.spin_bracket_h.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Bracket Vertical Span:", self.spin_bracket_h)

        self.spin_wave_slam = QDoubleSpinBox()
        self.spin_wave_slam.setRange(5.0, 60.0)
        self.spin_wave_slam.setSuffix(" kN")
        self.spin_wave_slam.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Wave Slamming Load:", self.spin_wave_slam)

        self.tabs.addTab(tab_geom, "Bracket & Sleeve Leg")

        # Tab 2: Grout Infill Piping
        tab_pipe = QWidget()
        form_pipe = QFormLayout(tab_pipe)

        self.spin_p1_od = QDoubleSpinBox()
        self.spin_p1_od.setRange(60.3, 168.3)
        self.spin_p1_od.setSuffix(" mm")
        self.spin_p1_od.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Primary Grout Pipe OD:", self.spin_p1_od)

        self.spin_p2_od = QDoubleSpinBox()
        self.spin_p2_od.setRange(48.3, 141.3)
        self.spin_p2_od.setSuffix(" mm")
        self.spin_p2_od.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Backup Grout Pipe OD:", self.spin_p2_od)

        self.spin_grout_press = QDoubleSpinBox()
        self.spin_grout_press.setRange(1.0, 15.0)
        self.spin_grout_press.setSuffix(" MPa")
        self.spin_grout_press.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Slurry Pumping Pressure:", self.spin_grout_press)

        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(16.0, 36.0)
        self.spin_bolt_dia.setSuffix(" mm")
        self.spin_bolt_dia.valueChanged.connect(self._on_param_changed)
        form_pipe.addRow("Clamp Stud Diameter:", self.spin_bolt_dia)

        self.tabs.addTab(tab_pipe, "Grout Infill Lines")

        # Tab 3: Sensor Array Transducers
        tab_sensor = QWidget()
        form_sensor = QFormLayout(tab_sensor)

        self.combo_sensor_type = QComboBox()
        for st in GroutSensorTechnology:
            self.combo_sensor_type.addItem(st.value, st)
        self.combo_sensor_type.currentIndexChanged.connect(self._on_param_changed)
        form_sensor.addRow("Sensor Technology:", self.combo_sensor_type)

        self.spin_sensor_count = QSpinBox()
        self.spin_sensor_count.setRange(2, 6)
        self.spin_sensor_count.valueChanged.connect(self._on_param_changed)
        form_sensor.addRow("Sensors Count:", self.spin_sensor_count)

        self.spin_sensor_dia = QDoubleSpinBox()
        self.spin_sensor_dia.setRange(100.0, 300.0)
        self.spin_sensor_dia.setSuffix(" mm")
        self.spin_sensor_dia.valueChanged.connect(self._on_param_changed)
        form_sensor.addRow("Transducer Housing Dia:", self.spin_sensor_dia)

        self.tabs.addTab(tab_sensor, "Monitoring Transducers")

        left_panel.addWidget(self.tabs)

        # Status & Results Group
        grp_results = QGroupBox("Engineering Code Compliance (DNV-ST-0126 / ISO 19902)")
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
        self.preview = OffshoreJacketGroutSensorPreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_sleeve_od.setValue(p.pile_sleeve_od_mm)
        self.spin_standoff.setValue(p.bracket_standoff_mm)
        self.spin_bracket_h.setValue(p.bracket_height_mm)
        self.spin_wave_slam.setValue(p.wave_slam_force_kn)
        self.spin_p1_od.setValue(p.grout_infill_pipe_od_mm)
        self.spin_p2_od.setValue(p.backup_infill_pipe_od_mm)
        self.spin_grout_press.setValue(p.grouting_pressure_mpa)
        self.spin_bolt_dia.setValue(p.clamp_bolt_dia_mm)
        idx_st = self.combo_sensor_type.findData(p.sensor_type)
        if idx_st >= 0:
            self.combo_sensor_type.setCurrentIndex(idx_st)
        self.spin_sensor_count.setValue(p.sensor_count)
        self.spin_sensor_dia.setValue(p.sensor_housing_dia_mm)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.pile_sleeve_od_mm = self.spin_sleeve_od.value()
        p.bracket_standoff_mm = self.spin_standoff.value()
        p.bracket_height_mm = self.spin_bracket_h.value()
        p.wave_slam_force_kn = self.spin_wave_slam.value()
        p.grout_infill_pipe_od_mm = self.spin_p1_od.value()
        p.backup_infill_pipe_od_mm = self.spin_p2_od.value()
        p.grouting_pressure_mpa = self.spin_grout_press.value()
        p.clamp_bolt_dia_mm = self.spin_bolt_dia.value()
        p.sensor_type = self.combo_sensor_type.currentData()
        p.sensor_count = self.spin_sensor_count.value()
        p.sensor_housing_dia_mm = self.spin_sensor_dia.value()

        self._recalculate()

    def _recalculate(self):
        engine = OffshoreJacketGroutSensorEngine(self.params)
        report = engine.calculate()

        # Update HUD
        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Bracket Arm Flexure: {report.bracket_bending_stress_mpa:.1f} MPa (Util: {report.bracket_flexure_utilization:.3f})\n"
            f"Baseplate Fillet Weld: {report.bracket_weld_stress_mpa:.1f} MPa (Util: {report.bracket_weld_utilization:.3f})\n"
            f"Grout Line Slurry Pressure: {report.grout_pipe_hoop_stress_mpa:.1f} MPa (Util: {report.grout_pipe_utilization:.3f})\n"
            f"Clamp Stud Tension: {report.clamp_bolt_tensile_stress_mpa:.1f} MPa (Util: {report.clamp_bolt_utilization:.3f})\n"
            f"Governing Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.sensor_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
