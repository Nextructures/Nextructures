"""
gui/dialogs/subsea_wellhead_protector_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Subsea Wellhead Protective Structure (WHPS / SPS) & Fishing-Friendly Gravity Base Trapeze
(Tekla Macro S67).
Shortcut: Ctrl+Shift+1.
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

from core.subsea_wellhead_protector_engine import (
    SubseaWellheadProtectorParameters, SubseaWellheadProtectorReport,
    SubseaWellheadProtectorEngine, ProtectorFrameStyle
)


class SubseaWellheadProtectorPreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Subsea Wellhead Protector S67."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = SubseaWellheadProtectorParameters()
        self.engine = SubseaWellheadProtectorEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: SubseaWellheadProtectorParameters, report: SubseaWellheadProtectorReport):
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
        seabed_y = int(h * 0.78)
        painter.fillRect(0, seabed_y, w, h - seabed_y, QColor("#1e293b"))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, seabed_y, w, seabed_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, seabed_y + 16, "Seabed Soft Clay Mudline (+0.00m) / Penetration Skirt Depth")

        # Geometry Center and Scaling
        cx = w * 0.50
        scale = min(w / 11000.0, h / 6500.0)

        base_w_px = max(140.0, min(240.0, self.params.base_length_mm * scale))
        top_w_px = max(60.0, min(130.0, self.params.top_length_mm * scale))
        frame_h_px = max(80.0, min(140.0, self.params.total_height_mm * scale))
        top_y = seabed_y - frame_h_px

        # 1. Seabed Penetration Skirts
        skirt_d_px = max(10.0, min(25.0, self.params.skirt_depth_mm * scale * 1.5))
        painter.setPen(QPen(QColor("#334155"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawRect(QRectF(cx - base_w_px * 0.5, seabed_y, base_w_px, skirt_d_px))

        # 2. Mudmat Bearing Flange Plates
        painter.setPen(QPen(QColor("#475569"), 1))
        painter.setBrush(QBrush(QColor("#334155")))
        mat_w_px = max(18.0, min(35.0, self.params.mudmat_plate_width_mm * scale))
        painter.drawRect(QRectF(cx - base_w_px * 0.5, seabed_y - 6.0, mat_w_px, 6.0))
        painter.drawRect(QRectF(cx + base_w_px * 0.5 - mat_w_px, seabed_y - 6.0, mat_w_px, 6.0))

        # 3. Protected Christmas Tree Envelope (Green dashed clearance)
        xt_w_px = 60.0
        xt_h_px = frame_h_px * 0.75
        painter.setPen(QPen(QColor("#22c55e"), 1, Qt.PenStyle.DashDotLine))
        painter.setBrush(QBrush(QColor(34, 197, 94, 30)))
        painter.drawRect(QRectF(cx - xt_w_px * 0.5, seabed_y - xt_h_px, xt_w_px, xt_h_px))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#4ade80"))
        painter.drawText(int(cx - 22.0), int(seabed_y - xt_h_px * 0.5), "Subsea XT")

        # 4. Inclined Corner Trapeze Tubular Legs (Overtrawlable angle)
        painter.setPen(QPen(QColor("#eab308"), 3))
        # Left Leg
        painter.drawLine(int(cx - base_w_px * 0.5 + mat_w_px * 0.5), int(seabed_y - 6.0),
                         int(cx - top_w_px * 0.5), int(top_y))
        # Right Leg
        painter.drawLine(int(cx + base_w_px * 0.5 - mat_w_px * 0.5), int(seabed_y - 6.0),
                         int(cx + top_w_px * 0.5), int(top_y))

        # 5. Intermediate Overtrawlable Deflector Ribs
        painter.setPen(QPen(QColor("#fbbf24"), 1, Qt.PenStyle.SolidLine))
        rib_count = self.params.deflector_bars_per_face
        for i in range(1, rib_count + 1):
            frac = i / (rib_count + 1)
            ry = seabed_y - frac * frame_h_px
            lx = (cx - base_w_px * 0.5 + mat_w_px * 0.5) + frac * ((cx - top_w_px * 0.5) - (cx - base_w_px * 0.5 + mat_w_px * 0.5))
            rx = (cx + base_w_px * 0.5 - mat_w_px * 0.5) + frac * ((cx + top_w_px * 0.5) - (cx + base_w_px * 0.5 - mat_w_px * 0.5))
            painter.drawLine(int(lx), int(ry), int(rx), int(ry))

        # 6. Top Collar Horizontal Ring & Retrievable Hatch Frame
        painter.setPen(QPen(QColor("#0284c7"), 3))
        painter.drawLine(int(cx - top_w_px * 0.5), int(top_y), int(cx + top_w_px * 0.5), int(top_y))

        # Dropped Object Grating mesh
        painter.setPen(QPen(QColor("#38bdf8"), 1, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        painter.drawRect(QRectF(cx - top_w_px * 0.5, top_y - 8.0, top_w_px, 8.0))

        # 7. API 17H ROV Latch Grab Handles
        painter.setPen(QPen(QColor("#ec4899"), 2))
        painter.drawRect(QRectF(cx - top_w_px * 0.4, top_y - 18.0, 14.0, 10.0))
        painter.drawRect(QRectF(cx + top_w_px * 0.4 - 14.0, top_y - 18.0, 14.0, 10.0))

        # 8. Sacrificial Anode Bars
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.drawRect(QRectF(cx - base_w_px * 0.45, seabed_y - 20.0, 16.0, 8.0))
        painter.drawRect(QRectF(cx + base_w_px * 0.45 - 16.0, seabed_y - 20.0, 16.0, 8.0))

        # Annotations & Status Badge
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#fbbf24"))
        painter.drawText(15, 22, f"Slope Angle: {self.report.slope_angle_deg:.1f}\u00b0 (NORSOK max 58.0\u00b0)")
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 38, f"Leg Bending Util: {self.report.leg_bending_utilization:.2f} | Trawl Impact Cap: {self.report.impact_energy_capacity_kj:.0f} kJ")
        painter.drawText(15, 54, f"Sliding Cap: {self.report.mudmat_sliding_capacity_kn:.0f} kN | CP Mass: {self.report.cathodic_anode_mass_provided_kg:.0f} kg")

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


class SubseaWellheadProtectorDialog(QDialog):
    """
    Subsea Wellhead Protective Structure & Fishing-Friendly Gravity Base Trapeze Dialog (Macro S67).
    Shortcut: Ctrl+Shift+1.
    """
    protector_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SubseaWellheadProtectorParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Wellhead Protective Structure Trapeze (S67)")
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

        self.params = params or SubseaWellheadProtectorParameters()
        self.engine = SubseaWellheadProtectorEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        header = QLabel("Subsea Wellhead Protective Structure & Overtrawlable Trapeze (Macro S67)\n"
                        "Compliant with NORSOK U-001, ISO 13628-1, API RP 17A, & DNV-RP-F111 [Ctrl+Shift+1]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_geometry_tab()
        self._create_mudmat_tab()
        self._create_trawl_tab()
        self._create_cp_tab()
        content_layout.addWidget(self.tabs, stretch=1)

        self.preview_widget = SubseaWellheadProtectorPreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=1)
        main_layout.addLayout(content_layout)

        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_apply = QPushButton("Apply (Ctrl+Shift+1)")
        btn_apply.clicked.connect(self._apply)
        btn_layout.addWidget(btn_apply)

        btn_create = QPushButton("Create 3D Elements")
        btn_create.clicked.connect(self._create_3d)
        btn_layout.addWidget(btn_create)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(btn_close)

        main_layout.addLayout(btn_layout)

    def _create_geometry_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Frame Style:"), 0, 0)
        self.combo_style = QComboBox()
        for s in ProtectorFrameStyle:
            self.combo_style.addItem(s.value)
        self.combo_style.setCurrentText(self.params.frame_style.value)
        self.combo_style.currentIndexChanged.connect(self._update_params)
        grid.addWidget(self.combo_style, 0, 1)

        grid.addWidget(QLabel("Base Footprint L (mm):"), 1, 0)
        self.spin_base_l = QDoubleSpinBox()
        self.spin_base_l.setRange(5000.0, 15000.0)
        self.spin_base_l.setValue(self.params.base_length_mm)
        self.spin_base_l.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_base_l, 1, 1)

        grid.addWidget(QLabel("Top Hatch L (mm):"), 2, 0)
        self.spin_top_l = QDoubleSpinBox()
        self.spin_top_l.setRange(2000.0, 6000.0)
        self.spin_top_l.setValue(self.params.top_length_mm)
        self.spin_top_l.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_top_l, 2, 1)

        grid.addWidget(QLabel("Total Height (mm):"), 3, 0)
        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(2500.0, 7000.0)
        self.spin_height.setValue(self.params.total_height_mm)
        self.spin_height.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_height, 3, 1)

        grid.addWidget(QLabel("Corner Leg OD (mm):"), 4, 0)
        self.spin_leg_od = QDoubleSpinBox()
        self.spin_leg_od.setRange(300.0, 700.0)
        self.spin_leg_od.setValue(self.params.corner_leg_od_mm)
        self.spin_leg_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_leg_od, 4, 1)

        grid.setRowStretch(5, 1)
        self.tabs.addTab(tab, "Geometry & Legs")

    def _create_mudmat_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Mudmat Plate Width (mm):"), 0, 0)
        self.spin_mat_w = QDoubleSpinBox()
        self.spin_mat_w.setRange(500.0, 2000.0)
        self.spin_mat_w.setValue(self.params.mudmat_plate_width_mm)
        self.spin_mat_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_mat_w, 0, 1)

        grid.addWidget(QLabel("Mudmat Plate Thk (mm):"), 1, 0)
        self.spin_mat_thk = QDoubleSpinBox()
        self.spin_mat_thk.setRange(10.0, 40.0)
        self.spin_mat_thk.setValue(self.params.mudmat_plate_thk_mm)
        self.spin_mat_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_mat_thk, 1, 1)

        grid.addWidget(QLabel("Clay Skirt Depth (mm):"), 2, 0)
        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(200.0, 1200.0)
        self.spin_skirt_d.setValue(self.params.skirt_depth_mm)
        self.spin_skirt_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_skirt_d, 2, 1)

        grid.addWidget(QLabel("Seabed Clay su (kPa):"), 3, 0)
        self.spin_su = QDoubleSpinBox()
        self.spin_su.setRange(5.0, 80.0)
        self.spin_su.setValue(self.params.seabed_shear_strength_kpa)
        self.spin_su.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_su, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Mudmat & Skirt")

    def _create_trawl_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Deflector Bar OD (mm):"), 0, 0)
        self.spin_def_od = QDoubleSpinBox()
        self.spin_def_od.setRange(150.0, 350.0)
        self.spin_def_od.setValue(self.params.deflector_bar_od_mm)
        self.spin_def_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_def_od, 0, 1)

        grid.addWidget(QLabel("Deflector Bars Per Face:"), 1, 0)
        self.spin_def_cnt = QDoubleSpinBox()
        self.spin_def_cnt.setRange(1.0, 6.0)
        self.spin_def_cnt.setDecimals(0)
        self.spin_def_cnt.setValue(float(self.params.deflector_bars_per_face))
        self.spin_def_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_def_cnt, 1, 1)

        grid.addWidget(QLabel("Trawl Net Pull Force (kN):"), 2, 0)
        self.spin_pull = QDoubleSpinBox()
        self.spin_pull.setRange(100.0, 1000.0)
        self.spin_pull.setValue(self.params.trawl_pull_force_kn)
        self.spin_pull.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pull, 2, 1)

        grid.addWidget(QLabel("Otter Board Impact (kN):"), 3, 0)
        self.spin_imp = QDoubleSpinBox()
        self.spin_imp.setRange(100.0, 600.0)
        self.spin_imp.setValue(self.params.trawl_impact_force_kn)
        self.spin_imp.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_imp, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Trawl & Hatch")

    def _create_cp_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Anode Bar Count:"), 0, 0)
        self.spin_anode_cnt = QDoubleSpinBox()
        self.spin_anode_cnt.setRange(4.0, 24.0)
        self.spin_anode_cnt.setDecimals(0)
        self.spin_anode_cnt.setValue(float(self.params.anode_count))
        self.spin_anode_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_anode_cnt, 0, 1)

        grid.addWidget(QLabel("Single Anode Mass (kg):"), 1, 0)
        self.spin_anode_wt = QDoubleSpinBox()
        self.spin_anode_wt.setRange(50.0, 300.0)
        self.spin_anode_wt.setValue(self.params.anode_weight_kg)
        self.spin_anode_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_anode_wt, 1, 1)

        grid.addWidget(QLabel("Design Life (years):"), 2, 0)
        self.spin_life = QDoubleSpinBox()
        self.spin_life.setRange(10.0, 50.0)
        self.spin_life.setValue(self.params.design_life_years)
        self.spin_life.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_life, 2, 1)

        grid.addWidget(QLabel("Submerged Deadweight (kN):"), 3, 0)
        self.spin_sub_wt = QDoubleSpinBox()
        self.spin_sub_wt.setRange(100.0, 800.0)
        self.spin_sub_wt.setValue(self.params.submerged_weight_kn)
        self.spin_sub_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_sub_wt, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Cathodic & Weight")

    def _update_params(self):
        self.params.frame_style = ProtectorFrameStyle(self.combo_style.currentText())
        self.params.base_length_mm = self.spin_base_l.value()
        self.params.base_width_mm = self.spin_base_l.value()
        self.params.top_length_mm = self.spin_top_l.value()
        self.params.top_width_mm = self.spin_top_l.value()
        self.params.total_height_mm = self.spin_height.value()
        self.params.corner_leg_od_mm = self.spin_leg_od.value()

        self.params.mudmat_plate_width_mm = self.spin_mat_w.value()
        self.params.mudmat_plate_thk_mm = self.spin_mat_thk.value()
        self.params.skirt_depth_mm = self.spin_skirt_d.value()
        self.params.seabed_shear_strength_kpa = self.spin_su.value()

        self.params.deflector_bar_od_mm = self.spin_def_od.value()
        self.params.deflector_bars_per_face = int(self.spin_def_cnt.value())
        self.params.trawl_pull_force_kn = self.spin_pull.value()
        self.params.trawl_impact_force_kn = self.spin_imp.value()

        self.params.anode_count = int(self.spin_anode_cnt.value())
        self.params.anode_weight_kg = self.spin_anode_wt.value()
        self.params.design_life_years = self.spin_life.value()
        self.params.submerged_weight_kn = self.spin_sub_wt.value()

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Slope Angle: {self.report.slope_angle_deg:.1f}\u00b0 / {self.report.max_allowable_slope_deg:.1f}\u00b0 (Util: {self.report.slope_angle_utilization:.2f}) | Leg Stress: {self.report.trawl_leg_bending_stress_mpa:.1f} MPa (Util: {self.report.leg_bending_utilization:.2f})<br>"
            f"* Mudmat Sliding Resistance: {self.report.mudmat_sliding_capacity_kn:.1f} kN (Util: {self.report.sliding_utilization:.2f}) | Overturning Ratio: {self.report.mudmat_overturning_ratio:.2f}<br>"
            f"* Dropped Object Capacity: {self.report.dropped_object_capacity_kj:.1f} kJ (Util: {self.report.dropped_object_utilization:.2f}) | CP Anode Mass: {self.report.cathodic_anode_mass_provided_kg:.0f} kg (Util: {self.report.cathodic_protection_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.protector_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
