"""
gui/dialogs/subsea_choke_valve_skid_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Production Manifold Multipath Choke Valve Skid (Tekla 1029 / Ctrl+Shift+F3).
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

from core.subsea_choke_valve_skid_engine import (
    SubseaChokeValveSkidParameters, SubseaChokeValveSkidEngine,
    SubseaChokeValveSkidReport, ChokeTrimType
)


class SubseaChokeValveSkidPreviewWidget(QWidget):
    """Real-time 2D CAD elevation canvas rendering subsea choke valve module & intervention skid."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[SubseaChokeValveSkidParameters] = None
        self.report: Optional[SubseaChokeValveSkidReport] = None

    def update_data(self, params: SubseaChokeValveSkidParameters, report: SubseaChokeValveSkidReport):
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
        scale = min(w / (p.skid_length_mm * 1.25), h / (p.skid_height_mm * 1.35))

        sk_l_px = p.skid_length_mm * scale
        sk_h_px = p.skid_height_mm * scale

        # 1. Structural Skid Base Frame
        bm_h = max(8.0, 180.0 * scale)
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawRect(QRectF(cx - sk_l_px / 2.0, cy - bm_h, sk_l_px, bm_h))

        # 2. Corner Protection Stanchions
        col_w = max(8.0, 114.3 * scale)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        # Left column
        painter.drawRect(QRectF(cx - sk_l_px * 0.44 - col_w / 2.0, cy - sk_h_px, col_w, sk_h_px - bm_h))
        # Right column
        painter.drawRect(QRectF(cx + sk_l_px * 0.44 - col_w / 2.0, cy - sk_h_px, col_w, sk_h_px - bm_h))
        # Top crash bumper rail
        painter.setBrush(QBrush(QColor("#475569")))
        painter.drawRect(QRectF(cx - sk_l_px * 0.45, cy - sk_h_px, sk_l_px * 0.90, max(6.0, 100.0 * scale)))

        # 3. Forged Choke Valve Main Body Block
        body_sz = max(28.0, p.choke_body_od_mm * 1.2 * scale)
        body_y = cy - bm_h - body_sz * 1.35
        painter.setBrush(QBrush(QColor("#0284c7")))  # Marine blue
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        painter.drawRoundedRect(QRectF(cx - body_sz / 2.0, body_y, body_sz, body_sz), 4.0, 4.0)

        # 4. Inlet and Outlet API 10K Flange Hubs
        flg_w = max(10.0, 50.0 * scale)
        flg_h = body_sz * 0.75
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.5))
        # Left inlet flange
        painter.drawRect(QRectF(cx - body_sz / 2.0 - flg_w, body_y + body_sz * 0.12, flg_w, flg_h))
        # Right outlet flange
        painter.drawRect(QRectF(cx + body_sz / 2.0, body_y + body_sz * 0.12, flg_w, flg_h))

        # 5. Top ROV Actuator Override Bucket
        buck_w = max(18.0, 90.0 * scale)
        buck_h = max(24.0, 130.0 * scale)
        buck_y = body_y - buck_h
        painter.setBrush(QBrush(QColor("#eab308")))  # Bright yellow ROV bucket
        painter.setPen(QPen(QColor("#ca8a04"), 2.0))
        painter.drawRoundedRect(QRectF(cx - buck_w / 2.0, buck_y, buck_w, buck_h), 3.0, 3.0)

        # ROV bucket label
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        painter.setPen(QColor("#0f172a"))
        painter.drawText(QRectF(cx - buck_w / 2.0, buck_y, buck_w, buck_h),
                         Qt.AlignmentFlag.AlignCenter, "ROV\nCLASS 4")

        # 6. Acoustic Sand Detector Monitoring Probe
        probe_w = max(12.0, p.sand_detector_probe_dia_mm * 1.5 * scale)
        probe_h = max(16.0, 90.0 * scale)
        probe_x = cx + body_sz * 0.25
        probe_y = body_y + body_sz * 0.55
        painter.setBrush(QBrush(QColor("#f97316")))  # Orange sensor well
        painter.setPen(QPen(QColor("#ea580c"), 1.5))
        painter.drawRect(QRectF(probe_x, probe_y, probe_w, probe_h))

        # 7. Front ROV Docking Grab Rail
        grab_w = sk_l_px * 0.65
        grab_y = cy - bm_h - 45.0
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#ffffff"), 1.8))
        painter.drawRoundedRect(QRectF(cx - grab_w / 2.0, grab_y, grab_w, 8.0), 2.0, 2.0)

        # 8. Sacrificial Zinc Anode Grounding Block
        anode_w = max(14.0, 80.0 * scale)
        anode_h = max(8.0, 50.0 * scale)
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.2))
        painter.drawRect(QRectF(cx + sk_l_px * 0.32, cy - bm_h - anode_h, anode_w, anode_h))

        # Technical Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 25, f"Subsea Choke Skid: {p.skid_length_mm:.0f}x{p.skid_width_mm:.0f}x{p.skid_height_mm:.0f} mm ({p.steel_grade})")
        painter.drawText(15, 42, f"Rating: {p.flange_class} ({p.design_pressure_mpa:.1f} MPa) | Bore \u00d8{p.choke_bore_dia_mm:.0f} mm")
        painter.drawText(15, 59, f"Trim: {p.trim_type.value} | ROV Torque: {p.rov_override_torque_knm:.1f} kNm")

        # HUD Stress Box
        hud_rect = QRectF(15, h - 85, 340, 70)
        painter.setBrush(QBrush(QColor(15, 23, 42, 210)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(hud_rect, 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(22, int(h - 68), f"Choke Body Lam\u00e9 Stress: {r.choke_body_hoop_stress_mpa:.1f} MPa (Util: {r.choke_body_stress_utilization:.3f})")
        painter.drawText(22, int(h - 52), f"API 10K Bolt Preload: {r.flange_bolt_tensile_stress_mpa:.1f} MPa (Util: {r.flange_bolt_utilization:.3f})")
        painter.drawText(22, int(h - 36), f"Acoustic Probe Nozzle: {r.sand_probe_nozzle_stress_mpa:.1f} MPa (Util: {r.sand_probe_utilization:.3f})")
        painter.drawText(22, int(h - 20), f"Skid Frame Bending: {r.skid_frame_bending_stress_mpa:.1f} MPa (Util: {r.skid_frame_utilization:.3f})")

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


class SubseaChokeValveSkidDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Subsea Choke Valve Skid (Tekla 1029 / Ctrl+Shift+F3)."""

    choke_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = SubseaChokeValveSkidParameters()
        self._updating = False

        self.setWindowTitle("Subsea Production Manifold Choke Valve Skid (Tekla 1029) - API Spec 17D / API Spec 6A")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Choke Valve & Pressure Rating
        tab_choke = QWidget()
        form_choke = QFormLayout(tab_choke)

        self.spin_bore = QDoubleSpinBox()
        self.spin_bore.setRange(50.0, 250.0)
        self.spin_bore.setSuffix(" mm")
        self.spin_bore.valueChanged.connect(self._on_param_changed)
        form_choke.addRow("Choke Nominal Bore:", self.spin_bore)

        self.spin_body_od = QDoubleSpinBox()
        self.spin_body_od.setRange(200.0, 700.0)
        self.spin_body_od.setSuffix(" mm")
        self.spin_body_od.valueChanged.connect(self._on_param_changed)
        form_choke.addRow("Forged Body OD:", self.spin_body_od)

        self.spin_pressure = QDoubleSpinBox()
        self.spin_pressure.setRange(20.0, 105.0)
        self.spin_pressure.setSuffix(" MPa")
        self.spin_pressure.valueChanged.connect(self._on_param_changed)
        form_choke.addRow("Design Working Pressure:", self.spin_pressure)

        self.combo_flange = QComboBox()
        self.combo_flange.addItems(["API 5K BX-154", "API 10K BX-155", "API 15K BX-156"])
        self.combo_flange.currentIndexChanged.connect(self._on_param_changed)
        form_choke.addRow("API Flange Class:", self.combo_flange)

        self.combo_trim = QComboBox()
        for t in ChokeTrimType:
            self.combo_trim.addItem(t.value, t)
        self.combo_trim.currentIndexChanged.connect(self._on_param_changed)
        form_choke.addRow("Choke Throttling Trim:", self.combo_trim)

        self.tabs.addTab(tab_choke, "Choke Body & Rating")

        # Tab 2: Skid Structural Frame
        tab_skid = QWidget()
        form_skid = QFormLayout(tab_skid)

        self.spin_skid_l = QDoubleSpinBox()
        self.spin_skid_l.setRange(1800.0, 5000.0)
        self.spin_skid_l.setSuffix(" mm")
        self.spin_skid_l.valueChanged.connect(self._on_param_changed)
        form_skid.addRow("Skid Base Length:", self.spin_skid_l)

        self.spin_skid_w = QDoubleSpinBox()
        self.spin_skid_w.setRange(1400.0, 4000.0)
        self.spin_skid_w.setSuffix(" mm")
        self.spin_skid_w.valueChanged.connect(self._on_param_changed)
        form_skid.addRow("Skid Base Width:", self.spin_skid_w)

        self.spin_skid_h = QDoubleSpinBox()
        self.spin_skid_h.setRange(1600.0, 4500.0)
        self.spin_skid_h.setSuffix(" mm")
        self.spin_skid_h.valueChanged.connect(self._on_param_changed)
        form_skid.addRow("Skid Overall Height:", self.spin_skid_h)

        self.spin_inlet_od = QDoubleSpinBox()
        self.spin_inlet_od.setRange(88.9, 323.9)
        self.spin_inlet_od.setSuffix(" mm")
        self.spin_inlet_od.valueChanged.connect(self._on_param_changed)
        form_skid.addRow("Inlet Pipe OD:", self.spin_inlet_od)

        self.spin_outlet_od = QDoubleSpinBox()
        self.spin_outlet_od.setRange(114.3, 406.4)
        self.spin_outlet_od.setSuffix(" mm")
        self.spin_outlet_od.valueChanged.connect(self._on_param_changed)
        form_skid.addRow("Outlet Pipe OD:", self.spin_outlet_od)

        self.tabs.addTab(tab_skid, "Skid Frame & Piping")

        # Tab 3: ROV Interface & Sand Sensor
        tab_rov = QWidget()
        form_rov = QFormLayout(tab_rov)

        self.spin_torque = QDoubleSpinBox()
        self.spin_torque.setRange(0.5, 8.0)
        self.spin_torque.setSuffix(" kNm")
        self.spin_torque.valueChanged.connect(self._on_param_changed)
        form_rov.addRow("ROV Override Torque:", self.spin_torque)

        self.spin_sand_probe = QDoubleSpinBox()
        self.spin_sand_probe.setRange(25.4, 88.9)
        self.spin_sand_probe.setSuffix(" mm")
        self.spin_sand_probe.valueChanged.connect(self._on_param_changed)
        form_rov.addRow("Sand Probe Nozzle Bore:", self.spin_sand_probe)

        self.combo_grade = QComboBox()
        self.combo_grade.addItems(["AISI 4130 / Inconel 625 Clad", "Super Duplex UNS S32750", "Forged F22 Alloy"])
        self.combo_grade.currentIndexChanged.connect(self._on_param_changed)
        form_rov.addRow("Metallurgy Grade:", self.combo_grade)

        self.tabs.addTab(tab_rov, "ROV Override & Sensors")

        left_panel.addWidget(self.tabs)

        # Status & Results Group
        grp_results = QGroupBox("Engineering Code Compliance (API Spec 17D / API Spec 6A)")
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
        self.preview = SubseaChokeValveSkidPreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_bore.setValue(p.choke_bore_dia_mm)
        self.spin_body_od.setValue(p.choke_body_od_mm)
        self.spin_pressure.setValue(p.design_pressure_mpa)
        idx_flg = self.combo_flange.findText(p.flange_class)
        if idx_flg >= 0:
            self.combo_flange.setCurrentIndex(idx_flg)
        idx_t = self.combo_trim.findData(p.trim_type)
        if idx_t >= 0:
            self.combo_trim.setCurrentIndex(idx_t)
        self.spin_skid_l.setValue(p.skid_length_mm)
        self.spin_skid_w.setValue(p.skid_width_mm)
        self.spin_skid_h.setValue(p.skid_height_mm)
        self.spin_inlet_od.setValue(p.inlet_pipe_od_mm)
        self.spin_outlet_od.setValue(p.outlet_pipe_od_mm)
        self.spin_torque.setValue(p.rov_override_torque_knm)
        self.spin_sand_probe.setValue(p.sand_detector_probe_dia_mm)
        idx_g = self.combo_grade.findText(p.steel_grade)
        if idx_g >= 0:
            self.combo_grade.setCurrentIndex(idx_g)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.choke_bore_dia_mm = self.spin_bore.value()
        p.choke_body_od_mm = self.spin_body_od.value()
        p.design_pressure_mpa = self.spin_pressure.value()
        p.flange_class = self.combo_flange.currentText()
        p.trim_type = self.combo_trim.currentData()
        p.skid_length_mm = self.spin_skid_l.value()
        p.skid_width_mm = self.spin_skid_w.value()
        p.skid_height_mm = self.spin_skid_h.value()
        p.inlet_pipe_od_mm = self.spin_inlet_od.value()
        p.outlet_pipe_od_mm = self.spin_outlet_od.value()
        p.rov_override_torque_knm = self.spin_torque.value()
        p.sand_detector_probe_dia_mm = self.spin_sand_probe.value()
        p.steel_grade = self.combo_grade.currentText()

        self._recalculate()

    def _recalculate(self):
        engine = SubseaChokeValveSkidEngine(self.params)
        report = engine.calculate()

        # Update HUD
        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Choke Body Lam\u00e9 Burst: {report.choke_body_hoop_stress_mpa:.1f} MPa (Util: {report.choke_body_stress_utilization:.3f})\n"
            f"API 10K Bolt Tension: {report.flange_bolt_tensile_stress_mpa:.1f} MPa (Util: {report.flange_bolt_utilization:.3f})\n"
            f"Sand Probe Nozzle Hoop: {report.sand_probe_nozzle_stress_mpa:.1f} MPa (Util: {report.sand_probe_utilization:.3f})\n"
            f"Skid Frame Flexure: {report.skid_frame_bending_stress_mpa:.1f} MPa (Util: {report.skid_frame_utilization:.3f})\n"
            f"Governing Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.choke_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
