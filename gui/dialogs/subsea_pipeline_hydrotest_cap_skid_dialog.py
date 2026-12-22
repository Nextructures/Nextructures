"""
gui/dialogs/subsea_pipeline_hydrotest_cap_skid_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Pipeline
Pre-Commissioning Flooding & Hydrotest Cap Skid (Tekla Component 1037).
Shortcut: Ctrl+Alt+Shift+Y.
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

from core.subsea_pipeline_hydrotest_cap_skid_engine import (
    SubseaPipelineHydrotestCapSkidParameters, SubseaPipelineHydrotestCapSkidReport,
    SubseaPipelineHydrotestCapSkidEngine, HydrotestCapType
)


class SubseaPipelineHydrotestCapSkidPreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the tubular roll-cage chassis,
    mudmat skid foundation, forged collet test cap head, locking sleeve piston,
    tie-in stub, ROV valve manifold block, hot-stab receptacle, and lifting padeyes.
    """

    def __init__(self, params: SubseaPipelineHydrotestCapSkidParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaPipelineHydrotestCapSkidEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaPipelineHydrotestCapSkidParameters, report: SubseaPipelineHydrotestCapSkidReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.60

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w, h) / 2400.0

        skid_w = p.skid_length_mm * scale
        skid_h = p.skid_height_mm * scale

        # 1. Mudmat Baseplate & Skid Runners
        base_y = cy + skid_h / 2.0
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawRect(QRectF(cx - skid_w / 2.0 - 15, base_y - 8, skid_w + 30, 16))

        # 2. Tubular Roll-Cage Outer Boundary Frame
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#0284c7"), 4))
        frame_rect = QRectF(cx - skid_w / 2.0, cy - skid_h / 2.0, skid_w, skid_h)
        painter.drawRoundedRect(frame_rect, 6, 6)

        # Diagonal K-brace struts on frame
        painter.setPen(QPen(QColor("#0369a1"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(cx - skid_w / 2.0, cy - skid_h / 2.0, cx, cy)
        painter.drawLine(cx + skid_w / 2.0, cy - skid_h / 2.0, cx, cy)

        # 3. Pipeline Tie-In Stub Pipe (Entering from left)
        pipe_r = (p.pipeline_od_mm / 2.0) * scale
        pipe_y = cy + 20.0
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.drawRect(QRectF(cx - skid_w / 2.0 - 40, pipe_y - pipe_r, skid_w * 0.35, pipe_r * 2.0))

        # 4. Forged Collet Test Cap Body Head (Center)
        cap_r = (p.cap_body_od_mm / 2.0) * scale
        cap_len = 450.0 * scale
        cap_x = cx - 20.0
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.drawRoundedRect(QRectF(cap_x, pipe_y - cap_r, cap_len, cap_r * 2.0), 4, 4)

        # Collet locking sleeve ring
        sleeve_r = cap_r + 8
        painter.setBrush(QBrush(QColor("#b45309")))
        painter.drawRect(QRectF(cap_x + 30, pipe_y - sleeve_r, cap_len * 0.5, sleeve_r * 2.0))

        # 5. ROV Valve Manifold Block & Dual Stems (Top of cap)
        mb_w = 140.0 * scale
        mb_h = 100.0 * scale
        mb_x = cx - 10.0
        mb_y = pipe_y - cap_r - mb_h - 15
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.setPen(QPen(QColor("#059669"), 2))
        painter.drawRect(QRectF(mb_x, mb_y, mb_w, mb_h))

        # Dual needle valve T-handles
        painter.setPen(QPen(QColor("#047857"), 3))
        painter.drawLine(mb_x + 25, mb_y, mb_x + 25, mb_y - 25)
        painter.drawLine(mb_x + 10, mb_y - 25, mb_x + 40, mb_y - 25)
        painter.drawLine(mb_x + mb_w - 25, mb_y, mb_x + mb_w - 25, mb_y - 25)
        painter.drawLine(mb_x + mb_w - 40, mb_y - 25, mb_x + mb_w - 10, mb_y - 25)

        # 6. Top Corner Rigging Lifting Padeyes
        top_y = cy - skid_h / 2.0
        painter.setBrush(QBrush(QColor("#e11d48")))
        painter.setPen(QPen(QColor("#be123c"), 2))
        painter.drawRoundedRect(QRectF(cx - skid_w / 2.0 + 10, top_y - 22, 28, 22), 3, 3)
        painter.drawRoundedRect(QRectF(cx + skid_w / 2.0 - 38, top_y - 22, 28, 22), 3, 3)

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Subsea Hydrotest Cap Skid (Tekla 1037)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"Pipeline: {p.pipeline_nominal_size_inch:.0f}\" NB (\u00d8{p.pipeline_od_mm:.1f} mm) | Hydrotest Pressure: {p.hydrotest_pressure_mpa:.1f} MPa ({p.hydrotest_pressure_mpa*10:.0f} bar)")
        painter.drawText(20, 64, f"End Thrust Force: {r.end_thrust_force_kn:.1f} kN | Collet Finger Shear: {r.collet_finger_shear_stress_mpa:.1f} MPa (Util: {r.collet_finger_utilization:.3f})")
        painter.drawText(20, 80, f"Cap Body Hoop Stress: {r.cap_hoop_stress_mpa:.1f} MPa (Util: {r.cap_hoop_utilization:.3f})")
        painter.drawText(20, 96, f"Roll-Cage Snag Bending: {r.frame_snag_bending_stress_mpa:.1f} MPa | Padeye Bearing: {r.padeye_bearing_stress_mpa:.1f} MPa")

        # Status badge
        is_pass = r.status == "PASS"
        badge_bg = QColor("#10b981") if is_pass else QColor("#ef4444")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 180, 16, 160, 28), 6, 6)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 180, 16, 160, 28), Qt.AlignmentFlag.AlignCenter,
                         f"{r.status}: UTIL {r.overall_utilization:.3f}")


class SubseaPipelineHydrotestCapSkidDialog(QDialog):
    """
    Tekla Structures 2022 Parity interactive dialog for Subsea Pipeline
    Pre-Commissioning Flooding & Hydrotest Cap Skid (Component 1037 / Ctrl+Alt+Shift+Y).
    """

    hydrotest_applied = Signal(dict)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj or {}
        self.params = SubseaPipelineHydrotestCapSkidParameters()
        self._updating = False

        self.setWindowTitle("Subsea Pipeline Hydrotest Cap Skid (Tekla 1037) - API 6H / ASME B31.8")
        self.resize(1020, 660)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Cap Head & Pipe
        tab_cap = QWidget()
        form_cap = QFormLayout(tab_cap)

        self.combo_type = QComboBox()
        for t in HydrotestCapType:
            self.combo_type.addItem(t.value.replace("_", " ").title(), t)
        self.combo_type.currentIndexChanged.connect(self._on_param_changed)
        form_cap.addRow("Cap Locking Style:", self.combo_type)

        self.spin_pipe_nominal = QDoubleSpinBox()
        self.spin_pipe_nominal.setRange(4.0, 48.0)
        self.spin_pipe_nominal.setSuffix(" in")
        self.spin_pipe_nominal.valueChanged.connect(self._on_param_changed)
        form_cap.addRow("Pipe Nominal Bore:", self.spin_pipe_nominal)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(100.0, 1300.0)
        self.spin_pipe_od.setSuffix(" mm")
        self.spin_pipe_od.valueChanged.connect(self._on_param_changed)
        form_cap.addRow("Pipe Outer Dia:", self.spin_pipe_od)

        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(10.0, 60.0)
        self.spin_pipe_thk.setSuffix(" mm")
        self.spin_pipe_thk.valueChanged.connect(self._on_param_changed)
        form_cap.addRow("Pipe Wall Thk:", self.spin_pipe_thk)

        self.spin_pressure = QDoubleSpinBox()
        self.spin_pressure.setRange(10.0, 70.0)
        self.spin_pressure.setSuffix(" MPa")
        self.spin_pressure.valueChanged.connect(self._on_param_changed)
        form_cap.addRow("Hydrotest Test Pressure:", self.spin_pressure)

        self.spin_cap_od = QDoubleSpinBox()
        self.spin_cap_od.setRange(300.0, 1100.0)
        self.spin_cap_od.setSuffix(" mm")
        self.spin_cap_od.valueChanged.connect(self._on_param_changed)
        form_cap.addRow("Cap Forged Body OD:", self.spin_cap_od)

        self.spin_cap_thk = QDoubleSpinBox()
        self.spin_cap_thk.setRange(25.0, 100.0)
        self.spin_cap_thk.setSuffix(" mm")
        self.spin_cap_thk.valueChanged.connect(self._on_param_changed)
        form_cap.addRow("Cap Body Wall Thk:", self.spin_cap_thk)

        self.tabs.addTab(tab_cap, "Cap Head & Pipe")

        # Tab 2: Collet & Skid Frame
        tab_frame = QWidget()
        form_frame = QFormLayout(tab_frame)

        self.spin_finger_count = QSpinBox()
        self.spin_finger_count.setRange(8, 32)
        self.spin_finger_count.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Collet Locking Fingers:", self.spin_finger_count)

        self.spin_finger_w = QDoubleSpinBox()
        self.spin_finger_w.setRange(30.0, 120.0)
        self.spin_finger_w.setSuffix(" mm")
        self.spin_finger_w.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Finger Width:", self.spin_finger_w)

        self.spin_skid_len = QDoubleSpinBox()
        self.spin_skid_len.setRange(1200.0, 3500.0)
        self.spin_skid_len.setSuffix(" mm")
        self.spin_skid_len.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Skid Frame Length:", self.spin_skid_len)

        self.spin_skid_wid = QDoubleSpinBox()
        self.spin_skid_wid.setRange(1000.0, 2500.0)
        self.spin_skid_wid.setSuffix(" mm")
        self.spin_skid_wid.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Skid Frame Width:", self.spin_skid_wid)

        self.spin_skid_h = QDoubleSpinBox()
        self.spin_skid_h.setRange(1000.0, 2500.0)
        self.spin_skid_h.setSuffix(" mm")
        self.spin_skid_h.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Skid Frame Height:", self.spin_skid_h)

        self.spin_snag_load = QDoubleSpinBox()
        self.spin_snag_load.setRange(15.0, 120.0)
        self.spin_snag_load.setSuffix(" kN")
        self.spin_snag_load.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("ROV Snag Load:", self.spin_snag_load)

        self.spin_dry_weight = QDoubleSpinBox()
        self.spin_dry_weight.setRange(20.0, 150.0)
        self.spin_dry_weight.setSuffix(" kN")
        self.spin_dry_weight.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Total Dry Weight:", self.spin_dry_weight)

        self.spin_anodes = QSpinBox()
        self.spin_anodes.setRange(2, 12)
        self.spin_anodes.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Sacrificial Anodes:", self.spin_anodes)

        self.tabs.addTab(tab_frame, "Collet & Skid Frame")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+Y)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = SubseaPipelineHydrotestCapSkidPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_type.findData(p.cap_type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self.spin_pipe_nominal.setValue(p.pipeline_nominal_size_inch)
        self.spin_pipe_od.setValue(p.pipeline_od_mm)
        self.spin_pipe_thk.setValue(p.pipeline_wall_thk_mm)
        self.spin_pressure.setValue(p.hydrotest_pressure_mpa)
        self.spin_cap_od.setValue(p.cap_body_od_mm)
        self.spin_cap_thk.setValue(p.cap_body_wall_thk_mm)
        self.spin_finger_count.setValue(p.collet_finger_count)
        self.spin_finger_w.setValue(p.collet_finger_width_mm)
        self.spin_skid_len.setValue(p.skid_length_mm)
        self.spin_skid_wid.setValue(p.skid_width_mm)
        self.spin_skid_h.setValue(p.skid_height_mm)
        self.spin_snag_load.setValue(p.rov_snag_load_kn)
        self.spin_dry_weight.setValue(p.skid_dry_weight_kn)
        self.spin_anodes.setValue(p.anode_count)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.cap_type = self.combo_type.currentData()
        p.pipeline_nominal_size_inch = self.spin_pipe_nominal.value()
        p.pipeline_od_mm = self.spin_pipe_od.value()
        p.pipeline_wall_thk_mm = self.spin_pipe_thk.value()
        p.hydrotest_pressure_mpa = self.spin_pressure.value()
        p.cap_body_od_mm = self.spin_cap_od.value()
        p.cap_body_wall_thk_mm = self.spin_cap_thk.value()
        p.collet_finger_count = self.spin_finger_count.value()
        p.collet_finger_width_mm = self.spin_finger_w.value()
        p.skid_length_mm = self.spin_skid_len.value()
        p.skid_width_mm = self.spin_skid_wid.value()
        p.skid_height_mm = self.spin_skid_h.value()
        p.rov_snag_load_kn = self.spin_snag_load.value()
        p.skid_dry_weight_kn = self.spin_dry_weight.value()
        p.anode_count = self.spin_anodes.value()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaPipelineHydrotestCapSkidEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        is_pass = report.status == "PASS"
        color = "#10b981" if is_pass else "#ef4444"
        self.lbl_status.setText(
            f"Status: {report.status} | Util: {report.overall_utilization:.3f} | Governing: {report.governing_mode}"
        )
        self.lbl_status.setStyleSheet(
            f"padding: 6px; font-weight: bold; border-radius: 4px; background-color: {color}; color: white;"
        )

    def _on_apply(self):
        data = {
            "component": "SubseaPipelineHydrotestCapSkid",
            "macro": "1037",
            "params": self.params,
            "report": SubseaPipelineHydrotestCapSkidEngine(self.params).calculate()
        }
        self.hydrotest_applied.emit(data)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            self.accept()
