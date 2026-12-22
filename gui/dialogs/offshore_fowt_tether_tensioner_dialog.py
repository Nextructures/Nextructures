"""
gui/dialogs/offshore_fowt_tether_tensioner_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Floating Offshore Wind Turbine (FOWT)
Substructure Tether Tensioner Porch & Fairlead Stopper Assembly (Tekla Component 1054).
Keyboard Shortcut: Ctrl+Alt+Shift+A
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

from core.offshore_fowt_tether_tensioner_engine import (
    OffshoreFowtTetherTensionerParameters, OffshoreFowtTetherTensionerReport,
    OffshoreFowtTetherTensionerEngine, FowtTetherType
)


class OffshoreFowtTetherTensionerPreviewWidget(QWidget):
    """2D Live CAD preview canvas for FOWT Tether Tensioner Porch (Component 1054)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreFowtTetherTensionerParameters()
        self.engine = OffshoreFowtTetherTensionerEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: OffshoreFowtTetherTensionerParameters, report: OffshoreFowtTetherTensionerReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Wind CAD Background
        painter.fillRect(0, 0, w, h, QColor("#061325"))

        # Technical Grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        p = self.params
        r = self.report

        scale = min(w * 0.70 / max(100.0, p.porch_length_mm * 1.8), h * 0.55 / max(100.0, p.porch_height_mm * 2.5))
        cx = w * 0.35
        cy = h * 0.50

        # 1. Floating Wind Column Shell Curved Arc (Left Boundary)
        painter.setPen(QPen(QColor("#1e3a8a"), 5))
        painter.drawLine(int(cx), int(15), int(cx), int(h - 25))
        painter.setPen(QColor("#64748b"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(int(cx - 95), int(h * 0.50), f"COLUMN\n\u00d8{p.fowt_column_od_mm/1000:.0f}m")

        # 2. Backing Doubler Wrapper Plate
        doubler_h_px = p.backing_doubler_height_mm * scale
        doubler_w_px = max(10.0, p.backing_doubler_thk_mm * scale * 2.0)
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#0284c7", 80)))
        painter.drawRect(QRectF(cx, cy - doubler_h_px * 0.5, doubler_w_px, doubler_h_px))

        # 3. Cantilever Porch Box Girder
        porch_l_px = p.porch_length_mm * scale
        porch_h_px = p.porch_height_mm * scale
        painter.setPen(QPen(QColor("#0284c7"), 3))
        painter.setBrush(QBrush(QColor("#0f172a", 180)))
        painter.drawRect(QRectF(cx + doubler_w_px, cy - porch_h_px * 0.5, porch_l_px, porch_h_px))

        # Internal Diaphragms
        painter.setPen(QPen(QColor("#38bdf8"), 1.5, Qt.PenStyle.DashLine))
        num_diaph = max(1, p.diaphragm_plate_count)
        for i in range(num_diaph):
            frac = (i + 1) / (num_diaph + 1)
            dx = cx + doubler_w_px + porch_l_px * frac
            painter.drawLine(int(dx), int(cy - porch_h_px * 0.5), int(dx), int(cy + porch_h_px * 0.5))

        # 4. Fairlead Sheave Wheel & Trunnion Housing
        wheel_r_px = max(16.0, (p.fairlead_wheel_dia_mm * 0.5) * scale)
        wheel_cx = cx + doubler_w_px + porch_l_px
        wheel_cy = cy
        painter.setPen(QPen(QColor("#f59e0b"), 2.5))
        painter.setBrush(QBrush(QColor("#f59e0b", 160)))
        painter.drawEllipse(QPointF(wheel_cx, wheel_cy), wheel_r_px, wheel_r_px)

        # Trunnion Center Pin
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.drawEllipse(QPointF(wheel_cx, wheel_cy), 8, 8)

        # 5. Mooring Tether Line Exiting at Inclination Angle
        theta_rad = math.radians(p.tether_inclination_deg)
        line_len = 160.0
        line_end_x = wheel_cx + line_len * math.cos(theta_rad)
        line_end_y = wheel_cy + line_len * math.sin(theta_rad)
        painter.setPen(QPen(QColor("#ef4444"), 3))
        painter.drawLine(int(wheel_cx), int(wheel_cy), int(line_end_x), int(line_end_y))

        # Spherical Gimbal Flex-Bearing Collar
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor("#10b981", 120)))
        painter.drawRect(QRectF(wheel_cx - 25, cy - porch_h_px * 0.5 - 12, 50, 12))

        # Title & Annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(15, 25, f"ELEVATION: FOWT Tensioner Porch L={p.porch_length_mm:.0f}mm (Design Pull: {p.mooring_design_tension_kn:.0f}kN @ {p.tether_inclination_deg:.0f}\u00b0)")

        # Status Overlay / Legend at Bottom
        painter.setFont(QFont("Segoe UI", 8))
        color_status = QColor("#10b981") if r.status == "PASS" else QColor("#ef4444")
        painter.setPen(color_status)
        painter.drawText(15, h - 12, f"Status: {r.status} (Util: {r.overall_utilization*100:.1f}%) | Governing: {r.governing_mode}")

        painter.setPen(QColor("#64748b"))
        painter.drawText(w - 240, h - 12, "Tekla 1054 | FOWT Tensioner Porch")


class OffshoreFowtTetherTensionerDialog(QDialog):
    """
    Tekla Structures 2022 Parity Interactive Dialog for Floating Offshore Wind Turbine (FOWT)
    Substructure Tether Tensioner Porch & Fairlead Stopper Assembly (Tekla Component 1054).
    """

    applied = Signal(object)
    create_elements_requested = Signal(object)
    porch_applied = Signal(object)
    tensioner_applied = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreFowtTetherTensionerParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("FOWT Tether Tensioner Porch & Fairlead Stopper (Tekla 1054) - Parity")
        self.resize(780, 650)

        self.params = params or OffshoreFowtTetherTensionerParameters()
        self.engine = OffshoreFowtTetherTensionerEngine(self.params)
        self.report = self.engine.calculate()

        self._updating = True
        self._setup_ui()
        self._populate_fields()
        self._updating = False
        self._recalculate()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)

        # 1. 2D Live CAD Preview Widget
        self.preview_widget = OffshoreFowtTetherTensionerPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # 2. Tabbed Configuration
        self.tabs = QTabWidget(self)

        # Tab 1: Porch Box Girder & Column Hull
        tab_porch = QWidget()
        lay_porch = QFormLayout(tab_porch)

        self.cb_tether_type = QComboBox()
        self.cb_tether_type.addItem("Taut Synthetic Polyester Rope", FowtTetherType.TAUT_SYNTHETIC_POLYESTER)
        self.cb_tether_type.addItem("Semi-Taut Steel Wire Rope", FowtTetherType.SEMI_TAUT_STEEL_WIRE_ROPE)
        self.cb_tether_type.addItem("Catenary Studless Chain R4/R5", FowtTetherType.CATENARY_STUDLESS_CHAIN)
        self.cb_tether_type.currentIndexChanged.connect(self._on_input_changed)
        lay_porch.addRow("Mooring Tether Type:", self.cb_tether_type)

        self.sb_col_od = QDoubleSpinBox()
        self.sb_col_od.setRange(6000.0, 25000.0)
        self.sb_col_od.setSingleStep(500.0)
        self.sb_col_od.setSuffix(" mm")
        self.sb_col_od.valueChanged.connect(self._on_input_changed)
        lay_porch.addRow("FOWT Column Outer Diameter:", self.sb_col_od)

        self.sb_porch_len = QDoubleSpinBox()
        self.sb_porch_len.setRange(1500.0, 6000.0)
        self.sb_porch_len.setSingleStep(200.0)
        self.sb_porch_len.setSuffix(" mm")
        self.sb_porch_len.valueChanged.connect(self._on_input_changed)
        lay_porch.addRow("Porch Outward Outreach Length:", self.sb_porch_len)

        self.sb_porch_w = QDoubleSpinBox()
        self.sb_porch_w.setRange(1200.0, 4500.0)
        self.sb_porch_w.setSingleStep(100.0)
        self.sb_porch_w.setSuffix(" mm")
        self.sb_porch_w.valueChanged.connect(self._on_input_changed)
        lay_porch.addRow("Porch Girder Width:", self.sb_porch_w)

        self.sb_porch_h = QDoubleSpinBox()
        self.sb_porch_h.setRange(800.0, 3000.0)
        self.sb_porch_h.setSingleStep(100.0)
        self.sb_porch_h.setSuffix(" mm")
        self.sb_porch_h.valueChanged.connect(self._on_input_changed)
        lay_porch.addRow("Porch Girder Height:", self.sb_porch_h)

        self.sb_flange_t = QDoubleSpinBox()
        self.sb_flange_t.setRange(20.0, 100.0)
        self.sb_flange_t.setSingleStep(5.0)
        self.sb_flange_t.setSuffix(" mm")
        self.sb_flange_t.valueChanged.connect(self._on_input_changed)
        lay_porch.addRow("Porch Top/Bot Flange Thickness:", self.sb_flange_t)

        self.sb_doubler_t = QDoubleSpinBox()
        self.sb_doubler_t.setRange(25.0, 120.0)
        self.sb_doubler_t.setSingleStep(5.0)
        self.sb_doubler_t.setSuffix(" mm")
        self.sb_doubler_t.valueChanged.connect(self._on_input_changed)
        lay_porch.addRow("Hull Backing Doubler Thickness:", self.sb_doubler_t)

        self.tabs.addTab(tab_porch, "Porch Box & Hull")

        # Tab 2: Fairlead Sheave & Mooring Loads
        tab_loads = QWidget()
        lay_loads = QFormLayout(tab_loads)

        self.sb_tension = QDoubleSpinBox()
        self.sb_tension.setRange(2000.0, 25000.0)
        self.sb_tension.setSingleStep(500.0)
        self.sb_tension.setSuffix(" kN")
        self.sb_tension.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Mooring Storm Design Tension:", self.sb_tension)

        self.sb_inclination = QDoubleSpinBox()
        self.sb_inclination.setRange(15.0, 75.0)
        self.sb_inclination.setSingleStep(5.0)
        self.sb_inclination.setSuffix(" \u00b0")
        self.sb_inclination.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Tether Inclination Angle:", self.sb_inclination)

        self.sb_fatigue_fac = QDoubleSpinBox()
        self.sb_fatigue_fac.setRange(1.1, 2.0)
        self.sb_fatigue_fac.setSingleStep(0.05)
        self.sb_fatigue_fac.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Dynamic Fatigue Amplification:", self.sb_fatigue_fac)

        self.sb_wheel_dia = QDoubleSpinBox()
        self.sb_wheel_dia.setRange(500.0, 1800.0)
        self.sb_wheel_dia.setSingleStep(50.0)
        self.sb_wheel_dia.setSuffix(" mm")
        self.sb_wheel_dia.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Fairlead Turning Sheave Diameter:", self.sb_wheel_dia)

        self.sb_pin_dia = QDoubleSpinBox()
        self.sb_pin_dia.setRange(120.0, 450.0)
        self.sb_pin_dia.setSingleStep(10.0)
        self.sb_pin_dia.setSuffix(" mm")
        self.sb_pin_dia.valueChanged.connect(self._on_input_changed)
        lay_loads.addRow("Trunnion Hinge Pin Diameter:", self.sb_pin_dia)

        self.tabs.addTab(tab_loads, "Fairlead & Mooring Loads")

        # Tab 3: Internal Diaphragms & Shear Keys
        tab_stiff = QWidget()
        lay_stiff = QFormLayout(tab_stiff)

        self.sb_diaph_count = QSpinBox()
        self.sb_diaph_count.setRange(2, 8)
        self.sb_diaph_count.valueChanged.connect(self._on_input_changed)
        lay_stiff.addRow("Internal Vertical Diaphragms:", self.sb_diaph_count)

        self.sb_diaph_t = QDoubleSpinBox()
        self.sb_diaph_t.setRange(15.0, 60.0)
        self.sb_diaph_t.setSingleStep(2.0)
        self.sb_diaph_t.setSuffix(" mm")
        self.sb_diaph_t.valueChanged.connect(self._on_input_changed)
        lay_stiff.addRow("Diaphragm Plate Thickness:", self.sb_diaph_t)

        self.sb_key_w = QDoubleSpinBox()
        self.sb_key_w.setRange(80.0, 300.0)
        self.sb_key_w.setSingleStep(10.0)
        self.sb_key_w.setSuffix(" mm")
        self.sb_key_w.valueChanged.connect(self._on_input_changed)
        lay_stiff.addRow("Anti-Torque Shear Key Width:", self.sb_key_w)

        self.sb_key_t = QDoubleSpinBox()
        self.sb_key_t.setRange(20.0, 80.0)
        self.sb_key_t.setSingleStep(5.0)
        self.sb_key_t.setSuffix(" mm")
        self.sb_key_t.valueChanged.connect(self._on_input_changed)
        lay_stiff.addRow("Shear Key Plate Thickness:", self.sb_key_t)

        self.sb_anode_count = QSpinBox()
        self.sb_anode_count.setRange(6, 36)
        self.sb_anode_count.setSingleStep(2)
        self.sb_anode_count.valueChanged.connect(self._on_input_changed)
        lay_stiff.addRow("Sacrificial Zinc Anodes Count:", self.sb_anode_count)

        self.tabs.addTab(tab_stiff, "Diaphragms & Shear Keys")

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
        idx = self.cb_tether_type.findData(p.tether_type)
        if idx >= 0:
            self.cb_tether_type.setCurrentIndex(idx)
        self.sb_col_od.setValue(p.fowt_column_od_mm)
        self.sb_porch_len.setValue(p.porch_length_mm)
        self.sb_porch_w.setValue(p.porch_width_mm)
        self.sb_porch_h.setValue(p.porch_height_mm)
        self.sb_flange_t.setValue(p.porch_flange_thk_mm)
        self.sb_doubler_t.setValue(p.backing_doubler_thk_mm)

        self.sb_tension.setValue(p.mooring_design_tension_kn)
        self.sb_inclination.setValue(p.tether_inclination_deg)
        self.sb_fatigue_fac.setValue(p.dynamic_fatigue_factor)
        self.sb_wheel_dia.setValue(p.fairlead_wheel_dia_mm)
        self.sb_pin_dia.setValue(p.trunnion_pin_dia_mm)

        self.sb_diaph_count.setValue(p.diaphragm_plate_count)
        self.sb_diaph_t.setValue(p.diaphragm_plate_thk_mm)
        self.sb_key_w.setValue(p.shear_key_width_mm)
        self.sb_key_t.setValue(p.shear_key_thk_mm)
        self.sb_anode_count.setValue(p.anode_count)

    def _on_input_changed(self):
        if getattr(self, "_updating", False):
            return
        p = self.params
        p.tether_type = self.cb_tether_type.currentData()
        p.fowt_column_od_mm = self.sb_col_od.value()
        p.porch_length_mm = self.sb_porch_len.value()
        p.porch_width_mm = self.sb_porch_w.value()
        p.porch_height_mm = self.sb_porch_h.value()
        p.porch_flange_thk_mm = self.sb_flange_t.value()
        p.backing_doubler_thk_mm = self.sb_doubler_t.value()

        p.mooring_design_tension_kn = self.sb_tension.value()
        p.tether_inclination_deg = self.sb_inclination.value()
        p.dynamic_fatigue_factor = self.sb_fatigue_fac.value()
        p.fairlead_wheel_dia_mm = self.sb_wheel_dia.value()
        p.trunnion_pin_dia_mm = self.sb_pin_dia.value()

        p.diaphragm_plate_count = self.sb_diaph_count.value()
        p.diaphragm_plate_thk_mm = self.sb_diaph_t.value()
        p.shear_key_width_mm = self.sb_key_w.value()
        p.shear_key_thk_mm = self.sb_key_t.value()
        p.anode_count = self.sb_anode_count.value()

        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreFowtTetherTensionerEngine(self.params)
        self.report = self.engine.calculate()
        self.preview_widget.set_data(self.params, self.report)

        r = self.report
        status_txt = (
            f"Status: {r.status} (Max Utilization: {r.overall_utilization*100:.1f}% -- Governing: {r.governing_mode})\n"
            f"Factored Dynamic Tension: {r.factored_line_tension_kn:.1f} kN | "
            f"Porch Flange Bending: {r.porch_flange_bending_stress_mpa:.1f} MPa (Limit: {r.allowable_flange_stress_mpa:.1f} MPa)\n"
            f"Porch Web Shear: {r.porch_web_shear_stress_mpa:.1f} MPa | "
            f"Trunnion Pin Double Shear: {r.trunnion_pin_shear_stress_mpa:.1f} MPa\n"
            f"Hull Backing Doubler: {r.hull_backing_doubler_stress_mpa:.1f} MPa | "
            f"Shear Key Lateral Bearing: {r.shear_key_bearing_stress_mpa:.1f} MPa"
        )
        self.lbl_status.setText(status_txt)
        bg = "#064e3b" if r.status == "PASS" else "#7f1d1d"
        fg = "#6ee7b7" if r.status == "PASS" else "#fca5a5"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: {fg}; font-weight: bold; padding: 6px; border-radius: 4px;")

    def _on_apply_clicked(self):
        self._recalculate()
        self.applied.emit(self.report)
        self.porch_applied.emit(self.report)
        self.tensioner_applied.emit(self.report)

    def _on_create_clicked(self):
        self._recalculate()
        self.create_elements_requested.emit(self.report)

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
