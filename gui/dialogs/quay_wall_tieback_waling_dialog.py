"""
gui/dialogs/quay_wall_tieback_waling_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Harbor Quay Wall Tie-Back Rod, Waling Beam & Deadman Anchor
(Tekla Macro S58).
Shortcut: Ctrl+Shift+7.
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

from core.quay_wall_tieback_waling_engine import (
    QuayWallTiebackWalingParameters, QuayWallTiebackWalingReport,
    QuayWallTiebackWalingEngine, WalingProfileType
)


class QuayWallTiebackWalingPreviewWidget(QFrame):
    """Live 2D CAD cross-section preview canvas for Quay Wall Tie-Back System S58."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = QuayWallTiebackWalingParameters()
        self.engine = QuayWallTiebackWalingEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: QuayWallTiebackWalingParameters, report: QuayWallTiebackWalingReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#081120"))

        margin_left = 65
        quay_apron_y = int(h * 0.28)
        scale = min((w - 120.0) / 28000.0, (h - 70.0) / 22000.0)

        # 1. Backfill Soil Mass (Between Sheet Pile and Deadman)
        painter.fillRect(margin_left, quay_apron_y, int(w - margin_left), int(h - quay_apron_y), QColor("#1e293b"))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(margin_left, quay_apron_y, w, quay_apron_y)
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(margin_left + 15, quay_apron_y - 6, "Quayside Pavement Apron (+0.00m)")

        # Harbor Basin Water on left of sheet pile
        water_y = quay_apron_y + 25
        painter.fillRect(0, water_y, margin_left, int(h - water_y), QColor(14, 165, 233, 40))
        painter.setPen(QPen(QColor("#0ea5e9"), 1, Qt.PenStyle.SolidLine))
        painter.drawLine(0, water_y, margin_left, water_y)
        painter.drawText(10, water_y - 4, "Harbor Basin")

        # 2. Front Steel Sheet Pile Retaining Wall
        sp_h_px = max(120.0, min(180.0, self.params.sheet_pile_depth_m * 1000.0 * scale))
        painter.setPen(QPen(QColor("#475569"), 3))
        painter.drawLine(margin_left, quay_apron_y - 10, margin_left, int(quay_apron_y + sp_h_px))

        # Sheet pile interlocking corrugation ticks
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        for y_tick in range(int(quay_apron_y), int(quay_apron_y + sp_h_px), 16):
            painter.drawLine(margin_left - 4, y_tick, margin_left, y_tick + 8)

        # 3. Waling Beam (Continuous Twin Channels mounted to rear of sheet pile)
        waling_y = quay_apron_y + int(self.params.waling_elevation_m * 1000.0 * scale)
        waling_w_px = 14.0
        waling_h_px = 24.0
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.drawRect(QRectF(margin_left + 2, waling_y - waling_h_px * 0.5, waling_w_px, waling_h_px))

        # Bearing Plate & Spherical Washer
        brg_t_px = 6.0
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRect(QRectF(margin_left + 2 + waling_w_px, waling_y - 18, brg_t_px, 36))

        # 4. Tie-Back Anchor Rod running horizontally to deadman
        rod_len_px = max(160.0, min(260.0, self.params.tie_rod_length_m * 1000.0 * scale))
        deadman_x = margin_left + int(rod_len_px)
        deadman_y = waling_y + int(rod_len_px * math.tan(math.radians(self.params.inclination_angle_deg)))

        painter.setPen(QPen(QColor("#38bdf8"), 3))
        painter.drawLine(margin_left + 2 + waling_w_px + brg_t_px, waling_y, deadman_x, deadman_y)

        # Turnbuckle sleeve
        tb_x = margin_left + 2 + waling_w_px + brg_t_px + int(rod_len_px * 0.5)
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor("#ea580c")))
        painter.drawRect(QRectF(tb_x - 8, waling_y - 4, 16, 8))

        # 5. Deadman Anchor Wall (Sheet Piles / Concrete Block)
        dm_h_px = max(40.0, min(80.0, self.params.deadman_wall_height_m * 1000.0 * scale))
        dm_w_px = 16.0
        painter.setPen(QPen(QColor("#cbd5e1"), 2))
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.drawRect(QRectF(deadman_x, deadman_y - dm_h_px * 0.5, dm_w_px, dm_h_px))

        # Deadman rear anchor plate & nut
        painter.setPen(QPen(QColor("#fbbf24"), 2))
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawRect(QRectF(deadman_x + dm_w_px, deadman_y - 14, 5, 28))

        # Passive Earth Pressure Wedge lines
        painter.setPen(QPen(QColor("#eab308"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(deadman_x + dm_w_px), int(deadman_y + dm_h_px * 0.5), int(deadman_x + dm_w_px + 45), int(quay_apron_y))

        # Annotations & Status
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#fbbf24"))
        painter.drawText(15, 22, f"Tie Force: {self.params.factored_tie_force_kn:.0f} kN | Rod Tension Util: {self.report.tie_rod_tension_utilization:.2f}")
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 38, f"Waling Moment Util: {self.report.waling_bending_utilization:.2f} | Brg Plate Util: {self.report.plate_bearing_utilization:.2f}")
        painter.drawText(15, 54, f"Deadman Passive FOS: {self.report.deadman_passive_fos:.2f} (req >=1.50, Util: {self.report.deadman_capacity_utilization:.2f})")

        # Adequacy Badge
        badge_rect = QRectF(w - 130, 12, 115, 24)
        badge_bg = QColor("#10b981") if self.report.is_adequate else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_bg))
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        badge_txt = "ADEQUATE" if self.report.is_adequate else "CHECK NEEDED"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"Status: {badge_txt}")


class QuayWallTiebackWalingDialog(QDialog):
    """
    Harbor Quay Wall Tie-Back Rod, Waling Beam & Deadman Anchor Dialog (Macro S58).
    Shortcut: Ctrl+Shift+7.
    """
    tieback_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[QuayWallTiebackWalingParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Harbor Quay Wall Tie-Back Rod & Waling System (S58)")
        self.resize(800, 530)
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

        self.params = params or QuayWallTiebackWalingParameters()
        self.engine = QuayWallTiebackWalingEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        header = QLabel("Harbor Quay Wall Tie-Back Rod, Waling Beam & Deadman Anchor (Macro S58)\n"
                        "Compliant with BS 6349, EAU 2020, EN 1993-5, & PIANC MarCom [Ctrl+Shift+7]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_rod_tab()
        self._create_waling_tab()
        self._create_wall_tab()
        self._create_deadman_tab()
        content_layout.addWidget(self.tabs, stretch=1)

        self.preview_widget = QuayWallTiebackWalingPreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=1)
        main_layout.addLayout(content_layout)

        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_apply = QPushButton("Apply (Ctrl+Shift+7)")
        btn_apply.clicked.connect(self._apply)
        btn_layout.addWidget(btn_apply)

        btn_create = QPushButton("Create 3D Elements")
        btn_create.clicked.connect(self._create_3d)
        btn_layout.addWidget(btn_create)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(btn_close)

        main_layout.addLayout(btn_layout)

    def _create_rod_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Tie Rod Dia (mm):"), 0, 0)
        self.spin_rod_dia = QDoubleSpinBox()
        self.spin_rod_dia.setRange(45.0, 150.0)
        self.spin_rod_dia.setValue(self.params.tie_rod_diameter_mm)
        self.spin_rod_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_rod_dia, 0, 1)

        grid.addWidget(QLabel("Tie Rod Spacing (m):"), 1, 0)
        self.spin_spacing = QDoubleSpinBox()
        self.spin_spacing.setRange(1.0, 6.0)
        self.spin_spacing.setSingleStep(0.2)
        self.spin_spacing.setValue(self.params.tie_rod_spacing_m)
        self.spin_spacing.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_spacing, 1, 1)

        grid.addWidget(QLabel("Tie Rod Length (m):"), 2, 0)
        self.spin_rod_len = QDoubleSpinBox()
        self.spin_rod_len.setRange(8.0, 50.0)
        self.spin_rod_len.setValue(self.params.tie_rod_length_m)
        self.spin_rod_len.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_rod_len, 2, 1)

        grid.addWidget(QLabel("Factored Tie Force (kN):"), 3, 0)
        self.spin_force = QDoubleSpinBox()
        self.spin_force.setRange(200.0, 4000.0)
        self.spin_force.setValue(self.params.factored_tie_force_kn)
        self.spin_force.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_force, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Tie-Back Rod")

    def _create_waling_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Waling Beam Profile:"), 0, 0)
        self.combo_waling = QComboBox()
        for w in WalingProfileType:
            self.combo_waling.addItem(w.value)
        self.combo_waling.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_waling, 0, 1)

        grid.addWidget(QLabel("Anchor Plate Size (mm):"), 1, 0)
        self.spin_plate_sz = QDoubleSpinBox()
        self.spin_plate_sz.setRange(200.0, 800.0)
        self.spin_plate_sz.setValue(self.params.anchor_plate_length_mm)
        self.spin_plate_sz.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_plate_sz, 1, 1)

        grid.addWidget(QLabel("Anchor Plate Thk (mm):"), 2, 0)
        self.spin_plate_thk = QDoubleSpinBox()
        self.spin_plate_thk.setRange(25.0, 100.0)
        self.spin_plate_thk.setValue(self.params.anchor_plate_thk_mm)
        self.spin_plate_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_plate_thk, 2, 1)

        grid.addWidget(QLabel("Waling Elevation (m):"), 3, 0)
        self.spin_waling_elev = QDoubleSpinBox()
        self.spin_waling_elev.setRange(1.0, 6.0)
        self.spin_waling_elev.setValue(self.params.waling_elevation_m)
        self.spin_waling_elev.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_waling_elev, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Waling & Plate")

    def _create_wall_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Sheet Pile Depth (m):"), 0, 0)
        self.spin_sp_depth = QDoubleSpinBox()
        self.spin_sp_depth.setRange(8.0, 35.0)
        self.spin_sp_depth.setValue(self.params.sheet_pile_depth_m)
        self.spin_sp_depth.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_sp_depth, 0, 1)

        grid.addWidget(QLabel("Quay Segment Length (m):"), 1, 0)
        self.spin_quay_len = QDoubleSpinBox()
        self.spin_quay_len.setRange(6.0, 30.0)
        self.spin_quay_len.setValue(self.params.quay_segment_length_m)
        self.spin_quay_len.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_quay_len, 1, 1)

        grid.addWidget(QLabel("Inclination Angle (deg):"), 2, 0)
        self.spin_inc_ang = QDoubleSpinBox()
        self.spin_inc_ang.setRange(0.0, 15.0)
        self.spin_inc_ang.setValue(self.params.inclination_angle_deg)
        self.spin_inc_ang.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_inc_ang, 2, 1)

        grid.setRowStretch(3, 1)
        self.tabs.addTab(tab, "Quay Sheet Wall")

    def _create_deadman_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Deadman Wall Height (m):"), 0, 0)
        self.spin_dm_h = QDoubleSpinBox()
        self.spin_dm_h.setRange(1.5, 10.0)
        self.spin_dm_h.setValue(self.params.deadman_wall_height_m)
        self.spin_dm_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_dm_h, 0, 1)

        grid.addWidget(QLabel("Deadman Distance (m):"), 1, 0)
        self.spin_dm_dist = QDoubleSpinBox()
        self.spin_dm_dist.setRange(10.0, 50.0)
        self.spin_dm_dist.setValue(self.params.deadman_distance_m)
        self.spin_dm_dist.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_dm_dist, 1, 1)

        grid.addWidget(QLabel("Passive Earth Cap (kN):"), 2, 0)
        self.spin_pass_cap = QDoubleSpinBox()
        self.spin_pass_cap.setRange(500.0, 6000.0)
        self.spin_pass_cap.setValue(self.params.deadman_passive_cap_kn)
        self.spin_pass_cap.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pass_cap, 2, 1)

        grid.setRowStretch(3, 1)
        self.tabs.addTab(tab, "Deadman Anchor")

    def _update_params(self):
        self.params.tie_rod_diameter_mm = self.spin_rod_dia.value()
        self.params.tie_rod_spacing_m = self.spin_spacing.value()
        self.params.tie_rod_length_m = self.spin_rod_len.value()
        self.params.factored_tie_force_kn = self.spin_force.value()

        self.params.waling_type = WalingProfileType(self.combo_waling.currentText())
        self.params.anchor_plate_length_mm = self.spin_plate_sz.value()
        self.params.anchor_plate_width_mm = self.spin_plate_sz.value()
        self.params.anchor_plate_thk_mm = self.spin_plate_thk.value()
        self.params.waling_elevation_m = self.spin_waling_elev.value()

        self.params.sheet_pile_depth_m = self.spin_sp_depth.value()
        self.params.quay_segment_length_m = self.spin_quay_len.value()
        self.params.inclination_angle_deg = self.spin_inc_ang.value()

        self.params.deadman_wall_height_m = self.spin_dm_h.value()
        self.params.deadman_distance_m = self.spin_dm_dist.value()
        self.params.deadman_passive_cap_kn = self.spin_pass_cap.value()

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Tie Rod Tensile Stress: {self.report.tie_rod_tension_stress_mpa:.1f} MPa (Util: {self.report.tie_rod_tension_utilization:.2f}) | Waling Moment Util: {self.report.waling_bending_utilization:.2f}<br>"
            f"* Bearing Plate Stress: {self.report.anchor_plate_bearing_stress_mpa:.1f} MPa (Util: {self.report.plate_bearing_utilization:.2f}) | Sacrificial Corrosion: {self.report.corrosion_sacrifice_mm:.1f} mm<br>"
            f"* Deadman Passive FOS: {self.report.deadman_passive_fos:.2f} (Required FOS >= 1.50, Capacity Util: {self.report.deadman_capacity_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.tieback_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
