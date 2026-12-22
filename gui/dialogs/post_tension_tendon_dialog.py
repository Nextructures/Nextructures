"""
gui/dialogs/post_tension_tendon_dialog.py

Interactive Tekla-Themed Dialog for Precast Segmental Box Girder & Post-Tensioning Tendons
(Tekla Structures Macro S98 / fib Model Code / AASHTO LRFD Parity).
Features live 2D CAD elevation showing match-cast joints, shear keys, draped parabolic tendons,
friction loss analysis (P_jack * e^-(mu*theta + k*x)), and wedge draw-in seating slip.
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

from core.post_tension_tendon import (
    TendonDuctType, AnchorSystemType, PostTensionParameters,
    PostTensionDesignReport, PostTensionEngine
)


class PostTensionPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the precast segmental box girder, shear keys, and draped tendons."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = PostTensionParameters()
        self.report: Optional[PostTensionDesignReport] = None
        self.setMinimumSize(560, 270)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: PostTensionParameters, report: PostTensionDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#0d1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        margin_x = 40.0
        margin_y = 60.0
        draw_w = w - 2 * margin_x
        draw_h = h - 2 * margin_y

        span_l = max(10000.0, float(self.params.total_span_length_mm))
        girder_d = max(1200.0, float(self.params.segment_height_mm))

        scale_x = draw_w / span_l
        scale_y = draw_h / (girder_d * 1.8)

        cy = h / 2.0
        y_top = cy - (girder_d / 2.0) * scale_y
        y_bot = cy + (girder_d / 2.0) * scale_y

        # 1. Segmental Box Girder Outline
        painter.setBrush(QBrush(QColor(30, 41, 59, 140)))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRect(QRectF(margin_x, y_top, draw_w, (y_bot - y_top)))

        # 2. Match-Cast Segment Joints & Shear Keys
        seg_len = max(1000.0, float(self.params.segment_length_mm))
        n_segs = max(1, int(round(span_l / seg_len)))
        seg_px = seg_len * scale_x

        painter.setPen(QPen(QColor("#94a3b8"), 1, Qt.PenStyle.DashLine))
        for i in range(1, n_segs):
            jx = margin_x + i * seg_px
            if jx >= margin_x + draw_w - 5:
                break
            painter.drawLine(int(jx), int(y_top), int(jx), int(y_bot))

            # Draw shear keys on joint line
            if self.params.has_shear_keys:
                n_keys = self.params.num_shear_keys_per_web
                k_sp = (y_bot - y_top) / (n_keys + 1)
                painter.setPen(QPen(QColor("#f59e0b"), 1.5))
                for k in range(1, n_keys + 1):
                    ky = y_top + k * k_sp
                    painter.drawLine(int(jx - 4), int(ky - 5), int(jx + 4), int(ky))
                    painter.drawLine(int(jx + 4), int(ky), int(jx - 4), int(ky + 5))
                painter.setPen(QPen(QColor("#94a3b8"), 1, Qt.PenStyle.DashLine))

        # 3. Draped Tendon Parabolic Profile
        # Tendon hangs low at midspan, high at anchor ends
        t_path = QPainterPath()
        start_pt = QPointF(margin_x, y_top + 40.0 * scale_y)
        mid_pt = QPointF(margin_x + draw_w / 2.0, y_bot - 40.0 * scale_y)
        end_pt = QPointF(margin_x + draw_w, y_top + 40.0 * scale_y)

        t_path.moveTo(start_pt)
        t_path.quadTo(QPointF(margin_x + draw_w / 2.0, y_bot + 20.0 * scale_y), end_pt)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#a855f7"), 3))
        painter.drawPath(t_path)

        # 4. Tendon Anchor Trumpets & Wedge Plates
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.setPen(QPen(QColor("#ca8a04"), 1))
        # Left anchor
        painter.drawRect(QRectF(margin_x - 10, y_top + 30.0 * scale_y, 10, 20.0 * scale_y))
        # Right anchor
        painter.drawRect(QRectF(margin_x + draw_w, y_top + 30.0 * scale_y, 10, 20.0 * scale_y))

        # Annotations
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 25, f"Span L={span_l/1000:.1f}m ({n_segs} segments @ {seg_len/1000:.1f}m) | Girder D={girder_d:.0f}mm")
        painter.drawText(15, 45, f"Tendon: {self.params.num_strands_per_tendon}x \u00d8{self.params.strand_dia_mm:.1f}mm ({self.params.duct_type.value})")
        painter.drawText(15, 65, f"P_jack: {self.report.initial_jacking_force_kn:.0f} kN | P_eff (Midspan): {self.report.midspan_prestress_force_kn:.0f} kN")


class PostTensionTendonDialog(QDialog):
    """Tekla-Themed Dialog for Precast Segmental Match-Cast Post-Tensioning (Macro S98)."""

    post_tension_applied = Signal(dict)

    def __init__(self, params: Optional[PostTensionParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or PostTensionParameters()
        self.report: Optional[PostTensionDesignReport] = None

        self.setWindowTitle("Precast Segmental Match-Cast Post-Tensioning S98 - fib / AASHTO")
        self.setMinimumSize(880, 680)
        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #1e222b;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e222b;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 7px 16px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #1e222b;
                color: #38bdf8;
                font-weight: bold;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 12px;
                font-weight: bold;
                color: #38bdf8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
            QLabel {
                color: #cbd5e1;
            }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 3px;
                color: #f8fafc;
                padding: 4px 6px;
            }
            QPushButton {
                background-color: #334155;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 14px;
                min-width: 75px;
            }
            QPushButton:hover {
                background-color: #475569;
            }
            QPushButton#primary_btn {
                background-color: #0284c7;
                border: 1px solid #0369a1;
            }
            QPushButton#primary_btn:hover {
                background-color: #0369a1;
            }
        """)

        main_layout = QVBoxLayout(self)

        self.preview_widget = PostTensionPreviewWidget()
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget()

        # Tab 1: Span & Segment Geometry
        tab_span = QWidget()
        l_span = QGridLayout(tab_span)

        l_span.addWidget(QLabel("Tendon Group Mark:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_span.addWidget(self.ed_name, 0, 1)

        l_span.addWidget(QLabel("Duct Type:"), 0, 2)
        self.cb_duct = QComboBox()
        for dt in TendonDuctType:
            self.cb_duct.addItem(dt.value, dt)
        self.cb_duct.setCurrentText(self.params.duct_type.value)
        l_span.addWidget(self.cb_duct, 0, 3)

        l_span.addWidget(QLabel("Span Length L (mm):"), 1, 0)
        self.sp_span = QDoubleSpinBox()
        self.sp_span.setRange(5000.0, 150000.0)
        self.sp_span.setValue(self.params.total_span_length_mm)
        l_span.addWidget(self.sp_span, 1, 1)

        l_span.addWidget(QLabel("Segment Length L_seg (mm):"), 1, 2)
        self.sp_seg_l = QDoubleSpinBox()
        self.sp_seg_l.setRange(1000.0, 6000.0)
        self.sp_seg_l.setValue(self.params.segment_length_mm)
        l_span.addWidget(self.sp_seg_l, 1, 3)

        l_span.addWidget(QLabel("Girder Depth D (mm):"), 2, 0)
        self.sp_depth = QDoubleSpinBox()
        self.sp_depth.setRange(800.0, 6000.0)
        self.sp_depth.setValue(self.params.segment_height_mm)
        l_span.addWidget(self.sp_depth, 2, 1)

        l_span.addWidget(QLabel("Web Thickness (mm):"), 2, 2)
        self.sp_web_t = QDoubleSpinBox()
        self.sp_web_t.setRange(200.0, 1000.0)
        self.sp_web_t.setValue(self.params.web_thickness_mm)
        l_span.addWidget(self.sp_web_t, 2, 3)

        self.chk_keys = QCheckBox("Enable Match-Cast Joint Shear Keys")
        self.chk_keys.setChecked(self.params.has_shear_keys)
        l_span.addWidget(self.chk_keys, 3, 0, 1, 2)

        l_span.addWidget(QLabel("Keys Per Web:"), 3, 2)
        self.sp_keys = QSpinBox()
        self.sp_keys.setRange(1, 12)
        self.sp_keys.setValue(self.params.num_shear_keys_per_web)
        l_span.addWidget(self.sp_keys, 3, 3)

        self.tabs.addTab(tab_span, "Span & Segment Geometry")

        # Tab 2: Tendon Strands & Jacking
        tab_tendon = QWidget()
        l_tendon = QGridLayout(tab_tendon)

        l_tendon.addWidget(QLabel("Strands Per Tendon:"), 0, 0)
        self.sp_strands = QSpinBox()
        self.sp_strands.setRange(1, 55)
        self.sp_strands.setValue(self.params.num_strands_per_tendon)
        l_tendon.addWidget(self.sp_strands, 0, 1)

        l_tendon.addWidget(QLabel("Strand Dia (mm):"), 0, 2)
        self.sp_strand_dia = QDoubleSpinBox()
        self.sp_strand_dia.setRange(12.7, 18.0)
        self.sp_strand_dia.setValue(self.params.strand_dia_mm)
        l_tendon.addWidget(self.sp_strand_dia, 0, 3)

        l_tendon.addWidget(QLabel("Strand f_pu (MPa):"), 1, 0)
        self.sp_fpu = QDoubleSpinBox()
        self.sp_fpu.setRange(1500.0, 2200.0)
        self.sp_fpu.setValue(self.params.strand_fpu_mpa)
        l_tendon.addWidget(self.sp_fpu, 1, 1)

        l_tendon.addWidget(QLabel("Jacking Stress Ratio:"), 1, 2)
        self.sp_jack_ratio = QDoubleSpinBox()
        self.sp_jack_ratio.setRange(0.50, 0.85)
        self.sp_jack_ratio.setSingleStep(0.01)
        self.sp_jack_ratio.setValue(self.params.jacking_stress_ratio)
        l_tendon.addWidget(self.sp_jack_ratio, 1, 3)

        l_tendon.addWidget(QLabel("Midspan Drape Low (mm):"), 2, 0)
        self.sp_drape_low = QDoubleSpinBox()
        self.sp_drape_low.setRange(100.0, 2000.0)
        self.sp_drape_low.setValue(self.params.midspan_low_point_height_mm)
        l_tendon.addWidget(self.sp_drape_low, 2, 1)

        l_tendon.addWidget(QLabel("Wedge Slip (mm):"), 2, 2)
        self.sp_slip = QDoubleSpinBox()
        self.sp_slip.setRange(1.0, 15.0)
        self.sp_slip.setValue(self.params.anchor_draw_in_slip_mm)
        l_tendon.addWidget(self.sp_slip, 2, 3)

        self.tabs.addTab(tab_tendon, "Tendon Strands & Jacking")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Report
        self.grp_report = QGroupBox("fib Model Code / AASHTO Prestress Losses & Anchor Verification")
        l_rep = QVBoxLayout(self.grp_report)
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setFont(QFont("Segoe UI", 9))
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

        for widget in [
            self.sp_span, self.sp_seg_l, self.sp_depth, self.sp_web_t,
            self.sp_keys, self.sp_strands, self.sp_strand_dia, self.sp_fpu,
            self.sp_jack_ratio, self.sp_drape_low, self.sp_slip
        ]:
            widget.valueChanged.connect(self._recalculate)
        self.cb_duct.currentIndexChanged.connect(self._recalculate)
        self.chk_keys.toggled.connect(self._recalculate)

    def _sync_params(self):
        self.params.name = self.ed_name.text()
        self.params.duct_type = self.cb_duct.currentData()
        self.params.total_span_length_mm = self.sp_span.value()
        self.params.segment_length_mm = self.sp_seg_l.value()
        self.params.segment_height_mm = self.sp_depth.value()
        self.params.web_thickness_mm = self.sp_web_t.value()
        self.params.has_shear_keys = self.chk_keys.isChecked()
        self.params.num_shear_keys_per_web = self.sp_keys.value()
        self.params.num_strands_per_tendon = self.sp_strands.value()
        self.params.strand_dia_mm = self.sp_strand_dia.value()
        self.params.strand_fpu_mpa = self.sp_fpu.value()
        self.params.jacking_stress_ratio = self.sp_jack_ratio.value()
        self.params.midspan_low_point_height_mm = self.sp_drape_low.value()
        self.params.anchor_draw_in_slip_mm = self.sp_slip.value()

    def _recalculate(self):
        self._sync_params()
        engine = PostTensionEngine(self.params)
        self.report = engine.calculate_design()
        self.preview_widget.update_data(self.params, self.report)

        color = "#86efac" if self.report.is_overall_ok else "#fca5a5"
        summary = f"<b>{self.report.status_summary}</b> | Segments: {self.report.num_segments} match-cast joints<br>"
        summary += f"Tendon Steel Area: {self.report.total_prestressing_steel_area_mm2:.0f} mm\u00b2 | Jacking Force P0: {self.report.initial_jacking_force_kn:.0f} kN<br>"
        summary += f"Seating Wedge Draw-In Loss: {self.report.wedge_slip_loss_kn:.0f} kN | "
        summary += f"Midspan Prestress Force: {self.report.midspan_prestress_force_kn:.0f} kN<br>"
        summary += f"Min Radius of Curvature: {self.report.min_radius_of_curvature_m:.1f} m vs Limit {self.report.code_min_radius_m:.1f} m"
        self.lbl_status.setText(summary)
        self.lbl_status.setStyleSheet(f"color: {color};")

    def _on_apply(self):
        self._recalculate()
        engine = PostTensionEngine(self.params)
        elements = engine.generate_scene_elements()
        self.post_tension_applied.emit({
            "component_type": 98,
            "parameters": self.params,
            "report": self.report,
            "scene_elements": elements
        })
