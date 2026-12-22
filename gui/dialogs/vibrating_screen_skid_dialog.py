"""
gui/dialogs/vibrating_screen_skid_dialog.py

Interactive Tekla-Themed Dialog for Vibrating Screen Heavy Support Skids & Spring Isolators
(Tekla Structures Macro S88 / ISO 10816 / AS 2625 / DIN 4024 Parity).
Features live 2D CAD elevation preview canvas, DIN 4024 supercritical tuning ratio verification,
ISO 10816 dynamic vibration transmissibility, and skid beam fatigue stress checks.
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

from core.vibrating_screen_skid_engine import (
    VibratingScreenSkidParameters, VibratingScreenSkidDesignReport, VibratingScreenSkidEngine,
    IsolatorMountType, SkidBeamProfile
)


class VibratingScreenSkidPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the vibrating screen skid framework, spring canisters, and deck."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = VibratingScreenSkidParameters()
        self.report: Optional[VibratingScreenSkidDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: VibratingScreenSkidParameters, report: VibratingScreenSkidDesignReport):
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

        cx = w * 0.50
        base_y = h - 45.0
        avail_w = w - 160.0

        l_skid = max(3.0, float(self.params.skid_length_m))
        scale = avail_w / l_skid

        draw_l = l_skid * scale
        x_left = cx - draw_l / 2.0
        x_right = cx + draw_l / 2.0

        # 1. Foundation Slab Baseline
        painter.setPen(QPen(QColor("#475569"), 3))
        painter.drawLine(20, int(base_y), int(w - 20), int(base_y))

        # Foundation concrete piers under spring mounts
        n_mounts = max(4, int(self.params.num_spring_mounts))
        mount_spacing_px = draw_l / max(1, (n_mounts // 2) - 1) if (n_mounts // 2) > 1 else draw_l * 0.8
        n_pairs = n_mounts // 2

        # 2. Helical Steel Spring Canister Mounts
        spring_h = 35.0
        spring_w = 24.0
        y_skid_bot = base_y - spring_h

        for p in range(n_pairs):
            if n_pairs > 1:
                mx = x_left + 25.0 + p * ((draw_l - 50.0) / (n_pairs - 1))
            else:
                mx = cx

            # Concrete plinth
            painter.setBrush(QBrush(QColor("#334155")))
            painter.setPen(QPen(QColor("#64748b"), 1))
            painter.drawRect(QRectF(mx - 18.0, base_y - 8.0, 36.0, 8.0))

            # Spring canister housing
            painter.setBrush(QBrush(QColor("#1e293b")))
            painter.setPen(QPen(QColor("#f59e0b"), 2))
            painter.drawRect(QRectF(mx - spring_w / 2.0, y_skid_bot, spring_w, spring_h - 8.0))

            # Spring coil zigzag
            painter.setPen(QPen(QColor("#fbbf24"), 2))
            sy_top = y_skid_bot + 4.0
            sy_bot = base_y - 8.0 - 4.0
            s_steps = 4
            dy = (sy_bot - sy_top) / s_steps
            for s in range(s_steps):
                x_coil1 = mx - 7.0 if s % 2 == 0 else mx + 7.0
                x_coil2 = mx + 7.0 if s % 2 == 0 else mx - 7.0
                painter.drawLine(int(x_coil1), int(sy_top + s * dy), int(x_coil2), int(sy_top + (s + 1) * dy))

        # 3. Main Longitudinal Skid Girder (W14x90 / HEB 360)
        girder_h = 24.0
        y_skid_top = y_skid_bot - girder_h
        painter.setBrush(QBrush(QColor("#1d4ed8")))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRect(QRectF(x_left, y_skid_top, draw_l, girder_h))

        # Flanges highlight
        painter.setPen(QPen(QColor("#60a5fa"), 2))
        painter.drawLine(int(x_left), int(y_skid_top), int(x_right), int(y_skid_top))
        painter.drawLine(int(x_left), int(y_skid_bot), int(x_right), int(y_skid_bot))

        # 4. Vibrating Screen Deck Machine Box
        deck_w = draw_l * 0.75
        deck_h = 60.0
        deck_left = cx - deck_w / 2.0
        y_deck_bot = y_skid_top - 6.0
        y_deck_top = y_deck_bot - deck_h

        # Machine deck body
        painter.setBrush(QBrush(QColor(30, 41, 59, 220)))
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.drawRect(QRectF(deck_left, y_deck_top, deck_w, deck_h))

        # Inclined screen deck mesh lines (indicative screen decks)
        painter.setPen(QPen(QColor("#38bdf8"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(deck_left + 15.0), int(y_deck_top + 22.0), int(deck_left + deck_w - 15.0), int(y_deck_top + 22.0))
        painter.drawLine(int(deck_left + 15.0), int(y_deck_top + 42.0), int(deck_left + deck_w - 15.0), int(y_deck_top + 42.0))

        # Rotating Exciter Shaft & Unbalance Force Vector
        exciter_cx = cx
        exciter_cy = y_deck_top + 18.0
        painter.setBrush(QBrush(QColor("#ea580c")))
        painter.setPen(QPen(QColor("#fdba74"), 2))
        painter.drawEllipse(QPointF(exciter_cx, exciter_cy), 12.0, 12.0)

        # Dynamic Force Arrow F_0
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawLine(int(exciter_cx), int(exciter_cy), int(exciter_cx + 32.0), int(exciter_cy - 22.0))
        # Arrowhead
        painter.drawLine(int(exciter_cx + 32.0), int(exciter_cy - 22.0), int(exciter_cx + 24.0), int(exciter_cy - 22.0))
        painter.drawLine(int(exciter_cx + 32.0), int(exciter_cy - 22.0), int(exciter_cx + 32.0), int(exciter_cy - 14.0))

        # 5. Rubber Snubber Bump Stops (Left & Right Ends)
        if self.params.has_snubber_bump_stops:
            painter.setBrush(QBrush(QColor("#b91c1c")))
            painter.setPen(QPen(QColor("#f87171"), 1.5))
            # Left snubber
            painter.drawRect(QRectF(x_left - 10.0, y_skid_top + 3.0, 8.0, girder_h - 6.0))
            # Right snubber
            painter.drawRect(QRectF(x_right + 2.0, y_skid_top + 3.0, 8.0, girder_h - 6.0))

        # 6. Status and Engineering Readouts
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_color = QColor("#22c55e") if self.report.is_overall_ok else QColor("#ef4444")
        painter.setPen(status_color)
        painter.drawText(15, 25, f"STATUS: {self.report.status_summary}")

        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 45, f"Isolated Mass: {self.report.total_isolated_mass_tonnes:.1f} t (Deck: {self.params.machine_mass_tonnes:.1f} t, Skid: {self.params.skid_steel_mass_tonnes:.1f} t)")
        painter.drawText(15, 60, f"Operating Freq f_e: {self.params.operating_frequency_hz:.1f} Hz | Natural Freq f_n: {self.report.natural_frequency_hz:.2f} Hz")
        painter.drawText(15, 75, f"Tuning Ratio r = {self.report.tuning_frequency_ratio:.2f} >= 2.50 ({'SUPERCRITICAL PASS' if self.report.tuning_ratio_ok else 'FAIL'})")
        painter.drawText(15, 90, f"Transmissibility T = {self.report.transmissibility_ratio:.3f} | Isolation = {self.report.isolation_efficiency_pct:.1f}%")
        painter.drawText(15, 105, f"Transmitted Force F_trans = {self.report.transmitted_dynamic_force_kn:.1f} kN (Exciter F0 = {self.params.dynamic_unbalance_force_kn:.0f} kN)")
        painter.drawText(15, 120, f"Skid Fatigue Stress: {self.report.peak_dynamic_stress_in_skid_mpa:.1f} / {self.report.parameters.steel_yield_mpa * 0.55:.1f} MPa")

        painter.end()


class VibratingScreenSkidDialog(QDialog):
    """
    Tekla Structures 2022 Parity Dialog: Vibrating Screen Heavy Support Skid with Spring Isolators
    (Macro S88 / ISO 10816 / AS 2625 / DIN 4024).
    """
    vibrating_screen_skid_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[VibratingScreenSkidParameters] = None):
        super().__init__(parent)
        self.params = params or VibratingScreenSkidParameters()
        self.report: Optional[VibratingScreenSkidDesignReport] = None

        self.setWindowTitle("Vibrating Screen & Crusher Heavy Support Skid with Spring Isolators (Macro S88)")
        self.resize(920, 640)
        self.setObjectName("TeklaCADDialog")

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        # Header Banner
        header = QFrame()
        header.setStyleSheet("background-color: #1e293b; border-radius: 4px; padding: 6px;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(8, 4, 8, 4)
        lbl_title = QLabel("VIBRATING SCREEN HEAVY SUPPORT SKID & SPRING ISOLATORS (MACRO S88)")
        lbl_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #f8fafc;")
        lbl_sub = QLabel("Tekla Structures Macro Parity | ISO 10816 & DIN 4024")
        lbl_sub.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        h_layout.addWidget(lbl_sub)
        main_layout.addWidget(header)

        # Live 2D Preview Widget
        self.preview_widget = VibratingScreenSkidPreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # Tabs for Parameter Input & Calculations
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        # --- Tab 1: Skid Geometry & Framework ---
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Component Name:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Skid Length (m):"), 0, 2)
        self.sp_length = QDoubleSpinBox()
        self.sp_length.setRange(3.0, 20.0)
        self.sp_length.setValue(self.params.skid_length_m)
        self.sp_length.setSingleStep(0.5)
        l_geom.addWidget(self.sp_length, 0, 3)

        l_geom.addWidget(QLabel("Skid Width (m):"), 1, 0)
        self.sp_width = QDoubleSpinBox()
        self.sp_width.setRange(1.5, 8.0)
        self.sp_width.setValue(self.params.skid_width_m)
        self.sp_width.setSingleStep(0.2)
        l_geom.addWidget(self.sp_width, 1, 1)

        l_geom.addWidget(QLabel("Skid Beam Profile:"), 1, 2)
        self.cb_profile = QComboBox()
        for prof in SkidBeamProfile:
            self.cb_profile.addItem(prof.value, prof)
        l_geom.addWidget(self.cb_profile, 1, 3)

        l_geom.addWidget(QLabel("Beam Depth (mm):"), 2, 0)
        self.sp_beam_depth = QDoubleSpinBox()
        self.sp_beam_depth.setRange(200.0, 800.0)
        self.sp_beam_depth.setValue(self.params.beam_depth_mm)
        l_geom.addWidget(self.sp_beam_depth, 2, 1)

        l_geom.addWidget(QLabel("Steel Grade:"), 2, 2)
        self.ed_steel = QLineEdit(self.params.steel_grade)
        l_geom.addWidget(self.ed_steel, 2, 3)

        l_geom.addWidget(QLabel("Skid Steel Mass (tonnes):"), 3, 0)
        self.sp_skid_mass = QDoubleSpinBox()
        self.sp_skid_mass.setRange(1.0, 50.0)
        self.sp_skid_mass.setValue(self.params.skid_steel_mass_tonnes)
        l_geom.addWidget(self.sp_skid_mass, 3, 1)

        l_geom.addWidget(QLabel("Yield Strength Fy (MPa):"), 3, 2)
        self.sp_fy = QDoubleSpinBox()
        self.sp_fy.setRange(200.0, 700.0)
        self.sp_fy.setValue(self.params.steel_yield_mpa)
        l_geom.addWidget(self.sp_fy, 3, 3)

        self.tabs.addTab(tab_geom, "Skid Geometry & Framework")

        # --- Tab 2: Exciter & Machine Demands (ISO 10816) ---
        tab_mach = QWidget()
        l_mach = QGridLayout(tab_mach)

        l_mach.addWidget(QLabel("Screen Operating Mass (tonnes):"), 0, 0)
        self.sp_mach_mass = QDoubleSpinBox()
        self.sp_mach_mass.setRange(2.0, 100.0)
        self.sp_mach_mass.setValue(self.params.machine_mass_tonnes)
        l_mach.addWidget(self.sp_mach_mass, 0, 1)

        l_mach.addWidget(QLabel("Operating Frequency fe (Hz):"), 0, 2)
        self.sp_fe = QDoubleSpinBox()
        self.sp_fe.setRange(5.0, 50.0)
        self.sp_fe.setValue(self.params.operating_frequency_hz)
        self.sp_fe.setSingleStep(0.5)
        l_mach.addWidget(self.sp_fe, 0, 3)

        l_mach.addWidget(QLabel("Dynamic Unbalance Force F0 (kN):"), 1, 0)
        self.sp_f0 = QDoubleSpinBox()
        self.sp_f0.setRange(10.0, 600.0)
        self.sp_f0.setValue(self.params.dynamic_unbalance_force_kn)
        self.sp_f0.setSingleStep(10.0)
        l_mach.addWidget(self.sp_f0, 1, 1)

        self.chk_snubbers = QCheckBox("Install Rubber Snubber Bump Stops")
        self.chk_snubbers.setChecked(self.params.has_snubber_bump_stops)
        l_mach.addWidget(self.chk_snubbers, 1, 2)

        l_mach.addWidget(QLabel("Snubber Clear Gap (mm):"), 2, 0)
        self.sp_snubber_gap = QDoubleSpinBox()
        self.sp_snubber_gap.setRange(5.0, 50.0)
        self.sp_snubber_gap.setValue(self.params.snubber_clearance_mm)
        l_mach.addWidget(self.sp_snubber_gap, 2, 1)

        self.tabs.addTab(tab_mach, "Exciter & Machine Demands")

        # --- Tab 3: Spring Isolators (DIN 4024) ---
        tab_springs = QWidget()
        l_spr = QGridLayout(tab_springs)

        l_spr.addWidget(QLabel("Isolator Mount Type:"), 0, 0)
        self.cb_mount_type = QComboBox()
        for mount in IsolatorMountType:
            self.cb_mount_type.addItem(mount.value, mount)
        l_spr.addWidget(self.cb_mount_type, 0, 1)

        l_spr.addWidget(QLabel("Number of Isolator Mounts:"), 0, 2)
        self.sp_num_mounts = QSpinBox()
        self.sp_num_mounts.setRange(4, 16)
        self.sp_num_mounts.setValue(self.params.num_spring_mounts)
        self.sp_num_mounts.setSingleStep(2)
        l_spr.addWidget(self.sp_num_mounts, 0, 3)

        l_spr.addWidget(QLabel("Spring Unit Stiffness (kN/mm):"), 1, 0)
        self.sp_stiffness = QDoubleSpinBox()
        self.sp_stiffness.setRange(0.2, 20.0)
        self.sp_stiffness.setValue(self.params.individual_spring_stiffness_kn_per_mm)
        self.sp_stiffness.setSingleStep(0.2)
        l_spr.addWidget(self.sp_stiffness, 1, 1)

        l_spr.addWidget(QLabel("Damping Ratio Zeta:"), 1, 2)
        self.sp_zeta = QDoubleSpinBox()
        self.sp_zeta.setRange(0.01, 0.30)
        self.sp_zeta.setValue(self.params.damping_ratio_zeta)
        self.sp_zeta.setSingleStep(0.01)
        l_spr.addWidget(self.sp_zeta, 1, 3)

        self.tabs.addTab(tab_springs, "Spring Isolators (DIN 4024)")

        # --- Tab 4: ISO 10816 / DIN 4024 Report ---
        tab_report = QWidget()
        l_rep = QVBoxLayout(tab_report)
        self.lbl_report_status = QLabel("STATUS: CALCULATING...")
        self.lbl_report_status.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px;")
        l_rep.addWidget(self.lbl_report_status)

        self.lbl_report_details = QLabel()
        self.lbl_report_details.setStyleSheet("font-family: Consolas; font-size: 11px; background-color: #0f172a; color: #f1f5f9; padding: 8px; border-radius: 4px;")
        self.lbl_report_details.setWordWrap(True)
        l_rep.addWidget(self.lbl_report_details)
        l_rep.addStretch()

        self.tabs.addTab(tab_report, "ISO 10816 Report")

        main_layout.addWidget(self.tabs)

        # Bottom Button Bar
        btn_bar = QHBoxLayout()
        btn_bar.addStretch()

        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_bar.addWidget(self.btn_close)

        main_layout.addLayout(btn_bar)

        # Live recalculation connections
        self.sp_length.valueChanged.connect(self._recalculate)
        self.sp_width.valueChanged.connect(self._recalculate)
        self.sp_beam_depth.valueChanged.connect(self._recalculate)
        self.sp_skid_mass.valueChanged.connect(self._recalculate)
        self.sp_fy.valueChanged.connect(self._recalculate)
        self.sp_mach_mass.valueChanged.connect(self._recalculate)
        self.sp_fe.valueChanged.connect(self._recalculate)
        self.sp_f0.valueChanged.connect(self._recalculate)
        self.sp_snubber_gap.valueChanged.connect(self._recalculate)
        self.chk_snubbers.toggled.connect(self._recalculate)
        self.sp_num_mounts.valueChanged.connect(self._recalculate)
        self.sp_stiffness.valueChanged.connect(self._recalculate)
        self.sp_zeta.valueChanged.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.skid_length_m = self.sp_length.value()
        self.params.skid_width_m = self.sp_width.value()
        self.params.beam_profile = self.cb_profile.currentData()
        self.params.beam_depth_mm = self.sp_beam_depth.value()
        self.params.steel_grade = self.ed_steel.text()
        self.params.steel_yield_mpa = self.sp_fy.value()
        self.params.skid_steel_mass_tonnes = self.sp_skid_mass.value()
        self.params.machine_mass_tonnes = self.sp_mach_mass.value()
        self.params.operating_frequency_hz = self.sp_fe.value()
        self.params.dynamic_unbalance_force_kn = self.sp_f0.value()
        self.params.has_snubber_bump_stops = self.chk_snubbers.isChecked()
        self.params.snubber_clearance_mm = self.sp_snubber_gap.value()
        self.params.mount_type = self.cb_mount_type.currentData()
        self.params.num_spring_mounts = self.sp_num_mounts.value()
        self.params.individual_spring_stiffness_kn_per_mm = self.sp_stiffness.value()
        self.params.damping_ratio_zeta = self.sp_zeta.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = VibratingScreenSkidEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"TOTAL ISOLATED MASS:        {self.report.total_isolated_mass_tonnes:.1f} tonnes ({self.params.machine_mass_tonnes:.1f} t Deck + {self.params.skid_steel_mass_tonnes:.1f} t Skid)\n"
            f"TOTAL SUSPENSION STIFFNESS: {self.report.total_suspension_stiffness_kn_per_mm:.2f} kN/mm ({self.params.num_spring_mounts} Mounts)\n"
            f"STATIC SPRING DEFLECTION:   {self.report.static_deflection_mm:.1f} mm\n"
            f"SYSTEM NATURAL FREQUENCY:   {self.report.natural_frequency_hz:.2f} Hz\n"
            f"TUNING FREQUENCY RATIO:     r = {self.report.tuning_frequency_ratio:.2f} >= 2.50 ({'SUPERCRITICAL PASS' if self.report.tuning_ratio_ok else 'REVISE'})\n"
            f"TRANSMISSIBILITY RATIO:     T = {self.report.transmissibility_ratio:.3f} <= 0.12 ({'PASS' if self.report.transmissibility_ok else 'FAIL'})\n"
            f"VIBRATION ISOLATION EFF.:   {self.report.isolation_efficiency_pct:.1f}%\n"
            f"TRANSMITTED DYNAMIC FORCE:  {self.report.transmitted_dynamic_force_kn:.1f} kN (Exciter unbalance: {self.params.dynamic_unbalance_force_kn:.0f} kN)\n"
            f"PEAK SKID FATIGUE STRESS:   {self.report.peak_dynamic_stress_in_skid_mpa:.1f} MPa <= {self.report.parameters.steel_yield_mpa * 0.55:.1f} MPa ({'PASS' if self.report.skid_stress_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.vibrating_screen_skid_applied.emit({
            "name": self.params.name,
            "skid_length_m": self.params.skid_length_m,
            "skid_width_m": self.params.skid_width_m,
            "natural_frequency_hz": self.report.natural_frequency_hz if self.report else 0.0,
            "isolation_efficiency_pct": self.report.isolation_efficiency_pct if self.report else 0.0,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
