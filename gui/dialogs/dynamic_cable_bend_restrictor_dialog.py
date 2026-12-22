"""
gui/dialogs/dynamic_cable_bend_restrictor_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Dynamic Subsea Power Cable Touchdown Protection & Bending Restrictor Arch
(Tekla Component 1068).
Shortcut: Ctrl+Shift+8.
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.dynamic_cable_bend_restrictor_engine import (
    DynamicCableBendRestrictorParameters, DynamicCableBendRestrictorReport,
    DynamicCableBendRestrictorEngine, RestrictorVertebraeMaterial
)


class DynamicCableBendRestrictorPreviewWidget(QFrame):
    """Live 2D CAD elevation & cross-section preview canvas for Cable Bend Restrictor 1068."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = DynamicCableBendRestrictorParameters()
        self.engine = DynamicCableBendRestrictorEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: DynamicCableBendRestrictorParameters, report: DynamicCableBendRestrictorReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#081120"))

        seabed_y = int(h * 0.78)
        painter.fillRect(0, seabed_y, w, h - seabed_y, QColor("#1e293b"))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, seabed_y, w, seabed_y)
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, seabed_y + 16, "Seabed Soft Marine Silt/Clay Mudline")

        cx = w * 0.50
        scale = min(w / 11000.0, h / 4500.0)

        arch_span_px = max(160.0, min(260.0, self.params.arch_span_length_mm * scale))
        apex_h_px = max(50.0, min(95.0, self.params.arch_apex_height_mm * scale))
        apex_y = seabed_y - apex_h_px

        # 1. Seabed Mudmat Foundation Base & Skirts
        skirt_d_px = max(10.0, min(22.0, self.params.skirt_depth_mm * scale * 1.5))
        painter.setPen(QPen(QColor("#334155"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawRect(QRectF(cx - arch_span_px * 0.5, seabed_y, arch_span_px, skirt_d_px))

        # Base mudmat plate
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(cx - arch_span_px * 0.5, seabed_y - 6.0, arch_span_px, 6.0))

        # 2. Tubular Touchdown A-Frame Arch Legs
        painter.setPen(QPen(QColor("#eab308"), 3))
        # Left Leg
        painter.drawLine(int(cx - arch_span_px * 0.42), int(seabed_y - 6.0), int(cx), int(apex_y))
        # Right Leg
        painter.drawLine(int(cx + arch_span_px * 0.42), int(seabed_y - 6.0), int(cx), int(apex_y))

        # Cross bracing strut
        strut_y = seabed_y - apex_h_px * 0.45
        painter.setPen(QPen(QColor("#fbbf24"), 2))
        painter.drawLine(int(cx - arch_span_px * 0.22), int(strut_y), int(cx + arch_span_px * 0.22), int(strut_y))

        # 3. Touchdown Cable Support Saddle Bed
        saddle_w_px = 50.0
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.drawRoundedRect(QRectF(cx - saddle_w_px * 0.5, apex_y - 12.0, saddle_w_px, 14.0), 3, 3)

        # Keeper clamp & stud bolts
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRect(QRectF(cx - saddle_w_px * 0.5, apex_y - 20.0, saddle_w_px, 6.0))
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawPoint(int(cx - 15), int(apex_y - 22))
        painter.drawPoint(int(cx + 15), int(apex_y - 22))

        # 4. Flared Entrance Bellmouth Trumpet
        bm_w_px = 25.0
        painter.setPen(QPen(QColor("#fbbf24"), 2))
        painter.setBrush(QBrush(QColor("#eab308")))
        bm_x = cx - arch_span_px * 0.48
        bm_y = seabed_y - 25.0
        bm_path = QPainterPath()
        bm_path.moveTo(bm_x, bm_y - 16)
        bm_path.lineTo(bm_x + bm_w_px, bm_y - 7)
        bm_path.lineTo(bm_x + bm_w_px, bm_y + 7)
        bm_path.lineTo(bm_x, bm_y + 16)
        bm_path.closeSubpath()
        painter.drawPath(bm_path)

        # 5. Articulated Bend Restrictor Vertebrae Collars along dynamic path
        num_v = 16
        vertebrae_r_px = 7.0
        v_points = []
        for i in range(num_v):
            frac = i / (num_v - 1)
            vx = (bm_x + bm_w_px) + frac * (arch_span_px * 0.85)
            # Arching catenary over saddle
            vy = (apex_y - 14.0) + 26.0 * ((frac - 0.5) ** 2) * 4.0
            v_points.append((vx, vy))

        # Cable Core centerline
        painter.setPen(QPen(QColor("#0f172a"), 4))
        for i in range(len(v_points) - 1):
            painter.drawLine(int(v_points[i][0]), int(v_points[i][1]), int(v_points[i+1][0]), int(v_points[i+1][1]))

        # Vertebrae nodules
        painter.setPen(QPen(QColor("#ea580c"), 1))
        painter.setBrush(QBrush(QColor("#f97316")))
        for vx, vy in v_points:
            painter.drawRoundedRect(QRectF(vx - 5, vy - vertebrae_r_px, 10, vertebrae_r_px * 2.0), 2, 2)

        # 6. Sacrificial Anodes
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.drawRect(QRectF(cx - arch_span_px * 0.45, seabed_y - 18.0, 16.0, 8.0))
        painter.drawRect(QRectF(cx + arch_span_px * 0.45 - 16.0, seabed_y - 18.0, 16.0, 8.0))

        # Annotations & Status
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#fbbf24"))
        painter.drawText(15, 22, f"Locking MBR: {self.report.locking_bend_radius_m:.2f} m (Min Allow: {self.report.mbr_limit_m:.1f} m, Util: {self.report.mbr_utilization:.2f})")
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 38, f"Locking Moment Cap: {self.report.locking_moment_capacity_knm:.0f} kNm (Util: {self.report.bending_moment_utilization:.2f}) | Contact Stress Util: {self.report.vertebrae_stress_utilization:.2f}")
        painter.drawText(15, 54, f"Clamp Grip: {self.report.touchdown_clamp_grip_kn:.0f} kN (Util: {self.report.clamp_slip_utilization:.2f}) | Arch Sliding Cap: {self.report.arch_sliding_capacity_kn:.0f} kN (Util: {self.report.arch_sliding_utilization:.2f})")

        # Adequacy Badge
        badge_rect = QRectF(w - 130, 12, 115, 24)
        badge_bg = QColor("#10b981") if self.report.is_adequate else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_bg))
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        badge_txt = "ADEQUATE" if self.report.is_adequate else "CHECK NEEDED"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"Status: {badge_txt}")


class DynamicCableBendRestrictorDialog(QDialog):
    """
    Dynamic Subsea Power Cable Touchdown Protection & Bending Restrictor Arch Dialog (Component 1068).
    Shortcut: Ctrl+Shift+8.
    """
    restrictor_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[DynamicCableBendRestrictorParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Dynamic Cable Bend Restrictor Frame (1068)")
        self.resize(800, 530)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #1e293b; }
            QTabBar::tab { background: #0f172a; color: #94a3b8; padding: 6px 14px; border: 1px solid #334155; }
            QTabBar::tab:selected { background: #1e293b; color: #38bdf8; font-weight: bold; }
            QLabel { color: #f8fafc; font-size: 11px; }
            QDoubleSpinBox, QComboBox { background-color: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 4px; padding: 3px; }
            QPushButton { background-color: #0284c7; color: white; border-radius: 4px; padding: 6px 14px; font-weight: bold; }
            QPushButton:hover { background-color: #0369a1; }
        """)

        self.params = params or DynamicCableBendRestrictorParameters()
        self.engine = DynamicCableBendRestrictorEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        header = QLabel("Dynamic Subsea Power Cable Touchdown Protection & Bending Restrictor Arch (Component 1068)\n"
                        "Compliant with API RP 17B, ISO 13628-16, DNV-ST-0359, & DNV-RP-B401 [Ctrl+Shift+8]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_vertebrae_tab()
        self._create_arch_tab()
        self._create_saddle_tab()
        self._create_loads_cp_tab()
        content_layout.addWidget(self.tabs, stretch=1)

        self.preview_widget = DynamicCableBendRestrictorPreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=1)
        main_layout.addLayout(content_layout)

        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_apply = QPushButton("Apply (Ctrl+Shift+8)")
        btn_apply.clicked.connect(self._apply)
        btn_layout.addWidget(btn_apply)

        btn_create = QPushButton("Create 3D Elements")
        btn_create.clicked.connect(self._create_3d)
        btn_layout.addWidget(btn_create)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(btn_close)

        main_layout.addLayout(btn_layout)

    def _create_vertebrae_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Vertebrae Material:"), 0, 0)
        self.combo_mat = QComboBox()
        for m in RestrictorVertebraeMaterial:
            self.combo_mat.addItem(m.value)
        self.combo_mat.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_mat, 0, 1)

        grid.addWidget(QLabel("Cable Outer Dia (mm):"), 1, 0)
        self.spin_cable_od = QDoubleSpinBox()
        self.spin_cable_od.setRange(80.0, 400.0)
        self.spin_cable_od.setValue(self.params.cable_outer_dia_mm)
        self.spin_cable_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_cable_od, 1, 1)

        grid.addWidget(QLabel("Cable Allowable MBR (m):"), 2, 0)
        self.spin_cable_mbr = QDoubleSpinBox()
        self.spin_cable_mbr.setRange(1.5, 10.0)
        self.spin_cable_mbr.setValue(self.params.cable_min_bend_radius_m)
        self.spin_cable_mbr.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_cable_mbr, 2, 1)

        grid.addWidget(QLabel("Restrictor String Length (m):"), 3, 0)
        self.spin_rest_len = QDoubleSpinBox()
        self.spin_rest_len.setRange(3.0, 25.0)
        self.spin_rest_len.setValue(self.params.restrictor_length_m)
        self.spin_rest_len.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_rest_len, 3, 1)

        grid.addWidget(QLabel("Vertebrae Pitch (mm):"), 4, 0)
        self.spin_pitch = QDoubleSpinBox()
        self.spin_pitch.setRange(120.0, 500.0)
        self.spin_pitch.setValue(self.params.vertebrae_pitch_length_mm)
        self.spin_pitch.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pitch, 4, 1)

        grid.addWidget(QLabel("Lock Angle Stop (deg):"), 5, 0)
        self.spin_lock_ang = QDoubleSpinBox()
        self.spin_lock_ang.setRange(1.5, 10.0)
        self.spin_lock_ang.setSingleStep(0.5)
        self.spin_lock_ang.setValue(self.params.lock_angle_deg)
        self.spin_lock_ang.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_lock_ang, 5, 1)

        grid.setRowStretch(6, 1)
        self.tabs.addTab(tab, "Vertebrae String")

    def _create_arch_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Arch Span Length (mm):"), 0, 0)
        self.spin_arch_l = QDoubleSpinBox()
        self.spin_arch_l.setRange(4000.0, 15000.0)
        self.spin_arch_l.setValue(self.params.arch_span_length_mm)
        self.spin_arch_l.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_arch_l, 0, 1)

        grid.addWidget(QLabel("Arch Width (mm):"), 1, 0)
        self.spin_arch_w = QDoubleSpinBox()
        self.spin_arch_w.setRange(3000.0, 10000.0)
        self.spin_arch_w.setValue(self.params.arch_width_mm)
        self.spin_arch_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_arch_w, 1, 1)

        grid.addWidget(QLabel("Arch Apex Height (mm):"), 2, 0)
        self.spin_apex_h = QDoubleSpinBox()
        self.spin_apex_h.setRange(1000.0, 4000.0)
        self.spin_apex_h.setValue(self.params.arch_apex_height_mm)
        self.spin_apex_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_apex_h, 2, 1)

        grid.addWidget(QLabel("Submerged Arch Wt (kN):"), 3, 0)
        self.spin_arch_wt = QDoubleSpinBox()
        self.spin_arch_wt.setRange(80.0, 800.0)
        self.spin_arch_wt.setValue(self.params.submerged_arch_weight_kn)
        self.spin_arch_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_arch_wt, 3, 1)

        grid.addWidget(QLabel("Penetration Skirt (mm):"), 4, 0)
        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(150.0, 1200.0)
        self.spin_skirt_d.setValue(self.params.skirt_depth_mm)
        self.spin_skirt_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_skirt_d, 4, 1)

        grid.setRowStretch(5, 1)
        self.tabs.addTab(tab, "Touchdown Arch Frame")

    def _create_saddle_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Bellmouth Funnel Dia (mm):"), 0, 0)
        self.spin_bm_dia = QDoubleSpinBox()
        self.spin_bm_dia.setRange(350.0, 1200.0)
        self.spin_bm_dia.setValue(self.params.bellmouth_flair_dia_mm)
        self.spin_bm_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_bm_dia, 0, 1)

        grid.addWidget(QLabel("Clamp Length (mm):"), 1, 0)
        self.spin_clamp_l = QDoubleSpinBox()
        self.spin_clamp_l.setRange(600.0, 2500.0)
        self.spin_clamp_l.setValue(self.params.clamp_length_mm)
        self.spin_clamp_l.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_clamp_l, 1, 1)

        grid.addWidget(QLabel("Clamp Bolt Count:"), 2, 0)
        self.spin_bolt_cnt = QDoubleSpinBox()
        self.spin_bolt_cnt.setRange(4.0, 20.0)
        self.spin_bolt_cnt.setSingleStep(2.0)
        self.spin_bolt_cnt.setValue(float(self.params.clamp_bolt_count))
        self.spin_bolt_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_bolt_cnt, 2, 1)

        grid.addWidget(QLabel("Clamp Bolt Dia (mm):"), 3, 0)
        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(24.0, 64.0)
        self.spin_bolt_dia.setValue(self.params.clamp_bolt_dia_mm)
        self.spin_bolt_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_bolt_dia, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Saddle Clamp & Entry")

    def _create_loads_cp_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Dynamic Tension (kN):"), 0, 0)
        self.spin_dyn_t = QDoubleSpinBox()
        self.spin_dyn_t.setRange(100.0, 1500.0)
        self.spin_dyn_t.setValue(self.params.dynamic_cable_tension_kn)
        self.spin_dyn_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_dyn_t, 0, 1)

        grid.addWidget(QLabel("Peak Bending Moment (kNm):"), 1, 0)
        self.spin_m_peak = QDoubleSpinBox()
        self.spin_m_peak.setRange(15.0, 200.0)
        self.spin_m_peak.setValue(self.params.extreme_bending_moment_knm)
        self.spin_m_peak.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_m_peak, 1, 1)

        grid.addWidget(QLabel("Sacrificial Anode Count:"), 2, 0)
        self.spin_anode_cnt = QDoubleSpinBox()
        self.spin_anode_cnt.setRange(2.0, 20.0)
        self.spin_anode_cnt.setValue(float(self.params.anode_count))
        self.spin_anode_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_anode_cnt, 2, 1)

        grid.addWidget(QLabel("Anode Unit Wt (kg):"), 3, 0)
        self.spin_anode_wt = QDoubleSpinBox()
        self.spin_anode_wt.setRange(30.0, 250.0)
        self.spin_anode_wt.setValue(self.params.anode_weight_kg)
        self.spin_anode_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_anode_wt, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Loads & Cathodic")

    def _update_params(self):
        self.params.material_type = RestrictorVertebraeMaterial(self.combo_mat.currentText())
        self.params.cable_outer_dia_mm = self.spin_cable_od.value()
        self.params.cable_min_bend_radius_m = self.spin_cable_mbr.value()
        self.params.restrictor_length_m = self.spin_rest_len.value()
        self.params.vertebrae_pitch_length_mm = self.spin_pitch.value()
        self.params.lock_angle_deg = self.spin_lock_ang.value()

        self.params.arch_span_length_mm = self.spin_arch_l.value()
        self.params.arch_width_mm = self.spin_arch_w.value()
        self.params.arch_apex_height_mm = self.spin_apex_h.value()
        self.params.submerged_arch_weight_kn = self.spin_arch_wt.value()
        self.params.skirt_depth_mm = self.spin_skirt_d.value()

        self.params.bellmouth_flair_dia_mm = self.spin_bm_dia.value()
        self.params.clamp_length_mm = self.spin_clamp_l.value()
        self.params.clamp_bolt_count = int(self.spin_bolt_cnt.value())
        self.params.clamp_bolt_dia_mm = self.spin_bolt_dia.value()

        self.params.dynamic_cable_tension_kn = self.spin_dyn_t.value()
        self.params.extreme_bending_moment_knm = self.spin_m_peak.value()
        self.params.anode_count = int(self.spin_anode_cnt.value())
        self.params.anode_weight_kg = self.spin_anode_wt.value()

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Locking MBR: {self.report.locking_bend_radius_m:.2f} m / Req: {self.report.mbr_limit_m:.1f} m (Util: {self.report.mbr_utilization:.2f}) | Locking Moment Cap: {self.report.locking_moment_capacity_knm:.0f} kNm (Util: {self.report.bending_moment_utilization:.2f})<br>"
            f"* Touchdown Clamp Grip: {self.report.touchdown_clamp_grip_kn:.0f} kN (Util: {self.report.clamp_slip_utilization:.2f}) | Contact Stress: {self.report.vertebrae_contact_stress_mpa:.1f} MPa (Util: {self.report.vertebrae_stress_utilization:.2f})<br>"
            f"* Arch Sliding Cap: {self.report.arch_sliding_capacity_kn:.0f} kN (Util: {self.report.arch_sliding_utilization:.2f}) | Overturn Ratio: {self.report.arch_overturning_ratio:.2f} | CP Util: {self.report.cathodic_protection_utilization:.2f}"
        )

    def _apply(self):
        self._update_calculation()
        self.restrictor_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
