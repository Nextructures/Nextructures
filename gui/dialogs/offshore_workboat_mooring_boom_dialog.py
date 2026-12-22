"""
gui/dialogs/offshore_workboat_mooring_boom_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore Topsides Cantilever Workboat Mooring Boom & Lazy-Guy Tieback Stanchion (Tekla S14 / Ctrl+Alt+Shift+F4).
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

from core.offshore_workboat_mooring_boom_engine import (
    OffshoreWorkboatMooringBoomParameters, OffshoreWorkboatMooringBoomEngine,
    OffshoreWorkboatMooringBoomReport, MooringBoomMountType
)


class OffshoreWorkboatMooringBoomPreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Offshore Workboat Mooring Boom & Lazy-Guy Rigging."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[OffshoreWorkboatMooringBoomParameters] = None
        self.report: Optional[OffshoreWorkboatMooringBoomReport] = None

    def update_data(self, params: OffshoreWorkboatMooringBoomParameters, report: OffshoreWorkboatMooringBoomReport):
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

        cx = 90.0
        cy = h * 0.65
        scale = min((w - 140) / (p.boom_length_mm * 1.05), (h - 100) / 4500.0)

        blen_px = p.boom_length_mm * scale
        bod_px = max(6.0, p.boom_pipe_od_mm * scale)
        elev_rad = math.radians(p.boom_elevation_angle_deg)
        tip_x = cx + blen_px * math.cos(elev_rad)
        tip_y = cy - blen_px * math.sin(elev_rad)

        # Topsides Cellar Deck / Column Structure (Left Wall & Floor)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawRect(QRectF(15, 60, 50, h - 100))
        # Cellar Deck Girder
        painter.drawRect(QRectF(15, cy - 80.0 * scale, 120.0 * scale, 80.0 * scale))

        # 1. Topsides Tieback Anchor Stanchion Post (Top Left)
        stanchion_x = 40.0
        stanchion_top_y = cy - 2200.0 * scale
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.5))
        painter.drawRect(QRectF(stanchion_x - 10, stanchion_top_y, 20, cy - stanchion_top_y - 80 * scale))

        # 2. Cellar Deck Root Gimbal Swivel Clevis Fork Hinge & Swivel Pin
        clevis_w_px = 35.0 * scale
        clevis_h_px = 30.0 * scale
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#0369a1"), 2.0))
        painter.drawRect(QRectF(cx - clevis_w_px, cy - clevis_h_px / 2.0, clevis_w_px, clevis_h_px))

        # Pivot pin
        pin_dia_px = max(6.0, p.root_pin_dia_mm * scale)
        painter.setBrush(QBrush(QColor("#38bdf8")))
        painter.setPen(QPen(QColor("#0284c7"), 1.0))
        painter.drawEllipse(QRectF(cx - pin_dia_px / 2.0, cy - pin_dia_px / 2.0, pin_dia_px, pin_dia_px))

        # 3. Main Cantilever Mooring Boom CHS Pipe
        painter.setPen(QPen(QColor("#f59e0b"), bod_px, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(cx, cy), QPointF(tip_x, tip_y))

        # 4. Outrigger Lazy-Guy Stay Wire Rope (From topsides stanchion to tip)
        wire_thk = max(2.0, p.stay_cable_dia_mm * scale * 0.4)
        painter.setPen(QPen(QColor("#cbd5e1"), wire_thk, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(stanchion_x, stanchion_top_y), QPointF(tip_x * 0.92, tip_y))

        # Turnbuckle Rigging Hardware
        tb_x = stanchion_x + (tip_x * 0.92 - stanchion_x) * 0.20
        tb_y = stanchion_top_y + (tip_y - stanchion_top_y) * 0.20
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#f8fafc"), 1.0))
        painter.drawRect(QRectF(tb_x - 12, tb_y - 6, 24, 12))

        # 5. Boom Tip Snatch Fairlead Sheave
        fs_dia_px = max(14.0, p.fairlead_sheave_dia_mm * scale)
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#b91c1c"), 1.8))
        painter.drawEllipse(QRectF(tip_x - fs_dia_px / 2.0, tip_y - fs_dia_px / 2.0, fs_dia_px, fs_dia_px))

        # Inner sheave groove
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawEllipse(QRectF(tip_x - fs_dia_px * 0.25, tip_y - fs_dia_px * 0.25, fs_dia_px * 0.5, fs_dia_px * 0.5))

        # Mooring Hawser Line Vector (Arrow extending downwards right)
        painter.setPen(QPen(QColor("#38bdf8"), 2.5))
        painter.drawLine(QPointF(tip_x, tip_y), QPointF(tip_x + 50, tip_y + 60))
        painter.setPen(QColor("#38bdf8"))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(int(tip_x + 10), int(tip_y + 75), f"{p.design_bollard_pull_kn:.0f} kN Mooring Line")

        # 6. Mooring Messenger Horn Cleat
        cleat_x = tip_x * 0.86
        cleat_y = tip_y - bod_px / 2.0 - 8
        painter.setPen(QPen(QColor("#e2e8f0"), 2.5))
        painter.drawLine(QPointF(cleat_x - 12, cleat_y), QPointF(cleat_x + 12, cleat_y))
        painter.drawLine(QPointF(cleat_x, cleat_y), QPointF(cleat_x, cleat_y + 8))

        # 7. Walkway Planking & Safety Grab Lifelines
        walk_y_offset = bod_px / 2.0 + 3
        p_walk_start = QPointF(cx + 20, cy - walk_y_offset)
        p_walk_end = QPointF(tip_x * 0.88, tip_y - walk_y_offset)
        painter.setPen(QPen(QColor("#475569"), 3.0))
        painter.drawLine(p_walk_start, p_walk_end)

        # Safety Grab Line
        hr_offset = walk_y_offset + 30.0 * scale
        p_hr_start = QPointF(cx + 20, cy - hr_offset)
        p_hr_end = QPointF(tip_x * 0.88, tip_y - hr_offset)
        painter.setPen(QPen(QColor("#eab308"), 1.5, Qt.PenStyle.DashDotLine))
        painter.drawLine(p_hr_start, p_hr_end)

        # 8. Storm Sea-Fastening Park Locking Cradle Clasp
        cradle_x = tip_x * 0.70
        cradle_y = tip_y + bod_px / 2.0 + 10
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#64748b"), 1.2))
        painter.drawRect(QRectF(cradle_x - 12, cradle_y, 24, 18))

        # Title & Info
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(20, 26, "Offshore Mooring Boom (Tekla S14)")
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 44, f"DNV-ST-N001 / OCIMF MEG4 | CHS {p.boom_pipe_od_mm:.1f}x{p.boom_pipe_thk_mm:.1f} | {p.mount_type.value}")

        # Status Badge Pill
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


class OffshoreWorkboatMooringBoomDialog(QDialog):
    """Configuration Dialog for Offshore Topsides Cantilever Workboat Mooring Boom (Tekla S14)."""
    applied = Signal(object)
    mooring_boom_applied = applied

    def __init__(self, initial_params: Optional[OffshoreWorkboatMooringBoomParameters] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Cantilever Workboat Mooring Boom & Lazy-Guy Tieback (Tekla S14)")
        self.resize(950, 580)
        self.params = initial_params or OffshoreWorkboatMooringBoomParameters()
        self.engine = OffshoreWorkboatMooringBoomEngine(self.params)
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

        # Tab 1: Boom Geometry & Outreach
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_type = QComboBox()
        for t in MooringBoomMountType:
            self.combo_type.addItem(t.value, t)
        form_geom.addRow("Boom Foundation Mounting:", self.combo_type)

        self.spin_boom_len = QDoubleSpinBox()
        self.spin_boom_len.setRange(4000.0, 16000.0)
        self.spin_boom_len.setSingleStep(500.0)
        self.spin_boom_len.setValue(self.params.boom_length_mm)
        self.spin_boom_len.setSuffix(" mm")
        form_geom.addRow("Boom Cantilever Reach:", self.spin_boom_len)

        self.spin_boom_od = QDoubleSpinBox()
        self.spin_boom_od.setRange(200.0, 600.0)
        self.spin_boom_od.setSingleStep(20.0)
        self.spin_boom_od.setValue(self.params.boom_pipe_od_mm)
        self.spin_boom_od.setSuffix(" mm")
        form_geom.addRow("Boom CHS Outer Dia:", self.spin_boom_od)

        self.spin_boom_thk = QDoubleSpinBox()
        self.spin_boom_thk.setRange(8.0, 40.0)
        self.spin_boom_thk.setSingleStep(1.0)
        self.spin_boom_thk.setValue(self.params.boom_pipe_thk_mm)
        self.spin_boom_thk.setSuffix(" mm")
        form_geom.addRow("Boom CHS Wall Thickness:", self.spin_boom_thk)

        self.spin_elev = QDoubleSpinBox()
        self.spin_elev.setRange(-15.0, 30.0)
        self.spin_elev.setSingleStep(1.0)
        self.spin_elev.setValue(self.params.boom_elevation_angle_deg)
        self.spin_elev.setSuffix(" \u00b0")
        form_geom.addRow("Elevation Angle:", self.spin_elev)

        self.spin_walkway_w = QDoubleSpinBox()
        self.spin_walkway_w.setRange(400.0, 1000.0)
        self.spin_walkway_w.setSingleStep(50.0)
        self.spin_walkway_w.setValue(self.params.walkway_width_mm)
        self.spin_walkway_w.setSuffix(" mm")
        form_geom.addRow("Inspection Walkway Width:", self.spin_walkway_w)

        tabs.addTab(tab_geom, "Boom & Outreach")

        # Tab 2: Guy Rigging & Root Gimbal
        tab_rigging = QWidget()
        form_rigging = QFormLayout(tab_rigging)

        self.spin_stay_dia = QDoubleSpinBox()
        self.spin_stay_dia.setRange(20.0, 64.0)
        self.spin_stay_dia.setSingleStep(2.0)
        self.spin_stay_dia.setValue(self.params.stay_cable_dia_mm)
        self.spin_stay_dia.setSuffix(" mm")
        form_rigging.addRow("Lazy-Guy Stay Wire Dia:", self.spin_stay_dia)

        self.spin_stay_spread = QDoubleSpinBox()
        self.spin_stay_spread.setRange(2000.0, 10000.0)
        self.spin_stay_spread.setSingleStep(500.0)
        self.spin_stay_spread.setValue(self.params.stay_anchor_spread_mm)
        self.spin_stay_spread.setSuffix(" mm")
        form_rigging.addRow("Stay Anchor Spread:", self.spin_stay_spread)

        self.spin_pin_dia = QDoubleSpinBox()
        self.spin_pin_dia.setRange(50.0, 180.0)
        self.spin_pin_dia.setSingleStep(5.0)
        self.spin_pin_dia.setValue(self.params.root_pin_dia_mm)
        self.spin_pin_dia.setSuffix(" mm")
        form_rigging.addRow("Root Swivel Pin Dia:", self.spin_pin_dia)

        self.spin_clevis_thk = QDoubleSpinBox()
        self.spin_clevis_thk.setRange(20.0, 90.0)
        self.spin_clevis_thk.setSingleStep(5.0)
        self.spin_clevis_thk.setValue(self.params.root_clevis_thk_mm)
        self.spin_clevis_thk.setSuffix(" mm")
        form_rigging.addRow("Clevis Cheek Thickness:", self.spin_clevis_thk)

        self.spin_sheave_dia = QDoubleSpinBox()
        self.spin_sheave_dia.setRange(200.0, 700.0)
        self.spin_sheave_dia.setSingleStep(25.0)
        self.spin_sheave_dia.setValue(self.params.fairlead_sheave_dia_mm)
        self.spin_sheave_dia.setSuffix(" mm")
        form_rigging.addRow("Tip Fairlead Sheave Dia:", self.spin_sheave_dia)

        tabs.addTab(tab_rigging, "Rigging & Gimbal")

        # Tab 3: Mooring Pull & Environment
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_bollard = QDoubleSpinBox()
        self.spin_bollard.setRange(50.0, 800.0)
        self.spin_bollard.setSingleStep(25.0)
        self.spin_bollard.setValue(self.params.design_bollard_pull_kn)
        self.spin_bollard.setSuffix(" kN")
        form_loads.addRow("Design Workboat Bollard Pull:", self.spin_bollard)

        tabs.addTab(tab_loads, "Mooring Loads")

        left_layout.addWidget(tabs)

        # Engineering Report Group
        grp_report = QGroupBox("DNV-ST-N001 / OCIMF MEG4 Verification")
        lay_rep = QGridLayout(grp_report)

        self.lbl_boom_stress = QLabel("-")
        self.lbl_stay_tension = QLabel("-")
        self.lbl_pin_shear = QLabel("-")
        self.lbl_bearing = QLabel("-")
        self.lbl_deflection = QLabel("-")

        lay_rep.addWidget(QLabel("Boom Combined Stress:"), 0, 0)
        lay_rep.addWidget(self.lbl_boom_stress, 0, 1)
        lay_rep.addWidget(QLabel("Lazy-Guy Stay Tension:"), 1, 0)
        lay_rep.addWidget(self.lbl_stay_tension, 1, 1)
        lay_rep.addWidget(QLabel("Swivel Pin Double Shear:"), 2, 0)
        lay_rep.addWidget(self.lbl_pin_shear, 2, 1)
        lay_rep.addWidget(QLabel("Root Clevis Bearing:"), 3, 0)
        lay_rep.addWidget(self.lbl_bearing, 3, 1)
        lay_rep.addWidget(QLabel("Boom Tip Deflection (SLS):"), 4, 0)
        lay_rep.addWidget(self.lbl_deflection, 4, 1)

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
        self.canvas = OffshoreWorkboatMooringBoomPreviewWidget(self)
        main_layout.addWidget(self.canvas, 2)

        # Wire inputs to live recalculation
        self.combo_type.currentIndexChanged.connect(self._update_calculation)
        self.spin_boom_len.valueChanged.connect(self._update_calculation)
        self.spin_boom_od.valueChanged.connect(self._update_calculation)
        self.spin_boom_thk.valueChanged.connect(self._update_calculation)
        self.spin_elev.valueChanged.connect(self._update_calculation)
        self.spin_walkway_w.valueChanged.connect(self._update_calculation)
        self.spin_stay_dia.valueChanged.connect(self._update_calculation)
        self.spin_stay_spread.valueChanged.connect(self._update_calculation)
        self.spin_pin_dia.valueChanged.connect(self._update_calculation)
        self.spin_clevis_thk.valueChanged.connect(self._update_calculation)
        self.spin_sheave_dia.valueChanged.connect(self._update_calculation)
        self.spin_bollard.valueChanged.connect(self._update_calculation)

    def _update_calculation(self):
        p = self.params
        p.mount_type = self.combo_type.currentData()
        p.boom_length_mm = self.spin_boom_len.value()
        p.boom_pipe_od_mm = self.spin_boom_od.value()
        p.boom_pipe_thk_mm = self.spin_boom_thk.value()
        p.boom_elevation_angle_deg = self.spin_elev.value()
        p.walkway_width_mm = self.spin_walkway_w.value()
        p.stay_cable_dia_mm = self.spin_stay_dia.value()
        p.stay_anchor_spread_mm = self.spin_stay_spread.value()
        p.root_pin_dia_mm = self.spin_pin_dia.value()
        p.root_clevis_thk_mm = self.spin_clevis_thk.value()
        p.fairlead_sheave_dia_mm = self.spin_sheave_dia.value()
        p.design_bollard_pull_kn = self.spin_bollard.value()

        self.engine.params = p
        self.current_report = self.engine.calculate()
        r = self.current_report

        self.lbl_boom_stress.setText(f"{r.boom_bending_stress_mpa:.1f} MPa (Util: {r.boom_stress_utilization:.3f})")
        self.lbl_stay_tension.setText(f"{r.stay_cable_tension_kn:.1f} kN (Util: {r.stay_cable_utilization:.3f})")
        self.lbl_pin_shear.setText(f"{r.root_pin_shear_stress_mpa:.1f} MPa (Util: {r.pin_shear_utilization:.3f})")
        self.lbl_bearing.setText(f"{r.clevis_bearing_stress_mpa:.1f} MPa (Util: {r.clevis_bearing_utilization:.3f})")
        self.lbl_deflection.setText(f"{r.boom_tip_deflection_mm:.1f} mm (Util: {r.deflection_utilization:.3f})")

        self.canvas.update_data(p, r)

    def _on_apply(self):
        self._update_calculation()
        self.applied.emit(self.params)
