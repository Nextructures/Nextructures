"""
gui/dialogs/subsea_umbilical_termination_assembly_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Umbilical
Termination Assembly (UTA) Structural Landing Porch & Hang-Off Frame (Tekla Component 1043).
Shortcut: Ctrl+Alt+Shift+Q.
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

from core.subsea_umbilical_termination_assembly_engine import (
    SubseaUmbilicalTerminationAssemblyParameters, SubseaUmbilicalTerminationAssemblyReport,
    SubseaUmbilicalTerminationAssemblyEngine, UTAArrangement
)


class SubseaUmbilicalTerminationAssemblyPreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the UTA skid chassis frame,
    corner posts, upper bridge box girder, split armor wire hang-off clamp,
    bend stiffener receptacle, ROV hot-stab panels, docking guide funnels, and lifting padeyes.
    """

    def __init__(self, params: SubseaUmbilicalTerminationAssemblyParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaUmbilicalTerminationAssemblyEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaUmbilicalTerminationAssemblyParameters, report: SubseaUmbilicalTerminationAssemblyReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.52

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        frame_l = p.frame_length_mm + 500.0
        frame_h = p.frame_height_mm + 600.0
        scale = min((w * 0.78) / frame_l, (h * 0.70) / frame_h)

        l_px = p.frame_length_mm * scale
        h_px = p.frame_height_mm * scale
        t_px = p.frame_tube_size_mm * scale

        fx = cx - l_px / 2.0
        fy = cy - h_px / 2.0

        # 1. Base Skid Runner Frame (Lower chord)
        painter.setPen(QPen(QColor(56, 189, 248), 2))
        painter.setBrush(QBrush(QColor(30, 41, 59)))
        painter.drawRect(QRectF(fx, fy + h_px - t_px, l_px, t_px))

        # 2. Upper Perimeter Frame Chord
        painter.drawRect(QRectF(fx, fy, l_px, t_px))

        # 3. Corner Columns (Left & Right)
        painter.setPen(QPen(QColor(14, 165, 233), 2))
        painter.setBrush(QBrush(QColor(51, 65, 85)))
        painter.drawRect(QRectF(fx, fy + t_px, t_px, h_px - 2 * t_px))
        painter.drawRect(QRectF(fx + l_px - t_px, fy + t_px, t_px, h_px - 2 * t_px))

        # 4. Transverse Heavy Bridge Support Girder
        bridge_w_px = 300.0 * scale
        bridge_h_px = 250.0 * scale
        bridge_x = cx - bridge_w_px / 2.0
        bridge_y = fy + t_px
        painter.setPen(QPen(QColor(2, 132, 199), 2))
        painter.setBrush(QBrush(QColor(30, 58, 95)))
        painter.drawRect(QRectF(bridge_x, bridge_y, bridge_w_px, bridge_h_px))

        # 5. Split Armor Wire Hang-Off Clamp
        collar_dia_px = p.hang_off_flange_dia_mm * scale
        collar_thk_px = p.hang_off_flange_thk_mm * scale
        clamp_x = cx - collar_dia_px / 2.0
        clamp_y = bridge_y + bridge_h_px
        painter.setPen(QPen(QColor(245, 158, 11), 2))
        painter.setBrush(QBrush(QColor(217, 119, 6)))
        painter.drawRect(QRectF(clamp_x, clamp_y, collar_dia_px, collar_thk_px))

        # Clamp Bolt Studs
        painter.setPen(QPen(QColor(254, 240, 138), 2))
        for i in range(5):
            bx = clamp_x + 15.0 * scale + i * (collar_dia_px - 30.0 * scale) / 4.0
            painter.drawLine(bx, clamp_y + 4.0, bx, clamp_y + collar_thk_px - 4.0)

        # 6. Conical Bend Stiffener Receptacle Interface Collar
        stiff_dia_px = p.bend_stiffener_interface_dia_mm * scale
        stiff_y = clamp_y + collar_thk_px
        painter.setPen(QPen(QColor(13, 148, 136), 2))
        painter.setBrush(QBrush(QColor(15, 118, 110)))
        receptacle_poly = QPolygonF([
            QPointF(cx - stiff_dia_px / 2.0, stiff_y),
            QPointF(cx + stiff_dia_px / 2.0, stiff_y),
            QPointF(cx + stiff_dia_px * 0.35, stiff_y + 120.0 * scale),
            QPointF(cx - stiff_dia_px * 0.35, stiff_y + 120.0 * scale)
        ])
        painter.drawPolygon(receptacle_poly)

        # Subsea Umbilical Body (Center downwards)
        umb_dia_px = p.umbilical_od_mm * scale
        painter.setPen(QPen(QColor(249, 115, 22), 3))
        painter.setBrush(QBrush(QColor(234, 88, 12)))
        painter.drawRect(QRectF(cx - umb_dia_px / 2.0, stiff_y + 120.0 * scale, umb_dia_px, h - (stiff_y + 120.0 * scale) - 30))

        # 7. ROV Hot-Stab Panels (Side boxes)
        for i, hx in enumerate([fx + t_px + 30.0 * scale, fx + l_px - t_px - 140.0 * scale]):
            painter.setPen(QPen(QColor(225, 29, 72), 2))
            painter.setBrush(QBrush(QColor(190, 18, 60)))
            painter.drawRect(QRectF(hx, cy - 80.0 * scale, 110.0 * scale, 160.0 * scale))
            # Hot stab receptacles
            painter.setPen(QPen(QColor(255, 255, 255), 1.5))
            painter.drawEllipse(QPointF(hx + 55.0 * scale, cy - 30.0 * scale), 14.0 * scale, 14.0 * scale)
            painter.drawEllipse(QPointF(hx + 55.0 * scale, cy + 30.0 * scale), 14.0 * scale, 14.0 * scale)

        # 8. ROV Docking Guide Funnels (Conical entry ports)
        funnel_d_px = p.guide_funnel_dia_mm * scale
        for i, gx in enumerate([fx + 100.0 * scale, fx + l_px - 100.0 * scale - funnel_d_px]):
            painter.setPen(QPen(QColor(251, 191, 36), 2))
            painter.setBrush(QBrush(QColor(245, 158, 11)))
            f_poly = QPolygonF([
                QPointF(gx, fy + 80.0 * scale),
                QPointF(gx + funnel_d_px, fy + 80.0 * scale),
                QPointF(gx + funnel_d_px * 0.70, fy + 160.0 * scale),
                QPointF(gx + funnel_d_px * 0.30, fy + 160.0 * scale),
            ])
            painter.drawPolygon(f_poly)

        # 9. Corner Rigging Lifting Padeyes
        for i, px in enumerate([fx + 10.0, fx + l_px - 35.0 * scale]):
            painter.setPen(QPen(QColor(249, 115, 22), 2))
            painter.setBrush(QBrush(QColor(234, 88, 12)))
            painter.drawRect(QRectF(px, fy - 50.0 * scale, 25.0 * scale, 50.0 * scale))
            painter.setPen(QPen(QColor(255, 255, 255), 1.5))
            painter.drawEllipse(QPointF(px + 12.5 * scale, fy - 25.0 * scale), 7.0 * scale, 7.0 * scale)

        # HUD Annotation Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(226, 232, 240))
        painter.drawText(15, 25, "Tekla Component 1043: Subsea Umbilical UTA Frame")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 45, f"Chassis: {p.frame_length_mm:.0f} x {p.frame_width_mm:.0f} x {p.frame_height_mm:.0f} mm (RHS {p.frame_tube_size_mm:.0f}x{p.frame_tube_thk_mm:.0f})")
        painter.drawText(15, 62, f"Umbilical OD: {p.umbilical_od_mm:.0f} mm | Tension: {p.armor_wire_tension_kn:.0f} kN")
        painter.drawText(15, 79, f"Hang-Off Collar: OD {p.hang_off_flange_dia_mm:.0f} mm x t {p.hang_off_flange_thk_mm:.0f} mm ({p.clamp_bolt_count}x M{p.clamp_bolt_dia_mm:.0f})")
        painter.drawText(15, 96, f"Clamp Grip Cap: {r.clamp_friction_capacity_kn:.1f} kN | Bridge M: {r.bridge_girder_moment_knm:.1f} kNm")

        # Status badge
        badge_color = QColor(22, 163, 74) if r.status == "PASS" else QColor(220, 38, 38)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 180, 15, 165, 30), 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(w - 180, 15, 165, 30), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")


class SubseaUmbilicalTerminationAssemblyDialog(QDialog):
    """
    Interactive CAD Dialog for Tekla Component 1043 (Subsea Umbilical Termination Assembly).
    """

    uta_frame_applied = Signal(dict)

    def __init__(self, params: Optional[SubseaUmbilicalTerminationAssemblyParameters] = None, target_obj=None, parent=None):
        super().__init__(parent)
        self.params = params or SubseaUmbilicalTerminationAssemblyParameters()
        self.target_obj = target_obj
        self._updating = False

        self.setWindowTitle("Subsea Umbilical UTA Frame (Tekla 1043) - API 17E / ISO 13628-5")
        self.resize(960, 640)
        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Frame & Hang-Off
        tab_frame = QWidget()
        form_frame = QFormLayout(tab_frame)

        self.combo_arrangement = QComboBox()
        for a in UTAArrangement:
            self.combo_arrangement.addItem(a.value.replace("_", " ").title(), a)
        self.combo_arrangement.currentIndexChanged.connect(self._on_param_changed)
        form_frame.addRow("UTA Arrangement:", self.combo_arrangement)

        self.spin_umbilical_od = QDoubleSpinBox()
        self.spin_umbilical_od.setRange(80.0, 400.0)
        self.spin_umbilical_od.setSuffix(" mm")
        self.spin_umbilical_od.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Umbilical Outer Dia:", self.spin_umbilical_od)

        self.spin_frame_len = QDoubleSpinBox()
        self.spin_frame_len.setRange(1500.0, 5000.0)
        self.spin_frame_len.setSuffix(" mm")
        self.spin_frame_len.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Chassis Frame Length:", self.spin_frame_len)

        self.spin_frame_wid = QDoubleSpinBox()
        self.spin_frame_wid.setRange(1000.0, 3000.0)
        self.spin_frame_wid.setSuffix(" mm")
        self.spin_frame_wid.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Chassis Frame Width:", self.spin_frame_wid)

        self.spin_frame_h = QDoubleSpinBox()
        self.spin_frame_h.setRange(1000.0, 3000.0)
        self.spin_frame_h.setSuffix(" mm")
        self.spin_frame_h.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Chassis Frame Height:", self.spin_frame_h)

        self.spin_tube_size = QDoubleSpinBox()
        self.spin_tube_size.setRange(100.0, 250.0)
        self.spin_tube_size.setSuffix(" mm")
        self.spin_tube_size.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Chassis RHS Size:", self.spin_tube_size)

        self.spin_hangoff_dia = QDoubleSpinBox()
        self.spin_hangoff_dia.setRange(300.0, 900.0)
        self.spin_hangoff_dia.setSuffix(" mm")
        self.spin_hangoff_dia.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Hang-Off Flange OD:", self.spin_hangoff_dia)

        self.spin_hangoff_thk = QDoubleSpinBox()
        self.spin_hangoff_thk.setRange(40.0, 150.0)
        self.spin_hangoff_thk.setSuffix(" mm")
        self.spin_hangoff_thk.valueChanged.connect(self._on_param_changed)
        form_frame.addRow("Hang-Off Flange Thk:", self.spin_hangoff_thk)

        self.tabs.addTab(tab_frame, "Frame & Hang-Off")

        # Tab 2: Loads & Rigging
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(200.0, 2500.0)
        self.spin_tension.setSuffix(" kN")
        self.spin_tension.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Armor Wire Tension:", self.spin_tension)

        self.spin_stiffener_dia = QDoubleSpinBox()
        self.spin_stiffener_dia.setRange(250.0, 800.0)
        self.spin_stiffener_dia.setSuffix(" mm")
        self.spin_stiffener_dia.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Bend Stiffener Receptacle OD:", self.spin_stiffener_dia)

        self.spin_funnel_dia = QDoubleSpinBox()
        self.spin_funnel_dia.setRange(150.0, 500.0)
        self.spin_funnel_dia.setSuffix(" mm")
        self.spin_funnel_dia.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("ROV Guide Funnel OD:", self.spin_funnel_dia)

        self.spin_bolt_count = QSpinBox()
        self.spin_bolt_count.setRange(4, 20)
        self.spin_bolt_count.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Split Clamp Stud Count:", self.spin_bolt_count)

        self.spin_anode_count = QSpinBox()
        self.spin_anode_count.setRange(2, 12)
        self.spin_anode_count.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Sacrificial Zinc Anodes:", self.spin_anode_count)

        self.tabs.addTab(tab_loads, "Loads & Rigging")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+Q)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = SubseaUmbilicalTerminationAssemblyPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_arrangement.findData(p.arrangement)
        if idx >= 0:
            self.combo_arrangement.setCurrentIndex(idx)
        self.spin_umbilical_od.setValue(p.umbilical_od_mm)
        self.spin_frame_len.setValue(p.frame_length_mm)
        self.spin_frame_wid.setValue(p.frame_width_mm)
        self.spin_frame_h.setValue(p.frame_height_mm)
        self.spin_tube_size.setValue(p.frame_tube_size_mm)
        self.spin_hangoff_dia.setValue(p.hang_off_flange_dia_mm)
        self.spin_hangoff_thk.setValue(p.hang_off_flange_thk_mm)
        self.spin_tension.setValue(p.armor_wire_tension_kn)
        self.spin_stiffener_dia.setValue(p.bend_stiffener_interface_dia_mm)
        self.spin_funnel_dia.setValue(p.guide_funnel_dia_mm)
        self.spin_bolt_count.setValue(p.clamp_bolt_count)
        self.spin_anode_count.setValue(p.anode_count)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.arrangement = self.combo_arrangement.currentData()
        p.umbilical_od_mm = self.spin_umbilical_od.value()
        p.frame_length_mm = self.spin_frame_len.value()
        p.frame_width_mm = self.spin_frame_wid.value()
        p.frame_height_mm = self.spin_frame_h.value()
        p.frame_tube_size_mm = self.spin_tube_size.value()
        p.hang_off_flange_dia_mm = self.spin_hangoff_dia.value()
        p.hang_off_flange_thk_mm = self.spin_hangoff_thk.value()
        p.armor_wire_tension_kn = self.spin_tension.value()
        p.bend_stiffener_interface_dia_mm = self.spin_stiffener_dia.value()
        p.guide_funnel_dia_mm = self.spin_funnel_dia.value()
        p.clamp_bolt_count = self.spin_bolt_count.value()
        p.anode_count = self.spin_anode_count.value()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaUmbilicalTerminationAssemblyEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.uta_frame_applied.emit({
            "component_type": "SUBSEA_UMBILICAL_TERMINATION_ASSEMBLY_1043",
            "macro_number": 1043,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
