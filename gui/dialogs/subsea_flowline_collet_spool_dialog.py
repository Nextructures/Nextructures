"""
gui/dialogs/subsea_flowline_collet_spool_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Subsea Pipeline Tie-In Flowline Goose-Neck Swivel Spool & Collet Hub Termination
(Tekla Component 1078).
Shortcut: Alt+Shift+7.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.subsea_flowline_collet_spool_engine import (
    SubseaFlowlineColletSpoolParameters, SubseaFlowlineColletSpoolReport,
    SubseaFlowlineColletSpoolEngine, SpoolGeometryType, ColletConnectorSize
)


class SubseaFlowlineColletSpoolPreviewWidget(QFrame):
    """Live 2D CAD elevation & isometric projection canvas for Subsea Collet Spool."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = SubseaFlowlineColletSpoolParameters()
        self.engine = SubseaFlowlineColletSpoolEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: SubseaFlowlineColletSpoolParameters, report: SubseaFlowlineColletSpoolReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deepwater Seabed Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        seabed_y = int(h * 0.78)
        painter.fillRect(0, seabed_y, w, h - seabed_y, QColor("#1e293b"))
        painter.setPen(QPen(QColor("#475569"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, seabed_y, w, seabed_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, seabed_y + 14, f"Seabed Bathymetry Plane | Depth: {self.params.water_depth_m:.0f}m")

        # Geometry scaling
        pipe_r = max(4.0, min(12.0, self.params.nominal_pipe_od_mm / 45.0))
        origin_x = 45.0
        h_rise_px = min(110.0, max(50.0, self.params.gooseneck_height_m * 18.0))
        hub_y = seabed_y - h_rise_px
        l_main_px = min(220.0, max(120.0, self.params.main_span_length_m * 6.5))
        l_off_px = min(75.0, max(35.0, self.params.offset_leg_length_m * 6.0))

        # 1. Vertical Collet Connector Hub & Guide Funnel
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor("#f59e0b")))
        hub_rect = QRectF(origin_x - 14.0, hub_y - 25.0, 28.0, 25.0)
        painter.drawRect(hub_rect)
        # Funnel cone
        funnel_path = QPainterPath()
        funnel_path.moveTo(origin_x - 22.0, hub_y - 35.0)
        funnel_path.lineTo(origin_x + 22.0, hub_y - 35.0)
        funnel_path.lineTo(origin_x + 14.0, hub_y - 15.0)
        funnel_path.lineTo(origin_x - 14.0, hub_y - 15.0)
        funnel_path.closeSubpath()
        painter.setBrush(QBrush(QColor(234, 179, 8, 160)))
        painter.drawPath(funnel_path)

        # 2. Goose-Neck Dropper Leg & 3D Bends
        painter.setPen(QPen(QColor("#0284c7"), int(pipe_r * 2), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        spool_path = QPainterPath()
        spool_path.moveTo(origin_x, hub_y)
        # Gooseneck vertical riser
        spool_path.lineTo(origin_x, seabed_y - 20.0)
        # 45-deg drop to seabed
        spool_path.lineTo(origin_x + 30.0, seabed_y - 8.0)
        # Main horizontal span
        spool_path.lineTo(origin_x + 30.0 + l_main_px, seabed_y - 8.0)
        # 3D isometric offset leg
        spool_path.lineTo(origin_x + 30.0 + l_main_px + l_off_px * 0.7, seabed_y - 8.0 - l_off_px * 0.4)
        painter.drawPath(spool_path)

        # 3. Rotating Swivel Flange Assembly
        swivel_x = origin_x + 30.0 + l_main_px + l_off_px * 0.7
        swivel_y = seabed_y - 8.0 - l_off_px * 0.4
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawEllipse(QRectF(swivel_x - 8.0, swivel_y - 14.0, 16.0, 28.0))

        # 4. Sacrificial Zinc Anodes
        painter.setPen(QPen(QColor("#cbd5e1"), 1))
        painter.setBrush(QBrush(QColor("#94a3b8")))
        anode1_x = origin_x + 30.0 + l_main_px * 0.35
        anode2_x = origin_x + 30.0 + l_main_px * 0.70
        painter.drawRect(QRectF(anode1_x - 10.0, seabed_y - 8.0 - pipe_r - 4.0, 20.0, pipe_r * 2 + 8.0))
        painter.drawRect(QRectF(anode2_x - 10.0, seabed_y - 8.0 - pipe_r - 4.0, 20.0, pipe_r * 2 + 8.0))

        # 5. ROV Handle & Seabed Cradle
        cradle_x = origin_x + 30.0 + l_main_px * 0.5
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor("#059669")))
        painter.drawRect(QRectF(cradle_x - 15.0, seabed_y - 8.0, 30.0, 10.0))

        # Annotations & Status Box
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, f"Subsea Flowline Collet Spool: {self.params.nominal_pipe_od_mm:.1f}mm OD x {self.params.pipe_wall_thk_mm:.1f}mm")
        
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#e2e8f0"))
        painter.drawText(15, 40, f"Design Pressure: {self.params.design_pressure_mpa:.1f} MPa ({self.params.design_pressure_mpa*10:.0f} bar) | Ext: {self.report.external_hydrostatic_pressure_mpa:.1f} MPa")
        painter.drawText(15, 55, f"Burst Util: {self.report.burst_utilization:.2f} | Collapse Util: {self.report.collapse_utilization:.2f} | Hub Stress Util: {self.report.hub_stress_utilization:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.is_adequate else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        badge_rect = QRectF(w - 180, 10, 165, 30)
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        badge_txt = "ADEQUATE" if self.report.is_adequate else "OVERSTRESSED"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"Status: {badge_txt}")


class SubseaFlowlineColletSpoolDialog(QDialog):
    """
    Subsea Pipeline Tie-In Flowline Goose-Neck Swivel Spool & Collet Hub Dialog (Tekla Component 1078).
    Shortcut: Alt+Shift+7.
    """
    spool_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SubseaFlowlineColletSpoolParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Flowline Goose-Neck Swivel Spool & Collet Hub (1078)")
        self.resize(780, 520)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #1e293b; }
            QTabBar::tab { background: #0f172a; color: #94a3b8; padding: 6px 14px; border: 1px solid #334155; }
            QTabBar::tab:selected { background: #1e293b; color: #38bdf8; font-weight: bold; }
            QLabel { color: #f8fafc; font-size: 11px; }
            QDoubleSpinBox, QComboBox { background-color: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 4px; padding: 3px; }
            QPushButton { background-color: #0284c7; color: white; border-radius: 4px; padding: 6px 14px; font-weight: bold; }
            QPushButton:hover { background-color: #0369a1; }
        """)

        self.params = params or SubseaFlowlineColletSpoolParameters()
        self.engine = SubseaFlowlineColletSpoolEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Header
        header = QLabel("Subsea Pipeline Goose-Neck Spool & Vertical Collet Hub (Tekla Component 1078)\n"
                        "Compliant with ASME B31.8 Ch VIII, API RP 1111, & DNV-ST-F101 [Alt+Shift+7]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        # Content: Left Tabs + Right Preview
        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_geometry_tab()
        self._create_operating_tab()
        self._create_termination_tab()
        content_layout.addWidget(self.tabs, stretch=3)

        self.preview_widget = SubseaFlowlineColletSpoolPreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=4)
        main_layout.addLayout(content_layout)

        # Results Summary Banner
        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_modify = QPushButton("Modify")
        btn_apply = QPushButton("Apply")
        btn_create = QPushButton("Create 3D")
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setStyleSheet("background-color: #475569;")

        btn_modify.clicked.connect(self._update_calculation)
        btn_apply.clicked.connect(self._apply)
        btn_create.clicked.connect(self._create_3d)
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(btn_modify)
        btn_layout.addWidget(btn_apply)
        btn_layout.addWidget(btn_create)
        btn_layout.addWidget(btn_cancel)
        main_layout.addLayout(btn_layout)

    def _create_geometry_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Spool Geometry:"), 0, 0)
        self.combo_type = QComboBox()
        self.combo_type.addItems([e.value for e in SpoolGeometryType])
        self.combo_type.setCurrentText(self.params.spool_type.value)
        self.combo_type.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_type, 0, 1)

        grid.addWidget(QLabel("Nominal Pipe OD (mm):"), 1, 0)
        self.spin_od = QDoubleSpinBox()
        self.spin_od.setRange(150.0, 1200.0)
        self.spin_od.setValue(self.params.nominal_pipe_od_mm)
        self.spin_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_od, 1, 1)

        grid.addWidget(QLabel("Pipe Wall Thickness (mm):"), 2, 0)
        self.spin_thk = QDoubleSpinBox()
        self.spin_thk.setRange(10.0, 80.0)
        self.spin_thk.setValue(self.params.pipe_wall_thk_mm)
        self.spin_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_thk, 2, 1)

        grid.addWidget(QLabel("Main Span Length (m):"), 3, 0)
        self.spin_main_span = QDoubleSpinBox()
        self.spin_main_span.setRange(5.0, 60.0)
        self.spin_main_span.setValue(self.params.main_span_length_m)
        self.spin_main_span.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_main_span, 3, 1)

        grid.addWidget(QLabel("Offset Leg Length (m):"), 4, 0)
        self.spin_offset_leg = QDoubleSpinBox()
        self.spin_offset_leg.setRange(2.0, 30.0)
        self.spin_offset_leg.setValue(self.params.offset_leg_length_m)
        self.spin_offset_leg.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_offset_leg, 4, 1)

        grid.addWidget(QLabel("Goose-Neck Height (m):"), 5, 0)
        self.spin_gn_h = QDoubleSpinBox()
        self.spin_gn_h.setRange(1.5, 12.0)
        self.spin_gn_h.setValue(self.params.gooseneck_height_m)
        self.spin_gn_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_gn_h, 5, 1)

        grid.setRowStretch(6, 1)
        self.tabs.addTab(tab, "Geometry")

    def _create_operating_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Water Depth (m):"), 0, 0)
        self.spin_depth = QDoubleSpinBox()
        self.spin_depth.setRange(50.0, 4000.0)
        self.spin_depth.setValue(self.params.water_depth_m)
        self.spin_depth.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_depth, 0, 1)

        grid.addWidget(QLabel("Design Pressure (MPa):"), 1, 0)
        self.spin_press = QDoubleSpinBox()
        self.spin_press.setRange(5.0, 100.0)
        self.spin_press.setValue(self.params.design_pressure_mpa)
        self.spin_press.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_press, 1, 1)

        grid.addWidget(QLabel("Operating Temp (\u00b0C):"), 2, 0)
        self.spin_temp = QDoubleSpinBox()
        self.spin_temp.setRange(10.0, 150.0)
        self.spin_temp.setValue(self.params.operating_temp_c)
        self.spin_temp.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_temp, 2, 1)

        grid.addWidget(QLabel("Bottom Current (m/s):"), 3, 0)
        self.spin_curr = QDoubleSpinBox()
        self.spin_curr.setRange(0.1, 4.0)
        self.spin_curr.setSingleStep(0.05)
        self.spin_curr.setValue(self.params.bottom_current_speed_ms)
        self.spin_curr.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_curr, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Operating & Environment")

    def _create_termination_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Collet Connector Hub:"), 0, 0)
        self.combo_hub = QComboBox()
        self.combo_hub.addItems([e.value for e in ColletConnectorSize])
        self.combo_hub.setCurrentText(self.params.hub_size.value)
        self.combo_hub.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_hub, 0, 1)

        grid.addWidget(QLabel("Hub Profile OD (mm):"), 1, 0)
        self.spin_hub_od = QDoubleSpinBox()
        self.spin_hub_od.setRange(400.0, 1400.0)
        self.spin_hub_od.setValue(self.params.hub_outer_dia_mm)
        self.spin_hub_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_hub_od, 1, 1)

        grid.addWidget(QLabel("Swivel Stud Size (mm):"), 2, 0)
        self.spin_swivel_bolt = QDoubleSpinBox()
        self.spin_swivel_bolt.setRange(24.0, 72.0)
        self.spin_swivel_bolt.setValue(self.params.swivel_bolt_size_mm)
        self.spin_swivel_bolt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_swivel_bolt, 2, 1)

        grid.setRowStretch(3, 1)
        self.tabs.addTab(tab, "Termination & Swivel")

    def _update_params(self):
        self.params.spool_type = SpoolGeometryType(self.combo_type.currentText())
        self.params.hub_size = ColletConnectorSize(self.combo_hub.currentText())
        self.params.nominal_pipe_od_mm = self.spin_od.value()
        self.params.pipe_wall_thk_mm = self.spin_thk.value()
        self.params.main_span_length_m = self.spin_main_span.value()
        self.params.offset_leg_length_m = self.spin_offset_leg.value()
        self.params.gooseneck_height_m = self.spin_gn_h.value()
        self.params.water_depth_m = self.spin_depth.value()
        self.params.design_pressure_mpa = self.spin_press.value()
        self.params.operating_temp_c = self.spin_temp.value()
        self.params.bottom_current_speed_ms = self.spin_curr.value()
        self.params.hub_outer_dia_mm = self.spin_hub_od.value()
        self.params.swivel_bolt_size_mm = self.spin_swivel_bolt.value()
        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Net Burst: {self.report.net_burst_pressure_mpa:.1f} MPa (Req Wall: {self.report.required_burst_wall_mm:.1f}mm, Util: {self.report.burst_utilization:.2f})<br>"
            f"* Collapse Resistance: {self.report.collapse_resistance_mpa:.1f} MPa (Util: {self.report.collapse_utilization:.2f}) | Thermal Stroke: {self.report.thermal_expansion_stroke_mm:.1f}mm<br>"
            f"* Hub Bending Stress: {self.report.hub_bending_stress_mpa:.1f} MPa / {self.report.allowable_hub_stress_mpa:.1f} MPa (Util: {self.report.hub_stress_utilization:.2f}) | VIV Safe: {self.report.viv_lockin_safe}"
        )

    def _apply(self):
        self._update_calculation()
        self.spool_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
