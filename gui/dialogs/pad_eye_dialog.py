"""
gui/dialogs/pad_eye_dialog.py

Interactive Tekla-Themed Dialog for Heavy Offshore Lift Pad Eyes & Lifting Trunnions
(Tekla Structures System Component 70 / DNV-ST-N001 / AISC Parity).
Features live 2D CAD elevation preview canvas, pin contact bearing, tear-out rupture,
cheek plate weld sizing, and DNV-ST-N001 out-of-plane lateral bending verification.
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

from core.pad_eye_engine import (
    LiftPointType, PadEyeParameters, PadEyeDesignReport, PadEyeEngine
)


class PadEyePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the pad eye main plate, cheek plates, pin hole, and sling pull vector."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = PadEyeParameters()
        self.report: Optional[PadEyeDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: PadEyeParameters, report: PadEyeDesignReport):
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

        cx = w * 0.45
        base_y = h - 45.0

        p_h = max(200.0, float(self.params.main_plate_height_mm))
        p_w = max(150.0, float(self.params.main_plate_width_mm))

        scale = min((h - 80.0) / p_h, (w - 200.0) / p_w)

        # Scaled dimensions
        w_base = p_w * scale
        h_total = p_h * scale
        h_hole = float(self.params.hole_center_height_mm) * scale
        r_head = float(self.params.hole_radius_head_mm) * scale
        d_hole = float(self.params.pin_hole_dia_mm) * scale

        hole_cy = base_y - h_hole

        # 1. Base Structure Line
        painter.setPen(QPen(QColor("#64748b"), 3))
        painter.drawLine(int(cx - w_base * 0.8), int(base_y), int(cx + w_base * 0.8), int(base_y))

        # 2. Main Pad Eye Plate Contour
        path = QPainterPath()
        path.moveTo(cx - w_base / 2.0, base_y)
        path.lineTo(cx - r_head, hole_cy)
        path.arcTo(cx - r_head, hole_cy - r_head, r_head * 2.0, r_head * 2.0, 180, -180)
        path.lineTo(cx + w_base / 2.0, base_y)
        path.closeSubpath()

        painter.setBrush(QBrush(QColor(30, 41, 59, 180)))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawPath(path)

        # 3. Cheek Reinforcing Plates (Circular Rings)
        if self.params.has_cheek_plates:
            d_cheek = float(self.params.cheek_plate_outer_dia_mm) * scale
            r_cheek = d_cheek / 2.0
            painter.setBrush(QBrush(QColor(14, 165, 233, 50)))
            painter.setPen(QPen(QColor("#0284c7"), 2, Qt.PenStyle.DashLine))
            painter.drawEllipse(QPointF(cx, hole_cy), r_cheek, r_cheek)

            # Weld symbol outline
            painter.setPen(QPen(QColor("#f59e0b"), 1.5, Qt.PenStyle.DotLine))
            painter.drawEllipse(QPointF(cx, hole_cy), r_cheek + 4.0, r_cheek + 4.0)

        # 4. Pin Hole & Shackle Pin
        painter.setBrush(QBrush(QColor("#0d1117")))
        painter.setPen(QPen(QColor("#e2e8f0"), 2))
        painter.drawEllipse(QPointF(cx, hole_cy), d_hole / 2.0, d_hole / 2.0)

        # Shackle pin indicator
        d_pin = float(self.params.shackle_pin_dia_mm) * scale
        painter.setBrush(QBrush(QColor(239, 68, 68, 60)))
        painter.setPen(QPen(QColor("#ef4444"), 1.5))
        painter.drawEllipse(QPointF(cx, hole_cy), d_pin / 2.0, d_pin / 2.0)

        # 5. Sling Pull Vector Arrow
        ang_rad = math.radians(float(self.params.sling_angle_to_horizontal_deg))
        arrow_len = 70.0
        ax = cx + arrow_len * math.cos(ang_rad)
        ay = hole_cy - arrow_len * math.sin(ang_rad)

        painter.setPen(QPen(QColor("#eab308"), 2.5))
        painter.drawLine(int(cx), int(hole_cy), int(ax), int(ay))
        # Arrowhead
        arr_tip = QPointF(ax, ay)
        tip_ang = math.atan2(ay - hole_cy, ax - cx)
        p1 = QPointF(ax - 12 * math.cos(tip_ang - 0.4), ay - 12 * math.sin(tip_ang - 0.4))
        p2 = QPointF(ax - 12 * math.cos(tip_ang + 0.4), ay - 12 * math.sin(tip_ang + 0.4))
        arr_poly = QPainterPath()
        arr_poly.moveTo(arr_tip)
        arr_poly.lineTo(p1)
        arr_poly.lineTo(p2)
        arr_poly.closeSubpath()
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.drawPath(arr_poly)

        # Annotations
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 25, f"WLL: {self.params.working_lift_load_tonnes:.0f}t (DAF: {self.params.dynamic_amp_factor_daf:.2f}, Sling: {self.params.sling_angle_to_horizontal_deg:.0f}\u00b0)")
        painter.drawText(15, 45, f"P_des: {self.report.factored_sling_pull_kn:.1f} kN | P_lat: {self.report.out_of_plane_lateral_kn:.1f} kN")
        painter.drawText(15, 65, f"Plate: t={self.params.main_plate_thk_mm:.0f}mm | Cheek: 2x t={self.params.cheek_plate_thk_mm:.0f}mm (Total t={self.report.total_bearing_thk_mm:.0f}mm)")
        painter.drawText(int(ax + 8), int(ay), f"{self.params.sling_angle_to_horizontal_deg:.0f}\u00b0 Sling Line")


class PadEyeDialog(QDialog):
    """Tekla-Themed Dialog for Heavy Offshore Pad Eye & Trunnion (System Component 70)."""

    pad_eye_applied = Signal(dict)

    def __init__(self, params: Optional[PadEyeParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or PadEyeParameters()
        self.report: Optional[PadEyeDesignReport] = None

        self.setWindowTitle("Heavy Offshore Pad Eye & Trunnion 70 - DNV-ST-N001 / AISC")
        self.setMinimumSize(860, 670)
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

        self.preview_widget = PadEyePreviewWidget()
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget()

        # Tab 1: Loads & Geometry
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Pad Eye Mark:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Lift Point Type:"), 0, 2)
        self.cb_type = QComboBox()
        for lt in LiftPointType:
            self.cb_type.addItem(lt.value, lt)
        self.cb_type.setCurrentText(self.params.point_type.value)
        l_geom.addWidget(self.cb_type, 0, 3)

        l_geom.addWidget(QLabel("Working Load WLL (tonnes):"), 1, 0)
        self.sp_wll = QDoubleSpinBox()
        self.sp_wll.setRange(1.0, 3000.0)
        self.sp_wll.setValue(self.params.working_lift_load_tonnes)
        l_geom.addWidget(self.sp_wll, 1, 1)

        l_geom.addWidget(QLabel("Dynamic Amp Factor DAF:"), 1, 2)
        self.sp_daf = QDoubleSpinBox()
        self.sp_daf.setRange(1.0, 3.0)
        self.sp_daf.setSingleStep(0.05)
        self.sp_daf.setValue(self.params.dynamic_amp_factor_daf)
        l_geom.addWidget(self.sp_daf, 1, 3)

        l_geom.addWidget(QLabel("Sling Angle to Horiz (\u00b0):"), 2, 0)
        self.sp_sling_ang = QDoubleSpinBox()
        self.sp_sling_ang.setRange(30.0, 90.0)
        self.sp_sling_ang.setValue(self.params.sling_angle_to_horizontal_deg)
        l_geom.addWidget(self.sp_sling_ang, 2, 1)

        l_geom.addWidget(QLabel("Side Load Percentage (%):"), 2, 2)
        self.sp_side_pct = QDoubleSpinBox()
        self.sp_side_pct.setRange(0.0, 25.0)
        self.sp_side_pct.setValue(self.params.lateral_load_percentage)
        l_geom.addWidget(self.sp_side_pct, 2, 3)

        l_geom.addWidget(QLabel("Main Plate Thk tp (mm):"), 3, 0)
        self.sp_tp = QDoubleSpinBox()
        self.sp_tp.setRange(10.0, 250.0)
        self.sp_tp.setValue(self.params.main_plate_thk_mm)
        l_geom.addWidget(self.sp_tp, 3, 1)

        l_geom.addWidget(QLabel("Main Plate Height H (mm):"), 3, 2)
        self.sp_hp = QDoubleSpinBox()
        self.sp_hp.setRange(100.0, 3000.0)
        self.sp_hp.setValue(self.params.main_plate_height_mm)
        l_geom.addWidget(self.sp_hp, 3, 3)

        l_geom.addWidget(QLabel("Pin Hole Diameter dh (mm):"), 4, 0)
        self.sp_dh = QDoubleSpinBox()
        self.sp_dh.setRange(20.0, 500.0)
        self.sp_dh.setValue(self.params.pin_hole_dia_mm)
        l_geom.addWidget(self.sp_dh, 4, 1)

        l_geom.addWidget(QLabel("Hole Center Height Hc (mm):"), 4, 2)
        self.sp_hc = QDoubleSpinBox()
        self.sp_hc.setRange(50.0, 2500.0)
        self.sp_hc.setValue(self.params.hole_center_height_mm)
        l_geom.addWidget(self.sp_hc, 4, 3)

        self.tabs.addTab(tab_geom, "Pad Eye Geometry")

        # Tab 2: Cheeks & Shackle
        tab_cheeks = QWidget()
        l_cheeks = QGridLayout(tab_cheeks)

        self.chk_cheeks = QCheckBox("Enable Circular Cheek Doubler Plates")
        self.chk_cheeks.setChecked(self.params.has_cheek_plates)
        l_cheeks.addWidget(self.chk_cheeks, 0, 0, 1, 2)

        l_cheeks.addWidget(QLabel("Cheek Plate Thk tc (mm):"), 1, 0)
        self.sp_tc = QDoubleSpinBox()
        self.sp_tc.setRange(5.0, 150.0)
        self.sp_tc.setValue(self.params.cheek_plate_thk_mm)
        l_cheeks.addWidget(self.sp_tc, 1, 1)

        l_cheeks.addWidget(QLabel("Cheek Outer Dia (mm):"), 1, 2)
        self.sp_dcheek = QDoubleSpinBox()
        self.sp_dcheek.setRange(50.0, 1000.0)
        self.sp_dcheek.setValue(self.params.cheek_plate_outer_dia_mm)
        l_cheeks.addWidget(self.sp_dcheek, 1, 3)

        l_cheeks.addWidget(QLabel("Cheek Fillet Weld Size aw (mm):"), 2, 0)
        self.sp_weld_aw = QDoubleSpinBox()
        self.sp_weld_aw.setRange(4.0, 50.0)
        self.sp_weld_aw.setValue(self.params.cheek_weld_size_mm)
        l_cheeks.addWidget(self.sp_weld_aw, 2, 1)

        l_cheeks.addWidget(QLabel("Shackle Pin Dia (mm):"), 2, 2)
        self.sp_dpin = QDoubleSpinBox()
        self.sp_dpin.setRange(16.0, 450.0)
        self.sp_dpin.setValue(self.params.shackle_pin_dia_mm)
        l_cheeks.addWidget(self.sp_dpin, 2, 3)

        self.tabs.addTab(tab_cheeks, "Cheek Plates & Shackle")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Report
        self.grp_report = QGroupBox("DNV-ST-N001 / AISC Pad Eye Verification Status")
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
            self.sp_wll, self.sp_daf, self.sp_sling_ang, self.sp_side_pct,
            self.sp_tp, self.sp_hp, self.sp_dh, self.sp_hc, self.sp_tc,
            self.sp_dcheek, self.sp_weld_aw, self.sp_dpin
        ]:
            widget.valueChanged.connect(self._recalculate)
        self.chk_cheeks.toggled.connect(self._recalculate)
        self.cb_type.currentIndexChanged.connect(self._recalculate)

    def _sync_params(self):
        self.params.name = self.ed_name.text()
        self.params.point_type = self.cb_type.currentData()
        self.params.working_lift_load_tonnes = self.sp_wll.value()
        self.params.dynamic_amp_factor_daf = self.sp_daf.value()
        self.params.sling_angle_to_horizontal_deg = self.sp_sling_ang.value()
        self.params.lateral_load_percentage = self.sp_side_pct.value()
        self.params.main_plate_thk_mm = self.sp_tp.value()
        self.params.main_plate_height_mm = self.sp_hp.value()
        self.params.pin_hole_dia_mm = self.sp_dh.value()
        self.params.hole_center_height_mm = self.sp_hc.value()
        self.params.has_cheek_plates = self.chk_cheeks.isChecked()
        self.params.cheek_plate_thk_mm = self.sp_tc.value()
        self.params.cheek_plate_outer_dia_mm = self.sp_dcheek.value()
        self.params.cheek_weld_size_mm = self.sp_weld_aw.value()
        self.params.shackle_pin_dia_mm = self.sp_dpin.value()

    def _recalculate(self):
        self._sync_params()
        engine = PadEyeEngine(self.params)
        self.report = engine.calculate_design()
        self.preview_widget.update_data(self.params, self.report)

        color = "#86efac" if self.report.is_overall_ok else "#fca5a5"
        summary = f"<b>{self.report.status_summary}</b> | Factored Lift Pull: {self.report.factored_sling_pull_kn:.1f} kN (Lateral Side: {self.report.out_of_plane_lateral_kn:.1f} kN)<br>"
        summary += f"Bearing Stress: {self.report.pin_bearing_stress_mpa:.1f} MPa / {self.report.pin_bearing_allowable_mpa:.1f} MPa | "
        summary += f"Net Tension Rupture: {self.report.net_section_tension_stress_mpa:.1f} MPa / {self.report.net_section_allowable_mpa:.1f} MPa<br>"
        summary += f"Shear Tear-Out: {self.report.shear_tear_out_stress_mpa:.1f} MPa / {self.report.shear_tear_out_allowable_mpa:.1f} MPa | "
        summary += f"Base Combined Stress: {self.report.base_combined_stress_mpa:.1f} MPa / {self.report.base_allowable_mpa:.1f} MPa"
        self.lbl_status.setText(summary)
        self.lbl_status.setStyleSheet(f"color: {color};")

    def _on_apply(self):
        self._recalculate()
        engine = PadEyeEngine(self.params)
        elements = engine.generate_scene_elements()
        self.pad_eye_applied.emit({
            "component_type": 70,
            "parameters": self.params,
            "report": self.report,
            "scene_elements": elements
        })
