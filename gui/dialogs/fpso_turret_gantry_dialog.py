"""
gui/dialogs/fpso_turret_gantry_dialog.py

Interactive Tekla-Themed Dialog for FPSO Mooring Turret Gantry & Hawse Table
(Tekla Structures Component 1087 / DNVGL-OS-E301 / API RP 2SK / ABS FPSO Rules Parity).
Features live 2D CAD elevation canvas, turret cylindrical shell, lower chain hawse table,
inclined hawse pipes, bogie roller wheels, upper bearing ring, and 3-tier fluid swivel gantry.
"""

from __future__ import annotations
import math
from typing import Optional

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QPushButton, QGroupBox, QTabWidget, QWidget, QFrame, QSizePolicy
)
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath
)

from core.fpso_turret_gantry_engine import (
    FpsoTurretGantryParameters, FpsoTurretGantryDesignReport,
    FpsoTurretGantryEngine, TurretType
)


class FpssoTurretGantryPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering FPSO Mooring Turret Gantry (Component 1087)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = FpsoTurretGantryParameters()
        self.report: Optional[FpsoTurretGantryDesignReport] = None
        self.setMinimumSize(540, 340)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: FpsoTurretGantryParameters, report: FpsoTurretGantryDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Dark CAD background
        painter.fillRect(0, 0, w, h, QColor("#0d1117"))

        # Faint CAD grid
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            return

        cx = w / 2.0

        turret_dia_m = self.params.turret_outer_dia_m
        tot_h_m = self.params.turret_height_m + self.params.swivel_gantry_height_m + 4.0

        scale_x = (w - 140.0) / max(10.0, turret_dia_m * 1.8)
        scale_y = (h - 90.0) / max(20.0, tot_h_m)
        scale = min(scale_x, scale_y)

        draw_turret_dia = turret_dia_m * scale
        draw_turret_h = self.params.turret_height_m * scale
        draw_gantry_h = self.params.swivel_gantry_height_m * scale

        # Main deck level / Collar ring elevation
        collar_y = h / 2.0 + 10.0
        turret_base_y = collar_y + draw_turret_h
        gantry_top_y = collar_y - draw_gantry_h

        # 1. Main Turret Cylindrical Outer Shell (Between collar and base)
        turret_rect = QRectF(cx - draw_turret_dia / 2.0, collar_y, draw_turret_dia, draw_turret_h)
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(turret_rect)

        # 2. Lower Chain Hawse Table Deck (At turret bottom)
        deck_h = 10.0
        table_rect = QRectF(cx - draw_turret_dia / 2.0 - 10.0, turret_base_y - deck_h, draw_turret_dia + 20.0, deck_h)
        painter.setPen(QPen(QColor("#475569"), 1.5))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(table_rect)

        # Catenary Mooring Chains (Extending downwards and outwards)
        theta_rad = math.radians(self.params.chain_catenary_angle_deg)
        painter.setPen(QPen(QColor("#f59e0b"), 2.5, Qt.PenStyle.DashLine))
        for sign_x in [-1, 1]:
            hawse_exit_x = cx + sign_x * (draw_turret_dia * 0.4)
            chain_end_x = hawse_exit_x + sign_x * 45.0
            chain_end_y = turret_base_y + 40.0
            painter.drawLine(int(hawse_exit_x), int(turret_base_y), int(chain_end_x), int(chain_end_y))

        # 3. Upper Bogie Bearing Ring & Bogie Wheels
        ring_w = self.params.bearing_ring_dia_m * scale
        ring_rect = QRectF(cx - ring_w / 2.0, collar_y - 8.0, ring_w, 14.0)
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor("#fb923c")))
        painter.drawRoundedRect(ring_rect, 3, 3)

        # Bogie Wheel Rollers (Left and Right pairs)
        painter.setBrush(QBrush(QColor("#e2e8f0")))
        for sign_x in [-1, 1]:
            wx = cx + sign_x * (ring_w / 2.0 - 12.0)
            painter.drawEllipse(QPointF(wx, collar_y - 12.0), 7, 7)

        # 4. Multi-Tier Swivel Stack Gantry Tower (Above Deck Level)
        gantry_w = draw_turret_dia * 0.55
        # 4 Corner Truss Legs
        painter.setPen(QPen(QColor("#ef4444"), 2.5))
        painter.drawLine(int(cx - gantry_w / 2.0), int(collar_y), int(cx - gantry_w / 2.0), int(gantry_top_y))
        painter.drawLine(int(cx + gantry_w / 2.0), int(collar_y), int(cx + gantry_w / 2.0), int(gantry_top_y))

        # Tier Platforms & Swivel Toroids
        tiers = self.params.num_swivel_tiers
        tier_step = draw_gantry_h / tiers
        for t in range(tiers):
            ty = collar_y - (t + 1) * tier_step
            # Platform Deck
            painter.setPen(QPen(QColor("#94a3b8"), 1.5))
            painter.drawLine(int(cx - gantry_w / 2.0 - 10), int(ty), int(cx + gantry_w / 2.0 + 10), int(ty))

            # Swivel Toroidal Vessel (Yellow / Gold)
            swivel_w = gantry_w * (0.8 - t * 0.1)
            swivel_rect = QRectF(cx - swivel_w / 2.0, ty + 4.0, swivel_w, tier_step * 0.5)
            painter.setPen(QPen(QColor("#ca8a04"), 1.5))
            painter.setBrush(QBrush(QColor("#eab308")))
            painter.drawRoundedRect(swivel_rect, 4, 4)

        # Text & Dimension Overlays
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(14, 24, f"FPSO Turret Gantry (1087) | Turret \u00d8{turret_dia_m:.1f} m x {self.params.turret_height_m:.1f} m")
        painter.drawText(14, 42, f"Mooring Lines: {self.params.num_mooring_lines}x R5 \u00d8{int(self.params.chain_diameter_mm)}mm | Bogie Wheels: {self.params.num_bogie_wheels}x")

        # Adequacy Badge
        is_ok = (self.report.adequacy == "ADEQUATE")
        badge_bg = QColor("#166534") if is_ok else QColor("#991b1b")
        badge_fg = QColor("#86efac") if is_ok else QColor("#fca5a5")
        badge_rect = QRectF(w - 150, 14, 136, 26)
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(QPen(badge_fg, 1))
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"{self.report.adequacy}")

        # Metrics Footer
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#cbd5e1"))
        y_bot = h - 14
        painter.drawText(14, y_bot, (
            f"Bogie Hertz Stress: {self.report.hertzian_contact_stress_mpa:.1f} MPa ({self.report.bogie_wheel_utilization:.2f}) | "
            f"Hawse Shear: {self.report.hawse_shear_utilization:.2f} | "
            f"Gantry Chord: {self.report.gantry_chord_utilization:.2f} | "
            f"Overturn: {self.report.turret_overturning_moment_knm:.0f} kNm"
        ))


class FpsoTurretGantryDialog(QDialog):
    """Tekla Structures Dialog for FPSO Mooring Turret Gantry (Component 1087)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, params: Optional[FpsoTurretGantryParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or FpsoTurretGantryParameters()
        self.setWindowTitle("FPSO Mooring Turret Gantry & Hawse Table (1087)")
        self.resize(880, 620)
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
            QLineEdit:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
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

        # Live Canvas
        self.preview_widget = FpssoTurretGantryPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Turret Architecture
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Turret Configuration:"), 0, 0)
        self.combo_type = QComboBox()
        self.combo_type.addItems(["INTERNAL_MOONPOOL", "EXTERNAL_BOW_CANTILEVER"])
        self.combo_type.setCurrentText(self.params.turret_type.value)
        self.combo_type.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_type, 0, 1)

        l1.addWidget(QLabel("Turret Outer Dia (m):"), 0, 2)
        self.spin_turret_dia = QDoubleSpinBox()
        self.spin_turret_dia.setRange(6.0, 30.0)
        self.spin_turret_dia.setValue(self.params.turret_outer_dia_m)
        self.spin_turret_dia.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_turret_dia, 0, 3)

        l1.addWidget(QLabel("Turret Height (m):"), 1, 0)
        self.spin_turret_h = QDoubleSpinBox()
        self.spin_turret_h.setRange(8.0, 35.0)
        self.spin_turret_h.setValue(self.params.turret_height_m)
        self.spin_turret_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_turret_h, 1, 1)

        l1.addWidget(QLabel("Swivel Gantry Height (m):"), 1, 2)
        self.spin_gantry_h = QDoubleSpinBox()
        self.spin_gantry_h.setRange(6.0, 30.0)
        self.spin_gantry_h.setValue(self.params.swivel_gantry_height_m)
        self.spin_gantry_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_gantry_h, 1, 3)

        l1.addWidget(QLabel("Swivel Stack Tiers:"), 2, 0)
        self.spin_tiers = QSpinBox()
        self.spin_tiers.setRange(1, 6)
        self.spin_tiers.setValue(self.params.num_swivel_tiers)
        self.spin_tiers.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_tiers, 2, 1)

        self.tabs.addTab(tab1, "Turret Architecture")

        # Tab 2: Mooring System & Hawse Pipes
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Mooring Line Count:"), 0, 0)
        self.spin_lines = QSpinBox()
        self.spin_lines.setRange(4, 24)
        self.spin_lines.setValue(self.params.num_mooring_lines)
        self.spin_lines.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_lines, 0, 1)

        l2.addWidget(QLabel("Chain Diameter (mm):"), 0, 2)
        self.spin_chain = QDoubleSpinBox()
        self.spin_chain.setRange(80.0, 220.0)
        self.spin_chain.setValue(self.params.chain_diameter_mm)
        self.spin_chain.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_chain, 0, 3)

        l2.addWidget(QLabel("Design Tension / Line (kN):"), 1, 0)
        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(1000.0, 15000.0)
        self.spin_tension.setValue(self.params.design_line_tension_kn)
        self.spin_tension.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_tension, 1, 1)

        l2.addWidget(QLabel("Catenary Angle (deg):"), 1, 2)
        self.spin_cat = QDoubleSpinBox()
        self.spin_cat.setRange(20.0, 75.0)
        self.spin_cat.setValue(self.params.chain_catenary_angle_deg)
        self.spin_cat.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_cat, 1, 3)

        self.tabs.addTab(tab2, "Mooring & Hawse Pipes")

        # Tab 3: Upper Bearing & Bogie Wheels
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Bearing Ring Pitch Dia (m):"), 0, 0)
        self.spin_bearing_dia = QDoubleSpinBox()
        self.spin_bearing_dia.setRange(8.0, 35.0)
        self.spin_bearing_dia.setValue(self.params.bearing_ring_dia_m)
        self.spin_bearing_dia.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_bearing_dia, 0, 1)

        l3.addWidget(QLabel("Number of Bogie Wheels:"), 0, 2)
        self.spin_wheels = QSpinBox()
        self.spin_wheels.setRange(8, 48)
        self.spin_wheels.setValue(self.params.num_bogie_wheels)
        self.spin_wheels.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_wheels, 0, 3)

        l3.addWidget(QLabel("Wheel Diameter (mm):"), 1, 0)
        self.spin_wheel_dia = QDoubleSpinBox()
        self.spin_wheel_dia.setRange(500.0, 1800.0)
        self.spin_wheel_dia.setValue(self.params.bogie_wheel_dia_mm)
        self.spin_wheel_dia.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_wheel_dia, 1, 1)

        l3.addWidget(QLabel("Wheel Contact Face (mm):"), 1, 2)
        self.spin_wheel_w = QDoubleSpinBox()
        self.spin_wheel_w.setRange(150.0, 700.0)
        self.spin_wheel_w.setValue(self.params.bogie_wheel_width_mm)
        self.spin_wheel_w.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_wheel_w, 1, 3)

        self.tabs.addTab(tab3, "Bearing & Bogie Wheels")

        # Bottom Buttons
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
        self.params.turret_type = TurretType(self.combo_type.currentText())
        self.params.turret_outer_dia_m = self.spin_turret_dia.value()
        self.params.turret_height_m = self.spin_turret_h.value()
        self.params.swivel_gantry_height_m = self.spin_gantry_h.value()
        self.params.num_swivel_tiers = self.spin_tiers.value()
        self.params.num_mooring_lines = self.spin_lines.value()
        self.params.chain_diameter_mm = self.spin_chain.value()
        self.params.design_line_tension_kn = self.spin_tension.value()
        self.params.chain_catenary_angle_deg = self.spin_cat.value()
        self.params.bearing_ring_dia_m = self.spin_bearing_dia.value()
        self.params.num_bogie_wheels = self.spin_wheels.value()
        self.params.bogie_wheel_dia_mm = self.spin_wheel_dia.value()
        self.params.bogie_wheel_width_mm = self.spin_wheel_w.value()
        self._recalculate()

    def _recalculate(self):
        report = FpsoTurretGantryEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.accept()
