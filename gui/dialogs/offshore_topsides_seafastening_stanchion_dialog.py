"""
gui/dialogs/offshore_topsides_seafastening_stanchion_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Topsides Module Seafastening
Stanchion & Tubular Diagonal Grillage Tie (Tekla Macro S36).
Shortcut: Ctrl+Alt+Shift+N.
"""

import os
import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.offshore_topsides_seafastening_stanchion_engine import (
    OffshoreTopsidesSeafasteningStanchionParameters, OffshoreTopsidesSeafasteningStanchionReport,
    OffshoreTopsidesSeafasteningStanchionEngine, SeafasteningBraceConfig
)


class OffshoreTopsidesSeafasteningStanchionPreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the Offshore Topsides Seafastening Stanchion,
    HE 500 B column, diagonal tubular kicker strut, baseplate, gussets, top shear shoe,
    and shim pack.
    """

    def __init__(self, params: OffshoreTopsidesSeafasteningStanchionParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreTopsidesSeafasteningStanchionEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreTopsidesSeafasteningStanchionParameters, report: OffshoreTopsidesSeafasteningStanchionReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.58
        cy = h * 0.52

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        span_total_mm = p.stanchion_height_mm / math.tan(math.radians(p.diagonal_angle_deg)) + p.deck_base_length_mm
        scale = min(
            (w * 0.70) / max(100.0, span_total_mm),
            (h * 0.65) / max(100.0, p.stanchion_height_mm + p.deck_base_thk_mm + 250.0)
        )

        col_h_px = p.stanchion_height_mm * scale
        col_d_px = p.stanchion_depth_mm * scale
        base_l_px = p.deck_base_length_mm * scale
        base_t_px = p.deck_base_thk_mm * scale
        brace_d_px = p.diagonal_brace_od_mm * scale

        deck_y = cy + col_h_px / 2.0
        stanchion_top_y = deck_y - col_h_px

        # 1. Barge Deck Attachment Baseplate
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(cx - base_l_px / 2.0, deck_y, base_l_px, base_t_px))

        # 2. Main Stanchion Column (HE 500 B profile in elevation)
        col_x = cx - col_d_px / 2.0
        painter.setPen(QPen(QColor("#0ea5e9"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(col_x, stanchion_top_y, col_d_px, col_h_px))

        # Flange line accents (HE 500 B wide flange flanges)
        tf_px = p.stanchion_tf_mm * scale
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        painter.drawLine(int(col_x + tf_px), int(stanchion_top_y), int(col_x + tf_px), int(deck_y))
        painter.drawLine(int(col_x + col_d_px - tf_px), int(stanchion_top_y), int(col_x + col_d_px - tf_px), int(deck_y))

        # 3. Base Stiffener Triangular Gussets
        gusset_h_px = 300.0 * scale
        gusset_w_px = 140.0 * scale
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        painter.setBrush(QBrush(QColor(2, 132, 199, 140)))
        # Left gusset
        poly_g_left = QPolygonF([
            QPointF(col_x, deck_y),
            QPointF(col_x - gusset_w_px, deck_y),
            QPointF(col_x, deck_y - gusset_h_px)
        ])
        painter.drawPolygon(poly_g_left)
        # Right gusset
        poly_g_right = QPolygonF([
            QPointF(col_x + col_d_px, deck_y),
            QPointF(col_x + col_d_px + gusset_w_px, deck_y),
            QPointF(col_x + col_d_px, deck_y - gusset_h_px)
        ])
        painter.drawPolygon(poly_g_right)

        # 4. Diagonal Tubular Kicker Strut (45 deg sloped CHS tube)
        angle_rad = math.radians(p.diagonal_angle_deg)
        foot_dx_px = col_h_px / math.tan(angle_rad)
        foot_x = cx - foot_dx_px
        top_kicker_x = cx - col_d_px / 2.0

        painter.setPen(QPen(QColor("#64748b"), brace_d_px))
        painter.drawLine(int(foot_x), int(deck_y), int(top_kicker_x), int(stanchion_top_y + 40))

        # Kicker Deck Foot Gusset Shoe
        painter.setPen(QPen(QColor("#0ea5e9"), 2))
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.drawRect(QRectF(foot_x - 30, deck_y - 25, 60, 25))

        # Kicker Top Branch Gusset Bracket
        painter.drawRect(QRectF(top_kicker_x - 20, stanchion_top_y + 20, 25, 45))

        # 5. Top Module Shear Stopper Shoe Plate
        shoe_t_px = p.module_shoe_thk_mm * scale * 1.5
        shoe_w_px = col_d_px * 1.3
        shoe_x = cx - shoe_w_px / 2.0
        shoe_y = stanchion_top_y - shoe_t_px

        painter.setPen(QPen(QColor("#0369a1"), 2.5))
        painter.setBrush(QBrush(QColor(3, 105, 161, 200)))
        painter.drawRect(QRectF(shoe_x, shoe_y, shoe_w_px, shoe_t_px))

        # 6. Adjustable Leveling Shim Pack Plate
        shim_t_px = p.shim_pack_thk_mm * scale * 1.5
        shim_y = shoe_y - shim_t_px
        painter.setPen(QPen(QColor("#d97706"), 1.5))
        painter.setBrush(QBrush(QColor("#b45309")))
        painter.drawRect(QRectF(cx - col_d_px / 2.0, shim_y, col_d_px, shim_t_px))

        # 7. Topsides Module Bottom Chord Girder (Phantom outline)
        mod_beam_h_px = 60.0
        painter.setPen(QPen(QColor("#475569"), 2, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor(71, 85, 105, 100)))
        painter.drawRect(QRectF(cx - w * 0.35, shim_y - mod_beam_h_px, w * 0.70, mod_beam_h_px))

        # 8. Load Arrows (Barge Roll Shear & Downward Gravity)
        # Roll Shear Arrow (horizontal red arrow pushing right at module level)
        painter.setPen(QPen(QColor("#ef4444"), 3))
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.drawLine(int(cx - 180), int(shoe_y), int(cx - 50), int(shoe_y))
        poly_arr_shear = QPolygonF([
            QPointF(cx - 50, shoe_y),
            QPointF(cx - 65, shoe_y - 8),
            QPointF(cx - 65, shoe_y + 8)
        ])
        painter.drawPolygon(poly_arr_shear)

        # Downward Arrow (vertical yellow arrow pushing down onto stanchion)
        painter.setPen(QPen(QColor("#eab308"), 3))
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.drawLine(int(cx), int(shim_y - mod_beam_h_px - 40), int(cx), int(shim_y - mod_beam_h_px - 5))
        poly_arr_down = QPolygonF([
            QPointF(cx, shim_y - mod_beam_h_px - 5),
            QPointF(cx - 8, shim_y - mod_beam_h_px - 20),
            QPointF(cx + 8, shim_y - mod_beam_h_px - 20)
        ])
        painter.drawPolygon(poly_arr_down)

        # Dimension / Info HUD
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(16, 26, "Offshore Topsides Seafastening Stanchion (Tekla S36)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(16, 44, f"ISO 19902 / DNV-ST-N001 / ND 0030 | Column {p.stanchion_profile} (H={p.stanchion_height_mm:.0f}mm)")
        painter.drawText(16, 60, f"Diagonal Kicker: \u00d8{p.diagonal_brace_od_mm:.1f}x{p.diagonal_brace_thk_mm:.1f}mm @ {p.diagonal_angle_deg:.0f}\u00b0 ({r.diagonal_strut_force_kn:.1f} kN)")
        painter.drawText(16, 76, f"Roll Shear: {p.transport_shear_load_kn:.0f} kN | Downward: {p.transport_down_load_kn:.0f} kN (Stanchion P={r.stanchion_axial_force_kn:.1f} kN)")

        # Result badge
        status_bg = QColor("#15803d") if r.status == "PASS" else QColor("#b91c1c")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(status_bg))
        painter.drawRoundedRect(QRectF(w - 180, 16, 164, 48), 6, 6)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(int(w - 170), 34, f"{r.status}: Util {r.overall_utilization:.3f}")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(int(w - 170), 52, f"Gov: {r.governing_mode[:14]}")


class OffshoreTopsidesSeafasteningStanchionDialog(QDialog):
    """
    Parametric dialog for Offshore Topsides Seafastening Stanchion (Tekla Macro S36).
    Shortcut: Ctrl+Alt+Shift+N.
    """
    seafastening_applied = Signal(dict)

    def __init__(self, target_obj=None, parent=None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = OffshoreTopsidesSeafasteningStanchionParameters()
        self._updating = False

        self.setWindowTitle("Offshore Topsides Seafastening Stanchion (Macro S36)")
        self.resize(1020, 680)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        # Left panel: Input controls
        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Stanchion & Kicker Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_config = QComboBox()
        for t in SeafasteningBraceConfig:
            self.combo_config.addItem(t.value.replace("_", " ").title(), t)
        self.combo_config.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Bracing Configuration:", self.combo_config)

        self.spin_col_depth = QDoubleSpinBox()
        self.spin_col_depth.setRange(300.0, 900.0)
        self.spin_col_depth.setSuffix(" mm")
        self.spin_col_depth.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Stanchion Depth:", self.spin_col_depth)

        self.spin_col_width = QDoubleSpinBox()
        self.spin_col_width.setRange(200.0, 600.0)
        self.spin_col_width.setSuffix(" mm")
        self.spin_col_width.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Stanchion Flange Width:", self.spin_col_width)

        self.spin_col_height = QDoubleSpinBox()
        self.spin_col_height.setRange(800.0, 3500.0)
        self.spin_col_height.setSuffix(" mm")
        self.spin_col_height.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Stanchion Height:", self.spin_col_height)

        self.spin_brace_od = QDoubleSpinBox()
        self.spin_brace_od.setRange(168.3, 508.0)
        self.spin_brace_od.setSuffix(" mm")
        self.spin_brace_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Diagonal Brace OD:", self.spin_brace_od)

        self.spin_brace_thk = QDoubleSpinBox()
        self.spin_brace_thk.setRange(10.0, 40.0)
        self.spin_brace_thk.setSuffix(" mm")
        self.spin_brace_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Diagonal Brace Wall:", self.spin_brace_thk)

        self.spin_brace_angle = QDoubleSpinBox()
        self.spin_brace_angle.setRange(30.0, 75.0)
        self.spin_brace_angle.setSuffix(" deg")
        self.spin_brace_angle.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Brace Angle:", self.spin_brace_angle)

        self.tabs.addTab(tab_geom, "Stanchion & Strut")

        # Tab 2: Baseplate & Transport Loads
        tab_load = QWidget()
        form_load = QFormLayout(tab_load)

        self.spin_base_len = QDoubleSpinBox()
        self.spin_base_len.setRange(500.0, 1800.0)
        self.spin_base_len.setSuffix(" mm")
        self.spin_base_len.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Deck Baseplate Length:", self.spin_base_len)

        self.spin_base_wid = QDoubleSpinBox()
        self.spin_base_wid.setRange(400.0, 1400.0)
        self.spin_base_wid.setSuffix(" mm")
        self.spin_base_wid.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Deck Baseplate Width:", self.spin_base_wid)

        self.spin_base_thk = QDoubleSpinBox()
        self.spin_base_thk.setRange(25.0, 100.0)
        self.spin_base_thk.setSuffix(" mm")
        self.spin_base_thk.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Deck Baseplate Thk:", self.spin_base_thk)

        self.spin_shear_load = QDoubleSpinBox()
        self.spin_shear_load.setRange(200.0, 5000.0)
        self.spin_shear_load.setSuffix(" kN")
        self.spin_shear_load.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Roll Shear Force:", self.spin_shear_load)

        self.spin_down_load = QDoubleSpinBox()
        self.spin_down_load.setRange(300.0, 8000.0)
        self.spin_down_load.setSuffix(" kN")
        self.spin_down_load.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Gravity/Heave Downward:", self.spin_down_load)

        self.tabs.addTab(tab_load, "Base & Loads")
        left_panel.addWidget(self.tabs)

        # Status and Action Buttons
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+N)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        # Right panel: 2D Live Preview Canvas
        self.preview = OffshoreTopsidesSeafasteningStanchionPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_config.findData(p.brace_config)
        if idx >= 0:
            self.combo_config.setCurrentIndex(idx)
        self.spin_col_depth.setValue(p.stanchion_depth_mm)
        self.spin_col_width.setValue(p.stanchion_width_mm)
        self.spin_col_height.setValue(p.stanchion_height_mm)
        self.spin_brace_od.setValue(p.diagonal_brace_od_mm)
        self.spin_brace_thk.setValue(p.diagonal_brace_thk_mm)
        self.spin_brace_angle.setValue(p.diagonal_angle_deg)
        self.spin_base_len.setValue(p.deck_base_length_mm)
        self.spin_base_wid.setValue(p.deck_base_width_mm)
        self.spin_base_thk.setValue(p.deck_base_thk_mm)
        self.spin_shear_load.setValue(p.transport_shear_load_kn)
        self.spin_down_load.setValue(p.transport_down_load_kn)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.brace_config = self.combo_config.currentData()
        p.stanchion_depth_mm = self.spin_col_depth.value()
        p.stanchion_width_mm = self.spin_col_width.value()
        p.stanchion_height_mm = self.spin_col_height.value()
        p.diagonal_brace_od_mm = self.spin_brace_od.value()
        p.diagonal_brace_thk_mm = self.spin_brace_thk.value()
        p.diagonal_angle_deg = self.spin_brace_angle.value()
        p.deck_base_length_mm = self.spin_base_len.value()
        p.deck_base_width_mm = self.spin_base_wid.value()
        p.deck_base_thk_mm = self.spin_base_thk.value()
        p.transport_shear_load_kn = self.spin_shear_load.value()
        p.transport_down_load_kn = self.spin_down_load.value()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreTopsidesSeafasteningStanchionEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.seafastening_applied.emit({
            "component_type": "OFFSHORE_TOPSIDES_SEAFASTENING_STANCHION_S36",
            "macro_number": 36,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
