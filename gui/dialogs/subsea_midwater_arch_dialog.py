"""
gui/dialogs/subsea_midwater_arch_dialog.py

Interactive Tekla-Themed Dialog for Subsea Flexible Riser Mid-Water Arch (MWA) System
(Tekla Structures Component 1082 / API RP 17B / API Spec 17L1 / DNV-ST-F201 Parity).
Features live 2D CAD elevation canvas, twin buoyancy tanks, curved riser gutter cradles,
flexible riser lanes, vertical synthetic tether legs, and seabed clump weight gravity anchor base.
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

from core.subsea_midwater_arch_engine import (
    SubseaMidwaterArchParameters, SubseaMidwaterArchDesignReport,
    SubseaMidwaterArchEngine, MwaArchLayout
)


class SubseaMidwaterArchPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Subsea Mid-Water Arch (Component 1082)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = SubseaMidwaterArchParameters()
        self.report: Optional[SubseaMidwaterArchDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: SubseaMidwaterArchParameters, report: SubseaMidwaterArchDesignReport):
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

        # Elevation layout: Arch at top, seabed gravity base at bottom
        tank_len_m = self.params.tank_length_m
        tether_h_m = self.params.tether_height_above_seabed_m

        scale_x = (w - 140.0) / max(8.0, tank_len_m * 1.5)
        scale_y = (h - 100.0) / max(15.0, tether_h_m * 0.4 + 10.0)
        scale = min(scale_x, scale_y)

        draw_tank_len = tank_len_m * scale
        draw_tank_dia = max(14.0, (self.params.tank_outer_dia_mm / 1000.0) * scale)

        arch_cy = 75.0
        seabed_y = h - 45.0

        # 1. Seabed Clump Weight Gravity Base at bottom
        base_w = self.params.gravity_base_length_m * scale
        base_h = max(16.0, self.params.gravity_base_height_m * scale)
        base_rect = QRectF(cx - base_w / 2.0, seabed_y - base_h, base_w, base_h)
        painter.setPen(QPen(QColor("#475569"), 1.5))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(base_rect)

        # Mud skirt lines
        painter.setPen(QPen(QColor("#1e293b"), 2))
        painter.drawLine(int(cx - base_w / 2.0), int(seabed_y + 4), int(cx + base_w / 2.0), int(seabed_y + 4))

        # Seabed dashed datum line
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(10, int(seabed_y), w - 10, int(seabed_y))

        # 2. Dual Vertical Tether Cable Legs
        tether_spacing = draw_tank_len * 0.4
        painter.setPen(QPen(QColor("#ef4444"), 2))
        for sign_x in [-1, 1]:
            tx = cx + sign_x * (tether_spacing / 2.0)
            painter.drawLine(int(tx), int(arch_cy + draw_tank_dia / 2.0), int(tx), int(seabed_y - base_h))
            # Flex joint indicator
            painter.setBrush(QBrush(QColor("#f97316")))
            painter.drawEllipse(QPointF(tx, arch_cy + draw_tank_dia / 2.0 + 4), 3, 3)
            painter.drawEllipse(QPointF(tx, seabed_y - base_h - 4), 3, 3)

        # 3. Main Arch Buoyancy Cylinders (Yellow / Gold)
        tank_rect = QRectF(cx - draw_tank_len / 2.0, arch_cy - draw_tank_dia / 2.0, draw_tank_len, draw_tank_dia)
        painter.setPen(QPen(QColor("#ca8a04"), 2))
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.drawRoundedRect(tank_rect, draw_tank_dia / 2.0, draw_tank_dia / 2.0)

        # Hemispherical end caps
        painter.setBrush(QBrush(QColor("#facc15")))
        for sign_x in [-1, 1]:
            hx = cx + sign_x * (draw_tank_len / 2.0)
            painter.drawEllipse(QPointF(hx, arch_cy), draw_tank_dia / 2.0, draw_tank_dia / 2.0)

        # 4. Curved Riser Gutter Saddle (Orange)
        cradle_h = 20.0
        cradle_w = draw_tank_len * 0.8
        cradle_path = QPainterPath()
        c_left = cx - cradle_w / 2.0
        c_right = cx + cradle_w / 2.0
        c_top = arch_cy - draw_tank_dia / 2.0 - cradle_h
        cradle_path.moveTo(c_left, arch_cy - draw_tank_dia / 2.0)
        cradle_path.quadTo(cx, c_top, c_right, arch_cy - draw_tank_dia / 2.0)
        painter.setPen(QPen(QColor("#f97316"), 3))
        painter.drawPath(cradle_path)

        # 5. Flexible Riser Lines in Gutter (Green lines passing through)
        painter.setPen(QPen(QColor("#22c55e"), 2))
        riser_path = QPainterPath()
        riser_path.moveTo(c_left - 25.0, arch_cy - draw_tank_dia / 2.0 + 8.0)
        riser_path.quadTo(cx, c_top - 6.0, c_right + 25.0, arch_cy - draw_tank_dia / 2.0 + 8.0)
        painter.drawPath(riser_path)

        # Text & Dimension Overlays
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(14, 24, f"Mid-Water Arch (1082) | Net Buoyancy: {self.report.net_uplift_force_kn:.1f} kN")
        painter.drawText(14, 42, f"Cradle Radius: {self.params.cradle_radius_m:.1f} m (MBR Req: {self.params.riser_min_bend_radius_mbr_m:.1f} m)")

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
            f"Tether Tension: {self.report.tether_leg_tension_kn:.1f} kN | "
            f"Tether SF: {self.report.tether_safety_factor:.1f} (>=3.0) | "
            f"MBR Util: {self.report.mbr_utilization:.2f} | "
            f"Uplift SF: {self.report.uplift_stability_ratio:.2f} (>=1.50)"
        ))


class SubseaMidwaterArchDialog(QDialog):
    """Tekla Structures Dialog for Subsea Flexible Riser Mid-Water Arch (Component 1082)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, params: Optional[SubseaMidwaterArchParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or SubseaMidwaterArchParameters()
        self.setWindowTitle("Subsea Flexible Riser Mid-Water Arch (MWA) & Gravity Base (1082)")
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
        self.preview_widget = SubseaMidwaterArchPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Arch Buoyancy Tanks
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Tank Outer Dia (mm):"), 0, 0)
        self.spin_tank_dia = QDoubleSpinBox()
        self.spin_tank_dia.setRange(1000.0, 4000.0)
        self.spin_tank_dia.setValue(self.params.tank_outer_dia_mm)
        self.spin_tank_dia.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_tank_dia, 0, 1)

        l1.addWidget(QLabel("Tank Length (m):"), 0, 2)
        self.spin_tank_len = QDoubleSpinBox()
        self.spin_tank_len.setRange(4.0, 25.0)
        self.spin_tank_len.setValue(self.params.tank_length_m)
        self.spin_tank_len.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_tank_len, 0, 3)

        l1.addWidget(QLabel("Tank Spacing (m):"), 1, 0)
        self.spin_spacing = QDoubleSpinBox()
        self.spin_spacing.setRange(2.0, 12.0)
        self.spin_spacing.setValue(self.params.tank_spacing_m)
        self.spin_spacing.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_spacing, 1, 1)

        l1.addWidget(QLabel("Shell Wall Thk (mm):"), 1, 2)
        self.spin_shell_thk = QDoubleSpinBox()
        self.spin_shell_thk.setRange(12.0, 50.0)
        self.spin_shell_thk.setValue(self.params.tank_shell_thk_mm)
        self.spin_shell_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_shell_thk, 1, 3)

        self.tabs.addTab(tab1, "Arch Buoyancy Tanks")

        # Tab 2: Riser Cradle & MBR
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Cradle Bend Radius (m):"), 0, 0)
        self.spin_cradle_r = QDoubleSpinBox()
        self.spin_cradle_r.setRange(2.0, 15.0)
        self.spin_cradle_r.setValue(self.params.cradle_radius_m)
        self.spin_cradle_r.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_cradle_r, 0, 1)

        l2.addWidget(QLabel("Allowable MBR (m):"), 0, 2)
        self.spin_mbr = QDoubleSpinBox()
        self.spin_mbr.setRange(2.0, 12.0)
        self.spin_mbr.setValue(self.params.riser_min_bend_radius_mbr_m)
        self.spin_mbr.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_mbr, 0, 3)

        l2.addWidget(QLabel("Number of Risers:"), 1, 0)
        self.spin_num_risers = QSpinBox()
        self.spin_num_risers.setRange(1, 12)
        self.spin_num_risers.setValue(self.params.num_risers_supported)
        self.spin_num_risers.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_num_risers, 1, 1)

        l2.addWidget(QLabel("Riser Submerged Wt (kN/m):"), 1, 2)
        self.spin_riser_wt = QDoubleSpinBox()
        self.spin_riser_wt.setRange(0.2, 8.0)
        self.spin_riser_wt.setValue(self.params.riser_submerged_weight_kn_m)
        self.spin_riser_wt.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_riser_wt, 1, 3)

        self.tabs.addTab(tab2, "Riser Cradle & MBR")

        # Tab 3: Tethers & Seabed Foundation
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Tether Elevation (m):"), 0, 0)
        self.spin_tether_h = QDoubleSpinBox()
        self.spin_tether_h.setRange(10.0, 200.0)
        self.spin_tether_h.setValue(self.params.tether_height_above_seabed_m)
        self.spin_tether_h.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_tether_h, 0, 1)

        l3.addWidget(QLabel("Tether Diameter (mm):"), 0, 2)
        self.spin_tether_dia = QDoubleSpinBox()
        self.spin_tether_dia.setRange(50.0, 250.0)
        self.spin_tether_dia.setValue(self.params.tether_synthetic_dia_mm)
        self.spin_tether_dia.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_tether_dia, 0, 3)

        l3.addWidget(QLabel("Clump Weight Dry Mass (t):"), 1, 0)
        self.spin_clump = QDoubleSpinBox()
        self.spin_clump.setRange(30.0, 500.0)
        self.spin_clump.setValue(self.params.gravity_base_dry_mass_tonnes)
        self.spin_clump.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_clump, 1, 1)

        l3.addWidget(QLabel("Current Speed (m/s):"), 1, 2)
        self.spin_current = QDoubleSpinBox()
        self.spin_current.setRange(0.1, 3.5)
        self.spin_current.setValue(self.params.max_subsea_current_speed_m_s)
        self.spin_current.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_current, 1, 3)

        self.tabs.addTab(tab3, "Tethers & Clump Base")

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
        self.params.tank_outer_dia_mm = self.spin_tank_dia.value()
        self.params.tank_length_m = self.spin_tank_len.value()
        self.params.tank_spacing_m = self.spin_spacing.value()
        self.params.tank_shell_thk_mm = self.spin_shell_thk.value()
        self.params.cradle_radius_m = self.spin_cradle_r.value()
        self.params.riser_min_bend_radius_mbr_m = self.spin_mbr.value()
        self.params.num_risers_supported = self.spin_num_risers.value()
        self.params.riser_submerged_weight_kn_m = self.spin_riser_wt.value()
        self.params.tether_height_above_seabed_m = self.spin_tether_h.value()
        self.params.tether_synthetic_dia_mm = self.spin_tether_dia.value()
        self.params.gravity_base_dry_mass_tonnes = self.spin_clump.value()
        self.params.max_subsea_current_speed_m_s = self.spin_current.value()
        self._recalculate()

    def _recalculate(self):
        report = SubseaMidwaterArchEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.accept()
