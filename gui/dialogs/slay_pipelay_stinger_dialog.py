"""
gui/dialogs/slay_pipelay_stinger_dialog.py

Interactive Tekla-Themed Dialog for Offshore S-Lay Pipelay Articulated Stinger & Roller Supports
(Tekla Structures Component 1092 / DNV-ST-F101 / ABS Pipelay / ISO 13623 Parity).
Features live 2D CAD elevation canvas, stern hitch pivot pin, multi-section articulated truss,
pipeline overbend curve, submerged tip departure, V-roller support stations, and buoyancy tanks.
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

from core.slay_pipelay_stinger_engine import (
    SLayPipelayStingerParameters, SLayPipelayStingerDesignReport,
    SLayPipelayStingerEngine, StingerProfileType
)


class SLayPipelayStingerPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering S-Lay Articulated Stinger & Overbend Pipe (Component 1092)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = SLayPipelayStingerParameters()
        self.report: Optional[SLayPipelayStingerDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: SLayPipelayStingerParameters, report: SLayPipelayStingerDesignReport):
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

        origin_x = 70.0
        waterline_y = 75.0

        # Scale based on stinger length and tip depth
        l_stinger = self.params.stinger_total_length_m
        d_tip = self.params.stinger_tip_depth_m
        scale_x = (w - origin_x - 60.0) / max(30.0, l_stinger)
        scale_y = (h - waterline_y - 60.0) / max(15.0, d_tip + 10.0)
        scale = min(scale_x, scale_y)

        # 1. Pipelay Vessel Stern & Waterline
        painter.setPen(QPen(QColor("#0284c7"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(10, int(waterline_y), int(w - 20), int(waterline_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(20, int(waterline_y - 6), "VESSEL WATERLINE (WL)")

        # Vessel Stern Transom Box
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(10, waterline_y - 45, origin_x - 10, 60))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, int(waterline_y - 20), "STERN")

        # 2. Stern Main Hitch Pivot Pin
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.drawEllipse(QPointF(origin_x, waterline_y + 10), 6, 6)

        # 3. Articulated Stinger Arc Truss & Sections
        R = self.params.stinger_curvature_radius_m
        theta_tip = self.params.stinger_total_length_m / R
        n_pts = 40
        pts_top = []
        pts_bot = []

        truss_depth_m = 4.0
        for i in range(n_pts + 1):
            s = (i / float(n_pts)) * self.params.stinger_total_length_m
            ang = s / R
            # Coordinates relative to hitch
            x_m = R * math.sin(ang)
            z_m = R * (1.0 - math.cos(ang)) # downwards
            sx = origin_x + x_m * scale
            sy_top = (waterline_y + 10) + z_m * scale
            sy_bot = sy_top + (truss_depth_m * scale)
            pts_top.append((sx, sy_top))
            pts_bot.append((sx, sy_bot))

        # Draw Stinger Truss Body
        path_truss = QPainterPath()
        path_truss.moveTo(pts_top[0][0], pts_top[0][1])
        for p in pts_top[1:]:
            path_truss.lineTo(p[0], p[1])
        for p in reversed(pts_bot):
            path_truss.lineTo(p[0], p[1])
        path_truss.closeSubpath()

        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(QBrush(QColor(234, 179, 8, 25)))
        painter.drawPath(path_truss)

        # Internal diagonal web bracing lines
        painter.setPen(QPen(QColor("#ca8a04"), 1, Qt.PenStyle.SolidLine))
        for i in range(0, n_pts, 4):
            painter.drawLine(int(pts_top[i][0]), int(pts_top[i][1]),
                             int(pts_bot[min(n_pts, i + 4)][0]), int(pts_bot[min(n_pts, i + 4)][1]))
            painter.drawLine(int(pts_top[min(n_pts, i + 4)][0]), int(pts_top[min(n_pts, i + 4)][1]),
                             int(pts_bot[i][0]), int(pts_bot[i][1]))

        # Articulation Hinge Joints dividing sections
        sec_count = self.params.num_stinger_sections
        for s_idx in range(1, sec_count):
            pt_idx = int((s_idx / float(sec_count)) * n_pts)
            jx = pts_top[pt_idx][0]
            jy = (pts_top[pt_idx][1] + pts_bot[pt_idx][1]) / 2.0
            painter.setPen(QPen(QColor("#f97316"), 2))
            painter.setBrush(QBrush(QColor("#f97316")))
            painter.drawEllipse(QPointF(jx, jy), 4, 4)

        # 4. Pipeline Resting on Overbend Rollers
        path_pipe = QPainterPath()
        path_pipe.moveTo(15, waterline_y - 20)
        path_pipe.lineTo(origin_x, waterline_y)
        for p in pts_top:
            path_pipe.lineTo(p[0], p[1] - 4)
        
        # Pipeline catenary continuation after stinger tip
        tip_x, tip_y = pts_top[-1]
        tip_ang = self.report.tip_departure_angle_deg
        cat_dx = 40.0 * scale
        cat_dy = 40.0 * math.tan(math.radians(tip_ang)) * scale
        path_pipe.lineTo(tip_x + cat_dx, tip_y + cat_dy)

        painter.setPen(QPen(QColor("#38bdf8"), 3))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path_pipe)

        # 5. Roller Station Dots
        n_rollers = self.params.num_roller_stations
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#ef4444")))
        for r_i in range(n_rollers):
            idx = int((r_i / float(max(1, n_rollers - 1))) * n_pts)
            rx, ry = pts_top[idx]
            painter.drawEllipse(QPointF(rx, ry - 3), 3, 3)

        # Info Labels
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 25, f"S-LAY STINGER 1092 | LENGTH: {l_stinger:.1f} m | R = {R:.0f} m | SECTIONS: {sec_count}")
        painter.drawText(20, 42, f"OVERBEND STRAIN: {self.report.overbend_bending_strain_percent:.3f}% / {self.report.allowable_overbend_strain_percent:.3f}% (Util: {self.report.overbend_strain_utilization:.2f})")
        painter.drawText(20, 59, f"TIP DEPARTURE: {self.report.tip_departure_angle_deg:.1f} deg | ROLLER SWL UTIL: {self.report.roller_load_utilization:.2f}")

        # Status badge
        is_ok = self.report.adequacy == "ADEQUATE"
        badge_color = QColor("#10b981") if is_ok else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 170, 15, 150, 28), 4, 4)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_text = "DNV-ST-F101: ADEQUATE" if is_ok else "REINFORCE REQUIRED"
        painter.drawText(QRectF(w - 170, 15, 150, 28), Qt.AlignmentFlag.AlignCenter, status_text)


class SLayPipelayStingerDialog(QDialog):
    """
    Offshore S-Lay Pipe Laying Articulated Stinger Dialog (Tekla Component 1092).
    Accessible via Alt+Shift+I or Steel tab menu / catalog.
    """
    component_modified = Signal(dict)
    stinger_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SLayPipelayStingerParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore S-Lay Pipe Laying Articulated Stinger (Component 1092)")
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

        self.params = params or SLayPipelayStingerParameters()
        self.report = SLayPipelayStingerEngine.calculate_design(self.params)

        self._build_ui()
        self._populate_fields(self.params)
        self._recalculate()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)

        # Header Info Bar
        hdr_layout = QHBoxLayout()
        title_lbl = QLabel("Offshore S-Lay Pipe Laying Articulated Stinger (Component 1092)")
        title_lbl.setStyleSheet("font-size: 13pt; font-weight: bold; color: #38bdf8;")
        hdr_layout.addWidget(title_lbl)
        hdr_layout.addStretch()

        self.lbl_status = QLabel("Status: DNV-ST-F101 ADEQUATE")
        self.lbl_status.setStyleSheet("font-weight: bold; color: #22c55e;")
        hdr_layout.addWidget(self.lbl_status)
        main_layout.addLayout(hdr_layout)

        # Body
        body_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_tab_geometry(), "Stinger Geometry")
        self.tabs.addTab(self._build_tab_pipeline(), "Pipe & Catenary")
        self.tabs.addTab(self._build_tab_rollers_stern(), "Rollers & Stern Pin")
        body_layout.addWidget(self.tabs, stretch=4)

        # Right Preview Area
        right_panel = QVBoxLayout()
        preview_group = QGroupBox("2D Elevation CAD Canvas")
        preview_layout = QVBoxLayout(preview_group)
        self.preview_widget = SLayPipelayStingerPreviewWidget()
        preview_layout.addWidget(self.preview_widget)
        right_panel.addWidget(preview_group, stretch=3)

        # Results Group
        results_group = QGroupBox("DNV-ST-F101 Pipelay Overbend Verification Results")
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

    def _build_tab_geometry(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp = QGroupBox("Articulated Stinger Arc Geometry")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Stinger Arc Length (m):"), 0, 0)
        self.spn_length = QDoubleSpinBox()
        self.spn_length.setRange(20.0, 150.0)
        self.spn_length.setSingleStep(5.0)
        self.spn_length.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_length, 0, 1)

        grid.addWidget(QLabel("Number of Articulated Sections:"), 1, 0)
        self.spn_sections = QSpinBox()
        self.spn_sections.setRange(1, 6)
        self.spn_sections.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_sections, 1, 1)

        grid.addWidget(QLabel("Curvature Radius R (m):"), 2, 0)
        self.spn_radius = QDoubleSpinBox()
        self.spn_radius.setRange(50.0, 600.0)
        self.spn_radius.setSingleStep(10.0)
        self.spn_radius.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_radius, 2, 1)

        grid.addWidget(QLabel("Tip Submerged Depth (m):"), 3, 0)
        self.spn_depth = QDoubleSpinBox()
        self.spn_depth.setRange(5.0, 60.0)
        self.spn_depth.setSingleStep(2.0)
        self.spn_depth.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_depth, 3, 1)

        grid.addWidget(QLabel("Profile Type:"), 4, 0)
        self.cmb_profile = QComboBox()
        self.cmb_profile.addItems([e.value for e in StingerProfileType])
        self.cmb_profile.currentIndexChanged.connect(self._recalculate)
        grid.addWidget(self.cmb_profile, 4, 1)

        layout.addWidget(grp)
        layout.addStretch()
        return widget

    def _build_tab_pipeline(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp = QGroupBox("Pipeline Specifications & Lay Tension")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Pipeline Outer Dia (mm):"), 0, 0)
        self.spn_pipe_dia = QDoubleSpinBox()
        self.spn_pipe_dia.setRange(100.0, 1600.0)
        self.spn_pipe_dia.setSingleStep(25.4)
        self.spn_pipe_dia.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pipe_dia, 0, 1)

        grid.addWidget(QLabel("Pipeline Wall Thk (mm):"), 1, 0)
        self.spn_pipe_thk = QDoubleSpinBox()
        self.spn_pipe_thk.setRange(5.0, 60.0)
        self.spn_pipe_thk.setSingleStep(1.0)
        self.spn_pipe_thk.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pipe_thk, 1, 1)

        grid.addWidget(QLabel("Submerged Wet Weight (kN/m):"), 2, 0)
        self.spn_pipe_wt = QDoubleSpinBox()
        self.spn_pipe_wt.setRange(0.5, 20.0)
        self.spn_pipe_wt.setSingleStep(0.5)
        self.spn_pipe_wt.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pipe_wt, 2, 1)

        grid.addWidget(QLabel("Lay Tensioner Pull (kN):"), 3, 0)
        self.spn_tension = QDoubleSpinBox()
        self.spn_tension.setRange(100.0, 10000.0)
        self.spn_tension.setSingleStep(100.0)
        self.spn_tension.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_tension, 3, 1)

        layout.addWidget(grp)
        layout.addStretch()
        return widget

    def _build_tab_rollers_stern(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp = QGroupBox("Roller Boxes, Stern Pivot & Buoyancy")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Roller Stations Count:"), 0, 0)
        self.spn_num_rollers = QSpinBox()
        self.spn_num_rollers.setRange(3, 24)
        self.spn_num_rollers.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_num_rollers, 0, 1)

        grid.addWidget(QLabel("Roller SWL Capacity (kN):"), 1, 0)
        self.spn_roller_swl = QDoubleSpinBox()
        self.spn_roller_swl.setRange(100.0, 2000.0)
        self.spn_roller_swl.setSingleStep(50.0)
        self.spn_roller_swl.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_roller_swl, 1, 1)

        grid.addWidget(QLabel("Stern Hinge Pin Dia (mm):"), 2, 0)
        self.spn_pin_dia = QDoubleSpinBox()
        self.spn_pin_dia.setRange(100.0, 600.0)
        self.spn_pin_dia.setSingleStep(20.0)
        self.spn_pin_dia.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pin_dia, 2, 1)

        grid.addWidget(QLabel("Hinge Pin Yield (MPa):"), 3, 0)
        self.spn_pin_fy = QDoubleSpinBox()
        self.spn_pin_fy.setRange(300.0, 1000.0)
        self.spn_pin_fy.setSingleStep(50.0)
        self.spn_pin_fy.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pin_fy, 3, 1)

        grid.addWidget(QLabel("Dry Steel Mass (tonnes):"), 4, 0)
        self.spn_dry_mass = QDoubleSpinBox()
        self.spn_dry_mass.setRange(50.0, 800.0)
        self.spn_dry_mass.setSingleStep(20.0)
        self.spn_dry_mass.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_dry_mass, 4, 1)

        grid.addWidget(QLabel("Buoyancy Tank Volume (m3):"), 5, 0)
        self.spn_buoyancy = QDoubleSpinBox()
        self.spn_buoyancy.setRange(0.0, 600.0)
        self.spn_buoyancy.setSingleStep(20.0)
        self.spn_buoyancy.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_buoyancy, 5, 1)

        grid.addWidget(QLabel("Wave & Current Drag (kN):"), 6, 0)
        self.spn_drag = QDoubleSpinBox()
        self.spn_drag.setRange(50.0, 2000.0)
        self.spn_drag.setSingleStep(50.0)
        self.spn_drag.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_drag, 6, 1)

        grid.addWidget(QLabel("Steel Grade:"), 7, 0)
        self.txt_steel_grade = QLineEdit("S460ML / Marine Offshore High-Strength")
        grid.addWidget(self.txt_steel_grade, 7, 1)

        grid.addWidget(QLabel("Truss Yield fy (MPa):"), 8, 0)
        self.spn_truss_fy = QDoubleSpinBox()
        self.spn_truss_fy.setRange(250.0, 690.0)
        self.spn_truss_fy.setSingleStep(10.0)
        self.spn_truss_fy.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_truss_fy, 8, 1)

        layout.addWidget(grp)
        layout.addStretch()
        return widget

    def _populate_fields(self, p: SLayPipelayStingerParameters):
        self.spn_length.setValue(p.stinger_total_length_m)
        self.spn_sections.setValue(p.num_stinger_sections)
        self.spn_radius.setValue(p.stinger_curvature_radius_m)
        self.spn_depth.setValue(p.stinger_tip_depth_m)
        self.cmb_profile.setCurrentText(p.profile_type.value)
        self.spn_pipe_dia.setValue(p.pipeline_outer_dia_mm)
        self.spn_pipe_thk.setValue(p.pipeline_wall_thk_mm)
        self.spn_pipe_wt.setValue(p.pipeline_submerged_weight_kn_m)
        self.spn_tension.setValue(p.lay_tension_kn)
        self.spn_num_rollers.setValue(p.num_roller_stations)
        self.spn_roller_swl.setValue(p.roller_load_capacity_kn)
        self.spn_pin_dia.setValue(p.stern_hinge_pin_dia_mm)
        self.spn_pin_fy.setValue(p.stern_hinge_pin_yield_mpa)
        self.spn_dry_mass.setValue(p.stinger_dry_weight_tonnes)
        self.spn_buoyancy.setValue(p.buoyancy_tank_volume_m3)
        self.spn_drag.setValue(p.wave_current_drag_kn)
        self.txt_steel_grade.setText(p.steel_grade)
        self.spn_truss_fy.setValue(p.yield_strength_mpa)

    def _read_params_from_ui(self) -> SLayPipelayStingerParameters:
        return SLayPipelayStingerParameters(
            stinger_total_length_m=self.spn_length.value(),
            num_stinger_sections=self.spn_sections.value(),
            stinger_curvature_radius_m=self.spn_radius.value(),
            stinger_tip_depth_m=self.spn_depth.value(),
            profile_type=StingerProfileType(self.cmb_profile.currentText()),
            pipeline_outer_dia_mm=self.spn_pipe_dia.value(),
            pipeline_wall_thk_mm=self.spn_pipe_thk.value(),
            pipeline_submerged_weight_kn_m=self.spn_pipe_wt.value(),
            lay_tension_kn=self.spn_tension.value(),
            num_roller_stations=self.spn_num_rollers.value(),
            roller_load_capacity_kn=self.spn_roller_swl.value(),
            stern_hinge_pin_dia_mm=self.spn_pin_dia.value(),
            stern_hinge_pin_yield_mpa=self.spn_pin_fy.value(),
            stinger_dry_weight_tonnes=self.spn_dry_mass.value(),
            buoyancy_tank_volume_m3=self.spn_buoyancy.value(),
            wave_current_drag_kn=self.spn_drag.value(),
            steel_grade=self.txt_steel_grade.text(),
            yield_strength_mpa=self.spn_truss_fy.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = SLayPipelayStingerEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        res_txt = (
            f"=== DNV-ST-F101 / ABS S-LAY STINGER VERIFICATION ===\n"
            f"Arc Geometry:      Arc L = {self.report.stinger_arc_length_m:.1f} m | Tip Depth = {self.params.stinger_tip_depth_m:.1f} m | Departure Angle = {self.report.tip_departure_angle_deg:.1f} deg\n"
            f"Overbend Strain:   Bending Strain = {self.report.overbend_bending_strain_percent:.3f}% vs Allowable {self.report.allowable_overbend_strain_percent:.3f}% (util={self.report.overbend_strain_utilization:.2f})\n"
            f"Roller Stations:   Max Load/Station = {self.report.max_roller_cradle_load_kn:.1f} kN vs SWL {self.report.allowable_roller_load_kn:.1f} kN (util={self.report.roller_load_utilization:.2f})\n"
            f"Stern Hinge Pin:   Dia {self.params.stern_hinge_pin_dia_mm:.0f} mm Double Shear: Tau = {self.report.stern_hinge_pin_shear_stress_mpa:.1f} MPa vs Allowable {self.report.stern_hinge_allowable_shear_mpa:.1f} MPa (util={self.report.stern_hinge_pin_utilization:.2f})\n"
            f"Chords Flexure:    Truss Root Bending M = {self.report.stinger_root_bending_moment_knm:.0f} kNm | Chords Util = {self.report.stinger_chord_flexure_utilization:.2f}\n"
            f"OVERALL STATUS:    {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        status_color = "#22c55e" if self.report.adequacy == "ADEQUATE" else "#ef4444"
        self.lbl_status.setStyleSheet(f"color: {status_color}; font-weight: bold;")
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Strain Util: {self.report.overbend_strain_utilization:.2f} | Chords Util: {self.report.stinger_chord_flexure_utilization:.2f}")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "SLAY_PIPELAY_STINGER_1092", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.stinger_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "SLAY_PIPELAY_STINGER_1092", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.stinger_applied.emit(data)
