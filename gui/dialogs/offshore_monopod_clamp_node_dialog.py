"""
gui/dialogs/offshore_monopod_clamp_node_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Offshore Monopod Clamp Node & Friction Grip Ring Sleeve
(Tekla Macro S64).
Shortcut: Ctrl+Shift+6.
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

from core.offshore_monopod_clamp_node_engine import (
    OffshoreMonopodClampNodeParameters, OffshoreMonopodClampNodeReport,
    OffshoreMonopodClampNodeEngine, MonopodBracePattern
)


class OffshoreMonopodClampNodePreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Offshore Monopod Clamp S64."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = OffshoreMonopodClampNodeParameters()
        self.engine = OffshoreMonopodClampNodeEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: OffshoreMonopodClampNodeParameters, report: OffshoreMonopodClampNodeReport):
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

        cx = w * 0.40
        cy = h * 0.52
        scale = min(w / 7000.0, h / 5500.0)

        caisson_r_px = max(40.0, min(80.0, (self.params.caisson_od_mm * 0.5) * scale))
        clamp_h_px = max(110.0, min(180.0, self.params.clamp_height_mm * scale))
        clamp_t_px = max(6.0, min(14.0, self.params.clamp_shell_thk_mm * scale * 2.0))

        top_y = cy - clamp_h_px * 0.5
        bot_y = cy + clamp_h_px * 0.5

        # 1. Main Monopod Caisson Column (Background body)
        painter.setPen(QPen(QColor("#475569"), 1))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(cx - caisson_r_px, 15, caisson_r_px * 2.0, h - 30))

        # Centerline of Caisson
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx), 10, int(cx), int(h - 10))

        # 2. Friction Grip Neoprene/Epoxy Grout Liner
        painter.setPen(QPen(QColor("#0ea5e9"), 1))
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.drawRect(QRectF(cx - caisson_r_px - 3.0, top_y, 3.0, clamp_h_px))
        painter.drawRect(QRectF(cx + caisson_r_px, top_y, 3.0, clamp_h_px))

        # 3. Outer Heavy Clamp Steel Sleeve Halves
        painter.setPen(QPen(QColor("#ea580c"), 2))
        painter.setBrush(QBrush(QColor("#c2410c")))
        painter.drawRect(QRectF(cx - caisson_r_px - 3.0 - clamp_t_px, top_y, clamp_t_px, clamp_h_px))
        painter.drawRect(QRectF(cx + caisson_r_px + 3.0, top_y, clamp_t_px, clamp_h_px))

        # 4. Longitudinal Bolted Clamping Flanges
        flange_w_px = 24.0
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor("#ea580c")))
        left_flange_x = cx - caisson_r_px - 3.0 - clamp_t_px - flange_w_px
        painter.drawRect(QRectF(left_flange_x, top_y + 10, flange_w_px, clamp_h_px - 20))

        # Stud bolts on flange
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#fca5a5")))
        num_flange_bolts = min(8, max(4, self.params.flange_bolt_count // 2))
        for i in range(num_flange_bolts):
            by = top_y + 18 + i * ((clamp_h_px - 36) / max(num_flange_bolts - 1, 1))
            painter.drawEllipse(QRectF(left_flange_x + 6, by - 4, 8, 8))

        # 5. Outrigger Radial Gusset Plates & Brace Branch Node
        brace_start_x = cx + caisson_r_px + 3.0 + clamp_t_px
        brace_start_y = cy
        angle_rad = math.radians(self.params.brace_batter_angle_deg)
        brace_len_px = 120.0
        brace_end_x = brace_start_x + brace_len_px * math.cos(angle_rad)
        brace_end_y = brace_start_y - brace_len_px * math.sin(angle_rad)

        # Radial Gussets
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 120)))
        path = QPainterPath()
        path.moveTo(brace_start_x, cy - 35)
        path.lineTo(brace_start_x + 35, cy - 10)
        path.lineTo(brace_start_x + 35, cy + 10)
        path.lineTo(brace_start_x, cy + 35)
        path.closeSubpath()
        painter.drawPath(path)

        # Inclined Tubular Outrigger Brace
        brace_w_px = max(16.0, min(32.0, self.params.brace_stub_od_mm * scale))
        painter.setPen(QPen(QColor("#eab308"), 3))
        painter.drawLine(int(brace_start_x + 20), int(cy), int(brace_end_x), int(brace_end_y))
        painter.setPen(QPen(QColor("#fbbf24"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(brace_start_x + 20), int(cy - brace_w_px * 0.5), int(brace_end_x), int(brace_end_y - brace_w_px * 0.5))
        painter.drawLine(int(brace_start_x + 20), int(cy + brace_w_px * 0.5), int(brace_end_x), int(brace_end_y + brace_w_px * 0.5))

        # Brace Force arrow
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawLine(int(brace_end_x), int(brace_end_y), int(brace_end_x - 30 * math.cos(angle_rad)), int(brace_end_y + 30 * math.sin(angle_rad)))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#f87171"))
        painter.drawText(int(brace_end_x - 30), int(brace_end_y - 12), f"F={self.params.brace_axial_reaction_kn:.0f}kN")

        # 6. Sacrificial Anodes
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.drawRect(QRectF(cx + caisson_r_px + 8, top_y + 12, 12.0, 18.0))
        painter.drawRect(QRectF(cx + caisson_r_px + 8, bot_y - 30, 12.0, 18.0))

        # Annotations & Status
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#fbbf24"))
        painter.drawText(15, 22, f"Friction Grip Cap: {self.report.clamp_friction_slip_capacity_kn:.0f} kN (Util: {self.report.axial_slip_utilization:.2f})")
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 38, f"Bolt Tension Util: {self.report.bolt_tension_utilization:.2f} | Hoop Stress Util: {self.report.clamp_hoop_utilization:.2f}")
        painter.drawText(15, 54, f"Brace Buckling: {self.report.brace_compression_buckling_kn:.0f} kN (Util: {self.report.brace_axial_utilization:.2f}) | Fatigue: {self.report.fatigue_damage_25yr:.4f}")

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


class OffshoreMonopodClampNodeDialog(QDialog):
    """
    Offshore Monopod Clamp Node & Friction Grip Ring Sleeve Dialog (Macro S64).
    Shortcut: Ctrl+Shift+6.
    """
    clamp_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreMonopodClampNodeParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Monopod Clamp Node Sleeve (S64)")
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

        self.params = params or OffshoreMonopodClampNodeParameters()
        self.engine = OffshoreMonopodClampNodeEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        header = QLabel("Offshore Monopod Clamp Node & Friction Grip Ring Sleeve (Macro S64)\n"
                        "Compliant with ISO 19902, DNV-ST-0126, DNV-RP-C203, & API RP 2A-WSD [Ctrl+Shift+6]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_caisson_clamp_tab()
        self._create_flange_bolts_tab()
        self._create_brace_tab()
        self._create_loads_tab()
        content_layout.addWidget(self.tabs, stretch=1)

        self.preview_widget = OffshoreMonopodClampNodePreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=1)
        main_layout.addLayout(content_layout)

        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_apply = QPushButton("Apply (Ctrl+Shift+6)")
        btn_apply.clicked.connect(self._apply)
        btn_layout.addWidget(btn_apply)

        btn_create = QPushButton("Create 3D Elements")
        btn_create.clicked.connect(self._create_3d)
        btn_layout.addWidget(btn_create)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(btn_close)

        main_layout.addLayout(btn_layout)

    def _create_caisson_clamp_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Bracing Pattern:"), 0, 0)
        self.combo_pattern = QComboBox()
        for p in MonopodBracePattern:
            self.combo_pattern.addItem(p.value)
        self.combo_pattern.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_pattern, 0, 1)

        grid.addWidget(QLabel("Caisson Outer Dia (mm):"), 1, 0)
        self.spin_cais_od = QDoubleSpinBox()
        self.spin_cais_od.setRange(1000.0, 5000.0)
        self.spin_cais_od.setValue(self.params.caisson_od_mm)
        self.spin_cais_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_cais_od, 1, 1)

        grid.addWidget(QLabel("Caisson Wall Thk (mm):"), 2, 0)
        self.spin_cais_wt = QDoubleSpinBox()
        self.spin_cais_wt.setRange(20.0, 150.0)
        self.spin_cais_wt.setValue(self.params.caisson_wt_mm)
        self.spin_cais_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_cais_wt, 2, 1)

        grid.addWidget(QLabel("Clamp Shell Thk (mm):"), 3, 0)
        self.spin_clamp_thk = QDoubleSpinBox()
        self.spin_clamp_thk.setRange(25.0, 120.0)
        self.spin_clamp_thk.setValue(self.params.clamp_shell_thk_mm)
        self.spin_clamp_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_clamp_thk, 3, 1)

        grid.addWidget(QLabel("Clamp Height (mm):"), 4, 0)
        self.spin_clamp_h = QDoubleSpinBox()
        self.spin_clamp_h.setRange(1500.0, 6000.0)
        self.spin_clamp_h.setValue(self.params.clamp_height_mm)
        self.spin_clamp_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_clamp_h, 4, 1)

        grid.addWidget(QLabel("Friction Coeff (\u03bc):"), 5, 0)
        self.spin_mu = QDoubleSpinBox()
        self.spin_mu.setRange(0.10, 0.60)
        self.spin_mu.setSingleStep(0.05)
        self.spin_mu.setValue(self.params.lining_friction_coeff)
        self.spin_mu.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_mu, 5, 1)

        grid.setRowStretch(6, 1)
        self.tabs.addTab(tab, "Caisson & Clamp")

    def _create_flange_bolts_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Flange Bolt Count:"), 0, 0)
        self.spin_bolt_cnt = QDoubleSpinBox()
        self.spin_bolt_cnt.setRange(8.0, 64.0)
        self.spin_bolt_cnt.setSingleStep(4.0)
        self.spin_bolt_cnt.setValue(float(self.params.flange_bolt_count))
        self.spin_bolt_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_bolt_cnt, 0, 1)

        grid.addWidget(QLabel("Flange Bolt Dia (mm):"), 1, 0)
        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(36.0, 120.0)
        self.spin_bolt_dia.setValue(self.params.flange_bolt_dia_mm)
        self.spin_bolt_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_bolt_dia, 1, 1)

        grid.addWidget(QLabel("Flange Width (mm):"), 2, 0)
        self.spin_flange_w = QDoubleSpinBox()
        self.spin_flange_w.setRange(200.0, 600.0)
        self.spin_flange_w.setValue(self.params.clamp_flange_width_mm)
        self.spin_flange_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_flange_w, 2, 1)

        grid.addWidget(QLabel("Flange Thk (mm):"), 3, 0)
        self.spin_flange_t = QDoubleSpinBox()
        self.spin_flange_t.setRange(40.0, 150.0)
        self.spin_flange_t.setValue(self.params.clamp_flange_thk_mm)
        self.spin_flange_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_flange_t, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Flange & Bolts")

    def _create_brace_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Brace Stub OD (mm):"), 0, 0)
        self.spin_brace_od = QDoubleSpinBox()
        self.spin_brace_od.setRange(300.0, 1500.0)
        self.spin_brace_od.setValue(self.params.brace_stub_od_mm)
        self.spin_brace_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_brace_od, 0, 1)

        grid.addWidget(QLabel("Brace Stub WT (mm):"), 1, 0)
        self.spin_brace_wt = QDoubleSpinBox()
        self.spin_brace_wt.setRange(12.0, 60.0)
        self.spin_brace_wt.setValue(self.params.brace_stub_wt_mm)
        self.spin_brace_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_brace_wt, 1, 1)

        grid.addWidget(QLabel("Batter Angle (deg):"), 2, 0)
        self.spin_brace_ang = QDoubleSpinBox()
        self.spin_brace_ang.setRange(20.0, 80.0)
        self.spin_brace_ang.setValue(self.params.brace_batter_angle_deg)
        self.spin_brace_ang.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_brace_ang, 2, 1)

        grid.addWidget(QLabel("Radial Gusset Thk (mm):"), 3, 0)
        self.spin_gusset_thk = QDoubleSpinBox()
        self.spin_gusset_thk.setRange(20.0, 100.0)
        self.spin_gusset_thk.setValue(self.params.radial_gusset_thk_mm)
        self.spin_gusset_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_gusset_thk, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Outrigger Brace")

    def _create_loads_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Brace Storm Load (kN):"), 0, 0)
        self.spin_brace_f = QDoubleSpinBox()
        self.spin_brace_f.setRange(1000.0, 15000.0)
        self.spin_brace_f.setValue(self.params.brace_axial_reaction_kn)
        self.spin_brace_f.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_brace_f, 0, 1)

        grid.addWidget(QLabel("Wave Shear Load (kN):"), 1, 0)
        self.spin_wave_v = QDoubleSpinBox()
        self.spin_wave_v.setRange(500.0, 8000.0)
        self.spin_wave_v.setValue(self.params.horizontal_wave_shear_kn)
        self.spin_wave_v.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_wave_v, 1, 1)

        grid.setRowStretch(2, 1)
        self.tabs.addTab(tab, "Design Loads")

    def _update_params(self):
        self.params.pattern = MonopodBracePattern(self.combo_pattern.currentText())
        self.params.caisson_od_mm = self.spin_cais_od.value()
        self.params.caisson_wt_mm = self.spin_cais_wt.value()
        self.params.clamp_shell_thk_mm = self.spin_clamp_thk.value()
        self.params.clamp_height_mm = self.spin_clamp_h.value()
        self.params.lining_friction_coeff = self.spin_mu.value()

        self.params.flange_bolt_count = int(self.spin_bolt_cnt.value())
        self.params.flange_bolt_dia_mm = self.spin_bolt_dia.value()
        self.params.clamp_flange_width_mm = self.spin_flange_w.value()
        self.params.clamp_flange_thk_mm = self.spin_flange_t.value()

        self.params.brace_stub_od_mm = self.spin_brace_od.value()
        self.params.brace_stub_wt_mm = self.spin_brace_wt.value()
        self.params.brace_batter_angle_deg = self.spin_brace_ang.value()
        self.params.radial_gusset_thk_mm = self.spin_gusset_thk.value()

        self.params.brace_axial_reaction_kn = self.spin_brace_f.value()
        self.params.horizontal_wave_shear_kn = self.spin_wave_v.value()

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Friction Grip Slip Cap: {self.report.clamp_friction_slip_capacity_kn:.1f} kN (Util: {self.report.axial_slip_utilization:.2f}) | Bolt Tension: {self.report.stud_bolt_tension_stress_mpa:.1f} MPa (Util: {self.report.bolt_tension_utilization:.2f})<br>"
            f"* Shell Hoop Stress: {self.report.clamp_shell_hoop_stress_mpa:.1f} MPa (Util: {self.report.clamp_hoop_utilization:.2f}) | Gusset Shear: {self.report.radial_gusset_shear_stress_mpa:.1f} MPa (Util: {self.report.gusset_shear_utilization:.2f})<br>"
            f"* Brace Buckling Cap: {self.report.brace_compression_buckling_kn:.1f} kN (Util: {self.report.brace_axial_utilization:.2f}) | 25-Yr Fatigue Damage: {self.report.fatigue_damage_25yr:.4f} (Util: {self.report.fatigue_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.clamp_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
