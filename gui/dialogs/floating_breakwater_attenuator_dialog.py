"""
gui/dialogs/floating_breakwater_attenuator_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Marine Floating Breakwater Wave Attenuator Pontoon & Tendon Coupler
(Tekla Component 1062).
Shortcut: Ctrl+Alt+9.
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

from core.floating_breakwater_attenuator_engine import (
    FloatingBreakwaterAttenuatorParameters, FloatingBreakwaterAttenuatorReport,
    FloatingBreakwaterAttenuatorEngine, BreakwaterHullType
)


class FloatingBreakwaterAttenuatorPreviewWidget(QFrame):
    """Live 2D CAD cross-section/elevation preview canvas for Floating Breakwater 1062."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(440, 270)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = FloatingBreakwaterAttenuatorParameters()
        self.engine = FloatingBreakwaterAttenuatorEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: FloatingBreakwaterAttenuatorParameters, report: FloatingBreakwaterAttenuatorReport):
        self.params = params
        self.report = report
        self.update()

    def update_data(self, params: FloatingBreakwaterAttenuatorParameters, report: FloatingBreakwaterAttenuatorReport):
        self.set_data(params, report)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Marine seawater background
        painter.fillRect(0, 0, w, h, QColor("#081326"))
        cx = w * 0.48
        cy = h * 0.52

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 14000.0, h / 9000.0)

        # 1. Twin-Keel Catamaran Concrete Pontoon Hull Cross-Section
        hull_w_px = max(110.0, min(240.0, self.params.module_width_mm * scale))
        hull_h_px = max(55.0, min(120.0, self.params.module_height_mm * scale))
        half_w = hull_w_px * 0.5
        hull_y = cy - hull_h_px * 0.4

        # Waterline
        water_y = hull_y + (self.params.freeboard_mm * scale)
        painter.setPen(QPen(QColor("#06b6d4"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(15, int(water_y), w - 15, int(water_y))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#22d3ee"))
        painter.drawText(20, int(water_y - 6), f"SWL (Freeboard {self.params.freeboard_mm/1000:.1f}m)")

        # Main Twin-Keel Pontoon Shell
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(cx - half_w, hull_y, hull_w_px, hull_h_px))

        # 2. Internal EPS Expanded Closed-Cell Foam Buoyancy Infill (Twin cells)
        cell_w = hull_w_px * 0.38
        cell_h = hull_h_px * 0.70
        painter.setPen(QPen(QColor("#cbd5e1"), 1))
        painter.setBrush(QBrush(QColor("#f8fafc")))
        # Port cell
        painter.drawRect(QRectF(cx - half_w + 12, hull_y + 12, cell_w, cell_h))
        # Starboard cell
        painter.drawRect(QRectF(cx + half_w - 12 - cell_w, hull_y + 12, cell_w, cell_h))

        # 3. Wave-Dissipating Bottom Keel Skirts
        skirt_d_px = max(12.0, min(36.0, self.params.keel_skirt_depth_mm * scale))
        skirt_w_px = 12.0
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        # Port keel skirt
        painter.drawRect(QRectF(cx - half_w, hull_y + hull_h_px, skirt_w_px, skirt_d_px))
        # Starboard keel skirt
        painter.drawRect(QRectF(cx + half_w - skirt_w_px, hull_y + hull_h_px, skirt_w_px, skirt_d_px))

        # 4. Inter-Module Articulated Flex-Tendon Coupler & Bumpers (Right Edge)
        joint_x = cx + half_w
        painter.setPen(QPen(QColor("#f59e0b"), 3))
        # Pre-tensioned tendon rod
        painter.drawLine(QPointF(joint_x - 15, cy), QPointF(joint_x + 35, cy))
        # Spherical keeper socket
        painter.setPen(QPen(QColor("#e2e8f0"), 2))
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.drawEllipse(QPointF(joint_x + 10, cy), 8, 8)
        # Heavy elastomeric compression bumper
        painter.setPen(QPen(QColor("#0f172a"), 2))
        painter.setBrush(QBrush(QColor(15, 23, 42, 200)))
        painter.drawRect(QRectF(joint_x, cy - 25, 14, 50))

        # 5. Bottom Catenary Mooring Chain Line & Tension Vector
        moor_x = cx - half_w + 15
        moor_y = hull_y + hull_h_px
        painter.setPen(QPen(QColor("#dc2626"), 2))
        # Catenary chain line departing at angle
        painter.drawLine(QPointF(moor_x, moor_y), QPointF(moor_x - 70, moor_y + 50))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#f87171"))
        painter.drawText(int(moor_x - 85), int(moor_y + 65), f"Tension {self.report.mooring_tension_kn:.0f}kN")

        # 6. Incident Wave & Attenuated Transmitted Wave Graphics
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        # Incoming wave crest (Left)
        inc_path = QPainterPath()
        inc_path.moveTo(20, water_y)
        inc_path.quadTo(cx - half_w - 30, water_y - 25, cx - half_w - 5, water_y)
        painter.drawPath(inc_path)
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(25, int(water_y - 28), f"Hi={self.params.incident_wave_height_m:.1f}m")

        # Transmitted wave (Right - lower amplitude)
        trans_path = QPainterPath()
        trans_path.moveTo(joint_x + 40, water_y)
        trans_path.quadTo(w - 30, water_y - 10, w - 10, water_y)
        painter.setPen(QPen(QColor("#22c55e"), 2))
        painter.drawPath(trans_path)
        painter.setPen(QColor("#4ade80"))
        painter.drawText(w - 120, int(water_y - 14), f"Ht={self.params.incident_wave_height_m*self.report.wave_transmission_coeff:.1f}m (Kt={self.report.wave_transmission_coeff:.2f})")

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "FLOATING BREAKWATER WAVE ATTENUATOR (1062)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Catamaran Module {self.params.module_length_mm/1000:.0f}mx{self.params.module_width_mm/1000:.0f}mx{self.params.module_height_mm/1000:.0f}m | EPS Foam Cores | Keel Skirts {self.params.keel_skirt_depth_mm:.0f}mm")
        painter.drawText(12, 54, f"Wave Attenuation: {(1.0-self.report.wave_transmission_coeff)*100:.0f}% Dissipated | Tendon Stress: {self.report.tendon_tensile_stress_mpa:.1f}MPa | Buoyancy FOS: {self.report.buoyancy_reserve_factor:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class FloatingBreakwaterAttenuatorDialog(QDialog):
    """Tekla Structures Dialog for Marine Floating Breakwater (Component 1062)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    attenuator_applied = Signal(object)
    breakwater_applied = Signal(object)

    def __init__(self, params: Optional[FloatingBreakwaterAttenuatorParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or FloatingBreakwaterAttenuatorParameters()
        self.setWindowTitle("Marine Floating Breakwater Wave Attenuator (1062) [Ctrl+Alt+9]")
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
        self.preview_widget = FloatingBreakwaterAttenuatorPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Pontoon Module Dimensions
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Module Length (mm):"), 0, 0)
        self.spin_mod_l = QDoubleSpinBox()
        self.spin_mod_l.setRange(15000.0, 50000.0)
        self.spin_mod_l.setValue(self.params.module_length_mm)
        self.spin_mod_l.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_mod_l, 0, 1)

        l1.addWidget(QLabel("Beam Width (mm):"), 0, 2)
        self.spin_mod_w = QDoubleSpinBox()
        self.spin_mod_w.setRange(4000.0, 16000.0)
        self.spin_mod_w.setValue(self.params.module_width_mm)
        self.spin_mod_w.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_mod_w, 0, 3)

        l1.addWidget(QLabel("Pontoon Height (mm):"), 1, 0)
        self.spin_mod_h = QDoubleSpinBox()
        self.spin_mod_h.setRange(2500.0, 6500.0)
        self.spin_mod_h.setValue(self.params.module_height_mm)
        self.spin_mod_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_mod_h, 1, 1)

        l1.addWidget(QLabel("Concrete Wall Thk (mm):"), 1, 2)
        self.spin_wall_t = QDoubleSpinBox()
        self.spin_wall_t.setRange(150.0, 500.0)
        self.spin_wall_t.setValue(self.params.wall_thickness_mm)
        self.spin_wall_t.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_wall_t, 1, 3)

        l1.addWidget(QLabel("Keel Skirt Depth (mm):"), 2, 0)
        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(400.0, 2500.0)
        self.spin_skirt_d.setValue(self.params.keel_skirt_depth_mm)
        self.spin_skirt_d.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_skirt_d, 2, 1)

        l1.addWidget(QLabel("Nominal Freeboard (mm):"), 2, 2)
        self.spin_freeboard = QDoubleSpinBox()
        self.spin_freeboard.setRange(800.0, 2500.0)
        self.spin_freeboard.setValue(self.params.freeboard_mm)
        self.spin_freeboard.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_freeboard, 2, 3)

        self.tabs.addTab(tab1, "Pontoon Hull Geometry")

        # Tab 2: Metocean Waves & Attenuation
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Breakwater Hull Type:"), 0, 0)
        self.combo_hull = QComboBox()
        self.combo_hull.addItems([h.value for h in BreakwaterHullType])
        self.combo_hull.setCurrentText(self.params.hull_type.value)
        self.combo_hull.currentTextChanged.connect(self._on_param_change)
        l2.addWidget(self.combo_hull, 0, 1)

        l2.addWidget(QLabel("Incident Wave Height Hi (m):"), 0, 2)
        self.spin_hi = QDoubleSpinBox()
        self.spin_hi.setRange(1.0, 7.0)
        self.spin_hi.setValue(self.params.incident_wave_height_m)
        self.spin_hi.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_hi, 0, 3)

        l2.addWidget(QLabel("Wave Period Tp (s):"), 1, 0)
        self.spin_tp = QDoubleSpinBox()
        self.spin_tp.setRange(3.0, 12.0)
        self.spin_tp.setValue(self.params.incident_wave_period_s)
        self.spin_tp.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_tp, 1, 1)

        l2.addWidget(QLabel("Water Depth (m):"), 1, 2)
        self.spin_depth = QDoubleSpinBox()
        self.spin_depth.setRange(6.0, 45.0)
        self.spin_depth.setValue(self.params.water_depth_m)
        self.spin_depth.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_depth, 1, 3)

        l2.addWidget(QLabel("Target Transmission Kt:"), 2, 0)
        self.spin_kt = QDoubleSpinBox()
        self.spin_kt.setRange(0.20, 0.75)
        self.spin_kt.setSingleStep(0.05)
        self.spin_kt.setValue(self.params.target_transmission_coeff)
        self.spin_kt.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_kt, 2, 1)

        self.tabs.addTab(tab2, "Waves & Transmission (Kt)")

        # Tab 3: Tendon Couplers & Mooring
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Tendon Rod Dia (mm):"), 0, 0)
        self.spin_tendon_dia = QDoubleSpinBox()
        self.spin_tendon_dia.setRange(40.0, 100.0)
        self.spin_tendon_dia.setValue(self.params.tendon_rod_dia_mm)
        self.spin_tendon_dia.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_tendon_dia, 0, 1)

        l3.addWidget(QLabel("Tendon Rod Count:"), 0, 2)
        self.spin_tendon_cnt = QSpinBox()
        self.spin_tendon_cnt.setRange(2, 12)
        self.spin_tendon_cnt.setValue(self.params.tendon_rod_count)
        self.spin_tendon_cnt.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_tendon_cnt, 0, 3)

        l3.addWidget(QLabel("Tendon Preload (kN):"), 1, 0)
        self.spin_preload = QDoubleSpinBox()
        self.spin_preload.setRange(200.0, 2500.0)
        self.spin_preload.setValue(self.params.tendon_preload_kn)
        self.spin_preload.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_preload, 1, 1)

        l3.addWidget(QLabel("Joint Articulation (deg):"), 1, 2)
        self.spin_artic = QDoubleSpinBox()
        self.spin_artic.setRange(2.0, 15.0)
        self.spin_artic.setValue(self.params.joint_articulation_deg)
        self.spin_artic.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_artic, 1, 3)

        l3.addWidget(QLabel("Mooring Line MBL (kN):"), 2, 0)
        self.spin_mbl = QDoubleSpinBox()
        self.spin_mbl.setRange(1500.0, 8000.0)
        self.spin_mbl.setValue(self.params.mooring_mbl_kn)
        self.spin_mbl.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_mbl, 2, 1)

        l3.addWidget(QLabel("Peak Storm Tension (kN):"), 2, 2)
        self.spin_peak_t = QDoubleSpinBox()
        self.spin_peak_t.setRange(500.0, 4500.0)
        self.spin_peak_t.setValue(self.params.peak_mooring_tension_kn)
        self.spin_peak_t.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_peak_t, 2, 3)

        self.tabs.addTab(tab3, "Tendons & Catenary Mooring")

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
        self.params.module_length_mm = self.spin_mod_l.value()
        self.params.module_width_mm = self.spin_mod_w.value()
        self.params.module_height_mm = self.spin_mod_h.value()
        self.params.wall_thickness_mm = self.spin_wall_t.value()
        self.params.keel_skirt_depth_mm = self.spin_skirt_d.value()
        self.params.freeboard_mm = self.spin_freeboard.value()
        self.params.hull_type = BreakwaterHullType(self.combo_hull.currentText())
        self.params.incident_wave_height_m = self.spin_hi.value()
        self.params.incident_wave_period_s = self.spin_tp.value()
        self.params.water_depth_m = self.spin_depth.value()
        self.params.target_transmission_coeff = self.spin_kt.value()
        self.params.tendon_rod_dia_mm = self.spin_tendon_dia.value()
        self.params.tendon_rod_count = self.spin_tendon_cnt.value()
        self.params.tendon_preload_kn = self.spin_preload.value()
        self.params.joint_articulation_deg = self.spin_artic.value()
        self.params.mooring_mbl_kn = self.spin_mbl.value()
        self.params.peak_mooring_tension_kn = self.spin_peak_t.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = FloatingBreakwaterAttenuatorEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.attenuator_applied.emit(self.params)
        self.breakwater_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.attenuator_applied.emit(self.params)
        self.breakwater_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
