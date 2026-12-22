"""
gui/dialogs/subsea_vertebrae_bend_restrictor_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Flexible Jumper
Vertebrae Bend Restrictor (VBR) Spine & Interface Collar Clamp (Tekla Component 1038).
Shortcut: Ctrl+Alt+Shift+W.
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

from core.subsea_vertebrae_bend_restrictor_engine import (
    SubseaVertebraeBendRestrictorParameters, SubseaVertebraeBendRestrictorReport,
    SubseaVertebraeBendRestrictorEngine, VertebraeMaterialGrade
)


class SubseaVertebraeBendRestrictorPreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the rigid interface clamp collar,
    articulated interlocking vertebrae units locked along their minimum bend radius,
    flexible jumper core, and cathodic zinc bracelet anodes.
    """

    def __init__(self, params: SubseaVertebraeBendRestrictorParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaVertebraeBendRestrictorEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaVertebraeBendRestrictorParameters, report: SubseaVertebraeBendRestrictorReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.25
        cy = h * 0.75

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w, h) / 3200.0

        # Draw Interface End Collar Clamp (Stationary Anchor at Bottom Left)
        c_len = p.collar_clamp_length_mm * scale
        c_h = p.collar_clamp_od_mm * scale
        collar_rect = QRectF(cx - c_len / 2.0, cy - c_h / 2.0, c_len, c_h)
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.drawRoundedRect(collar_rect, 4, 4)

        # Clamping bolts
        painter.setPen(QPen(QColor("#94a3b8"), 3))
        for i in range(4):
            bx = cx - c_len / 2.0 + (i + 0.5) * (c_len / 4.0)
            painter.drawLine(bx, cy - c_h / 2.0 - 6, bx, cy + c_h / 2.0 + 6)

        # Draw Articulated Chain of Interlocking Vertebrae Units along curved arc
        v_pitch = p.vertebra_pitch_mm * scale
        v_dia = p.vertebra_outer_dia_mm * scale
        lock_rad = math.radians(p.lock_up_angle_deg)

        cur_x = cx + c_len / 2.0
        cur_y = cy
        cur_angle = 0.0

        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        for i in range(p.vertebra_count):
            cur_angle += lock_rad
            dx = v_pitch * math.cos(cur_angle)
            dy = -v_pitch * math.sin(cur_angle)

            next_x = cur_x + dx
            next_y = cur_y + dy

            # Vertebra unit block
            color = QColor("#0284c7") if i % 2 == 0 else QColor("#0369a1")
            painter.setBrush(QBrush(color))

            # Conical trapezoid segment
            perp_x = -(v_dia / 2.0) * math.sin(cur_angle)
            perp_y = -(v_dia / 2.0) * math.cos(cur_angle)

            poly = QPolygonF([
                QPointF(cur_x + perp_x * 0.8, cur_y + perp_y * 0.8),
                QPointF(next_x + perp_x, next_y + perp_y),
                QPointF(next_x - perp_x, next_y - perp_y),
                QPointF(cur_x - perp_x * 0.8, cur_y - perp_y * 0.8)
            ])
            painter.drawPolygon(poly)

            # Ball-socket contact ring
            painter.setBrush(QBrush(QColor("#38bdf8")))
            painter.drawEllipse(QPointF(next_x, next_y), v_dia * 0.22, v_dia * 0.22)

            cur_x = next_x
            cur_y = next_y

        # Sacrificial Zinc Anodes
        painter.setBrush(QBrush(QColor("#e2e8f0")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.5))
        painter.drawRect(QRectF(cur_x - 15, cur_y - 25, 30, 16))
        painter.drawRect(QRectF(cur_x - 15, cur_y + 10, 30, 16))

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Subsea Vertebrae Bend Restrictor (Tekla 1038)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"Pipe OD: {p.flexible_pipe_od_mm:.1f} mm | Vertebrae: {p.vertebra_count} Units | Lock Angle: {p.lock_up_angle_deg:.2f}\u00b0")
        painter.drawText(20, 64, f"Locked Radius: {r.locked_bend_radius_m:.2f} m | Design MBR: {r.mbr_design_limit_m:.2f} m (Margin: {r.mbr_margin_ratio:.2f}x)")
        painter.drawText(20, 80, f"Bending Stress: {r.vertebra_bending_stress_mpa:.1f} MPa (Util: {r.vertebra_bending_utilization:.3f})")
        painter.drawText(20, 96, f"Ball-Socket Contact: {r.ball_socket_contact_stress_mpa:.1f} MPa | Friction Grip: {r.collar_friction_grip_kn:.1f} kN")

        # Status badge
        is_pass = r.status == "PASS"
        badge_bg = QColor("#10b981") if is_pass else QColor("#ef4444")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 180, 16, 160, 28), 6, 6)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 180, 16, 160, 28), Qt.AlignmentFlag.AlignCenter,
                         f"{r.status}: UTIL {r.overall_utilization:.3f}")


class SubseaVertebraeBendRestrictorDialog(QDialog):
    """
    Tekla Structures 2022 Parity interactive dialog for Subsea Flexible Jumper
    Vertebrae Bend Restrictor Spine & Interface Collar (Component 1038 / Ctrl+Alt+Shift+W).
    """

    vertebrae_applied = Signal(dict)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj or {}
        self.params = SubseaVertebraeBendRestrictorParameters()
        self._updating = False

        self.setWindowTitle("Subsea Vertebrae Bend Restrictor (Tekla 1038) - API 17L1 / ISO 13628-11")
        self.resize(1020, 660)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Vertebrae & Spine
        tab_spine = QWidget()
        form_spine = QFormLayout(tab_spine)

        self.combo_mat = QComboBox()
        for g in VertebraeMaterialGrade:
            self.combo_mat.addItem(g.value, g)
        self.combo_mat.currentIndexChanged.connect(self._on_param_changed)
        form_spine.addRow("Material Grade:", self.combo_mat)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(100.0, 600.0)
        self.spin_pipe_od.setSuffix(" mm")
        self.spin_pipe_od.valueChanged.connect(self._on_param_changed)
        form_spine.addRow("Flexible Pipe OD:", self.spin_pipe_od)

        self.spin_bore_dia = QDoubleSpinBox()
        self.spin_bore_dia.setRange(120.0, 700.0)
        self.spin_bore_dia.setSuffix(" mm")
        self.spin_bore_dia.valueChanged.connect(self._on_param_changed)
        form_spine.addRow("Internal Bore Dia:", self.spin_bore_dia)

        self.spin_vertebra_od = QDoubleSpinBox()
        self.spin_vertebra_od.setRange(300.0, 1000.0)
        self.spin_vertebra_od.setSuffix(" mm")
        self.spin_vertebra_od.valueChanged.connect(self._on_param_changed)
        form_spine.addRow("Vertebra Outer Dia:", self.spin_vertebra_od)

        self.spin_pitch = QDoubleSpinBox()
        self.spin_pitch.setRange(100.0, 500.0)
        self.spin_pitch.setSuffix(" mm")
        self.spin_pitch.valueChanged.connect(self._on_param_changed)
        form_spine.addRow("Vertebra Unit Pitch:", self.spin_pitch)

        self.spin_vertebra_count = QSpinBox()
        self.spin_vertebra_count.setRange(4, 30)
        self.spin_vertebra_count.valueChanged.connect(self._on_param_changed)
        form_spine.addRow("Vertebra Unit Count:", self.spin_vertebra_count)

        self.spin_lock_angle = QDoubleSpinBox()
        self.spin_lock_angle.setRange(1.0, 8.0)
        self.spin_lock_angle.setSingleStep(0.1)
        self.spin_lock_angle.setSuffix(" \u00b0")
        self.spin_lock_angle.valueChanged.connect(self._on_param_changed)
        form_spine.addRow("Lock-Up Angle:", self.spin_lock_angle)

        self.spin_mbr = QDoubleSpinBox()
        self.spin_mbr.setRange(1.5, 12.0)
        self.spin_mbr.setSingleStep(0.25)
        self.spin_mbr.setSuffix(" m")
        self.spin_mbr.valueChanged.connect(self._on_param_changed)
        form_spine.addRow("Required Design MBR:", self.spin_mbr)

        self.tabs.addTab(tab_spine, "Vertebrae & Spine")

        # Tab 2: Collar & Loads
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_moment = QDoubleSpinBox()
        self.spin_moment.setRange(20.0, 800.0)
        self.spin_moment.setSuffix(" kN.m")
        self.spin_moment.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Applied Bending Moment:", self.spin_moment)

        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(10.0, 600.0)
        self.spin_tension.setSuffix(" kN")
        self.spin_tension.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Axial Tension Load:", self.spin_tension)

        self.spin_collar_len = QDoubleSpinBox()
        self.spin_collar_len.setRange(250.0, 1000.0)
        self.spin_collar_len.setSuffix(" mm")
        self.spin_collar_len.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Collar Clamp Length:", self.spin_collar_len)

        self.spin_collar_od = QDoubleSpinBox()
        self.spin_collar_od.setRange(350.0, 1100.0)
        self.spin_collar_od.setSuffix(" mm")
        self.spin_collar_od.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Collar Clamp OD:", self.spin_collar_od)

        self.spin_collar_bolts = QSpinBox()
        self.spin_collar_bolts.setRange(4, 24)
        self.spin_collar_bolts.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Collar Clamping Studs:", self.spin_collar_bolts)

        self.spin_anodes = QSpinBox()
        self.spin_anodes.setRange(2, 12)
        self.spin_anodes.valueChanged.connect(self._on_param_changed)
        form_loads.addRow("Sacrificial Anodes:", self.spin_anodes)

        self.tabs.addTab(tab_loads, "Collar & Loads")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+W)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = SubseaVertebraeBendRestrictorPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_mat.findData(p.material_grade)
        if idx >= 0:
            self.combo_mat.setCurrentIndex(idx)
        self.spin_pipe_od.setValue(p.flexible_pipe_od_mm)
        self.spin_bore_dia.setValue(p.internal_bore_dia_mm)
        self.spin_vertebra_od.setValue(p.vertebra_outer_dia_mm)
        self.spin_pitch.setValue(p.vertebra_pitch_mm)
        self.spin_vertebra_count.setValue(p.vertebra_count)
        self.spin_lock_angle.setValue(p.lock_up_angle_deg)
        self.spin_mbr.setValue(p.min_bend_radius_design_m)
        self.spin_moment.setValue(p.design_bending_moment_knm)
        self.spin_tension.setValue(p.axial_tension_load_kn)
        self.spin_collar_len.setValue(p.collar_clamp_length_mm)
        self.spin_collar_od.setValue(p.collar_clamp_od_mm)
        self.spin_collar_bolts.setValue(p.collar_bolt_count)
        self.spin_anodes.setValue(p.anode_count)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.material_grade = self.combo_mat.currentData()
        p.flexible_pipe_od_mm = self.spin_pipe_od.value()
        p.internal_bore_dia_mm = self.spin_bore_dia.value()
        p.vertebra_outer_dia_mm = self.spin_vertebra_od.value()
        p.vertebra_pitch_mm = self.spin_pitch.value()
        p.vertebra_count = self.spin_vertebra_count.value()
        p.lock_up_angle_deg = self.spin_lock_angle.value()
        p.min_bend_radius_design_m = self.spin_mbr.value()
        p.design_bending_moment_knm = self.spin_moment.value()
        p.axial_tension_load_kn = self.spin_tension.value()
        p.collar_clamp_length_mm = self.spin_collar_len.value()
        p.collar_clamp_od_mm = self.spin_collar_od.value()
        p.collar_bolt_count = self.spin_collar_bolts.value()
        p.anode_count = self.spin_anodes.value()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaVertebraeBendRestrictorEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        is_pass = report.status == "PASS"
        color = "#10b981" if is_pass else "#ef4444"
        self.lbl_status.setText(
            f"Status: {report.status} | Util: {report.overall_utilization:.3f} | Governing: {report.governing_mode}"
        )
        self.lbl_status.setStyleSheet(
            f"padding: 6px; font-weight: bold; border-radius: 4px; background-color: {color}; color: white;"
        )

    def _on_apply(self):
        data = {
            "component": "SubseaVertebraeBendRestrictor",
            "macro": "1038",
            "params": self.params,
            "report": SubseaVertebraeBendRestrictorEngine(self.params).calculate()
        }
        self.vertebrae_applied.emit(data)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            self.accept()
