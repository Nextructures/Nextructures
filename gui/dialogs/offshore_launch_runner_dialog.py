"""
gui/dialogs/offshore_launch_runner_dialog.py

Tekla Structures Style Interactive CAD Dialog for Offshore Jacket Launch Runners
& Barge Rocker Skidways (Macro S68).
Compliant with DNV-ST-N001 / API RP 2A-WSD / ISO 19902.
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

from core.offshore_launch_runner_engine import (
    OffshoreLaunchRunnerParameters, OffshoreLaunchRunnerDesignReport,
    OffshoreLaunchRunnerEngine, RunnerSectionType, ShoeCushionMaterial
)


class OffshoreLaunchRunnerPreviewWidget(QWidget):
    """Interactive 2D CAD cross-section & elevation preview for Launch Runner (S68)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(480, 280)
        self.setStyleSheet("background-color: #0d1117; border-radius: 4px;")
        self.params = OffshoreLaunchRunnerParameters()
        self.report = OffshoreLaunchRunnerEngine.calculate_design(self.params)

    def update_data(self, params: OffshoreLaunchRunnerParameters, report: OffshoreLaunchRunnerDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.42

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 4500.0, h / 3800.0)

        leg_r = (self.params.jacket_leg_outer_dia_mm / 2.0) * scale
        wrap_t = max(3.0, self.params.wrapper_plate_thk_mm * scale)
        run_w = (self.params.runner_width_mm) * scale
        run_d = (self.params.runner_depth_mm) * scale
        cush_t = max(4.0, self.params.cushion_thk_mm * scale)

        # 1. Main Tubular Jacket Leg (Circle)
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.setBrush(QBrush(QColor(71, 85, 105, 70)))
        painter.drawEllipse(QPointF(cx, cy), leg_r, leg_r)

        # 2. Leg Wrapper Doubler Plate (Bottom Half-Arc)
        painter.setPen(QPen(QColor("#c084fc"), 3))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(
            int(cx - (leg_r + wrap_t)),
            int(cy - (leg_r + wrap_t)),
            int(2.0 * (leg_r + wrap_t)),
            int(2.0 * (leg_r + wrap_t)),
            180 * 16,
            180 * 16
        )

        # 3. Runner Box Girder Web Plates & Flange
        runner_top_y = cy + leg_r * 0.85
        runner_bot_y = runner_top_y + run_d
        web_gap = run_w * 0.65

        # Twin Web Plates
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        for sign in [-1, 1]:
            wx = cx + sign * (web_gap / 2.0)
            painter.drawLine(int(wx), int(runner_top_y), int(wx), int(runner_bot_y))

        # Internal Diaphragm stiffeners line
        painter.setPen(QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(cx - web_gap / 2.0), int(runner_top_y + run_d / 2.0), int(cx + web_gap / 2.0), int(runner_top_y + run_d / 2.0))

        # Bottom Flange Plate
        flg_rect = QRectF(cx - run_w / 2.0, runner_bot_y, run_w, 6.0)
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 120)))
        painter.drawRect(flg_rect)

        # 4. Hardwood / PTFE Shoe Cushion
        cush_col = QColor("#78350f") if self.params.cushion_material == ShoeCushionMaterial.AZOBE_HARDWOOD_TIMBER else QColor("#d97706")
        cush_rect = QRectF(cx - (run_w - 15.0) / 2.0, runner_bot_y + 6.0, run_w - 15.0, cush_t)
        painter.setPen(QPen(cush_col.lighter(130), 2))
        painter.setBrush(QBrush(cush_col))
        painter.drawRect(cush_rect)

        # 5. Barge Rocker Beam (Tilting Skidway)
        rocker_top_y = runner_bot_y + 6.0 + cush_t + 2.0
        rocker_w = run_w * 1.3
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor(249, 115, 22, 50)))
        painter.drawRect(QRectF(cx - rocker_w / 2.0, rocker_top_y, rocker_w, 14.0))

        # Rocker Pivot Pin Triangle
        pin_path = QPainterPath()
        pin_path.moveTo(cx, rocker_top_y + 14.0)
        pin_path.lineTo(cx - 20.0, rocker_top_y + 40.0)
        pin_path.lineTo(cx + 20.0, rocker_top_y + 40.0)
        pin_path.closeSubpath()
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor(239, 68, 68, 120)))
        painter.drawPath(pin_path)

        # Upward Thrust / Reaction Arrow
        painter.setPen(QPen(QColor("#22c55e"), 2))
        painter.drawLine(int(cx), int(rocker_top_y + 55.0), int(cx), int(rocker_top_y + 42.0))

        # Text Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8")))
        painter.drawText(15, 22, "Tekla Macro S68: Jacket Launch Leg Runner & Barge Rocker")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(15, 40, f"Launch Mass: {self.params.jacket_launch_mass_tonnes:.0f}t | Leg OD: \u00d8{int(self.params.jacket_leg_outer_dia_mm)}mm | Wrapper: {self.params.wrapper_plate_thk_mm:.0f}mm")
        painter.drawText(15, 56, f"Runner: {self.params.runner_width_mm:.0f}x{self.params.runner_depth_mm:.0f}mm | Cushion: {self.params.cushion_material.name}")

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
        painter.drawText(w - 170, 50, f"Rocker React: {self.report.tilt_off_rocker_reaction_kn:.0f} kN")
        painter.drawText(w - 170, 62, f"Shoe Bearing: {self.report.cushion_bearing_utilization:.2f}")


class OffshoreLaunchRunnerDialog(QDialog):
    """Tekla Structures Dialog for Offshore Jacket Launch Runners & Barge Rocker Skidways (Macro S68)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, params: Optional[OffshoreLaunchRunnerParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or OffshoreLaunchRunnerParameters()
        self.setWindowTitle("Offshore Jacket Launch Runners & Barge Rocker Skidways (S68)")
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
        self.preview_widget = OffshoreLaunchRunnerPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Jacket Leg & Runner Geometry
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Jacket Leg Outer Dia (mm):"), 0, 0)
        self.spin_leg_dia = QDoubleSpinBox()
        self.spin_leg_dia.setRange(1200.0, 4500.0)
        self.spin_leg_dia.setValue(self.params.jacket_leg_outer_dia_mm)
        self.spin_leg_dia.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_leg_dia, 0, 1)

        l1.addWidget(QLabel("Leg Wall Thk (mm):"), 0, 2)
        self.spin_leg_thk = QDoubleSpinBox()
        self.spin_leg_thk.setRange(20.0, 120.0)
        self.spin_leg_thk.setValue(self.params.jacket_leg_wall_thk_mm)
        self.spin_leg_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_leg_thk, 0, 3)

        l1.addWidget(QLabel("Wrapper Plate Thk (mm):"), 1, 0)
        self.spin_wrap_thk = QDoubleSpinBox()
        self.spin_wrap_thk.setRange(15.0, 80.0)
        self.spin_wrap_thk.setValue(self.params.wrapper_plate_thk_mm)
        self.spin_wrap_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_wrap_thk, 1, 1)

        l1.addWidget(QLabel("Runner Width (mm):"), 1, 2)
        self.spin_run_w = QDoubleSpinBox()
        self.spin_run_w.setRange(600.0, 2500.0)
        self.spin_run_w.setValue(self.params.runner_width_mm)
        self.spin_run_w.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_run_w, 1, 3)

        l1.addWidget(QLabel("Runner Depth (mm):"), 2, 0)
        self.spin_run_d = QDoubleSpinBox()
        self.spin_run_d.setRange(400.0, 2000.0)
        self.spin_run_d.setValue(self.params.runner_depth_mm)
        self.spin_run_d.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_run_d, 2, 1)

        l1.addWidget(QLabel("Web Plate Thk (mm):"), 2, 2)
        self.spin_web_thk = QDoubleSpinBox()
        self.spin_web_thk.setRange(15.0, 60.0)
        self.spin_web_thk.setValue(self.params.runner_web_thk_mm)
        self.spin_web_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_web_thk, 2, 3)

        self.tabs.addTab(tab1, "Jacket Leg & Runner Section")

        # Tab 2: Rocker Shoe & Tilt-Off
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Shoe Cushion Material:"), 0, 0)
        self.combo_cushion = QComboBox()
        self.combo_cushion.addItems(["AZOBE_HARDWOOD_TIMBER", "PTFE_BRONZE_COMPOSITE"])
        self.combo_cushion.setCurrentText(self.params.cushion_material.value)
        self.combo_cushion.currentTextChanged.connect(self._on_param_change)
        l2.addWidget(self.combo_cushion, 0, 1)

        l2.addWidget(QLabel("Cushion Thk (mm):"), 0, 2)
        self.spin_cush_t = QDoubleSpinBox()
        self.spin_cush_t.setRange(25.0, 250.0)
        self.spin_cush_t.setValue(self.params.cushion_thk_mm)
        self.spin_cush_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_cush_t, 0, 3)

        l2.addWidget(QLabel("Barge Tilt Angle (deg):"), 1, 0)
        self.spin_tilt = QDoubleSpinBox()
        self.spin_tilt.setRange(4.0, 18.0)
        self.spin_tilt.setValue(self.params.barge_tilt_angle_deg)
        self.spin_tilt.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_tilt, 1, 1)

        l2.addWidget(QLabel("Rocker Beam Length (m):"), 1, 2)
        self.spin_rocker_len = QDoubleSpinBox()
        self.spin_rocker_len.setRange(6.0, 25.0)
        self.spin_rocker_len.setValue(self.params.rocker_beam_length_m)
        self.spin_rocker_len.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_rocker_len, 1, 3)

        self.tabs.addTab(tab2, "Rocker Shoe & Tilt-Off")

        # Tab 3: Loads & Installation
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Jacket Launch Mass (t):"), 0, 0)
        self.spin_mass = QDoubleSpinBox()
        self.spin_mass.setRange(1000.0, 50000.0)
        self.spin_mass.setValue(self.params.jacket_launch_mass_tonnes)
        self.spin_mass.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_mass, 0, 1)

        l3.addWidget(QLabel("Tilt-Off DAF Factor:"), 0, 2)
        self.spin_daf = QDoubleSpinBox()
        self.spin_daf.setRange(1.0, 1.6)
        self.spin_daf.setValue(self.params.launch_daf)
        self.spin_daf.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_daf, 0, 3)

        l3.addWidget(QLabel("Segment Length (m):"), 1, 0)
        self.spin_seg_len = QDoubleSpinBox()
        self.spin_seg_len.setRange(6.0, 60.0)
        self.spin_seg_len.setValue(self.params.runner_segment_length_m)
        self.spin_seg_len.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_seg_len, 1, 1)

        l3.addWidget(QLabel("Diaphragm Pitch (m):"), 1, 2)
        self.spin_diaph = QDoubleSpinBox()
        self.spin_diaph.setRange(0.5, 4.0)
        self.spin_diaph.setValue(self.params.diaphragm_spacing_m)
        self.spin_diaph.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_diaph, 1, 3)

        self.tabs.addTab(tab3, "Launch Loads & Pitch")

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
        self.params.jacket_leg_outer_dia_mm = self.spin_leg_dia.value()
        self.params.jacket_leg_wall_thk_mm = self.spin_leg_thk.value()
        self.params.wrapper_plate_thk_mm = self.spin_wrap_thk.value()
        self.params.runner_width_mm = self.spin_run_w.value()
        self.params.runner_depth_mm = self.spin_run_d.value()
        self.params.runner_web_thk_mm = self.spin_web_thk.value()
        self.params.cushion_material = ShoeCushionMaterial(self.combo_cushion.currentText())
        self.params.cushion_thk_mm = self.spin_cush_t.value()
        self.params.barge_tilt_angle_deg = self.spin_tilt.value()
        self.params.rocker_beam_length_m = self.spin_rocker_len.value()
        self.params.jacket_launch_mass_tonnes = self.spin_mass.value()
        self.params.launch_daf = self.spin_daf.value()
        self.params.runner_segment_length_m = self.spin_seg_len.value()
        self.params.diaphragm_spacing_m = self.spin_diaph.value()
        self._recalculate()

    def _recalculate(self):
        report = OffshoreLaunchRunnerEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.accept()
