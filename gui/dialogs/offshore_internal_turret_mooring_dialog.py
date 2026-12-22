"""
gui/dialogs/offshore_internal_turret_mooring_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for FPSO Internal Turret Mooring Bearing Collar & Support Ring Girder
(Tekla Component 1065).
Shortcut: Ctrl+Alt+3.
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.offshore_internal_turret_mooring_engine import (
    OffshoreInternalTurretMooringParameters, OffshoreInternalTurretMooringReport,
    OffshoreInternalTurretMooringEngine, TurretMooringPattern
)


class OffshoreInternalTurretMooringPreviewWidget(QFrame):
    """Live 2D CAD plan/cross-section preview canvas for FPSO Internal Turret Mooring 1065."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(440, 270)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = OffshoreInternalTurretMooringParameters()
        self.engine = OffshoreInternalTurretMooringEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: OffshoreInternalTurretMooringParameters, report: OffshoreInternalTurretMooringReport):
        self.params = params
        self.report = report
        self.update()

    def update_data(self, params: OffshoreInternalTurretMooringParameters, report: OffshoreInternalTurretMooringReport):
        self.set_data(params, report)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Moonpool dark ocean background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.48
        cy = h * 0.50

        # Background drafting grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 22000.0, h / 22000.0)

        # 1. Hull Deck & Outer Support Ring Boundary
        outer_r_px = max(80.0, min(140.0, (self.params.moonpool_diameter_mm * 0.5 + self.params.upper_ring_width_mm) * scale))
        painter.setPen(QPen(QColor("#334155"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawEllipse(QPointF(cx, cy), outer_r_px, outer_r_px)

        # 2. Upper Ring Box Girder Annulus
        ring_r_px = max(65.0, min(120.0, (self.params.moonpool_diameter_mm * 0.5 + self.params.upper_ring_width_mm * 0.5) * scale))
        inner_r_px = max(50.0, min(100.0, (self.params.moonpool_diameter_mm * 0.5) * scale))

        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        painter.drawEllipse(QPointF(cx, cy), ring_r_px + 10, ring_r_px + 10)

        # Moonpool clear bore well
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#040d1a")))
        painter.drawEllipse(QPointF(cx, cy), inner_r_px, inner_r_px)

        # 3. Radial Diaphragm Ribs
        diaphragm_count = min(36, max(8, self.params.radial_diaphragm_count))
        painter.setPen(QPen(QColor("#38bdf8"), 1, Qt.PenStyle.DashLine))
        for i in range(diaphragm_count):
            ang = 2.0 * math.pi * i / diaphragm_count
            x1 = cx + inner_r_px * math.cos(ang)
            y1 = cy + inner_r_px * math.sin(ang)
            x2 = cx + (outer_r_px - 4) * math.cos(ang)
            y2 = cy + (outer_r_px - 4) * math.sin(ang)
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        # 4. Bogie Wheel Units on Bogie Track
        bogie_count = min(24, max(4, self.params.bogie_bearing_count))
        track_r_px = (inner_r_px + outer_r_px) * 0.5
        bogie_sz = max(7.0, min(16.0, self.params.bogie_roller_dia_mm * scale * 0.4))
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        for i in range(bogie_count):
            ang = 2.0 * math.pi * i / bogie_count
            bx = cx + track_r_px * math.cos(ang)
            by = cy + track_r_px * math.sin(ang)
            painter.drawRect(QRectF(bx - bogie_sz * 0.5, by - bogie_sz * 0.5, bogie_sz, bogie_sz))

        # 5. Chain Hawse Pipes (distributed inner circle)
        hawse_count = min(16, max(3, self.params.chain_hawse_count))
        hawse_r_px = inner_r_px * 0.65
        hawse_dia_px = max(6.0, min(14.0, self.params.chain_hawse_pipe_od_mm * scale * 0.6))
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor("#047857")))
        for i in range(hawse_count):
            ang = 2.0 * math.pi * i / hawse_count + 0.2
            hx = cx + hawse_r_px * math.cos(ang)
            hy = cy + hawse_r_px * math.sin(ang)
            painter.drawEllipse(QPointF(hx, hy), hawse_dia_px * 0.5, hawse_dia_px * 0.5)

        # 6. Umbilical I-Tubes
        itube_count = min(12, max(2, self.params.umbilical_i_tube_count))
        itube_r_px = inner_r_px * 0.35
        itube_dia_px = max(4.0, min(10.0, self.params.umbilical_i_tube_dia_mm * scale * 0.5))
        painter.setPen(QPen(QColor("#c084fc"), 1))
        painter.setBrush(QBrush(QColor("#7e22ce")))
        for i in range(itube_count):
            ang = 2.0 * math.pi * i / itube_count
            ix = cx + itube_r_px * math.cos(ang)
            iy = cy + itube_r_px * math.sin(ang)
            painter.drawEllipse(QPointF(ix, iy), itube_dia_px * 0.5, itube_dia_px * 0.5)

        # 7. Storm Mooring Tension Vector
        storm_ang = -0.4
        arrow_len = min(110.0, self.params.horizontal_storm_mooring_kn / 240.0)
        ax = cx + (outer_r_px + 10) * math.cos(storm_ang)
        ay = cy + (outer_r_px + 10) * math.sin(storm_ang)
        tx = ax + arrow_len * math.cos(storm_ang)
        ty = ay + arrow_len * math.sin(storm_ang)
        painter.setPen(QPen(QColor("#ef4444"), 3))
        painter.drawLine(QPointF(ax, ay), QPointF(tx, ty))
        painter.drawLine(QPointF(tx, ty), QPointF(tx - 10, ty - 6))
        painter.drawLine(QPointF(tx, ty), QPointF(tx - 6, ty + 10))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "FPSO INTERNAL TURRET MOORING COLLAR (1065)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Moonpool \u00d8{int(self.params.moonpool_diameter_mm)}mm | {self.params.bogie_bearing_count}x Bogies | {self.params.chain_hawse_count}x Hawse Pipes")
        painter.drawText(12, 54, f"Horiz Storm Load: {self.params.horizontal_storm_mooring_kn:.0f} kN | Hertz Stress: {self.report.bogie_hertz_stress_mpa:.1f} MPa")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class OffshoreInternalTurretMooringDialog(QDialog):
    """Tekla Structures Dialog for FPSO Internal Turret Mooring (Component 1065)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    turret_applied = Signal(object)

    def __init__(self, params: Optional[OffshoreInternalTurretMooringParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or OffshoreInternalTurretMooringParameters()
        self.setWindowTitle("FPSO Internal Turret Mooring Bearing Collar (1065) [Ctrl+Alt+3]")
        self.resize(890, 640)
        self.setStyleSheet("""
            QDialog { background-color: #1e293b; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #0f172a; }
            QTabBar::tab { background-color: #1e293b; color: #94a3b8; padding: 8px 16px; border: 1px solid #334155; }
            QTabBar::tab:selected { background-color: #0f172a; color: #38bdf8; font-weight: bold; }
            QGroupBox { border: 1px solid #334155; border-radius: 4px; margin-top: 10px; font-weight: bold; color: #38bdf8; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 4px; }
            QLabel { color: #f8fafc; font-size: 11px; }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f172a; border: 1px solid #334155; color: #f8fafc;
                border-radius: 3px; padding: 3px 6px; font-size: 11px;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
            QPushButton {
                background-color: #0284c7; color: white; border-radius: 4px;
                padding: 6px 14px; font-weight: bold; font-size: 11px;
            }
            QPushButton:hover { background-color: #0369a1; }
            QPushButton#secondaryBtn { background-color: #334155; }
            QPushButton#secondaryBtn:hover { background-color: #475569; }
        """)

        self._build_ui()
        self._recalculate()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 2D Live Preview Canvas
        self.preview_widget = OffshoreInternalTurretMooringPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Moonpool & Ring Girder
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Moonpool Diameter (mm):"), 0, 0)
        self.spin_moonpool_dia = QDoubleSpinBox()
        self.spin_moonpool_dia.setRange(8000.0, 25000.0)
        self.spin_moonpool_dia.setValue(self.params.moonpool_diameter_mm)
        self.spin_moonpool_dia.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_moonpool_dia, 0, 1)

        l1.addWidget(QLabel("Moonpool Height (mm):"), 0, 2)
        self.spin_moonpool_h = QDoubleSpinBox()
        self.spin_moonpool_h.setRange(10000.0, 32000.0)
        self.spin_moonpool_h.setValue(self.params.moonpool_height_mm)
        self.spin_moonpool_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_moonpool_h, 0, 3)

        l1.addWidget(QLabel("Moonpool Wall Thk (mm):"), 1, 0)
        self.spin_moonpool_thk = QDoubleSpinBox()
        self.spin_moonpool_thk.setRange(25.0, 120.0)
        self.spin_moonpool_thk.setValue(self.params.moonpool_wall_thk_mm)
        self.spin_moonpool_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_moonpool_thk, 1, 1)

        l1.addWidget(QLabel("Upper Ring Width (mm):"), 1, 2)
        self.spin_ring_w = QDoubleSpinBox()
        self.spin_ring_w.setRange(1200.0, 4500.0)
        self.spin_ring_w.setValue(self.params.upper_ring_width_mm)
        self.spin_ring_w.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_ring_w, 1, 3)

        l1.addWidget(QLabel("Upper Ring Height (mm):"), 2, 0)
        self.spin_ring_h = QDoubleSpinBox()
        self.spin_ring_h.setRange(1500.0, 5000.0)
        self.spin_ring_h.setValue(self.params.upper_ring_height_mm)
        self.spin_ring_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_ring_h, 2, 1)

        l1.addWidget(QLabel("Ring Plate Thk (mm):"), 2, 2)
        self.spin_ring_t = QDoubleSpinBox()
        self.spin_ring_t.setRange(30.0, 120.0)
        self.spin_ring_t.setValue(self.params.upper_ring_thk_mm)
        self.spin_ring_t.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_ring_t, 2, 3)

        self.tabs.addTab(tab1, "Moonpool & Ring Girder")

        # Tab 2: Bogies & Bearing Support
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Turret Mooring Pattern:"), 0, 0)
        self.combo_pattern = QComboBox()
        self.combo_pattern.addItems([p.value for p in TurretMooringPattern])
        self.combo_pattern.setCurrentText(self.params.turret_pattern.value)
        self.combo_pattern.currentTextChanged.connect(self._on_param_change)
        l2.addWidget(self.combo_pattern, 0, 1)

        l2.addWidget(QLabel("Bogie Bearing Count:"), 0, 2)
        self.spin_bogie_count = QSpinBox()
        self.spin_bogie_count.setRange(6, 32)
        self.spin_bogie_count.setValue(self.params.bogie_bearing_count)
        self.spin_bogie_count.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_bogie_count, 0, 3)

        l2.addWidget(QLabel("Bogie Wheel Dia (mm):"), 1, 0)
        self.spin_bogie_dia = QDoubleSpinBox()
        self.spin_bogie_dia.setRange(500.0, 1600.0)
        self.spin_bogie_dia.setValue(self.params.bogie_roller_dia_mm)
        self.spin_bogie_dia.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_bogie_dia, 1, 1)

        l2.addWidget(QLabel("Bogie Roller Width (mm):"), 1, 2)
        self.spin_bogie_w = QDoubleSpinBox()
        self.spin_bogie_w.setRange(250.0, 900.0)
        self.spin_bogie_w.setValue(self.params.bogie_roller_width_mm)
        self.spin_bogie_w.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_bogie_w, 1, 3)

        l2.addWidget(QLabel("Radial Diaphragm Count:"), 2, 0)
        self.spin_diaphragm_count = QSpinBox()
        self.spin_diaphragm_count.setRange(8, 48)
        self.spin_diaphragm_count.setValue(self.params.radial_diaphragm_count)
        self.spin_diaphragm_count.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_diaphragm_count, 2, 1)

        l2.addWidget(QLabel("Diaphragm Plate Thk (mm):"), 2, 2)
        self.spin_diaphragm_thk = QDoubleSpinBox()
        self.spin_diaphragm_thk.setRange(16.0, 80.0)
        self.spin_diaphragm_thk.setValue(self.params.radial_diaphragm_thk_mm)
        self.spin_diaphragm_thk.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_diaphragm_thk, 2, 3)

        self.tabs.addTab(tab2, "Bogie Track & Diaphragms")

        # Tab 3: Hawse Pipes & Storm Loads
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Mooring Hawse Leg Count:"), 0, 0)
        self.spin_hawse_count = QSpinBox()
        self.spin_hawse_count.setRange(3, 24)
        self.spin_hawse_count.setValue(self.params.chain_hawse_count)
        self.spin_hawse_count.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_hawse_count, 0, 1)

        l3.addWidget(QLabel("Hawse Pipe OD (mm):"), 0, 2)
        self.spin_hawse_od = QDoubleSpinBox()
        self.spin_hawse_od.setRange(400.0, 1200.0)
        self.spin_hawse_od.setValue(self.params.chain_hawse_pipe_od_mm)
        self.spin_hawse_od.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_hawse_od, 0, 3)

        l3.addWidget(QLabel("Umbilical I-Tubes Count:"), 1, 0)
        self.spin_itube_count = QSpinBox()
        self.spin_itube_count.setRange(1, 16)
        self.spin_itube_count.setValue(self.params.umbilical_i_tube_count)
        self.spin_itube_count.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_itube_count, 1, 1)

        l3.addWidget(QLabel("I-Tube Sleeve Dia (mm):"), 1, 2)
        self.spin_itube_dia = QDoubleSpinBox()
        self.spin_itube_dia.setRange(250.0, 800.0)
        self.spin_itube_dia.setValue(self.params.umbilical_i_tube_dia_mm)
        self.spin_itube_dia.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_itube_dia, 1, 3)

        l3.addWidget(QLabel("Horizontal Storm Mooring (kN):"), 2, 0)
        self.spin_storm_h = QDoubleSpinBox()
        self.spin_storm_h.setRange(5000.0, 60000.0)
        self.spin_storm_h.setValue(self.params.horizontal_storm_mooring_kn)
        self.spin_storm_h.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_storm_h, 2, 1)

        l3.addWidget(QLabel("Vertical Mooring Down (kN):"), 2, 2)
        self.spin_storm_v = QDoubleSpinBox()
        self.spin_storm_v.setRange(2000.0, 45000.0)
        self.spin_storm_v.setValue(self.params.vertical_mooring_down_kn)
        self.spin_storm_v.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_storm_v, 2, 3)

        self.tabs.addTab(tab3, "Hawse Pipes & Metocean Storm")

        # Bottom Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_create = QPushButton("Create Elements (3D)")
        self.btn_create.clicked.connect(self._on_create_clicked)
        btn_layout.addWidget(self.btn_create)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.setObjectName("secondaryBtn")
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

    def _on_param_change(self):
        self.params.turret_pattern = TurretMooringPattern(self.combo_pattern.currentText())
        self.params.moonpool_diameter_mm = self.spin_moonpool_dia.value()
        self.params.moonpool_height_mm = self.spin_moonpool_h.value()
        self.params.moonpool_wall_thk_mm = self.spin_moonpool_thk.value()
        self.params.upper_ring_width_mm = self.spin_ring_w.value()
        self.params.upper_ring_height_mm = self.spin_ring_h.value()
        self.params.upper_ring_thk_mm = self.spin_ring_t.value()
        self.params.bogie_bearing_count = self.spin_bogie_count.value()
        self.params.bogie_roller_dia_mm = self.spin_bogie_dia.value()
        self.params.bogie_roller_width_mm = self.spin_bogie_w.value()
        self.params.radial_diaphragm_count = self.spin_diaphragm_count.value()
        self.params.radial_diaphragm_thk_mm = self.spin_diaphragm_thk.value()
        self.params.chain_hawse_count = self.spin_hawse_count.value()
        self.params.chain_hawse_pipe_od_mm = self.spin_hawse_od.value()
        self.params.umbilical_i_tube_count = self.spin_itube_count.value()
        self.params.umbilical_i_tube_dia_mm = self.spin_itube_dia.value()
        self.params.horizontal_storm_mooring_kn = self.spin_storm_h.value()
        self.params.vertical_mooring_down_kn = self.spin_storm_v.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreInternalTurretMooringEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.turret_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.turret_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked

