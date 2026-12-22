"""
gui/dialogs/peb_frame_dialog.py

Interactive Tekla-Themed Dialog for Pre-Engineered Building (PEB) Tapered Portal Frames
(Tekla Structures System Component S53 / S40 / 106 Parity).
Features live 2D CAD cross-section & elevation preview canvas, non-prismatic web tapering,
knee haunch moment connections, and structural design checks.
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

from core.peb_tapered_frame import (
    PEBFrameType, BaseFixityType, PEBFrameParameters,
    PEBFrameDesignReport, PEBFrameEngine
)


class PEBFramePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering elevation and haunch details of PEB Tapered Frame."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = PEBFrameParameters()
        self.report: Optional[PEBFrameDesignReport] = None
        self.setMinimumSize(540, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0f1117; border-radius: 6px;")

    def update_data(self, params: PEBFrameParameters, report: PEBFrameDesignReport):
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

        # Frame Geometry Scale & Fit
        span = self.params.span_mm
        eaves = self.params.eaves_height_mm
        ridge = self.report.ridge_height_mm

        margin_x = 50.0
        margin_y = 60.0
        draw_w = w - 2 * margin_x
        draw_h = h - margin_y - 45.0

        scale = min(draw_w / max(1.0, span), draw_h / max(1.0, ridge))

        base_y = h - 45.0
        left_x = margin_x + (draw_w - span * scale) / 2.0
        right_x = left_x + span * scale
        apex_x = left_x + (span / 2.0) * scale

        eaves_y = base_y - eaves * scale
        apex_y = base_y - ridge * scale

        # 1. Ground / Datum Line
        painter.setPen(QPen(QColor("#4f5b66"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(int(left_x - 30), int(base_y), int(right_x + 30), int(base_y))

        # 2. Tapered Columns
        d_c1 = self.params.col_base_depth_mm * scale
        d_c2 = self.params.col_knee_depth_mm * scale

        # Left Column Polygon
        col_poly_l = QPainterPath()
        col_poly_l.moveTo(left_x, base_y)
        col_poly_l.lineTo(left_x + d_c1, base_y)
        col_poly_l.lineTo(left_x + d_c2, eaves_y)
        col_poly_l.lineTo(left_x, eaves_y)
        col_poly_l.closeSubpath()

        painter.setBrush(QBrush(QColor("#1e3d59")))
        painter.setPen(QPen(QColor("#17b978"), 1.5))
        painter.drawPath(col_poly_l)

        # Right Column Polygon
        col_poly_r = QPainterPath()
        col_poly_r.moveTo(right_x, base_y)
        col_poly_r.lineTo(right_x - d_c1, base_y)
        col_poly_r.lineTo(right_x - d_c2, eaves_y)
        col_poly_r.lineTo(right_x, eaves_y)
        col_poly_r.closeSubpath()
        painter.drawPath(col_poly_r)

        # 3. Tapered Rafters & Haunches
        L_h = min(span * 0.25, max(1000.0, self.params.haunch_length_mm)) * scale
        d_rh = self.params.rafter_haunch_depth_mm * scale
        d_rm = self.params.rafter_mid_depth_mm * scale
        d_ra = self.params.rafter_apex_depth_mm * scale

        # Left Haunch & Rafter
        rafter_l = QPainterPath()
        rafter_l.moveTo(left_x, eaves_y)
        rafter_l.lineTo(apex_x, apex_y)
        rafter_l.lineTo(apex_x, apex_y + d_ra)
        rafter_l.lineTo(left_x + L_h, eaves_y + (apex_y - eaves_y) * (L_h / ((span/2.0)*scale)) + d_rm)
        rafter_l.lineTo(left_x + d_c2, eaves_y + d_rh)
        rafter_l.lineTo(left_x, eaves_y)
        rafter_l.closeSubpath()

        painter.setBrush(QBrush(QColor("#24496b")))
        painter.setPen(QPen(QColor("#08d9d6"), 1.5))
        painter.drawPath(rafter_l)

        # Right Haunch & Rafter
        rafter_r = QPainterPath()
        rafter_r.moveTo(right_x, eaves_y)
        rafter_r.lineTo(apex_x, apex_y)
        rafter_r.lineTo(apex_x, apex_y + d_ra)
        rafter_r.lineTo(right_x - L_h, eaves_y + (apex_y - eaves_y) * (L_h / ((span/2.0)*scale)) + d_rm)
        rafter_r.lineTo(right_x - d_c2, eaves_y + d_rh)
        rafter_r.lineTo(right_x, eaves_y)
        rafter_r.closeSubpath()
        painter.drawPath(rafter_r)

        # 4. Knee Moment Plates & Apex Splice Markers
        painter.setBrush(QBrush(QColor("#ff2e63")))
        painter.setPen(QPen(QColor("#ff2e63"), 1.0))
        # Left knee plate
        painter.drawRect(QRectF(left_x - 3, eaves_y - 2, 6, d_rh + 4))
        # Right knee plate
        painter.drawRect(QRectF(right_x - 3, eaves_y - 2, 6, d_rh + 4))
        # Apex plate
        painter.drawRect(QRectF(apex_x - 3, apex_y - 2, 6, d_ra + 4))

        # Base plates
        bp_w = self.params.base_plate_length_mm * scale
        painter.setBrush(QBrush(QColor("#eaeaea")))
        painter.setPen(QPen(QColor("#ffffff"), 1.0))
        painter.drawRect(QRectF(left_x - bp_w/2.0 + d_c1/2.0, base_y - 4, bp_w, 6))
        painter.drawRect(QRectF(right_x - bp_w/2.0 - d_c1/2.0, base_y - 4, bp_w, 6))

        # 5. Dimension Callouts
        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QPen(QColor("#a6b1e1"), 1.0))

        # Span text
        painter.drawLine(int(left_x), int(base_y + 18), int(right_x), int(base_y + 18))
        painter.drawText(QRectF(left_x, base_y + 20, right_x - left_x, 15), Qt.AlignmentFlag.AlignCenter, f"L = {self.params.span_mm:.0f} mm")

        # Eaves & Ridge text
        painter.drawText(int(left_x - 45), int(eaves_y + 4), f"He={eaves:.0f}")
        painter.drawText(int(apex_x - 30), int(apex_y - 8), f"Hr={ridge:.0f} mm")

        # 6. Top Status Banner
        ok = self.report.is_overall_ok
        status_bg = QColor(23, 185, 120, 45) if ok else QColor(255, 46, 99, 45)
        status_border = QColor("#17b978") if ok else QColor("#ff2e63")
        painter.fillRect(QRectF(10, 10, w - 20, 28), status_bg)
        painter.setPen(QPen(status_border, 1.2))
        painter.drawRect(QRectF(10, 10, w - 20, 28))

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(status_border)
        util_txt = (
            f"KNEE M: {self.report.knee_moment_ratio*100:.1f}%  |  "
            f"APEX M: {self.report.apex_moment_ratio*100:.1f}%  |  "
            f"BOLTS: {self.report.bolt_tension_ratio*100:.1f}%  |  "
            f"DEFLECT: {self.report.vertical_deflection_mid_mm:.1f} / {self.report.vertical_deflection_limit_mm:.1f} mm  |  "
            f"WT: {self.report.total_frame_weight_kg:.0f} kg  |  {self.report.status_summary}"
        )
        painter.drawText(QRectF(15, 10, w - 30, 28), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, util_txt)

        painter.end()


class PEBFrameDialog(QDialog):
    """
    Parametric Pre-Engineered Building Tapered Frame & Portal Rafter Detailing Dialog.
    Tekla Structures Component S53 / S40 / 106 Parity.
    """
    frame_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("PEB Tapered Portal Frame (S53 / S40)")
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

        self.params = PEBFrameParameters()
        self.report: Optional[PEBFrameDesignReport] = None

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 1. Live Preview Canvas
        self.preview_widget = PEBFramePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=2)

        # 2. Tab Widget for Parameters
        self.tabs = QTabWidget()

        # Tab 1: Spans & Geometry
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Frame Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Portal Clear Span (mm):"), 0, 2)
        self.sp_span = QDoubleSpinBox()
        self.sp_span.setRange(6000.0, 60000.0)
        self.sp_span.setValue(self.params.span_mm)
        self.sp_span.setSingleStep(500.0)
        l_geom.addWidget(self.sp_span, 0, 3)

        l_geom.addWidget(QLabel("Eaves Height (mm):"), 1, 0)
        self.sp_eaves = QDoubleSpinBox()
        self.sp_eaves.setRange(3000.0, 20000.0)
        self.sp_eaves.setValue(self.params.eaves_height_mm)
        l_geom.addWidget(self.sp_eaves, 1, 1)

        l_geom.addWidget(QLabel("Roof Pitch (\u00b0):"), 1, 2)
        self.sp_pitch = QDoubleSpinBox()
        self.sp_pitch.setRange(1.0, 30.0)
        self.sp_pitch.setValue(self.params.roof_pitch_deg)
        l_geom.addWidget(self.sp_pitch, 1, 3)

        l_geom.addWidget(QLabel("Bay Spacing (mm):"), 2, 0)
        self.sp_bay = QDoubleSpinBox()
        self.sp_bay.setRange(3000.0, 15000.0)
        self.sp_bay.setValue(self.params.bay_spacing_mm)
        l_geom.addWidget(self.sp_bay, 2, 1)

        l_geom.addWidget(QLabel("Base Fixity:"), 2, 2)
        self.cb_fixity = QComboBox()
        self.cb_fixity.addItems([b.value for b in BaseFixityType])
        l_geom.addWidget(self.cb_fixity, 2, 3)

        self.tabs.addTab(tab_geom, "Geometry & Spans")

        # Tab 2: Tapered Columns
        tab_col = QWidget()
        l_col = QGridLayout(tab_col)

        l_col.addWidget(QLabel("Base Depth d1 (mm):"), 0, 0)
        self.sp_col_d1 = QDoubleSpinBox()
        self.sp_col_d1.setRange(200.0, 1200.0)
        self.sp_col_d1.setValue(self.params.col_base_depth_mm)
        l_col.addWidget(self.sp_col_d1, 0, 1)

        l_col.addWidget(QLabel("Knee Depth d2 (mm):"), 0, 2)
        self.sp_col_d2 = QDoubleSpinBox()
        self.sp_col_d2.setRange(300.0, 2000.0)
        self.sp_col_d2.setValue(self.params.col_knee_depth_mm)
        l_col.addWidget(self.sp_col_d2, 0, 3)

        l_col.addWidget(QLabel("Flange Width bf (mm):"), 1, 0)
        self.sp_col_bf = QDoubleSpinBox()
        self.sp_col_bf.setRange(150.0, 500.0)
        self.sp_col_bf.setValue(self.params.col_flange_width_mm)
        l_col.addWidget(self.sp_col_bf, 1, 1)

        l_col.addWidget(QLabel("Flange Thickness tf (mm):"), 1, 2)
        self.sp_col_tf = QDoubleSpinBox()
        self.sp_col_tf.setRange(8.0, 40.0)
        self.sp_col_tf.setValue(self.params.col_flange_thk_mm)
        l_col.addWidget(self.sp_col_tf, 1, 3)

        l_col.addWidget(QLabel("Web Thickness tw (mm):"), 2, 0)
        self.sp_col_tw = QDoubleSpinBox()
        self.sp_col_tw.setRange(4.0, 25.0)
        self.sp_col_tw.setValue(self.params.col_web_thk_mm)
        l_col.addWidget(self.sp_col_tw, 2, 1)

        self.tabs.addTab(tab_col, "Tapered Columns")

        # Tab 3: Tapered Rafters & Haunch
        tab_raf = QWidget()
        l_raf = QGridLayout(tab_raf)

        l_raf.addWidget(QLabel("Haunch Depth d_rh (mm):"), 0, 0)
        self.sp_raf_dh = QDoubleSpinBox()
        self.sp_raf_dh.setRange(300.0, 2000.0)
        self.sp_raf_dh.setValue(self.params.rafter_haunch_depth_mm)
        l_raf.addWidget(self.sp_raf_dh, 0, 1)

        l_raf.addWidget(QLabel("Apex Depth d_ra (mm):"), 0, 2)
        self.sp_raf_da = QDoubleSpinBox()
        self.sp_raf_da.setRange(200.0, 1200.0)
        self.sp_raf_da.setValue(self.params.rafter_apex_depth_mm)
        l_raf.addWidget(self.sp_raf_da, 0, 3)

        l_raf.addWidget(QLabel("Haunch Length L_h (mm):"), 1, 0)
        self.sp_haunch_l = QDoubleSpinBox()
        self.sp_haunch_l.setRange(1000.0, 10000.0)
        self.sp_haunch_l.setValue(self.params.haunch_length_mm)
        l_raf.addWidget(self.sp_haunch_l, 1, 1)

        l_raf.addWidget(QLabel("Flange Width (mm):"), 1, 2)
        self.sp_raf_bf = QDoubleSpinBox()
        self.sp_raf_bf.setRange(150.0, 500.0)
        self.sp_raf_bf.setValue(self.params.rafter_flange_width_mm)
        l_raf.addWidget(self.sp_raf_bf, 1, 3)

        l_raf.addWidget(QLabel("Flange Thickness (mm):"), 2, 0)
        self.sp_raf_tf = QDoubleSpinBox()
        self.sp_raf_tf.setRange(6.0, 30.0)
        self.sp_raf_tf.setValue(self.params.rafter_flange_thk_mm)
        l_raf.addWidget(self.sp_raf_tf, 2, 1)

        l_raf.addWidget(QLabel("Web Thickness (mm):"), 2, 2)
        self.sp_raf_tw = QDoubleSpinBox()
        self.sp_raf_tw.setRange(4.0, 20.0)
        self.sp_raf_tw.setValue(self.params.rafter_web_thk_mm)
        l_raf.addWidget(self.sp_raf_tw, 2, 3)

        self.tabs.addTab(tab_raf, "Tapered Rafters & Haunch")

        # Tab 4: Moment Connections & Stiffeners
        tab_conn = QWidget()
        l_conn = QGridLayout(tab_conn)

        l_conn.addWidget(QLabel("Knee Plate Thk (mm):"), 0, 0)
        self.sp_kp_thk = QDoubleSpinBox()
        self.sp_kp_thk.setRange(12.0, 50.0)
        self.sp_kp_thk.setValue(self.params.knee_plate_thk_mm)
        l_conn.addWidget(self.sp_kp_thk, 0, 1)

        l_conn.addWidget(QLabel("Knee Bolt Rows:"), 0, 2)
        self.sp_k_rows = QSpinBox()
        self.sp_k_rows.setRange(3, 14)
        self.sp_k_rows.setValue(self.params.knee_bolt_rows)
        l_conn.addWidget(self.sp_k_rows, 0, 3)

        l_conn.addWidget(QLabel("Knee Bolt Grade:"), 1, 0)
        self.cb_k_grade = QComboBox()
        self.cb_k_grade.addItems(["M24 Gr 10.9", "M24 Gr 8.8", "M20 Gr 10.9", "M27 Gr 10.9"])
        l_conn.addWidget(self.cb_k_grade, 1, 1)

        l_conn.addWidget(QLabel("Apex Plate Thk (mm):"), 1, 2)
        self.sp_ap_thk = QDoubleSpinBox()
        self.sp_ap_thk.setRange(12.0, 40.0)
        self.sp_ap_thk.setValue(self.params.apex_plate_thk_mm)
        l_conn.addWidget(self.sp_ap_thk, 1, 3)

        self.chk_diag_stiff = QCheckBox("Diagonal Web Stiffener at Knee")
        self.chk_diag_stiff.setChecked(self.params.has_knee_diagonal_stiffener)
        l_conn.addWidget(self.chk_diag_stiff, 2, 0, 1, 2)

        self.tabs.addTab(tab_conn, "Bolted Connections & Stiffeners")

        # Tab 5: Calculations & Notes
        tab_calc = QWidget()
        l_calc = QVBoxLayout(tab_calc)
        self.lbl_notes = QLabel()
        self.lbl_notes.setStyleSheet("font-family: Consolas; font-size: 11px; color: #58a6ff;")
        self.lbl_notes.setWordWrap(True)
        l_calc.addWidget(self.lbl_notes)
        self.tabs.addTab(tab_calc, "Calculations & Verification")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_cancel = QPushButton("Close")

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_layout)

        # Wire Signals
        self.sp_span.valueChanged.connect(self._recalculate)
        self.sp_eaves.valueChanged.connect(self._recalculate)
        self.sp_pitch.valueChanged.connect(self._recalculate)
        self.sp_bay.valueChanged.connect(self._recalculate)
        self.sp_col_d1.valueChanged.connect(self._recalculate)
        self.sp_col_d2.valueChanged.connect(self._recalculate)
        self.sp_col_bf.valueChanged.connect(self._recalculate)
        self.sp_col_tf.valueChanged.connect(self._recalculate)
        self.sp_col_tw.valueChanged.connect(self._recalculate)
        self.sp_raf_dh.valueChanged.connect(self._recalculate)
        self.sp_raf_da.valueChanged.connect(self._recalculate)
        self.sp_haunch_l.valueChanged.connect(self._recalculate)
        self.sp_raf_bf.valueChanged.connect(self._recalculate)
        self.sp_raf_tf.valueChanged.connect(self._recalculate)
        self.sp_raf_tw.valueChanged.connect(self._recalculate)
        self.sp_kp_thk.valueChanged.connect(self._recalculate)
        self.sp_k_rows.valueChanged.connect(self._recalculate)
        self.cb_k_grade.currentIndexChanged.connect(self._recalculate)
        self.sp_ap_thk.valueChanged.connect(self._recalculate)
        self.chk_diag_stiff.stateChanged.connect(self._recalculate)

        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_cancel.clicked.connect(self.reject)

    def _sync_params(self):
        self.params.name = self.ed_name.text()
        self.params.span_mm = self.sp_span.value()
        self.params.eaves_height_mm = self.sp_eaves.value()
        self.params.roof_pitch_deg = self.sp_pitch.value()
        self.params.bay_spacing_mm = self.sp_bay.value()
        self.params.col_base_depth_mm = self.sp_col_d1.value()
        self.params.col_knee_depth_mm = self.sp_col_d2.value()
        self.params.col_flange_width_mm = self.sp_col_bf.value()
        self.params.col_flange_thk_mm = self.sp_col_tf.value()
        self.params.col_web_thk_mm = self.sp_col_tw.value()
        self.params.rafter_haunch_depth_mm = self.sp_raf_dh.value()
        self.params.rafter_apex_depth_mm = self.sp_raf_da.value()
        self.params.haunch_length_mm = self.sp_haunch_l.value()
        self.params.rafter_flange_width_mm = self.sp_raf_bf.value()
        self.params.rafter_flange_thk_mm = self.sp_raf_tf.value()
        self.params.rafter_web_thk_mm = self.sp_raf_tw.value()
        self.params.knee_plate_thk_mm = self.sp_kp_thk.value()
        self.params.knee_bolt_rows = self.sp_k_rows.value()
        self.params.knee_bolt_grade = self.cb_k_grade.currentText()
        self.params.apex_plate_thk_mm = self.sp_ap_thk.value()
        self.params.has_knee_diagonal_stiffener = self.chk_diag_stiff.isChecked()

    def _recalculate(self):
        self._sync_params()
        self.report = PEBFrameEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)
        self.lbl_notes.setText("\n".join(self.report.design_notes))

    def _on_apply(self):
        self._sync_params()
        self.report = PEBFrameEngine.calculate_design(self.params)
        scene_elements = PEBFrameEngine.generate_scene_elements(self.params)
        payload = {
            "component_type": 53,
            "component_name": "PEB Tapered Portal Frame (S53)",
            "parameters": self.params,
            "report": self.report,
            "scene_elements": scene_elements
        }
        self.frame_applied.emit(payload)
        self.accept()
