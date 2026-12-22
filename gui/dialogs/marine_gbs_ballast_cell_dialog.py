"""
gui/dialogs/marine_gbs_ballast_cell_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Marine Gravity Base Structure (GBS) Caisson Ballast Cell & Diaphragm
(Tekla Component 1067).
Shortcut: Ctrl+Shift+0.
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.marine_gbs_ballast_cell_engine import (
    MarineGbsBallastCellParameters, MarineGbsBallastCellReport,
    MarineGbsBallastCellEngine, GbsCellGeometry
)


class MarineGbsBallastCellPreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Marine GBS Ballast Cell 1067."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = MarineGbsBallastCellParameters()
        self.engine = MarineGbsBallastCellEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: MarineGbsBallastCellParameters, report: MarineGbsBallastCellReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Marine Water Column & Seabed
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        seabed_y = int(h * 0.82)
        painter.fillRect(0, seabed_y, w, h - seabed_y, QColor("#1e293b"))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, seabed_y, w, seabed_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, seabed_y + 15, f"Seabed Bedding at Keel (Depth = {self.params.water_depth_m:.0f}m)")

        cx = w * 0.48
        scale = min(w / 28000.0, h / 32000.0)

        cell_dia_px = max(110.0, min(220.0, self.params.cell_diameter_mm * scale))
        cell_h_px = max(110.0, min(180.0, self.params.cell_height_mm * scale))
        cell_top_y = seabed_y - cell_h_px

        # 1. Seabed Penetration Cutting Skirt
        skirt_d_px = max(8.0, min(20.0, self.params.skirt_depth_mm * scale * 2.5))
        painter.setPen(QPen(QColor("#0f172a"), 2))
        painter.setBrush(QBrush(QColor("#020617")))
        painter.drawRect(QRectF(cx - cell_dia_px*0.5, seabed_y, cell_dia_px, skirt_d_px))

        # 2. Outer Concrete / Composite Shell Wall
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(cx - cell_dia_px*0.5, cell_top_y, cell_dia_px, cell_h_px))

        # Inner ballast quadrant chamber
        wall_t_px = max(6.0, min(14.0, self.params.composite_wall_thk_mm * scale * 5.0))
        painter.setPen(QPen(QColor("#64748b"), 1))
        painter.setBrush(QBrush(QColor("#1e293b")))
        inner_w = cell_dia_px - 2.0 * wall_t_px
        painter.drawRect(QRectF(cx - inner_w*0.5, cell_top_y + 8, inner_w, cell_h_px - 8))

        # 3. Cruciform Center Bulkhead Diaphragm (Vertical Divider)
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.drawLine(int(cx), int(cell_top_y), int(cx), int(seabed_y))

        # Ballast slurry pattern in left quadrant
        painter.setBrush(QBrush(QColor(180, 83, 9, 80)))  # Amber Baryte Slurry
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(QRectF(cx - inner_w*0.5, cell_top_y + cell_h_px*0.25, inner_w*0.5, cell_h_px*0.75 - 2))

        # 4. Ring Stiffeners (Horizontal Ribs)
        painter.setPen(QPen(QColor("#2563eb"), 2))
        ring_count = 5
        for r_i in range(1, ring_count):
            ry = cell_top_y + (cell_h_px / ring_count) * r_i
            painter.drawLine(int(cx - cell_dia_px*0.5), int(ry), int(cx + cell_dia_px*0.5), int(ry))

        # 5. Top Dome Transition Girder
        painter.setPen(QPen(QColor("#1d4ed8"), 2))
        painter.setBrush(QBrush(QColor("#1e40af")))
        painter.drawRoundedRect(QRectF(cx - cell_dia_px*0.52, cell_top_y - 6, cell_dia_px*1.04, 10), 2, 2)

        # 6. J-Tube Caisson Penetration Sleeve
        jt_x = cx + cell_dia_px * 0.28
        painter.setPen(QPen(QColor("#0d9488"), 3))
        painter.drawLine(int(jt_x), int(cell_top_y - 12), int(jt_x), int(seabed_y + 10))

        # 7. Ballast Header Slurry Pipe Ring
        painter.setPen(QPen(QColor("#ea580c"), 3))
        pipe_y = seabed_y - cell_h_px * 0.15
        painter.drawLine(int(cx - inner_w*0.4), int(pipe_y), int(cx + inner_w*0.4), int(pipe_y))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "MARINE GBS CAISSON BALLAST CELL & DIAPHRAGM (1067)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Cell Dia={self.params.cell_diameter_mm:.0f}mm | H={self.params.cell_height_mm:.0f}mm | Hydrostatic Head: {self.report.hydrostatic_pressure_kpa:.0f} kPa")

        # Status badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 110, 10, 98, 26), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 100, 27, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class MarineGbsBallastCellDialog(QDialog):
    """Full-featured Tekla-parity modal dialog for Marine GBS Ballast Cell 1067."""

    gbs_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[MarineGbsBallastCellParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Marine GBS Caisson Ballast Cell & Diaphragm (1067) [Ctrl+Shift+0]")
        self.resize(880, 680)

        self.params = params or MarineGbsBallastCellParameters()
        self.engine = MarineGbsBallastCellEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Top Preview Canvas
        self.preview_widget = MarineGbsBallastCellPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # Tab Widget
        self.tabs = QTabWidget(self)
        self._create_tab_shell_geometry()
        self._create_tab_bulkheads()
        self._create_tab_skirt_foundation()
        self._create_tab_piping_loads()
        main_layout.addWidget(self.tabs)

        # Results summary label
        self.lbl_results = QLabel(self)
        self.lbl_results.setStyleSheet("background-color: #0f172a; color: #f8fafc; padding: 10px; border-radius: 6px; font-family: Segoe UI;")
        main_layout.addWidget(self.lbl_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply", self)
        self.btn_apply.clicked.connect(self._apply)
        self.btn_create = QPushButton("Create 3D Elements", self)
        self.btn_create.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold;")
        self.btn_create.clicked.connect(self._create_3d)
        self.btn_close = QPushButton("Close", self)
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_create)
        btn_layout.addWidget(self.btn_close)
        main_layout.addLayout(btn_layout)

    def _create_tab_shell_geometry(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Cell Geometry:"), 0, 0)
        self.combo_geom = QComboBox()
        self.combo_geom.addItems([e.value for e in GbsCellGeometry])
        self.combo_geom.setCurrentText(self.params.cell_shape.value)
        self.combo_geom.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_geom, 0, 1)

        grid.addWidget(QLabel("Cell Diameter (mm):"), 1, 0)
        self.spin_dia = QDoubleSpinBox()
        self.spin_dia.setRange(8000.0, 40000.0)
        self.spin_dia.setValue(self.params.cell_diameter_mm)
        self.spin_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_dia, 1, 1)

        grid.addWidget(QLabel("Cell Height (mm):"), 2, 0)
        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(10000.0, 60000.0)
        self.spin_height.setValue(self.params.cell_height_mm)
        self.spin_height.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_height, 2, 1)

        grid.addWidget(QLabel("Composite Wall Thickness (mm):"), 3, 0)
        self.spin_wall_t = QDoubleSpinBox()
        self.spin_wall_t.setRange(300.0, 2000.0)
        self.spin_wall_t.setValue(self.params.composite_wall_thk_mm)
        self.spin_wall_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_wall_t, 3, 1)

        grid.addWidget(QLabel("Steel Liner Thickness (mm):"), 4, 0)
        self.spin_liner_t = QDoubleSpinBox()
        self.spin_liner_t.setRange(15.0, 80.0)
        self.spin_liner_t.setValue(self.params.steel_liner_thk_mm)
        self.spin_liner_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_liner_t, 4, 1)

        grid.addWidget(QLabel("Ring Stiffener Spacing (mm):"), 5, 0)
        self.spin_ring_s = QDoubleSpinBox()
        self.spin_ring_s.setRange(1000.0, 6000.0)
        self.spin_ring_s.setValue(self.params.ring_stiffener_spacing_mm)
        self.spin_ring_s.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_ring_s, 5, 1)

        grid.setRowStretch(6, 1)
        self.tabs.addTab(tab, "Caisson Shell & Geometry")

    def _create_tab_bulkheads(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Bulkhead Thickness (mm):"), 0, 0)
        self.spin_bulk_t = QDoubleSpinBox()
        self.spin_bulk_t.setRange(15.0, 80.0)
        self.spin_bulk_t.setValue(self.params.bulkhead_thk_mm)
        self.spin_bulk_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_bulk_t, 0, 1)

        grid.addWidget(QLabel("Diaphragm Stiffener Spacing (mm):"), 1, 0)
        self.spin_bulk_s = QDoubleSpinBox()
        self.spin_bulk_s.setRange(800.0, 4000.0)
        self.spin_bulk_s.setValue(self.params.diaphragm_stiffener_spacing_mm)
        self.spin_bulk_s.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_bulk_s, 1, 1)

        grid.addWidget(QLabel("Steel Yield Strength (MPa):"), 2, 0)
        self.spin_steel_fy = QDoubleSpinBox()
        self.spin_steel_fy.setRange(250.0, 690.0)
        self.spin_steel_fy.setValue(self.params.steel_yield_mpa)
        self.spin_steel_fy.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_steel_fy, 2, 1)

        grid.addWidget(QLabel("Ballast Slurry Density (kN/m3):"), 3, 0)
        self.spin_slurry_dens = QDoubleSpinBox()
        self.spin_slurry_dens.setRange(10.0, 35.0)
        self.spin_slurry_dens.setValue(self.params.ballast_slurry_density_kn_m3)
        self.spin_slurry_dens.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_slurry_dens, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Bulkhead Diaphragms")

    def _create_tab_skirt_foundation(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Cutting Skirt Depth (mm):"), 0, 0)
        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(500.0, 5000.0)
        self.spin_skirt_d.setValue(self.params.skirt_depth_mm)
        self.spin_skirt_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_skirt_d, 0, 1)

        grid.addWidget(QLabel("Cutting Skirt Thickness (mm):"), 1, 0)
        self.spin_skirt_t = QDoubleSpinBox()
        self.spin_skirt_t.setRange(15.0, 60.0)
        self.spin_skirt_t.setValue(self.params.skirt_thk_mm)
        self.spin_skirt_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_skirt_t, 1, 1)

        grid.addWidget(QLabel("Ballasted Deadweight (kN):"), 2, 0)
        self.spin_ballast_w = QDoubleSpinBox()
        self.spin_ballast_w.setRange(10000.0, 300000.0)
        self.spin_ballast_w.setValue(self.params.ballasted_weight_kn)
        self.spin_ballast_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_ballast_w, 2, 1)

        grid.addWidget(QLabel("Bottom Shear Keys Count:"), 3, 0)
        self.spin_keys = QDoubleSpinBox()
        self.spin_keys.setRange(4, 48)
        self.spin_keys.setDecimals(0)
        self.spin_keys.setValue(self.params.shear_key_count)
        self.spin_keys.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_keys, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Cutting Skirt & Keel")

    def _create_tab_piping_loads(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Water Depth at Keel (m):"), 0, 0)
        self.spin_depth = QDoubleSpinBox()
        self.spin_depth.setRange(10.0, 250.0)
        self.spin_depth.setValue(self.params.water_depth_m)
        self.spin_depth.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_depth, 0, 1)

        grid.addWidget(QLabel("Ballast Pipe OD (mm):"), 1, 0)
        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(200.0, 1000.0)
        self.spin_pipe_od.setValue(self.params.ballast_pipe_od_mm)
        self.spin_pipe_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pipe_od, 1, 1)

        grid.addWidget(QLabel("Ballast Pump Pressure (MPa):"), 2, 0)
        self.spin_pump_p = QDoubleSpinBox()
        self.spin_pump_p.setRange(0.5, 10.0)
        self.spin_pump_p.setValue(self.params.ballast_pump_pressure_mpa)
        self.spin_pump_p.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pump_p, 2, 1)

        grid.addWidget(QLabel("J-Tube Sleeve OD (mm):"), 3, 0)
        self.spin_jt_od = QDoubleSpinBox()
        self.spin_jt_od.setRange(300.0, 1200.0)
        self.spin_jt_od.setValue(self.params.j_tube_sleeve_od_mm)
        self.spin_jt_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_jt_od, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Piping & Hydrostatic")

    def _update_params(self):
        self.params.cell_shape = GbsCellGeometry(self.combo_geom.currentText())
        self.params.cell_diameter_mm = self.spin_dia.value()
        self.params.cell_height_mm = self.spin_height.value()
        self.params.composite_wall_thk_mm = self.spin_wall_t.value()
        self.params.steel_liner_thk_mm = self.spin_liner_t.value()
        self.params.ring_stiffener_spacing_mm = self.spin_ring_s.value()

        self.params.bulkhead_thk_mm = self.spin_bulk_t.value()
        self.params.diaphragm_stiffener_spacing_mm = self.spin_bulk_s.value()
        self.params.steel_yield_mpa = self.spin_steel_fy.value()
        self.params.ballast_slurry_density_kn_m3 = self.spin_slurry_dens.value()

        self.params.skirt_depth_mm = self.spin_skirt_d.value()
        self.params.skirt_thk_mm = self.spin_skirt_t.value()
        self.params.ballasted_weight_kn = self.spin_ballast_w.value()
        self.params.shear_key_count = int(self.spin_keys.value())

        self.params.water_depth_m = self.spin_depth.value()
        self.params.ballast_pipe_od_mm = self.spin_pipe_od.value()
        self.params.ballast_pump_pressure_mpa = self.spin_pump_p.value()
        self.params.j_tube_sleeve_od_mm = self.spin_jt_od.value()

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.status == "PASS" else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color}; font-weight:bold;'>{self.report.status}</span> "
            f"(Governing: {self.report.governing_mode} | Util: {self.report.overall_utilization:.2f})<br>"
            f"* Hydrostatic Head: {self.report.hydrostatic_pressure_kpa:.1f} kPa | Shell Buckling: {self.report.shell_hoop_stress_mpa:.1f} MPa (Util: {self.report.shell_buckling_utilization:.2f})<br>"
            f"* Bulkhead Flexure: {self.report.bulkhead_bending_stress_mpa:.1f} MPa (Util: {self.report.bulkhead_utilization:.2f}) | Skirt Tip: {self.report.skirt_tip_stress_mpa:.1f} MPa (Util: {self.report.skirt_utilization:.2f})<br>"
            f"* J-Tube Waterstop: {self.report.j_tube_seal_pressure_kpa:.0f} kPa (Util: {self.report.j_tube_seal_utilization:.2f}) | Ballast Pipe: {self.report.ballast_pipe_hoop_stress_mpa:.1f} MPa (Util: {self.report.ballast_pipe_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.gbs_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
