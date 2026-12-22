"""
gui/dialogs/subsea_pipeline_laydown_head_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Pipeline Laydown Head & Rigging Bridle (Tekla 1026 / Ctrl+Shift+F9).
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

from core.subsea_pipeline_laydown_head_engine import (
    SubseaPipelineLaydownHeadParameters, SubseaPipelineLaydownHeadEngine,
    SubseaPipelineLaydownHeadReport, LaydownHeadType
)


class SubseaPipelineLaydownHeadPreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Subsea Pipeline Laydown Head & Rigging Bridle."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[SubseaPipelineLaydownHeadParameters] = None
        self.report: Optional[SubseaPipelineLaydownHeadReport] = None

    def update_data(self, params: SubseaPipelineLaydownHeadParameters, report: SubseaPipelineLaydownHeadReport):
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

        cx = w * 0.44
        cy = h * 0.52
        scale = min((w - 90) / (p.head_length_mm * 1.30), (h - 90) / 2000.0)

        hl_px = p.head_length_mm * scale
        pod_px = p.carrier_pipe_od_mm * scale
        barrel_r_px = (p.carrier_pipe_od_mm * 1.35 / 2.0) * scale

        left_x = cx - hl_px / 2.0
        right_x = cx + hl_px / 2.0

        # Centerline
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(left_x - 30), int(cy), int(right_x + 50), int(cy))

        # 1. Carrier Pipe Lead Section (Left)
        pipe_l_px = hl_px * 0.38
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawRect(QRectF(left_x, cy - pod_px / 2.0, pipe_l_px, pod_px))

        # 2. Forged Reducer Transition Collar
        red_l_px = hl_px * 0.14
        p_t1 = QPointF(left_x + pipe_l_px, cy - pod_px / 2.0)
        p_t2 = QPointF(left_x + pipe_l_px + red_l_px, cy - barrel_r_px)
        p_t3 = QPointF(left_x + pipe_l_px + red_l_px, cy + barrel_r_px)
        p_t4 = QPointF(left_x + pipe_l_px, cy + pod_px / 2.0)
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        painter.drawPolygon([p_t1, p_t2, p_t3, p_t4])

        # 3. Main Barrel Section
        bar_l_px = hl_px * 0.30
        barrel_x = left_x + pipe_l_px + red_l_px
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.setPen(QPen(QColor("#94a3b8"), 2.0))
        painter.drawRect(QRectF(barrel_x, cy - barrel_r_px, bar_l_px, barrel_r_px * 2.0))

        # 4. Bullnose Hemispherical Nose (Right)
        nose_l_px = hl_px * 0.18
        nose_rect = QRectF(barrel_x + bar_l_px - nose_l_px, cy - barrel_r_px, nose_l_px * 2.0, barrel_r_px * 2.0)
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 2.0))
        painter.drawPie(nose_rect, -90 * 16, 180 * 16)

        # 5. Dual Rigging Trunnion Padeye Hubs (Top & Bottom)
        trunnion_w_px = (p.trunnion_boss_od_mm) * scale * 0.55
        trunnion_h_px = (p.cheek_thk_mm) * scale * 1.5
        trunn_x = barrel_x + bar_l_px * 0.50

        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#f8fafc"), 1.5))
        # Top trunnion
        painter.drawRect(QRectF(trunn_x - trunnion_w_px / 2.0, cy - barrel_r_px - trunnion_h_px, trunnion_w_px, trunnion_h_px))
        # Bottom trunnion
        painter.drawRect(QRectF(trunn_x - trunnion_w_px / 2.0, cy + barrel_r_px, trunnion_w_px, trunnion_h_px))

        # Trunnion pin holes
        pin_r_px = (p.trunnion_pin_dia_mm / 2.0) * scale * 0.55
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.2))
        painter.drawEllipse(QPointF(trunn_x, cy - barrel_r_px - trunnion_h_px / 2.0), pin_r_px, pin_r_px)
        painter.drawEllipse(QPointF(trunn_x, cy + barrel_r_px + trunnion_h_px / 2.0), pin_r_px, pin_r_px)

        # 6. 4-Leg Rigging Bridle Slings & Apex Master Link
        apex_x = right_x + 90.0
        painter.setPen(QPen(QColor("#38bdf8"), 2.5, Qt.PenStyle.SolidLine))
        # Slings from top/bottom trunnions to apex
        painter.drawLine(QPointF(trunn_x, cy - barrel_r_px - trunnion_h_px / 2.0), QPointF(apex_x, cy))
        painter.drawLine(QPointF(trunn_x, cy + barrel_r_px + trunnion_h_px / 2.0), QPointF(apex_x, cy))

        # Apex Master Link
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#fbbf24"), 2.0))
        painter.drawEllipse(QPointF(apex_x, cy), 16.0, 16.0)
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawEllipse(QPointF(apex_x, cy), 8.0, 8.0)

        # 7. Seabed Landing Skid Rails (Bottom)
        skid_y = cy + barrel_r_px + 18.0
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.5))
        painter.drawRect(QRectF(left_x + 40.0, skid_y, hl_px * 0.70, 12.0))

        # 8. Flooding Needle Valve Receptacle
        v_x = barrel_x + bar_l_px * 0.20
        v_y = cy - barrel_r_px - 22.0
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.setPen(QPen(QColor("#34d399"), 1.5))
        painter.drawRect(QRectF(v_x - 10.0, v_y, 20.0, 22.0))
        # ROV Handle
        painter.setBrush(QBrush(QColor("#facc15")))
        painter.drawRect(QRectF(v_x - 16.0, v_y - 8.0, 32.0, 8.0))

        # 9. Zinc Bracelet Anode (Left)
        anode_w = 40.0 * scale
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.2))
        painter.drawRect(QRectF(left_x + 30.0, cy - pod_px / 2.0 - 5.0, anode_w, pod_px + 10.0))

        # Dimension / Status HUD Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(int(left_x), int(cy - pod_px / 2.0 - 15), f"\u00d8{p.carrier_pipe_od_mm:.0f}mm ({p.carrier_pipe_thk_mm:.1f}mm t)")
        painter.drawText(int(right_x - 20), int(cy + barrel_r_px + 45), f"L = {p.head_length_mm:.0f}mm")

        # Status badge
        badge_bg = QColor("#065f46") if r.status == "PASS" else QColor("#991b1b")
        badge_border = QColor("#34d399") if r.status == "PASS" else QColor("#f87171")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(QPen(badge_border, 1.5))
        badge_rect = QRectF(w - 180, 15, 165, 52)
        painter.drawRoundedRect(badge_rect, 6.0, 6.0)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 180, 20, 165, 22), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#cbd5e1"))
        painter.drawText(QRectF(w - 180, 42, 165, 18), Qt.AlignmentFlag.AlignCenter, r.governing_mode)


class SubseaPipelineLaydownHeadDialog(QDialog):
    """Configuration Dialog for Subsea Pipeline Laydown Head (Tekla 1026)."""
    applied = Signal(object)
    laydown_head_applied = applied

    def __init__(self, initial_params: Optional[SubseaPipelineLaydownHeadParameters] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Pipeline Laydown Head & Rigging Bridle (Tekla 1026)")
        self.resize(920, 560)
        self.params = initial_params or SubseaPipelineLaydownHeadParameters()
        self.engine = SubseaPipelineLaydownHeadEngine(self.params)
        self.current_report = self.engine.calculate()

        self._setup_ui()
        self.preview = self.canvas
        self._on_values_changed = self._update_calculation
        self._on_apply_clicked = self._on_apply
        self._update_calculation()

    @property
    def report(self):
        return self.current_report

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        # Left Column: Inputs & Controls
        left_layout = QVBoxLayout()
        tabs = QTabWidget()

        # Tab 1: Pipe & Barrel Dimensions
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_type = QComboBox()
        for t in LaydownHeadType:
            self.combo_type.addItem(t.value, t)
        form_geom.addRow("Head Configuration:", self.combo_type)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(200.0, 1200.0)
        self.spin_pipe_od.setValue(self.params.carrier_pipe_od_mm)
        self.spin_pipe_od.setSuffix(" mm")
        form_geom.addRow("Carrier Pipe OD:", self.spin_pipe_od)

        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(10.0, 60.0)
        self.spin_pipe_thk.setValue(self.params.carrier_pipe_thk_mm)
        self.spin_pipe_thk.setSuffix(" mm")
        form_geom.addRow("Pipe Wall Thickness:", self.spin_pipe_thk)

        self.spin_head_len = QDoubleSpinBox()
        self.spin_head_len.setRange(2000.0, 8000.0)
        self.spin_head_len.setSingleStep(100.0)
        self.spin_head_len.setValue(self.params.head_length_mm)
        self.spin_head_len.setSuffix(" mm")
        form_geom.addRow("Assembly Total Length:", self.spin_head_len)

        self.spin_pressure = QDoubleSpinBox()
        self.spin_pressure.setRange(5.0, 60.0)
        self.spin_pressure.setValue(self.params.design_pressure_mpa)
        self.spin_pressure.setSuffix(" MPa")
        form_geom.addRow("Hydrotest Pressure:", self.spin_pressure)

        tabs.addTab(tab_geom, "Pipeline & Barrel")

        # Tab 2: Rigging Trunnions & Bridle
        tab_rigging = QWidget()
        form_rigging = QFormLayout(tab_rigging)

        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(200.0, 6000.0)
        self.spin_tension.setSingleStep(50.0)
        self.spin_tension.setValue(self.params.laydown_wire_tension_kn)
        self.spin_tension.setSuffix(" kN")
        form_rigging.addRow("Laydown Wire Tension:", self.spin_tension)

        self.spin_pin_dia = QDoubleSpinBox()
        self.spin_pin_dia.setRange(80.0, 350.0)
        self.spin_pin_dia.setValue(self.params.trunnion_pin_dia_mm)
        self.spin_pin_dia.setSuffix(" mm")
        form_rigging.addRow("Trunnion Pin Diameter:", self.spin_pin_dia)

        self.spin_boss_od = QDoubleSpinBox()
        self.spin_boss_od.setRange(180.0, 700.0)
        self.spin_boss_od.setValue(self.params.trunnion_boss_od_mm)
        self.spin_boss_od.setSuffix(" mm")
        form_rigging.addRow("Trunnion Boss OD:", self.spin_boss_od)

        self.spin_cheek_thk = QDoubleSpinBox()
        self.spin_cheek_thk.setRange(30.0, 160.0)
        self.spin_cheek_thk.setValue(self.params.cheek_thk_mm)
        self.spin_cheek_thk.setSuffix(" mm")
        form_rigging.addRow("Cheek Plate Thickness:", self.spin_cheek_thk)

        self.spin_bridle_wire = QDoubleSpinBox()
        self.spin_bridle_wire.setRange(32.0, 120.0)
        self.spin_bridle_wire.setValue(self.params.bridle_wire_dia_mm)
        self.spin_bridle_wire.setSuffix(" mm")
        form_rigging.addRow("Bridle Sling Wire Dia:", self.spin_bridle_wire)

        self.spin_apex_ang = QDoubleSpinBox()
        self.spin_apex_ang.setRange(30.0, 90.0)
        self.spin_apex_ang.setValue(self.params.bridle_apex_angle_deg)
        self.spin_apex_ang.setSuffix(" deg")
        form_rigging.addRow("Bridle Apex Opening Angle:", self.spin_apex_ang)

        tabs.addTab(tab_rigging, "Rigging & Bridle")

        left_layout.addWidget(tabs)

        # Engineering Report Group
        grp_report = QGroupBox("DNV-ST-F101 / IMCA D 014 Verification")
        lay_rep = QGridLayout(grp_report)

        self.lbl_pin_shear = QLabel("-")
        self.lbl_bearing = QLabel("-")
        self.lbl_net_tens = QLabel("-")
        self.lbl_hoop = QLabel("-")
        self.lbl_sling = QLabel("-")

        lay_rep.addWidget(QLabel("Trunnion Pin Shear:"), 0, 0)
        lay_rep.addWidget(self.lbl_pin_shear, 0, 1)
        lay_rep.addWidget(QLabel("Boss Bearing Stress:"), 1, 0)
        lay_rep.addWidget(self.lbl_bearing, 1, 1)
        lay_rep.addWidget(QLabel("Cheek Net Tension:"), 2, 0)
        lay_rep.addWidget(self.lbl_net_tens, 2, 1)
        lay_rep.addWidget(QLabel("Hydrotest Hoop Stress:"), 3, 0)
        lay_rep.addWidget(self.lbl_hoop, 3, 1)
        lay_rep.addWidget(QLabel("Bridle Sling Tension:"), 4, 0)
        lay_rep.addWidget(self.lbl_sling, 4, 1)

        left_layout.addWidget(grp_report)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_apply = QPushButton("Apply to Model")
        btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        btn_apply.clicked.connect(self._on_apply)
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(btn_apply)
        btn_layout.addWidget(btn_close)
        left_layout.addLayout(btn_layout)

        main_layout.addLayout(left_layout, 1)

        # Right Column: Live 2D CAD Canvas
        self.canvas = SubseaPipelineLaydownHeadPreviewWidget(self)
        main_layout.addWidget(self.canvas, 2)

        # Wire inputs to live recalculation
        self.combo_type.currentIndexChanged.connect(self._update_calculation)
        self.spin_pipe_od.valueChanged.connect(self._update_calculation)
        self.spin_pipe_thk.valueChanged.connect(self._update_calculation)
        self.spin_head_len.valueChanged.connect(self._update_calculation)
        self.spin_pressure.valueChanged.connect(self._update_calculation)
        self.spin_tension.valueChanged.connect(self._update_calculation)
        self.spin_pin_dia.valueChanged.connect(self._update_calculation)
        self.spin_boss_od.valueChanged.connect(self._update_calculation)
        self.spin_cheek_thk.valueChanged.connect(self._update_calculation)
        self.spin_bridle_wire.valueChanged.connect(self._update_calculation)
        self.spin_apex_ang.valueChanged.connect(self._update_calculation)

    def _update_calculation(self):
        p = self.params
        p.head_type = self.combo_type.currentData()
        p.carrier_pipe_od_mm = self.spin_pipe_od.value()
        p.carrier_pipe_thk_mm = self.spin_pipe_thk.value()
        p.head_length_mm = self.spin_head_len.value()
        p.design_pressure_mpa = self.spin_pressure.value()
        p.laydown_wire_tension_kn = self.spin_tension.value()
        p.trunnion_pin_dia_mm = self.spin_pin_dia.value()
        p.trunnion_boss_od_mm = self.spin_boss_od.value()
        p.cheek_thk_mm = self.spin_cheek_thk.value()
        p.bridle_wire_dia_mm = self.spin_bridle_wire.value()
        p.bridle_apex_angle_deg = self.spin_apex_ang.value()

        self.engine.params = p
        self.current_report = self.engine.calculate()
        r = self.current_report

        self.lbl_pin_shear.setText(f"{r.pin_shear_stress_mpa:.1f} MPa (Util: {r.pin_shear_utilization:.3f})")
        self.lbl_bearing.setText(f"{r.trunnion_bearing_stress_mpa:.1f} MPa (Util: {r.trunnion_bearing_utilization:.3f})")
        self.lbl_net_tens.setText(f"{r.cheek_net_tension_stress_mpa:.1f} MPa (Util: {r.cheek_tension_utilization:.3f})")
        self.lbl_hoop.setText(f"{r.hydrotest_hoop_stress_mpa:.1f} MPa (Util: {r.hydrotest_hoop_utilization:.3f})")
        self.lbl_sling.setText(f"{r.bridle_sling_tension_kn:.1f} kN (Util: {r.bridle_sling_utilization:.3f})")

        self.canvas.update_data(p, r)

    def _on_apply(self):
        self._update_calculation()
        self.applied.emit(self.params)
