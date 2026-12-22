"""
gui/dialogs/tiltup_bracing_dialog.py

Interactive Tekla-Themed Dialog for Precast / Tilt-Up Concrete Wall Panel Erection Bracing (Macro 1055).
Features live 2D CAD elevation and section canvas showing window openings, CoG marker,
lifting inserts, and temporary telescopic wind braces per TCA guidelines.
"""

from __future__ import annotations
import math
from typing import Optional, List

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QPushButton, QGroupBox, QWidget, QFrame, QSizePolicy, QTableWidget,
    QTableWidgetItem, QHeaderView
)
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath
)

from core.tiltup_bracing import (
    TiltUpInsertType, BracePipeSize, TiltUpOpening,
    TiltUpBracingParameters, TiltUpBracingResult, TiltUpBracingEngine
)


class TiltUpPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering panel elevation, cutouts, CoG, and pipe braces."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = TiltUpBracingParameters()
        self.result: Optional[TiltUpBracingResult] = None
        self.setMinimumSize(540, 290)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0f1117; border-radius: 6px;")

    def update_data(self, params: TiltUpBracingParameters, result: TiltUpBracingResult):
        self.params = params
        self.result = result
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Canvas background & grid
        painter.fillRect(0, 0, w, h, QColor("#0f1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.result:
            painter.end()
            return

        w_split = int(w * 0.58)

        # -------------------------------------------------------------
        # 1. LEFT: Front Elevation View (Panel, Openings, CoG, Lifting Inserts)
        # -------------------------------------------------------------
        W_mm = self.params.panel_width_mm
        H_mm = self.params.panel_height_mm
        margin_el = 40.0
        scale_el = min((w_split - margin_el * 2) / max(1.0, W_mm), (h - 75.0) / max(1.0, H_mm))

        p_w_px = W_mm * scale_el
        p_h_px = H_mm * scale_el
        el_x0 = (w_split - p_w_px) * 0.5
        el_y0 = h - 45.0 - p_h_px

        # Draw Concrete Panel Body
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor(148, 163, 184, 45)))
        painter.drawRect(QRectF(el_x0, el_y0, p_w_px, p_h_px))

        # Openings (Windows/Doors)
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.setBrush(QBrush(QColor("#0f1117")))
        for op in self.params.openings:
            op_x = el_x0 + op.x_mm * scale_el
            op_y = (el_y0 + p_h_px) - (op.y_mm + op.height_mm) * scale_el
            op_w = op.width_mm * scale_el
            op_h = op.height_mm * scale_el
            painter.drawRect(QRectF(op_x, op_y, op_w, op_h))

        # Center of Gravity (CoG) Symbol: Circle with crosshairs
        cog_px_x = el_x0 + self.result.cog_x_mm * scale_el
        cog_px_y = (el_y0 + p_h_px) - self.result.cog_y_mm * scale_el
        r_cog = 8.0

        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawEllipse(QPointF(cog_px_x, cog_px_y), r_cog, r_cog)
        painter.drawLine(QPointF(cog_px_x - r_cog - 4, cog_px_y), QPointF(cog_px_x + r_cog + 4, cog_px_y))
        painter.drawLine(QPointF(cog_px_x, cog_px_y - r_cog - 4), QPointF(cog_px_x, cog_px_y + r_cog + 4))

        painter.setPen(QColor("#ef4444"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(QPointF(cog_px_x + 12.0, cog_px_y - 2.0), f"CoG ({self.result.panel_mass_tonnes:.1f}t)")

        # Lifting Inserts & Rigging Slings
        n_lift = self.params.num_lift_inserts
        hook_x = el_x0 + p_w_px * 0.5
        hook_y = max(15.0, el_y0 - 25.0)

        # Crane Hook
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.drawEllipse(QPointF(hook_x, hook_y), 4.0, 4.0)

        # Insert points on panel face
        lift_y_mm = H_mm * 0.65
        lift_y_px = (el_y0 + p_h_px) - lift_y_mm * scale_el
        spacing_lift = W_mm / (n_lift + 1)

        painter.setPen(QPen(QColor("#eab308"), 1, Qt.PenStyle.DashLine))
        for i in range(n_lift):
            lx = el_x0 + (i + 1) * spacing_lift * scale_el
            # Draw sling cable to crane hook
            painter.drawLine(QPointF(hook_x, hook_y), QPointF(lx, lift_y_px))
            # Draw insert disc
            painter.fillRect(QRectF(lx - 3.0, lift_y_px - 3.0, 6.0, 6.0), QColor("#eab308"))

        # Titles
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(15, 22, f"PANEL ELEVATION -- {self.params.panel_name}")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 38, f"Size: {W_mm:.0f}x{H_mm:.0f}x{self.params.panel_thickness_mm:.0f} mm | Mass: {self.result.panel_mass_tonnes:.2f} t")

        # -------------------------------------------------------------
        # 2. RIGHT: Side Elevation / Pipe Brace Section
        # -------------------------------------------------------------
        painter.setPen(QPen(QColor(255, 255, 255, 30), 1))
        painter.drawLine(w_split, 15, w_split, h - 15)

        sec_x0 = w_split + 35.0
        sec_y_base = h - 45.0
        t_px = max(6.0, self.params.panel_thickness_mm * scale_el * 1.5)
        sec_h_px = p_h_px

        # Floor Slab Line
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(sec_x0 - 15, sec_y_base, w - 15, sec_y_base)

        # Vertical Panel Section
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.setBrush(QBrush(QColor(148, 163, 184, 80)))
        painter.drawRect(QRectF(sec_x0, sec_y_base - sec_h_px, t_px, sec_h_px))

        # Telescopic Pipe Brace (inclined from panel wall bracket down to slab anchor)
        h_brace_px = self.result.brace_attach_height_mm * scale_el
        d_slab_px = min(w - sec_x0 - t_px - 25.0, self.params.brace_slab_dist_mm * scale_el)

        pt_wall = QPointF(sec_x0 + t_px, sec_y_base - h_brace_px)
        pt_slab = QPointF(sec_x0 + t_px + d_slab_px, sec_y_base)

        painter.setPen(QPen(QColor("#f59e0b"), 3))
        painter.drawLine(pt_wall, pt_slab)

        # Wall bracket and floor shoe
        painter.setPen(QPen(QColor("#d97706"), 1))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRect(QRectF(pt_wall.x() - 2.0, pt_wall.y() - 5.0, 7.0, 10.0))
        painter.drawRect(QRectF(pt_slab.x() - 6.0, pt_slab.y() - 4.0, 12.0, 5.0))

        # Angle annotation
        painter.setPen(QColor("#f59e0b"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(QPointF(pt_wall.x() + d_slab_px * 0.45, sec_y_base - h_brace_px * 0.5 - 5.0),
                         f"{self.result.brace_axial_force_kn:.1f} kN ({self.result.brace_angle_deg:.0f}\u00b0)")

        # Section Titles
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w_split + 15, 22, "TCA WIND BRACING SECTION")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(w_split + 15, 38, f"{self.params.num_braces}x {self.params.brace_pipe_size.value}")

        # Overall Status Badge (bottom right)
        status_text = "SAFE (TCA / OSHA / ACI 318)" if self.result.is_overall_safe else "OVERLOADED"
        pill_col = QColor("#10b981") if self.result.is_overall_safe else QColor("#ef4444")
        pill_rect = QRectF(w - 220, h - 35, 205, 24)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(pill_col))
        painter.drawRoundedRect(pill_rect, 12, 12)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, status_text)

        painter.end()


class TiltUpBracingDialog(QDialog):
    """Tekla-standard dark theme modal dialog for Tilt-Up Wall Panel Bracing (Macro 1055)."""

    bracing_applied = Signal(TiltUpBracingResult)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[TiltUpBracingParameters] = None):
        super().__init__(parent)
        self.params = params or TiltUpBracingParameters()
        self.result: Optional[TiltUpBracingResult] = None

        self.setWindowTitle("Precast / Tilt-Up Wall Panel Erection Bracing (Component 1055)")
        self.resize(890, 630)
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
        self.preview_canvas = TiltUpPreviewWidget(self)
        main_layout.addWidget(self.preview_canvas, stretch=4)

        # Middle: Configuration Columns
        mid_layout = QHBoxLayout()

        # Col 1: Panel Dimensions
        grp_panel = QGroupBox("Wall Panel Geometry")
        p_layout = QGridLayout(grp_panel)

        p_layout.addWidget(QLabel("Width W (mm):"), 0, 0)
        self.spin_w = QDoubleSpinBox()
        self.spin_w.setRange(2000.0, 15000.0)
        self.spin_w.setValue(self.params.panel_width_mm)
        self.spin_w.setSingleStep(500.0)
        p_layout.addWidget(self.spin_w, 0, 1)

        p_layout.addWidget(QLabel("Height H (mm):"), 1, 0)
        self.spin_h = QDoubleSpinBox()
        self.spin_h.setRange(3000.0, 20000.0)
        self.spin_h.setValue(self.params.panel_height_mm)
        self.spin_h.setSingleStep(500.0)
        p_layout.addWidget(self.spin_h, 1, 1)

        p_layout.addWidget(QLabel("Thickness t (mm):"), 2, 0)
        self.spin_t = QDoubleSpinBox()
        self.spin_t.setRange(125.0, 500.0)
        self.spin_t.setValue(self.params.panel_thickness_mm)
        p_layout.addWidget(self.spin_t, 2, 1)

        p_layout.addWidget(QLabel("Concrete f'c (MPa):"), 3, 0)
        self.spin_fc = QDoubleSpinBox()
        self.spin_fc.setRange(20.0, 60.0)
        self.spin_fc.setValue(self.params.concrete_fck)
        p_layout.addWidget(self.spin_fc, 3, 1)

        mid_layout.addWidget(grp_panel, stretch=1)

        # Col 2: Temporary Pipe Braces (TCA)
        grp_braces = QGroupBox("TCA Wind Braces")
        b_layout = QGridLayout(grp_braces)

        b_layout.addWidget(QLabel("Number of Braces:"), 0, 0)
        self.spin_num_braces = QSpinBox()
        self.spin_num_braces.setRange(2, 6)
        self.spin_num_braces.setValue(self.params.num_braces)
        b_layout.addWidget(self.spin_num_braces, 0, 1)

        b_layout.addWidget(QLabel("Pipe Section:"), 1, 0)
        self.combo_pipe = QComboBox()
        for p_size in BracePipeSize:
            self.combo_pipe.addItem(p_size.value, p_size)
        self.combo_pipe.setCurrentText(self.params.brace_pipe_size.value)
        b_layout.addWidget(self.combo_pipe, 1, 1)

        b_layout.addWidget(QLabel("Attach Ratio (H):"), 2, 0)
        self.spin_brace_h = QDoubleSpinBox()
        self.spin_brace_h.setRange(0.50, 0.85)
        self.spin_brace_h.setSingleStep(0.05)
        self.spin_brace_h.setValue(self.params.brace_height_ratio)
        b_layout.addWidget(self.spin_brace_h, 2, 1)

        b_layout.addWidget(QLabel("Slab Dist (mm):"), 3, 0)
        self.spin_slab_dist = QDoubleSpinBox()
        self.spin_slab_dist.setRange(2000.0, 15000.0)
        self.spin_slab_dist.setValue(self.params.brace_slab_dist_mm)
        self.spin_slab_dist.setSingleStep(500.0)
        b_layout.addWidget(self.spin_slab_dist, 3, 1)

        b_layout.addWidget(QLabel("Wind Speed (m/s):"), 4, 0)
        self.spin_wind = QDoubleSpinBox()
        self.spin_wind.setRange(15.0, 45.0)
        self.spin_wind.setValue(self.params.erection_wind_speed_m_s)
        b_layout.addWidget(self.spin_wind, 4, 1)

        mid_layout.addWidget(grp_braces, stretch=1)

        # Col 3: Rigging & Lifting Inserts
        grp_lift = QGroupBox("Rigging & Face Inserts")
        l_layout = QGridLayout(grp_lift)

        l_layout.addWidget(QLabel("Lift Inserts:"), 0, 0)
        self.spin_num_lift = QSpinBox()
        self.spin_num_lift.setRange(2, 8)
        self.spin_num_lift.setValue(self.params.num_lift_inserts)
        l_layout.addWidget(self.spin_num_lift, 0, 1)

        l_layout.addWidget(QLabel("Insert Type:"), 1, 0)
        self.combo_insert = QComboBox()
        for i_type in TiltUpInsertType:
            self.combo_insert.addItem(i_type.value, i_type)
        self.combo_insert.setCurrentText(self.params.insert_type.value)
        l_layout.addWidget(self.combo_insert, 1, 1)

        l_layout.addWidget(QLabel("Embedment (mm):"), 2, 0)
        self.spin_embed = QDoubleSpinBox()
        self.spin_embed.setRange(75.0, 300.0)
        self.spin_embed.setValue(self.params.insert_embedment_depth_mm)
        l_layout.addWidget(self.spin_embed, 2, 1)

        l_layout.addWidget(QLabel("Sling Angle (\u00b0):"), 3, 0)
        self.spin_sling = QDoubleSpinBox()
        self.spin_sling.setRange(45.0, 85.0)
        self.spin_sling.setValue(self.params.sling_angle_deg)
        l_layout.addWidget(self.spin_sling, 3, 1)

        l_layout.addWidget(QLabel("Suction Factor:"), 4, 0)
        self.spin_suction = QDoubleSpinBox()
        self.spin_suction.setRange(1.0, 2.0)
        self.spin_suction.setSingleStep(0.05)
        self.spin_suction.setValue(self.params.suction_factor)
        l_layout.addWidget(self.spin_suction, 4, 1)

        mid_layout.addWidget(grp_lift, stretch=1)
        main_layout.addLayout(mid_layout)

        # Lower: Structural Status Card
        summary_card = QFrame()
        summary_card.setObjectName("summaryCard")
        sc_layout = QHBoxLayout(summary_card)

        self.lbl_panel_wt = QLabel("Panel Weight: --")
        self.lbl_brace_force = QLabel("Brace Load / Cap: --")
        self.lbl_anchor = QLabel("Slab Anchor Uplift: --")
        self.lbl_lift = QLabel("Lift Insert / Breakout: --")

        sc_layout.addWidget(self.lbl_panel_wt)
        sc_layout.addWidget(self.lbl_brace_force)
        sc_layout.addWidget(self.lbl_anchor)
        sc_layout.addWidget(self.lbl_lift)
        main_layout.addWidget(summary_card)

        # Bottom Buttons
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
        self.spin_w.valueChanged.connect(self._recalculate)
        self.spin_h.valueChanged.connect(self._recalculate)
        self.spin_t.valueChanged.connect(self._recalculate)
        self.spin_fc.valueChanged.connect(self._recalculate)
        self.spin_num_braces.valueChanged.connect(self._recalculate)
        self.combo_pipe.currentIndexChanged.connect(self._recalculate)
        self.spin_brace_h.valueChanged.connect(self._recalculate)
        self.spin_slab_dist.valueChanged.connect(self._recalculate)
        self.spin_wind.valueChanged.connect(self._recalculate)
        self.spin_num_lift.valueChanged.connect(self._recalculate)
        self.combo_insert.currentIndexChanged.connect(self._recalculate)
        self.spin_embed.valueChanged.connect(self._recalculate)
        self.spin_sling.valueChanged.connect(self._recalculate)
        self.spin_suction.valueChanged.connect(self._recalculate)

    def _recalculate(self):
        pipe_sz = self.combo_pipe.currentData() or BracePipeSize.PIPE_76
        ins_t = self.combo_insert.currentData() or TiltUpInsertType.FACE_LIFT_TWO_HOLE

        self.params = TiltUpBracingParameters(
            panel_name=self.params.panel_name,
            panel_width_mm=self.spin_w.value(),
            panel_height_mm=self.spin_h.value(),
            panel_thickness_mm=self.spin_t.value(),
            concrete_fck=self.spin_fc.value(),
            openings=self.params.openings,
            num_braces=self.spin_num_braces.value(),
            brace_pipe_size=pipe_sz,
            brace_height_ratio=self.spin_brace_h.value(),
            brace_slab_dist_mm=self.spin_slab_dist.value(),
            erection_wind_speed_m_s=self.spin_wind.value(),
            num_lift_inserts=self.spin_num_lift.value(),
            insert_type=ins_t,
            insert_embedment_depth_mm=self.spin_embed.value(),
            sling_angle_deg=self.spin_sling.value(),
            suction_factor=self.spin_suction.value()
        )

        self.result = TiltUpBracingEngine.calculate(self.params)
        self.preview_canvas.update_data(self.params, self.result)

        b_col = "#10b981" if self.result.is_brace_safe else "#ef4444"
        l_col = "#10b981" if self.result.is_lift_safe else "#ef4444"

        self.lbl_panel_wt.setText(f"Panel Mass: <b>{self.result.panel_mass_tonnes:.2f} t ({self.result.panel_volume_m3:.2f} m\u00b3)</b>")
        self.lbl_brace_force.setText(f"Brace: <b style='color:{b_col}'>{self.result.brace_axial_force_kn:.1f} / {self.result.brace_buckling_capacity_kn:.1f} kN (\u03b7={self.result.brace_utilization:.2f})</b>")
        self.lbl_anchor.setText(f"Anchor Uplift: <b>{self.result.anchor_pullout_force_kn:.1f} kN</b>")
        self.lbl_lift.setText(f"Lift Insert: <b style='color:{l_col}'>{self.result.load_per_insert_kn:.1f} / {self.result.insert_breakout_capacity_kn:.1f} kN</b>")

    def _on_apply(self):
        if self.result:
            self.bracing_applied.emit(self.result)
        self.accept()
