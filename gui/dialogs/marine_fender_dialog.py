"""
gui/dialogs/marine_fender_dialog.py

Interactive Tekla-Themed Dialog for Quay Wall Mooring Bollards & Rubber Marine Fenders
(Tekla Structures System Component 1070 / PIANC 2002 / BS 6349 / ACI 318 Parity).
Features live 2D CAD cross-section preview canvas, PIANC 2002 vessel berthing kinetic energy,
cone fender deflection ratings, UHMW-PE hull contact pressure, and bollard anchor breakout.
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

from core.marine_fender_engine import (
    BollardType, FenderType, QuayType, MarineFenderParameters,
    MarineFenderDesignReport, MarineFenderEngine
)


class MarineFenderPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the concrete quay, mooring bollard, anchor cage, and fender."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = MarineFenderParameters()
        self.report: Optional[MarineFenderDesignReport] = None
        self.setMinimumSize(560, 290)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: MarineFenderParameters, report: MarineFenderDesignReport):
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

        # Quay Wall Corner layout:
        # Quay top surface: y = 80
        # Quay vertical face: x = w * 0.55
        quay_top_y = 85.0
        quay_face_x = w * 0.52

        # 1. Concrete Quay Coping Beam
        painter.setBrush(QBrush(QColor(51, 65, 85, 180)))
        painter.setPen(QPen(QColor("#64748b"), 2))
        coping_rect = QRectF(40.0, quay_top_y, quay_face_x - 40.0, h - quay_top_y - 20.0)
        painter.drawRect(coping_rect)

        # 2. Mooring Bollard on Quay Top
        bollard_cx = quay_face_x - 120.0
        b_w = max(40.0, float(self.params.bollard_base_width_mm) * 0.08)
        b_h = max(30.0, float(self.params.bollard_height_mm) * 0.08)
        horn_w = max(50.0, float(self.params.horn_span_mm) * 0.08)

        # Bollard Base Flange
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRect(QRectF(bollard_cx - b_w / 2.0, quay_top_y - 8.0, b_w, 8.0))

        # Bollard Stem & Horn
        painter.drawRect(QRectF(bollard_cx - b_w * 0.25, quay_top_y - b_h, b_w * 0.5, b_h - 8.0))
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.drawRoundedRect(QRectF(bollard_cx - horn_w / 2.0, quay_top_y - b_h - 6.0, horn_w, 10.0), 3.0, 3.0)

        # 3. Bollard Anchor Bolts & Bottom Embedment Plate
        hef_px = max(40.0, float(self.params.anchor_embedment_depth_mm) * 0.08)
        pcd_px = max(25.0, float(self.params.anchor_bolt_pcd_mm) * 0.08)
        painter.setPen(QPen(QColor("#eab308"), 2))
        # Left bolt
        painter.drawLine(int(bollard_cx - pcd_px / 2.0), int(quay_top_y), int(bollard_cx - pcd_px / 2.0), int(quay_top_y + hef_px))
        # Right bolt
        painter.drawLine(int(bollard_cx + pcd_px / 2.0), int(quay_top_y), int(bollard_cx + pcd_px / 2.0), int(quay_top_y + hef_px))

        # Bottom reaction plate
        if self.params.has_bottom_embed_plate:
            painter.setBrush(QBrush(QColor("#ca8a04")))
            painter.drawRect(QRectF(bollard_cx - pcd_px / 2.0 - 10.0, quay_top_y + hef_px, pcd_px + 20.0, 5.0))

        # 4. Mooring Line Pull Vector
        pull_ang = math.radians(float(self.params.pull_vertical_angle_deg))
        rope_len = 80.0
        rx = bollard_cx - rope_len * math.cos(pull_ang)
        ry = (quay_top_y - b_h) - rope_len * math.sin(pull_ang)
        painter.setPen(QPen(QColor("#ef4444"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(int(bollard_cx), int(quay_top_y - b_h), int(rx), int(ry))

        # 5. Rubber Marine Fender (on Vertical Quay Face)
        f_h_px = max(35.0, float(self.params.fender_height_mm) * 0.07)
        f_base_px = max(40.0, float(self.params.fender_base_dia_mm) * 0.07)
        f_top_px = max(30.0, float(self.params.fender_top_dia_mm) * 0.07)
        fender_cy = quay_top_y + 110.0

        # Trapezoidal Cone Rubber Body
        cone_path = QPainterPath()
        cone_path.moveTo(quay_face_x, fender_cy - f_base_px / 2.0)
        cone_path.lineTo(quay_face_x + f_h_px, fender_cy - f_top_px / 2.0)
        cone_path.lineTo(quay_face_x + f_h_px, fender_cy + f_top_px / 2.0)
        cone_path.lineTo(quay_face_x, fender_cy + f_base_px / 2.0)
        cone_path.closeSubpath()

        painter.setBrush(QBrush(QColor(15, 23, 42)))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawPath(cone_path)

        # 6. Frontal Steel Shield Panel & Low-Friction Facing
        panel_w_px = max(50.0, float(self.params.panel_height_mm) * 0.07)
        panel_box_px = max(12.0, float(self.params.panel_box_thk_mm) * 0.07)
        panel_x = quay_face_x + f_h_px

        # Steel box panel (safety yellow)
        painter.setBrush(QBrush(QColor(234, 179, 8, 220)))
        painter.setPen(QPen(QColor("#ca8a04"), 2))
        painter.drawRect(QRectF(panel_x, fender_cy - panel_w_px / 2.0, panel_box_px, panel_w_px))

        # UHMW-PE pads (white)
        painter.setBrush(QBrush(QColor("#f8fafc")))
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.drawRect(QRectF(panel_x + panel_box_px, fender_cy - panel_w_px / 2.0 + 3.0, 5.0, panel_w_px - 6.0))

        # 7. Restraint Chains
        if self.params.has_restraint_chains:
            painter.setPen(QPen(QColor("#94a3b8"), 1.5, Qt.PenStyle.DotLine))
            # Top tension chain
            painter.drawLine(int(quay_face_x), int(fender_cy - f_base_px / 2.0 - 15.0), int(panel_x), int(fender_cy - panel_w_px / 2.0 + 5.0))
            # Bottom shear chain
            painter.drawLine(int(quay_face_x), int(fender_cy + f_base_px / 2.0 + 15.0), int(panel_x), int(fender_cy + panel_w_px / 2.0 - 5.0))

        # Annotations
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 25, f"Bollard: {self.params.bollard_type.value} ({self.params.rated_pull_capacity_kn:.0f} kN Pull, {self.params.num_anchor_bolts}x M{self.params.anchor_bolt_dia_mm:.0f} Anchors)")
        painter.drawText(15, 45, f"Fender: {self.params.fender_type.value} H={self.params.fender_height_mm:.0f}mm (Rated E={self.params.rated_energy_absorption_knm:.0f} kNm)")
        painter.drawText(15, 65, f"PIANC 2002: Berthing E_des={self.report.design_berthing_energy_knm:.1f} kNm | Reaction R={self.report.actual_reaction_force_kn:.1f} kN | Hull P={self.report.hull_contact_pressure_kpa:.1f} kPa")


class MarineFenderDialog(QDialog):
    """Tekla-Themed Dialog for Quay Wall Mooring Bollards & Rubber Fenders (Component 1070)."""

    marine_fender_applied = Signal(dict)

    def __init__(self, params: Optional[MarineFenderParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or MarineFenderParameters()
        self.report: Optional[MarineFenderDesignReport] = None

        self.setWindowTitle("Marine Fender & Mooring Bollard 1070 - PIANC 2002 / BS 6349")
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

        self.preview_widget = MarineFenderPreviewWidget()
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget()

        # Tab 1: Mooring Bollard & Anchor Cage
        tab_bollard = QWidget()
        l_bollard = QGridLayout(tab_bollard)

        l_bollard.addWidget(QLabel("Bollard Mark:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_bollard.addWidget(self.ed_name, 0, 1)

        l_bollard.addWidget(QLabel("Bollard Type:"), 0, 2)
        self.cb_btype = QComboBox()
        for bt in BollardType:
            self.cb_btype.addItem(bt.value, bt)
        self.cb_btype.setCurrentText(self.params.bollard_type.value)
        l_bollard.addWidget(self.cb_btype, 0, 3)

        l_bollard.addWidget(QLabel("Rated Pull Capacity (kN):"), 1, 0)
        self.sp_pull = QDoubleSpinBox()
        self.sp_pull.setRange(100.0, 5000.0)
        self.sp_pull.setValue(self.params.rated_pull_capacity_kn)
        l_bollard.addWidget(self.sp_pull, 1, 1)

        l_bollard.addWidget(QLabel("Bollard Height (mm):"), 1, 2)
        self.sp_bh = QDoubleSpinBox()
        self.sp_bh.setRange(300.0, 1500.0)
        self.sp_bh.setValue(self.params.bollard_height_mm)
        l_bollard.addWidget(self.sp_bh, 1, 3)

        l_bollard.addWidget(QLabel("Anchor Bolts Count:"), 2, 0)
        self.sp_nbolts = QSpinBox()
        self.sp_nbolts.setRange(4, 16)
        self.sp_nbolts.setValue(self.params.num_anchor_bolts)
        l_bollard.addWidget(self.sp_nbolts, 2, 1)

        l_bollard.addWidget(QLabel("Anchor Bolt Dia (mm):"), 2, 2)
        self.sp_bdia = QDoubleSpinBox()
        self.sp_bdia.setRange(24.0, 100.0)
        self.sp_bdia.setValue(self.params.anchor_bolt_dia_mm)
        l_bollard.addWidget(self.sp_bdia, 2, 3)

        l_bollard.addWidget(QLabel("Embedment Depth hef (mm):"), 3, 0)
        self.sp_hef = QDoubleSpinBox()
        self.sp_hef.setRange(300.0, 2500.0)
        self.sp_hef.setValue(self.params.anchor_embedment_depth_mm)
        l_bollard.addWidget(self.sp_hef, 3, 1)

        self.chk_embed_plate = QCheckBox("Bottom Anchor Reaction Plate")
        self.chk_embed_plate.setChecked(self.params.has_bottom_embed_plate)
        l_bollard.addWidget(self.chk_embed_plate, 3, 2, 1, 2)

        self.tabs.addTab(tab_bollard, "Mooring Bollard & Anchors")

        # Tab 2: Rubber Fender & Shield Panel
        tab_fender = QWidget()
        l_fender = QGridLayout(tab_fender)

        l_fender.addWidget(QLabel("Fender Type:"), 0, 0)
        self.cb_ftype = QComboBox()
        for ft in FenderType:
            self.cb_ftype.addItem(ft.value, ft)
        self.cb_ftype.setCurrentText(self.params.fender_type.value)
        l_fender.addWidget(self.cb_ftype, 0, 1)

        l_fender.addWidget(QLabel("Fender Standoff H (mm):"), 0, 2)
        self.sp_fh = QDoubleSpinBox()
        self.sp_fh.setRange(400.0, 3000.0)
        self.sp_fh.setValue(self.params.fender_height_mm)
        l_fender.addWidget(self.sp_fh, 0, 3)

        l_fender.addWidget(QLabel("Energy Capacity E (kNm):"), 1, 0)
        self.sp_energy = QDoubleSpinBox()
        self.sp_energy.setRange(50.0, 5000.0)
        self.sp_energy.setValue(self.params.rated_energy_absorption_knm)
        l_fender.addWidget(self.sp_energy, 1, 1)

        l_fender.addWidget(QLabel("Peak Reaction Force R (kN):"), 1, 2)
        self.sp_react = QDoubleSpinBox()
        self.sp_react.setRange(50.0, 6000.0)
        self.sp_react.setValue(self.params.rated_reaction_force_kn)
        l_fender.addWidget(self.sp_react, 1, 3)

        l_fender.addWidget(QLabel("Panel Width (mm):"), 2, 0)
        self.sp_pw = QDoubleSpinBox()
        self.sp_pw.setRange(1000.0, 5000.0)
        self.sp_pw.setValue(self.params.panel_width_mm)
        l_fender.addWidget(self.sp_pw, 2, 1)

        l_fender.addWidget(QLabel("Panel Height (mm):"), 2, 2)
        self.sp_ph = QDoubleSpinBox()
        self.sp_ph.setRange(1000.0, 5000.0)
        self.sp_ph.setValue(self.params.panel_height_mm)
        l_fender.addWidget(self.sp_ph, 2, 3)

        self.chk_chains = QCheckBox("Restraint Tension & Shear Chains")
        self.chk_chains.setChecked(self.params.has_restraint_chains)
        l_fender.addWidget(self.chk_chains, 3, 0, 1, 2)

        self.tabs.addTab(tab_fender, "Fender & Frontal Shield")

        # Tab 3: Vessel & Berthing Dynamics
        tab_vessel = QWidget()
        l_vessel = QGridLayout(tab_vessel)

        l_vessel.addWidget(QLabel("Vessel Displacement (DWT):"), 0, 0)
        self.sp_dwt = QDoubleSpinBox()
        self.sp_dwt.setRange(500.0, 300000.0)
        self.sp_dwt.setValue(self.params.vessel_displacement_dwt)
        l_vessel.addWidget(self.sp_dwt, 0, 1)

        l_vessel.addWidget(QLabel("Berthing Velocity (m/s):"), 0, 2)
        self.sp_vb = QDoubleSpinBox()
        self.sp_vb.setRange(0.02, 0.50)
        self.sp_vb.setSingleStep(0.01)
        self.sp_vb.setValue(self.params.berthing_velocity_ms)
        l_vessel.addWidget(self.sp_vb, 0, 3)

        l_vessel.addWidget(QLabel("Vessel Length Loa (m):"), 1, 0)
        self.sp_loa = QDoubleSpinBox()
        self.sp_loa.setRange(30.0, 450.0)
        self.sp_loa.setValue(self.params.vessel_length_oa_m)
        l_vessel.addWidget(self.sp_loa, 1, 1)

        l_vessel.addWidget(QLabel("Vessel Beam B (m):"), 1, 2)
        self.sp_beam = QDoubleSpinBox()
        self.sp_beam.setRange(5.0, 80.0)
        self.sp_beam.setValue(self.params.vessel_beam_m)
        l_vessel.addWidget(self.sp_beam, 1, 3)

        self.tabs.addTab(tab_vessel, "Vessel & Berthing")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Report
        self.grp_report = QGroupBox("PIANC 2002 Berthing Energy & BS 6349 Marine Anchorage Verification")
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
            self.sp_pull, self.sp_bh, self.sp_nbolts, self.sp_bdia, self.sp_hef,
            self.sp_fh, self.sp_energy, self.sp_react, self.sp_pw, self.sp_ph,
            self.sp_dwt, self.sp_vb, self.sp_loa, self.sp_beam
        ]:
            widget.valueChanged.connect(self._recalculate)
        self.cb_btype.currentIndexChanged.connect(self._recalculate)
        self.cb_ftype.currentIndexChanged.connect(self._recalculate)
        self.chk_embed_plate.toggled.connect(self._recalculate)
        self.chk_chains.toggled.connect(self._recalculate)

    def _sync_params(self):
        self.params.name = self.ed_name.text()
        self.params.bollard_type = self.cb_btype.currentData()
        self.params.rated_pull_capacity_kn = self.sp_pull.value()
        self.params.bollard_height_mm = self.sp_bh.value()
        self.params.num_anchor_bolts = self.sp_nbolts.value()
        self.params.anchor_bolt_dia_mm = self.sp_bdia.value()
        self.params.anchor_embedment_depth_mm = self.sp_hef.value()
        self.params.has_bottom_embed_plate = self.chk_embed_plate.isChecked()
        self.params.fender_type = self.cb_ftype.currentData()
        self.params.fender_height_mm = self.sp_fh.value()
        self.params.rated_energy_absorption_knm = self.sp_energy.value()
        self.params.rated_reaction_force_kn = self.sp_react.value()
        self.params.panel_width_mm = self.sp_pw.value()
        self.params.panel_height_mm = self.sp_ph.value()
        self.params.has_restraint_chains = self.chk_chains.isChecked()
        self.params.vessel_displacement_dwt = self.sp_dwt.value()
        self.params.berthing_velocity_ms = self.sp_vb.value()
        self.params.vessel_length_oa_m = self.sp_loa.value()
        self.params.vessel_beam_m = self.sp_beam.value()

    def _recalculate(self):
        self._sync_params()
        engine = MarineFenderEngine(self.params)
        self.report = engine.calculate_design()
        self.preview_widget.update_data(self.params, self.report)

        color = "#86efac" if self.report.is_overall_ok else "#fca5a5"
        summary = f"<b>{self.report.status_summary}</b> | Berthing Energy: {self.report.design_berthing_energy_knm:.1f} kNm vs Capacity {self.report.fender_energy_capacity_knm:.1f} kNm (Ratio: {self.report.fender_energy_ratio:.2f})<br>"
        summary += f"Fender Reaction: {self.report.actual_reaction_force_kn:.1f} kN | Hull Contact Pressure: {self.report.hull_contact_pressure_kpa:.1f} kPa / Limit {self.report.hull_pressure_allowable_kpa:.1f} kPa<br>"
        summary += f"Bollard Tension per Bolt: {self.report.tension_per_bolt_kn:.1f} kN / {self.report.bolt_tensile_capacity_kn:.1f} kN | "
        summary += f"Concrete Breakout Cone: {self.report.concrete_breakout_capacity_kn:.0f} kN"
        self.lbl_status.setText(summary)
        self.lbl_status.setStyleSheet(f"color: {color};")

    def _on_apply(self):
        self._recalculate()
        engine = MarineFenderEngine(self.params)
        elements = engine.generate_scene_elements()
        self.marine_fender_applied.emit({
            "component_type": 1070,
            "parameters": self.params,
            "report": self.report,
            "scene_elements": elements
        })
