"""
gui/dialogs/offshore_flare_boom_dialog.py

Interactive Tekla-Themed Dialog for Offshore Cantilever Truss Flare Boom & Kingpost
(Tekla Structures Macro S89 / API RP 2A / ISO 19902 Parity).
Features live 2D CAD elevation canvas, kingpost forged pivot pin double shear checks,
tapered tubular chords, K/X bracing lattice, and cantilever tip deflection verification.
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

from core.offshore_flare_boom_engine import (
    OffshoreFlareBoomParameters, OffshoreFlareBoomDesignReport, OffshoreFlareBoomEngine,
    BoomTrussGeometry
)


class OffshoreFlareBoomPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Offshore Flare Boom cantilever elevation and kingpost."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreFlareBoomParameters()
        self.report: Optional[OffshoreFlareBoomDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: OffshoreFlareBoomParameters, report: OffshoreFlareBoomDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Dark CAD background
        painter.fillRect(0, 0, w, h, QColor("#0d1117"))

        # Faint CAD grid
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        origin_x = 75.0
        ground_y = h - 55.0

        # Platform deck reference line
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(20, int(ground_y), int(origin_x + 50), int(ground_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(25, int(ground_y) + 16, "JACKET DECK")

        L_m = self.params.boom_cantilever_length_m
        theta_rad = math.radians(self.params.inclination_angle_deg)
        H_reach_m = L_m * math.cos(theta_rad)
        V_elev_m = L_m * math.sin(theta_rad)

        scale_x = (w - origin_x - 70.0) / max(20.0, H_reach_m)
        scale_y = (ground_y - 45.0) / max(20.0, V_elev_m)
        scale = min(scale_x, scale_y)

        # Kingpost column
        d_root_px = self.params.root_depth_m * scale
        d_tip_px = self.params.tip_depth_m * scale

        kp_top_y = ground_y - d_root_px * 1.5
        painter.setPen(QPen(QColor("#64748b"), 3))
        painter.drawLine(int(origin_x), int(ground_y), int(origin_x), int(kp_top_y))
        painter.drawText(int(origin_x - 65), int(kp_top_y + 15), "KINGPOST")

        # Root hinge pins
        bot_hinge = (origin_x, ground_y)
        top_hinge = (origin_x, ground_y - d_root_px)

        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.drawEllipse(QPointF(bot_hinge[0], bot_hinge[1]), 5, 5)
        painter.drawEllipse(QPointF(top_hinge[0], top_hinge[1]), 5, 5)

        # Boom centerline & tip coordinates
        tip_x = origin_x + H_reach_m * scale
        tip_y = ground_y - V_elev_m * scale

        # Top and bottom chord lines
        # Unit normal to boom axis
        nx = -math.sin(theta_rad)
        ny = -math.cos(theta_rad)

        p_tip_top = (tip_x + (d_tip_px / 2.0) * nx, tip_y + (d_tip_px / 2.0) * ny)
        p_tip_bot = (tip_x - (d_tip_px / 2.0) * nx, tip_y - (d_tip_px / 2.0) * ny)

        # Draw Chords
        painter.setPen(QPen(QColor("#38bdf8"), 3))
        # Top chord
        painter.drawLine(QPointF(top_hinge[0], top_hinge[1]), QPointF(p_tip_top[0], p_tip_top[1]))
        # Bottom chord
        painter.drawLine(QPointF(bot_hinge[0], bot_hinge[1]), QPointF(p_tip_bot[0], p_tip_bot[1]))

        # Lattice bays & K/X bracings
        N_bays = max(2, self.params.num_bays)
        painter.setPen(QPen(QColor("#0284c7"), 1, Qt.PenStyle.SolidLine))
        
        prev_top = top_hinge
        prev_bot = bot_hinge
        for i in range(1, N_bays + 1):
            frac = i / N_bays
            curr_d = d_root_px + frac * (d_tip_px - d_root_px)
            cx_i = origin_x + frac * H_reach_m * scale
            cy_i = ground_y - frac * V_elev_m * scale
            
            curr_top = (cx_i + (curr_d / 2.0) * nx, cy_i + (curr_d / 2.0) * ny)
            curr_bot = (cx_i - (curr_d / 2.0) * nx, cy_i - (curr_d / 2.0) * ny)
            
            # Vertical/transverse strut
            painter.drawLine(QPointF(curr_top[0], curr_top[1]), QPointF(curr_bot[0], curr_bot[1]))
            # Diagonal brace
            painter.drawLine(QPointF(prev_bot[0], prev_bot[1]), QPointF(curr_top[0], curr_top[1]))
            
            prev_top = curr_top
            prev_bot = curr_bot

        # Kingpost tie stay cable (backstay)
        stay_attach_frac = 0.70
        stay_cx = origin_x + stay_attach_frac * H_reach_m * scale
        stay_cy = ground_y - stay_attach_frac * V_elev_m * scale
        stay_attach_top = (stay_cx + (d_tip_px / 2.0) * nx, stay_cy + (d_tip_px / 2.0) * ny)
        
        painter.setPen(QPen(QColor("#f59e0b"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(origin_x, kp_top_y), QPointF(stay_attach_top[0], stay_attach_top[1]))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#f59e0b"))
        painter.drawText(int((origin_x + stay_attach_top[0]) / 2 - 20), int((kp_top_y + stay_attach_top[1]) / 2 - 10), "TIE STAY CABLE")

        # Flare Tip Burner Deck & Windshield
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#fbbf24")))
        painter.drawRect(QRectF(tip_x - 4, tip_y - 12, 12, 24))
        # Flare flame graphic
        painter.setBrush(QBrush(QColor(239, 68, 68, 180)))
        painter.setPen(QPen(QColor("#f97316"), 1))
        flame_path = QPainterPath()
        flame_path.moveTo(tip_x + 8, tip_y)
        flame_path.quadTo(tip_x + 22, tip_y - 10, tip_x + 26, tip_y - 4)
        flame_path.quadTo(tip_x + 18, tip_y + 8, tip_x + 8, tip_y)
        painter.drawPath(flame_path)

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, f"OFFSHORE CANTILEVER FLARE BOOM S89: {L_m:.0f}m @ {self.params.inclination_angle_deg:.0f}\u00b0")

        if self.report:
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(QColor("#e2e8f0"))
            painter.drawText(15, 40, f"Reach: {self.report.horizontal_reach_m:.1f}m | Tip Elev: {self.report.vertical_tip_elevation_m:.1f}m | Total Mass: {self.report.boom_structural_steel_mass_tonnes:.1f}t")
            painter.drawText(15, 56, f"Pin Util: {self.report.pin_shear_utilization:.2f} | Chord Util: {self.report.chord_axial_utilization:.2f} | Tip Sag: {self.report.tip_vertical_sag_mm:.0f}mm (limit {self.report.allowable_tip_sag_mm:.0f}mm)")

            # Status badge
            is_ok = self.report.adequacy == "ADEQUATE"
            badge_color = QColor("#16a34a") if is_ok else QColor("#dc2626")
            painter.setBrush(QBrush(badge_color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(QRectF(w - 110, 12, 95, 24), 4, 4)
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.setPen(QColor("#ffffff"))
            painter.drawText(QRectF(w - 110, 12, 95, 24), Qt.AlignmentFlag.AlignCenter, self.report.adequacy)


class OffshoreFlareBoomDialog(QDialog):
    """Interactive Tekla CAD dialog for Offshore Cantilever Truss Flare Boom (Macro S89)."""

    component_modified = Signal(dict)
    boom_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreFlareBoomParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Cantilever Truss Flare Boom & Kingpost (Macro S89)")
        self.setMinimumSize(880, 680)
        self.params = params or OffshoreFlareBoomParameters()
        self.report = OffshoreFlareBoomEngine.calculate_design(self.params)

        self._init_ui()
        self._load_params_to_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Header Banner
        header = QFrame()
        header.setStyleSheet("background-color: #1e293b; border-radius: 6px; padding: 6px;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(10, 6, 10, 6)
        lbl_title = QLabel("Tekla Structures Macro S89 - Offshore Flare Boom & Kingpost")
        lbl_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #38bdf8;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        lbl_std = QLabel("API RP 2A-WSD / ISO 19902 / AISC 360")
        lbl_std.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_std)
        main_layout.addWidget(header)

        # 2D Preview Widget
        self.preview_widget = OffshoreFlareBoomPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=3)

        # Tab Widget for Parameters
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #334155; background: #0f172a; }
            QTabBar::tab { background: #1e293b; color: #94a3b8; padding: 6px 14px; margin-right: 2px; }
            QTabBar::tab:selected { background: #0284c7; color: #ffffff; font-weight: bold; }
        """)

        # Tab 1: Geometry & Truss
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.addWidget(QLabel("Cantilever Length (m):"), 0, 0)
        self.spn_length = QDoubleSpinBox()
        self.spn_length.setRange(20.0, 150.0)
        self.spn_length.setSingleStep(5.0)
        l1.addWidget(self.spn_length, 0, 1)

        l1.addWidget(QLabel("Inclination Angle (deg):"), 0, 2)
        self.spn_angle = QDoubleSpinBox()
        self.spn_angle.setRange(15.0, 75.0)
        self.spn_angle.setSingleStep(5.0)
        l1.addWidget(self.spn_angle, 0, 3)

        l1.addWidget(QLabel("Root Width / Depth (m):"), 1, 0)
        self.spn_root_w = QDoubleSpinBox()
        self.spn_root_w.setRange(4.0, 25.0)
        l1.addWidget(self.spn_root_w, 1, 1)

        self.spn_root_d = QDoubleSpinBox()
        self.spn_root_d.setRange(3.0, 20.0)
        l1.addWidget(self.spn_root_d, 1, 3)

        l1.addWidget(QLabel("Tip Width / Depth (m):"), 2, 0)
        self.spn_tip_w = QDoubleSpinBox()
        self.spn_tip_w.setRange(1.5, 10.0)
        l1.addWidget(self.spn_tip_w, 2, 1)

        self.spn_tip_d = QDoubleSpinBox()
        self.spn_tip_d.setRange(1.5, 10.0)
        l1.addWidget(self.spn_tip_d, 2, 3)

        l1.addWidget(QLabel("Number of Lattice Bays:"), 3, 0)
        self.spn_bays = QSpinBox()
        self.spn_bays.setRange(4, 25)
        l1.addWidget(self.spn_bays, 3, 1)

        l1.addWidget(QLabel("Truss Geometry:"), 3, 2)
        self.cmb_geom = QComboBox()
        self.cmb_geom.addItems([e.value for e in BoomTrussGeometry])
        l1.addWidget(self.cmb_geom, 3, 3)
        self.tabs.addTab(tab1, "Geometry & Truss")

        # Tab 2: Kingpost & Chords
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.addWidget(QLabel("Main Chord Outer Dia (mm):"), 0, 0)
        self.spn_chord_dia = QDoubleSpinBox()
        self.spn_chord_dia.setRange(200.0, 1500.0)
        l2.addWidget(self.spn_chord_dia, 0, 1)

        l2.addWidget(QLabel("Main Chord Wall Thk (mm):"), 0, 2)
        self.spn_chord_thk = QDoubleSpinBox()
        self.spn_chord_thk.setRange(8.0, 60.0)
        l2.addWidget(self.spn_chord_thk, 0, 3)

        l2.addWidget(QLabel("Bracing Pipe Outer Dia (mm):"), 1, 0)
        self.spn_brace_dia = QDoubleSpinBox()
        self.spn_brace_dia.setRange(100.0, 800.0)
        l2.addWidget(self.spn_brace_dia, 1, 1)

        l2.addWidget(QLabel("Kingpost Pin Dia (mm):"), 1, 2)
        self.spn_pin_dia = QDoubleSpinBox()
        self.spn_pin_dia.setRange(100.0, 500.0)
        l2.addWidget(self.spn_pin_dia, 1, 3)

        l2.addWidget(QLabel("Steel Grade:"), 2, 0)
        self.txt_mat = QLineEdit("API 2W Gr 50 / S355NH")
        l2.addWidget(self.txt_mat, 2, 1)

        l2.addWidget(QLabel("Pin Material:"), 2, 2)
        self.txt_pin_mat = QLineEdit("42CrMo4 / AISI 4340")
        l2.addWidget(self.txt_pin_mat, 2, 3)
        self.tabs.addTab(tab2, "Kingpost & Tubulars")

        # Tab 3: Thermal & Wind Loads
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.addWidget(QLabel("Flare Tip Payload (tonnes):"), 0, 0)
        self.spn_payload = QDoubleSpinBox()
        self.spn_payload.setRange(1.0, 50.0)
        l3.addWidget(self.spn_payload, 0, 1)

        l3.addWidget(QLabel("100-Yr Wind Speed (m/s):"), 0, 2)
        self.spn_wind = QDoubleSpinBox()
        self.spn_wind.setRange(20.0, 80.0)
        l3.addWidget(self.spn_wind, 0, 3)

        l3.addWidget(QLabel("Thermal Radiation (kW/m\u00b2):"), 1, 0)
        self.spn_radiation = QDoubleSpinBox()
        self.spn_radiation.setRange(1.0, 25.0)
        l3.addWidget(self.spn_radiation, 1, 1)

        l3.addWidget(QLabel("Seismic PGA (g):"), 1, 2)
        self.spn_seismic = QDoubleSpinBox()
        self.spn_seismic.setRange(0.05, 0.60)
        self.spn_seismic.setSingleStep(0.05)
        l3.addWidget(self.spn_seismic, 1, 3)
        self.tabs.addTab(tab3, "Loads & Environment")

        # Tab 4: Results & Capacity
        tab4 = QWidget()
        l4 = QVBoxLayout(tab4)
        self.lbl_results = QLabel("Design results will appear here...")
        self.lbl_results.setStyleSheet("font-family: Consolas; font-size: 11px; color: #e2e8f0; background: #0b1329; padding: 10px; border-radius: 4px;")
        l4.addWidget(self.lbl_results)
        self.tabs.addTab(tab4, "Design Results")

        main_layout.addWidget(self.tabs, stretch=2)

        # Status & Action Buttons
        bot_layout = QHBoxLayout()
        self.lbl_status = QLabel("Ready")
        self.lbl_status.setStyleSheet("color: #94a3b8; font-size: 11px;")
        bot_layout.addWidget(self.lbl_status)
        bot_layout.addStretch()

        btn_modify = QPushButton("Modify")
        btn_modify.setStyleSheet("background-color: #0284c7; color: white; padding: 5px 15px; border-radius: 4px; font-weight: bold;")
        btn_modify.clicked.connect(self._on_modify)
        bot_layout.addWidget(btn_modify)

        btn_apply = QPushButton("Apply")
        btn_apply.clicked.connect(self._on_apply)
        bot_layout.addWidget(btn_apply)

        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(self.accept)
        bot_layout.addWidget(btn_ok)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        bot_layout.addWidget(btn_cancel)

        main_layout.addLayout(bot_layout)

        # Connect signals for real-time recalculation
        self.spn_length.valueChanged.connect(self._recalculate)
        self.spn_angle.valueChanged.connect(self._recalculate)
        self.spn_root_w.valueChanged.connect(self._recalculate)
        self.spn_root_d.valueChanged.connect(self._recalculate)
        self.spn_tip_w.valueChanged.connect(self._recalculate)
        self.spn_tip_d.valueChanged.connect(self._recalculate)
        self.spn_bays.valueChanged.connect(self._recalculate)
        self.cmb_geom.currentIndexChanged.connect(self._recalculate)
        self.spn_chord_dia.valueChanged.connect(self._recalculate)
        self.spn_chord_thk.valueChanged.connect(self._recalculate)
        self.spn_brace_dia.valueChanged.connect(self._recalculate)
        self.spn_pin_dia.valueChanged.connect(self._recalculate)
        self.spn_payload.valueChanged.connect(self._recalculate)
        self.spn_wind.valueChanged.connect(self._recalculate)

    def _load_params_to_ui(self):
        p = self.params
        self.spn_length.setValue(p.boom_cantilever_length_m)
        self.spn_angle.setValue(p.inclination_angle_deg)
        self.spn_root_w.setValue(p.root_width_m)
        self.spn_root_d.setValue(p.root_depth_m)
        self.spn_tip_w.setValue(p.tip_width_m)
        self.spn_tip_d.setValue(p.tip_depth_m)
        self.spn_bays.setValue(p.num_bays)
        self.cmb_geom.setCurrentText(p.geometry_type.value)
        self.spn_chord_dia.setValue(p.main_chord_outer_dia_mm)
        self.spn_chord_thk.setValue(p.main_chord_wall_thk_mm)
        self.spn_brace_dia.setValue(p.bracing_pipe_outer_dia_mm)
        self.spn_pin_dia.setValue(p.kingpost_pin_diameter_mm)
        self.spn_payload.setValue(p.flare_tip_payload_tonnes)
        self.spn_wind.setValue(p.wind_speed_ms)

    def _read_params_from_ui(self) -> OffshoreFlareBoomParameters:
        return OffshoreFlareBoomParameters(
            boom_cantilever_length_m=self.spn_length.value(),
            inclination_angle_deg=self.spn_angle.value(),
            root_width_m=self.spn_root_w.value(),
            root_depth_m=self.spn_root_d.value(),
            tip_width_m=self.spn_tip_w.value(),
            tip_depth_m=self.spn_tip_d.value(),
            num_bays=self.spn_bays.value(),
            geometry_type=BoomTrussGeometry(self.cmb_geom.currentText()),
            main_chord_outer_dia_mm=self.spn_chord_dia.value(),
            main_chord_wall_thk_mm=self.spn_chord_thk.value(),
            bracing_pipe_outer_dia_mm=self.spn_brace_dia.value(),
            kingpost_pin_diameter_mm=self.spn_pin_dia.value(),
            flare_tip_payload_tonnes=self.spn_payload.value(),
            wind_speed_ms=self.spn_wind.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = OffshoreFlareBoomEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        # Update text results
        res_txt = (
            f"=== API RP 2A / ISO 19902 STRUCTURAL VERIFICATION ===\n"
            f"Cantilever Outreach:  Horizontal Reach: {self.report.horizontal_reach_m:.2f} m | Vertical Elevation: {self.report.vertical_tip_elevation_m:.2f} m\n"
            f"Cantilever Mass:      Boom Steel: {self.report.boom_structural_steel_mass_tonnes:.1f} t | Flare Tip: {self.report.flare_tip_payload_mass_tonnes:.1f} t (Total W={self.report.total_cantilever_weight_kn:.0f} kN)\n"
            f"Governing Moment:     Root Overturning: {self.report.governing_root_moment_knm:.0f} kNm (Gravity + Wind Drag)\n"
            f"Kingpost Pivot Pins:  \u00d8{self.params.kingpost_pin_diameter_mm:.0f} mm Double Shear: {self.report.pin_double_shear_stress_mpa:.1f} MPa (allowable {self.report.pin_allowable_shear_stress_mpa:.1f} MPa, util={self.report.pin_shear_utilization:.2f})\n"
            f"Bottom Chords:        Max Comp P={self.report.max_chord_axial_compression_kn:.0f} kN, Capacity={self.report.chord_allowable_compressive_capacity_kn:.0f} kN (util={self.report.chord_axial_utilization:.2f}, \u03bb={self.report.chord_slenderness_ratio:.1f})\n"
            f"Cantilever Deflection:Tip Sag: {self.report.tip_vertical_sag_mm:.1f} mm vs Allowable {self.report.allowable_tip_sag_mm:.1f} mm (Status: {self.report.tip_deflection_status})\n"
            f"OVERALL STATUS:       {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Pin Util {self.report.pin_shear_utilization:.2f} | Chord Util {self.report.chord_axial_utilization:.2f}")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "OFFSHORE_FLARE_BOOM_S89", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.boom_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "OFFSHORE_FLARE_BOOM_S89", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.boom_applied.emit(data)
