"""
gui/dialogs/subsea_rov_rotary_actuator_bucket_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Flowline ROV Direct-Drive Rotary Valve Actuator Interface Receptacle (Tekla 1023 / Ctrl+Alt+Shift+F3).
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

from core.subsea_rov_rotary_actuator_bucket_engine import (
    SubseaRovRotaryActuatorBucketParameters, SubseaRovRotaryActuatorBucketEngine,
    SubseaRovRotaryActuatorBucketReport, RovInterfaceClass
)


class SubseaRovRotaryActuatorBucketPreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Subsea ROV Rotary Actuator Interface Receptacle."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[SubseaRovRotaryActuatorBucketParameters] = None
        self.report: Optional[SubseaRovRotaryActuatorBucketReport] = None

    def update_data(self, params: SubseaRovRotaryActuatorBucketParameters, report: SubseaRovRotaryActuatorBucketReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Canvas background (dark modern CAD theme)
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

        cx = w * 0.45
        cy = h * 0.52
        scale = min((w - 90) / (p.funnel_length_mm * 1.55), (h - 90) / (p.funnel_outer_dia_mm * 1.55))

        flen_px = p.funnel_length_mm * scale
        fod_px = p.funnel_outer_dia_mm * scale
        stem_dia_px = max(6.0, p.drive_stem_dia_mm * scale)
        stem_len_px = p.drive_stem_length_mm * scale
        flange_dia_px = p.mounting_flange_dia_mm * scale
        flange_thk_px = max(6.0, p.mounting_flange_thk_mm * scale)

        # Centerline
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx - flen_px * 0.7), int(cy), int(cx + flen_px * 0.8), int(cy))

        # 1. Rear Mounting Flange (Leftmost)
        flange_x = cx - flen_px * 0.50
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#0369a1"), 2.0))
        painter.drawRect(QRectF(flange_x - flange_thk_px, cy - flange_dia_px / 2.0, flange_thk_px, flange_dia_px))

        # 2. Cylindrical Tool Alignment Barrel
        barrel_len_px = flen_px * 0.45
        barrel_dia_px = fod_px * 0.78
        painter.setBrush(QBrush(QColor("#0ea5e9")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.8))
        painter.drawRect(QRectF(flange_x, cy - barrel_dia_px / 2.0, barrel_len_px, barrel_dia_px))

        # 3. Conical Tool Entry Guide Funnel Bucket (Expanding outwards to the right)
        cone_len_px = flen_px * 0.55
        p1 = QPointF(flange_x + barrel_len_px, cy - barrel_dia_px / 2.0)
        p2 = QPointF(flange_x + barrel_len_px + cone_len_px, cy - fod_px / 2.0)
        p3 = QPointF(flange_x + barrel_len_px + cone_len_px, cy + fod_px / 2.0)
        p4 = QPointF(flange_x + barrel_len_px, cy + barrel_dia_px / 2.0)

        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#d97706"), 2.0))
        painter.drawPolygon([p1, p2, p3, p4])

        # 4. Central Splined Drive Shaft Stem
        stem_start_x = flange_x - flange_thk_px * 0.5
        painter.setBrush(QBrush(QColor("#38bdf8")))
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        painter.drawRect(QRectF(stem_start_x, cy - stem_dia_px / 2.0, stem_len_px, stem_dia_px))

        # 5. Internal Dual Torque Reaction Latch Keys (Dogs)
        key_w_px = p.torque_reaction_key_width_mm * scale
        key_d_px = p.torque_reaction_key_depth_mm * scale
        key_x = flange_x + barrel_len_px * 0.40
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#b91c1c"), 1.5))
        # Top reaction dog
        painter.drawRect(QRectF(key_x, cy - barrel_dia_px / 2.0, key_w_px, key_d_px))
        # Bottom reaction dog
        painter.drawRect(QRectF(key_x, cy + barrel_dia_px / 2.0 - key_d_px, key_w_px, key_d_px))

        # 6. Mechanical Position Indicator Dial & Arrow
        dial_dia_px = barrel_dia_px * 0.70
        dial_x = flange_x + barrel_len_px + cone_len_px * 0.15
        painter.setBrush(QBrush(QColor("#f8fafc")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.0))
        painter.drawEllipse(QRectF(dial_x, cy - dial_dia_px / 2.0, 16.0 * scale, dial_dia_px))

        # Fluorescent indicator arrow
        painter.setPen(QPen(QColor("#22c55e"), 3.0))
        painter.drawLine(QPointF(dial_x + 8.0 * scale, cy), QPointF(dial_x + 8.0 * scale, cy - dial_dia_px * 0.35))

        # 7. ROV Manipulator Grab Bar Handles (Dual Sides)
        handle_len_px = 350.0 * scale
        handle_dia_px = max(4.0, 38.1 * scale)
        painter.setPen(QPen(QColor("#eab308"), handle_dia_px))
        # Top handle
        painter.drawLine(QPointF(flange_x + barrel_len_px * 0.2, cy - fod_px * 0.65),
                         QPointF(flange_x + barrel_len_px * 0.2 + handle_len_px, cy - fod_px * 0.65))
        # Bottom handle
        painter.drawLine(QPointF(flange_x + barrel_len_px * 0.2, cy + fod_px * 0.65),
                         QPointF(flange_x + barrel_len_px * 0.2 + handle_len_px, cy + fod_px * 0.65))

        # 8. Sacrificial Zinc Anode Ring
        anode_w_px = 45.0 * scale
        anode_h_px = fod_px * 0.12
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.0))
        painter.drawRect(QRectF(flange_x + barrel_len_px + cone_len_px - anode_w_px, cy - fod_px / 2.0 - anode_h_px, anode_w_px, anode_h_px))

        # Title & Standards Info Header
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(20, 26, "Subsea ROV Rotary Actuator Receptacle (Tekla 1023)")
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 44, f"API 17D / ISO 13628-8 | {p.interface_class.value}")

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


class SubseaRovRotaryActuatorBucketDialog(QDialog):
    """Configuration Dialog for Subsea ROV Direct-Drive Rotary Valve Actuator Bucket (Tekla 1023)."""
    applied = Signal(object)
    rov_actuator_bucket_applied = applied

    def __init__(self, initial_params: Optional[SubseaRovRotaryActuatorBucketParameters] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Flowline ROV Direct-Drive Rotary Valve Actuator Bucket (Tekla 1023)")
        self.resize(950, 580)
        self.params = initial_params or SubseaRovRotaryActuatorBucketParameters()
        self.engine = SubseaRovRotaryActuatorBucketEngine(self.params)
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

        # Tab 1: Funnel & Alignment Bucket
        tab_funnel = QWidget()
        form_funnel = QFormLayout(tab_funnel)

        self.combo_class = QComboBox()
        for c in RovInterfaceClass:
            self.combo_class.addItem(c.value, c)
        form_funnel.addRow("Interface Standard:", self.combo_class)

        self.spin_funnel_od = QDoubleSpinBox()
        self.spin_funnel_od.setRange(250.0, 600.0)
        self.spin_funnel_od.setSingleStep(10.0)
        self.spin_funnel_od.setValue(self.params.funnel_outer_dia_mm)
        self.spin_funnel_od.setSuffix(" mm")
        form_funnel.addRow("Funnel Outer Diameter:", self.spin_funnel_od)

        self.spin_funnel_len = QDoubleSpinBox()
        self.spin_funnel_len.setRange(250.0, 800.0)
        self.spin_funnel_len.setSingleStep(20.0)
        self.spin_funnel_len.setValue(self.params.funnel_length_mm)
        self.spin_funnel_len.setSuffix(" mm")
        form_funnel.addRow("Bucket Axial Length:", self.spin_funnel_len)

        self.spin_funnel_thk = QDoubleSpinBox()
        self.spin_funnel_thk.setRange(6.0, 30.0)
        self.spin_funnel_thk.setSingleStep(1.0)
        self.spin_funnel_thk.setValue(self.params.funnel_thk_mm)
        self.spin_funnel_thk.setSuffix(" mm")
        form_funnel.addRow("Funnel Shell Thickness:", self.spin_funnel_thk)

        self.spin_push_pull = QDoubleSpinBox()
        self.spin_push_pull.setRange(1.0, 20.0)
        self.spin_push_pull.setSingleStep(0.5)
        self.spin_push_pull.setValue(self.params.rov_arm_push_pull_force_kn)
        self.spin_push_pull.setSuffix(" kN")
        form_funnel.addRow("ROV Arm Push/Pull:", self.spin_push_pull)

        tabs.addTab(tab_funnel, "Funnel & Alignment")

        # Tab 2: Drive Stem & Torque Keys
        tab_stem = QWidget()
        form_stem = QFormLayout(tab_stem)

        self.spin_stem_dia = QDoubleSpinBox()
        self.spin_stem_dia.setRange(25.0, 75.0)
        self.spin_stem_dia.setSingleStep(1.0)
        self.spin_stem_dia.setValue(self.params.drive_stem_dia_mm)
        self.spin_stem_dia.setSuffix(" mm")
        form_stem.addRow("Drive Stem Diameter:", self.spin_stem_dia)

        self.spin_stem_len = QDoubleSpinBox()
        self.spin_stem_len.setRange(150.0, 500.0)
        self.spin_stem_len.setSingleStep(10.0)
        self.spin_stem_len.setValue(self.params.drive_stem_length_mm)
        self.spin_stem_len.setSuffix(" mm")
        form_stem.addRow("Drive Stem Length:", self.spin_stem_len)

        self.spin_torque = QDoubleSpinBox()
        self.spin_torque.setRange(500.0, 10000.0)
        self.spin_torque.setSingleStep(100.0)
        self.spin_torque.setValue(self.params.max_breakout_torque_nm)
        self.spin_torque.setSuffix(" N.m")
        form_stem.addRow("Max Breakout Torque:", self.spin_torque)

        self.spin_key_w = QDoubleSpinBox()
        self.spin_key_w.setRange(20.0, 60.0)
        self.spin_key_w.setSingleStep(2.0)
        self.spin_key_w.setValue(self.params.torque_reaction_key_width_mm)
        self.spin_key_w.setSuffix(" mm")
        form_stem.addRow("Reaction Key Width:", self.spin_key_w)

        self.spin_key_d = QDoubleSpinBox()
        self.spin_key_d.setRange(15.0, 50.0)
        self.spin_key_d.setSingleStep(2.0)
        self.spin_key_d.setValue(self.params.torque_reaction_key_depth_mm)
        self.spin_key_d.setSuffix(" mm")
        form_stem.addRow("Reaction Key Depth:", self.spin_key_d)

        self.spin_key_pcd = QDoubleSpinBox()
        self.spin_key_pcd.setRange(180.0, 450.0)
        self.spin_key_pcd.setSingleStep(10.0)
        self.spin_key_pcd.setValue(self.params.torque_reaction_pcd_mm)
        self.spin_key_pcd.setSuffix(" mm")
        form_stem.addRow("Reaction Key PCD:", self.spin_key_pcd)

        tabs.addTab(tab_stem, "Stem & Torque Keys")

        # Tab 3: Mounting Flange & Bolts
        tab_flange = QWidget()
        form_flange = QFormLayout(tab_flange)

        self.spin_flange_dia = QDoubleSpinBox()
        self.spin_flange_dia.setRange(300.0, 700.0)
        self.spin_flange_dia.setSingleStep(20.0)
        self.spin_flange_dia.setValue(self.params.mounting_flange_dia_mm)
        self.spin_flange_dia.setSuffix(" mm")
        form_flange.addRow("Mounting Flange Dia:", self.spin_flange_dia)

        self.spin_flange_thk = QDoubleSpinBox()
        self.spin_flange_thk.setRange(15.0, 60.0)
        self.spin_flange_thk.setSingleStep(2.0)
        self.spin_flange_thk.setValue(self.params.mounting_flange_thk_mm)
        self.spin_flange_thk.setSuffix(" mm")
        form_flange.addRow("Flange Thickness:", self.spin_flange_thk)

        self.spin_bolt_count = QSpinBox()
        self.spin_bolt_count.setRange(4, 24)
        self.spin_bolt_count.setSingleStep(2)
        self.spin_bolt_count.setValue(self.params.mounting_bolt_count)
        form_flange.addRow("Mounting Bolt Count:", self.spin_bolt_count)

        self.spin_bolt_pcd = QDoubleSpinBox()
        self.spin_bolt_pcd.setRange(220.0, 600.0)
        self.spin_bolt_pcd.setSingleStep(10.0)
        self.spin_bolt_pcd.setValue(self.params.mounting_bolt_pcd_mm)
        self.spin_bolt_pcd.setSuffix(" mm")
        form_flange.addRow("Bolt Circle PCD:", self.spin_bolt_pcd)

        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(12.0, 36.0)
        self.spin_bolt_dia.setSingleStep(2.0)
        self.spin_bolt_dia.setValue(self.params.mounting_bolt_dia_mm)
        self.spin_bolt_dia.setSuffix(" mm")
        form_flange.addRow("Bolt Diameter (M):", self.spin_bolt_dia)

        tabs.addTab(tab_flange, "Mounting Baseplate")

        left_layout.addWidget(tabs)

        # Engineering Report Group
        grp_report = QGroupBox("API 17D / API RP 17H Class 4 Verification")
        lay_rep = QGridLayout(grp_report)

        self.lbl_stem_shear = QLabel("-")
        self.lbl_key_shear = QLabel("-")
        self.lbl_key_bearing = QLabel("-")
        self.lbl_bolt_shear = QLabel("-")
        self.lbl_funnel_hoop = QLabel("-")

        lay_rep.addWidget(QLabel("Drive Stem Torsional Shear:"), 0, 0)
        lay_rep.addWidget(self.lbl_stem_shear, 0, 1)
        lay_rep.addWidget(QLabel("Reaction Key Shear:"), 1, 0)
        lay_rep.addWidget(self.lbl_key_shear, 1, 1)
        lay_rep.addWidget(QLabel("Reaction Key Bearing:"), 2, 0)
        lay_rep.addWidget(self.lbl_key_bearing, 2, 1)
        lay_rep.addWidget(QLabel("Flange Bolt Shear:"), 3, 0)
        lay_rep.addWidget(self.lbl_bolt_shear, 3, 1)
        lay_rep.addWidget(QLabel("Conical Bucket Hoop:"), 4, 0)
        lay_rep.addWidget(self.lbl_funnel_hoop, 4, 1)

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
        self.canvas = SubseaRovRotaryActuatorBucketPreviewWidget(self)
        main_layout.addWidget(self.canvas, 2)

        # Wire inputs to live recalculation
        self.combo_class.currentIndexChanged.connect(self._update_calculation)
        self.spin_funnel_od.valueChanged.connect(self._update_calculation)
        self.spin_funnel_len.valueChanged.connect(self._update_calculation)
        self.spin_funnel_thk.valueChanged.connect(self._update_calculation)
        self.spin_push_pull.valueChanged.connect(self._update_calculation)
        self.spin_stem_dia.valueChanged.connect(self._update_calculation)
        self.spin_stem_len.valueChanged.connect(self._update_calculation)
        self.spin_torque.valueChanged.connect(self._update_calculation)
        self.spin_key_w.valueChanged.connect(self._update_calculation)
        self.spin_key_d.valueChanged.connect(self._update_calculation)
        self.spin_key_pcd.valueChanged.connect(self._update_calculation)
        self.spin_flange_dia.valueChanged.connect(self._update_calculation)
        self.spin_flange_thk.valueChanged.connect(self._update_calculation)
        self.spin_bolt_count.valueChanged.connect(self._update_calculation)
        self.spin_bolt_pcd.valueChanged.connect(self._update_calculation)
        self.spin_bolt_dia.valueChanged.connect(self._update_calculation)

    def _update_calculation(self):
        p = self.params
        p.interface_class = self.combo_class.currentData()
        p.funnel_outer_dia_mm = self.spin_funnel_od.value()
        p.funnel_length_mm = self.spin_funnel_len.value()
        p.funnel_thk_mm = self.spin_funnel_thk.value()
        p.rov_arm_push_pull_force_kn = self.spin_push_pull.value()
        p.drive_stem_dia_mm = self.spin_stem_dia.value()
        p.drive_stem_length_mm = self.spin_stem_len.value()
        p.max_breakout_torque_nm = self.spin_torque.value()
        p.torque_reaction_key_width_mm = self.spin_key_w.value()
        p.torque_reaction_key_depth_mm = self.spin_key_d.value()
        p.torque_reaction_pcd_mm = self.spin_key_pcd.value()
        p.mounting_flange_dia_mm = self.spin_flange_dia.value()
        p.mounting_flange_thk_mm = self.spin_flange_thk.value()
        p.mounting_bolt_count = self.spin_bolt_count.value()
        p.mounting_bolt_pcd_mm = self.spin_bolt_pcd.value()
        p.mounting_bolt_dia_mm = self.spin_bolt_dia.value()

        self.engine.params = p
        self.current_report = self.engine.calculate()
        r = self.current_report

        self.lbl_stem_shear.setText(f"{r.drive_stem_torsion_shear_mpa:.1f} MPa (Util: {r.stem_torsion_utilization:.3f})")
        self.lbl_key_shear.setText(f"{r.reaction_key_shear_stress_mpa:.1f} MPa (Util: {r.key_shear_utilization:.3f})")
        self.lbl_key_bearing.setText(f"{r.reaction_key_bearing_stress_mpa:.1f} MPa (Util: {r.key_bearing_utilization:.3f})")
        self.lbl_bolt_shear.setText(f"{r.flange_bolt_shear_stress_mpa:.1f} MPa (Util: {r.bolt_shear_utilization:.3f})")
        self.lbl_funnel_hoop.setText(f"{r.funnel_hoop_stress_mpa:.1f} MPa (Util: {r.funnel_hoop_utilization:.3f})")

        self.canvas.update_data(p, r)

    def _on_apply(self):
        self._update_calculation()
        self.applied.emit(self.params)
