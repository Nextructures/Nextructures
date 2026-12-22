"""
gui/dialogs/subsea_flowline_jumper_dialog.py

Interactive Tekla-Themed Dialog for Subsea Flowline Jumper Spool & Goose-Neck Swivel Flanges
(Tekla Structures Component 1084 / ASME B31.8 / API RP 1111 / ISO 13628-15 / DNV-ST-F101 Parity).
Features live 2D CAD elevation canvas, subsea collet connector hubs, goose-neck riser spools,
smooth 5D induction bends, horizontal expansion bridge, helical VIV strakes, and ROV grab bars.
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

from core.subsea_flowline_jumper_engine import (
    SubseaFlowlineJumperParameters, SubseaFlowlineJumperDesignReport,
    SubseaFlowlineJumperEngine, JumperConfigurationType
)


class SubseaFlowlineJumperPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Subsea Jumper Spool & Tie-In Hubs (Component 1084)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = SubseaFlowlineJumperParameters()
        self.report: Optional[SubseaFlowlineJumperDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: SubseaFlowlineJumperParameters, report: SubseaFlowlineJumperDesignReport):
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

        mudline_y = h - 60.0
        origin_x = 90.0

        span_m = self.params.span_length_m
        height_m = self.params.jumper_height_m

        scale_x = (w - origin_x - 90.0) / max(10.0, span_m)
        scale_y = (mudline_y - 80.0) / max(3.0, height_m)
        scale = min(scale_x, scale_y)

        draw_span = span_m * scale
        draw_h = height_m * scale
        hub_a_x = origin_x
        hub_b_x = origin_x + draw_span

        # 1. Seabed Mudline
        painter.setPen(QPen(QColor("#475569"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(20, int(mudline_y), int(w - 20), int(mudline_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(25, int(mudline_y + 18), "SEABED MUDLINE (DEPTH: " + f"{self.params.water_depth_m:.0f} m)")

        # 2. Subsea Collet Connector Hub A & Hub B
        hub_w = 26.0
        hub_h = 28.0
        for hx, hlabel in [(hub_a_x, "HUB A (XT)"), (hub_b_x, "HUB B (PLET)")]:
            # Hub Body
            painter.setPen(QPen(QColor("#10b981"), 2))
            painter.setBrush(QBrush(QColor(16, 185, 129, 60)))
            painter.drawRect(QRectF(hx - hub_w / 2.0, mudline_y - hub_h, hub_w, hub_h))
            # Alignment Guide Pin into Mudline
            painter.setPen(QPen(QColor("#64748b"), 2))
            painter.drawLine(int(hx), int(mudline_y), int(hx), int(mudline_y + 14))
            # Hub label
            painter.setFont(QFont("Segoe UI", 7))
            painter.setPen(QColor("#10b981"))
            painter.drawText(int(hx - 22), int(mudline_y - hub_h - 4), hlabel)

        # 3. M-Shape / Inverted U Jumper Pipe Spool Routing
        pipe_top_y = mudline_y - draw_h
        r_bend_px = min(draw_h * 0.35, draw_span * 0.2, (self.params.bend_radius_factor * self.params.pipe_outer_dia_mm / 1000.0) * scale)

        path_spool = QPainterPath()
        # Start at Hub A top
        path_spool.moveTo(hub_a_x, mudline_y - hub_h)
        # Vertical riser leg A up to bend tangent
        path_spool.lineTo(hub_a_x, pipe_top_y + r_bend_px)
        # Goose-Neck Bend A (smooth arc)
        path_spool.quadTo(hub_a_x, pipe_top_y, hub_a_x + r_bend_px, pipe_top_y)
        # Horizontal expansion bridge across top
        path_spool.lineTo(hub_b_x - r_bend_px, pipe_top_y)
        # Goose-Neck Bend B (smooth arc)
        path_spool.quadTo(hub_b_x, pipe_top_y, hub_b_x, pipe_top_y + r_bend_px)
        # Vertical riser leg B down to Hub B
        path_spool.lineTo(hub_b_x, mudline_y - hub_h)

        # Draw pipe center with heavy pen
        painter.setPen(QPen(QColor("#0284c7"), 5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path_spool)

        # Draw inner bore
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawPath(path_spool)

        # 4. Helical VIV Suppression Strakes on horizontal bridge
        bridge_start_x = hub_a_x + r_bend_px
        bridge_end_x = hub_b_x - r_bend_px
        bridge_w = bridge_end_x - bridge_start_x
        strake_frac = self.params.viv_suppression_coverage_percent / 100.0
        strake_w = bridge_w * strake_frac
        strake_x1 = bridge_start_x + (bridge_w - strake_w) / 2.0
        strake_x2 = strake_x1 + strake_w

        # Draw helical strake pattern
        painter.setPen(QPen(QColor("#eab308"), 2))
        pitch = 14
        x_cur = strake_x1
        while x_cur < strake_x2:
            painter.drawLine(int(x_cur), int(pipe_top_y - 6), int(x_cur + pitch / 2), int(pipe_top_y + 6))
            x_cur += pitch

        # 5. Subsea ROV Grab Bars
        n_bars = max(2, self.params.num_rov_grab_bars)
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor("#f97316")))
        for b_i in range(n_bars):
            frac = (b_i + 1) / float(n_bars + 1)
            bx = bridge_start_x + frac * bridge_w
            painter.drawLine(int(bx - 6), int(pipe_top_y - 12), int(bx + 6), int(pipe_top_y - 12))
            painter.drawLine(int(bx - 6), int(pipe_top_y - 12), int(bx - 6), int(pipe_top_y - 4))
            painter.drawLine(int(bx + 6), int(pipe_top_y - 12), int(bx + 6), int(pipe_top_y - 4))

        # Information & Stress Badges
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 25, f"SUBSEA JUMPER 1086 | SPAN: {span_m:.1f} m | HEIGHT: {height_m:.1f} m | OD: {self.params.pipe_outer_dia_mm:.1f} mm")
        painter.drawText(20, 42, f"ASME B31.8 HOOP STRESS: {self.report.hoop_stress_mpa:.1f} MPa (Util: {self.report.hoop_stress_utilization:.2f}) | COLLAPSE UTIL: {self.report.collapse_utilization:.2f}")
        painter.drawText(20, 59, f"THERMAL dL: {self.report.free_thermal_expansion_mm:.1f} mm | VON MISES UTIL: {self.report.combined_stress_utilization:.2f} | HUB M UTIL: {self.report.hub_moment_utilization:.2f}")

        # Status badge
        is_ok = self.report.design_status == "ADEQUATE"
        badge_color = QColor("#10b981") if is_ok else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 170, 15, 150, 28), 4, 4)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_text = "ASME B31.8: ADEQUATE" if is_ok else "REINFORCE REQUIRED"
        painter.drawText(QRectF(w - 170, 15, 150, 28), Qt.AlignmentFlag.AlignCenter, status_text)


class SubseaFlowlineJumperDialog(QDialog):
    """
    Subsea Flowline Jumper Spool & Goose-Neck Swivel Flanges Dialog (Component 1084).
    Accessible via Alt+Shift+O or Steel tab menu / catalog.
    """
    component_modified = Signal(dict)
    jumper_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SubseaFlowlineJumperParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Flowline Jumper Spool & Goose-Neck Swivel Flanges (Component 1086)")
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

        self.params = params or SubseaFlowlineJumperParameters()
        self.report = SubseaFlowlineJumperEngine.calculate_design(self.params)

        self._build_ui()
        self._populate_fields(self.params)
        self._recalculate()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)

        # Header Info Bar
        hdr_layout = QHBoxLayout()
        title_lbl = QLabel("Subsea Flowline Jumper Spool & Goose-Neck Swivel Flanges (Component 1084)")
        title_lbl.setStyleSheet("font-size: 13pt; font-weight: bold; color: #38bdf8;")
        hdr_layout.addWidget(title_lbl)
        hdr_layout.addStretch()

        self.lbl_status = QLabel("Status: ASME B31.8 ADEQUATE")
        self.lbl_status.setStyleSheet("font-weight: bold; color: #22c55e;")
        hdr_layout.addWidget(self.lbl_status)
        main_layout.addLayout(hdr_layout)

        # Body
        body_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_tab_geometry(), "Jumper Geometry")
        self.tabs.addTab(self._build_tab_pipe_pressure(), "Pipe & Pressures")
        self.tabs.addTab(self._build_tab_thermal_hub_viv(), "Thermal, Hub & VIV")
        body_layout.addWidget(self.tabs, stretch=4)

        # Right Preview Area
        right_panel = QVBoxLayout()
        preview_group = QGroupBox("2D Elevation CAD Canvas")
        preview_layout = QVBoxLayout(preview_group)
        self.preview_widget = SubseaFlowlineJumperPreviewWidget()
        preview_layout.addWidget(self.preview_widget)
        right_panel.addWidget(preview_group, stretch=3)

        # Results Group
        results_group = QGroupBox("ASME B31.8 & API RP 1111 Verification Results")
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

        grp = QGroupBox("Spool Geometry & Configuration")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Configuration Pattern:"), 0, 0)
        self.cmb_config = QComboBox()
        self.cmb_config.addItems([e.value for e in JumperConfigurationType])
        self.cmb_config.currentIndexChanged.connect(self._recalculate)
        grid.addWidget(self.cmb_config, 0, 1)

        grid.addWidget(QLabel("Hub Span Distance (m):"), 1, 0)
        self.spn_span = QDoubleSpinBox()
        self.spn_span.setRange(8.0, 80.0)
        self.spn_span.setSingleStep(2.0)
        self.spn_span.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_span, 1, 1)

        grid.addWidget(QLabel("Jumper Height Rise (m):"), 2, 0)
        self.spn_height = QDoubleSpinBox()
        self.spn_height.setRange(2.0, 15.0)
        self.spn_height.setSingleStep(0.5)
        self.spn_height.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_height, 2, 1)

        grid.addWidget(QLabel("Offset Routing Width (m):"), 3, 0)
        self.spn_offset = QDoubleSpinBox()
        self.spn_offset.setRange(0.0, 15.0)
        self.spn_offset.setSingleStep(1.0)
        self.spn_offset.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_offset, 3, 1)

        grid.addWidget(QLabel("Induction Bend Radius Factor:"), 4, 0)
        self.spn_bend_r = QDoubleSpinBox()
        self.spn_bend_r.setRange(3.0, 10.0)
        self.spn_bend_r.setSingleStep(1.0)
        self.spn_bend_r.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_bend_r, 4, 1)

        layout.addWidget(grp)
        layout.addStretch()
        return widget

    def _build_tab_pipe_pressure(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp = QGroupBox("Pipe Section, Burst & Collapse Pressures")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Pipe Outer Dia (mm):"), 0, 0)
        self.spn_pipe_dia = QDoubleSpinBox()
        self.spn_pipe_dia.setRange(100.0, 800.0)
        self.spn_pipe_dia.setSingleStep(25.4)
        self.spn_pipe_dia.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pipe_dia, 0, 1)

        grid.addWidget(QLabel("Pipe Wall Thk (mm):"), 1, 0)
        self.spn_pipe_thk = QDoubleSpinBox()
        self.spn_pipe_thk.setRange(6.0, 50.0)
        self.spn_pipe_thk.setSingleStep(1.0)
        self.spn_pipe_thk.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pipe_thk, 1, 1)

        grid.addWidget(QLabel("Corrosion Allowance (mm):"), 2, 0)
        self.spn_ca = QDoubleSpinBox()
        self.spn_ca.setRange(0.0, 10.0)
        self.spn_ca.setSingleStep(0.5)
        self.spn_ca.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_ca, 2, 1)

        grid.addWidget(QLabel("Internal Design Pressure (MPa):"), 3, 0)
        self.spn_p_int = QDoubleSpinBox()
        self.spn_p_int.setRange(5.0, 100.0)
        self.spn_p_int.setSingleStep(5.0)
        self.spn_p_int.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_p_int, 3, 1)

        grid.addWidget(QLabel("Water Depth (m):"), 4, 0)
        self.spn_water_depth = QDoubleSpinBox()
        self.spn_water_depth.setRange(50.0, 4000.0)
        self.spn_water_depth.setSingleStep(100.0)
        self.spn_water_depth.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_water_depth, 4, 1)

        layout.addWidget(grp)
        layout.addStretch()
        return widget

    def _build_tab_thermal_hub_viv(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp = QGroupBox("Thermal Conditions, Hub Loads & VIV Strakes")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Design Temperature (C):"), 0, 0)
        self.spn_temp_fluid = QDoubleSpinBox()
        self.spn_temp_fluid.setRange(20.0, 200.0)
        self.spn_temp_fluid.setSingleStep(5.0)
        self.spn_temp_fluid.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_temp_fluid, 0, 1)

        grid.addWidget(QLabel("Ambient Seawater Temp (C):"), 1, 0)
        self.spn_temp_sea = QDoubleSpinBox()
        self.spn_temp_sea.setRange(0.0, 30.0)
        self.spn_temp_sea.setSingleStep(1.0)
        self.spn_temp_sea.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_temp_sea, 1, 1)

        grid.addWidget(QLabel("Hub Allowable Moment (kNm):"), 2, 0)
        self.spn_hub_moment = QDoubleSpinBox()
        self.spn_hub_moment.setRange(50.0, 1500.0)
        self.spn_hub_moment.setSingleStep(25.0)
        self.spn_hub_moment.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_hub_moment, 2, 1)

        grid.addWidget(QLabel("ROV Grab Bars Count:"), 3, 0)
        self.spn_rov_bars = QSpinBox()
        self.spn_rov_bars.setRange(2, 8)
        self.spn_rov_bars.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_rov_bars, 3, 1)

        grid.addWidget(QLabel("VIV Strakes Coverage (%):"), 4, 0)
        self.spn_viv_cov = QDoubleSpinBox()
        self.spn_viv_cov.setRange(0.0, 100.0)
        self.spn_viv_cov.setSingleStep(10.0)
        self.spn_viv_cov.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_viv_cov, 4, 1)

        grid.addWidget(QLabel("Bottom Current Velocity (m/s):"), 5, 0)
        self.spn_current_v = QDoubleSpinBox()
        self.spn_current_v.setRange(0.1, 4.0)
        self.spn_current_v.setSingleStep(0.1)
        self.spn_current_v.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_current_v, 5, 1)

        grid.addWidget(QLabel("Steel Grade:"), 6, 0)
        self.txt_grade = QLineEdit("API 5L X65 / DNV SAWL 450")
        grid.addWidget(self.txt_grade, 6, 1)

        grid.addWidget(QLabel("Pipe Yield SMYS (MPa):"), 7, 0)
        self.spn_pipe_fy = QDoubleSpinBox()
        self.spn_pipe_fy.setRange(250.0, 690.0)
        self.spn_pipe_fy.setSingleStep(10.0)
        self.spn_pipe_fy.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pipe_fy, 7, 1)

        layout.addWidget(grp)
        layout.addStretch()
        return widget

    def _populate_fields(self, p: SubseaFlowlineJumperParameters):
        self.cmb_config.setCurrentText(p.configuration.value)
        self.spn_span.setValue(p.span_length_m)
        self.spn_height.setValue(p.jumper_height_m)
        self.spn_offset.setValue(p.offset_width_m)
        self.spn_bend_r.setValue(p.bend_radius_factor)
        self.spn_pipe_dia.setValue(p.pipe_outer_dia_mm)
        self.spn_pipe_thk.setValue(p.pipe_wall_thk_mm)
        self.spn_ca.setValue(p.corrosion_allowance_mm)
        self.spn_p_int.setValue(p.design_pressure_mpa)
        self.spn_water_depth.setValue(p.water_depth_m)
        self.spn_temp_fluid.setValue(p.design_temperature_c)
        self.spn_temp_sea.setValue(p.ambient_seawater_temp_c)
        self.spn_hub_moment.setValue(p.hub_allowable_moment_knm)
        self.spn_rov_bars.setValue(p.num_rov_grab_bars)
        self.spn_viv_cov.setValue(p.viv_suppression_coverage_percent)
        self.spn_current_v.setValue(p.seabed_current_velocity_ms)
        self.txt_grade.setText(p.steel_grade)
        self.spn_pipe_fy.setValue(p.yield_strength_mpa)

    def _read_params_from_ui(self) -> SubseaFlowlineJumperParameters:
        return SubseaFlowlineJumperParameters(
            configuration=JumperConfigurationType(self.cmb_config.currentText()),
            span_length_m=self.spn_span.value(),
            jumper_height_m=self.spn_height.value(),
            offset_width_m=self.spn_offset.value(),
            bend_radius_factor=self.spn_bend_r.value(),
            pipe_outer_dia_mm=self.spn_pipe_dia.value(),
            pipe_wall_thk_mm=self.spn_pipe_thk.value(),
            corrosion_allowance_mm=self.spn_ca.value(),
            design_pressure_mpa=self.spn_p_int.value(),
            water_depth_m=self.spn_water_depth.value(),
            design_temperature_c=self.spn_temp_fluid.value(),
            ambient_seawater_temp_c=self.spn_temp_sea.value(),
            hub_allowable_moment_knm=self.spn_hub_moment.value(),
            num_rov_grab_bars=self.spn_rov_bars.value(),
            viv_suppression_coverage_percent=self.spn_viv_cov.value(),
            seabed_current_velocity_ms=self.spn_current_v.value(),
            steel_grade=self.txt_grade.text(),
            yield_strength_mpa=self.spn_pipe_fy.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = SubseaFlowlineJumperEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        res_txt = (
            f"=== ASME B31.8 / API RP 1111 SUBSEA JUMPER VERIFICATION ===\n"
            f"Spool Routing:     Span = {self.params.span_length_m:.1f} m | Height = {self.params.jumper_height_m:.1f} m | Bend R = {self.params.bend_radius_factor * self.params.pipe_outer_dia_mm:.0f} mm\n"
            f"ASME B31.8 Burst:  P_int = {self.report.internal_design_pressure_mpa:.1f} MPa -> Hoop Stress = {self.report.hoop_stress_mpa:.1f} MPa vs Allowable {self.report.allowable_hoop_stress_mpa:.1f} MPa (util={self.report.hoop_stress_utilization:.2f})\n"
            f"API RP 1111 Hydr:  P_ext = {self.report.external_hydrostatic_pressure_mpa:.1f} MPa vs Collapse Cap {self.report.collapse_resistance_pressure_mpa:.1f} MPa (util={self.report.collapse_utilization:.2f})\n"
            f"Thermal Flexure:   dT = {self.report.temperature_differential_c:.1f} C -> dL = {self.report.free_thermal_expansion_mm:.1f} mm | Thermal Stress = {self.report.thermal_bending_stress_mpa:.1f} MPa (util={self.report.thermal_expansion_utilization:.2f})\n"
            f"Combined Stress:   Von Mises = {self.report.combined_von_mises_stress_mpa:.1f} MPa vs Allowable {self.report.allowable_combined_stress_mpa:.1f} MPa (util={self.report.combined_stress_utilization:.2f})\n"
            f"Tie-In Collet Hub: Bending M = {self.report.hub_reaction_moment_knm:.1f} kNm vs Capacity {self.report.hub_moment_capacity_knm:.1f} kNm (util={self.report.hub_moment_utilization:.2f})\n"
            f"DNV-RP-F105 VIV:   V_r = {self.report.reduced_velocity_vr:.2f} | Strakes = {self.params.viv_suppression_coverage_percent:.0f}% -> Lock-In: {'ALERT' if self.report.viv_lockin_susceptible else 'SUPPRESSED'}\n"
            f"OVERALL STATUS:    {self.report.design_status}\n"
        )
        self.lbl_results.setText(res_txt)
        status_color = "#22c55e" if self.report.design_status == "ADEQUATE" else "#ef4444"
        self.lbl_status.setStyleSheet(f"color: {status_color}; font-weight: bold;")
        self.lbl_status.setText(f"Status: {self.report.design_status} | Hoop Util: {self.report.hoop_stress_utilization:.2f} | Von Mises Util: {self.report.combined_stress_utilization:.2f}")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "SUBSEA_FLOWLINE_JUMPER_1086", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.jumper_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "SUBSEA_FLOWLINE_JUMPER_1086", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.jumper_applied.emit(data)
