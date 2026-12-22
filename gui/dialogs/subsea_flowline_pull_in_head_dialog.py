"""
gui/dialogs/subsea_flowline_pull_in_head_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Flowline First-End Pull-In Head & Laydown Rigging Sled (Tekla 1027 / Ctrl+Shift+F7).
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

from core.subsea_flowline_pull_in_head_engine import (
    SubseaFlowlinePullInHeadParameters, SubseaFlowlinePullInHeadEngine,
    SubseaFlowlinePullInHeadReport, PullInHeadProfileType
)


class SubseaFlowlinePullInHeadPreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Subsea Flowline Pull-In Head & Laydown Sled."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[SubseaFlowlinePullInHeadParameters] = None
        self.report: Optional[SubseaFlowlinePullInHeadReport] = None

    def update_data(self, params: SubseaFlowlinePullInHeadParameters, report: SubseaFlowlinePullInHeadReport):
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

        cx = w * 0.48
        cy = h * 0.50
        scale = min((w - 70) / (p.head_length_mm * 1.15), (h - 70) / 1800.0)

        hl_px = p.head_length_mm * scale
        pod_px = p.carrier_pipe_od_mm * scale
        shroud_r_px = (p.shroud_od_mm / 2.0) * scale

        left_x = cx - hl_px / 2.0
        right_x = cx + hl_px / 2.0

        # Centerline
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(left_x - 20), int(cy), int(right_x + 30), int(cy))

        # 1. Carrier Flowline Section (Left)
        pipe_l_px = hl_px * 0.40
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawRect(QRectF(left_x, cy - pod_px / 2.0, pipe_l_px, pod_px))

        # 2. Forged Reducer Transition Collar
        red_l_px = hl_px * 0.15
        p_t1 = QPointF(left_x + pipe_l_px, cy - pod_px / 2.0)
        p_t2 = QPointF(left_x + pipe_l_px + red_l_px, cy - shroud_r_px)
        p_t3 = QPointF(left_x + pipe_l_px + red_l_px, cy + shroud_r_px)
        p_t4 = QPointF(left_x + pipe_l_px, cy + pod_px / 2.0)
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        painter.drawPolygon([p_t1, p_t2, p_t3, p_t4])

        # 3. Collet Hub Protective Shroud Barrel
        shroud_l_px = hl_px * 0.20
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.setPen(QPen(QColor("#94a3b8"), 2.0))
        painter.drawRect(QRectF(left_x + pipe_l_px + red_l_px, cy - shroud_r_px, shroud_l_px, shroud_r_px * 2.0))

        # 4. Forged Bullnose Pull-In Head Conical Body (Right)
        nose_l_px = hl_px * 0.25
        boss_r_px = (p.pin_boss_od_mm / 2.0) * scale
        p_n1 = QPointF(right_x - nose_l_px, cy - shroud_r_px)
        p_n2 = QPointF(right_x, cy - boss_r_px)
        p_n3 = QPointF(right_x, cy + boss_r_px)
        p_n4 = QPointF(right_x - nose_l_px, cy + shroud_r_px)
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#94a3b8"), 2.0))
        painter.drawPolygon([p_n1, p_n2, p_n3, p_n4])

        # 5. Bullnose Pin Socket Hole & Cheeks
        pin_r_px = (p.pin_hole_dia_mm / 2.0) * scale
        pin_cx = right_x - nose_l_px * 0.35
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        painter.drawEllipse(QPointF(pin_cx, cy), pin_r_px, pin_r_px)

        # 6. Laydown Rigging Trunnions (Top & Bottom)
        trunn_r_px = (p.laydown_trunnion_dia_mm / 2.0) * scale
        trunn_x = left_x + pipe_l_px + red_l_px * 0.5
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.setPen(QPen(QColor("#fef08a"), 1.2))
        painter.drawRect(QRectF(trunn_x - trunn_r_px, cy - shroud_r_px - 22.0, trunn_r_px * 2.0, 22.0))
        painter.drawRect(QRectF(trunn_x - trunn_r_px, cy + shroud_r_px, trunn_r_px * 2.0, 22.0))

        # 7. Seabed Laydown Skid Rail Runners (Bottom)
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#334155"), 1.5))
        skid_y = cy + shroud_r_px + 24.0
        painter.drawRect(QRectF(left_x + 20.0, skid_y, hl_px - 40.0, 16.0))

        # 8. Sacrificial Zinc Bracelet Anode
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#f8fafc"), 1.0))
        anode_w = max(10.0, 300.0 * scale)
        painter.drawRect(QRectF(left_x + pipe_l_px * 0.5, cy - pod_px / 2.0 - 6.0, anode_w, pod_px + 12.0))

        # Text Dimension Labels
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(QRectF(left_x, skid_y + 20.0, hl_px, 18.0),
                         Qt.AlignmentFlag.AlignCenter, f"Assembly Length {p.head_length_mm:.0f} mm")
        painter.drawText(QRectF(right_x - 120.0, cy - boss_r_px - 22.0, 120.0, 18.0),
                         Qt.AlignmentFlag.AlignRight, f"Pin \u00d8{p.pin_hole_dia_mm:.0f} mm")

        # 9. HUD Engineering Data Box
        hud_w = 230
        hud_h = 95
        hud_x = w - hud_w - 15
        hud_y = 15

        painter.setBrush(QBrush(QColor(15, 23, 42, 225)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(QRectF(hud_x, hud_y, hud_w, hud_h), 6.0, 6.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(hud_x + 10, hud_y + 18, f"Pull-In Line Tension: {p.pull_in_wire_tension_kn:.0f} kN")
        painter.drawText(hud_x + 10, hud_y + 34, f"Pin Shear Stress: {r.pin_double_shear_stress_mpa:.1f} MPa ({r.pin_shear_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 50, f"Cheek Bearing: {r.cheek_bearing_stress_mpa:.1f} MPa ({r.cheek_bearing_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 66, f"Cheek Tension: {r.cheek_net_tension_stress_mpa:.1f} MPa ({r.cheek_tension_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 82, f"Hydrotest Hoop: {r.hydrotest_hoop_stress_mpa:.1f} MPa ({r.hydrotest_hoop_utilization * 100:.1f}%)")

        # 10. Status & Utilization Badge
        badge_color = QColor("#22c55e") if r.status == "PASS" else QColor("#ef4444")
        painter.setBrush(QBrush(badge_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(15, 15, 170, 30), 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(15, 15, 170, 30), Qt.AlignmentFlag.AlignCenter,
                         f"{r.status} (UR: {r.overall_utilization:.3f})")


class SubseaFlowlinePullInHeadDialog(QDialog):
    """
    Parameter configuration dialog for Subsea Flowline Pull-In Head & Laydown Sled (Tekla 1027).
    """
    pull_head_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Flowline First-End Pull-In Head & Laydown Sled (Tekla 1027)")
        self.resize(920, 620)
        self.params = SubseaFlowlinePullInHeadParameters()
        self.report: Optional[SubseaFlowlinePullInHeadReport] = None
        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QHBoxLayout(self)

        # Left Column: Tabs
        left_layout = QVBoxLayout()
        tabs = QTabWidget()

        # Tab 1: Flowline & Head Dimensions
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(150.0, 900.0)
        self.spin_pipe_od.setValue(self.params.carrier_pipe_od_mm)
        self.spin_pipe_od.setSuffix(" mm")
        self.spin_pipe_od.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Flowline Outer Dia:", self.spin_pipe_od)

        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(10.0, 50.0)
        self.spin_pipe_thk.setValue(self.params.carrier_pipe_thk_mm)
        self.spin_pipe_thk.setSuffix(" mm")
        self.spin_pipe_thk.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Pipe Wall Thickness:", self.spin_pipe_thk)

        self.spin_head_len = QDoubleSpinBox()
        self.spin_head_len.setRange(2000.0, 8000.0)
        self.spin_head_len.setValue(self.params.head_length_mm)
        self.spin_head_len.setSuffix(" mm")
        self.spin_head_len.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Pull-In Head Length:", self.spin_head_len)

        self.spin_shroud_od = QDoubleSpinBox()
        self.spin_shroud_od.setRange(350.0, 1200.0)
        self.spin_shroud_od.setValue(self.params.shroud_od_mm)
        self.spin_shroud_od.setSuffix(" mm")
        self.spin_shroud_od.valueChanged.connect(self._on_values_changed)
        form_geom.addRow("Collet Shroud Outer Dia:", self.spin_shroud_od)

        self.combo_type = QComboBox()
        for t in PullInHeadProfileType:
            self.combo_type.addItem(t.value, t)
        self.combo_type.currentIndexChanged.connect(self._on_values_changed)
        form_geom.addRow("Pull-In Head Profile:", self.combo_type)

        tabs.addTab(tab_geom, "Flowline & Head")

        # Tab 2: Pull-In Pin & Cheeks
        tab_pin = QWidget()
        form_pin = QFormLayout(tab_pin)

        self.spin_pin_dia = QDoubleSpinBox()
        self.spin_pin_dia.setRange(60.0, 250.0)
        self.spin_pin_dia.setValue(self.params.pin_hole_dia_mm)
        self.spin_pin_dia.setSuffix(" mm")
        self.spin_pin_dia.valueChanged.connect(self._on_values_changed)
        form_pin.addRow("Pull-In Pin Hole Dia:", self.spin_pin_dia)

        self.spin_boss_od = QDoubleSpinBox()
        self.spin_boss_od.setRange(150.0, 600.0)
        self.spin_boss_od.setValue(self.params.pin_boss_od_mm)
        self.spin_boss_od.setSuffix(" mm")
        self.spin_boss_od.valueChanged.connect(self._on_values_changed)
        form_pin.addRow("Pin Boss Outer Dia:", self.spin_boss_od)

        self.spin_cheek_thk = QDoubleSpinBox()
        self.spin_cheek_thk.setRange(30.0, 160.0)
        self.spin_cheek_thk.setValue(self.params.cheek_thk_mm)
        self.spin_cheek_thk.setSuffix(" mm")
        self.spin_cheek_thk.valueChanged.connect(self._on_values_changed)
        form_pin.addRow("Cheek Plate Thickness:", self.spin_cheek_thk)

        self.spin_trunnion_dia = QDoubleSpinBox()
        self.spin_trunnion_dia.setRange(100.0, 400.0)
        self.spin_trunnion_dia.setValue(self.params.laydown_trunnion_dia_mm)
        self.spin_trunnion_dia.setSuffix(" mm")
        self.spin_trunnion_dia.valueChanged.connect(self._on_values_changed)
        form_pin.addRow("Laydown Trunnion Dia:", self.spin_trunnion_dia)

        tabs.addTab(tab_pin, "Pin & Rigging")

        # Tab 3: Loads & Hydrotest Pressure
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(300.0, 5000.0)
        self.spin_tension.setValue(self.params.pull_in_wire_tension_kn)
        self.spin_tension.setSuffix(" kN")
        self.spin_tension.valueChanged.connect(self._on_values_changed)
        form_loads.addRow("Winch Line Pull Tension:", self.spin_tension)

        self.spin_pressure = QDoubleSpinBox()
        self.spin_pressure.setRange(5.0, 70.0)
        self.spin_pressure.setValue(self.params.design_pressure_mpa)
        self.spin_pressure.setSuffix(" MPa")
        self.spin_pressure.valueChanged.connect(self._on_values_changed)
        form_loads.addRow("Pre-Comm Hydrotest Pressure:", self.spin_pressure)

        tabs.addTab(tab_loads, "Tension & Pressure")

        left_layout.addWidget(tabs)

        # Dialog Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Tekla 1027)")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)

        left_layout.addLayout(btn_layout)
        main_layout.addLayout(left_layout, 1)

        # Right Column: Live 2D Preview Canvas
        self.preview = SubseaFlowlinePullInHeadPreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _on_values_changed(self):
        self.params.carrier_pipe_od_mm = self.spin_pipe_od.value()
        self.params.carrier_pipe_thk_mm = self.spin_pipe_thk.value()
        self.params.head_length_mm = self.spin_head_len.value()
        self.params.shroud_od_mm = self.spin_shroud_od.value()
        self.params.head_type = self.combo_type.currentData()
        self.params.pin_hole_dia_mm = self.spin_pin_dia.value()
        self.params.pin_boss_od_mm = self.spin_boss_od.value()
        self.params.cheek_thk_mm = self.spin_cheek_thk.value()
        self.params.laydown_trunnion_dia_mm = self.spin_trunnion_dia.value()
        self.params.pull_in_wire_tension_kn = self.spin_tension.value()
        self.params.design_pressure_mpa = self.spin_pressure.value()

        self._recalculate()

    def _sync_inputs_from_params(self):
        self.spin_pipe_od.setValue(self.params.carrier_pipe_od_mm)
        self.spin_pipe_thk.setValue(self.params.carrier_pipe_thk_mm)
        self.spin_head_len.setValue(self.params.head_length_mm)
        self.spin_shroud_od.setValue(self.params.shroud_od_mm)
        idx_t = self.combo_type.findData(self.params.head_type)
        if idx_t >= 0:
            self.combo_type.setCurrentIndex(idx_t)
        self.spin_pin_dia.setValue(self.params.pin_hole_dia_mm)
        self.spin_boss_od.setValue(self.params.pin_boss_od_mm)
        self.spin_cheek_thk.setValue(self.params.cheek_thk_mm)
        self.spin_trunnion_dia.setValue(self.params.laydown_trunnion_dia_mm)
        self.spin_tension.setValue(self.params.pull_in_wire_tension_kn)
        self.spin_pressure.setValue(self.params.design_pressure_mpa)

    def _recalculate(self):
        engine = SubseaFlowlinePullInHeadEngine(self.params)
        self.report = engine.calculate()
        self.preview.update_data(self.params, self.report)

    def _on_apply_clicked(self):
        self._recalculate()
        self.pull_head_applied.emit(self.report)
        self.accept()
