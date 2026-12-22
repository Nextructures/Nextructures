"""
gui/dialogs/subsea_plet_plem_dialog.py

Interactive Tekla-Themed Dialog for Subsea Pipeline End Termination (PLET) & Manifold (PLEM)
(Tekla Structures Macro S72 / DNV-ST-F101 / ISO 13628-15 / API RP 2RD Parity).
Features live 2D CAD plan/elevation canvas, mudmat foundation base, perimeter penetration skirts,
horizontal/vertical collet tie-in hub porch, pigging loop, isolation valves, and lift rigging pad-eyes.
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

from core.subsea_plet_plem_engine import (
    SubseaPletPlemParameters, SubseaPletPlemDesignReport,
    SubseaPletPlemEngine, PletPlemType, HubOrientation
)


class SubseaPletPlemPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Subsea PLET / PLEM & Mudmat Foundation (Macro S72)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = SubseaPletPlemParameters()
        self.report: Optional[SubseaPletPlemDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: SubseaPletPlemParameters, report: SubseaPletPlemDesignReport):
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
        cy = h / 2.0

        L_m = self.params.structure_length_m
        W_m = self.params.structure_width_m

        scale_x = (w - 140.0) / max(4.0, L_m)
        scale_y = (h - 100.0) / max(3.0, W_m)
        scale = min(scale_x, scale_y)

        draw_l = L_m * scale
        draw_w = W_m * scale

        # 1. Mudmat foundation base rectangle
        rect_x = cx - draw_l / 2.0
        rect_y = cy - draw_w / 2.0
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 25)))
        painter.drawRect(QRectF(rect_x, rect_y, draw_l, draw_w))

        # Center mud vent division gap
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(rect_x), int(cy), int(rect_x + draw_l), int(cy))

        # 2. Main Longitudinal Header Line Pipe
        pipe_h = max(12.0, (self.params.pipe_outer_dia_mm / 1000.0) * scale)
        pipe_w = draw_l * 0.75
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(QBrush(QColor(234, 179, 8, 45)))
        pipe_rect = QRectF(rect_x + 30.0, cy - pipe_h / 2.0, pipe_w, pipe_h)
        painter.drawRoundedRect(pipe_rect, 3, 3)

        # 3. Tie-In Hub Porch & Alignment Cone at Aft End
        porch_w = 40.0
        porch_h = pipe_h * 1.8
        porch_x = rect_x + pipe_w + 10.0
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor(249, 115, 22, 100)))
        painter.drawRect(QRectF(porch_x, cy - porch_h / 2.0, porch_w, porch_h))

        # Guide Cone funnel
        cone_path = QPainterPath()
        cone_path.moveTo(porch_x + porch_w, cy - porch_h / 2.0)
        cone_path.lineTo(porch_x + porch_w + 35.0, cy - porch_h * 1.2)
        cone_path.lineTo(porch_x + porch_w + 35.0, cy + porch_h * 1.2)
        cone_path.lineTo(porch_x + porch_w, cy + porch_h / 2.0)
        cone_path.closeSubpath()
        painter.setBrush(QBrush(QColor(251, 146, 60, 60)))
        painter.drawPath(cone_path)

        # 4. Branch Loop / Valves if PLEM
        if self.params.structure_type == PletPlemType.PLEM_DUAL_HUB:
            for sign_y in [-1, 1]:
                branch_y = cy + sign_y * (draw_w * 0.28)
                # Branch pipe
                painter.setPen(QPen(QColor("#facc15"), 1.5))
                painter.drawLine(int(rect_x + 60.0), int(branch_y), int(rect_x + draw_l * 0.7), int(branch_y))
                # Valve Block
                v_rect = QRectF(rect_x + draw_l * 0.4 - 15.0, branch_y - 12.0, 30.0, 24.0)
                painter.setBrush(QBrush(QColor("#22c55e")))
                painter.drawRect(v_rect)

        # 5. Corner Lift Pad-Eyes (4x)
        pe_inset_x = 25.0
        pe_inset_y = 20.0
        painter.setPen(QPen(QColor("#a855f7"), 1.5))
        painter.setBrush(QBrush(QColor("#a855f7")))
        corners = [
            (rect_x + pe_inset_x, rect_y + pe_inset_y),
            (rect_x + draw_l - pe_inset_x, rect_y + pe_inset_y),
            (rect_x + draw_l - pe_inset_x, rect_y + draw_w - pe_inset_y),
            (rect_x + pe_inset_x, rect_y + draw_w - pe_inset_y)
        ]
        for px, py in corners:
            painter.drawEllipse(QPointF(px, py), 4, 4)

        # Status & Dimension Overlays
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9))
        type_str = "PLEM (Dual Hub)" if self.params.structure_type == PletPlemType.PLEM_DUAL_HUB else "PLET (Single Hub)"
        painter.drawText(14, 24, f"Subsea {type_str} | Footprint: {L_m:.1f} m x {W_m:.1f} m")
        painter.drawText(14, 42, f"Header: OD {int(self.params.pipe_outer_dia_mm)}mm | Skirt Depth: {int(self.params.skirt_depth_mm)}mm")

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
            f"Bearing: {self.report.bearing_utilization:.2f} | "
            f"Sliding: {self.report.sliding_utilization:.2f} | "
            f"Hoop Stress: {self.report.pipe_utilization:.2f} | "
            f"Pad-Eye: {self.report.pad_eye_utilization:.2f}"
        ))


class SubseaPletPlemDialog(QDialog):
    """Tekla Structures Dialog for Subsea PLET / PLEM & Mudmat Foundation (Macro S72)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, params: Optional[SubseaPletPlemParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or SubseaPletPlemParameters()
        self.setWindowTitle("Subsea Pipeline End Termination (PLET/PLEM) & Mudmat (S72)")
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
        self.preview_widget = SubseaPletPlemPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Architecture & Foundation
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Structure Configuration:"), 0, 0)
        self.combo_type = QComboBox()
        self.combo_type.addItems(["PLET_SINGLE_HUB", "PLEM_DUAL_HUB"])
        self.combo_type.setCurrentText(self.params.structure_type.value)
        self.combo_type.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_type, 0, 1)

        l1.addWidget(QLabel("Tie-In Hub Orientation:"), 0, 2)
        self.combo_orient = QComboBox()
        self.combo_orient.addItems(["HORIZONTAL", "VERTICAL"])
        self.combo_orient.setCurrentText(self.params.hub_orientation.value)
        self.combo_orient.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_orient, 0, 3)

        l1.addWidget(QLabel("Mudmat Length (m):"), 1, 0)
        self.spin_len = QDoubleSpinBox()
        self.spin_len.setRange(4.0, 25.0)
        self.spin_len.setValue(self.params.structure_length_m)
        self.spin_len.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_len, 1, 1)

        l1.addWidget(QLabel("Mudmat Width (m):"), 1, 2)
        self.spin_wid = QDoubleSpinBox()
        self.spin_wid.setRange(3.0, 15.0)
        self.spin_wid.setValue(self.params.structure_width_m)
        self.spin_wid.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_wid, 1, 3)

        l1.addWidget(QLabel("Skirt Depth (mm):"), 2, 0)
        self.spin_skirt = QDoubleSpinBox()
        self.spin_skirt.setRange(100.0, 1500.0)
        self.spin_skirt.setValue(self.params.skirt_depth_mm)
        self.spin_skirt.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_skirt, 2, 1)

        l1.addWidget(QLabel("Soil Bearing Cap. (kPa):"), 2, 2)
        self.spin_bearing = QDoubleSpinBox()
        self.spin_bearing.setRange(20.0, 300.0)
        self.spin_bearing.setValue(self.params.seabed_allowable_bearing_kpa)
        self.spin_bearing.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_bearing, 2, 3)

        self.tabs.addTab(tab1, "Architecture & Mudmat")

        # Tab 2: Piping & Operating Loads
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Pipe Outer Dia. (mm):"), 0, 0)
        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(100.0, 1000.0)
        self.spin_pipe_od.setValue(self.params.pipe_outer_dia_mm)
        self.spin_pipe_od.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_pipe_od, 0, 1)

        l2.addWidget(QLabel("Pipe Wall Thk. (mm):"), 0, 2)
        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(8.0, 60.0)
        self.spin_pipe_thk.setValue(self.params.pipe_wall_thk_mm)
        self.spin_pipe_thk.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_pipe_thk, 0, 3)

        l2.addWidget(QLabel("Internal Pressure (MPa):"), 1, 0)
        self.spin_press = QDoubleSpinBox()
        self.spin_press.setRange(5.0, 70.0)
        self.spin_press.setValue(self.params.design_internal_pressure_mpa)
        self.spin_press.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_press, 1, 1)

        l2.addWidget(QLabel("Pipeline Thermal Push (kN):"), 1, 2)
        self.spin_push = QDoubleSpinBox()
        self.spin_push.setRange(50.0, 2000.0)
        self.spin_push.setValue(self.params.pipeline_thermal_expansion_kn)
        self.spin_push.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_push, 1, 3)

        self.tabs.addTab(tab2, "Piping & Operating Loads")

        # Tab 3: Weights & Rigging
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Dry Fabrication Mass (t):"), 0, 0)
        self.spin_mass = QDoubleSpinBox()
        self.spin_mass.setRange(10.0, 250.0)
        self.spin_mass.setValue(self.params.dry_mass_tonnes)
        self.spin_mass.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_mass, 0, 1)

        l3.addWidget(QLabel("Lift Sling Angle (deg):"), 0, 2)
        self.spin_sling = QDoubleSpinBox()
        self.spin_sling.setRange(30.0, 85.0)
        self.spin_sling.setValue(self.params.lift_sling_angle_deg)
        self.spin_sling.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_sling, 0, 3)

        self.tabs.addTab(tab3, "Weights & Lift Rigging")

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
        self.params.structure_type = PletPlemType(self.combo_type.currentText())
        self.params.hub_orientation = HubOrientation(self.combo_orient.currentText())
        self.params.structure_length_m = self.spin_len.value()
        self.params.structure_width_m = self.spin_wid.value()
        self.params.skirt_depth_mm = self.spin_skirt.value()
        self.params.seabed_allowable_bearing_kpa = self.spin_bearing.value()
        self.params.pipe_outer_dia_mm = self.spin_pipe_od.value()
        self.params.pipe_wall_thk_mm = self.spin_pipe_thk.value()
        self.params.design_internal_pressure_mpa = self.spin_press.value()
        self.params.pipeline_thermal_expansion_kn = self.spin_push.value()
        self.params.dry_mass_tonnes = self.spin_mass.value()
        self.params.lift_sling_angle_deg = self.spin_sling.value()
        self._recalculate()

    def _recalculate(self):
        report = SubseaPletPlemEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.accept()
