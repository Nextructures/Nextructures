"""
gui/dialogs/subsea_acoustic_transponder_skid_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Pipeline Pre-Commissioning Acoustic Transponder Skid & Frame (Tekla 1024 / Ctrl+Alt+Shift+F1).
"""

from typing import Optional
import math
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPaintEvent
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QDoubleSpinBox, QSpinBox, QComboBox,
    QPushButton, QGroupBox, QFormLayout
)

from core.subsea_acoustic_transponder_skid_engine import (
    SubseaAcousticTransponderSkidParameters, SubseaAcousticTransponderSkidEngine,
    SubseaAcousticTransponderSkidReport, TransponderFrameType
)


class SubseaAcousticTransponderSkidPreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Subsea Acoustic Transponder Skid & Frame."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[SubseaAcousticTransponderSkidParameters] = None
        self.report: Optional[SubseaAcousticTransponderSkidReport] = None

    def update_data(self, params: SubseaAcousticTransponderSkidParameters, report: SubseaAcousticTransponderSkidReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Dark modern CAD theme background
        painter.fillRect(0, 0, w, h, QColor("#0f172a"))

        # Grid lines
        painter.setPen(QPen(QColor("#1e293b"), 1.0, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        if not self.params or not self.report:
            painter.setPen(QColor("#94a3b8"))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, "No Parameters Loaded")
            return

        p = self.params
        r = self.report

        cx = w * 0.50
        cy = h * 0.70
        scale = min((w - 90) / (p.skid_width_mm * 1.35), (h - 100) / (p.skid_height_mm * 1.45))

        fw_px = p.skid_width_mm * scale
        fh_px = p.skid_height_mm * scale
        c_dia_px = p.transponder_canister_dia_mm * scale
        c_len_px = p.transponder_length_mm * scale
        pad_size_px = p.mudmat_pad_size_mm * scale

        # Seabed Mudline (Dashed Line)
        painter.setPen(QPen(QColor("#78716c"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(int(cx - fw_px * 0.8), int(cy), int(cx + fw_px * 0.8), int(cy))
        painter.setPen(QColor("#a8a29e"))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(int(cx + fw_px * 0.55), int(cy - 6), "Seabed Mudline")

        # 1. Seabed Mudmat Plates (Corner Footprint Pads)
        pad_h_px = max(6.0, 15.0 * scale)
        left_foot_x = cx - fw_px / 2.0
        right_foot_x = cx + fw_px / 2.0

        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawRect(QRectF(left_foot_x - pad_size_px / 2.0, cy - pad_h_px, pad_size_px, pad_h_px))
        painter.drawRect(QRectF(right_foot_x - pad_size_px / 2.0, cy - pad_h_px, pad_size_px, pad_h_px))

        # 2. Tubular Frame Legs (Pyramid Frame)
        apex_y = cy - fh_px
        top_w_px = fw_px * 0.35
        left_top_x = cx - top_w_px / 2.0
        right_top_x = cx + top_w_px / 2.0

        painter.setPen(QPen(QColor("#38bdf8"), max(3.0, p.leg_outer_dia_mm * scale * 0.5)))
        painter.drawLine(QPointF(left_foot_x, cy - pad_h_px), QPointF(left_top_x, apex_y))
        painter.drawLine(QPointF(right_foot_x, cy - pad_h_px), QPointF(right_top_x, apex_y))

        # Bottom horizontal tie bracings
        painter.setPen(QPen(QColor("#0ea5e9"), 2.0))
        painter.drawLine(QPointF(left_foot_x, cy - pad_h_px - 8), QPointF(right_foot_x, cy - pad_h_px - 8))
        # Top collar cradle ring
        painter.drawLine(QPointF(left_top_x, apex_y), QPointF(right_top_x, apex_y))

        # Diagonal K-bracings
        mid_y = cy - fh_px * 0.45
        painter.setPen(QPen(QColor("#0284c7"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(left_foot_x, cy - pad_h_px), QPointF(cx, mid_y))
        painter.drawLine(QPointF(right_foot_x, cy - pad_h_px), QPointF(cx, mid_y))

        # 3. Central Acoustic Transponder Canister (USBL Transceiver Body)
        c_top_y = apex_y - c_len_px * 0.35
        canister_rect = QRectF(cx - c_dia_px / 2.0, c_top_y, c_dia_px, c_len_px)
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.setPen(QPen(QColor("#ca8a04"), 2.0))
        painter.drawRoundedRect(canister_rect, 6.0, 6.0)

        # Transponder Acoustic Transducer Head (Dome at top)
        head_rect = QRectF(cx - c_dia_px * 0.45, c_top_y - 20.0 * scale, c_dia_px * 0.90, 20.0 * scale)
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#facc15"), 1.5))
        painter.drawChord(head_rect, 0, 180 * 16)

        # 4. Clamping Collar & Elastomeric Isolation Mounts
        collar_h_px = 120.0 * scale
        collar_rect = QRectF(cx - (c_dia_px + 14.0 * scale) / 2.0, apex_y - collar_h_px / 2.0, c_dia_px + 14.0 * scale, collar_h_px)
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#b91c1c"), 1.5))
        painter.drawRect(collar_rect)

        # 5. ROV Manipulator Grab Rail Handles (Yellow grab bars)
        grab_h_px = fh_px * 0.65
        grab_w_px = fw_px * 0.70
        painter.setPen(QPen(QColor("#f59e0b"), max(2.5, p.rov_grab_bar_dia_mm * scale * 0.6)))
        painter.drawRoundedRect(QRectF(cx - grab_w_px / 2.0, cy - grab_h_px - pad_h_px, grab_w_px, grab_h_px), 8.0, 8.0)

        # 6. Sacrificial Zinc Anodes
        anode_w_px = 30.0 * scale
        anode_h_px = 12.0 * scale
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.0))
        painter.drawRect(QRectF(left_foot_x + 10.0, cy - pad_h_px - anode_h_px - 4, anode_w_px, anode_h_px))
        painter.drawRect(QRectF(right_foot_x - 10.0 - anode_w_px, cy - pad_h_px - anode_h_px - 4, anode_w_px, anode_h_px))

        # Title & Standards Info Header
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(20, 26, "Subsea Acoustic Transponder Skid (Tekla 1024)")
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 44, f"DNV-ST-F101 / IMCA S 015 | {p.steel_grade}")

        # Live Engineering Status Badge Pill
        badge_bg = QColor("#059669") if r.status == "PASS" else QColor("#dc2626")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 185, 18, 170, 42), 6, 6)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 185, 20, 170, 22), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#cbd5e1"))
        painter.drawText(QRectF(w - 185, 42, 170, 18), Qt.AlignmentFlag.AlignCenter, r.governing_mode)


class SubseaAcousticTransponderSkidDialog(QDialog):
    """Configuration Dialog for Subsea Acoustic Transponder Skid & Frame (Tekla 1024)."""
    applied = Signal(object)
    transponder_skid_applied = applied

    def __init__(self, initial_params: Optional[SubseaAcousticTransponderSkidParameters] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Acoustic Transponder Skid & Frame (Tekla 1024)")
        self.resize(940, 570)
        self.params = initial_params or SubseaAcousticTransponderSkidParameters()
        self.engine = SubseaAcousticTransponderSkidEngine(self.params)
        self.current_report = self.engine.calculate()

        self._setup_ui()
        self.preview = self.canvas
        self._on_values_changed = self._update_calculation
        self._on_apply_clicked = self._on_apply
        self._update_calculation()

    @property
    def report(self):
        return self.current_report

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        # Left Column: Inputs & Controls
        left_layout = QVBoxLayout()
        tabs = QTabWidget()

        # Tab 1: Skid Footprint & Mudmats
        tab_frame = QWidget()
        form_frame = QFormLayout(tab_frame)

        self.combo_type = QComboBox()
        for t in TransponderFrameType:
            self.combo_type.addItem(t.value, t)
        form_frame.addRow("Frame Architecture:", self.combo_type)

        self.spin_skid_len = QDoubleSpinBox()
        self.spin_skid_len.setRange(800.0, 4000.0)
        self.spin_skid_len.setSingleStep(50.0)
        self.spin_skid_len.setValue(self.params.skid_length_mm)
        self.spin_skid_len.setSuffix(" mm")
        form_frame.addRow("Skid Footprint Length:", self.spin_skid_len)

        self.spin_skid_w = QDoubleSpinBox()
        self.spin_skid_w.setRange(800.0, 4000.0)
        self.spin_skid_w.setSingleStep(50.0)
        self.spin_skid_w.setValue(self.params.skid_width_mm)
        self.spin_skid_w.setSuffix(" mm")
        form_frame.addRow("Skid Footprint Width:", self.spin_skid_w)

        self.spin_skid_h = QDoubleSpinBox()
        self.spin_skid_h.setRange(800.0, 4000.0)
        self.spin_skid_h.setSingleStep(50.0)
        self.spin_skid_h.setValue(self.params.skid_height_mm)
        self.spin_skid_h.setSuffix(" mm")
        form_frame.addRow("Overall Skid Height:", self.spin_skid_h)

        self.spin_mudmat_size = QDoubleSpinBox()
        self.spin_mudmat_size.setRange(200.0, 1200.0)
        self.spin_mudmat_size.setSingleStep(25.0)
        self.spin_mudmat_size.setValue(self.params.mudmat_pad_size_mm)
        self.spin_mudmat_size.setSuffix(" mm")
        form_frame.addRow("Corner Mudmat Pad Size:", self.spin_mudmat_size)

        self.spin_leg_od = QDoubleSpinBox()
        self.spin_leg_od.setRange(40.0, 219.1)
        self.spin_leg_od.setSingleStep(5.0)
        self.spin_leg_od.setValue(self.params.leg_outer_dia_mm)
        self.spin_leg_od.setSuffix(" mm")
        form_frame.addRow("Frame Leg Pipe OD:", self.spin_leg_od)

        self.spin_leg_thk = QDoubleSpinBox()
        self.spin_leg_thk.setRange(3.0, 25.0)
        self.spin_leg_thk.setSingleStep(0.5)
        self.spin_leg_thk.setValue(self.params.leg_thk_mm)
        self.spin_leg_thk.setSuffix(" mm")
        form_frame.addRow("Leg Pipe Thickness:", self.spin_leg_thk)

        tabs.addTab(tab_frame, "Skid & Mudmats")

        # Tab 2: Transponder Canister & Collar
        tab_canister = QWidget()
        form_canister = QFormLayout(tab_canister)

        self.spin_canister_od = QDoubleSpinBox()
        self.spin_canister_od.setRange(120.0, 450.0)
        self.spin_canister_od.setSingleStep(10.0)
        self.spin_canister_od.setValue(self.params.transponder_canister_dia_mm)
        self.spin_canister_od.setSuffix(" mm")
        form_canister.addRow("Canister Outer Dia:", self.spin_canister_od)

        self.spin_canister_len = QDoubleSpinBox()
        self.spin_canister_len.setRange(500.0, 2500.0)
        self.spin_canister_len.setSingleStep(50.0)
        self.spin_canister_len.setValue(self.params.transponder_length_mm)
        self.spin_canister_len.setSuffix(" mm")
        form_canister.addRow("Canister Length:", self.spin_canister_len)

        self.spin_canister_mass = QDoubleSpinBox()
        self.spin_canister_mass.setRange(10.0, 300.0)
        self.spin_canister_mass.setSingleStep(5.0)
        self.spin_canister_mass.setValue(self.params.transponder_mass_dry_kg)
        self.spin_canister_mass.setSuffix(" kg")
        form_canister.addRow("Transponder Dry Mass:", self.spin_canister_mass)

        self.spin_grab_dia = QDoubleSpinBox()
        self.spin_grab_dia.setRange(30.0, 75.0)
        self.spin_grab_dia.setSingleStep(2.0)
        self.spin_grab_dia.setValue(self.params.rov_grab_bar_dia_mm)
        self.spin_grab_dia.setSuffix(" mm")
        form_canister.addRow("ROV Grab Rail OD:", self.spin_grab_dia)

        tabs.addTab(tab_canister, "Transponder Canister")

        # Tab 3: Soil & Hydrodynamics
        tab_env = QWidget()
        form_env = QFormLayout(tab_env)

        self.spin_soil_su = QDoubleSpinBox()
        self.spin_soil_su.setRange(3.0, 150.0)
        self.spin_soil_su.setSingleStep(1.0)
        self.spin_soil_su.setValue(self.params.seabed_shear_strength_su_kpa)
        self.spin_soil_su.setSuffix(" kPa")
        form_env.addRow("Seafloor Undrained Su:", self.spin_soil_su)

        self.spin_current = QDoubleSpinBox()
        self.spin_current.setRange(0.1, 4.0)
        self.spin_current.setSingleStep(0.1)
        self.spin_current.setValue(self.params.current_velocity_m_s)
        self.spin_current.setSuffix(" m/s")
        form_env.addRow("Seabed Current Speed:", self.spin_current)

        tabs.addTab(tab_env, "Soil & Hydrodynamics")

        left_layout.addWidget(tabs)

        # Engineering Report Group
        grp_report = QGroupBox("DNV-ST-F101 / IMCA S 015 Verification")
        lay_rep = QGridLayout(grp_report)

        self.lbl_bearing = QLabel("-")
        self.lbl_clamp = QLabel("-")
        self.lbl_leg_stress = QLabel("-")
        self.lbl_drag = QLabel("-")
        self.lbl_sliding = QLabel("-")

        lay_rep.addWidget(QLabel("Seabed Soil Bearing:"), 0, 0)
        lay_rep.addWidget(self.lbl_bearing, 0, 1)
        lay_rep.addWidget(QLabel("Collar Clamp Grip:"), 1, 0)
        lay_rep.addWidget(self.lbl_clamp, 1, 1)
        lay_rep.addWidget(QLabel("Leg Combined Stress:"), 2, 0)
        lay_rep.addWidget(self.lbl_leg_stress, 2, 1)
        lay_rep.addWidget(QLabel("Hydrodynamic Drag:"), 3, 0)
        lay_rep.addWidget(self.lbl_drag, 3, 1)
        lay_rep.addWidget(QLabel("Seabed Sliding Check:"), 4, 0)
        lay_rep.addWidget(self.lbl_sliding, 4, 1)

        left_layout.addWidget(grp_report)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_apply = QPushButton("Apply to Model")
        btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        btn_apply.clicked.connect(self._on_apply)
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(btn_apply)
        btn_layout.addWidget(btn_close)
        left_layout.addLayout(btn_layout)

        main_layout.addLayout(left_layout, 1)

        # Right Column: Live 2D CAD Canvas
        self.canvas = SubseaAcousticTransponderSkidPreviewWidget(self)
        main_layout.addWidget(self.canvas, 2)

        # Wire inputs to live recalculation
        self.combo_type.currentIndexChanged.connect(self._update_calculation)
        self.spin_skid_len.valueChanged.connect(self._update_calculation)
        self.spin_skid_w.valueChanged.connect(self._update_calculation)
        self.spin_skid_h.valueChanged.connect(self._update_calculation)
        self.spin_mudmat_size.valueChanged.connect(self._update_calculation)
        self.spin_leg_od.valueChanged.connect(self._update_calculation)
        self.spin_leg_thk.valueChanged.connect(self._update_calculation)
        self.spin_canister_od.valueChanged.connect(self._update_calculation)
        self.spin_canister_len.valueChanged.connect(self._update_calculation)
        self.spin_canister_mass.valueChanged.connect(self._update_calculation)
        self.spin_grab_dia.valueChanged.connect(self._update_calculation)
        self.spin_soil_su.valueChanged.connect(self._update_calculation)
        self.spin_current.valueChanged.connect(self._update_calculation)

    def _update_calculation(self):
        p = self.params
        p.frame_type = self.combo_type.currentData()
        p.skid_length_mm = self.spin_skid_len.value()
        p.skid_width_mm = self.spin_skid_w.value()
        p.skid_height_mm = self.spin_skid_h.value()
        p.mudmat_pad_size_mm = self.spin_mudmat_size.value()
        p.leg_outer_dia_mm = self.spin_leg_od.value()
        p.leg_thk_mm = self.spin_leg_thk.value()
        p.transponder_canister_dia_mm = self.spin_canister_od.value()
        p.transponder_length_mm = self.spin_canister_len.value()
        p.transponder_mass_dry_kg = self.spin_canister_mass.value()
        p.rov_grab_bar_dia_mm = self.spin_grab_dia.value()
        p.seabed_shear_strength_su_kpa = self.spin_soil_su.value()
        p.current_velocity_m_s = self.spin_current.value()

        self.engine.params = p
        self.current_report = self.engine.calculate()
        r = self.current_report

        self.lbl_bearing.setText(f"{r.seabed_bearing_pressure_kpa:.2f} kPa (Util: {r.bearing_utilization:.3f})")
        self.lbl_clamp.setText(f"{r.clamp_grip_capacity_kn:.1f} kN (Util: {r.clamp_grip_utilization:.3f})")
        self.lbl_leg_stress.setText(f"{r.leg_combined_stress_mpa:.1f} MPa (Util: {r.leg_stress_utilization:.3f})")
        self.lbl_drag.setText(f"{r.hydrodynamic_drag_kn:.2f} kN")
        self.lbl_sliding.setText(f"{r.sliding_resistance_kn:.2f} kN (Util: {r.sliding_utilization:.3f})")

        self.canvas.update_data(p, r)

    def _on_apply(self):
        self._update_calculation()
        self.applied.emit(self.params)
