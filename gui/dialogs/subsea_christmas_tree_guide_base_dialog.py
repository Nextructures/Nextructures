"""
gui/dialogs/subsea_christmas_tree_guide_base_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Subsea Christmas Tree Permanent Guide Base (PGB) & Gimbal Ring Assembly
(Tekla Component 1064).
Shortcut: Ctrl+Alt+5.
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.subsea_christmas_tree_guide_base_engine import (
    SubseaChristmasTreeGuideBaseParameters, SubseaChristmasTreeGuideBaseReport,
    SubseaChristmasTreeGuideBaseEngine, PgbGimbalType
)


class SubseaChristmasTreeGuideBasePreviewWidget(QFrame):
    """Live 2D CAD plan/elevation preview canvas for Subsea Christmas Tree Guide Base 1064."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(440, 270)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = SubseaChristmasTreeGuideBaseParameters()
        self.engine = SubseaChristmasTreeGuideBaseEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: SubseaChristmasTreeGuideBaseParameters, report: SubseaChristmasTreeGuideBaseReport):
        self.params = params
        self.report = report
        self.update()

    def update_data(self, params: SubseaChristmasTreeGuideBaseParameters, report: SubseaChristmasTreeGuideBaseReport):
        self.set_data(params, report)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Seabed Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.48
        cy = h * 0.50

        # Background drafting grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 6000.0, h / 6000.0)

        # 1. Mudmat Stiffened Square Perimeter Base Frame
        mat_sz_px = max(90.0, min(220.0, self.params.mudmat_size_mm * scale))
        half_sz = mat_sz_px * 0.5
        painter.setPen(QPen(QColor("#2563eb"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawRect(QRectF(cx - half_sz, cy - half_sz, mat_sz_px, mat_sz_px))

        # Mudmat inner structural frame ribs
        painter.setPen(QPen(QColor("#1d4ed8"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(cx - half_sz, cy), QPointF(cx + half_sz, cy))
        painter.drawLine(QPointF(cx, cy - half_sz), QPointF(cx, cy + half_sz))
        painter.drawLine(QPointF(cx - half_sz, cy - half_sz), QPointF(cx + half_sz, cy + half_sz))
        painter.drawLine(QPointF(cx - half_sz, cy + half_sz), QPointF(cx + half_sz, cy - half_sz))

        # 2. Central 30" Conductor Bore & Housing Sleeve
        cond_dia_px = max(24.0, min(65.0, self.params.conductor_housing_od_mm * scale))
        bore_dia_px = max(16.0, min(48.0, self.params.conductor_bore_dia_mm * scale))

        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.drawEllipse(QPointF(cx, cy), cond_dia_px * 0.5, cond_dia_px * 0.5)

        # Spherical Gimbal Ring Swivel Seat
        gimbal_r_px = (cond_dia_px + bore_dia_px) * 0.28
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 80)))
        painter.drawEllipse(QPointF(cx, cy), gimbal_r_px, gimbal_r_px)

        # Center bore through-hole
        painter.setPen(QPen(QColor("#f8fafc"), 1))
        painter.setBrush(QBrush(QColor("#020617")))
        painter.drawEllipse(QPointF(cx, cy), bore_dia_px * 0.5, bore_dia_px * 0.5)

        # 3. API 17D Standard 4 Guide Posts & Flared Funnels
        post_spacing_px = self.params.guide_post_spacing_mm * scale
        half_post = post_spacing_px * 0.5
        funnel_dia_px = max(18.0, min(42.0, self.params.guide_cone_top_dia_mm * scale))
        post_dia_px = max(8.0, min(16.0, self.params.guide_post_od_mm * scale * 1.5))

        post_coords = [
            (cx - half_post, cy - half_post, "POST 1 (NW)"),
            (cx + half_post, cy - half_post, "POST 2 (NE)"),
            (cx + half_post, cy + half_post, "POST 3 (SE)"),
            (cx - half_post, cy + half_post, "POST 4 (SW)"),
        ]

        painter.setFont(QFont("Segoe UI", 7))
        for px, py, lbl in post_coords:
            # Outer guide funnel
            painter.setPen(QPen(QColor("#d97706"), 1))
            painter.setBrush(QBrush(QColor("#78350f")))
            painter.drawEllipse(QPointF(px, py), funnel_dia_px * 0.5, funnel_dia_px * 0.5)

            # Heavy structural guide post column
            painter.setPen(QPen(QColor("#fbbf24"), 2))
            painter.setBrush(QBrush(QColor("#f59e0b")))
            painter.drawEllipse(QPointF(px, py), post_dia_px * 0.5, post_dia_px * 0.5)

            # Center borehole
            painter.setPen(QPen(QColor("#1e1e1e"), 1))
            painter.setBrush(QBrush(QColor("#1e1e1e")))
            painter.drawEllipse(QPointF(px, py), 2.5, 2.5)

            # Post label
            painter.setPen(QColor("#fef08a"))
            painter.drawText(int(px - 16), int(py - funnel_dia_px * 0.5 - 2), lbl[:6])

        # 4. ROV Hot-Stab Panel (South Side)
        rov_w_px = max(24.0, min(60.0, self.params.rov_panel_width_mm * scale))
        rov_rect = QRectF(cx - rov_w_px * 0.5, cy + half_sz - 6, rov_w_px, 12)
        painter.setPen(QPen(QColor("#ec4899"), 2))
        painter.setBrush(QBrush(QColor(236, 72, 153, 90)))
        painter.drawRect(rov_rect)
        painter.setPen(QColor("#f472b6"))
        painter.drawText(int(cx - 14), int(cy + half_sz + 18), "ROV PANEL")

        # 5. Sacrificial Galvanic Anodes (Perimeter Array)
        painter.setPen(QPen(QColor("#cbd5e1"), 1))
        painter.setBrush(QBrush(QColor("#94a3b8")))
        anode_pts = [
            (cx - half_sz * 0.5, cy - half_sz - 4), (cx + half_sz * 0.5, cy - half_sz - 4),
            (cx - half_sz * 0.5, cy + half_sz + 4), (cx + half_sz * 0.5, cy + half_sz + 4),
            (cx - half_sz - 4, cy - half_sz * 0.5), (cx - half_sz - 4, cy + half_sz * 0.5),
            (cx + half_sz + 4, cy - half_sz * 0.5), (cx + half_sz + 4, cy + half_sz * 0.5),
        ]
        for ax, ay in anode_pts:
            painter.drawRect(QRectF(ax - 4, ay - 2.5, 8, 5))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "SUBSEA CHRISTMAS TREE PERMANENT GUIDE BASE (1064)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Mudmat {self.params.mudmat_size_mm/1000:.1f}m x {self.params.mudmat_size_mm/1000:.1f}m | 30\" Conductor Sleeve | 4x API 17D Posts Spaced {self.params.guide_post_spacing_mm:.0f}mm")
        painter.drawText(12, 54, f"BOP Landing Load: {self.params.tree_bop_landing_load_kn:.0f} kN | Post Util: {self.report.guide_post_impact_utilization:.2f} | Gimbal Util: {self.report.gimbal_bearing_utilization:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class SubseaChristmasTreeGuideBaseDialog(QDialog):
    """Tekla Structures Dialog for Subsea Christmas Tree Guide Base PGB (Component 1064)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    guide_base_applied = Signal(object)
    pgb_applied = Signal(object)

    def __init__(self, params: Optional[SubseaChristmasTreeGuideBaseParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or SubseaChristmasTreeGuideBaseParameters()
        self.setWindowTitle("Subsea Christmas Tree Permanent Guide Base (1064) [Ctrl+Alt+5]")
        self.resize(890, 640)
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
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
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

        # 2D Live Preview Canvas
        self.preview_widget = SubseaChristmasTreeGuideBasePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Mudmat & Penetration Skirts
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Mudmat Size (mm):"), 0, 0)
        self.spin_mat_sz = QDoubleSpinBox()
        self.spin_mat_sz.setRange(2500.0, 6000.0)
        self.spin_mat_sz.setValue(self.params.mudmat_size_mm)
        self.spin_mat_sz.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_mat_sz, 0, 1)

        l1.addWidget(QLabel("Mudmat Height (mm):"), 0, 2)
        self.spin_mat_h = QDoubleSpinBox()
        self.spin_mat_h.setRange(500.0, 1500.0)
        self.spin_mat_h.setValue(self.params.mudmat_height_mm)
        self.spin_mat_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_mat_h, 0, 3)

        l1.addWidget(QLabel("Base Plate Thk (mm):"), 1, 0)
        self.spin_base_t = QDoubleSpinBox()
        self.spin_base_t.setRange(12.0, 45.0)
        self.spin_base_t.setValue(self.params.base_plate_thk_mm)
        self.spin_base_t.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_base_t, 1, 1)

        l1.addWidget(QLabel("Skirt Depth (mm):"), 1, 2)
        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(200.0, 1200.0)
        self.spin_skirt_d.setValue(self.params.skirt_depth_mm)
        self.spin_skirt_d.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_skirt_d, 1, 3)

        l1.addWidget(QLabel("Soil Shear Su (kPa):"), 2, 0)
        self.spin_soil_su = QDoubleSpinBox()
        self.spin_soil_su.setRange(15.0, 120.0)
        self.spin_soil_su.setValue(self.params.soil_undrained_shear_kpa)
        self.spin_soil_su.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_soil_su, 2, 1)

        self.tabs.addTab(tab1, "Mudmat & Seabed Skirts")

        # Tab 2: Conductor Bore & Gimbal Ring
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Gimbal Ring Type:"), 0, 0)
        self.combo_gimbal = QComboBox()
        self.combo_gimbal.addItems([g.value for g in PgbGimbalType])
        self.combo_gimbal.setCurrentText(self.params.gimbal_type.value)
        self.combo_gimbal.currentTextChanged.connect(self._on_param_change)
        l2.addWidget(self.combo_gimbal, 0, 1)

        l2.addWidget(QLabel("Conductor Bore Dia (mm):"), 0, 2)
        self.spin_bore_dia = QDoubleSpinBox()
        self.spin_bore_dia.setRange(500.0, 1200.0)
        self.spin_bore_dia.setValue(self.params.conductor_bore_dia_mm)
        self.spin_bore_dia.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_bore_dia, 0, 3)

        l2.addWidget(QLabel("Housing OD (mm):"), 1, 0)
        self.spin_house_od = QDoubleSpinBox()
        self.spin_house_od.setRange(750.0, 1500.0)
        self.spin_house_od.setValue(self.params.conductor_housing_od_mm)
        self.spin_house_od.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_house_od, 1, 1)

        l2.addWidget(QLabel("Gimbal Swivel Angle (deg):"), 1, 2)
        self.spin_swivel_ang = QDoubleSpinBox()
        self.spin_swivel_ang.setRange(0.0, 10.0)
        self.spin_swivel_ang.setValue(self.params.gimbal_swivel_angle_deg)
        self.spin_swivel_ang.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_swivel_ang, 1, 3)

        l2.addWidget(QLabel("Gimbal Seat Thk (mm):"), 2, 0)
        self.spin_gimbal_t = QDoubleSpinBox()
        self.spin_gimbal_t.setRange(40.0, 160.0)
        self.spin_gimbal_t.setValue(self.params.gimbal_seat_thickness_mm)
        self.spin_gimbal_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_gimbal_t, 2, 1)

        self.tabs.addTab(tab2, "Conductor Bore & Gimbal Ring")

        # Tab 3: API 17D Posts & Operational Loads
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Guide Post Spacing (mm):"), 0, 0)
        self.spin_post_spacing = QDoubleSpinBox()
        self.spin_post_spacing.setRange(1800.0, 3500.0)
        self.spin_post_spacing.setValue(self.params.guide_post_spacing_mm)
        self.spin_post_spacing.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_post_spacing, 0, 1)

        l3.addWidget(QLabel("Guide Post Height (mm):"), 0, 2)
        self.spin_post_h = QDoubleSpinBox()
        self.spin_post_h.setRange(1800.0, 4000.0)
        self.spin_post_h.setValue(self.params.guide_post_height_mm)
        self.spin_post_h.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_post_h, 0, 3)

        l3.addWidget(QLabel("Guide Funnel Top Dia (mm):"), 1, 0)
        self.spin_cone_dia = QDoubleSpinBox()
        self.spin_cone_dia.setRange(500.0, 1100.0)
        self.spin_cone_dia.setValue(self.params.guide_cone_top_dia_mm)
        self.spin_cone_dia.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_cone_dia, 1, 1)

        l3.addWidget(QLabel("ROV Panel Width (mm):"), 1, 2)
        self.spin_rov_w = QDoubleSpinBox()
        self.spin_rov_w.setRange(500.0, 1400.0)
        self.spin_rov_w.setValue(self.params.rov_panel_width_mm)
        self.spin_rov_w.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_rov_w, 1, 3)

        l3.addWidget(QLabel("BOP Landing Load (kN):"), 2, 0)
        self.spin_bop_load = QDoubleSpinBox()
        self.spin_bop_load.setRange(1000.0, 12000.0)
        self.spin_bop_load.setValue(self.params.tree_bop_landing_load_kn)
        self.spin_bop_load.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_bop_load, 2, 1)

        l3.addWidget(QLabel("Snag Pull Force (kN):"), 2, 2)
        self.spin_snag = QDoubleSpinBox()
        self.spin_snag.setRange(200.0, 2500.0)
        self.spin_snag.setValue(self.params.snag_wireline_pull_kn)
        self.spin_snag.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_snag, 2, 3)

        self.tabs.addTab(tab3, "Guide Posts & Operational Loads")

        # Bottom Action Buttons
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
        self.params.mudmat_size_mm = self.spin_mat_sz.value()
        self.params.mudmat_height_mm = self.spin_mat_h.value()
        self.params.base_plate_thk_mm = self.spin_base_t.value()
        self.params.skirt_depth_mm = self.spin_skirt_d.value()
        self.params.soil_undrained_shear_kpa = self.spin_soil_su.value()
        self.params.gimbal_type = PgbGimbalType(self.combo_gimbal.currentText())
        self.params.conductor_bore_dia_mm = self.spin_bore_dia.value()
        self.params.conductor_housing_od_mm = self.spin_house_od.value()
        self.params.gimbal_swivel_angle_deg = self.spin_swivel_ang.value()
        self.params.gimbal_seat_thickness_mm = self.spin_gimbal_t.value()
        self.params.guide_post_spacing_mm = self.spin_post_spacing.value()
        self.params.guide_post_height_mm = self.spin_post_h.value()
        self.params.guide_cone_top_dia_mm = self.spin_cone_dia.value()
        self.params.rov_panel_width_mm = self.spin_rov_w.value()
        self.params.tree_bop_landing_load_kn = self.spin_bop_load.value()
        self.params.snag_wireline_pull_kn = self.spin_snag.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = SubseaChristmasTreeGuideBaseEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.guide_base_applied.emit(self.params)
        self.pgb_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.guide_base_applied.emit(self.params)
        self.pgb_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked

