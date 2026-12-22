"""
gui/dialogs/offshore_lifting_trunnion_dialog.py

Interactive Tekla-Themed Dialog for Offshore Heavy Lift Modular Trunnion & Pad-Eye
(Tekla Structures Macro S92 / DNV-ST-N001 / ISO 19901-6 Parity).
Features live 2D CAD elevation canvas, cable grommet sling angle visualization,
tubular trunnion barrel, outer keeper plate, internal diaphragms, and pad-eye cheek plates.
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

from core.offshore_lifting_trunnion_engine import (
    OffshoreLiftingTrunnionParameters, OffshoreLiftingTrunnionDesignReport,
    OffshoreLiftingTrunnionEngine, LiftPointType
)


class OffshoreLiftingTrunnionPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Offshore Heavy Lift Trunnion & Pad-Eye."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreLiftingTrunnionParameters()
        self.report: Optional[OffshoreLiftingTrunnionDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: OffshoreLiftingTrunnionParameters, report: OffshoreLiftingTrunnionDesignReport):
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

        origin_x = 90.0
        center_y = h / 2.0 + 30.0

        # Module Main Column / Wrapper Plate
        col_w = 40.0
        col_h = h - 60.0
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.drawRect(QRectF(origin_x - col_w, center_y - col_h / 2.0, col_w, col_h))

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(origin_x - col_w + 5), int(center_y - col_h / 2.0 + 20), "LEG / COLUMN")

        # Geometry scaling
        D_tr = self.params.trunnion_outer_dia_mm
        t_tr = self.params.trunnion_wall_thk_mm
        L_tr = self.params.trunnion_length_mm
        D_kp = self.params.keeper_plate_dia_mm
        t_kp = self.params.keeper_plate_thk_mm

        scale = min((w - origin_x - 140.0) / max(600.0, L_tr + 100.0), (h - 100.0) / max(800.0, D_kp))
        
        px_L_tr = L_tr * scale
        px_D_tr = D_tr * scale
        px_t_tr = max(2.0, t_tr * scale)
        px_D_kp = D_kp * scale
        px_t_kp = max(3.0, t_kp * scale)

        # 1. Trunnion Barrel Outer Body
        trunnion_rect = QRectF(origin_x, center_y - px_D_tr / 2.0, px_L_tr, px_D_tr)
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRect(trunnion_rect)

        # 2. Trunnion Internal Bore (Dashed / Hollow representation)
        px_bore = (D_tr - 2.0 * t_tr) * scale
        painter.setPen(QPen(QColor("#0369a1"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(origin_x), int(center_y - px_bore / 2.0), int(origin_x + px_L_tr), int(center_y - px_bore / 2.0))
        painter.drawLine(int(origin_x), int(center_y + px_bore / 2.0), int(origin_x + px_L_tr), int(center_y + px_bore / 2.0))

        # 3. Internal Diaphragms
        N_diaph = max(1, self.params.num_internal_diaphragms)
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        for d in range(N_diaph):
            pos_x = origin_x + (px_L_tr / (N_diaph + 1)) * (d + 1)
            painter.drawLine(int(pos_x), int(center_y - px_bore / 2.0), int(pos_x), int(center_y + px_bore / 2.0))

        # 4. Outer Keeper Plate
        keeper_rect = QRectF(origin_x + px_L_tr, center_y - px_D_kp / 2.0, px_t_kp, px_D_kp)
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRoundedRect(keeper_rect, 2, 2)

        # 5. Cable Grommet Sling Loop Outline
        w_sling = self.params.sling_bearing_width_mm * scale
        sling_cen_x = origin_x + (60.0 + self.params.sling_bearing_width_mm / 2.0) * scale
        sling_rad = px_D_tr / 2.0

        sling_ang_rad = math.radians(self.params.sling_angle_deg)
        sling_vec_len = min(w * 0.45, 180.0)
        end_x = sling_cen_x + sling_vec_len * math.cos(sling_ang_rad)
        end_y = (center_y - sling_rad) - sling_vec_len * math.sin(sling_ang_rad)

        painter.setPen(QPen(QColor("#22c55e"), 4, Qt.PenStyle.SolidLine))
        # Sling wrapping groove
        painter.drawArc(QRectF(sling_cen_x - w_sling / 2.0, center_y - sling_rad - 6, w_sling, 12), 0, 180 * 16)
        # Sling line reaching towards crane hook
        painter.drawLine(int(sling_cen_x), int(center_y - sling_rad), int(end_x), int(end_y))
        
        # Sling force vector arrow
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(int(end_x - 10), int(end_y - 8), f"F_sling ({self.params.sling_angle_deg:.0f} deg)")

        # 6. Pad-Eye Alternate Outline (if Pad-Eye geometry active or shown)
        if self.params.lift_point_type == LiftPointType.FABRICATED_PAD_EYE:
            pe_rad = self.params.padeye_outer_radius_mm * scale
            pe_hole = (self.params.padeye_pin_hole_dia_mm / 2.0) * scale
            pe_cen_x = origin_x + px_L_tr * 0.5
            pe_cen_y = center_y - px_D_tr / 2.0 - pe_rad * 0.8
            
            painter.setBrush(QBrush(QColor(245, 158, 11, 160)))
            painter.setPen(QPen(QColor("#f59e0b"), 2))
            painter.drawEllipse(QPointF(pe_cen_x, pe_cen_y), pe_rad, pe_rad)
            painter.setBrush(QBrush(QColor("#0d1117")))
            painter.setPen(QPen(QColor("#ffffff"), 1))
            painter.drawEllipse(QPointF(pe_cen_x, pe_cen_y), pe_hole, pe_hole)
            painter.drawText(int(pe_cen_x - 30), int(pe_cen_y - pe_rad - 6), "PAD-EYE CHEEK")

        # Annotations & Dimension Labels
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(origin_x + px_L_tr / 2.0 - 35), int(center_y + px_D_tr / 2.0 + 18), f"L = {L_tr:.0f} mm")
        painter.drawText(int(origin_x + px_L_tr + px_t_kp + 8), int(center_y), f"OD = {D_tr:.0f} mm (t={t_tr:.0f})")
        painter.drawText(int(origin_x + px_L_tr + px_t_kp + 8), int(center_y + 16), f"Keeper \u00d8{D_kp:.0f} mm")

        # Top Overlay Summary
        if self.report:
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            badge_color = QColor("#22c55e") if self.report.adequacy == "ADEQUATE" else QColor("#ef4444")
            painter.setPen(badge_color)
            painter.drawText(20, 25, f"STATUS: {self.report.adequacy} | Trunnion VM: {self.report.trunnion_von_mises_stress_mpa:.1f} MPa (util {self.report.trunnion_stress_utilization:.2f})")
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(QColor("#94a3b8"))
            painter.drawText(20, 42, f"Design Load: {self.report.factored_design_lift_load_kn:.0f} kN | Total SF: {self.report.total_safety_factor:.2f} (DAF {self.params.dynamic_amplification_factor_daf} \u00d7 SKF {self.params.sling_skew_factor_skf} \u00d7 TF {self.params.tilt_factor_tf} \u00d7 CoF {self.params.consequence_factor_cof})")


class OffshoreLiftingTrunnionDialog(QDialog):
    """Interactive CAD dialog for Tekla Macro S92 - Offshore Heavy Lift Trunnion & Pad-Eye."""

    component_modified = Signal(dict)
    trunnion_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreLiftingTrunnionParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Macro S92 - Offshore Heavy Lift Modular Trunnion & Pad-Eye")
        self.resize(840, 700)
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

        self.params = params or OffshoreLiftingTrunnionParameters()
        self.report = OffshoreLiftingTrunnionEngine.calculate_design(self.params)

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
        lbl_title = QLabel("Tekla Structures Macro S92 - Offshore Heavy Lift Modular Trunnion & Pad-Eye")
        lbl_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #38bdf8;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        lbl_std = QLabel("DNV-ST-N001 / ISO 19901-6 / AISC 360")
        lbl_std.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_std)
        main_layout.addWidget(header)

        # 2D Preview Widget
        self.preview_widget = OffshoreLiftingTrunnionPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=3)

        # Tab Widget for Parameters
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #334155; background: #0f172a; }
            QTabBar::tab { background: #1e293b; color: #94a3b8; padding: 6px 14px; margin-right: 2px; }
            QTabBar::tab:selected { background: #0284c7; color: #ffffff; font-weight: bold; }
        """)

        # Tab 1: Module Lift & DNV Safety Factors
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.addWidget(QLabel("Module Dry Mass (tonnes):"), 0, 0)
        self.spn_mass = QDoubleSpinBox()
        self.spn_mass.setRange(50.0, 10000.0)
        self.spn_mass.setSingleStep(50.0)
        l1.addWidget(self.spn_mass, 0, 1)

        l1.addWidget(QLabel("Number of Lift Points:"), 0, 2)
        self.spn_num_pts = QSpinBox()
        self.spn_num_pts.setRange(2, 8)
        l1.addWidget(self.spn_num_pts, 0, 3)

        l1.addWidget(QLabel("Sling Angle from Horiz (deg):"), 1, 0)
        self.spn_sling_angle = QDoubleSpinBox()
        self.spn_sling_angle.setRange(30.0, 85.0)
        self.spn_sling_angle.setSingleStep(5.0)
        l1.addWidget(self.spn_sling_angle, 1, 1)

        l1.addWidget(QLabel("Lift Point Type:"), 1, 2)
        self.cmb_lift_type = QComboBox()
        self.cmb_lift_type.addItems([e.value for e in LiftPointType])
        l1.addWidget(self.cmb_lift_type, 1, 3)

        l1.addWidget(QLabel("Dynamic Amp Factor (DAF):"), 2, 0)
        self.spn_daf = QDoubleSpinBox()
        self.spn_daf.setRange(1.00, 2.00)
        self.spn_daf.setSingleStep(0.05)
        l1.addWidget(self.spn_daf, 2, 1)

        l1.addWidget(QLabel("Sling Skew Factor (SKF):"), 2, 2)
        self.spn_skf = QDoubleSpinBox()
        self.spn_skf.setRange(1.00, 1.50)
        self.spn_skf.setSingleStep(0.05)
        l1.addWidget(self.spn_skf, 2, 3)

        l1.addWidget(QLabel("Tilt Factor (TF):"), 3, 0)
        self.spn_tf = QDoubleSpinBox()
        self.spn_tf.setRange(1.00, 1.30)
        self.spn_tf.setSingleStep(0.01)
        l1.addWidget(self.spn_tf, 3, 1)

        l1.addWidget(QLabel("Consequence Factor (CoF):"), 3, 2)
        self.spn_cof = QDoubleSpinBox()
        self.spn_cof.setRange(1.00, 1.50)
        self.spn_cof.setSingleStep(0.05)
        l1.addWidget(self.spn_cof, 3, 3)

        l1.addWidget(QLabel("Steel Yield fy (MPa):"), 4, 0)
        self.spn_yield = QDoubleSpinBox()
        self.spn_yield.setRange(235.0, 690.0)
        self.spn_yield.setSingleStep(10.0)
        l1.addWidget(self.spn_yield, 4, 1)

        self.tabs.addTab(tab1, "Lift Loads & DNV Factors")

        # Tab 2: Tubular Trunnion Geometry
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.addWidget(QLabel("Trunnion Outer Dia (mm):"), 0, 0)
        self.spn_trunnion_dia = QDoubleSpinBox()
        self.spn_trunnion_dia.setRange(200.0, 1500.0)
        self.spn_trunnion_dia.setSingleStep(25.0)
        l2.addWidget(self.spn_trunnion_dia, 0, 1)

        l2.addWidget(QLabel("Trunnion Wall Thk (mm):"), 0, 2)
        self.spn_trunnion_thk = QDoubleSpinBox()
        self.spn_trunnion_thk.setRange(10.0, 120.0)
        self.spn_trunnion_thk.setSingleStep(5.0)
        l2.addWidget(self.spn_trunnion_thk, 0, 3)

        l2.addWidget(QLabel("Trunnion Length (mm):"), 1, 0)
        self.spn_trunnion_len = QDoubleSpinBox()
        self.spn_trunnion_len.setRange(300.0, 2000.0)
        self.spn_trunnion_len.setSingleStep(50.0)
        l2.addWidget(self.spn_trunnion_len, 1, 1)

        l2.addWidget(QLabel("Sling Bearing Width (mm):"), 1, 2)
        self.spn_sling_width = QDoubleSpinBox()
        self.spn_sling_width.setRange(50.0, 600.0)
        self.spn_sling_width.setSingleStep(10.0)
        l2.addWidget(self.spn_sling_width, 1, 3)

        l2.addWidget(QLabel("Keeper Plate Dia (mm):"), 2, 0)
        self.spn_keeper_dia = QDoubleSpinBox()
        self.spn_keeper_dia.setRange(400.0, 2500.0)
        self.spn_keeper_dia.setSingleStep(50.0)
        l2.addWidget(self.spn_keeper_dia, 2, 1)

        l2.addWidget(QLabel("Keeper Plate Thk (mm):"), 2, 2)
        self.spn_keeper_thk = QDoubleSpinBox()
        self.spn_keeper_thk.setRange(15.0, 80.0)
        l2.addWidget(self.spn_keeper_thk, 2, 3)

        l2.addWidget(QLabel("Internal Diaphragms:"), 3, 0)
        self.spn_diaph = QSpinBox()
        self.spn_diaph.setRange(1, 6)
        l2.addWidget(self.spn_diaph, 3, 1)

        self.tabs.addTab(tab2, "Trunnion Geometry")

        # Tab 3: Fabricated Pad-Eye Configuration
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.addWidget(QLabel("Main Plate Thk (mm):"), 0, 0)
        self.spn_pe_main_thk = QDoubleSpinBox()
        self.spn_pe_main_thk.setRange(20.0, 200.0)
        l3.addWidget(self.spn_pe_main_thk, 0, 1)

        l3.addWidget(QLabel("Cheek Plate Thk each side (mm):"), 0, 2)
        self.spn_pe_chk_thk = QDoubleSpinBox()
        self.spn_pe_chk_thk.setRange(10.0, 150.0)
        l3.addWidget(self.spn_pe_chk_thk, 0, 3)

        l3.addWidget(QLabel("Pin Hole Diameter (mm):"), 1, 0)
        self.spn_pe_pin_dia = QDoubleSpinBox()
        self.spn_pe_pin_dia.setRange(50.0, 500.0)
        l3.addWidget(self.spn_pe_pin_dia, 1, 1)

        l3.addWidget(QLabel("Outer Edge Radius (mm):"), 1, 2)
        self.spn_pe_radius = QDoubleSpinBox()
        self.spn_pe_radius.setRange(100.0, 800.0)
        l3.addWidget(self.spn_pe_radius, 1, 3)

        self.tabs.addTab(tab3, "Fabricated Pad-Eye")

        main_layout.addWidget(self.tabs, stretch=2)

        # Calculation Summary Results Box
        grp_results = QGroupBox("DNV-ST-N001 / ISO 19901-6 Heavy Lift Engineering Verification")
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

        self.spn_mass.valueChanged.connect(self._recalculate)
        self.spn_num_pts.valueChanged.connect(self._recalculate)
        self.spn_sling_angle.valueChanged.connect(self._recalculate)
        self.cmb_lift_type.currentIndexChanged.connect(self._recalculate)
        self.spn_daf.valueChanged.connect(self._recalculate)
        self.spn_skf.valueChanged.connect(self._recalculate)
        self.spn_tf.valueChanged.connect(self._recalculate)
        self.spn_cof.valueChanged.connect(self._recalculate)
        self.spn_yield.valueChanged.connect(self._recalculate)
        self.spn_trunnion_dia.valueChanged.connect(self._recalculate)
        self.spn_trunnion_thk.valueChanged.connect(self._recalculate)
        self.spn_trunnion_len.valueChanged.connect(self._recalculate)
        self.spn_sling_width.valueChanged.connect(self._recalculate)
        self.spn_keeper_dia.valueChanged.connect(self._recalculate)
        self.spn_keeper_thk.valueChanged.connect(self._recalculate)
        self.spn_diaph.valueChanged.connect(self._recalculate)
        self.spn_pe_main_thk.valueChanged.connect(self._recalculate)
        self.spn_pe_chk_thk.valueChanged.connect(self._recalculate)
        self.spn_pe_pin_dia.valueChanged.connect(self._recalculate)
        self.spn_pe_radius.valueChanged.connect(self._recalculate)

    def _load_params_to_ui(self):
        p = self.params
        self.spn_mass.setValue(p.module_weight_tonnes)
        self.spn_num_pts.setValue(p.num_lift_points)
        self.spn_sling_angle.setValue(p.sling_angle_deg)
        self.cmb_lift_type.setCurrentText(p.lift_point_type.value)
        self.spn_daf.setValue(p.dynamic_amplification_factor_daf)
        self.spn_skf.setValue(p.sling_skew_factor_skf)
        self.spn_tf.setValue(p.tilt_factor_tf)
        self.spn_cof.setValue(p.consequence_factor_cof)
        self.spn_yield.setValue(p.yield_strength_mpa)
        self.spn_trunnion_dia.setValue(p.trunnion_outer_dia_mm)
        self.spn_trunnion_thk.setValue(p.trunnion_wall_thk_mm)
        self.spn_trunnion_len.setValue(p.trunnion_length_mm)
        self.spn_sling_width.setValue(p.sling_bearing_width_mm)
        self.spn_keeper_dia.setValue(p.keeper_plate_dia_mm)
        self.spn_keeper_thk.setValue(p.keeper_plate_thk_mm)
        self.spn_diaph.setValue(p.num_internal_diaphragms)
        self.spn_pe_main_thk.setValue(p.padeye_main_plate_thk_mm)
        self.spn_pe_chk_thk.setValue(p.padeye_cheek_plate_thk_mm)
        self.spn_pe_pin_dia.setValue(p.padeye_pin_hole_dia_mm)
        self.spn_pe_radius.setValue(p.padeye_outer_radius_mm)

    def _read_params_from_ui(self) -> OffshoreLiftingTrunnionParameters:
        return OffshoreLiftingTrunnionParameters(
            module_weight_tonnes=self.spn_mass.value(),
            num_lift_points=self.spn_num_pts.value(),
            sling_angle_deg=self.spn_sling_angle.value(),
            lift_point_type=LiftPointType(self.cmb_lift_type.currentText()),
            dynamic_amplification_factor_daf=self.spn_daf.value(),
            sling_skew_factor_skf=self.spn_skf.value(),
            tilt_factor_tf=self.spn_tf.value(),
            consequence_factor_cof=self.spn_cof.value(),
            yield_strength_mpa=self.spn_yield.value(),
            trunnion_outer_dia_mm=self.spn_trunnion_dia.value(),
            trunnion_wall_thk_mm=self.spn_trunnion_thk.value(),
            trunnion_length_mm=self.spn_trunnion_len.value(),
            sling_bearing_width_mm=self.spn_sling_width.value(),
            keeper_plate_dia_mm=self.spn_keeper_dia.value(),
            keeper_plate_thk_mm=self.spn_keeper_thk.value(),
            num_internal_diaphragms=self.spn_diaph.value(),
            padeye_main_plate_thk_mm=self.spn_pe_main_thk.value(),
            padeye_cheek_plate_thk_mm=self.spn_pe_chk_thk.value(),
            padeye_pin_hole_dia_mm=self.spn_pe_pin_dia.value(),
            padeye_outer_radius_mm=self.spn_pe_radius.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = OffshoreLiftingTrunnionEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        res_txt = (
            f"=== DNV-ST-N001 / ISO 19901-6 HEAVY LIFT VERIFICATION ===\n"
            f"Lift Loading:      Module W={self.params.module_weight_tonnes:.0f} t | Static Sling P={self.report.static_sling_load_kn:.0f} kN | Total SF={self.report.total_safety_factor:.3f}\n"
            f"Design Lift Load:  F_design={self.report.factored_design_lift_load_kn:.0f} kN (DAF={self.params.dynamic_amplification_factor_daf} \u00d7 SKF={self.params.sling_skew_factor_skf} \u00d7 TF={self.params.tilt_factor_tf} \u00d7 CoF={self.params.consequence_factor_cof})\n"
            f"Trunnion Barrel:   \u00d8{self.params.trunnion_outer_dia_mm:.0f}x{self.params.trunnion_wall_thk_mm:.0f} mm | Bending \u03c3={self.report.trunnion_bending_stress_mpa:.1f} MPa | Shear \u03c4={self.report.trunnion_shear_stress_mpa:.1f} MPa\n"
            f"Von Mises Stress:  \u03c3_vm={self.report.trunnion_von_mises_stress_mpa:.1f} MPa vs Allowable {self.report.trunnion_allowable_stress_mpa:.1f} MPa (util={self.report.trunnion_stress_utilization:.2f})\n"
            f"Bearing / Pad-Eye: Grommet Bearing p={self.report.sling_contact_bearing_stress_mpa:.1f} MPa | Pad-Eye Pin Bearing: {self.report.hole_bearing_stress_mpa:.1f} MPa\n"
            f"OVERALL STATUS:    {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        status_color = "#22c55e" if self.report.adequacy == "ADEQUATE" else "#ef4444"
        self.lbl_status.setStyleSheet(f"color: {status_color};")
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Trunnion VM Util: {self.report.trunnion_stress_utilization:.2f} | Grommet Util: {self.report.sling_bearing_utilization:.2f}")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "OFFSHORE_LIFTING_TRUNNION_S92", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.trunnion_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "OFFSHORE_LIFTING_TRUNNION_S92", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.trunnion_applied.emit(data)
