"""
gui/dialogs/crane_girder_dialog.py

Interactive Tekla-Themed Dialog for Crane Runway Girder & Rail Detailing (Macro S73 / S28).
Features live 2D CAD cross-section and elevation preview canvas with Gantrex clips,
deflection checks, and surge tie-back configuration.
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
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath, QLinearGradient
)

from core.crane_girder import (
    CraneRailType, RailClipType, SeatSupportType,
    CraneGirderParameters, CraneGirderResult, CraneGirderEngine
)


class CraneGirderPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering cross-section & elevation of Crane Runway Girder."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = CraneGirderParameters()
        self.result: Optional[CraneGirderResult] = None
        self.setMinimumSize(540, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0f1117; border-radius: 6px;")

    def update_data(self, params: CraneGirderParameters, result: CraneGirderResult):
        self.params = params
        self.result = result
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

        if not self.result:
            painter.end()
            return

        # Divide canvas: Left half = Cross-Section, Right half = Elevation View
        w_split = int(w * 0.45)

        # -------------------------------------------------------------
        # 1. LEFT: Cross-Section View (I-Beam Girder + Rail + Gantrex Clips)
        # -------------------------------------------------------------
        d = self.params.girder_depth_mm
        bf = self.params.flange_width_mm
        tf = self.params.flange_thickness_mm
        tw = self.params.web_thickness_mm
        pad = self.params.pad_thickness_mm if self.params.has_elastomeric_pad else 0.0
        rail_data = CraneGirderEngine.get_rail_spec(self.params.rail_type)
        hr = rail_data["h"]
        br_base = rail_data["b_base"]
        br_head = rail_data["b_head"]

        total_h_mm = d + pad + hr + (40.0 if self.params.has_surge_tie else 0.0)
        scale_cs = min((w_split - 80) / max(1.0, bf + 100.0), (h - 70) / max(1.0, total_h_mm))

        cs_cx = w_split / 2.0
        cs_base_y = h - 45.0

        # Draw I-Beam Girder Cross-Section
        # Bottom flange
        bf_px = bf * scale_cs
        tf_px = tf * scale_cs
        d_px = d * scale_cs
        tw_px = tw * scale_cs

        # Top flange top Y
        y_top_flange = cs_base_y - d_px

        # Girder geometry
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        painter.setBrush(QBrush(QColor(2, 132, 199, 45)))
        # Bottom flange
        painter.drawRect(QRectF(cs_cx - bf_px * 0.5, cs_base_y - tf_px, bf_px, tf_px))
        # Top flange
        painter.drawRect(QRectF(cs_cx - bf_px * 0.5, y_top_flange, bf_px, tf_px))
        # Web
        painter.drawRect(QRectF(cs_cx - tw_px * 0.5, y_top_flange + tf_px, tw_px, d_px - 2.0 * tf_px))

        # Elastomeric Pad
        if self.params.has_elastomeric_pad:
            pad_px = max(3.0, pad * scale_cs)
            pad_w_px = br_base * scale_cs
            painter.setPen(QPen(QColor("#262626"), 1))
            painter.setBrush(QBrush(QColor("#171717")))
            painter.drawRect(QRectF(cs_cx - pad_w_px * 0.5, y_top_flange - pad_px, pad_w_px, pad_px))
            y_rail_base = y_top_flange - pad_px
        else:
            y_rail_base = y_top_flange

        # Crane Rail Cross Section (Trapezoid base, web stem, bulb head)
        hr_px = hr * scale_cs
        br_base_px = br_base * scale_cs
        br_head_px = br_head * scale_cs

        rail_path = QPainterPath()
        # Bottom base
        rail_path.moveTo(cs_cx - br_base_px * 0.5, y_rail_base)
        rail_path.lineTo(cs_cx + br_base_px * 0.5, y_rail_base)
        rail_path.lineTo(cs_cx + br_base_px * 0.35, y_rail_base - hr_px * 0.25)
        # Web stem
        rail_path.lineTo(cs_cx + br_head_px * 0.25, y_rail_base - hr_px * 0.7)
        # Head
        rail_path.lineTo(cs_cx + br_head_px * 0.5, y_rail_base - hr_px * 0.75)
        rail_path.lineTo(cs_cx + br_head_px * 0.5, y_rail_base - hr_px)
        rail_path.lineTo(cs_cx - br_head_px * 0.5, y_rail_base - hr_px)
        rail_path.lineTo(cs_cx - br_head_px * 0.5, y_rail_base - hr_px * 0.75)
        rail_path.lineTo(cs_cx - br_head_px * 0.25, y_rail_base - hr_px * 0.7)
        rail_path.lineTo(cs_cx - br_base_px * 0.35, y_rail_base - hr_px * 0.25)
        rail_path.closeSubpath()

        painter.setPen(QPen(QColor("#eab308"), 1.5))
        painter.setBrush(QBrush(QColor(234, 179, 8, 120)))
        painter.drawPath(rail_path)

        # Gantrex Rail Clips (left and right clamping toes)
        clip_w_px = 22.0
        clip_h_px = 12.0
        painter.setPen(QPen(QColor("#f97316"), 1))
        painter.setBrush(QBrush(QColor(249, 115, 22, 190)))
        # Left clip
        painter.drawRoundedRect(QRectF(cs_cx - br_base_px * 0.5 - 10.0, y_rail_base - clip_h_px, clip_w_px, clip_h_px), 2, 2)
        # Right clip
        painter.drawRoundedRect(QRectF(cs_cx + br_base_px * 0.5 - 12.0, y_rail_base - clip_h_px, clip_w_px, clip_h_px), 2, 2)

        # Surge Tie-Back Plate (horizontal connecting plate)
        if self.params.has_surge_tie:
            painter.setPen(QPen(QColor("#10b981"), 1.2, Qt.PenStyle.DashLine))
            painter.setBrush(QBrush(QColor(16, 185, 129, 30)))
            painter.drawRect(QRectF(cs_cx + bf_px * 0.45, y_top_flange, 45.0, tf_px))
            painter.setPen(QColor("#10b981"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.drawText(QPointF(cs_cx + bf_px * 0.45 + 50.0, y_top_flange + 10.0), "Surge Tie")

        # Titles and Section Labels
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(15, 22, "CROSS-SECTION (GIRDER & RAIL)")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 38, f"Rail: {self.params.rail_type.value} | {self.params.rail_clip_type.value}")

        # -------------------------------------------------------------
        # 2. RIGHT: Longitudinal Elevation View
        # -------------------------------------------------------------
        painter.setPen(QPen(QColor(255, 255, 255, 30), 1))
        painter.drawLine(w_split, 15, w_split, h - 15)

        elev_x0 = w_split + 25.0
        elev_w = w - elev_x0 - 25.0
        L = self.params.span_mm
        scale_el = min(elev_w / max(1000.0, L), (h - 90) / max(1.0, total_h_mm))

        L_px = L * scale_el
        el_d_px = d * scale_el
        el_y_base = h - 55.0
        el_y_top = el_y_base - el_d_px

        # Draw Longitudinal Girder
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        painter.setBrush(QBrush(QColor(2, 132, 199, 40)))
        painter.drawRect(QRectF(elev_x0, el_y_top, L_px, el_d_px))

        # Vertical bearing stiffeners at ends
        stiff_w = max(3.0, 16.0 * scale_el)
        painter.fillRect(QRectF(elev_x0, el_y_top, stiff_w, el_d_px), QColor("#38bdf8"))
        painter.fillRect(QRectF(elev_x0 + L_px - stiff_w, el_y_top, stiff_w, el_d_px), QColor("#38bdf8"))

        # Crane Rail on top
        el_hr_px = max(3.0, hr * scale_el)
        el_pad_px = max(1.5, pad * scale_el) if self.params.has_elastomeric_pad else 0.0
        painter.setPen(QPen(QColor("#eab308"), 1))
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.drawRect(QRectF(elev_x0, el_y_top - el_pad_px - el_hr_px, L_px, el_hr_px))

        # Rail clips along girder length
        for cx in self.result.clip_positions_x:
            px = elev_x0 + cx * scale_el
            painter.setPen(QPen(QColor("#f97316"), 1))
            painter.setBrush(QBrush(QColor("#f97316")))
            painter.drawRect(QRectF(px - 2.0, el_y_top - el_pad_px - 4.0, 4.0, 5.0))

        # End Buffer Stop
        if self.params.has_end_buffer:
            buf_h_px = self.params.buffer_height_mm * scale_el
            painter.setPen(QPen(QColor("#ef4444"), 1))
            painter.setBrush(QBrush(QColor("#ef4444")))
            painter.drawRect(QRectF(elev_x0 + L_px - 14.0, el_y_top - el_pad_px - el_hr_px - buf_h_px, 14.0, buf_h_px + el_hr_px))

        # Wheel load arrows (2 wheels spaced 'a' apart)
        painter.setPen(QPen(QColor("#f43f5e"), 2))
        wheel_a = min(self.params.wheel_spacing_mm, L * 0.7)
        mid_x = elev_x0 + L_px * 0.5
        w1_x = mid_x - (wheel_a * 0.5) * scale_el
        w2_x = mid_x + (wheel_a * 0.5) * scale_el
        y_arrow_tip = el_y_top - el_pad_px - el_hr_px

        for wx in (w1_x, w2_x):
            painter.drawLine(QPointF(wx, y_arrow_tip - 24.0), QPointF(wx, y_arrow_tip))
            painter.drawLine(QPointF(wx - 4.0, y_arrow_tip - 6.0), QPointF(wx, y_arrow_tip))
            painter.drawLine(QPointF(wx + 4.0, y_arrow_tip - 6.0), QPointF(wx, y_arrow_tip))

        painter.setPen(QColor("#f43f5e"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(QPointF(mid_x - 38.0, y_arrow_tip - 28.0), f"P={self.result.design_wheel_v_kn:.0f}kN")

        # Elevation Titles and Deflection Badge
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w_split + 15, 22, "ELEVATION & LOAD TRAVERSAL")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(w_split + 15, 38, f"Span: {L:.0f} mm | Dynamic Factor: +{self.params.dynamic_impact_factor*100:.0f}%")

        # Safety Status Pill (bottom right)
        status_text = "SAFE (AISC DG7 / EN 1993-6)" if self.result.is_overall_safe else "CHECK REQUIRED"
        pill_col = QColor("#10b981") if self.result.is_overall_safe else QColor("#ef4444")
        pill_rect = QRectF(w - 225, h - 35, 210, 24)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(pill_col))
        painter.drawRoundedRect(pill_rect, 12, 12)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, status_text)

        painter.end()


class CraneGirderDialog(QDialog):
    """Tekla-standard dark theme modal dialog for Crane Runway Girder Detailing."""

    girder_applied = Signal(CraneGirderResult)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[CraneGirderParameters] = None):
        super().__init__(parent)
        self.params = params or CraneGirderParameters()
        self.result: Optional[CraneGirderResult] = None

        self.setWindowTitle("Crane Runway Girder & Rail Detailing (Macro S73)")
        self.resize(880, 620)
        self._apply_dark_theme()
        self._init_ui()
        self._recalculate()

    def _apply_dark_theme(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #12141a;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #2d3748;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 10px;
                color: #38bdf8;
                font-weight: bold;
            }
            QLabel {
                color: #94a3b8;
                font-size: 11px;
            }
            QDoubleSpinBox, QSpinBox, QComboBox, QLineEdit {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 4px 6px;
                color: #f8fafc;
                font-size: 11px;
            }
            QCheckBox {
                color: #e2e8f0;
                font-size: 11px;
            }
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
            QFrame#summaryCard {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 8px;
            }
        """)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(10)

        # Upper: 2D Live Preview Canvas
        self.preview_canvas = CraneGirderPreviewWidget(self)
        main_layout.addWidget(self.preview_canvas, stretch=4)

        # Middle: Configuration Grid
        mid_layout = QHBoxLayout()

        # Group 1: Girder Geometry
        grp_girder = QGroupBox("Girder Section (I-Beam)")
        g_layout = QGridLayout(grp_girder)
        g_layout.addWidget(QLabel("Span L (mm):"), 0, 0)
        self.spin_span = QDoubleSpinBox()
        self.spin_span.setRange(2000.0, 30000.0)
        self.spin_span.setValue(self.params.span_mm)
        self.spin_span.setSingleStep(500.0)
        g_layout.addWidget(self.spin_span, 0, 1)

        g_layout.addWidget(QLabel("Depth d (mm):"), 1, 0)
        self.spin_depth = QDoubleSpinBox()
        self.spin_depth.setRange(200.0, 2500.0)
        self.spin_depth.setValue(self.params.girder_depth_mm)
        g_layout.addWidget(self.spin_depth, 1, 1)

        g_layout.addWidget(QLabel("Flange Width (mm):"), 2, 0)
        self.spin_flange_w = QDoubleSpinBox()
        self.spin_flange_w.setRange(100.0, 800.0)
        self.spin_flange_w.setValue(self.params.flange_width_mm)
        g_layout.addWidget(self.spin_flange_w, 2, 1)

        g_layout.addWidget(QLabel("Flange Thk (mm):"), 3, 0)
        self.spin_flange_t = QDoubleSpinBox()
        self.spin_flange_t.setRange(8.0, 80.0)
        self.spin_flange_t.setValue(self.params.flange_thickness_mm)
        g_layout.addWidget(self.spin_flange_t, 3, 1)

        mid_layout.addWidget(grp_girder, stretch=1)

        # Group 2: Rail & Clamping System
        grp_rail = QGroupBox("Rail & Fasteners (DIN 536 / Gantrex)")
        r_layout = QGridLayout(grp_rail)

        r_layout.addWidget(QLabel("Rail Profile:"), 0, 0)
        self.combo_rail = QComboBox()
        for r_type in CraneRailType:
            self.combo_rail.addItem(r_type.value, r_type)
        self.combo_rail.setCurrentText(self.params.rail_type.value)
        r_layout.addWidget(self.combo_rail, 0, 1)

        r_layout.addWidget(QLabel("Clip Fastener:"), 1, 0)
        self.combo_clip = QComboBox()
        for c_type in RailClipType:
            self.combo_clip.addItem(c_type.value, c_type)
        self.combo_clip.setCurrentText(self.params.rail_clip_type.value)
        r_layout.addWidget(self.combo_clip, 1, 1)

        r_layout.addWidget(QLabel("Clip Spacing (mm):"), 2, 0)
        self.spin_clip_space = QDoubleSpinBox()
        self.spin_clip_space.setRange(300.0, 1200.0)
        self.spin_clip_space.setValue(self.params.clip_spacing_mm)
        r_layout.addWidget(self.spin_clip_space, 2, 1)

        self.chk_pad = QCheckBox("Elastomeric Pad (7mm)")
        self.chk_pad.setChecked(self.params.has_elastomeric_pad)
        r_layout.addWidget(self.chk_pad, 3, 0)

        self.chk_surge = QCheckBox("Surge Tie-Back Plate")
        self.chk_surge.setChecked(self.params.has_surge_tie)
        r_layout.addWidget(self.chk_surge, 3, 1)

        self.chk_buffer = QCheckBox("End Buffer Stop")
        self.chk_buffer.setChecked(self.params.has_end_buffer)
        r_layout.addWidget(self.chk_buffer, 4, 0, 1, 2)

        mid_layout.addWidget(grp_rail, stretch=1)

        # Group 3: Dynamic Crane Loading (AISC DG7 / EN 1993-6)
        grp_load = QGroupBox("Crane Loading (AISC DG7 / EN 1993-6)")
        l_layout = QGridLayout(grp_load)

        l_layout.addWidget(QLabel("Wheel Load (kN):"), 0, 0)
        self.spin_wheel_load = QDoubleSpinBox()
        self.spin_wheel_load.setRange(20.0, 1000.0)
        self.spin_wheel_load.setValue(self.params.wheel_load_vertical_kn)
        l_layout.addWidget(self.spin_wheel_load, 0, 1)

        l_layout.addWidget(QLabel("Wheel Spacing (mm):"), 1, 0)
        self.spin_wheel_a = QDoubleSpinBox()
        self.spin_wheel_a.setRange(500.0, 6000.0)
        self.spin_wheel_a.setValue(self.params.wheel_spacing_mm)
        l_layout.addWidget(self.spin_wheel_a, 1, 1)

        l_layout.addWidget(QLabel("Vertical Impact:"), 2, 0)
        self.spin_impact = QDoubleSpinBox()
        self.spin_impact.setRange(0.10, 0.50)
        self.spin_impact.setSingleStep(0.05)
        self.spin_impact.setValue(self.params.dynamic_impact_factor)
        l_layout.addWidget(self.spin_impact, 2, 1)

        l_layout.addWidget(QLabel("Lateral Surge (%):"), 3, 0)
        self.spin_surge = QDoubleSpinBox()
        self.spin_surge.setRange(0.05, 0.30)
        self.spin_surge.setSingleStep(0.05)
        self.spin_surge.setValue(self.params.lateral_surge_factor)
        l_layout.addWidget(self.spin_surge, 3, 1)

        mid_layout.addWidget(grp_load, stretch=1)
        main_layout.addLayout(mid_layout)

        # Lower: Structural Verification Cards
        summary_card = QFrame()
        summary_card.setObjectName("summaryCard")
        sc_layout = QHBoxLayout(summary_card)

        self.lbl_deflect_v = QLabel("Vertical Deflection: --")
        self.lbl_deflect_h = QLabel("Horizontal Deflection: --")
        self.lbl_stress = QLabel("Stress Utilization: --")
        self.lbl_weight = QLabel("Total Assembly Mass: --")

        sc_layout.addWidget(self.lbl_deflect_v)
        sc_layout.addWidget(self.lbl_deflect_h)
        sc_layout.addWidget(self.lbl_stress)
        sc_layout.addWidget(self.lbl_weight)
        main_layout.addWidget(summary_card)

        # Bottom Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.setStyleSheet("background-color: #334155;")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

        # Signals
        self.spin_span.valueChanged.connect(self._recalculate)
        self.spin_depth.valueChanged.connect(self._recalculate)
        self.spin_flange_w.valueChanged.connect(self._recalculate)
        self.spin_flange_t.valueChanged.connect(self._recalculate)
        self.combo_rail.currentIndexChanged.connect(self._recalculate)
        self.combo_clip.currentIndexChanged.connect(self._recalculate)
        self.spin_clip_space.valueChanged.connect(self._recalculate)
        self.chk_pad.stateChanged.connect(self._recalculate)
        self.chk_surge.stateChanged.connect(self._recalculate)
        self.chk_buffer.stateChanged.connect(self._recalculate)
        self.spin_wheel_load.valueChanged.connect(self._recalculate)
        self.spin_wheel_a.valueChanged.connect(self._recalculate)
        self.spin_impact.valueChanged.connect(self._recalculate)
        self.spin_surge.valueChanged.connect(self._recalculate)

    def _recalculate(self):
        rail_t = self.combo_rail.currentData() or CraneRailType.DIN_A75
        clip_t = self.combo_clip.currentData() or RailClipType.GANTREX_9120

        self.params = CraneGirderParameters(
            span_mm=self.spin_span.value(),
            girder_depth_mm=self.spin_depth.value(),
            flange_width_mm=self.spin_flange_w.value(),
            flange_thickness_mm=self.spin_flange_t.value(),
            rail_type=rail_t,
            rail_clip_type=clip_t,
            clip_spacing_mm=self.spin_clip_space.value(),
            has_elastomeric_pad=self.chk_pad.isChecked(),
            has_surge_tie=self.chk_surge.isChecked(),
            has_end_buffer=self.chk_buffer.isChecked(),
            wheel_load_vertical_kn=self.spin_wheel_load.value(),
            wheel_spacing_mm=self.spin_wheel_a.value(),
            dynamic_impact_factor=self.spin_impact.value(),
            lateral_surge_factor=self.spin_surge.value()
        )

        self.result = CraneGirderEngine.calculate(self.params)
        self.preview_canvas.update_data(self.params, self.result)

        # Update cards
        v_col = "#10b981" if self.result.deflection_limit_v_ratio >= 600.0 else "#ef4444"
        h_col = "#10b981" if self.result.deflection_limit_h_ratio >= 400.0 else "#ef4444"
        s_col = "#10b981" if self.result.is_stress_safe else "#ef4444"

        self.lbl_deflect_v.setText(f"Vertical: <b style='color:{v_col}'>{self.result.vertical_deflection_mm:.2f} mm (L/{self.result.deflection_limit_v_ratio:.0f})</b>")
        self.lbl_deflect_h.setText(f"Horizontal: <b style='color:{h_col}'>{self.result.horizontal_deflection_mm:.2f} mm (L/{self.result.deflection_limit_h_ratio:.0f})</b>")
        self.lbl_stress.setText(f"Stress Util: <b style='color:{s_col}'>{self.result.combined_utilization:.2f}</b>")
        self.lbl_weight.setText(f"Assembly Mass: <b>{self.result.total_assembly_weight_kg:.1f} kg</b>")

    def _on_apply(self):
        if self.result:
            self.girder_applied.emit(self.result)
        self.accept()
