"""
gui/dialogs/shear_stud_dialog.py

Interactive Tekla-Themed Dialog for Composite Steel-Concrete Headed Shear Stud Layouts
(Tekla Structures System Component 1010 / 1020 / AISC 360-16 / EN 1994-1-1 Parity).
Features live 2D CAD cross-section & elevation preview canvas, AISC Chapter I composite
action calculations, and AWS D1.1 Type B stud detailing.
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

from core.shear_stud_engine import (
    DeckOrientation, StudDiameterStandard, ShearStudParameters,
    ShearStudDesignReport, ShearStudEngine
)


class ShearStudPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the beam flange, deck corrugation, slab, and shear studs."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = ShearStudParameters()
        self.report: Optional[ShearStudDesignReport] = None
        self.setMinimumSize(520, 270)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0f1117; border-radius: 6px;")

    def update_data(self, params: ShearStudParameters, report: ShearStudDesignReport):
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

        cx = w / 2.0
        cy = h / 2.0 + 15.0

        # Scale based on flange width and slab height
        bf = max(150.0, self.params.beam_flange_width_mm)
        ht = max(80.0, self.params.slab_total_thickness_mm)
        scale = min(300.0 / bf, 120.0 / ht)

        flange_top_y = cy + 20.0
        tf_s = max(4.0, self.params.beam_flange_thk_mm * scale)
        bf_s = bf * scale

        # 1. Steel Beam Top Flange
        flange_rect = QRectF(cx - bf_s / 2.0, flange_top_y, bf_s, tf_s)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawRect(flange_rect)

        # Beam web stub below flange
        painter.setPen(QPen(QColor("#334155"), 8))
        painter.drawLine(int(cx), int(flange_top_y + tf_s), int(cx), int(flange_top_y + tf_s + 25))

        # 2. Metal Deck Profile & Concrete Slab
        slab_top_y = flange_top_y - ht * scale
        slab_w = min(w - 60.0, bf_s * 1.8)

        # Concrete slab cross-section
        slab_rect = QRectF(cx - slab_w / 2.0, slab_top_y, slab_w, ht * scale)
        painter.setBrush(QBrush(QColor(100, 116, 139, 60)))
        painter.setPen(QPen(QColor("#475569"), 1, Qt.PenStyle.DashLine))
        painter.drawRect(slab_rect)
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(int(cx + slab_w / 2.0 - 110), int(slab_top_y + 14), f"SLAB {self.params.slab_total_thickness_mm:.0f} mm")

        # Deck corrugation ribs (if perpendicular or parallel)
        hr_s = self.params.deck_rib_height_mm * scale
        if self.params.deck_orientation != DeckOrientation.SOLID_SLAB and hr_s > 4.0:
            deck_y = flange_top_y - hr_s
            painter.setPen(QPen(QColor("#94a3b8"), 2))
            painter.drawLine(int(cx - slab_w / 2.0), int(deck_y), int(cx + slab_w / 2.0), int(deck_y))
            painter.setFont(QFont("Segoe UI", 7))
            painter.drawText(int(cx - slab_w / 2.0 + 8), int(flange_top_y - hr_s / 2.0 + 3), f"DECK hr={self.params.deck_rib_height_mm:.0f}mm")

        # 3. Headed Studs on Transverse Gauge
        n_studs = self.params.studs_per_row
        gt_s = (self.params.transverse_gauge_mm if n_studs > 1 else 0.0) * scale
        dsc_s = max(4.0, self.params.stud_shank_dia_mm * scale * 0.5)
        hsc_s = self.params.stud_length_after_weld_mm * scale
        head_w_s = max(8.0, self.params.stud_head_dia_mm * scale * 0.5)
        head_t_s = max(3.0, self.params.stud_head_thk_mm * scale * 0.6)

        if n_studs == 1:
            x_offsets = [0.0]
        elif n_studs == 2:
            x_offsets = [-gt_s / 2.0, gt_s / 2.0]
        elif n_studs == 3:
            x_offsets = [-gt_s, 0.0, gt_s]
        else:
            x_offsets = [-1.5 * gt_s, -0.5 * gt_s, 0.5 * gt_s, 1.5 * gt_s]

        for x_off in x_offsets:
            sx = cx + x_off
            sy_base = flange_top_y
            sy_head = flange_top_y - hsc_s

            # Ceramic weld ferrule collar
            weld_w = dsc_s * 1.6
            painter.setBrush(QBrush(QColor("#b45309")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(QRectF(sx - weld_w / 2.0, sy_base - 5, weld_w, 5), 1, 1)

            # Shank
            painter.setPen(QPen(QColor("#f59e0b"), dsc_s))
            painter.drawLine(int(sx), int(sy_base), int(sx), int(sy_head))

            # Head Cap
            head_rect = QRectF(sx - head_w_s / 2.0, sy_head - head_t_s, head_w_s, head_t_s)
            painter.setBrush(QBrush(QColor("#d97706")))
            painter.setPen(QPen(QColor("#fbbf24"), 1))
            painter.drawRoundedRect(head_rect, 2, 2)

        # 4. Dimension Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#f8fafc")))
        painter.drawText(int(cx - 45), int(flange_top_y + tf_s + 18), f"Flange bf = {self.params.beam_flange_width_mm:.0f} mm")
        painter.drawText(int(cx + bf_s / 2.0 + 10), int(flange_top_y - hsc_s / 2.0), f"H_stud = {self.params.stud_length_after_weld_mm:.0f} mm")

        if n_studs > 1:
            painter.drawText(int(cx - 30), int(flange_top_y - hsc_s - 12), f"Gauge = {self.params.transverse_gauge_mm:.0f} mm")

        # Status Badge
        badge_text = "PASS (AISC)" if self.report.is_overall_ok else "REVISE LAYOUT"
        badge_bg = QColor("#166534") if self.report.is_overall_ok else QColor("#991b1b")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(w - 120, 12, 108, 24, 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(Qt.GlobalColor.white))
        painter.drawText(w - 114, 28, badge_text)

        painter.end()


class ShearStudDialog(QDialog):
    """
    Parametric CAD dialog for Headed Shear Stud Connectors
    (Tekla Structures 1010 / 1020 / AISC 360-16 / EN 1994 Parity).
    """
    shear_stud_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Composite Shear Studs (1010 / 1020)")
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

        self.params = ShearStudParameters()
        self.report: Optional[ShearStudDesignReport] = None

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 1. Preview Canvas
        self.preview_widget = ShearStudPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=2)

        # 2. Tabs
        self.tabs = QTabWidget()

        # Tab 1: Beam & Slab
        tab_beam = QWidget()
        l_beam = QGridLayout(tab_beam)

        l_beam.addWidget(QLabel("Stud Layout Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_beam.addWidget(self.ed_name, 0, 1)

        l_beam.addWidget(QLabel("Beam Span (mm):"), 0, 2)
        self.sp_span = QDoubleSpinBox()
        self.sp_span.setRange(2000.0, 30000.0)
        self.sp_span.setValue(self.params.beam_span_length_mm)
        l_beam.addWidget(self.sp_span, 0, 3)

        l_beam.addWidget(QLabel("Top Flange Width (mm):"), 1, 0)
        self.sp_bf = QDoubleSpinBox()
        self.sp_bf.setRange(100.0, 600.0)
        self.sp_bf.setValue(self.params.beam_flange_width_mm)
        l_beam.addWidget(self.sp_bf, 1, 1)

        l_beam.addWidget(QLabel("Top Flange Thk (mm):"), 1, 2)
        self.sp_tf = QDoubleSpinBox()
        self.sp_tf.setRange(6.0, 60.0)
        self.sp_tf.setValue(self.params.beam_flange_thk_mm)
        l_beam.addWidget(self.sp_tf, 1, 3)

        l_beam.addWidget(QLabel("Deck Profile:"), 2, 0)
        self.cb_deck = QComboBox()
        self.cb_deck.addItem(DeckOrientation.PERPENDICULAR.value, DeckOrientation.PERPENDICULAR)
        self.cb_deck.addItem(DeckOrientation.PARALLEL.value, DeckOrientation.PARALLEL)
        self.cb_deck.addItem(DeckOrientation.SOLID_SLAB.value, DeckOrientation.SOLID_SLAB)
        l_beam.addWidget(self.cb_deck, 2, 1)

        l_beam.addWidget(QLabel("Slab Total Thk (mm):"), 2, 2)
        self.sp_slab_t = QDoubleSpinBox()
        self.sp_slab_t.setRange(65.0, 400.0)
        self.sp_slab_t.setValue(self.params.slab_total_thickness_mm)
        l_beam.addWidget(self.sp_slab_t, 2, 3)

        l_beam.addWidget(QLabel("Deck Rib Height (mm):"), 3, 0)
        self.sp_rib_h = QDoubleSpinBox()
        self.sp_rib_h.setRange(0.0, 100.0)
        self.sp_rib_h.setValue(self.params.deck_rib_height_mm)
        l_beam.addWidget(self.sp_rib_h, 3, 1)

        l_beam.addWidget(QLabel("Concrete f'c (MPa):"), 3, 2)
        self.sp_fck = QDoubleSpinBox()
        self.sp_fck.setRange(20.0, 70.0)
        self.sp_fck.setValue(self.params.concrete_fck_mpa)
        l_beam.addWidget(self.sp_fck, 3, 3)

        self.tabs.addTab(tab_beam, "Beam & Deck Geometry")

        # Tab 2: Stud Dimensions & Pattern
        tab_pattern = QWidget()
        l_pattern = QGridLayout(tab_pattern)

        l_pattern.addWidget(QLabel("Stud Shank Dia (mm):"), 0, 0)
        self.cb_dia = QComboBox()
        for std in StudDiameterStandard:
            self.cb_dia.addItem(std.value[0], std)
        self.cb_dia.setCurrentIndex(1)  # M19 default
        l_pattern.addWidget(self.cb_dia, 0, 1)

        l_pattern.addWidget(QLabel("Length After Weld (mm):"), 0, 2)
        self.sp_hsc = QDoubleSpinBox()
        self.sp_hsc.setRange(50.0, 250.0)
        self.sp_hsc.setValue(self.params.stud_length_after_weld_mm)
        l_pattern.addWidget(self.sp_hsc, 0, 3)

        l_pattern.addWidget(QLabel("Studs Per Row:"), 1, 0)
        self.sp_per_row = QSpinBox()
        self.sp_per_row.setRange(1, 4)
        self.sp_per_row.setValue(self.params.studs_per_row)
        l_pattern.addWidget(self.sp_per_row, 1, 1)

        l_pattern.addWidget(QLabel("Transverse Gauge (mm):"), 1, 2)
        self.sp_gauge = QDoubleSpinBox()
        self.sp_gauge.setRange(40.0, 300.0)
        self.sp_gauge.setValue(self.params.transverse_gauge_mm)
        l_pattern.addWidget(self.sp_gauge, 1, 3)

        l_pattern.addWidget(QLabel("Longitudinal Pitch (mm):"), 2, 0)
        self.sp_pitch = QDoubleSpinBox()
        self.sp_pitch.setRange(100.0, 900.0)
        self.sp_pitch.setValue(self.params.longitudinal_pitch_mm)
        l_pattern.addWidget(self.sp_pitch, 2, 1)

        l_pattern.addWidget(QLabel("End Setback (mm):"), 2, 2)
        self.sp_offset = QDoubleSpinBox()
        self.sp_offset.setRange(50.0, 500.0)
        self.sp_offset.setValue(self.params.end_offset_start_mm)
        l_pattern.addWidget(self.sp_offset, 2, 3)

        self.tabs.addTab(tab_pattern, "Stud Layout & Pattern")

        # Tab 3: Composite Action & AISC Checks
        tab_comp = QWidget()
        l_comp = QGridLayout(tab_comp)

        l_comp.addWidget(QLabel("Factored Shear V_Ed (kN):"), 0, 0)
        self.sp_ved = QDoubleSpinBox()
        self.sp_ved.setRange(20.0, 2000.0)
        self.sp_ved.setValue(self.params.factored_shear_force_kn)
        l_comp.addWidget(self.sp_ved, 0, 1)

        l_comp.addWidget(QLabel("Beam Yield Fy (MPa):"), 0, 2)
        self.sp_fy = QDoubleSpinBox()
        self.sp_fy.setRange(235.0, 690.0)
        self.sp_fy.setValue(self.params.beam_yield_strength_mpa)
        l_comp.addWidget(self.sp_fy, 0, 3)

        self.tabs.addTab(tab_comp, "Composite Demand")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Report Box
        self.grp_report = QGroupBox("AISC 360-16 / EN 1994 Composite Action Verification")
        l_rep = QVBoxLayout(self.grp_report)
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setFont(QFont("Segoe UI", 9))
        l_rep.addWidget(self.lbl_status)
        main_layout.addWidget(self.grp_report)

        # 4. Action Buttons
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

        # Signals
        for widget in [
            self.sp_span, self.sp_bf, self.sp_tf, self.sp_slab_t, self.sp_rib_h,
            self.sp_fck, self.sp_hsc, self.sp_per_row, self.sp_gauge,
            self.sp_pitch, self.sp_offset, self.sp_ved, self.sp_fy
        ]:
            widget.valueChanged.connect(self._recalculate)
        self.cb_deck.currentIndexChanged.connect(self._recalculate)
        self.cb_dia.currentIndexChanged.connect(self._on_dia_changed)

    def _on_dia_changed(self):
        std = self.cb_dia.currentData()
        if std:
            self.params.stud_shank_dia_mm = std.shank_dia
            self.params.stud_head_dia_mm = std.head_dia
            self.params.stud_head_thk_mm = std.head_depth
        self._recalculate()

    def _sync_params(self):
        self.params.name = self.ed_name.text()
        self.params.beam_span_length_mm = self.sp_span.value()
        self.params.beam_flange_width_mm = self.sp_bf.value()
        self.params.beam_flange_thk_mm = self.sp_tf.value()
        self.params.deck_orientation = self.cb_deck.currentData()
        self.params.slab_total_thickness_mm = self.sp_slab_t.value()
        self.params.deck_rib_height_mm = self.sp_rib_h.value()
        self.params.concrete_fck_mpa = self.sp_fck.value()
        self.params.stud_length_after_weld_mm = self.sp_hsc.value()
        self.params.studs_per_row = self.sp_per_row.value()
        self.params.transverse_gauge_mm = self.sp_gauge.value()
        self.params.longitudinal_pitch_mm = self.sp_pitch.value()
        self.params.end_offset_start_mm = self.sp_offset.value()
        self.params.end_offset_end_mm = self.sp_offset.value()
        self.params.factored_shear_force_kn = self.sp_ved.value()
        self.params.beam_yield_strength_mpa = self.sp_fy.value()

    def _recalculate(self):
        self._sync_params()
        self.report = ShearStudEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        color = "#86efac" if self.report.is_overall_ok else "#fca5a5"
        summary = f"<b>{self.report.status_summary}</b> | Total Studs: {self.report.total_stud_count} ({self.report.rows_count} rows x {self.params.studs_per_row}) | Weight: {self.report.total_stud_weight_kg:.1f} kg<br>"
        summary += f"Single Stud Capacity Q_n: {self.report.single_stud_capacity_kn:.1f} kN ({self.report.capacity_governing_mode}) | "
        summary += f"Degree of Connection \u03b7: {self.report.composite_action_ratio*100:.1f}% (Min req: {self.report.minimum_composite_action_limit*100:.1f}%) | "
        summary += f"Rib Projection: {self.report.actual_stud_height_over_rib_mm:.1f} mm / Limit {self.report.min_stud_height_over_rib_mm:.1f} mm | Edge Dist: {self.report.actual_edge_distance_mm:.1f} mm / Limit {self.report.min_edge_distance_mm:.1f} mm"
        self.lbl_status.setText(summary)
        self.lbl_status.setStyleSheet(f"color: {color};")

    def _on_apply(self):
        self._recalculate()
        elements = ShearStudEngine.generate_scene_elements(self.params)
        self.shear_stud_applied.emit({
            "component_type": 1010,
            "parameters": self.params,
            "report": self.report,
            "scene_elements": elements
        })
