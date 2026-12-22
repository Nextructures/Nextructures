"""
gui/dialogs/subsea_pipeline_gravity_anchor_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Subsea Pipeline Gravity Anchor Box & Articulated Tie-Back Yoke
(Tekla Component 1069).
Shortcut: Ctrl+Shift+5.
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

from core.subsea_pipeline_gravity_anchor_engine import (
    SubseaPipelineGravityAnchorParameters, SubseaPipelineGravityAnchorReport,
    SubseaPipelineGravityAnchorEngine, AnchorConfigurationType
)


class SubseaPipelineGravityAnchorPreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Subsea Pipeline Gravity Anchor 1069."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = SubseaPipelineGravityAnchorParameters()
        self.engine = SubseaPipelineGravityAnchorEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: SubseaPipelineGravityAnchorParameters, report: SubseaPipelineGravityAnchorReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deepwater Seabed Mudline Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        seabed_y = int(h * 0.76)
        painter.fillRect(0, seabed_y, w, h - seabed_y, QColor("#1e293b"))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, seabed_y, w, seabed_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, seabed_y + 16, "Deepwater Seabed Clay Mudline / Penetration Skirt Embedment")

        cx = w * 0.44
        scale = min(w / 14000.0, h / 7500.0)

        box_w_px = max(130.0, min(230.0, self.params.mudmat_length_mm * scale))
        box_h_px = max(40.0, min(80.0, self.params.mudmat_height_mm * scale))
        box_top_y = seabed_y - box_h_px

        # 1. Penetration Skirts into seabed
        skirt_d_px = max(10.0, min(24.0, self.params.skirt_depth_mm * scale * 1.5))
        painter.setPen(QPen(QColor("#334155"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawRect(QRectF(cx - box_w_px * 0.5, seabed_y, box_w_px, skirt_d_px))

        # 2. Heavy Ballast Compartment (Baryte Ballast Concrete)
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(cx - box_w_px * 0.5, box_top_y, box_w_px, box_h_px))

        # Ballast fill texture
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DotLine))
        painter.drawRect(QRectF(cx - box_w_px * 0.45, box_top_y + 6, box_w_px * 0.9, box_h_px - 12))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#cbd5e1"))
        painter.drawText(int(cx - 45.0), int(box_top_y + box_h_px * 0.5 + 4), f"{self.params.ballast_mass_tonnes:.0f}t Heavy Ballast")

        # 3. Yoke Foundation Trunnion Pivot Lugs
        lug_w_px = 30.0
        lug_h_px = 22.0
        lug_x = cx + box_w_px * 0.2
        lug_y = box_top_y - lug_h_px
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRect(QRectF(lug_x, lug_y, lug_w_px, lug_h_px))

        # Pin at trunnion
        pin_cx = lug_x + lug_w_px * 0.5
        pin_cy = lug_y + lug_h_px * 0.5
        painter.setPen(QPen(QColor("#fbbf24"), 2))
        painter.setBrush(QBrush(QColor("#fef08a")))
        painter.drawEllipse(QRectF(pin_cx - 5.0, pin_cy - 5.0, 10.0, 10.0))

        # 4. Pipeline & Split Clamp Section (elevated on seabed)
        pipe_cx = cx + box_w_px * 0.48
        pipe_dia_px = max(24.0, min(48.0, self.params.pipeline_od_mm * scale * 2.0))
        pipe_cy = seabed_y - pipe_dia_px * 0.55

        # Split clamp saddle
        clamp_w_px = max(35.0, min(70.0, self.params.clamp_length_mm * scale * 0.4))
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor("#ea580c")))
        painter.drawRoundedRect(QRectF(pipe_cx - clamp_w_px * 0.5, pipe_cy - pipe_dia_px * 0.6, clamp_w_px, pipe_dia_px * 1.2), 3, 3)

        # Pipeline core
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.drawEllipse(QRectF(pipe_cx - pipe_dia_px * 0.5, pipe_cy - pipe_dia_px * 0.5, pipe_dia_px, pipe_dia_px))

        # 5. Articulated Tie-Back Yoke Arms
        painter.setPen(QPen(QColor("#38bdf8"), 4))
        painter.drawLine(int(pin_cx), int(pin_cy), int(pipe_cx - clamp_w_px * 0.35), int(pipe_cy))

        # Pipeline walking arrow
        painter.setPen(QPen(QColor("#ef4444"), 2))
        arrow_y = pipe_cy - pipe_dia_px * 0.75
        painter.drawLine(int(pipe_cx - 20), int(arrow_y), int(pipe_cx + 25), int(arrow_y))
        painter.drawLine(int(pipe_cx + 20), int(arrow_y - 4), int(pipe_cx + 25), int(arrow_y))
        painter.drawLine(int(pipe_cx + 20), int(arrow_y + 4), int(pipe_cx + 25), int(arrow_y))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#f87171"))
        painter.drawText(int(pipe_cx - 25), int(arrow_y - 6), f"Walk: {self.params.pipeline_walking_force_kn:.0f}kN")

        # 6. Sacrificial Stand-off Anodes on box flank
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.drawRect(QRectF(cx - box_w_px * 0.48, box_top_y + 8, 14.0, 8.0))
        painter.drawRect(QRectF(cx - box_w_px * 0.48, box_top_y + box_h_px - 16, 14.0, 8.0))

        # Annotations & Status
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#fbbf24"))
        painter.drawText(15, 22, f"Sliding Cap: {self.report.seabed_sliding_capacity_kn:.0f} kN (Util: {self.report.sliding_utilization:.2f})")
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 38, f"Yoke Arm Util: {self.report.yoke_arm_utilization:.2f} | Pin Shear Util: {self.report.pin_shear_utilization:.2f}")
        painter.drawText(15, 54, f"Clamp Slip Util: {self.report.clamp_slip_utilization:.2f} | CP Mass: {self.report.cathodic_anode_mass_provided_kg:.0f} kg")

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


class SubseaPipelineGravityAnchorDialog(QDialog):
    """
    Subsea Pipeline Gravity Anchor Box & Articulated Tie-Back Yoke Dialog (Component 1069).
    Shortcut: Ctrl+Shift+5.
    """
    anchor_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SubseaPipelineGravityAnchorParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Pipeline Gravity Anchor Box & Yoke (1069)")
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

        self.params = params or SubseaPipelineGravityAnchorParameters()
        self.engine = SubseaPipelineGravityAnchorEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        header = QLabel("Subsea Pipeline Gravity Anchor Box & Articulated Tie-Back Yoke (Component 1069)\n"
                        "Compliant with DNV-RP-F105, DNV-RP-F114, DNV-ST-F101, & DNV-RP-B401 [Ctrl+Shift+5]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_ballast_tab()
        self._create_yoke_tab()
        self._create_clamp_tab()
        self._create_cp_tab()
        content_layout.addWidget(self.tabs, stretch=1)

        self.preview_widget = SubseaPipelineGravityAnchorPreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=1)
        main_layout.addLayout(content_layout)

        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_apply = QPushButton("Apply (Ctrl+Shift+5)")
        btn_apply.clicked.connect(self._apply)
        btn_layout.addWidget(btn_apply)

        btn_create = QPushButton("Create 3D Elements")
        btn_create.clicked.connect(self._create_3d)
        btn_layout.addWidget(btn_create)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(btn_close)

        main_layout.addLayout(btn_layout)

    def _create_ballast_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Mudmat Length (mm):"), 0, 0)
        self.spin_mat_l = QDoubleSpinBox()
        self.spin_mat_l.setRange(4000.0, 20000.0)
        self.spin_mat_l.setValue(self.params.mudmat_length_mm)
        self.spin_mat_l.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_mat_l, 0, 1)

        grid.addWidget(QLabel("Mudmat Width (mm):"), 1, 0)
        self.spin_mat_w = QDoubleSpinBox()
        self.spin_mat_w.setRange(3000.0, 15000.0)
        self.spin_mat_w.setValue(self.params.mudmat_width_mm)
        self.spin_mat_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_mat_w, 1, 1)

        grid.addWidget(QLabel("Compartment Height (mm):"), 2, 0)
        self.spin_box_h = QDoubleSpinBox()
        self.spin_box_h.setRange(1000.0, 5000.0)
        self.spin_box_h.setValue(self.params.mudmat_height_mm)
        self.spin_box_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_box_h, 2, 1)

        grid.addWidget(QLabel("Ballast Mass (tonnes):"), 3, 0)
        self.spin_ballast_t = QDoubleSpinBox()
        self.spin_ballast_t.setRange(50.0, 600.0)
        self.spin_ballast_t.setValue(self.params.ballast_mass_tonnes)
        self.spin_ballast_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_ballast_t, 3, 1)

        grid.addWidget(QLabel("Skirt Depth (mm):"), 4, 0)
        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(200.0, 2000.0)
        self.spin_skirt_d.setValue(self.params.skirt_depth_mm)
        self.spin_skirt_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_skirt_d, 4, 1)

        grid.addWidget(QLabel("Seabed Clay Su (kPa):"), 5, 0)
        self.spin_su = QDoubleSpinBox()
        self.spin_su.setRange(5.0, 150.0)
        self.spin_su.setValue(self.params.seabed_shear_strength_kpa)
        self.spin_su.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_su, 5, 1)

        grid.setRowStretch(6, 1)
        self.tabs.addTab(tab, "Ballast Box & Mudmat")

    def _create_yoke_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Pivot Pin Dia (mm):"), 0, 0)
        self.spin_pin_d = QDoubleSpinBox()
        self.spin_pin_d.setRange(80.0, 400.0)
        self.spin_pin_d.setValue(self.params.pivot_pin_dia_mm)
        self.spin_pin_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pin_d, 0, 1)

        grid.addWidget(QLabel("Pin Yield fy (MPa):"), 1, 0)
        self.spin_pin_fy = QDoubleSpinBox()
        self.spin_pin_fy.setRange(355.0, 900.0)
        self.spin_pin_fy.setValue(self.params.pin_yield_mpa)
        self.spin_pin_fy.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pin_fy, 1, 1)

        grid.addWidget(QLabel("Yoke Arm Width (mm):"), 2, 0)
        self.spin_yoke_w = QDoubleSpinBox()
        self.spin_yoke_w.setRange(150.0, 800.0)
        self.spin_yoke_w.setValue(self.params.yoke_arm_width_mm)
        self.spin_yoke_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_yoke_w, 2, 1)

        grid.addWidget(QLabel("Yoke Arm Thk (mm):"), 3, 0)
        self.spin_yoke_t = QDoubleSpinBox()
        self.spin_yoke_t.setRange(20.0, 150.0)
        self.spin_yoke_t.setValue(self.params.yoke_arm_thk_mm)
        self.spin_yoke_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_yoke_t, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Yoke & Pin Joint")

    def _create_clamp_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Pipeline Outer Dia (mm):"), 0, 0)
        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(200.0, 1400.0)
        self.spin_pipe_od.setValue(self.params.pipeline_od_mm)
        self.spin_pipe_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pipe_od, 0, 1)

        grid.addWidget(QLabel("Pipe Wall Thk (mm):"), 1, 0)
        self.spin_pipe_wt = QDoubleSpinBox()
        self.spin_pipe_wt.setRange(10.0, 50.0)
        self.spin_pipe_wt.setValue(self.params.pipeline_wt_mm)
        self.spin_pipe_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pipe_wt, 1, 1)

        grid.addWidget(QLabel("Clamp Length (mm):"), 2, 0)
        self.spin_clamp_l = QDoubleSpinBox()
        self.spin_clamp_l.setRange(800.0, 4000.0)
        self.spin_clamp_l.setValue(self.params.clamp_length_mm)
        self.spin_clamp_l.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_clamp_l, 2, 1)

        grid.addWidget(QLabel("Walking Force (kN):"), 3, 0)
        self.spin_walk_f = QDoubleSpinBox()
        self.spin_walk_f.setRange(500.0, 8000.0)
        self.spin_walk_f.setValue(self.params.pipeline_walking_force_kn)
        self.spin_walk_f.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_walk_f, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Pipeline & Clamp")

    def _create_cp_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Anode Count:"), 0, 0)
        self.spin_anode_cnt = QDoubleSpinBox()
        self.spin_anode_cnt.setRange(4.0, 40.0)
        self.spin_anode_cnt.setValue(float(self.params.anode_count))
        self.spin_anode_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_anode_cnt, 0, 1)

        grid.addWidget(QLabel("Anode Weight (kg):"), 1, 0)
        self.spin_anode_wt = QDoubleSpinBox()
        self.spin_anode_wt.setRange(50.0, 500.0)
        self.spin_anode_wt.setValue(self.params.anode_weight_kg)
        self.spin_anode_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_anode_wt, 1, 1)

        grid.addWidget(QLabel("Design Life (years):"), 2, 0)
        self.spin_life = QDoubleSpinBox()
        self.spin_life.setRange(10.0, 50.0)
        self.spin_life.setValue(self.params.design_life_years)
        self.spin_life.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_life, 2, 1)

        grid.setRowStretch(3, 1)
        self.tabs.addTab(tab, "Cathodic Protection")

    def _update_params(self):
        self.params.mudmat_length_mm = self.spin_mat_l.value()
        self.params.mudmat_width_mm = self.spin_mat_w.value()
        self.params.mudmat_height_mm = self.spin_box_h.value()
        self.params.ballast_mass_tonnes = self.spin_ballast_t.value()
        self.params.skirt_depth_mm = self.spin_skirt_d.value()
        self.params.seabed_shear_strength_kpa = self.spin_su.value()

        self.params.pivot_pin_dia_mm = self.spin_pin_d.value()
        self.params.pin_yield_mpa = self.spin_pin_fy.value()
        self.params.yoke_arm_width_mm = self.spin_yoke_w.value()
        self.params.yoke_arm_thk_mm = self.spin_yoke_t.value()

        self.params.pipeline_od_mm = self.spin_pipe_od.value()
        self.params.pipeline_wt_mm = self.spin_pipe_wt.value()
        self.params.clamp_length_mm = self.spin_clamp_l.value()
        self.params.pipeline_walking_force_kn = self.spin_walk_f.value()

        self.params.anode_count = int(self.spin_anode_cnt.value())
        self.params.anode_weight_kg = self.spin_anode_wt.value()
        self.params.design_life_years = self.spin_life.value()

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Seabed Sliding Capacity: {self.report.seabed_sliding_capacity_kn:.1f} kN (Util: {self.report.sliding_utilization:.2f}) | Overturn Ratio: {self.report.overturning_ratio:.2f}<br>"
            f"* Yoke Arm Stress: {self.report.yoke_arm_stress_mpa:.1f} MPa (Util: {self.report.yoke_arm_utilization:.2f}) | Pin Shear: {self.report.pin_shear_stress_mpa:.1f} MPa (Util: {self.report.pin_shear_utilization:.2f})<br>"
            f"* Clamp Grip: {self.report.clamp_grip_capacity_kn:.1f} kN (Util: {self.report.clamp_slip_utilization:.2f}) | CP Anode Mass: {self.report.cathodic_anode_mass_provided_kg:.0f} kg (Util: {self.report.cathodic_protection_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.anchor_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
