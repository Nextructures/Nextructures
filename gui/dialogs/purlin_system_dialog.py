"""
gui/dialogs/purlin_system_dialog.py

Interactive Tekla-Themed Dialog for Cold-Formed Steel Z & C Purlin and Wall Girt Systems
(Tekla Structures System Component 1 / 102 / 74 Parity).
Features live 2D CAD cross-section & roof slope preview canvas, continuous lapping,
slotted angle cleats, anti-sag rod systems, and AISI S100 / EN 1993-1-3 calculations.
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

from core.purlin_system import (
    PurlinProfileType, PurlinLapType, CleatType, COLD_FORMED_CATALOG,
    PurlinSystemParameters, PurlinSystemDesignReport, PurlinSystemEngine
)


class PurlinPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering purlins on rafter flange, overlap, and cleats."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = PurlinSystemParameters()
        self.report: Optional[PurlinSystemDesignReport] = None
        self.setMinimumSize(540, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0f1117; border-radius: 6px;")

    def update_data(self, params: PurlinSystemParameters, report: PurlinSystemDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Dark grid background
        painter.fillRect(0, 0, w, h, QColor("#0f1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        # Viewport geometry: Draw a sloping rafter with purlins
        margin_x = 40.0
        draw_w = w - 2 * margin_x
        draw_h = h - 90.0

        theta_deg = self.params.roof_slope_deg
        theta_rad = math.radians(theta_deg)

        base_x = margin_x
        base_y = h - 50.0

        # Rafter top flange line
        rise = draw_w * math.tan(theta_rad)
        top_x = base_x + draw_w
        top_y = base_y - min(draw_h, rise)

        # Draw Rafter Flange
        painter.setPen(QPen(QColor("#4A6B82"), 8.0))
        painter.drawLine(int(base_x), int(base_y), int(top_x), int(top_y))

        # Draw Rafter Web (dashed below)
        painter.setPen(QPen(QColor("#33485E"), 2.0, Qt.PenStyle.DashLine))
        painter.drawLine(int(base_x), int(base_y + 16), int(top_x), int(top_y + 16))

        # Purlins along slope
        n_purlins = min(8, self.report.purlin_count_per_slope)
        spacing_screen = (draw_w / max(1, n_purlins - 1))

        d_purlin = self.report.spec.depth_mm * 0.18
        bf_purlin = self.report.spec.flange_top_mm * 0.22

        for i in range(n_purlins):
            t = i / max(1, n_purlins - 1)
            px = base_x + t * (top_x - base_x)
            py = base_y + t * (top_y - base_y)

            # Normal vector perpendicular to slope (upwards)
            nx = -math.sin(theta_rad)
            ny = -math.cos(theta_rad)

            # Draw Cleat on Rafter
            painter.setPen(QPen(QColor("#D4AF37"), 2.0))
            painter.setBrush(QBrush(QColor("#9E7B34")))
            cl_h = d_purlin * 0.75
            painter.drawLine(int(px), int(py), int(px + nx * cl_h), int(py + ny * cl_h))

            # Draw Z-Purlin Profile (Top flange, Web, Bottom flange)
            p_web_top_x = px + nx * d_purlin
            p_web_top_y = py + ny * d_purlin

            painter.setPen(QPen(QColor("#17b978"), 2.0))
            # Web
            painter.drawLine(int(px), int(py), int(p_web_top_x), int(p_web_top_y))
            # Top Flange (pointing right/up slope)
            tx = math.cos(theta_rad)
            ty = -math.sin(theta_rad)
            painter.drawLine(int(p_web_top_x), int(p_web_top_y), int(p_web_top_x + tx * bf_purlin), int(p_web_top_y + ty * bf_purlin))
            # Bottom Flange (pointing left/down slope)
            painter.drawLine(int(px), int(py), int(px - tx * bf_purlin), int(py - ty * bf_purlin))

            # Overlap double line indicator if continuous lapped
            if self.params.lap_type == PurlinLapType.CONTINUOUS_LAPPED:
                painter.setPen(QPen(QColor("#08d9d6"), 1.2, Qt.PenStyle.DotLine))
                painter.drawLine(int(px + 2), int(py + 2), int(p_web_top_x + 2), int(p_web_top_y + 2))

            # Anti-sag rod connecting purlins
            if self.params.has_anti_sag_rods and i > 0:
                t_prev = (i - 1) / max(1, n_purlins - 1)
                prev_px = base_x + t_prev * (top_x - base_x) + nx * (d_purlin * 0.5)
                prev_py = base_y + t_prev * (top_y - base_y) + ny * (d_purlin * 0.5)
                curr_px = px + nx * (d_purlin * 0.5)
                curr_py = py + ny * (d_purlin * 0.5)
                painter.setPen(QPen(QColor("#FF9F1C"), 1.5, Qt.PenStyle.DashDotLine))
                painter.drawLine(int(prev_px), int(prev_py), int(curr_px), int(curr_py))

        # Dimension / Angle Text
        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QPen(QColor("#a6b1e1"), 1.0))
        painter.drawText(int(base_x + 10), int(base_y + 25), f"Slope: {theta_deg:.1f}\u00b0 | Purlin spacing: {self.params.purlin_spacing_mm:.0f} mm")
        painter.drawText(int(top_x - 140), int(top_y - 10), f"Rafter Bay: {self.params.bay_spacing_mm:.0f} mm")

        # Top Status Banner
        ok = self.report.is_overall_ok
        status_bg = QColor(23, 185, 120, 45) if ok else QColor(255, 46, 99, 45)
        status_border = QColor("#17b978") if ok else QColor("#ff2e63")
        painter.fillRect(QRectF(10, 10, w - 20, 28), status_bg)
        painter.setPen(QPen(status_border, 1.2))
        painter.drawRect(QRectF(10, 10, w - 20, 28))

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(status_border)
        util_txt = (
            f"SPAN M: {self.report.bending_util_span*100:.1f}%  |  "
            f"LAP M: {self.report.bending_util_lap*100:.1f}%  |  "
            f"SAG ROD: {self.report.sag_rod_util*100:.1f}%  |  "
            f"DEFLECT: {self.report.deflection_mid_mm:.1f} / {self.report.deflection_limit_mm:.1f} mm  |  "
            f"{self.report.purlin_count_per_slope} PURLINS/SLOPE  |  {self.report.status_summary}"
        )
        painter.drawText(QRectF(15, 10, w - 30, 28), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, util_txt)

        painter.end()


class PurlinSystemDialog(QDialog):
    """
    Parametric Cold-Formed Steel Purlin & Girt Layout Dialog.
    Tekla Structures Component 1 / 102 / 74 Parity.
    """
    purlins_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Cold-Formed Z & C Purlin and Cleat System (1 / 102)")
        self.resize(900, 650)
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
                color: #58a6ff;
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
                selection-background-color: #1f6feb;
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
                background-color: #1f6feb;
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

        self.params = PurlinSystemParameters()
        self.report: Optional[PurlinSystemDesignReport] = None

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 1. Live Preview Canvas
        self.preview_widget = PurlinPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=2)

        # 2. Tab Widget for Parameters
        self.tabs = QTabWidget()

        # Tab 1: Catalog Profile & Spans
        tab_prof = QWidget()
        l_prof = QGridLayout(tab_prof)

        l_prof.addWidget(QLabel("Purlin Profile:"), 0, 0)
        self.cb_profile = QComboBox()
        self.cb_profile.addItems(list(COLD_FORMED_CATALOG.keys()))
        self.cb_profile.setCurrentText(self.params.profile_name)
        l_prof.addWidget(self.cb_profile, 0, 1)

        l_prof.addWidget(QLabel("Portal Bay Spacing (mm):"), 0, 2)
        self.sp_bay = QDoubleSpinBox()
        self.sp_bay.setRange(2000.0, 15000.0)
        self.sp_bay.setValue(self.params.bay_spacing_mm)
        l_prof.addWidget(self.sp_bay, 0, 3)

        l_prof.addWidget(QLabel("Purlin Centers (mm):"), 1, 0)
        self.sp_spacing = QDoubleSpinBox()
        self.sp_spacing.setRange(600.0, 3000.0)
        self.sp_spacing.setValue(self.params.purlin_spacing_mm)
        l_prof.addWidget(self.sp_spacing, 1, 1)

        l_prof.addWidget(QLabel("Slope Length (mm):"), 1, 2)
        self.sp_slope = QDoubleSpinBox()
        self.sp_slope.setRange(2000.0, 35000.0)
        self.sp_slope.setValue(self.params.slope_length_mm)
        l_prof.addWidget(self.sp_slope, 1, 3)

        l_prof.addWidget(QLabel("Roof Pitch (\u00b0):"), 2, 0)
        self.sp_pitch = QDoubleSpinBox()
        self.sp_pitch.setRange(1.0, 45.0)
        self.sp_pitch.setValue(self.params.roof_slope_deg)
        l_prof.addWidget(self.sp_pitch, 2, 1)

        l_prof.addWidget(QLabel("Number of Bays:"), 2, 2)
        self.sp_num_bays = QSpinBox()
        self.sp_num_bays.setRange(1, 30)
        self.sp_num_bays.setValue(self.params.num_bays)
        l_prof.addWidget(self.sp_num_bays, 2, 3)

        self.tabs.addTab(tab_prof, "Purlin Catalog & Profile")

        # Tab 2: Overlap & Cleats
        tab_lap = QWidget()
        l_lap = QGridLayout(tab_lap)

        l_lap.addWidget(QLabel("Lap Connection Type:"), 0, 0)
        self.cb_lap_type = QComboBox()
        self.cb_lap_type.addItems([lp.value for lp in PurlinLapType])
        l_lap.addWidget(self.cb_lap_type, 0, 1)

        l_lap.addWidget(QLabel("Lap Length each side (mm):"), 0, 2)
        self.sp_lap_len = QDoubleSpinBox()
        self.sp_lap_len.setRange(200.0, 2000.0)
        self.sp_lap_len.setValue(self.params.lap_length_mm)
        l_lap.addWidget(self.sp_lap_len, 0, 3)

        l_lap.addWidget(QLabel("Cleat Profile:"), 1, 0)
        self.cb_cleat_prof = QComboBox()
        self.cb_cleat_prof.addItems(["L100x75x8", "L150x90x8", "L125x75x8", "Pressed Bracket 6mm"])
        self.cb_cleat_prof.setCurrentText(self.params.cleat_profile)
        l_lap.addWidget(self.cb_cleat_prof, 1, 1)

        l_lap.addWidget(QLabel("Bolt Specification:"), 1, 2)
        self.cb_bolt = QComboBox()
        self.cb_bolt.addItems(["M12 Gr 4.6", "M16 Gr 8.8", "M12 Gr 8.8"])
        l_lap.addWidget(self.cb_bolt, 1, 3)

        l_lap.addWidget(QLabel("Slotted Hole Width (mm):"), 2, 0)
        self.sp_slot_w = QDoubleSpinBox()
        self.sp_slot_w.setRange(10.0, 25.0)
        self.sp_slot_w.setValue(self.params.slotted_hole_width_mm)
        l_lap.addWidget(self.sp_slot_w, 2, 1)

        l_lap.addWidget(QLabel("Slotted Hole Length (mm):"), 2, 2)
        self.sp_slot_l = QDoubleSpinBox()
        self.sp_slot_l.setRange(14.0, 45.0)
        self.sp_slot_l.setValue(self.params.slotted_hole_length_mm)
        l_lap.addWidget(self.sp_slot_l, 2, 3)

        self.tabs.addTab(tab_lap, "Cleat & Overlap Detailing")

        # Tab 3: Anti-Sag System & Fly Bracing
        tab_sag = QWidget()
        l_sag = QGridLayout(tab_sag)

        self.chk_sag_rods = QCheckBox("Enable Anti-Sag Rods")
        self.chk_sag_rods.setChecked(self.params.has_anti_sag_rods)
        l_sag.addWidget(self.chk_sag_rods, 0, 0)

        l_sag.addWidget(QLabel("Sag Rod Diameter (mm):"), 0, 2)
        self.sp_rod_dia = QDoubleSpinBox()
        self.sp_rod_dia.setRange(8.0, 24.0)
        self.sp_rod_dia.setValue(self.params.sag_rod_dia_mm)
        l_sag.addWidget(self.sp_rod_dia, 0, 3)

        self.chk_fly_brace = QCheckBox("Enable Rafter Fly Bracing")
        self.chk_fly_brace.setChecked(self.params.has_fly_bracing)
        l_sag.addWidget(self.chk_fly_brace, 1, 0)

        l_sag.addWidget(QLabel("Fly Brace Every N Purlins:"), 1, 2)
        self.sp_fly_freq = QSpinBox()
        self.sp_fly_freq.setRange(1, 4)
        self.sp_fly_freq.setValue(self.params.fly_brace_every_n_purlins)
        l_sag.addWidget(self.sp_fly_freq, 1, 3)

        self.tabs.addTab(tab_sag, "Anti-Sag & Fly Bracing")

        # Tab 4: Calculations & Notes
        tab_notes = QWidget()
        l_notes = QVBoxLayout(tab_notes)
        self.lbl_notes = QLabel()
        self.lbl_notes.setStyleSheet("font-family: Consolas; font-size: 11px; color: #58a6ff;")
        self.lbl_notes.setWordWrap(True)
        l_notes.addWidget(self.lbl_notes)
        self.tabs.addTab(tab_notes, "Calculations & Engineering Notes")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply Purlins")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_cancel = QPushButton("Close")

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_layout)

        # Wire Signals
        self.cb_profile.currentIndexChanged.connect(self._recalculate)
        self.sp_bay.valueChanged.connect(self._recalculate)
        self.sp_spacing.valueChanged.connect(self._recalculate)
        self.sp_slope.valueChanged.connect(self._recalculate)
        self.sp_pitch.valueChanged.connect(self._recalculate)
        self.sp_num_bays.valueChanged.connect(self._recalculate)
        self.cb_lap_type.currentIndexChanged.connect(self._recalculate)
        self.sp_lap_len.valueChanged.connect(self._recalculate)
        self.cb_cleat_prof.currentIndexChanged.connect(self._recalculate)
        self.cb_bolt.currentIndexChanged.connect(self._recalculate)
        self.chk_sag_rods.stateChanged.connect(self._recalculate)
        self.sp_rod_dia.valueChanged.connect(self._recalculate)
        self.chk_fly_brace.stateChanged.connect(self._recalculate)
        self.sp_fly_freq.valueChanged.connect(self._recalculate)

        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_cancel.clicked.connect(self.reject)

    def _sync_params(self):
        self.params.profile_name = self.cb_profile.currentText()
        self.params.bay_spacing_mm = self.sp_bay.value()
        self.params.purlin_spacing_mm = self.sp_spacing.value()
        self.params.slope_length_mm = self.sp_slope.value()
        self.params.roof_slope_deg = self.sp_pitch.value()
        self.params.num_bays = self.sp_num_bays.value()

        lap_txt = self.cb_lap_type.currentText()
        for lp in PurlinLapType:
            if lp.value == lap_txt:
                self.params.lap_type = lp
                break

        self.params.lap_length_mm = self.sp_lap_len.value()
        self.params.cleat_profile = self.cb_cleat_prof.currentText()
        self.params.bolt_grade = self.cb_bolt.currentText()
        self.params.slotted_hole_width_mm = self.sp_slot_w.value()
        self.params.slotted_hole_length_mm = self.sp_slot_l.value()
        self.params.has_anti_sag_rods = self.chk_sag_rods.isChecked()
        self.params.sag_rod_dia_mm = self.sp_rod_dia.value()
        self.params.has_fly_bracing = self.chk_fly_brace.isChecked()
        self.params.fly_brace_every_n_purlins = self.sp_fly_freq.value()

    def _recalculate(self):
        self._sync_params()
        self.report = PurlinSystemEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)
        self.lbl_notes.setText("\n".join(self.report.design_notes))

    def _on_apply(self):
        self._sync_params()
        self.report = PurlinSystemEngine.calculate_design(self.params)
        scene_elements = PurlinSystemEngine.generate_scene_elements(self.params)
        payload = {
            "component_type": 102,
            "component_name": "Cold-Formed Z/C Purlin & Cleat System (102)",
            "parameters": self.params,
            "report": self.report,
            "scene_elements": scene_elements
        }
        self.purlins_applied.emit(payload)
        self.accept()
