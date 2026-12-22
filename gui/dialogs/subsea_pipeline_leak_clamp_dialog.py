"""
gui/dialogs/subsea_pipeline_leak_clamp_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Pipeline Pinhole / Enclosure Leak Repair Clamp (Tekla Component 1053).
Shortcut: Ctrl+Alt+Shift+E.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.subsea_pipeline_leak_clamp_engine import (
    SubseaPipelineLeakClampParameters, SubseaPipelineLeakClampReport,
    SubseaPipelineLeakClampEngine, LeakClampEnclosureType
)


class SubseaPipelineLeakClampPreviewWidget(QWidget):
    """
    Real-time 2D CAD cross-section & elevation canvas rendering the Subsea Pipeline Leak Clamp,
    upper/lower forged shells, dovetail gasket, bolted flanges, and alignment hinge.
    """

    def __init__(self, params: SubseaPipelineLeakClampParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaPipelineLeakClampEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaPipelineLeakClampParameters, report: SubseaPipelineLeakClampReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.50

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        scale = min((w * 0.55) / (p.clamp_shell_outer_dia_mm * 1.5), (h * 0.65) / (p.clamp_shell_outer_dia_mm * 1.5))

        pipe_r_px = (p.pipeline_outer_dia_mm / 2.0) * scale
        shell_r_px = (p.clamp_shell_outer_dia_mm / 2.0) * scale
        flange_w_px = 65.0

        # 1. Pipeline Cross-Section (Center)
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawEllipse(QPointF(cx, cy), pipe_r_px, pipe_r_px)
        # Bore
        pipe_bore_r = pipe_r_px - (p.pipeline_wall_thk_mm * scale * 1.5)
        painter.setPen(QPen(QColor("#475569"), 1, Qt.PenStyle.DashLine))
        painter.drawEllipse(QPointF(cx, cy), pipe_bore_r, pipe_bore_r)

        # 2. Upper Forged Half-Shell Body
        painter.setPen(QPen(QColor("#eab308"), 2.5))
        painter.setBrush(QBrush(QColor("#ca8a04", 160)))
        # Upper arc + side flanges
        rect_shell_top = QRectF(cx - shell_r_px, cy - shell_r_px, shell_r_px * 2.0, shell_r_px * 2.0)
        painter.drawPie(rect_shell_top, 0 * 16, 180 * 16)
        # Left upper flange
        painter.drawRect(QRectF(cx - shell_r_px - flange_w_px, cy - 25, flange_w_px, 25))
        # Right upper flange
        painter.drawRect(QRectF(cx + shell_r_px, cy - 25, flange_w_px, 25))

        # 3. Lower Forged Half-Shell Body
        painter.setPen(QPen(QColor("#ca8a04"), 2.5))
        painter.setBrush(QBrush(QColor("#a16207", 160)))
        # Lower arc + side flanges
        rect_shell_bot = QRectF(cx - shell_r_px, cy - shell_r_px, shell_r_px * 2.0, shell_r_px * 2.0)
        painter.drawPie(rect_shell_bot, 180 * 16, 180 * 16)
        # Left lower flange
        painter.drawRect(QRectF(cx - shell_r_px - flange_w_px, cy, flange_w_px, 25))
        # Right lower flange
        painter.drawRect(QRectF(cx + shell_r_px, cy, flange_w_px, 25))

        # 4. Dovetail Gasket Seal Gland
        painter.setPen(QPen(QColor("#0f172a"), 2))
        painter.setBrush(QBrush(QColor("#020617")))
        painter.drawRect(QRectF(cx - shell_r_px + 10, cy - 5, shell_r_px * 2.0 - 20, 10))

        # 5. Preloaded Side Flange Studs (Left & Right)
        painter.setPen(QPen(QColor("#cbd5e1"), 2))
        painter.setBrush(QBrush(QColor("#94a3b8")))
        # Left stud
        lx_stud = cx - shell_r_px - flange_w_px * 0.5
        painter.drawRect(QRectF(lx_stud - 8, cy - 38, 16, 76))
        # Right stud
        rx_stud = cx + shell_r_px + flange_w_px * 0.5
        painter.drawRect(QRectF(rx_stud - 8, cy - 38, 16, 76))

        # 6. Longitudinal Alignment Hinge (Far Left)
        hx = cx - shell_r_px - flange_w_px - 18
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor("#c2410c")))
        painter.drawRoundedRect(QRectF(hx - 12, cy - 20, 24, 40), 6.0, 6.0)
        painter.setBrush(QBrush(QColor("#fed7aa")))
        painter.drawEllipse(QPointF(hx, cy), 6, 6)

        # 7. Chemical Sealant Injection Ports (Top)
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#b91c1c")))
        painter.drawRect(QRectF(cx - 12, cy - shell_r_px - 28, 24, 28))
        painter.drawLine(int(cx), int(cy - shell_r_px - 28), int(cx), int(cy - shell_r_px - 40))

        # 8. API 17D Hot-Stab ROV Panel (Right offset)
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.drawRoundedRect(QRectF(cx + shell_r_px * 0.6, cy - shell_r_px - 20, 36, 26), 4.0, 4.0)

        # 9. Polyurethane Support Base Cradle (Bottom)
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor("#059669")))
        painter.drawRoundedRect(QRectF(cx - shell_r_px * 0.8, cy + shell_r_px + 8, shell_r_px * 1.6, 22), 4.0, 4.0)

        # Title & Annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(15, 25, f"SECTION: Split-Sleeve Leak Clamp \u00d8{p.clamp_shell_outer_dia_mm:.0f}mm (Pipe \u00d8{p.pipeline_outer_dia_mm:.0f}mm, P={p.design_internal_pressure_mpa:.0f} MPa)")

        # Status Overlay / Legend at Bottom
        painter.setFont(QFont("Segoe UI", 8))
        color_status = QColor("#10b981") if r.status == "PASS" else QColor("#ef4444")
        painter.setPen(color_status)
        painter.drawText(15, h - 12, f"Status: {r.status} (Util: {r.overall_utilization*100:.1f}%) | Governing: {r.governing_mode}")

        painter.setPen(QColor("#64748b"))
        painter.drawText(w - 240, h - 12, "Tekla 1053 | Subsea Leak Clamp")


class SubseaPipelineLeakClampDialog(QDialog):
    """
    Tekla Structures 2022 Parity Interactive Dialog for Subsea Pipeline Leak Repair Clamp (Tekla 1053).
    """

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent=None, params: Optional[SubseaPipelineLeakClampParameters] = None):
        super().__init__(parent)
        self.params = params or SubseaPipelineLeakClampParameters()
        self.engine = SubseaPipelineLeakClampEngine(self.params)
        self._updating = True

        self.setWindowTitle("Subsea Pipeline Leak Repair Clamp (1053)")
        self.setMinimumSize(880, 560)

        self._init_ui()
        self._sync_inputs_from_params()
        self._updating = False
        self._recalculate()

    def _init_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        self.tabs = QTabWidget()

        # Tab 1: Clamp Forging & Pipe
        tab_geom = QWidget()
        lay_geom = QFormLayout(tab_geom)

        self.cb_arrangement = QComboBox()
        self.cb_arrangement.addItem("Structural Bolted Split Sleeve", LeakClampEnclosureType.STRUCTURAL_BOLTED_SPLIT_SLEEVE)
        self.cb_arrangement.addItem("Pinhole Standoff Box Enclosure", LeakClampEnclosureType.PINHOLE_STANDOFF_BOX_ENCLOSURE)
        self.cb_arrangement.addItem("Standby Diverless Hinged Clamp", LeakClampEnclosureType.STANDBY_DIVERLESS_HINGED_CLAMP)
        self.cb_arrangement.currentIndexChanged.connect(self._on_input_changed)
        lay_geom.addRow("Enclosure Configuration:", self.cb_arrangement)

        self.sb_pipe_od = QDoubleSpinBox()
        self.sb_pipe_od.setRange(200.0, 1400.0)
        self.sb_pipe_od.setSingleStep(50.0)
        self.sb_pipe_od.setSuffix(" mm")
        self.sb_pipe_od.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Pipeline Outer Diameter:", self.sb_pipe_od)

        self.sb_pipe_wt = QDoubleSpinBox()
        self.sb_pipe_wt.setRange(10.0, 60.0)
        self.sb_pipe_wt.setSingleStep(2.5)
        self.sb_pipe_wt.setSuffix(" mm")
        self.sb_pipe_wt.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Pipeline Wall Thickness:", self.sb_pipe_wt)

        self.sb_clamp_len = QDoubleSpinBox()
        self.sb_clamp_len.setRange(800.0, 5000.0)
        self.sb_clamp_len.setSingleStep(200.0)
        self.sb_clamp_len.setSuffix(" mm")
        self.sb_clamp_len.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Clamp Body Length:", self.sb_clamp_len)

        self.sb_shell_od = QDoubleSpinBox()
        self.sb_shell_od.setRange(400.0, 2000.0)
        self.sb_shell_od.setSingleStep(50.0)
        self.sb_shell_od.setSuffix(" mm")
        self.sb_shell_od.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Clamp Shell Outer Dia:", self.sb_shell_od)

        self.sb_shell_t = QDoubleSpinBox()
        self.sb_shell_t.setRange(25.0, 120.0)
        self.sb_shell_t.setSingleStep(5.0)
        self.sb_shell_t.setSuffix(" mm")
        self.sb_shell_t.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Clamp Shell Thickness:", self.sb_shell_t)

        self.sb_pressure = QDoubleSpinBox()
        self.sb_pressure.setRange(2.0, 40.0)
        self.sb_pressure.setSingleStep(1.0)
        self.sb_pressure.setSuffix(" MPa")
        self.sb_pressure.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Containment Pressure:", self.sb_pressure)

        self.tabs.addTab(tab_geom, "Shell & Pipe")

        # Tab 2: Bolting & Gasket Seal
        tab_bolt = QWidget()
        lay_bolt = QFormLayout(tab_bolt)

        self.sb_stud_count = QSpinBox()
        self.sb_stud_count.setRange(4, 30)
        self.sb_stud_count.valueChanged.connect(self._on_input_changed)
        lay_bolt.addRow("Stud Count Per Side:", self.sb_stud_count)

        self.sb_stud_dia = QDoubleSpinBox()
        self.sb_stud_dia.setRange(30.0, 80.0)
        self.sb_stud_dia.setSingleStep(2.0)
        self.sb_stud_dia.setSuffix(" mm")
        self.sb_stud_dia.valueChanged.connect(self._on_input_changed)
        lay_bolt.addRow("Stud Diameter:", self.sb_stud_dia)

        self.sb_stud_preload = QDoubleSpinBox()
        self.sb_stud_preload.setRange(200.0, 1500.0)
        self.sb_stud_preload.setSingleStep(50.0)
        self.sb_stud_preload.setSuffix(" kN")
        self.sb_stud_preload.valueChanged.connect(self._on_input_changed)
        lay_bolt.addRow("Stud Assembly Preload:", self.sb_stud_preload)

        self.sb_gland_w = QDoubleSpinBox()
        self.sb_gland_w.setRange(15.0, 70.0)
        self.sb_gland_w.setSingleStep(5.0)
        self.sb_gland_w.setSuffix(" mm")
        self.sb_gland_w.valueChanged.connect(self._on_input_changed)
        lay_bolt.addRow("Seal Gland Width:", self.sb_gland_w)

        self.tabs.addTab(tab_bolt, "Bolting & Seal")

        # Tab 3: Hinge & Auxiliaries
        tab_aux = QWidget()
        lay_aux = QFormLayout(tab_aux)

        self.sb_hinge_pin = QDoubleSpinBox()
        self.sb_hinge_pin.setRange(40.0, 150.0)
        self.sb_hinge_pin.setSingleStep(5.0)
        self.sb_hinge_pin.setSuffix(" mm")
        self.sb_hinge_pin.valueChanged.connect(self._on_input_changed)
        lay_aux.addRow("Hinge Pin Diameter:", self.sb_hinge_pin)

        self.sb_hinge_lugs = QSpinBox()
        self.sb_hinge_lugs.setRange(2, 10)
        self.sb_hinge_lugs.valueChanged.connect(self._on_input_changed)
        lay_aux.addRow("Hinge Lugs Count:", self.sb_hinge_lugs)

        self.sb_ports = QSpinBox()
        self.sb_ports.setRange(1, 6)
        self.sb_ports.valueChanged.connect(self._on_input_changed)
        lay_aux.addRow("Sealant Injection Ports:", self.sb_ports)

        self.sb_anodes = QSpinBox()
        self.sb_anodes.setRange(2, 16)
        self.sb_anodes.valueChanged.connect(self._on_input_changed)
        lay_aux.addRow("Zinc Anodes Count:", self.sb_anodes)

        self.tabs.addTab(tab_aux, "Hinge & Auxiliaries")

        left_layout.addWidget(self.tabs)

        # Bottom buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px 16px; border-radius: 4px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)

        self.btn_create = QPushButton("Create Elements")
        self.btn_create.setStyleSheet("background-color: #16a34a; color: white; font-weight: bold; padding: 6px 16px; border-radius: 4px;")
        self.btn_create.clicked.connect(self._on_create_clicked)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_create)
        btn_layout.addWidget(self.btn_close)
        left_layout.addLayout(btn_layout)

        main_layout.addWidget(left_panel, stretch=1)

        # Right Preview Widget
        self.preview_widget = SubseaPipelineLeakClampPreviewWidget(self.params, parent=self)
        main_layout.addWidget(self.preview_widget, stretch=1)

    def _sync_inputs_from_params(self):
        p = self.params
        idx = self.cb_arrangement.findData(p.enclosure_type)
        if idx >= 0:
            self.cb_arrangement.setCurrentIndex(idx)
        self.sb_pipe_od.setValue(p.pipeline_outer_dia_mm)
        self.sb_pipe_wt.setValue(p.pipeline_wall_thk_mm)
        self.sb_clamp_len.setValue(p.clamp_body_length_mm)
        self.sb_shell_od.setValue(p.clamp_shell_outer_dia_mm)
        self.sb_shell_t.setValue(p.clamp_shell_thk_mm)
        self.sb_pressure.setValue(p.design_internal_pressure_mpa)
        self.sb_stud_count.setValue(p.stud_count_per_side)
        self.sb_stud_dia.setValue(p.stud_diameter_mm)
        self.sb_stud_preload.setValue(p.stud_preload_kn)
        self.sb_gland_w.setValue(p.seal_gland_width_mm)
        self.sb_hinge_pin.setValue(p.hinge_pin_diameter_mm)
        self.sb_hinge_lugs.setValue(p.hinge_lug_count)
        self.sb_ports.setValue(p.sealant_injection_port_count)
        self.sb_anodes.setValue(p.anode_count)

    def _on_input_changed(self):
        if getattr(self, "_updating", False):
            return
        p = self.params
        p.enclosure_type = self.cb_arrangement.currentData() or p.enclosure_type
        p.pipeline_outer_dia_mm = self.sb_pipe_od.value()
        p.pipeline_wall_thk_mm = self.sb_pipe_wt.value()
        p.clamp_body_length_mm = self.sb_clamp_len.value()
        p.clamp_shell_outer_dia_mm = self.sb_shell_od.value()
        p.clamp_shell_thk_mm = self.sb_shell_t.value()
        p.design_internal_pressure_mpa = self.sb_pressure.value()
        p.stud_count_per_side = self.sb_stud_count.value()
        p.stud_diameter_mm = self.sb_stud_dia.value()
        p.stud_preload_kn = self.sb_stud_preload.value()
        p.seal_gland_width_mm = self.sb_gland_w.value()
        p.hinge_pin_diameter_mm = self.sb_hinge_pin.value()
        p.hinge_lug_count = self.sb_hinge_lugs.value()
        p.sealant_injection_port_count = self.sb_ports.value()
        p.anode_count = self.sb_anodes.value()

        self._recalculate()

    def _recalculate(self):
        report = self.engine.calculate()
        self.preview_widget.update_data(self.params, report)

    def _on_apply_clicked(self):
        report = self.engine.calculate()
        self.applied.emit(report)

    def _on_create_clicked(self):
        report = self.engine.calculate()
        self.create_elements_requested.emit(report)
        self.accept()
