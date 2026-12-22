"""
gui/dialogs/jlay_pipelay_tower_dialog.py

Interactive Tekla-Themed Dialog for Deepwater J-Lay Tower Angle & Dynamic Tensioner Girders
(Tekla Structures Macro S84 / DNVGL-ST-E273 / DNV-ST-F101 / ABS Pipelay Parity).
Features live 2D CAD elevation canvas, inclined lattice tower frame at variable lay angle,
hydraulic luffing actuators, base pivot trunnions, base Hang-Off Table (HOT), and traveling tensioners.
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

from core.jlay_pipelay_tower_engine import (
    JLayPipelayTowerParameters, JLayPipelayTowerDesignReport,
    JLayPipelayTowerEngine, JLayTowerType
)


class JLayPipelayTowerPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Deepwater J-Lay Tower & Firing Line (Macro S84)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = JLayPipelayTowerParameters()
        self.report: Optional[JLayPipelayTowerDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: JLayPipelayTowerParameters, report: JLayPipelayTowerDesignReport):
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

        base_x = 180.0
        deck_y = h - 50.0

        theta_deg = self.params.tower_tilt_angle_deg
        theta_rad = math.radians(theta_deg)
        H_tw = self.params.tower_height_m
        D_tw = self.params.tower_depth_m

        # Scale based on tower height
        max_extent_x = H_tw * math.cos(theta_rad) + 20.0
        max_extent_y = H_tw * math.sin(theta_rad) + 10.0
        scale_x = (w - base_x - 50.0) / max(20.0, max_extent_x)
        scale_y = (deck_y - 60.0) / max(30.0, max_extent_y)
        scale = min(scale_x, scale_y)

        # 1. Pipelay Vessel Deck
        painter.setPen(QPen(QColor("#475569"), 3))
        painter.drawLine(20, int(deck_y), int(w - 20), int(deck_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(30, int(deck_y + 18), "VESSEL PIPELAY WORKING DECK")

        # 2. Base Pivot Trunnions (heavy forged bearing)
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.drawEllipse(QPointF(base_x, deck_y), 7, 7)
        painter.setPen(QColor("#10b981"))
        painter.drawText(int(base_x - 35), int(deck_y + 18), "PIVOT PIN")

        # 3. Inclined Tower Chords
        tw_len = H_tw * scale
        dx_fwd = tw_len * math.cos(theta_rad)
        dy_up = tw_len * math.sin(theta_rad)
        tip_x = base_x + dx_fwd
        tip_y = deck_y - dy_up

        # Depth normal offset for back leg
        norm_dx = -D_tw * math.sin(theta_rad) * scale * 0.7
        norm_dy = -D_tw * math.cos(theta_rad) * scale * 0.7
        back_base_x = base_x + norm_dx
        back_base_y = deck_y + norm_dy
        back_tip_x = tip_x + norm_dx
        back_tip_y = tip_y + norm_dy

        # Tower Legs
        painter.setPen(QPen(QColor("#0284c7"), 3))
        painter.drawLine(int(base_x), int(deck_y), int(tip_x), int(tip_y)) # Front leg
        painter.drawLine(int(back_base_x), int(back_base_y), int(back_tip_x), int(back_tip_y)) # Back leg

        # Lattice Web Bracing Tiers
        n_tiers = 8
        painter.setPen(QPen(QColor("#38bdf8"), 1))
        for t in range(n_tiers + 1):
            frac = t / float(n_tiers)
            p1x = base_x + frac * dx_fwd
            p1y = deck_y - frac * dy_up
            p2x = back_base_x + frac * dx_fwd
            p2y = back_base_y - frac * dy_up
            painter.drawLine(int(p1x), int(p1y), int(p2x), int(p2y))
            if t < n_tiers:
                frac_next = (t + 1) / float(n_tiers)
                p3x = back_base_x + frac_next * dx_fwd
                p3y = back_base_y - frac_next * dy_up
                painter.drawLine(int(p1x), int(p1y), int(p3x), int(p3y))

        # 4. Central Firing Line (Pipe Stalk)
        stalk_len = min(H_tw * 0.85, self.params.pipe_stalk_length_m) * scale
        stalk_dx = stalk_len * math.cos(theta_rad)
        stalk_dy = stalk_len * math.sin(theta_rad)
        painter.setPen(QPen(QColor("#22c55e"), 3))
        # Center of tower
        c_base_x = (base_x + back_base_x) / 2.0
        c_base_y = (deck_y + back_base_y) / 2.0
        painter.drawLine(int(c_base_x), int(c_base_y), int(c_base_x + stalk_dx), int(c_base_y - stalk_dy))

        # 5. Base Hang-Off Table (HOT) Platform
        hot_w = 24.0
        hot_h = 8.0
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(QBrush(QColor(234, 179, 8, 80)))
        painter.drawRect(QRectF(c_base_x - hot_w / 2.0, c_base_y - hot_h / 2.0, hot_w, hot_h))

        # 6. Dynamic Traveling Tensioner Module
        tens_frac = 0.45
        tx = c_base_x + tens_frac * dx_fwd
        ty = c_base_y - tens_frac * dy_up
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor(249, 115, 22, 100)))
        painter.drawRect(QRectF(tx - 10, ty - 14, 20, 28))

        # 7. Hydraulic Luffing Tilting Cylinders (deck to tower backstay)
        cyl_att_frac = min(0.35, (self.params.luffing_moment_arm_m / H_tw))
        cyl_tw_x = back_base_x + cyl_att_frac * dx_fwd
        cyl_tw_y = back_base_y - cyl_att_frac * dy_up
        cyl_deck_x = base_x - 85.0
        painter.setPen(QPen(QColor("#ef4444"), 3))
        painter.drawLine(int(cyl_deck_x), int(deck_y), int(cyl_tw_x), int(cyl_tw_y))
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.drawEllipse(QPointF(cyl_deck_x, deck_y), 4, 4)
        painter.drawEllipse(QPointF(cyl_tw_x, cyl_tw_y), 4, 4)

        # Dimension / Angle Arc
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 25, f"J-LAY TOWER 1085 | HEIGHT: {H_tw:.1f} m | OPERATING ANGLE: {theta_deg:.1f} deg")
        painter.drawText(20, 42, f"TOP TENSION: {self.params.max_dynamic_top_tension_kn:.0f} kN ({self.params.max_dynamic_top_tension_kn/9.81:.0f} t) | HOT CAP: {self.params.hang_off_table_capacity_kn:.0f} kN")
        painter.drawText(20, 59, f"TRUNNION SHEAR UTIL: {self.report.trunnion_utilization:.2f} | TOWER LEG COMBINED UTIL: {self.report.leg_combined_interaction_ratio:.2f}")

        # Status badge
        is_ok = self.report.adequacy == "ADEQUATE"
        badge_color = QColor("#10b981") if is_ok else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 170, 15, 150, 28), 4, 4)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_text = "DNVGL-ST-E273: OK" if is_ok else "REINFORCE REQUIRED"
        painter.drawText(QRectF(w - 170, 15, 150, 28), Qt.AlignmentFlag.AlignCenter, status_text)


class JLayPipelayTowerDialog(QDialog):
    """
    Deepwater J-Lay Tower Angle & Dynamic Tensioner Girders Dialog (Macro S84).
    Accessible via Alt+Shift+Y or Steel tab menu / catalog.
    """
    component_modified = Signal(dict)
    tower_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[JLayPipelayTowerParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Deepwater J-Lay Tower Angle & Dynamic Tensioner Girders (Component 1085)")
        self.resize(980, 680)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e222b;
                color: #e2e8f0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e222b;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 8px 16px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #1e222b;
                color: #38bdf8;
                border-bottom: 1px solid #1e222b;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 10px;
                font-weight: bold;
                color: #cbd5e1;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QLabel {
                color: #94a3b8;
                font-size: 9pt;
            }
            QDoubleSpinBox, QSpinBox, QComboBox, QLineEdit {
                background-color: #0f172a;
                border: 1px solid #334155;
                color: #e2e8f0;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 9pt;
            }
            QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus, QLineEdit:focus {
                border-color: #38bdf8;
            }
            QPushButton {
                background-color: #2563eb;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 16px;
                border-radius: 4px;
                border: none;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
            QPushButton#btn_cancel {
                background-color: #475569;
            }
            QPushButton#btn_cancel:hover {
                background-color: #334155;
            }
        """)

        self.params = params or JLayPipelayTowerParameters()
        self.report = JLayPipelayTowerEngine.calculate_design(self.params)

        self._build_ui()
        self._populate_fields(self.params)
        self._recalculate()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)

        # Header Info Bar
        hdr_layout = QHBoxLayout()
        title_lbl = QLabel("Deepwater J-Lay Tower Angle & Dynamic Tensioner Girders (Macro S84)")
        title_lbl.setStyleSheet("font-size: 13pt; font-weight: bold; color: #38bdf8;")
        hdr_layout.addWidget(title_lbl)
        hdr_layout.addStretch()

        self.lbl_status = QLabel("Status: DNVGL-ST-E273 ADEQUATE")
        self.lbl_status.setStyleSheet("font-weight: bold; color: #22c55e;")
        hdr_layout.addWidget(self.lbl_status)
        main_layout.addLayout(hdr_layout)

        # Body
        body_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_tab_architecture(), "Tower Geometry & Angle")
        self.tabs.addTab(self._build_tab_tension(), "Stalk & Dynamic Tension")
        self.tabs.addTab(self._build_tab_luffing(), "Luffing & Trunnions")
        body_layout.addWidget(self.tabs, stretch=4)

        # Right Preview Area
        right_panel = QVBoxLayout()
        preview_group = QGroupBox("2D Elevation CAD Canvas")
        preview_layout = QVBoxLayout(preview_group)
        self.preview_widget = JLayPipelayTowerPreviewWidget()
        preview_layout.addWidget(self.preview_widget)
        right_panel.addWidget(preview_group, stretch=3)

        # Results Group
        results_group = QGroupBox("DNVGL-ST-E273 & AISC 360 Verification Results")
        results_layout = QVBoxLayout(results_group)
        self.lbl_results = QLabel("Verification calculations initializing...")
        self.lbl_results.setStyleSheet("font-family: Consolas, monospace; font-size: 8pt; color: #cbd5e1;")
        self.lbl_results.setWordWrap(True)
        results_layout.addWidget(self.lbl_results)
        right_panel.addWidget(results_group, stretch=2)

        body_layout.addLayout(right_panel, stretch=5)
        main_layout.addLayout(body_layout)

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_modify = QPushButton("Modify")
        self.btn_modify.clicked.connect(self._on_modify)
        btn_layout.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setObjectName("btn_cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        main_layout.addLayout(btn_layout)

    def _build_tab_architecture(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp = QGroupBox("J-Lay Tower Framing & Lay Angle")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Tower Classification:"), 0, 0)
        self.cmb_type = QComboBox()
        self.cmb_type.addItems([e.value for e in JLayTowerType])
        self.cmb_type.currentIndexChanged.connect(self._recalculate)
        grid.addWidget(self.cmb_type, 0, 1)

        grid.addWidget(QLabel("Tower Height Above Pivot (m):"), 1, 0)
        self.spn_height = QDoubleSpinBox()
        self.spn_height.setRange(25.0, 100.0)
        self.spn_height.setSingleStep(2.0)
        self.spn_height.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_height, 1, 1)

        grid.addWidget(QLabel("Transverse Width (m):"), 2, 0)
        self.spn_width = QDoubleSpinBox()
        self.spn_width.setRange(6.0, 25.0)
        self.spn_width.setSingleStep(1.0)
        self.spn_width.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_width, 2, 1)

        grid.addWidget(QLabel("Longitudinal Depth (m):"), 3, 0)
        self.spn_depth = QDoubleSpinBox()
        self.spn_depth.setRange(5.0, 20.0)
        self.spn_depth.setSingleStep(1.0)
        self.spn_depth.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_depth, 3, 1)

        grid.addWidget(QLabel("Operating Lay Angle (deg):"), 4, 0)
        self.spn_tilt = QDoubleSpinBox()
        self.spn_tilt.setRange(40.0, 90.0)
        self.spn_tilt.setSingleStep(2.5)
        self.spn_tilt.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_tilt, 4, 1)

        layout.addWidget(grp)
        layout.addStretch()
        return widget

    def _build_tab_tension(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp = QGroupBox("Pipe Stalk & Top Dynamic Tensioning")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Pipe Stalk Length (m):"), 0, 0)
        self.spn_stalk_len = QDoubleSpinBox()
        self.spn_stalk_len.setRange(12.0, 60.0)
        self.spn_stalk_len.setSingleStep(12.0)
        self.spn_stalk_len.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_stalk_len, 0, 1)

        grid.addWidget(QLabel("Pipeline Outer Dia (mm):"), 1, 0)
        self.spn_pipe_dia = QDoubleSpinBox()
        self.spn_pipe_dia.setRange(150.0, 1200.0)
        self.spn_pipe_dia.setSingleStep(25.4)
        self.spn_pipe_dia.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pipe_dia, 1, 1)

        grid.addWidget(QLabel("Pipeline Wall Thk (mm):"), 2, 0)
        self.spn_pipe_thk = QDoubleSpinBox()
        self.spn_pipe_thk.setRange(10.0, 60.0)
        self.spn_pipe_thk.setSingleStep(1.0)
        self.spn_pipe_thk.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pipe_thk, 2, 1)

        grid.addWidget(QLabel("Dynamic Top Tension (kN):"), 3, 0)
        self.spn_top_tension = QDoubleSpinBox()
        self.spn_top_tension.setRange(500.0, 25000.0)
        self.spn_top_tension.setSingleStep(500.0)
        self.spn_top_tension.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_top_tension, 3, 1)

        grid.addWidget(QLabel("Hang-Off Table Cap (kN):"), 4, 0)
        self.spn_hot_cap = QDoubleSpinBox()
        self.spn_hot_cap.setRange(1000.0, 30000.0)
        self.spn_hot_cap.setSingleStep(1000.0)
        self.spn_hot_cap.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_hot_cap, 4, 1)

        layout.addWidget(grp)
        layout.addStretch()
        return widget

    def _build_tab_luffing(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp = QGroupBox("Hydraulic Luffing System & Pivot Trunnions")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Tower Dry Mass (tonnes):"), 0, 0)
        self.spn_mass = QDoubleSpinBox()
        self.spn_mass.setRange(100.0, 2000.0)
        self.spn_mass.setSingleStep(50.0)
        self.spn_mass.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_mass, 0, 1)

        grid.addWidget(QLabel("Luffing Cylinders Count:"), 1, 0)
        self.spn_cylinders = QSpinBox()
        self.spn_cylinders.setRange(1, 4)
        self.spn_cylinders.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_cylinders, 1, 1)

        grid.addWidget(QLabel("Rated Thrust / Cylinder (kN):"), 2, 0)
        self.spn_thrust = QDoubleSpinBox()
        self.spn_thrust.setRange(1000.0, 20000.0)
        self.spn_thrust.setSingleStep(500.0)
        self.spn_thrust.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_thrust, 2, 1)

        grid.addWidget(QLabel("Luffing Moment Arm (m):"), 3, 0)
        self.spn_arm = QDoubleSpinBox()
        self.spn_arm.setRange(5.0, 35.0)
        self.spn_arm.setSingleStep(1.0)
        self.spn_arm.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_arm, 3, 1)

        grid.addWidget(QLabel("Base Trunnion Pin Dia (mm):"), 4, 0)
        self.spn_trunnion_dia = QDoubleSpinBox()
        self.spn_trunnion_dia.setRange(300.0, 1200.0)
        self.spn_trunnion_dia.setSingleStep(50.0)
        self.spn_trunnion_dia.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_trunnion_dia, 4, 1)

        grid.addWidget(QLabel("Trunnion Yield (MPa):"), 5, 0)
        self.spn_trunnion_fy = QDoubleSpinBox()
        self.spn_trunnion_fy.setRange(350.0, 1000.0)
        self.spn_trunnion_fy.setSingleStep(50.0)
        self.spn_trunnion_fy.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_trunnion_fy, 5, 1)

        grid.addWidget(QLabel("Storm Wind Speed (m/s):"), 6, 0)
        self.spn_wind = QDoubleSpinBox()
        self.spn_wind.setRange(10.0, 70.0)
        self.spn_wind.setSingleStep(5.0)
        self.spn_wind.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_wind, 6, 1)

        grid.addWidget(QLabel("Tower Steel Grade:"), 7, 0)
        self.txt_steel_grade = QLineEdit("S460ML / Subsea Structural")
        grid.addWidget(self.txt_steel_grade, 7, 1)

        grid.addWidget(QLabel("Tower Legs Yield (MPa):"), 8, 0)
        self.spn_tower_fy = QDoubleSpinBox()
        self.spn_tower_fy.setRange(250.0, 690.0)
        self.spn_tower_fy.setSingleStep(10.0)
        self.spn_tower_fy.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_tower_fy, 8, 1)

        layout.addWidget(grp)
        layout.addStretch()
        return widget

    def _populate_fields(self, p: JLayPipelayTowerParameters):
        self.cmb_type.setCurrentText(p.tower_type.value)
        self.spn_height.setValue(p.tower_height_m)
        self.spn_width.setValue(p.tower_width_m)
        self.spn_depth.setValue(p.tower_depth_m)
        self.spn_tilt.setValue(p.tower_tilt_angle_deg)
        self.spn_stalk_len.setValue(p.pipe_stalk_length_m)
        self.spn_pipe_dia.setValue(p.pipeline_outer_dia_mm)
        self.spn_pipe_thk.setValue(p.pipeline_wall_thk_mm)
        self.spn_top_tension.setValue(p.max_dynamic_top_tension_kn)
        self.spn_hot_cap.setValue(p.hang_off_table_capacity_kn)
        self.spn_mass.setValue(p.tower_dry_mass_tonnes)
        self.spn_cylinders.setValue(p.num_luffing_cylinders)
        self.spn_thrust.setValue(p.luffing_cylinder_thrust_kn)
        self.spn_arm.setValue(p.luffing_moment_arm_m)
        self.spn_trunnion_dia.setValue(p.base_pivot_trunnion_dia_mm)
        self.spn_trunnion_fy.setValue(p.trunnion_yield_strength_mpa)
        self.spn_wind.setValue(p.wind_speed_ms)
        self.txt_steel_grade.setText(p.steel_grade)
        self.spn_tower_fy.setValue(p.yield_strength_mpa)

    def _read_params_from_ui(self) -> JLayPipelayTowerParameters:
        return JLayPipelayTowerParameters(
            tower_type=JLayTowerType(self.cmb_type.currentText()),
            tower_height_m=self.spn_height.value(),
            tower_width_m=self.spn_width.value(),
            tower_depth_m=self.spn_depth.value(),
            tower_tilt_angle_deg=self.spn_tilt.value(),
            pipe_stalk_length_m=self.spn_stalk_len.value(),
            pipeline_outer_dia_mm=self.spn_pipe_dia.value(),
            pipeline_wall_thk_mm=self.spn_pipe_thk.value(),
            max_dynamic_top_tension_kn=self.spn_top_tension.value(),
            hang_off_table_capacity_kn=self.spn_hot_cap.value(),
            tower_dry_mass_tonnes=self.spn_mass.value(),
            num_luffing_cylinders=self.spn_cylinders.value(),
            luffing_cylinder_thrust_kn=self.spn_thrust.value(),
            luffing_moment_arm_m=self.spn_arm.value(),
            base_pivot_trunnion_dia_mm=self.spn_trunnion_dia.value(),
            trunnion_yield_strength_mpa=self.spn_trunnion_fy.value(),
            wind_speed_ms=self.spn_wind.value(),
            steel_grade=self.txt_steel_grade.text(),
            yield_strength_mpa=self.spn_tower_fy.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = JLayPipelayTowerEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        luff_util = self.report.luffing_cylinders_holding_force_kn / max(1.0, self.params.num_luffing_cylinders * self.params.luffing_cylinder_thrust_kn)
        res_txt = (
            f"=== DNVGL-ST-E273 / ABS J-LAY TOWER VERIFICATION ===\n"
            f"Operating Angle:   Tilt = {self.report.operating_lay_angle_deg:.1f} deg | Tower Axial Load = {self.report.total_axial_thrust_along_tower_kn:.0f} kN\n"
            f"Luffing Moment:    Overturning M = {self.report.tower_overturning_moment_knm:.0f} kNm | Cylinder Force = {self.report.luffing_cylinders_holding_force_kn:.0f} kN (util={luff_util:.2f})\n"
            f"Base Trunnions:    Dia {self.params.base_pivot_trunnion_dia_mm:.0f} mm Double Shear: Tau = {self.report.trunnion_shear_stress_mpa:.1f} MPa vs Allowable {self.report.trunnion_allowable_shear_mpa:.1f} MPa (util={self.report.trunnion_utilization:.2f})\n"
            f"Tower Box Legs:    Combined P-M Interaction Util = {self.report.leg_combined_interaction_ratio:.2f}\n"
            f"Hang-Off Table:    Top Tension = {self.params.max_dynamic_top_tension_kn:.0f} kN vs HOT Rating {self.params.hang_off_table_capacity_kn:.0f} kN (util={self.report.hang_off_table_utilization:.2f})\n"
            f"Tip Deflection:    Wind Lateral Deflection = {self.report.tower_tip_deflection_mm:.1f} mm vs Allowable {self.report.allowable_tip_deflection_mm:.1f} mm\n"
            f"OVERALL STATUS:    {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        status_color = "#22c55e" if self.report.adequacy == "ADEQUATE" else "#ef4444"
        self.lbl_status.setStyleSheet(f"color: {status_color}; font-weight: bold;")
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Trunnion Util: {self.report.trunnion_utilization:.2f} | Leg Util: {self.report.leg_combined_interaction_ratio:.2f}")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "JLAY_PIPELAY_TOWER_1085", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.tower_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "JLAY_PIPELAY_TOWER_1085", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.tower_applied.emit(data)
