"""
gui/dialogs/tlp_tendon_porch_dialog.py

Tekla Structures Style Interactive CAD Dialog for Tension Leg Platform (TLP)
Tendon Porch & Top Tie-Off Connector (Component 1075).
Compliant with API RP 2T / DNVGL-RP-0043 / ABS TLP Rules.
"""

from __future__ import annotations
import math
from typing import Optional, Dict, Any

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath
)
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QDoubleSpinBox, QSpinBox, QComboBox,
    QTabWidget, QGroupBox
)

from core.tlp_tendon_porch_engine import (
    TlpTendonPorchParameters, TlpTendonPorchDesignReport,
    TlpTendonPorchEngine, TendonConnectorType, FlexJointType
)


class TlpTendonPorchPreviewWidget(QWidget):
    """Interactive 2D CAD elevation preview for TLP Tendon Porch (1075)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(480, 280)
        self.setStyleSheet("background-color: #0d1117; border-radius: 4px;")
        self.params = TlpTendonPorchParameters()
        self.report = TlpTendonPorchEngine.calculate_design(self.params)

    def update_data(self, params: TlpTendonPorchParameters, report: TlpTendonPorchDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.30
        cy = h * 0.50

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 6.0, h / 4.5)

        # 1. TLP Column Outer Hull Shell Vertical Arc / Line
        col_x = cx - 1.2 * scale
        painter.setPen(QPen(QColor("#64748b"), 4))
        painter.drawLine(int(col_x), 15, int(col_x), h - 15)

        # Cylindrical Wrapper Doubler Plate
        wrap_t = max(5.0, (self.params.column_wrapper_thk_mm / 1000.0) * scale)
        wrap_h = 3.2 * scale
        painter.setPen(QPen(QColor("#c084fc"), 2))
        painter.setBrush(QBrush(QColor(192, 132, 252, 60)))
        painter.drawRect(QRectF(col_x - wrap_t, cy - wrap_h / 2.0, wrap_t, wrap_h))

        # 2. Cantilever Porch Box Structure
        cant_l = self.params.porch_cantilever_m * scale
        shelf_top_y = cy - 1.2 * scale
        shelf_bot_y = cy + 1.2 * scale
        shelf_t = max(4.0, (self.params.porch_shelf_thk_mm / 1000.0) * scale)

        # Top Landing Shelf
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 100)))
        painter.drawRect(QRectF(col_x, shelf_top_y - shelf_t, cant_l, shelf_t))

        # Bottom Horizontal Shelf
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 80)))
        painter.drawRect(QRectF(col_x, shelf_bot_y, cant_l, 4.0))

        # Vertical Radial Shear Gusset Webs
        painter.setPen(QPen(QColor("#64748b"), 2))
        for i in range(self.params.num_radial_gusset_webs):
            frac = (i + 1) / (self.params.num_radial_gusset_webs + 1)
            gx = col_x + frac * (cant_l - 0.4 * scale)
            painter.drawLine(int(gx), int(shelf_top_y), int(gx), int(shelf_bot_y))

        # 3. Tendon Centerline & Spherical Flex Joint Housing
        tendon_cx = col_x + cant_l * 0.70
        flex_w = (self.params.flex_bearing_seat_dia_mm / 1000.0) * scale
        flex_h = 0.85 * scale

        # Spherical Flex Joint Housing
        painter.setPen(QPen(QColor("#06b6d4"), 2))
        painter.setBrush(QBrush(QColor(6, 182, 212, 110)))
        painter.drawRoundedRect(QRectF(tendon_cx - flex_w / 2.0, shelf_top_y - flex_h, flex_w, flex_h), 6, 6)

        # 4. Lockdown Collet Collar
        collet_w = flex_w * 0.85
        collet_h = 0.40 * scale
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(QBrush(QColor(234, 179, 8, 140)))
        painter.drawRect(QRectF(tendon_cx - collet_w / 2.0, shelf_top_y - flex_h - collet_h, collet_w, collet_h))

        # 5. Tendon Installation Entry Guide Horn
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor(249, 115, 22, 120)))
        horn_path = QPainterPath()
        horn_path.moveTo(col_x + cant_l, shelf_top_y - shelf_t)
        horn_path.lineTo(col_x + cant_l + 0.35 * scale, shelf_top_y - 0.8 * scale)
        horn_path.lineTo(col_x + cant_l, shelf_top_y - 0.8 * scale)
        horn_path.closeSubpath()
        painter.drawPath(horn_path)

        # 6. Tubular Steel Tether Tendon Pipe (Descending vertically into deep sea)
        tendon_d = (self.params.tendon_pipe_outer_dia_mm / 1000.0) * scale
        tendon_rect = QRectF(tendon_cx - tendon_d / 2.0, shelf_top_y, tendon_d, h - shelf_top_y - 15)
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11, 120)))
        painter.drawRect(tendon_rect)

        # Upward Tension Arrow
        painter.setPen(QPen(QColor("#22c55e"), 3))
        painter.drawLine(int(tendon_cx), int(shelf_top_y - flex_h - collet_h - 10), int(tendon_cx), int(shelf_top_y - flex_h - collet_h - 45))

        # Text Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8")))
        painter.drawText(15, 22, "Tekla Component 1075: TLP Tendon Porch & Top Tie-Off Connector")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(15, 40, f"Tendon: \u00d8{int(self.params.tendon_pipe_outer_dia_mm)}x{self.params.tendon_pipe_wall_thk_mm:.1f}mm | Max Tension: {self.params.extreme_maximum_tension_kn:.0f} kN | Depth: {self.params.water_depth_m:.0f}m")
        painter.drawText(15, 56, f"Cantilever: {self.params.porch_cantilever_m:.1f}m | Shelf: {self.params.porch_shelf_thk_mm:.0f}mm | Gussets: {self.params.num_radial_gusset_webs}x{self.params.radial_gusset_thk_mm:.0f}mm | {self.params.steel_grade}")

        # Status Badge
        badge_col = QColor("#22c55e") if self.report.adequacy == "ADEQUATE" else QColor("#ef4444")
        painter.setPen(QPen(badge_col, 2))
        painter.setBrush(QBrush(QColor(badge_col.red(), badge_col.green(), badge_col.blue(), 40)))
        painter.drawRoundedRect(QRectF(w - 180, 12, 165, 55), 4, 4)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(badge_col))
        painter.drawText(w - 170, 32, f"STATUS: {self.report.adequacy}")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#f8fafc")))
        painter.drawText(w - 170, 50, f"Shelf Bending: {self.report.shelf_bending_utilization:.2f}")
        painter.drawText(w - 170, 62, f"Flex Rot Util: {self.report.flex_joint_strain_utilization:.2f}")


class TlpTendonPorchDialog(QDialog):
    """Tekla Structures Dialog for TLP Tendon Porch & Top Tie-Off Connector (Component 1075)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, params: Optional[TlpTendonPorchParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or TlpTendonPorchParameters()
        self.setWindowTitle("TLP Tendon Porch & Top Tie-Off Connector (1075)")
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
        self.preview_widget = TlpTendonPorchPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Tendon Pipe & Tension
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Connector Type:"), 0, 0)
        self.combo_conn = QComboBox()
        self.combo_conn.addItems(["SPLIT_COLLET_LOCKDOWN", "THREADED_NUT_LOCKDOWN"])
        self.combo_conn.setCurrentText(self.params.connector_type.value)
        self.combo_conn.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_conn, 0, 1)

        l1.addWidget(QLabel("Flex Joint Type:"), 0, 2)
        self.combo_flex = QComboBox()
        self.combo_flex.addItems(["SPHERICAL_ELASTOMERIC_FLEX", "MECHANICAL_GIMBAL_UNIVERSAL"])
        self.combo_flex.setCurrentText(self.params.flex_joint_type.value)
        self.combo_flex.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_flex, 0, 3)

        l1.addWidget(QLabel("Tendon Pipe OD (mm):"), 1, 0)
        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(400.0, 1500.0)
        self.spin_pipe_od.setValue(self.params.tendon_pipe_outer_dia_mm)
        self.spin_pipe_od.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_pipe_od, 1, 1)

        l1.addWidget(QLabel("Tendon Pipe Wall (mm):"), 1, 2)
        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(20.0, 75.0)
        self.spin_pipe_thk.setValue(self.params.tendon_pipe_wall_thk_mm)
        self.spin_pipe_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_pipe_thk, 1, 3)

        l1.addWidget(QLabel("Max Storm Tension (kN):"), 2, 0)
        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(5000.0, 50000.0)
        self.spin_tension.setValue(self.params.extreme_maximum_tension_kn)
        self.spin_tension.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_tension, 2, 1)

        l1.addWidget(QLabel("Dynamic Pitch/Roll (deg):"), 2, 2)
        self.spin_rot = QDoubleSpinBox()
        self.spin_rot.setRange(0.5, 6.0)
        self.spin_rot.setValue(self.params.flex_joint_rotation_angle_deg)
        self.spin_rot.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_rot, 2, 3)

        self.tabs.addTab(tab1, "Tendon Pipe & Tension")

        # Tab 2: Porch Structural Sizing
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Porch Cantilever (m):"), 0, 0)
        self.spin_cant = QDoubleSpinBox()
        self.spin_cant.setRange(1.5, 5.0)
        self.spin_cant.setValue(self.params.porch_cantilever_m)
        self.spin_cant.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_cant, 0, 1)

        l2.addWidget(QLabel("Shelf Width (m):"), 0, 2)
        self.spin_shelf_w = QDoubleSpinBox()
        self.spin_shelf_w.setRange(1.5, 5.0)
        self.spin_shelf_w.setValue(self.params.porch_shelf_width_m)
        self.spin_shelf_w.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_shelf_w, 0, 3)

        l2.addWidget(QLabel("Shelf Thickness (mm):"), 1, 0)
        self.spin_shelf_t = QDoubleSpinBox()
        self.spin_shelf_t.setRange(40.0, 160.0)
        self.spin_shelf_t.setValue(self.params.porch_shelf_thk_mm)
        self.spin_shelf_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_shelf_t, 1, 1)

        l2.addWidget(QLabel("Radial Gussets Count:"), 1, 2)
        self.spin_n_gus = QSpinBox()
        self.spin_n_gus.setRange(2, 8)
        self.spin_n_gus.setValue(self.params.num_radial_gusset_webs)
        self.spin_n_gus.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_n_gus, 1, 3)

        l2.addWidget(QLabel("Gusset Thickness (mm):"), 2, 0)
        self.spin_gus_t = QDoubleSpinBox()
        self.spin_gus_t.setRange(25.0, 90.0)
        self.spin_gus_t.setValue(self.params.radial_gusset_thk_mm)
        self.spin_gus_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_gus_t, 2, 1)

        l2.addWidget(QLabel("Bearing Seat Dia (mm):"), 2, 2)
        self.spin_seat_d = QDoubleSpinBox()
        self.spin_seat_d.setRange(800.0, 2200.0)
        self.spin_seat_d.setValue(self.params.flex_bearing_seat_dia_mm)
        self.spin_seat_d.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_seat_d, 2, 3)

        self.tabs.addTab(tab2, "Porch Structural Sizing")

        # Tab 3: Hull Column Interface
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Column Shell Dia (m):"), 0, 0)
        self.spin_col_d = QDoubleSpinBox()
        self.spin_col_d.setRange(10.0, 30.0)
        self.spin_col_d.setValue(self.params.column_shell_dia_m)
        self.spin_col_d.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_col_d, 0, 1)

        l3.addWidget(QLabel("Column Shell Thk (mm):"), 0, 2)
        self.spin_col_t = QDoubleSpinBox()
        self.spin_col_t.setRange(20.0, 75.0)
        self.spin_col_t.setValue(self.params.column_shell_thk_mm)
        self.spin_col_t.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_col_t, 0, 3)

        l3.addWidget(QLabel("Wrapper Doubler Thk (mm):"), 1, 0)
        self.spin_wrap_t = QDoubleSpinBox()
        self.spin_wrap_t.setRange(20.0, 80.0)
        self.spin_wrap_t.setValue(self.params.column_wrapper_thk_mm)
        self.spin_wrap_t.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_wrap_t, 1, 1)

        l3.addWidget(QLabel("Steel Yield (MPa):"), 1, 2)
        self.spin_fy = QDoubleSpinBox()
        self.spin_fy.setRange(355.0, 690.0)
        self.spin_fy.setValue(self.params.yield_strength_mpa)
        self.spin_fy.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_fy, 1, 3)

        self.tabs.addTab(tab3, "Hull Column Interface")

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
        self.params.connector_type = TendonConnectorType(self.combo_conn.currentText())
        self.params.flex_joint_type = FlexJointType(self.combo_flex.currentText())
        self.params.tendon_pipe_outer_dia_mm = self.spin_pipe_od.value()
        self.params.tendon_pipe_wall_thk_mm = self.spin_pipe_thk.value()
        self.params.extreme_maximum_tension_kn = self.spin_tension.value()
        self.params.flex_joint_rotation_angle_deg = self.spin_rot.value()
        self.params.porch_cantilever_m = self.spin_cant.value()
        self.params.porch_shelf_width_m = self.spin_shelf_w.value()
        self.params.porch_shelf_thk_mm = self.spin_shelf_t.value()
        self.params.num_radial_gusset_webs = self.spin_n_gus.value()
        self.params.radial_gusset_thk_mm = self.spin_gus_t.value()
        self.params.flex_bearing_seat_dia_mm = self.spin_seat_d.value()
        self.params.column_shell_dia_m = self.spin_col_d.value()
        self.params.column_shell_thk_mm = self.spin_col_t.value()
        self.params.column_wrapper_thk_mm = self.spin_wrap_t.value()
        self.params.yield_strength_mpa = self.spin_fy.value()
        self._recalculate()

    def _recalculate(self):
        report = TlpTendonPorchEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.accept()
