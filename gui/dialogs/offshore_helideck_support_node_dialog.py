"""
gui/dialogs/offshore_helideck_support_node_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Helideck Support Truss Node & Vibration Damper Mount (Tekla Macro S42).
Shortcut: Ctrl+Alt+Shift+F.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.offshore_helideck_support_node_engine import (
    OffshoreHelideckSupportNodeParameters, OffshoreHelideckSupportNodeReport,
    OffshoreHelideckSupportNodeEngine, HelideckMountArrangement
)


class OffshoreHelideckSupportNodePreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the Offshore Helideck Support Node,
    cantilever box girder, column backing doubler, clevis pin, and raker brace.
    """

    def __init__(self, params: OffshoreHelideckSupportNodeParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreHelideckSupportNodeEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreHelideckSupportNodeParameters, report: OffshoreHelideckSupportNodeReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.30
        cy = h * 0.45

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min((w * 0.45) / p.cantilever_box_length_mm, (h * 0.45) / p.cantilever_box_length_mm)

        box_l_px = p.cantilever_box_length_mm * scale
        box_h_px = p.cantilever_box_height_mm * scale

        # 1. Parent Module Column Stub (Left vertical)
        col_w_px = 60.0
        col_h_px = h * 0.85
        painter.setPen(QPen(QColor("#1e3a8a"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(cx - col_w_px, cy - col_h_px * 0.45, col_w_px, col_h_px))

        # 2. Column Backing Doubler Wrapper Plate
        painter.setPen(QPen(QColor("#334155"), 2.5))
        painter.setBrush(QBrush(QColor("#475569")))
        painter.drawRect(QRectF(cx - 10, cy - box_h_px * 1.2, 10, box_h_px * 2.4))

        # 3. Cantilever Box Girder Stub
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.setBrush(QBrush(QColor("#334155", 220)))
        painter.drawRect(QRectF(cx, cy - box_h_px * 0.5, box_l_px, box_h_px))

        # Internal cruciform diaphragms
        painter.setPen(QPen(QColor("#94a3b8"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(int(cx + box_l_px * 0.5), int(cy - box_h_px * 0.48), int(cx + box_l_px * 0.5), int(cy + box_h_px * 0.48))

        # 4. Cast Steel Trunnion Clevis Bearing Node
        clevis_x = cx + box_l_px
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor("#b45309")))
        painter.drawRoundedRect(QRectF(clevis_x - 10, cy - 35, 45, 70), 8.0, 8.0)

        # 5. Clevis Pivot Pin
        painter.setPen(QPen(QColor("#fef3c7"), 2))
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawEllipse(QPointF(clevis_x + 12, cy), 12, 12)

        # 6. Inclined Tubular Raker Brace Stub (Trailing down and left at raker_angle_deg)
        angle_rad = math.radians(p.raker_angle_deg)
        raker_len_px = 180.0
        rx_end = (clevis_x + 12) - raker_len_px * math.cos(angle_rad)
        ry_end = cy + raker_len_px * math.sin(angle_rad)
        painter.setPen(QPen(QColor("#64748b"), 12))
        painter.drawLine(int(clevis_x + 12), int(cy), int(rx_end), int(ry_end))

        # 7. Elastomeric Chloroprene Vibration Damper Pad (On top of box)
        damper_w_px = p.damper_pad_length_mm * scale * 0.8
        damper_h_px = max(10.0, p.damper_pad_thk_mm * scale * 1.5)
        painter.setPen(QPen(QColor("#1e293b"), 2))
        painter.setBrush(QBrush(QColor("#020617")))
        painter.drawRoundedRect(QRectF(clevis_x - damper_w_px - 10, cy - box_h_px * 0.5 - damper_h_px, damper_w_px, damper_h_px), 2.0, 2.0)

        # 8. Helideck Safety Mesh Outrigger Bracket
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.drawLine(int(clevis_x + 35), int(cy - 20), int(clevis_x + 95), int(cy - 40))
        painter.drawLine(int(clevis_x + 95), int(cy - 40), int(clevis_x + 95), int(cy - 10))

        # 9. Grounding Copper Bonding Strap
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.drawLine(int(clevis_x), int(cy + 25), int(clevis_x + 20), int(cy + 45))

        # Title & Annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(15, 25, f"ELEVATION: Helideck Support Node (Box {p.cantilever_box_length_mm:.0f}x{p.cantilever_box_height_mm:.0f}mm, Helicopter MTOM {p.helicopter_mtom_tonnes:.1f}t)")

        # Status Overlay / Legend at Bottom
        painter.setFont(QFont("Segoe UI", 8))
        color_status = QColor("#10b981") if r.status == "PASS" else QColor("#ef4444")
        painter.setPen(color_status)
        painter.drawText(15, h - 12, f"Status: {r.status} (Util: {r.overall_utilization*100:.1f}%) | Governing: {r.governing_mode}")

        painter.setPen(QColor("#64748b"))
        painter.drawText(w - 240, h - 12, "Tekla S42 | Helideck Support Node")


class OffshoreHelideckSupportNodeDialog(QDialog):
    """
    Tekla Structures 2022 Parity Interactive Dialog for Offshore Helideck Support Node (Tekla S42).
    """

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent=None, params: Optional[OffshoreHelideckSupportNodeParameters] = None):
        super().__init__(parent)
        self.params = params or OffshoreHelideckSupportNodeParameters()
        self.engine = OffshoreHelideckSupportNodeEngine(self.params)
        self._updating = True

        self.setWindowTitle("Offshore Helideck Support Node & Vibration Damper (S42)")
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

        # Tab 1: Cantilever Box & Column
        tab_geom = QWidget()
        lay_geom = QFormLayout(tab_geom)

        self.cb_arrangement = QComboBox()
        self.cb_arrangement.addItem("Cantilever Box Trunnion Clevis", HelideckMountArrangement.CANTILEVER_BOX_TRUNNION_CLEVIS)
        self.cb_arrangement.addItem("Inclined Raker Space Truss Node", HelideckMountArrangement.INCLINED_RAKER_SPACE_TRUSS_NODE)
        self.cb_arrangement.addItem("Elastomeric Isolated Gimbal Seat", HelideckMountArrangement.ELASTOMERIC_ISOLATED_GIMBAL_SEAT)
        self.cb_arrangement.currentIndexChanged.connect(self._on_input_changed)
        lay_geom.addRow("Support Configuration:", self.cb_arrangement)

        self.sb_box_len = QDoubleSpinBox()
        self.sb_box_len.setRange(800.0, 3000.0)
        self.sb_box_len.setSingleStep(100.0)
        self.sb_box_len.setSuffix(" mm")
        self.sb_box_len.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Cantilever Outreach Length:", self.sb_box_len)

        self.sb_box_w = QDoubleSpinBox()
        self.sb_box_w.setRange(600.0, 2000.0)
        self.sb_box_w.setSingleStep(50.0)
        self.sb_box_w.setSuffix(" mm")
        self.sb_box_w.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Box Girder Width:", self.sb_box_w)

        self.sb_box_h = QDoubleSpinBox()
        self.sb_box_h.setRange(500.0, 1500.0)
        self.sb_box_h.setSingleStep(50.0)
        self.sb_box_h.setSuffix(" mm")
        self.sb_box_h.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Box Girder Height:", self.sb_box_h)

        self.sb_flange_t = QDoubleSpinBox()
        self.sb_flange_t.setRange(15.0, 60.0)
        self.sb_flange_t.setSingleStep(2.5)
        self.sb_flange_t.setSuffix(" mm")
        self.sb_flange_t.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Box Flange Thickness:", self.sb_flange_t)

        self.sb_web_t = QDoubleSpinBox()
        self.sb_web_t.setRange(12.0, 45.0)
        self.sb_web_t.setSingleStep(2.5)
        self.sb_web_t.setSuffix(" mm")
        self.sb_web_t.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Box Web Thickness:", self.sb_web_t)

        self.sb_doubler_t = QDoubleSpinBox()
        self.sb_doubler_t.setRange(20.0, 80.0)
        self.sb_doubler_t.setSingleStep(5.0)
        self.sb_doubler_t.setSuffix(" mm")
        self.sb_doubler_t.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Column Backing Doubler Thk:", self.sb_doubler_t)

        self.tabs.addTab(tab_geom, "Cantilever Box & Column")

        # Tab 2: Raker & Clevis Bearing
        tab_raker = QWidget()
        lay_raker = QFormLayout(tab_raker)

        self.sb_raker_dia = QDoubleSpinBox()
        self.sb_raker_dia.setRange(300.0, 900.0)
        self.sb_raker_dia.setSingleStep(25.0)
        self.sb_raker_dia.setSuffix(" mm")
        self.sb_raker_dia.valueChanged.connect(self._on_input_changed)
        lay_raker.addRow("Raker Brace Diameter:", self.sb_raker_dia)

        self.sb_raker_wt = QDoubleSpinBox()
        self.sb_raker_wt.setRange(15.0, 50.0)
        self.sb_raker_wt.setSingleStep(2.5)
        self.sb_raker_wt.setSuffix(" mm")
        self.sb_raker_wt.valueChanged.connect(self._on_input_changed)
        lay_raker.addRow("Raker Wall Thickness:", self.sb_raker_wt)

        self.sb_raker_angle = QDoubleSpinBox()
        self.sb_raker_angle.setRange(25.0, 65.0)
        self.sb_raker_angle.setSingleStep(5.0)
        self.sb_raker_angle.setSuffix(" \u00b0")
        self.sb_raker_angle.valueChanged.connect(self._on_input_changed)
        lay_raker.addRow("Raker Incline Angle:", self.sb_raker_angle)

        self.sb_clevis_jaw_t = QDoubleSpinBox()
        self.sb_clevis_jaw_t.setRange(30.0, 100.0)
        self.sb_clevis_jaw_t.setSingleStep(5.0)
        self.sb_clevis_jaw_t.setSuffix(" mm")
        self.sb_clevis_jaw_t.valueChanged.connect(self._on_input_changed)
        lay_raker.addRow("Clevis Jaw Thickness:", self.sb_clevis_jaw_t)

        self.sb_pin_dia = QDoubleSpinBox()
        self.sb_pin_dia.setRange(90.0, 260.0)
        self.sb_pin_dia.setSingleStep(10.0)
        self.sb_pin_dia.setSuffix(" mm")
        self.sb_pin_dia.valueChanged.connect(self._on_input_changed)
        lay_raker.addRow("Clevis Pivot Pin Diameter:", self.sb_pin_dia)

        self.tabs.addTab(tab_raker, "Raker & Clevis")

        # Tab 3: Helicopter Loads & Damper
        tab_loads = QWidget()
        lay_loads = QFormLayout(tab_loads)

        self.sb_mtom = QDoubleSpinBox()
        self.sb_mtom.setRange(5.0, 30.0)
        self.sb_mtom.setSingleStep(1.0)
        self.sb_mtom.setSuffix(" tonnes")
        self.sb_mtom.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Helicopter Design MTOM:", self.sb_mtom)

        self.sb_dyn_factor = QDoubleSpinBox()
        self.sb_dyn_factor.setRange(1.5, 3.5)
        self.sb_dyn_factor.setSingleStep(0.1)
        self.sb_dyn_factor.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Emergency Landing Factor:", self.sb_dyn_factor)

        self.sb_damper_dim = QDoubleSpinBox()
        self.sb_damper_dim.setRange(250.0, 800.0)
        self.sb_damper_dim.setSingleStep(50.0)
        self.sb_damper_dim.setSuffix(" mm")
        self.sb_damper_dim.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Damper Pad Width/Length:", self.sb_damper_dim)

        self.sb_damper_t = QDoubleSpinBox()
        self.sb_damper_t.setRange(50.0, 250.0)
        self.sb_damper_t.setSingleStep(10.0)
        self.sb_damper_t.setSuffix(" mm")
        self.sb_damper_t.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Damper Pad Thickness:", self.sb_damper_t)

        self.sb_anodes = QSpinBox()
        self.sb_anodes.setRange(2, 20)
        self.sb_anodes.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Zinc Anodes Count:", self.sb_anodes)

        self.tabs.addTab(tab_loads, "Loads & Damper")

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
        self.preview_widget = OffshoreHelideckSupportNodePreviewWidget(self.params, parent=self)
        main_layout.addWidget(self.preview_widget, stretch=1)

    def _sync_inputs_from_params(self):
        p = self.params
        idx = self.cb_arrangement.findData(p.arrangement)
        if idx >= 0:
            self.cb_arrangement.setCurrentIndex(idx)
        self.sb_box_len.setValue(p.cantilever_box_length_mm)
        self.sb_box_w.setValue(p.cantilever_box_width_mm)
        self.sb_box_h.setValue(p.cantilever_box_height_mm)
        self.sb_flange_t.setValue(p.box_flange_thk_mm)
        self.sb_web_t.setValue(p.box_web_thk_mm)
        self.sb_doubler_t.setValue(p.column_backing_doubler_thk_mm)
        self.sb_raker_dia.setValue(p.raker_brace_dia_mm)
        self.sb_raker_wt.setValue(p.raker_brace_thk_mm)
        self.sb_raker_angle.setValue(p.raker_angle_deg)
        self.sb_clevis_jaw_t.setValue(p.clevis_jaw_thk_mm)
        self.sb_pin_dia.setValue(p.clevis_pin_dia_mm)
        self.sb_mtom.setValue(p.helicopter_mtom_tonnes)
        self.sb_dyn_factor.setValue(p.emergency_landing_factor)
        self.sb_damper_dim.setValue(p.damper_pad_length_mm)
        self.sb_damper_t.setValue(p.damper_pad_thk_mm)
        self.sb_anodes.setValue(p.anode_count)

    def _on_input_changed(self):
        if getattr(self, "_updating", False):
            return
        p = self.params
        p.arrangement = self.cb_arrangement.currentData() or p.arrangement
        p.cantilever_box_length_mm = self.sb_box_len.value()
        p.cantilever_box_width_mm = self.sb_box_w.value()
        p.cantilever_box_height_mm = self.sb_box_h.value()
        p.box_flange_thk_mm = self.sb_flange_t.value()
        p.box_web_thk_mm = self.sb_web_t.value()
        p.column_backing_doubler_thk_mm = self.sb_doubler_t.value()
        p.raker_brace_dia_mm = self.sb_raker_dia.value()
        p.raker_brace_thk_mm = self.sb_raker_wt.value()
        p.raker_angle_deg = self.sb_raker_angle.value()
        p.clevis_jaw_thk_mm = self.sb_clevis_jaw_t.value()
        p.clevis_pin_dia_mm = self.sb_pin_dia.value()
        p.helicopter_mtom_tonnes = self.sb_mtom.value()
        p.emergency_landing_factor = self.sb_dyn_factor.value()
        p.damper_pad_length_mm = self.sb_damper_dim.value()
        p.damper_pad_width_mm = self.sb_damper_dim.value()
        p.damper_pad_thk_mm = self.sb_damper_t.value()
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
