"""
gui/dialogs/topside_process_skid_dialog.py

Interactive Tekla-Themed Dialog for Topside Modular Process Skid Base Frame & Saddles
(Tekla Structures Component 1091 / API RP 2A / AISC 360 / DNV-OS-C101 Parity).
Features live 2D CAD elevation canvas, process vessel silhouette, 4-point gimbal bearings,
W-shape longitudinal skid girders, transverse transoms, and dynamic motion checks.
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

from core.topside_process_skid_engine import (
    TopsideProcessSkidParameters, TopsideProcessSkidDesignReport,
    TopsideProcessSkidEngine, SkidSupportType
)


class TopsideProcessSkidPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Topside Modular Process Skid Base Frame."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = TopsideProcessSkidParameters()
        self.report: Optional[TopsideProcessSkidDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: TopsideProcessSkidParameters, report: TopsideProcessSkidDesignReport):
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

        origin_x = 60.0
        ground_y = h - 65.0

        L_skid = self.params.skid_length_m
        H_skid = self.params.skid_height_m

        scale_x = (w - origin_x - 70.0) / max(6.0, L_skid)
        scale_y = (ground_y - 70.0) / max(3.0, H_skid + 0.8)
        scale = min(scale_x, scale_y)

        px_L = L_skid * scale
        px_d_girder = (self.params.main_girder_depth_mm / 1000.0) * scale

        # Platform Deck Baseline
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(int(origin_x - 30), int(ground_y), int(origin_x + px_L + 30), int(ground_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(int(origin_x - 25), int(ground_y + 16), "TOPSIDE MODULE DECK")

        # Gimbal Support Bearings
        span_x = self.params.support_span_x_m * scale
        sup1_x = origin_x + (px_L - span_x) / 2.0
        sup2_x = sup1_x + span_x
        gimbal_h = 16.0

        for sx in [sup1_x, sup2_x]:
            # Pedestal stool
            painter.setBrush(QBrush(QColor("#475569")))
            painter.setPen(QPen(QColor("#94a3b8"), 1))
            painter.drawRect(QRectF(sx - 12, ground_y - gimbal_h, 24, gimbal_h))
            # Gimbal spherical pivot
            painter.setBrush(QBrush(QColor("#f59e0b")))
            painter.drawEllipse(QPointF(sx, ground_y - gimbal_h), 5, 5)

        base_beam_y = ground_y - gimbal_h

        # Longitudinal Skid Girders (Dual W-shapes shown in elevation)
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRect(QRectF(origin_x, base_beam_y - px_d_girder, px_L, px_d_girder))

        # Flange outlines
        flg_thk_px = max(2.0, (self.params.main_girder_flange_thk_mm / 1000.0) * scale)
        painter.fillRect(QRectF(origin_x, base_beam_y - px_d_girder, px_L, flg_thk_px), QColor("#38bdf8"))
        painter.fillRect(QRectF(origin_x, base_beam_y - flg_thk_px, px_L, flg_thk_px), QColor("#38bdf8"))

        # Transoms (vertical stiffener lines across length)
        N_trans = max(2, self.params.num_cross_transoms)
        painter.setPen(QPen(QColor("#0369a1"), 2))
        for t in range(N_trans):
            tx = origin_x + (px_L / (N_trans - 1)) * t
            painter.drawLine(int(tx), int(base_beam_y - px_d_girder), int(tx), int(base_beam_y))

        # Superstructure Frame / Equipment Support Stools
        vessel_dia = (self.params.vessel_outer_diameter_mm / 1000.0) * scale
        vessel_len = (self.params.vessel_length_mm / 1000.0) * scale
        vessel_y = base_beam_y - px_d_girder - (self.params.equipment_cog_height_m * scale)
        vessel_x = origin_x + (px_L - vessel_len) / 2.0

        # Saddle support legs
        saddle1_x = vessel_x + vessel_len * 0.20
        saddle2_x = vessel_x + vessel_len * 0.80
        painter.setPen(QPen(QColor("#94a3b8"), 3))
        painter.drawLine(int(saddle1_x), int(base_beam_y - px_d_girder), int(saddle1_x), int(vessel_y + vessel_dia / 2.0))
        painter.drawLine(int(saddle2_x), int(base_beam_y - px_d_girder), int(saddle2_x), int(vessel_y + vessel_dia / 2.0))

        # Horizontal Process Vessel Silhouette (Pressure Separator)
        painter.setBrush(QBrush(QColor(16, 185, 129, 140)))
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.drawRoundedRect(QRectF(vessel_x, vessel_y - vessel_dia / 2.0, vessel_len, vessel_dia), vessel_dia / 2.0, vessel_dia / 2.0)

        # Nozzles on vessel
        painter.setBrush(QBrush(QColor("#34d399")))
        painter.drawRect(QRectF(vessel_x + vessel_len * 0.35, vessel_y - vessel_dia / 2.0 - 12, 10, 12))
        painter.drawRect(QRectF(vessel_x + vessel_len * 0.65, vessel_y - vessel_dia / 2.0 - 12, 10, 12))

        # Dynamic Acceleration Arrows (+Az heave, +Ax pitch)
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#eab308"), 2))
        cen_x = origin_x + px_L / 2.0
        # Vertical dynamic heave arrow
        painter.drawLine(int(cen_x), int(vessel_y), int(cen_x), int(vessel_y - 30))
        painter.drawText(int(cen_x + 6), int(vessel_y - 20), f"\u00b1{self.params.heave_accel_az_g:.2f}g (Heave)")
        # Lateral/longitudinal surge arrow
        painter.drawLine(int(cen_x), int(vessel_y), int(cen_x + 35), int(vessel_y))
        painter.drawText(int(cen_x + 10), int(vessel_y + 16), f"\u00b1{self.params.transverse_accel_ay_g:.2f}g (Roll)")

        # Dimension annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(origin_x + px_L / 2.0 - 40), int(ground_y + 32), f"Skid Length {L_skid:.1f} m")
        painter.drawText(int(vessel_x + vessel_len / 2.0 - 35), int(vessel_y), f"\u00d8{self.params.vessel_outer_diameter_mm:.0f} Vessel")

        # Top Overlay Summary
        if self.report:
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            badge_color = QColor("#22c55e") if self.report.adequacy == "ADEQUATE" else QColor("#ef4444")
            painter.setPen(badge_color)
            painter.drawText(20, 25, f"STATUS: {self.report.adequacy} | Biaxial Interaction: {self.report.girder_biaxial_interaction_ratio:.2f} | Deflection: {self.report.deflection_status}")
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(QColor("#94a3b8"))
            painter.drawText(20, 42, f"Total Mass: {self.report.total_operating_mass_tonnes:.1f} t | Dynamic V-Load: {self.report.factored_dynamic_vertical_load_kn:.0f} kN | Hydrotest Sag: {self.report.midspan_deflection_hydrotest_mm:.1f} mm (allow {self.report.allowable_deflection_mm:.1f} mm)")


class TopsideProcessSkidDialog(QDialog):
    """Interactive CAD dialog for Tekla Component 1091 - Topside Modular Process Skid Base Frame."""

    component_modified = Signal(dict)
    skid_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[TopsideProcessSkidParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Component 1091 - Topside Modular Process Skid Base Frame")
        self.resize(850, 710)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; font-family: 'Segoe UI', Arial, sans-serif; }
            QLabel { color: #cbd5e1; font-size: 11px; }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #1e293b; color: #f8fafc; border: 1px solid #334155;
                border-radius: 4px; padding: 4px 6px; font-size: 11px;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {
                border: 1px solid #38bdf8;
            }
            QPushButton {
                background-color: #0284c7; color: white; border: none;
                border-radius: 4px; padding: 6px 14px; font-weight: bold; font-size: 11px;
            }
            QPushButton:hover { background-color: #0369a1; }
            QPushButton#btnClose { background-color: #334155; }
            QPushButton#btnClose:hover { background-color: #475569; }
        """)

        self.params = params or TopsideProcessSkidParameters()
        self.report = TopsideProcessSkidEngine.calculate_design(self.params)

        self._init_ui()
        self._load_params_to_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Header Banner
        header = QFrame()
        header.setStyleSheet("background-color: #1e293b; border-radius: 6px; padding: 6px;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(10, 6, 10, 6)
        lbl_title = QLabel("Tekla Structures Component 1091 - Topside Modular Process Skid Base Frame")
        lbl_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #38bdf8;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        lbl_std = QLabel("API RP 2A / AISC 360 / DNV-OS-C101")
        lbl_std.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_std)
        main_layout.addWidget(header)

        # 2D Preview Widget
        self.preview_widget = TopsideProcessSkidPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=3)

        # Tab Widget for Parameters
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #334155; background: #0f172a; }
            QTabBar::tab { background: #1e293b; color: #94a3b8; padding: 6px 14px; margin-right: 2px; }
            QTabBar::tab:selected { background: #0284c7; color: #ffffff; font-weight: bold; }
        """)

        # Tab 1: Skid Frame & Supports
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.addWidget(QLabel("Skid Length (m):"), 0, 0)
        self.spn_length = QDoubleSpinBox()
        self.spn_length.setRange(4.0, 30.0)
        self.spn_length.setSingleStep(0.5)
        l1.addWidget(self.spn_length, 0, 1)

        l1.addWidget(QLabel("Skid Width (m):"), 0, 2)
        self.spn_width = QDoubleSpinBox()
        self.spn_width.setRange(2.0, 12.0)
        self.spn_width.setSingleStep(0.5)
        l1.addWidget(self.spn_width, 0, 3)

        l1.addWidget(QLabel("Skid Height (m):"), 1, 0)
        self.spn_height = QDoubleSpinBox()
        self.spn_height.setRange(1.5, 8.0)
        self.spn_height.setSingleStep(0.2)
        l1.addWidget(self.spn_height, 1, 1)

        l1.addWidget(QLabel("Support Mount Type:"), 1, 2)
        self.cmb_support = QComboBox()
        self.cmb_support.addItems([e.value for e in SkidSupportType])
        l1.addWidget(self.cmb_support, 1, 3)

        l1.addWidget(QLabel("Support Span X (m):"), 2, 0)
        self.spn_sup_span = QDoubleSpinBox()
        self.spn_sup_span.setRange(3.0, 25.0)
        self.spn_sup_span.setSingleStep(0.5)
        l1.addWidget(self.spn_sup_span, 2, 1)

        l1.addWidget(QLabel("Deck Hog/Sag Defl (mm):"), 2, 2)
        self.spn_deck_defl = QDoubleSpinBox()
        self.spn_deck_defl.setRange(0.0, 100.0)
        self.spn_deck_defl.setSingleStep(5.0)
        l1.addWidget(self.spn_deck_defl, 2, 3)

        self.tabs.addTab(tab1, "Skid Layout & Supports")

        # Tab 2: Main Girders & Transoms
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.addWidget(QLabel("Main Girder Depth (mm):"), 0, 0)
        self.spn_depth = QDoubleSpinBox()
        self.spn_depth.setRange(300.0, 1500.0)
        self.spn_depth.setSingleStep(25.0)
        l2.addWidget(self.spn_depth, 0, 1)

        l2.addWidget(QLabel("Flange Width (mm):"), 0, 2)
        self.spn_flg_w = QDoubleSpinBox()
        self.spn_flg_w.setRange(150.0, 500.0)
        self.spn_flg_w.setSingleStep(10.0)
        l2.addWidget(self.spn_flg_w, 0, 3)

        l2.addWidget(QLabel("Flange Thickness (mm):"), 1, 0)
        self.spn_flg_thk = QDoubleSpinBox()
        self.spn_flg_thk.setRange(10.0, 60.0)
        self.spn_flg_thk.setSingleStep(2.0)
        l2.addWidget(self.spn_flg_thk, 1, 1)

        l2.addWidget(QLabel("Web Thickness (mm):"), 1, 2)
        self.spn_web_thk = QDoubleSpinBox()
        self.spn_web_thk.setRange(6.0, 40.0)
        self.spn_web_thk.setSingleStep(1.0)
        l2.addWidget(self.spn_web_thk, 1, 3)

        l2.addWidget(QLabel("Cross Transoms Count:"), 2, 0)
        self.spn_transoms = QSpinBox()
        self.spn_transoms.setRange(3, 15)
        l2.addWidget(self.spn_transoms, 2, 1)

        l2.addWidget(QLabel("Steel Yield fy (MPa):"), 2, 2)
        self.spn_yield = QDoubleSpinBox()
        self.spn_yield.setRange(235.0, 690.0)
        self.spn_yield.setSingleStep(10.0)
        l2.addWidget(self.spn_yield, 2, 3)

        self.tabs.addTab(tab2, "Girders & Transoms")

        # Tab 3: Process Vessel Payload
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.addWidget(QLabel("Operating Mass (tonnes):"), 0, 0)
        self.spn_op_mass = QDoubleSpinBox()
        self.spn_op_mass.setRange(5.0, 500.0)
        self.spn_op_mass.setSingleStep(5.0)
        l3.addWidget(self.spn_op_mass, 0, 1)

        l3.addWidget(QLabel("Hydrotest Mass (tonnes):"), 0, 2)
        self.spn_ht_mass = QDoubleSpinBox()
        self.spn_ht_mass.setRange(5.0, 800.0)
        self.spn_ht_mass.setSingleStep(5.0)
        l3.addWidget(self.spn_ht_mass, 0, 3)

        l3.addWidget(QLabel("Equipment CoG Height (m):"), 1, 0)
        self.spn_cog_h = QDoubleSpinBox()
        self.spn_cog_h.setRange(0.5, 6.0)
        self.spn_cog_h.setSingleStep(0.1)
        l3.addWidget(self.spn_cog_h, 1, 1)

        l3.addWidget(QLabel("Vessel Outer Dia (mm):"), 1, 2)
        self.spn_vess_dia = QDoubleSpinBox()
        self.spn_vess_dia.setRange(600.0, 5000.0)
        self.spn_vess_dia.setSingleStep(100.0)
        l3.addWidget(self.spn_vess_dia, 1, 3)

        l3.addWidget(QLabel("Vessel Length (mm):"), 2, 0)
        self.spn_vess_len = QDoubleSpinBox()
        self.spn_vess_len.setRange(2000.0, 25000.0)
        self.spn_vess_len.setSingleStep(500.0)
        l3.addWidget(self.spn_vess_len, 2, 1)

        self.tabs.addTab(tab3, "Process Equipment Payload")

        # Tab 4: Dynamic Accelerations
        tab4 = QWidget()
        l4 = QGridLayout(tab4)
        l4.addWidget(QLabel("Heave Accel Az (g):"), 0, 0)
        self.spn_az = QDoubleSpinBox()
        self.spn_az.setRange(0.05, 1.20)
        self.spn_az.setSingleStep(0.05)
        l4.addWidget(self.spn_az, 0, 1)

        l4.addWidget(QLabel("Transverse Roll Ay (g):"), 0, 2)
        self.spn_ay = QDoubleSpinBox()
        self.spn_ay.setRange(0.05, 1.00)
        self.spn_ay.setSingleStep(0.05)
        l4.addWidget(self.spn_ay, 0, 3)

        l4.addWidget(QLabel("Longitudinal Surge Ax (g):"), 1, 0)
        self.spn_ax = QDoubleSpinBox()
        self.spn_ax.setRange(0.05, 0.80)
        self.spn_ax.setSingleStep(0.05)
        l4.addWidget(self.spn_ax, 1, 1)

        self.tabs.addTab(tab4, "Dynamic Accelerations")

        main_layout.addWidget(self.tabs, stretch=2)

        # Calculation Summary Results Box
        grp_results = QGroupBox("API RP 2A & AISC 360 Skid Frame Structural Verification")
        grp_results.setStyleSheet("QGroupBox { font-weight: bold; color: #38bdf8; border: 1px solid #334155; margin-top: 6px; padding-top: 10px; }")
        res_layout = QVBoxLayout(grp_results)

        self.lbl_results = QLabel()
        self.lbl_results.setFont(QFont("Consolas", 9))
        self.lbl_results.setStyleSheet("color: #e2e8f0; background: #020617; padding: 8px; border-radius: 4px;")
        res_layout.addWidget(self.lbl_results)

        self.lbl_status = QLabel()
        self.lbl_status.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        res_layout.addWidget(self.lbl_status)

        main_layout.addWidget(grp_results)

        # Dialog Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply")
        self.btn_modify = QPushButton("Modify")
        self.btn_get = QPushButton("Get")
        self.btn_close = QPushButton("Close")
        self.btn_close.setObjectName("btnClose")

        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_modify)
        btn_layout.addWidget(self.btn_get)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

        # Connect signals
        self.btn_close.clicked.connect(self.reject)
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_modify.clicked.connect(self._on_modify)
        self.btn_get.clicked.connect(self._load_params_to_ui)

        self.spn_length.valueChanged.connect(self._recalculate)
        self.spn_width.valueChanged.connect(self._recalculate)
        self.spn_height.valueChanged.connect(self._recalculate)
        self.cmb_support.currentIndexChanged.connect(self._recalculate)
        self.spn_sup_span.valueChanged.connect(self._recalculate)
        self.spn_deck_defl.valueChanged.connect(self._recalculate)
        self.spn_depth.valueChanged.connect(self._recalculate)
        self.spn_flg_w.valueChanged.connect(self._recalculate)
        self.spn_flg_thk.valueChanged.connect(self._recalculate)
        self.spn_web_thk.valueChanged.connect(self._recalculate)
        self.spn_transoms.valueChanged.connect(self._recalculate)
        self.spn_yield.valueChanged.connect(self._recalculate)
        self.spn_op_mass.valueChanged.connect(self._recalculate)
        self.spn_ht_mass.valueChanged.connect(self._recalculate)
        self.spn_cog_h.valueChanged.connect(self._recalculate)
        self.spn_vess_dia.valueChanged.connect(self._recalculate)
        self.spn_vess_len.valueChanged.connect(self._recalculate)
        self.spn_az.valueChanged.connect(self._recalculate)
        self.spn_ay.valueChanged.connect(self._recalculate)
        self.spn_ax.valueChanged.connect(self._recalculate)

    def _load_params_to_ui(self):
        p = self.params
        self.spn_length.setValue(p.skid_length_m)
        self.spn_width.setValue(p.skid_width_m)
        self.spn_height.setValue(p.skid_height_m)
        self.cmb_support.setCurrentText(p.support_type.value)
        self.spn_sup_span.setValue(p.support_span_x_m)
        self.spn_deck_defl.setValue(p.deck_deflection_hog_mm)
        self.spn_depth.setValue(p.main_girder_depth_mm)
        self.spn_flg_w.setValue(p.main_girder_flange_w_mm)
        self.spn_flg_thk.setValue(p.main_girder_flange_thk_mm)
        self.spn_web_thk.setValue(p.main_girder_web_thk_mm)
        self.spn_transoms.setValue(p.num_cross_transoms)
        self.spn_yield.setValue(p.yield_strength_mpa)
        self.spn_op_mass.setValue(p.equipment_operating_mass_tonnes)
        self.spn_ht_mass.setValue(p.equipment_hydrotest_mass_tonnes)
        self.spn_cog_h.setValue(p.equipment_cog_height_m)
        self.spn_vess_dia.setValue(p.vessel_outer_diameter_mm)
        self.spn_vess_len.setValue(p.vessel_length_mm)
        self.spn_az.setValue(p.heave_accel_az_g)
        self.spn_ay.setValue(p.transverse_accel_ay_g)
        self.spn_ax.setValue(p.longitudinal_accel_ax_g)

    def _read_params_from_ui(self) -> TopsideProcessSkidParameters:
        return TopsideProcessSkidParameters(
            skid_length_m=self.spn_length.value(),
            skid_width_m=self.spn_width.value(),
            skid_height_m=self.spn_height.value(),
            support_type=SkidSupportType(self.cmb_support.currentText()),
            support_span_x_m=self.spn_sup_span.value(),
            deck_deflection_hog_mm=self.spn_deck_defl.value(),
            main_girder_depth_mm=self.spn_depth.value(),
            main_girder_flange_w_mm=self.spn_flg_w.value(),
            main_girder_flange_thk_mm=self.spn_flg_thk.value(),
            main_girder_web_thk_mm=self.spn_web_thk.value(),
            num_cross_transoms=self.spn_transoms.value(),
            yield_strength_mpa=self.spn_yield.value(),
            equipment_operating_mass_tonnes=self.spn_op_mass.value(),
            equipment_hydrotest_mass_tonnes=self.spn_ht_mass.value(),
            equipment_cog_height_m=self.spn_cog_h.value(),
            vessel_outer_diameter_mm=self.spn_vess_dia.value(),
            vessel_length_mm=self.spn_vess_len.value(),
            heave_accel_az_g=self.spn_az.value(),
            transverse_accel_ay_g=self.spn_ay.value(),
            longitudinal_accel_ax_g=self.spn_ax.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = TopsideProcessSkidEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        res_txt = (
            f"=== API RP 2A / AISC 360 PROCESS SKID STRUCTURAL REPORT ===\n"
            f"Skid Weight:        Structural Steel: {self.report.skid_structural_mass_tonnes:.1f} t | Total Operating: {self.report.total_operating_mass_tonnes:.1f} t\n"
            f"Dynamic Loads:      Factored Vertical: {self.report.factored_dynamic_vertical_load_kn:.0f} kN | Factored Lateral: {self.report.factored_dynamic_lateral_force_kn:.0f} kN\n"
            f"Girder Moments:     M_vert={self.report.max_bending_moment_vertical_knm:.0f} kNm | M_lat={self.report.max_bending_moment_lateral_knm:.0f} kNm\n"
            f"Girder Stresses:    \u03c3_v={self.report.girder_bending_stress_vertical_mpa:.1f} MPa | \u03c3_h={self.report.girder_bending_stress_lateral_mpa:.1f} MPa\n"
            f"Biaxial Interaction:AISC H1-1 Ratio: {self.report.girder_biaxial_interaction_ratio:.2f} (allowable 1.00)\n"
            f"Skid Deflection:    Hydrotest Sag: {self.report.midspan_deflection_hydrotest_mm:.1f} mm vs Allowable {self.report.allowable_deflection_mm:.1f} mm ({self.report.deflection_status})\n"
            f"Gimbal Bearings:    Max Vertical Reaction: {self.report.max_support_reaction_kn:.0f} kN (util={self.report.bearing_utilization:.2f})\n"
            f"OVERALL STATUS:     {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        status_color = "#22c55e" if self.report.adequacy == "ADEQUATE" else "#ef4444"
        self.lbl_status.setStyleSheet(f"color: {status_color};")
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Biaxial Util: {self.report.girder_biaxial_interaction_ratio:.2f} | Gimbal Util: {self.report.bearing_utilization:.2f}")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "TOPSIDE_PROCESS_SKID_1091", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.skid_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "TOPSIDE_PROCESS_SKID_1091", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.skid_applied.emit(data)
