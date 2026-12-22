"""
gui/dialogs/box_girder_dialog.py

Interactive Tekla-Themed Dialog for Trapezoidal Steel Box & Tub Girder Systems
(Tekla Structures Macro S99 / AASHTO LRFD / EN 1993-1-5 Parity).
Features live 2D CAD cross-section & internal bracing preview canvas, Bredt-Batho
torsional analysis, and intermediate K-frame diaphragms.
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

from core.box_girder import (
    BoxGirderAlignment, InternalBracingType, BoxGirderParameters,
    BoxGirderDesignReport, BoxGirderEngine
)


class BoxGirderPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the trapezoidal tub cross-section and internal stiffeners."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = BoxGirderParameters()
        self.report: Optional[BoxGirderDesignReport] = None
        self.setMinimumSize(520, 270)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0f1117; border-radius: 6px;")

    def update_data(self, params: BoxGirderParameters, report: BoxGirderDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Background grid
        painter.fillRect(0, 0, w, h, QColor("#0f1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        # Cross section dimensions
        w_top = max(500.0, self.params.top_width_mm)
        w_bot = max(400.0, self.params.bottom_width_mm)
        d_girder = max(400.0, self.params.girder_depth_mm)
        w_flange = max(100.0, self.params.top_flange_width_mm)

        margin_x = 60.0
        margin_y = 50.0
        draw_w = w - 2 * margin_x
        draw_h = h - 2 * margin_y

        scale = min(draw_w / max(1.0, w_top + 2 * w_flange), draw_h / max(1.0, d_girder))

        cx = w / 2.0
        cy = margin_y + draw_h / 2.0

        top_y = cy - (d_girder / 2.0) * scale
        bot_y = cy + (d_girder / 2.0) * scale

        half_top = (w_top / 2.0) * scale
        half_bot = (w_bot / 2.0) * scale
        tf_s = max(2.0, self.params.top_flange_thk_mm * scale * 1.5)
        bf_s = max(2.0, self.params.bottom_flange_thk_mm * scale * 1.5)
        tw_s = max(2.0, self.params.web_thk_mm * scale * 1.5)

        # 1. Inclined Webs
        painter.setPen(QPen(QColor("#38bdf8"), tw_s))
        # Left Web
        painter.drawLine(int(cx - half_top), int(top_y), int(cx - half_bot), int(bot_y))
        # Right Web
        painter.drawLine(int(cx + half_top), int(top_y), int(cx + half_bot), int(bot_y))

        # 2. Bottom Flange
        painter.setPen(QPen(QColor("#38bdf8"), bf_s))
        painter.drawLine(int(cx - half_bot - 15 * scale), int(bot_y), int(cx + half_bot + 15 * scale), int(bot_y))

        # 3. Top Flanges (Left & Right)
        half_tf_w = (w_flange / 2.0) * scale
        painter.setPen(QPen(QColor("#0284c7"), tf_s))
        painter.drawLine(int(cx - half_top - half_tf_w), int(top_y), int(cx - half_top + half_tf_w), int(top_y))
        painter.drawLine(int(cx + half_top - half_tf_w), int(top_y), int(cx + half_top + half_tf_w), int(top_y))

        # 4. Bottom Longitudinal Stiffeners
        n_stiff = self.params.bottom_long_stiffeners_count
        if n_stiff > 0:
            stiff_spacing = (2.0 * half_bot) / (n_stiff + 1)
            painter.setPen(QPen(QColor("#f59e0b"), 2))
            for i in range(1, n_stiff + 1):
                sx = (cx - half_bot) + i * stiff_spacing
                sy_base = bot_y
                sy_top = bot_y - (self.params.bottom_stiffener_depth_mm * scale)
                painter.drawLine(int(sx), int(sy_base), int(sx), int(sy_top))

        # 5. Internal K-Bracing Diaphragm Cross Members
        painter.setPen(QPen(QColor("#10b981"), 1.5, Qt.PenStyle.DashDotLine))
        # Top strut
        painter.drawLine(int(cx - half_top), int(top_y + 10), int(cx + half_top), int(top_y + 10))
        # K diagonals to bottom center
        painter.drawLine(int(cx - half_top), int(top_y + 10), int(cx), int(bot_y - 10))
        painter.drawLine(int(cx + half_top), int(top_y + 10), int(cx), int(bot_y - 10))

        # 6. Manhole Opening Outline
        if self.params.has_access_manhole:
            mh_w = self.params.manhole_width_mm * scale
            mh_h = self.params.manhole_height_mm * scale
            painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
            painter.setBrush(QBrush(QColor(15, 23, 42, 160)))
            painter.drawRoundedRect(QRectF(cx - mh_w / 2.0, cy - mh_h / 2.0, mh_w, mh_h), 12, 12)
            painter.setFont(QFont("Segoe UI", 7))
            painter.setPen(QPen(QColor("#94a3b8")))
            painter.drawText(int(cx - 20), int(cy + 4), "MANHOLE")

        # 7. Dimensions & Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#f8fafc")))
        painter.drawText(int(cx - 50), int(top_y - 12), f"W_top: {self.params.top_width_mm:.0f} mm")
        painter.drawText(int(cx - 50), int(bot_y + 22), f"W_bot: {self.params.bottom_width_mm:.0f} mm")
        painter.drawText(int(cx + half_top + 15), int(cy), f"H: {self.params.girder_depth_mm:.0f} mm")

        # Status Badge
        badge_text = "PASS" if self.report.is_overall_ok else "OVERSTRESSED"
        badge_bg = QColor("#166534") if self.report.is_overall_ok else QColor("#991b1b")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(w - 110, 12, 98, 24, 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(Qt.GlobalColor.white))
        painter.drawText(w - 104, 28, badge_text)

        painter.end()


class BoxGirderDialog(QDialog):
    """
    Parametric CAD dialog for Heavy Steel Box & Tub Girder Systems
    (Tekla Macro S99 / AASHTO Parity).
    """
    box_girder_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Trapezoidal Steel Box Girder (S99)")
        self.resize(920, 680)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e222d;
                color: #e6e6e6;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #363c4e;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
                color: #38bdf8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
            QLabel {
                color: #c9d1d9;
            }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f1117;
                border: 1px solid #30363d;
                border-radius: 4px;
                padding: 4px 6px;
                color: #f0f6fc;
                selection-background-color: #0284c7;
            }
            QTabWidget::pane {
                border: 1px solid #30363d;
                background-color: #161b22;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0d1117;
                border: 1px solid #30363d;
                padding: 6px 14px;
                color: #8b949e;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #0284c7;
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton {
                background-color: #21262d;
                border: 1px solid #363c4e;
                border-radius: 4px;
                padding: 6px 14px;
                color: #c9d1d9;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #30363d;
                border-color: #8b949e;
            }
            QPushButton#primary_btn {
                background-color: #238636;
                border-color: #2ea043;
                color: #ffffff;
            }
            QPushButton#primary_btn:hover {
                background-color: #2ea043;
            }
        """)

        self.params = BoxGirderParameters()
        self.report: Optional[BoxGirderDesignReport] = None

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 1. Live 2D CAD Preview
        self.preview_widget = BoxGirderPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=2)

        # 2. Tabs
        self.tabs = QTabWidget()

        # Tab 1: Dimensions & Plates
        tab_plates = QWidget()
        l_plates = QGridLayout(tab_plates)

        l_plates.addWidget(QLabel("Girder Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_plates.addWidget(self.ed_name, 0, 1)

        l_plates.addWidget(QLabel("Span Length (mm):"), 0, 2)
        self.sp_span = QDoubleSpinBox()
        self.sp_span.setRange(5000.0, 120000.0)
        self.sp_span.setValue(self.params.span_length_mm)
        l_plates.addWidget(self.sp_span, 0, 3)

        l_plates.addWidget(QLabel("Top Width (mm):"), 1, 0)
        self.sp_w_top = QDoubleSpinBox()
        self.sp_w_top.setRange(500.0, 6000.0)
        self.sp_w_top.setValue(self.params.top_width_mm)
        l_plates.addWidget(self.sp_w_top, 1, 1)

        l_plates.addWidget(QLabel("Bottom Width (mm):"), 1, 2)
        self.sp_w_bot = QDoubleSpinBox()
        self.sp_w_bot.setRange(400.0, 5000.0)
        self.sp_w_bot.setValue(self.params.bottom_width_mm)
        l_plates.addWidget(self.sp_w_bot, 1, 3)

        l_plates.addWidget(QLabel("Girder Depth (mm):"), 2, 0)
        self.sp_depth = QDoubleSpinBox()
        self.sp_depth.setRange(500.0, 6000.0)
        self.sp_depth.setValue(self.params.girder_depth_mm)
        l_plates.addWidget(self.sp_depth, 2, 1)

        l_plates.addWidget(QLabel("Web Thickness (mm):"), 2, 2)
        self.sp_t_web = QDoubleSpinBox()
        self.sp_t_web.setRange(8.0, 60.0)
        self.sp_t_web.setValue(self.params.web_thk_mm)
        l_plates.addWidget(self.sp_t_web, 2, 3)

        l_plates.addWidget(QLabel("Top Flange Width (mm):"), 3, 0)
        self.sp_w_tf = QDoubleSpinBox()
        self.sp_w_tf.setRange(150.0, 1000.0)
        self.sp_w_tf.setValue(self.params.top_flange_width_mm)
        l_plates.addWidget(self.sp_w_tf, 3, 1)

        l_plates.addWidget(QLabel("Top Flange Thk (mm):"), 3, 2)
        self.sp_t_tf = QDoubleSpinBox()
        self.sp_t_tf.setRange(10.0, 100.0)
        self.sp_t_tf.setValue(self.params.top_flange_thk_mm)
        l_plates.addWidget(self.sp_t_tf, 3, 3)

        l_plates.addWidget(QLabel("Bottom Flange Thk (mm):"), 4, 0)
        self.sp_t_bf = QDoubleSpinBox()
        self.sp_t_bf.setRange(10.0, 120.0)
        self.sp_t_bf.setValue(self.params.bottom_flange_thk_mm)
        l_plates.addWidget(self.sp_t_bf, 4, 1)

        l_plates.addWidget(QLabel("Steel Grade:"), 4, 2)
        self.cb_grade = QComboBox()
        self.cb_grade.addItems(["S355 / Grade 50", "S460 / Grade 65", "S275 / Grade 36"])
        l_plates.addWidget(self.cb_grade, 4, 3)

        self.tabs.addTab(tab_plates, "Geometry & Plates")

        # Tab 2: Stiffeners & Diaphragms
        tab_stiff = QWidget()
        l_stiff = QGridLayout(tab_stiff)

        l_stiff.addWidget(QLabel("Bottom Stiffeners Count:"), 0, 0)
        self.sp_n_stiff = QSpinBox()
        self.sp_n_stiff.setRange(0, 8)
        self.sp_n_stiff.setValue(self.params.bottom_long_stiffeners_count)
        l_stiff.addWidget(self.sp_n_stiff, 0, 1)

        l_stiff.addWidget(QLabel("Stiffener Depth (mm):"), 0, 2)
        self.sp_stiff_d = QDoubleSpinBox()
        self.sp_stiff_d.setRange(50.0, 400.0)
        self.sp_stiff_d.setValue(self.params.bottom_stiffener_depth_mm)
        l_stiff.addWidget(self.sp_stiff_d, 0, 3)

        l_stiff.addWidget(QLabel("K-Frame Spacing (mm):"), 1, 0)
        self.sp_k_spacing = QDoubleSpinBox()
        self.sp_k_spacing.setRange(2000.0, 15000.0)
        self.sp_k_spacing.setValue(self.params.intermediate_diaphragm_spacing_mm)
        l_stiff.addWidget(self.sp_k_spacing, 1, 1)

        l_stiff.addWidget(QLabel("End Diaphragm Thk (mm):"), 1, 2)
        self.sp_end_dia_t = QDoubleSpinBox()
        self.sp_end_dia_t.setRange(15.0, 100.0)
        self.sp_end_dia_t.setValue(self.params.end_diaphragm_thk_mm)
        l_stiff.addWidget(self.sp_end_dia_t, 1, 3)

        self.chk_manhole = QCheckBox("Solid End Diaphragm Access Manhole")
        self.chk_manhole.setChecked(self.params.has_access_manhole)
        l_stiff.addWidget(self.chk_manhole, 2, 0, 1, 2)

        self.chk_top_truss = QCheckBox("Top Lateral Wind Truss")
        self.chk_top_truss.setChecked(self.params.has_top_lateral_truss)
        l_stiff.addWidget(self.chk_top_truss, 2, 2, 1, 2)

        self.tabs.addTab(tab_stiff, "Stiffeners & Bracing")

        # Tab 3: Loads & Code Checks
        tab_loads = QWidget()
        l_loads = QGridLayout(tab_loads)

        l_loads.addWidget(QLabel("Bending Moment M_ULS (kNm):"), 0, 0)
        self.sp_m_uls = QDoubleSpinBox()
        self.sp_m_uls.setRange(100.0, 500000.0)
        self.sp_m_uls.setValue(self.params.factored_moment_knm)
        l_loads.addWidget(self.sp_m_uls, 0, 1)

        l_loads.addWidget(QLabel("Shear Force V_ULS (kN):"), 0, 2)
        self.sp_v_uls = QDoubleSpinBox()
        self.sp_v_uls.setRange(50.0, 50000.0)
        self.sp_v_uls.setValue(self.params.factored_shear_kn)
        l_loads.addWidget(self.sp_v_uls, 0, 3)

        l_loads.addWidget(QLabel("Torsional Moment T_ULS (kNm):"), 1, 0)
        self.sp_t_uls = QDoubleSpinBox()
        self.sp_t_uls.setRange(0.0, 50000.0)
        self.sp_t_uls.setValue(self.params.factored_torsion_knm)
        l_loads.addWidget(self.sp_t_uls, 1, 1)

        self.tabs.addTab(tab_loads, "AASHTO Loads")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Design Check Summary Box
        self.grp_report = QGroupBox("AASHTO LRFD / Bredt-Batho Torsional Analysis Status")
        l_rep = QVBoxLayout(self.grp_report)
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setFont(QFont("Segoe UI", 9))
        self.lbl_status.setStyleSheet("color: #a5d6a7;")
        l_rep.addWidget(self.lbl_status)
        main_layout.addWidget(self.grp_report)

        # 4. Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_modify = QPushButton("Modify")
        self.btn_modify.clicked.connect(self._recalculate)
        btn_layout.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.setObjectName("primary_btn")
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        main_layout.addLayout(btn_layout)

        # Wire auto update signals
        for widget in [
            self.sp_span, self.sp_w_top, self.sp_w_bot, self.sp_depth,
            self.sp_t_web, self.sp_w_tf, self.sp_t_tf, self.sp_t_bf,
            self.sp_n_stiff, self.sp_stiff_d, self.sp_k_spacing,
            self.sp_end_dia_t, self.sp_m_uls, self.sp_v_uls, self.sp_t_uls
        ]:
            widget.valueChanged.connect(self._recalculate)
        self.chk_manhole.toggled.connect(self._recalculate)
        self.chk_top_truss.toggled.connect(self._recalculate)

    def _sync_params(self):
        self.params.name = self.ed_name.text()
        self.params.span_length_mm = self.sp_span.value()
        self.params.top_width_mm = self.sp_w_top.value()
        self.params.bottom_width_mm = self.sp_w_bot.value()
        self.params.girder_depth_mm = self.sp_depth.value()
        self.params.web_thk_mm = self.sp_t_web.value()
        self.params.top_flange_width_mm = self.sp_w_tf.value()
        self.params.top_flange_thk_mm = self.sp_t_tf.value()
        self.params.bottom_flange_thk_mm = self.sp_t_bf.value()
        self.params.bottom_long_stiffeners_count = self.sp_n_stiff.value()
        self.params.bottom_stiffener_depth_mm = self.sp_stiff_d.value()
        self.params.intermediate_diaphragm_spacing_mm = self.sp_k_spacing.value()
        self.params.end_diaphragm_thk_mm = self.sp_end_dia_t.value()
        self.params.has_access_manhole = self.chk_manhole.isChecked()
        self.params.has_top_lateral_truss = self.chk_top_truss.isChecked()
        self.params.factored_moment_knm = self.sp_m_uls.value()
        self.params.factored_shear_kn = self.sp_v_uls.value()
        self.params.factored_torsion_knm = self.sp_t_uls.value()

    def _recalculate(self):
        self._sync_params()
        engine = BoxGirderEngine(self.params)
        self.report = engine.calculate_design()
        self.preview_widget.update_data(self.params, self.report)

        # Update status text
        color = "#86efac" if self.report.is_overall_ok else "#fca5a5"
        summary = f"<b>{self.report.status_summary}</b> | Girder Mass: {self.report.total_steel_weight_kg:.0f} kg<br>"
        summary += f"Torsional Constant J: {self.report.torsional_constant_j_mm4:.2e} mm\u2074 | "
        summary += f"Von Mises Stress: {self.report.von_mises_stress_mpa:.1f} MPa / {self.report.allowable_stress_mpa:.1f} MPa | "
        summary += f"Live Load Deflection: {self.report.midspan_deflection_mm:.1f} mm vs Limit {self.report.deflection_limit_mm:.1f} mm (L/{self.report.deflection_ratio:.0f})"
        self.lbl_status.setText(summary)
        self.lbl_status.setStyleSheet(f"color: {color};")

    def _on_apply(self):
        self._recalculate()
        engine = BoxGirderEngine(self.params)
        elements = engine.generate_scene_elements()
        self.box_girder_applied.emit({
            "component_type": 99,
            "parameters": self.params,
            "report": self.report,
            "scene_elements": elements
        })
