"""
gui/dialogs/offshore_spar_mooring_hawse_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Deepwater Floating Production Spar
Mooring Hawse Pipe & Cast Chain Stopper Node (Tekla Macro S46).
Keyboard Shortcut: Ctrl+Alt+Shift+0
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QGroupBox, QFormLayout, QLabel, QDoubleSpinBox, QSpinBox,
    QComboBox, QPushButton
)

from core.offshore_spar_mooring_hawse_engine import (
    OffshoreSparMooringHawseParameters, OffshoreSparMooringHawseReport,
    OffshoreSparMooringHawseEngine, HawseStopperArrangement
)


class OffshoreSparMooringHawsePreviewWidget(QWidget):
    """2D Live CAD preview canvas for Spar Mooring Hawse Pipe & Chain Stopper (Component S46)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreSparMooringHawseParameters()
        self.engine = OffshoreSparMooringHawseEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: OffshoreSparMooringHawseParameters, report: OffshoreSparMooringHawseReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Submersible CAD Background
        painter.fillRect(0, 0, w, h, QColor("#030d1e"))

        # Grid lines
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        p = self.params
        r = self.report

        scale = min(w * 0.70 / max(100.0, p.hawse_pipe_length_mm * 1.2), h * 0.60 / max(100.0, p.hawse_pipe_length_mm * 0.8))
        cx = w * 0.50
        cy = h * 0.50

        # Hawse conduit pipe runs diagonally across hull
        angle_rad = math.radians(p.hawse_inclination_deg)
        half_len_px = (p.hawse_pipe_length_mm * 0.5) * scale

        dx = half_len_px * math.cos(angle_rad)
        dy = half_len_px * math.sin(angle_rad)

        x_entry = cx - dx
        y_entry = cy + dy
        x_exit = cx + dx
        y_exit = cy - dy

        pipe_r_px = max(6.0, (p.hawse_pipe_od_mm * 0.5) * scale)

        # 1. Spar Hull Shell & Bulkhead Penetration Division (Vertical Lines)
        painter.setPen(QPen(QColor("#1e3a8a"), 3))
        painter.drawLine(int(cx - 30), int(15), int(cx - 30), int(h - 25))
        painter.drawLine(int(cx + 30), int(15), int(cx + 30), int(h - 25))
        painter.drawText(int(cx - 25), 35, "HULL")

        # 2. Heavy Hawse Conduit Pipe Cylinder
        painter.setPen(QPen(QColor("#0284c7"), 3))
        painter.setBrush(QBrush(QColor("#0f172a", 180)))
        # Upper edge
        painter.drawLine(int(x_entry - pipe_r_px * math.sin(angle_rad)), int(y_entry - pipe_r_px * math.cos(angle_rad)),
                         int(x_exit - pipe_r_px * math.sin(angle_rad)), int(y_exit - pipe_r_px * math.cos(angle_rad)))
        # Lower edge
        painter.drawLine(int(x_entry + pipe_r_px * math.sin(angle_rad)), int(y_entry + pipe_r_px * math.cos(angle_rad)),
                         int(x_exit + pipe_r_px * math.sin(angle_rad)), int(y_exit + pipe_r_px * math.cos(angle_rad)))

        # Centerline
        painter.setPen(QPen(QColor("#38bdf8"), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(x_entry - 40 * math.cos(angle_rad)), int(y_entry + 40 * math.sin(angle_rad)),
                         int(x_exit + 40 * math.cos(angle_rad)), int(y_exit - 40 * math.sin(angle_rad)))

        # 3. Flared Bellmouth Trumpet Entry Nozzle (Mudline Side)
        flare_r_px = max(12.0, (p.bellmouth_flare_dia_mm * 0.5) * scale)
        painter.setPen(QPen(QColor("#f59e0b"), 2.5))
        painter.setBrush(QBrush(QColor("#f59e0b", 140)))
        poly_bell = [
            QPointF(x_entry - 25 * math.cos(angle_rad) - flare_r_px * math.sin(angle_rad), y_entry + 25 * math.sin(angle_rad) - flare_r_px * math.cos(angle_rad)),
            QPointF(x_entry - pipe_r_px * math.sin(angle_rad), y_entry - pipe_r_px * math.cos(angle_rad)),
            QPointF(x_entry + pipe_r_px * math.sin(angle_rad), y_entry + pipe_r_px * math.cos(angle_rad)),
            QPointF(x_entry - 25 * math.cos(angle_rad) + flare_r_px * math.sin(angle_rad), y_entry + 25 * math.sin(angle_rad) + flare_r_px * math.cos(angle_rad))
        ]
        painter.drawPolygon(poly_bell)

        # 4. Heavy Cast Steel Chain Stopper Stool & Pawl (Deck Side)
        stopper_w_px = max(24.0, p.stopper_base_length_mm * scale * 0.5)
        stopper_h_px = max(20.0, 1200.0 * scale)
        painter.setPen(QPen(QColor("#ef4444"), 2.5))
        painter.setBrush(QBrush(QColor("#ef4444", 160)))
        painter.drawRect(QRectF(x_exit - 10, y_exit - stopper_h_px * 0.5, stopper_w_px, stopper_h_px))

        # Pivoting Locking Pawl Flapper & Pin
        painter.setPen(QPen(QColor("#dc2626"), 3))
        painter.drawLine(int(x_exit + 10), int(y_exit - 15), int(x_exit + 35), int(y_exit + 10))
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.drawEllipse(QPointF(x_exit + 10, y_exit - 15), 5, 5)

        # Mooring Chain Representation Passing Through
        painter.setPen(QPen(QColor("#e2e8f0"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(int(x_entry - 35), int(y_entry + 25), int(x_exit + 45), int(y_exit - 25))

        # 5. Internal Ring Diaphragm Stiffeners
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        for i in range(max(1, p.ring_diaphragm_count)):
            frac = (i + 1) / (p.ring_diaphragm_count + 1)
            rx = x_entry + (x_exit - x_entry) * frac
            ry = y_entry + (y_exit - y_entry) * frac
            painter.drawLine(int(rx - 15 * math.sin(angle_rad)), int(ry - 15 * math.cos(angle_rad)),
                             int(rx + 15 * math.sin(angle_rad)), int(ry + 15 * math.cos(angle_rad)))

        # Title & Annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(15, 25, f"SECTION: Spar Hawse Pipe \u00d8{p.hawse_pipe_od_mm:.0f}mm (Rating: {p.chain_design_mbl_kn/1000:.0f}MN MBL, Angle: {p.hawse_inclination_deg:.0f}\u00b0)")

        # Status Overlay / Legend at Bottom
        painter.setFont(QFont("Segoe UI", 8))
        color_status = QColor("#10b981") if r.status == "PASS" else QColor("#ef4444")
        painter.setPen(color_status)
        painter.drawText(15, h - 12, f"Status: {r.status} (Util: {r.overall_utilization*100:.1f}%) | Governing: {r.governing_mode}")

        painter.setPen(QColor("#64748b"))
        painter.drawText(w - 230, h - 12, "Tekla S46 | Spar Hawse Pipe")


class OffshoreSparMooringHawseDialog(QDialog):
    """
    Tekla Structures 2022 Parity Interactive Dialog for Deepwater Floating Production Spar
    Mooring Hawse Pipe & Cast Chain Stopper Node (Tekla Macro S46).
    """

    applied = Signal(object)
    create_elements_requested = Signal(object)
    hawse_applied = Signal(object)
    mooring_applied = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreSparMooringHawseParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Spar Mooring Hawse Pipe & Chain Stopper (Tekla S46) - Parity")
        self.resize(780, 650)

        self.params = params or OffshoreSparMooringHawseParameters()
        self.engine = OffshoreSparMooringHawseEngine(self.params)
        self.report = self.engine.calculate()

        self._updating = True
        self._setup_ui()
        self._populate_fields()
        self._updating = False
        self._recalculate()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)

        # 1. 2D Live CAD Preview Widget
        self.preview_widget = OffshoreSparMooringHawsePreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # 2. Tabbed Configuration
        self.tabs = QTabWidget(self)

        # Tab 1: Hawse Conduit Pipe & Bellmouth
        tab_pipe = QWidget()
        lay_pipe = QFormLayout(tab_pipe)

        self.cb_arrangement = QComboBox()
        self.cb_arrangement.addItem("Integral Chain Stopper Pawl", HawseStopperArrangement.INTEGRAL_CHAIN_STOPPER_PAWL)
        self.cb_arrangement.addItem("Gimballed Swivel Chock Fairlead", HawseStopperArrangement.GIMBALLED_CHOCK_FAIRLEAD)
        self.cb_arrangement.addItem("Turning Sheave Wheel Block", HawseStopperArrangement.SHEAVE_WHEEL_TURNING_BLOCK)
        self.cb_arrangement.currentIndexChanged.connect(self._on_input_changed)
        lay_pipe.addRow("Stopper Configuration:", self.cb_arrangement)

        self.sb_pipe_od = QDoubleSpinBox()
        self.sb_pipe_od.setRange(600.0, 2500.0)
        self.sb_pipe_od.setSingleStep(50.0)
        self.sb_pipe_od.setSuffix(" mm")
        self.sb_pipe_od.valueChanged.connect(self._on_input_changed)
        lay_pipe.addRow("Hawse Pipe Outer Diameter:", self.sb_pipe_od)

        self.sb_pipe_wt = QDoubleSpinBox()
        self.sb_pipe_wt.setRange(20.0, 100.0)
        self.sb_pipe_wt.setSingleStep(5.0)
        self.sb_pipe_wt.setSuffix(" mm")
        self.sb_pipe_wt.valueChanged.connect(self._on_input_changed)
        lay_pipe.addRow("Hawse Pipe Wall Thickness:", self.sb_pipe_wt)

        self.sb_pipe_len = QDoubleSpinBox()
        self.sb_pipe_len.setRange(3000.0, 15000.0)
        self.sb_pipe_len.setSingleStep(500.0)
        self.sb_pipe_len.setSuffix(" mm")
        self.sb_pipe_len.valueChanged.connect(self._on_input_changed)
        lay_pipe.addRow("Hawse Conduit Length:", self.sb_pipe_len)

        self.sb_inclination = QDoubleSpinBox()
        self.sb_inclination.setRange(20.0, 75.0)
        self.sb_inclination.setSingleStep(5.0)
        self.sb_inclination.setSuffix(" \u00b0")
        self.sb_inclination.valueChanged.connect(self._on_input_changed)
        lay_pipe.addRow("Hawse Inclination Angle:", self.sb_inclination)

        self.sb_flare_dia = QDoubleSpinBox()
        self.sb_flare_dia.setRange(1200.0, 3500.0)
        self.sb_flare_dia.setSingleStep(100.0)
        self.sb_flare_dia.setSuffix(" mm")
        self.sb_flare_dia.valueChanged.connect(self._on_input_changed)
        lay_pipe.addRow("Bellmouth Flared Entry Diameter:", self.sb_flare_dia)

        self.tabs.addTab(tab_pipe, "Hawse Conduit & Bellmouth")

        # Tab 2: Chain Stopper Stool & Pawl
        tab_stopper = QWidget()
        lay_stopper = QFormLayout(tab_stopper)

        self.sb_mbl = QDoubleSpinBox()
        self.sb_mbl.setRange(3000.0, 30000.0)
        self.sb_mbl.setSingleStep(1000.0)
        self.sb_mbl.setSuffix(" kN")
        self.sb_mbl.valueChanged.connect(self._on_input_changed)
        lay_stopper.addRow("Mooring Chain Design MBL:", self.sb_mbl)

        self.sb_chain_dia = QDoubleSpinBox()
        self.sb_chain_dia.setRange(76.0, 220.0)
        self.sb_chain_dia.setSingleStep(5.0)
        self.sb_chain_dia.setSuffix(" mm")
        self.sb_chain_dia.valueChanged.connect(self._on_input_changed)
        lay_stopper.addRow("Chain Nominal Bar Diameter:", self.sb_chain_dia)

        self.sb_pawl_pin = QDoubleSpinBox()
        self.sb_pawl_pin.setRange(100.0, 400.0)
        self.sb_pawl_pin.setSingleStep(10.0)
        self.sb_pawl_pin.setSuffix(" mm")
        self.sb_pawl_pin.valueChanged.connect(self._on_input_changed)
        lay_stopper.addRow("Pawl Retention Pin Diameter:", self.sb_pawl_pin)

        self.sb_pawl_jaw = QDoubleSpinBox()
        self.sb_pawl_jaw.setRange(80.0, 300.0)
        self.sb_pawl_jaw.setSingleStep(10.0)
        self.sb_pawl_jaw.setSuffix(" mm")
        self.sb_pawl_jaw.valueChanged.connect(self._on_input_changed)
        lay_stopper.addRow("Chain Bearing Jaw Thickness:", self.sb_pawl_jaw)

        self.sb_stopper_thk = QDoubleSpinBox()
        self.sb_stopper_thk.setRange(40.0, 150.0)
        self.sb_stopper_thk.setSingleStep(5.0)
        self.sb_stopper_thk.setSuffix(" mm")
        self.sb_stopper_thk.valueChanged.connect(self._on_input_changed)
        lay_stopper.addRow("Cast Stopper Stool Wall Thk:", self.sb_stopper_thk)

        self.tabs.addTab(tab_stopper, "Chain Stopper & Pawl")

        # Tab 3: Hull Bulkhead & Diaphragms
        tab_bulk = QWidget()
        lay_bulk = QFormLayout(tab_bulk)

        self.sb_bulkhead_thk = QDoubleSpinBox()
        self.sb_bulkhead_thk.setRange(20.0, 80.0)
        self.sb_bulkhead_thk.setSingleStep(5.0)
        self.sb_bulkhead_thk.setSuffix(" mm")
        self.sb_bulkhead_thk.valueChanged.connect(self._on_input_changed)
        lay_bulk.addRow("Watertight Bulkhead Collar Thk:", self.sb_bulkhead_thk)

        self.sb_ring_count = QSpinBox()
        self.sb_ring_count.setRange(1, 8)
        self.sb_ring_count.valueChanged.connect(self._on_input_changed)
        lay_bulk.addRow("Circumferential Ring Frames Count:", self.sb_ring_count)

        self.sb_ring_w = QDoubleSpinBox()
        self.sb_ring_w.setRange(300.0, 1500.0)
        self.sb_ring_w.setSingleStep(50.0)
        self.sb_ring_w.setSuffix(" mm")
        self.sb_ring_w.valueChanged.connect(self._on_input_changed)
        lay_bulk.addRow("Ring Diaphragm Radial Width:", self.sb_ring_w)

        self.sb_ring_t = QDoubleSpinBox()
        self.sb_ring_t.setRange(15.0, 60.0)
        self.sb_ring_t.setSingleStep(2.0)
        self.sb_ring_t.setSuffix(" mm")
        self.sb_ring_t.valueChanged.connect(self._on_input_changed)
        lay_bulk.addRow("Ring Diaphragm Web Thickness:", self.sb_ring_t)

        self.sb_anode_count = QSpinBox()
        self.sb_anode_count.setRange(4, 32)
        self.sb_anode_count.setSingleStep(2)
        self.sb_anode_count.valueChanged.connect(self._on_input_changed)
        lay_bulk.addRow("Sacrificial Anode Count:", self.sb_anode_count)

        self.tabs.addTab(tab_bulk, "Hull Bulkhead & Stiffeners")

        main_layout.addWidget(self.tabs)

        # 3. Status Display
        self.lbl_status = QLabel(self)
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.lbl_status)

        # 4. Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply Parameters", self)
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_create = QPushButton("Create 3D Component", self)
        self.btn_create.clicked.connect(self._on_create_clicked)
        btn_layout.addWidget(self.btn_create)

        self.btn_close = QPushButton("Close", self)
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

    def _populate_fields(self):
        p = self.params
        idx = self.cb_arrangement.findData(p.arrangement)
        if idx >= 0:
            self.cb_arrangement.setCurrentIndex(idx)
        self.sb_pipe_od.setValue(p.hawse_pipe_od_mm)
        self.sb_pipe_wt.setValue(p.hawse_pipe_wt_mm)
        self.sb_pipe_len.setValue(p.hawse_pipe_length_mm)
        self.sb_inclination.setValue(p.hawse_inclination_deg)
        self.sb_flare_dia.setValue(p.bellmouth_flare_dia_mm)

        self.sb_mbl.setValue(p.chain_design_mbl_kn)
        self.sb_chain_dia.setValue(p.chain_nominal_dia_mm)
        self.sb_pawl_pin.setValue(p.pawl_pin_dia_mm)
        self.sb_pawl_jaw.setValue(p.pawl_jaw_thk_mm)
        self.sb_stopper_thk.setValue(p.stopper_wall_thk_mm)

        self.sb_bulkhead_thk.setValue(p.hull_bulkhead_thk_mm)
        self.sb_ring_count.setValue(p.ring_diaphragm_count)
        self.sb_ring_w.setValue(p.ring_diaphragm_width_mm)
        self.sb_ring_t.setValue(p.ring_diaphragm_thk_mm)
        self.sb_anode_count.setValue(p.anode_count)

    def _on_input_changed(self):
        if getattr(self, "_updating", False):
            return
        p = self.params
        p.arrangement = self.cb_arrangement.currentData()
        p.hawse_pipe_od_mm = self.sb_pipe_od.value()
        p.hawse_pipe_wt_mm = self.sb_pipe_wt.value()
        p.hawse_pipe_length_mm = self.sb_pipe_len.value()
        p.hawse_inclination_deg = self.sb_inclination.value()
        p.bellmouth_flare_dia_mm = self.sb_flare_dia.value()

        p.chain_design_mbl_kn = self.sb_mbl.value()
        p.chain_nominal_dia_mm = self.sb_chain_dia.value()
        p.pawl_pin_dia_mm = self.sb_pawl_pin.value()
        p.pawl_jaw_thk_mm = self.sb_pawl_jaw.value()
        p.stopper_wall_thk_mm = self.sb_stopper_thk.value()

        p.hull_bulkhead_thk_mm = self.sb_bulkhead_thk.value()
        p.ring_diaphragm_count = self.sb_ring_count.value()
        p.ring_diaphragm_width_mm = self.sb_ring_w.value()
        p.ring_diaphragm_thk_mm = self.sb_ring_t.value()
        p.anode_count = self.sb_anode_count.value()

        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreSparMooringHawseEngine(self.params)
        self.report = self.engine.calculate()
        self.preview_widget.set_data(self.params, self.report)

        r = self.report
        status_txt = (
            f"Status: {r.status} (Max Utilization: {r.overall_utilization*100:.1f}% -- Governing: {r.governing_mode})\n"
            f"Design Mooring Tension: {r.factored_design_tension_kn:.1f} kN | "
            f"Stopper Jaw Bearing: {r.stopper_bearing_stress_mpa:.1f} MPa (Limit: {r.allowable_stopper_bearing_mpa:.1f} MPa)\n"
            f"Pawl Pin Shear: {r.pawl_pin_shear_stress_mpa:.1f} MPa | "
            f"Hawse Pipe Radial Bending: {r.hawse_pipe_hoop_burst_stress_mpa:.1f} MPa\n"
            f"Hull Bulkhead Shear: {r.hull_bulkhead_shear_stress_mpa:.1f} MPa | "
            f"Ring Diaphragm Bending: {r.ring_diaphragm_bending_stress_mpa:.1f} MPa"
        )
        self.lbl_status.setText(status_txt)
        bg = "#064e3b" if r.status == "PASS" else "#7f1d1d"
        fg = "#6ee7b7" if r.status == "PASS" else "#fca5a5"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: {fg}; font-weight: bold; padding: 6px; border-radius: 4px;")

    def _on_apply_clicked(self):
        self._recalculate()
        self.applied.emit(self.report)
        self.hawse_applied.emit(self.report)
        self.mooring_applied.emit(self.report)

    def _on_create_clicked(self):
        self._recalculate()
        self.create_elements_requested.emit(self.report)

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
