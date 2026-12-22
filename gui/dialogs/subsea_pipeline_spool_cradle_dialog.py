"""
gui/dialogs/subsea_pipeline_spool_cradle_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Pipeline Tie-In Rigid Spool /
Jumper Saddle Clamp & Alignment Cradle (Tekla Component 1041).
Shortcut: Ctrl+Alt+Shift+S.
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

from core.subsea_pipeline_spool_cradle_engine import (
    SubseaPipelineSpoolCradleParameters, SubseaPipelineSpoolCradleReport,
    SubseaPipelineSpoolCradleEngine, SpoolCradleType
)


class SubseaPipelineSpoolCradlePreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the mudmat foundation baseplate,
    leveling jack screw pedestals, sliding carriage bedplate with PTFE sheet,
    lower polyurethane cushion saddle, flowline pipe, upper retaining strap,
    ROV lead-in guide horns, and zinc anodes.
    """

    def __init__(self, params: SubseaPipelineSpoolCradleParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaPipelineSpoolCradleEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaPipelineSpoolCradleParameters, report: SubseaPipelineSpoolCradleReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.54

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        total_w = p.base_plate_length_mm + 500.0
        total_h = 1300.0
        scale = min((w * 0.78) / total_w, (h * 0.65) / total_h)

        base_l_px = p.base_plate_length_mm * scale
        base_t_px = p.base_plate_thk_mm * scale
        cradle_l_px = p.cradle_length_mm * scale
        pipe_r_px = (p.pipe_od_mm / 2.0) * scale

        base_x = cx - base_l_px / 2.0
        base_y = cy + 120.0 * scale

        # 1. Mudmat Foundation Baseplate & Skirt
        painter.setPen(QPen(QColor(56, 189, 248), 2))
        painter.setBrush(QBrush(QColor(30, 41, 59)))
        painter.drawRect(QRectF(base_x, base_y, base_l_px, base_t_px))

        # Mudmat Skirt Blades (Penetration into seabed)
        skirt_d_px = 70.0 * scale
        painter.setPen(QPen(QColor(14, 165, 233), 2))
        painter.drawLine(base_x + 10.0, base_y + base_t_px, base_x + 10.0, base_y + base_t_px + skirt_d_px)
        painter.drawLine(base_x + base_l_px - 10.0, base_y + base_t_px, base_x + base_l_px - 10.0, base_y + base_t_px + skirt_d_px)

        # 2. Jack Screw Stanchion Pedestals (Left & Right)
        ped_w_px = 60.0 * scale
        ped_h_px = 100.0 * scale
        for px in [cx - cradle_l_px * 0.42, cx + cradle_l_px * 0.42]:
            painter.setPen(QPen(QColor(71, 85, 105), 2))
            painter.setBrush(QBrush(QColor(51, 65, 85)))
            painter.drawRect(QRectF(px - ped_w_px / 2.0, base_y - ped_h_px, ped_w_px, ped_h_px))

            # Threaded Jack Screw Shaft
            screw_w_px = (p.jack_screw_dia_mm / 2.0) * scale
            painter.setPen(QPen(QColor(245, 158, 11), 2))
            painter.setBrush(QBrush(QColor(217, 119, 6)))
            painter.drawRect(QRectF(px - screw_w_px / 2.0, base_y - ped_h_px - 45.0 * scale, screw_w_px, 45.0 * scale))

        # 3. Transverse Slide Carriage Bedplate & PTFE Pad
        bed_y = base_y - ped_h_px - 55.0 * scale
        painter.setPen(QPen(QColor(2, 132, 199), 2))
        painter.setBrush(QBrush(QColor(30, 58, 95)))
        painter.drawRect(QRectF(cx - cradle_l_px / 2.0, bed_y, cradle_l_px, 20.0 * scale))

        # Low-Friction PTFE Sheet
        painter.setPen(QPen(QColor(226, 232, 240), 1.5))
        painter.setBrush(QBrush(QColor(248, 250, 252)))
        painter.drawRect(QRectF(cx - cradle_l_px / 2.0 + 10.0, bed_y - 8.0 * scale, cradle_l_px - 20.0, 8.0 * scale))

        # 4. Polyurethane Lower Saddle Cushion Arch
        saddle_top_y = bed_y - 8.0 * scale
        painter.setPen(QPen(QColor(234, 179, 8), 2))
        painter.setBrush(QBrush(QColor(202, 138, 4)))
        saddle_w_px = (p.cradle_width_mm / 2.0) * scale
        saddle_poly = QPolygonF([
            QPointF(cx - saddle_w_px, saddle_top_y),
            QPointF(cx + saddle_w_px, saddle_top_y),
            QPointF(cx + saddle_w_px * 0.7, saddle_top_y - 45.0 * scale),
            QPointF(cx - saddle_w_px * 0.7, saddle_top_y - 45.0 * scale),
        ])
        painter.drawPolygon(saddle_poly)

        # 5. Pipeline Cross-Section
        pipe_cy = saddle_top_y - 45.0 * scale - pipe_r_px
        painter.setPen(QPen(QColor(13, 148, 136), 3))
        painter.setBrush(QBrush(QColor(15, 118, 110)))
        painter.drawEllipse(QPointF(cx, pipe_cy), pipe_r_px, pipe_r_px)
        # Inner pipe bore
        in_r_px = pipe_r_px - (p.pipe_wall_thk_mm * scale)
        painter.setPen(QPen(QColor(15, 23, 42), 1.5))
        painter.setBrush(QBrush(QColor(15, 23, 42)))
        painter.drawEllipse(QPointF(cx, pipe_cy), in_r_px, in_r_px)

        # 6. Upper Retaining Clamp Strap
        painter.setPen(QPen(QColor(249, 115, 22), 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(cx - pipe_r_px - 6.0, pipe_cy - pipe_r_px - 6.0, (pipe_r_px + 6.0) * 2.0, (pipe_r_px + 6.0) * 2.0), 0, 180 * 16)

        # 7. ROV Lead-In Guide Horns (Flared guide prongs on left & right)
        prong_h_px = p.guide_prong_height_mm * scale
        painter.setPen(QPen(QColor(251, 191, 36), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11)))
        for sign in [-1.0, 1.0]:
            px = cx + sign * (saddle_w_px + 15.0 * scale)
            prong_poly = QPolygonF([
                QPointF(px, saddle_top_y),
                QPointF(px + sign * 15.0 * scale, saddle_top_y),
                QPointF(px + sign * 40.0 * scale, saddle_top_y - prong_h_px),
                QPointF(px + sign * 25.0 * scale, saddle_top_y - prong_h_px),
            ])
            painter.drawPolygon(prong_poly)

        # 8. Sacrificial Zinc Anodes
        anode_w_px = 65.0 * scale
        anode_h_px = 25.0 * scale
        painter.setPen(QPen(QColor(148, 163, 184), 1.5))
        painter.setBrush(QBrush(QColor(203, 213, 225)))
        painter.drawRect(QRectF(base_x + 30.0 * scale, base_y - anode_h_px, anode_w_px, anode_h_px))
        painter.drawRect(QRectF(base_x + base_l_px - 30.0 * scale - anode_w_px, base_y - anode_h_px, anode_w_px, anode_h_px))

        # HUD Annotation Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(226, 232, 240))
        painter.drawText(15, 25, "Tekla Component 1041: Subsea Spool Cradle & Saddle Clamp")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 45, f"Pipeline: OD {p.pipe_od_mm:.1f} mm (t={p.pipe_wall_thk_mm:.1f} mm) | Saddle L: {p.cradle_length_mm:.0f} mm")
        painter.drawText(15, 62, f"Mudmat Base: {p.base_plate_length_mm:.0f} x {p.base_plate_width_mm:.0f} x {p.base_plate_thk_mm:.0f} mm")
        painter.drawText(15, 79, f"Thermal Stroke: +/-{p.thermal_expansion_stroke_mm:.0f} mm (PTFE mu=0.08) | Drag: {p.lateral_hydrodynamic_drag_kn:.0f} kN")
        painter.drawText(15, 96, f"PU Contact: {r.pu_contact_stress_mpa:.2f} MPa | Soil Press: {r.soil_bearing_pressure_kpa:.1f} kPa")

        # Status badge
        badge_color = QColor(22, 163, 74) if r.status == "PASS" else QColor(220, 38, 38)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 180, 15, 165, 30), 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(w - 180, 15, 165, 30), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")


class SubseaPipelineSpoolCradleDialog(QDialog):
    """
    Interactive CAD Dialog for Tekla Component 1041 (Subsea Pipeline Spool Cradle).
    """

    spool_cradle_applied = Signal(dict)

    def __init__(self, params: Optional[SubseaPipelineSpoolCradleParameters] = None, target_obj=None, parent=None):
        super().__init__(parent)
        self.params = params or SubseaPipelineSpoolCradleParameters()
        self.target_obj = target_obj
        self._updating = False

        self.setWindowTitle("Subsea Pipeline Spool Cradle (Tekla 1041) - API 17D / DNV-ST-F101")
        self.resize(960, 640)
        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Cradle & Pipe
        tab_cradle = QWidget()
        form_cradle = QFormLayout(tab_cradle)

        self.combo_type = QComboBox()
        for t in SpoolCradleType:
            self.combo_type.addItem(t.value.replace("_", " ").title(), t)
        self.combo_type.currentIndexChanged.connect(self._on_param_changed)
        form_cradle.addRow("Cradle Type:", self.combo_type)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(100.0, 900.0)
        self.spin_pipe_od.setSuffix(" mm")
        self.spin_pipe_od.valueChanged.connect(self._on_param_changed)
        form_cradle.addRow("Pipeline Outer Dia:", self.spin_pipe_od)

        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(8.0, 50.0)
        self.spin_pipe_thk.setSuffix(" mm")
        self.spin_pipe_thk.valueChanged.connect(self._on_param_changed)
        form_cradle.addRow("Pipeline Wall Thk:", self.spin_pipe_thk)

        self.spin_cradle_len = QDoubleSpinBox()
        self.spin_cradle_len.setRange(800.0, 3500.0)
        self.spin_cradle_len.setSuffix(" mm")
        self.spin_cradle_len.valueChanged.connect(self._on_param_changed)
        form_cradle.addRow("Saddle Length:", self.spin_cradle_len)

        self.spin_cradle_wid = QDoubleSpinBox()
        self.spin_cradle_wid.setRange(400.0, 1500.0)
        self.spin_cradle_wid.setSuffix(" mm")
        self.spin_cradle_wid.valueChanged.connect(self._on_param_changed)
        form_cradle.addRow("Saddle Width:", self.spin_cradle_wid)

        self.spin_pu_thk = QDoubleSpinBox()
        self.spin_pu_thk.setRange(10.0, 60.0)
        self.spin_pu_thk.setSuffix(" mm")
        self.spin_pu_thk.valueChanged.connect(self._on_param_changed)
        form_cradle.addRow("PU Cushion Liner Thk:", self.spin_pu_thk)

        self.spin_guide_h = QDoubleSpinBox()
        self.spin_guide_h.setRange(200.0, 900.0)
        self.spin_guide_h.setSuffix(" mm")
        self.spin_guide_h.valueChanged.connect(self._on_param_changed)
        form_cradle.addRow("ROV Guide Prong Height:", self.spin_guide_h)

        self.tabs.addTab(tab_cradle, "Cradle & Pipe")

        # Tab 2: Jacking & Loads
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_base_len = QDoubleSpinBox()
        self.spin_base_len.setRange(1000.0, 4000.0)
        self.spin_base_len.setSuffix(" mm")
        self.spin_base_len.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Mudmat Base Length:", self.spin_base_len)

        self.spin_base_wid = QDoubleSpinBox()
        self.spin_base_wid.setRange(800.0, 3000.0)
        self.spin_base_wid.setSuffix(" mm")
        self.spin_base_wid.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Mudmat Base Width:", self.spin_base_wid)

        self.spin_screw_dia = QDoubleSpinBox()
        self.spin_screw_dia.setRange(50.0, 180.0)
        self.spin_screw_dia.setSuffix(" mm")
        self.spin_screw_dia.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Jack Screw Dia:", self.spin_screw_dia)

        self.spin_pipe_weight = QDoubleSpinBox()
        self.spin_pipe_weight.setRange(20.0, 500.0)
        self.spin_pipe_weight.setSuffix(" kN")
        self.spin_pipe_weight.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Submerged Deadweight:", self.spin_pipe_weight)

        self.spin_stroke = QDoubleSpinBox()
        self.spin_stroke.setRange(20.0, 300.0)
        self.spin_stroke.setSuffix(" mm")
        self.spin_stroke.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Thermal Axial Stroke:", self.spin_stroke)

        self.spin_drag = QDoubleSpinBox()
        self.spin_drag.setRange(10.0, 200.0)
        self.spin_drag.setSuffix(" kN")
        self.spin_drag.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Hydrodynamic Drag:", self.spin_drag)

        self.spin_lift = QDoubleSpinBox()
        self.spin_lift.setRange(5.0, 150.0)
        self.spin_lift.setSuffix(" kN")
        self.spin_lift.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Wave Uplift Force:", self.spin_lift)

        self.tabs.addTab(tab_loads, "Jacking & Loads")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+S)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = SubseaPipelineSpoolCradlePreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_type.findData(p.cradle_type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self.spin_pipe_od.setValue(p.pipe_od_mm)
        self.spin_pipe_thk.setValue(p.pipe_wall_thk_mm)
        self.spin_cradle_len.setValue(p.cradle_length_mm)
        self.spin_cradle_wid.setValue(p.cradle_width_mm)
        self.spin_pu_thk.setValue(p.polyurethane_liner_thk_mm)
        self.spin_guide_h.setValue(p.guide_prong_height_mm)
        self.spin_base_len.setValue(p.base_plate_length_mm)
        self.spin_base_wid.setValue(p.base_plate_width_mm)
        self.spin_screw_dia.setValue(p.jack_screw_dia_mm)
        self.spin_pipe_weight.setValue(p.pipe_submerged_weight_kn)
        self.spin_stroke.setValue(p.thermal_expansion_stroke_mm)
        self.spin_drag.setValue(p.lateral_hydrodynamic_drag_kn)
        self.spin_lift.setValue(p.vertical_lift_force_kn)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.cradle_type = self.combo_type.currentData()
        p.pipe_od_mm = self.spin_pipe_od.value()
        p.pipe_wall_thk_mm = self.spin_pipe_thk.value()
        p.cradle_length_mm = self.spin_cradle_len.value()
        p.cradle_width_mm = self.spin_cradle_wid.value()
        p.polyurethane_liner_thk_mm = self.spin_pu_thk.value()
        p.guide_prong_height_mm = self.spin_guide_h.value()
        p.base_plate_length_mm = self.spin_base_len.value()
        p.base_plate_width_mm = self.spin_base_wid.value()
        p.jack_screw_dia_mm = self.spin_screw_dia.value()
        p.pipe_submerged_weight_kn = self.spin_pipe_weight.value()
        p.thermal_expansion_stroke_mm = self.spin_stroke.value()
        p.lateral_hydrodynamic_drag_kn = self.spin_drag.value()
        p.vertical_lift_force_kn = self.spin_lift.value()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaPipelineSpoolCradleEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.spool_cradle_applied.emit({
            "component_type": "SUBSEA_PIPELINE_SPOOL_CRADLE_1041",
            "macro_number": 1041,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
