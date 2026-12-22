"""
gui/dialogs/subsea_suction_pile_head_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Suction Pile Top Head Bulkhead & Padeye Mooring Hub (Tekla Component 1052).
Shortcut: Ctrl+Alt+Shift+C.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.subsea_suction_pile_head_engine import (
    SubseaSuctionPileHeadParameters, SubseaSuctionPileHeadReport,
    SubseaSuctionPileHeadEngine, SuctionHeadArrangement
)


class SubseaSuctionPileHeadPreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the Subsea Suction Pile Head,
    closure bulkhead, radial stiffeners, suction nozzle, and mooring anchor padeye.
    """

    def __init__(self, params: SubseaSuctionPileHeadParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaSuctionPileHeadEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaSuctionPileHeadParameters, report: SubseaSuctionPileHeadReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.52

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        scale = min(w / (p.pile_outer_dia_mm * 1.35), (h * 0.70) / 4500.0)

        pile_r_px = (p.pile_outer_dia_mm / 2.0) * scale
        pile_h_px = 3000.0 * scale
        x_left = cx - pile_r_px
        x_right = cx + pile_r_px
        y_top = cy - pile_h_px * 0.45
        y_bot = y_top + pile_h_px

        # 1. Main Pile Cylinder Shell Body
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(x_left, y_top, pile_r_px * 2.0, pile_h_px))

        # 2. Internal Ring Stiffener Diaphragm
        y_ring = y_top + 1200.0 * scale
        painter.setPen(QPen(QColor("#334155"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(int(x_left + 15), int(y_ring), int(x_right - 15), int(y_ring))

        # 3. Top Closure Bulkhead Plate
        head_t_px = max(6.0, p.head_plate_thk_mm * scale * 2.5)
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(x_left - 6, y_top - head_t_px, pile_r_px * 2.0 + 12, head_t_px))

        # 4. Radial T-Beam Stiffeners (Elevation profile)
        stiff_h_px = p.radial_stiffener_depth_mm * scale * 2.0
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.setBrush(QBrush(QColor("#475569", 200)))
        painter.drawRect(QRectF(x_left + 20, y_top - head_t_px - stiff_h_px, pile_r_px * 2.0 - 40, stiff_h_px))

        # 5. Central Suction / Vent Nozzle Neck & Valve
        nozzle_r_px = (p.suction_valve_port_dia_mm / 2.0) * scale * 1.5
        nozzle_h_px = 35.0
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.drawRect(QRectF(cx - nozzle_r_px, y_top - head_t_px - stiff_h_px - nozzle_h_px, nozzle_r_px * 2.0, nozzle_h_px))

        # Valve Box on top
        painter.setPen(QPen(QColor("#0ea5e9"), 2))
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.drawRoundedRect(QRectF(cx - 24, y_top - head_t_px - stiff_h_px - nozzle_h_px - 25, 48, 25), 4.0, 4.0)

        # 6. Deepwater Anchor Mooring Padeye on Side Shell (Right side)
        y_moor = y_top + 1500.0 * scale
        moor_w_px = 55.0
        moor_h_px = 65.0
        painter.setPen(QPen(QColor("#dc2626"), 2.5))
        painter.setBrush(QBrush(QColor("#b91c1c")))
        painter.drawRoundedRect(QRectF(x_right - 10, y_moor - moor_h_px * 0.5, moor_w_px, moor_h_px), 8.0, 8.0)
        # Shackle Pin Hole
        painter.setPen(QPen(QColor("#ffffff"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawEllipse(QPointF(x_right + moor_w_px * 0.45, y_moor), 10, 10)

        # Mooring Line Direction Vector
        angle_rad = math.radians(p.mooring_padeye_angle_deg)
        line_len = 80.0
        lx = (x_right + moor_w_px * 0.45) + line_len * math.cos(angle_rad)
        ly = y_moor - line_len * math.sin(angle_rad)
        painter.setPen(QPen(QColor("#ef4444"), 2, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(x_right + moor_w_px * 0.45), int(y_moor), int(lx), int(ly))
        painter.setPen(QColor("#f87171"))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(int(lx + 5), int(ly), f"Mooring {p.mooring_padeye_load_kn:.0f}kN @ {p.mooring_padeye_angle_deg:.0f}\u00b0")

        # 7. Installation Top Lifting Padeyes (Pair on top bulkhead rim)
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRoundedRect(QRectF(x_left + 10, y_top - head_t_px - 28, 26, 28), 4.0, 4.0)
        painter.drawRoundedRect(QRectF(x_right - 36, y_top - head_t_px - 28, 26, 28), 4.0, 4.0)

        # 8. Sacrificial Zinc Anodes
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.drawRect(QRectF(x_left - 12, y_top + 80, 10, 22))
        painter.drawRect(QRectF(x_left - 12, y_top + 220, 10, 22))

        # Title & Annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(15, 25, f"ELEVATION: Suction Pile \u00d8{p.pile_outer_dia_mm:.0f}x{p.pile_wall_thk_mm:.0f}mm (Suction: {p.suction_differential_kpa:.0f} kPa)")

        # Status Overlay / Legend at Bottom
        painter.setFont(QFont("Segoe UI", 8))
        color_status = QColor("#10b981") if r.status == "PASS" else QColor("#ef4444")
        painter.setPen(color_status)
        painter.drawText(15, h - 12, f"Status: {r.status} (Util: {r.overall_utilization*100:.1f}%) | Governing: {r.governing_mode}")

        painter.setPen(QColor("#64748b"))
        painter.drawText(w - 240, h - 12, "Tekla 1052 | Subsea Suction Pile Head")


class SubseaSuctionPileHeadDialog(QDialog):
    """
    Tekla Structures 2022 Parity Interactive Dialog for Subsea Suction Pile Top Head Bulkhead (Tekla 1052).
    """

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent=None, params: Optional[SubseaSuctionPileHeadParameters] = None):
        super().__init__(parent)
        self.params = params or SubseaSuctionPileHeadParameters()
        self.engine = SubseaSuctionPileHeadEngine(self.params)
        self._updating = True

        self.setWindowTitle("Subsea Suction Pile Top Head Bulkhead (1052)")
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

        # Tab 1: Pile Shell & Bulkhead
        tab_geom = QWidget()
        lay_geom = QFormLayout(tab_geom)

        self.cb_arrangement = QComboBox()
        self.cb_arrangement.addItem("Flat Bulkhead Radial Stiffened", SuctionHeadArrangement.FLAT_BULKHEAD_RADIAL_STIFFENED)
        self.cb_arrangement.addItem("Torispherical Domed Head", SuctionHeadArrangement.TORISPHERICAL_DOMED_HEAD)
        self.cb_arrangement.addItem("Integrated Manifold Porch Head", SuctionHeadArrangement.INTEGRATED_MANIFOLD_PORCH_HEAD)
        self.cb_arrangement.currentIndexChanged.connect(self._on_input_changed)
        lay_geom.addRow("Head Closure Style:", self.cb_arrangement)

        self.sb_pile_od = QDoubleSpinBox()
        self.sb_pile_od.setRange(2500.0, 12000.0)
        self.sb_pile_od.setSingleStep(250.0)
        self.sb_pile_od.setSuffix(" mm")
        self.sb_pile_od.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Pile Outer Diameter:", self.sb_pile_od)

        self.sb_pile_wt = QDoubleSpinBox()
        self.sb_pile_wt.setRange(15.0, 80.0)
        self.sb_pile_wt.setSingleStep(2.5)
        self.sb_pile_wt.setSuffix(" mm")
        self.sb_pile_wt.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Pile Shell Wall Thickness:", self.sb_pile_wt)

        self.sb_head_thk = QDoubleSpinBox()
        self.sb_head_thk.setRange(20.0, 100.0)
        self.sb_head_thk.setSingleStep(5.0)
        self.sb_head_thk.setSuffix(" mm")
        self.sb_head_thk.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Bulkhead Closure Plate Thk:", self.sb_head_thk)

        self.sb_suction_press = QDoubleSpinBox()
        self.sb_suction_press.setRange(50.0, 1000.0)
        self.sb_suction_press.setSingleStep(25.0)
        self.sb_suction_press.setSuffix(" kPa")
        self.sb_suction_press.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Installation Suction \u0394P:", self.sb_suction_press)

        self.sb_stiff_count = QSpinBox()
        self.sb_stiff_count.setRange(4, 24)
        self.sb_stiff_count.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Radial Stiffener Count:", self.sb_stiff_count)

        self.sb_stiff_depth = QDoubleSpinBox()
        self.sb_stiff_depth.setRange(150.0, 600.0)
        self.sb_stiff_depth.setSingleStep(25.0)
        self.sb_stiff_depth.setSuffix(" mm")
        self.sb_stiff_depth.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Radial Beam Web Depth:", self.sb_stiff_depth)

        self.tabs.addTab(tab_geom, "Shell & Bulkhead")

        # Tab 2: Mooring & Lifting Padeyes
        tab_moor = QWidget()
        lay_moor = QFormLayout(tab_moor)

        self.sb_moor_load = QDoubleSpinBox()
        self.sb_moor_load.setRange(1000.0, 25000.0)
        self.sb_moor_load.setSingleStep(500.0)
        self.sb_moor_load.setSuffix(" kN")
        self.sb_moor_load.valueChanged.connect(self._on_input_changed)
        lay_moor.addRow("Mooring Design Storm Pull:", self.sb_moor_load)

        self.sb_moor_angle = QDoubleSpinBox()
        self.sb_moor_angle.setRange(10.0, 75.0)
        self.sb_moor_angle.setSingleStep(5.0)
        self.sb_moor_angle.setSuffix(" \u00b0")
        self.sb_moor_angle.valueChanged.connect(self._on_input_changed)
        lay_moor.addRow("Mooring Departure Angle:", self.sb_moor_angle)

        self.sb_moor_main_t = QDoubleSpinBox()
        self.sb_moor_main_t.setRange(40.0, 160.0)
        self.sb_moor_main_t.setSingleStep(10.0)
        self.sb_moor_main_t.setSuffix(" mm")
        self.sb_moor_main_t.valueChanged.connect(self._on_input_changed)
        lay_moor.addRow("Mooring Lug Main Plate Thk:", self.sb_moor_main_t)

        self.sb_moor_pin = QDoubleSpinBox()
        self.sb_moor_pin.setRange(90.0, 300.0)
        self.sb_moor_pin.setSingleStep(10.0)
        self.sb_moor_pin.setSuffix(" mm")
        self.sb_moor_pin.valueChanged.connect(self._on_input_changed)
        lay_moor.addRow("Mooring Shackle Pin Dia:", self.sb_moor_pin)

        self.sb_lift_wll = QDoubleSpinBox()
        self.sb_lift_wll.setRange(500.0, 8000.0)
        self.sb_lift_wll.setSingleStep(250.0)
        self.sb_lift_wll.setSuffix(" kN")
        self.sb_lift_wll.valueChanged.connect(self._on_input_changed)
        lay_moor.addRow("Top Lifting Total Factored Load:", self.sb_lift_wll)

        self.tabs.addTab(tab_moor, "Mooring & Rigging")

        # Tab 3: Internal Diaphragm & Anodes
        tab_intern = QWidget()
        lay_intern = QFormLayout(tab_intern)

        self.sb_ring_w = QDoubleSpinBox()
        self.sb_ring_w.setRange(200.0, 800.0)
        self.sb_ring_w.setSingleStep(50.0)
        self.sb_ring_w.setSuffix(" mm")
        self.sb_ring_w.valueChanged.connect(self._on_input_changed)
        lay_intern.addRow("Internal Ring Width:", self.sb_ring_w)

        self.sb_ring_t = QDoubleSpinBox()
        self.sb_ring_t.setRange(15.0, 50.0)
        self.sb_ring_t.setSingleStep(5.0)
        self.sb_ring_t.setSuffix(" mm")
        self.sb_ring_t.valueChanged.connect(self._on_input_changed)
        lay_intern.addRow("Internal Ring Thickness:", self.sb_ring_t)

        self.sb_anodes = QSpinBox()
        self.sb_anodes.setRange(4, 32)
        self.sb_anodes.valueChanged.connect(self._on_input_changed)
        lay_intern.addRow("Cathodic Zinc Anodes Count:", self.sb_anodes)

        self.tabs.addTab(tab_intern, "Diaphragms & Anodes")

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
        self.preview_widget = SubseaSuctionPileHeadPreviewWidget(self.params, parent=self)
        main_layout.addWidget(self.preview_widget, stretch=1)

    def _sync_inputs_from_params(self):
        p = self.params
        idx = self.cb_arrangement.findData(p.arrangement)
        if idx >= 0:
            self.cb_arrangement.setCurrentIndex(idx)
        self.sb_pile_od.setValue(p.pile_outer_dia_mm)
        self.sb_pile_wt.setValue(p.pile_wall_thk_mm)
        self.sb_head_thk.setValue(p.head_plate_thk_mm)
        self.sb_suction_press.setValue(p.suction_differential_kpa)
        self.sb_stiff_count.setValue(p.radial_stiffener_count)
        self.sb_stiff_depth.setValue(p.radial_stiffener_depth_mm)
        self.sb_moor_load.setValue(p.mooring_padeye_load_kn)
        self.sb_moor_angle.setValue(p.mooring_padeye_angle_deg)
        self.sb_moor_main_t.setValue(p.mooring_padeye_main_thk_mm)
        self.sb_moor_pin.setValue(p.mooring_padeye_pin_dia_mm)
        self.sb_lift_wll.setValue(p.lifting_padeye_wll_kn)
        self.sb_ring_w.setValue(p.internal_ring_width_mm)
        self.sb_ring_t.setValue(p.internal_ring_thk_mm)
        self.sb_anodes.setValue(p.anode_count)

    def _on_input_changed(self):
        if getattr(self, "_updating", False):
            return
        p = self.params
        p.arrangement = self.cb_arrangement.currentData() or p.arrangement
        p.pile_outer_dia_mm = self.sb_pile_od.value()
        p.pile_wall_thk_mm = self.sb_pile_wt.value()
        p.head_plate_thk_mm = self.sb_head_thk.value()
        p.suction_differential_kpa = self.sb_suction_press.value()
        p.radial_stiffener_count = self.sb_stiff_count.value()
        p.radial_stiffener_depth_mm = self.sb_stiff_depth.value()
        p.mooring_padeye_load_kn = self.sb_moor_load.value()
        p.mooring_padeye_angle_deg = self.sb_moor_angle.value()
        p.mooring_padeye_main_thk_mm = self.sb_moor_main_t.value()
        p.mooring_padeye_pin_dia_mm = self.sb_moor_pin.value()
        p.lifting_padeye_wll_kn = self.sb_lift_wll.value()
        p.internal_ring_width_mm = self.sb_ring_w.value()
        p.internal_ring_thk_mm = self.sb_ring_t.value()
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
