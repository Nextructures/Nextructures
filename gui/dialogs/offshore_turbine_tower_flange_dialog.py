"""
gui/dialogs/offshore_turbine_tower_flange_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore WTG Tower Base Segmented L-Flange & Pre-Stressed Stud Connection (Tekla S17 / Ctrl+Shift+F10).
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

from core.offshore_turbine_tower_flange_engine import (
    OffshoreTurbineTowerFlangeParameters, OffshoreTurbineTowerFlangeEngine,
    OffshoreTurbineTowerFlangeReport, TowerFlangeGeometryType
)


class OffshoreTurbineTowerFlangePreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Offshore WTG Tower Base L-Flange Connection."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[OffshoreTurbineTowerFlangeParameters] = None
        self.report: Optional[OffshoreTurbineTowerFlangeReport] = None

    def update_data(self, params: OffshoreTurbineTowerFlangeParameters, report: OffshoreTurbineTowerFlangeReport):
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

        cx = w * 0.50
        cy = h * 0.58
        scale = min((w - 80) / (p.tower_shell_od_mm * 1.15), (h - 90) / 1600.0)

        tod_px = p.tower_shell_od_mm * scale
        fid_px = p.flange_inner_dia_mm * scale
        fthk_px = p.flange_thk_mm * scale
        tthk_px = max(3.0, p.tower_shell_thk_mm * scale)
        taper_h_px = p.taper_height_mm * scale
        shell_h_px = 600.0 * scale

        left_shell_x = cx - tod_px / 2.0
        right_shell_x = cx + tod_px / 2.0
        left_flange_inner_x = cx - fid_px / 2.0
        right_flange_inner_x = cx + fid_px / 2.0

        # Centerline
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx), int(cy - shell_h_px - taper_h_px - 40), int(cx), int(cy + fthk_px + 40))

        # 1. Main Forged Internal L-Flange Base Ring
        # Left Flange section
        p_fl_left = [
            QPointF(left_shell_x, cy),
            QPointF(left_shell_x, cy + fthk_px),
            QPointF(left_flange_inner_x, cy + fthk_px),
            QPointF(left_flange_inner_x, cy),
        ]
        # Right Flange section
        p_fl_right = [
            QPointF(right_shell_x, cy),
            QPointF(right_shell_x, cy + fthk_px),
            QPointF(right_flange_inner_x, cy + fthk_px),
            QPointF(right_flange_inner_x, cy),
        ]
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#94a3b8"), 2.0))
        painter.drawPolygon(p_fl_left)
        painter.drawPolygon(p_fl_right)

        # 2. Conical Taper Transition Sections
        p_taper_left = [
            QPointF(left_shell_x, cy),
            QPointF(left_shell_x + tthk_px, cy - taper_h_px),
            QPointF(left_shell_x, cy - taper_h_px),
            QPointF(left_flange_inner_x + 20.0 * scale, cy),
        ]
        p_taper_right = [
            QPointF(right_shell_x, cy),
            QPointF(right_shell_x - tthk_px, cy - taper_h_px),
            QPointF(right_shell_x, cy - taper_h_px),
            QPointF(right_flange_inner_x - 20.0 * scale, cy),
        ]
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        painter.drawPolygon(p_taper_left)
        painter.drawPolygon(p_taper_right)

        # 3. Cylindrical Tower Base Shell (Extending Upward)
        painter.setBrush(QBrush(QColor("#f8fafc")))
        painter.setPen(QPen(QColor("#cbd5e1"), 2.0))
        # Left shell wall
        painter.drawRect(QRectF(left_shell_x, cy - taper_h_px - shell_h_px, tthk_px, shell_h_px))
        # Right shell wall
        painter.drawRect(QRectF(right_shell_x - tthk_px, cy - taper_h_px - shell_h_px, tthk_px, shell_h_px))

        # 4. Circumferential Butt Weld Rings
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#d97706"), 1.2))
        painter.drawRect(QRectF(left_shell_x - 2.0, cy - taper_h_px - 8.0, tthk_px + 4.0, 16.0))
        painter.drawRect(QRectF(right_shell_x - tthk_px - 2.0, cy - taper_h_px - 8.0, tthk_px + 4.0, 16.0))

        # 5. Pre-Stressed Studs & Nuts (Cross-Section)
        bolt_pcd_px = p.bolt_pcd_mm * scale
        bolt_left_x = cx - bolt_pcd_px / 2.0
        bolt_right_x = cx + bolt_pcd_px / 2.0
        stud_w_px = max(4.0, p.stud_dia_mm * scale * 1.5)
        stud_l_px = fthk_px * 2.2

        painter.setBrush(QBrush(QColor("#38bdf8")))
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        # Left stud
        painter.drawRect(QRectF(bolt_left_x - stud_w_px / 2.0, cy - fthk_px * 0.6, stud_w_px, stud_l_px))
        # Right stud
        painter.drawRect(QRectF(bolt_right_x - stud_w_px / 2.0, cy - fthk_px * 0.6, stud_w_px, stud_l_px))

        # Nuts (Top & Bottom)
        painter.setBrush(QBrush(QColor("#0284c7")))
        nut_w_px = stud_w_px * 1.6
        nut_h_px = stud_w_px * 1.0
        # Top nuts
        painter.drawRect(QRectF(bolt_left_x - nut_w_px / 2.0, cy - fthk_px * 0.6 - nut_h_px, nut_w_px, nut_h_px))
        painter.drawRect(QRectF(bolt_right_x - nut_w_px / 2.0, cy - fthk_px * 0.6 - nut_h_px, nut_w_px, nut_h_px))
        # Bottom nuts
        painter.drawRect(QRectF(bolt_left_x - nut_w_px / 2.0, cy - fthk_px * 0.6 + stud_l_px, nut_w_px, nut_h_px))
        painter.drawRect(QRectF(bolt_right_x - nut_w_px / 2.0, cy - fthk_px * 0.6 + stud_l_px, nut_w_px, nut_h_px))

        # 6. Internal Grating Floor & Cable Funnel
        grating_y = cy - taper_h_px * 0.5
        painter.setPen(QPen(QColor("#475569"), 2.0, Qt.PenStyle.DashLine))
        painter.drawLine(int(left_flange_inner_x), int(grating_y), int(right_flange_inner_x), int(grating_y))

        # Polyurethane Guide Funnel
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.setPen(QPen(QColor("#ca8a04"), 1.2))
        funnel_w = 40.0
        painter.drawPolygon([
            QPointF(cx - funnel_w, grating_y),
            QPointF(cx + funnel_w, grating_y),
            QPointF(cx + funnel_w * 0.6, grating_y + 25.0),
            QPointF(cx - funnel_w * 0.6, grating_y + 25.0)
        ])

        # Dimension / Status Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(int(left_shell_x), int(cy - taper_h_px - shell_h_px - 15), f"\u00d8{p.tower_shell_od_mm:.0f}mm ({p.tower_shell_thk_mm:.0f}mm t)")
        painter.drawText(int(left_flange_inner_x), int(cy + fthk_px + 28), f"{p.bolt_count}x M{p.stud_dia_mm:.0f} (PCD {p.bolt_pcd_mm:.0f}mm)")

        # Status badge
        badge_bg = QColor("#065f46") if r.status == "PASS" else QColor("#991b1b")
        badge_border = QColor("#34d399") if r.status == "PASS" else QColor("#f87171")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(QPen(badge_border, 1.5))
        badge_rect = QRectF(w - 185, 15, 170, 52)
        painter.drawRoundedRect(badge_rect, 6.0, 6.0)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 185, 20, 170, 22), Qt.AlignmentFlag.AlignCenter, f"{r.status} (Util: {r.overall_utilization:.3f})")
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#cbd5e1"))
        painter.drawText(QRectF(w - 185, 42, 170, 18), Qt.AlignmentFlag.AlignCenter, r.governing_mode)


class OffshoreTurbineTowerFlangeDialog(QDialog):
    """Configuration Dialog for Offshore WTG Tower Base L-Flange (Tekla S17)."""
    applied = Signal(object)
    tower_flange_applied = applied

    def __init__(self, initial_params: Optional[OffshoreTurbineTowerFlangeParameters] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Offshore WTG Tower Base L-Flange & Pre-Stressed Studs (Tekla S17)")
        self.resize(920, 560)
        self.params = initial_params or OffshoreTurbineTowerFlangeParameters()
        self.engine = OffshoreTurbineTowerFlangeEngine(self.params)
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

        # Tab 1: Shell & Flange Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_type = QComboBox()
        for t in TowerFlangeGeometryType:
            self.combo_type.addItem(t.value, t)
        form_geom.addRow("Flange Architecture:", self.combo_type)

        self.spin_shell_od = QDoubleSpinBox()
        self.spin_shell_od.setRange(4000.0, 10000.0)
        self.spin_shell_od.setSingleStep(100.0)
        self.spin_shell_od.setValue(self.params.tower_shell_od_mm)
        self.spin_shell_od.setSuffix(" mm")
        form_geom.addRow("Tower Base Shell OD:", self.spin_shell_od)

        self.spin_shell_thk = QDoubleSpinBox()
        self.spin_shell_thk.setRange(20.0, 100.0)
        self.spin_shell_thk.setValue(self.params.tower_shell_thk_mm)
        self.spin_shell_thk.setSuffix(" mm")
        form_geom.addRow("Shell Wall Thickness:", self.spin_shell_thk)

        self.spin_flange_id = QDoubleSpinBox()
        self.spin_flange_id.setRange(3500.0, 9500.0)
        self.spin_flange_id.setSingleStep(100.0)
        self.spin_flange_id.setValue(self.params.flange_inner_dia_mm)
        self.spin_flange_id.setSuffix(" mm")
        form_geom.addRow("Flange Opening Inner Dia:", self.spin_flange_id)

        self.spin_flange_thk = QDoubleSpinBox()
        self.spin_flange_thk.setRange(70.0, 250.0)
        self.spin_flange_thk.setValue(self.params.flange_thk_mm)
        self.spin_flange_thk.setSuffix(" mm")
        form_geom.addRow("Flange Plate Thickness:", self.spin_flange_thk)

        self.spin_taper_h = QDoubleSpinBox()
        self.spin_taper_h.setRange(150.0, 600.0)
        self.spin_taper_h.setValue(self.params.taper_height_mm)
        self.spin_taper_h.setSuffix(" mm")
        form_geom.addRow("Transition Taper Height:", self.spin_taper_h)

        tabs.addTab(tab_geom, "Shell & Flange")

        # Tab 2: Stud Fasteners & Loads
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_bolt_count = QSpinBox()
        self.spin_bolt_count.setRange(48, 256)
        self.spin_bolt_count.setSingleStep(8)
        self.spin_bolt_count.setValue(self.params.bolt_count)
        form_loads.addRow("Total Stud Quantity:", self.spin_bolt_count)

        self.spin_bolt_pcd = QDoubleSpinBox()
        self.spin_bolt_pcd.setRange(3800.0, 9800.0)
        self.spin_bolt_pcd.setSingleStep(50.0)
        self.spin_bolt_pcd.setValue(self.params.bolt_pcd_mm)
        self.spin_bolt_pcd.setSuffix(" mm")
        form_loads.addRow("Bolt Pitch Circle Dia (PCD):", self.spin_bolt_pcd)

        self.spin_stud_dia = QDoubleSpinBox()
        self.spin_stud_dia.setRange(36.0, 72.0)
        self.spin_stud_dia.setValue(self.params.stud_dia_mm)
        self.spin_stud_dia.setSuffix(" mm")
        form_loads.addRow("Pre-Stressed Stud Dia (M):", self.spin_stud_dia)

        self.spin_moment = QDoubleSpinBox()
        self.spin_moment.setRange(10000.0, 400000.0)
        self.spin_moment.setSingleStep(5000.0)
        self.spin_moment.setValue(self.params.overturning_moment_knm)
        self.spin_moment.setSuffix(" kNm")
        form_loads.addRow("Overturning Moment (M_Ed):", self.spin_moment)

        self.spin_axial = QDoubleSpinBox()
        self.spin_axial.setRange(2000.0, 60000.0)
        self.spin_axial.setSingleStep(1000.0)
        self.spin_axial.setValue(self.params.axial_compression_kn)
        self.spin_axial.setSuffix(" kN")
        form_loads.addRow("Tower Gravity Axial (N_Ed):", self.spin_axial)

        tabs.addTab(tab_loads, "Fasteners & Loads")

        left_layout.addWidget(tabs)

        # Engineering Report Group
        grp_report = QGroupBox("IEC 61400-1 / DNV-ST-0126 Verification")
        lay_rep = QGridLayout(grp_report)

        self.lbl_stud_tens = QLabel("-")
        self.lbl_flange_bend = QLabel("-")
        self.lbl_gapping = QLabel("-")
        self.lbl_shell_stress = QLabel("-")
        self.lbl_weld_stress = QLabel("-")

        lay_rep.addWidget(QLabel("Pre-Stressed Stud Tension:"), 0, 0)
        lay_rep.addWidget(self.lbl_stud_tens, 0, 1)
        lay_rep.addWidget(QLabel("Flange Radial Bending:"), 1, 0)
        lay_rep.addWidget(self.lbl_flange_bend, 1, 1)
        lay_rep.addWidget(QLabel("Flange Heel Gapping:"), 2, 0)
        lay_rep.addWidget(self.lbl_gapping, 2, 1)
        lay_rep.addWidget(QLabel("Tower Base Shell Stress:"), 3, 0)
        lay_rep.addWidget(self.lbl_shell_stress, 3, 1)
        lay_rep.addWidget(QLabel("Circumferential Butt Weld:"), 4, 0)
        lay_rep.addWidget(self.lbl_weld_stress, 4, 1)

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
        self.canvas = OffshoreTurbineTowerFlangePreviewWidget(self)
        main_layout.addWidget(self.canvas, 2)

        # Wire inputs to live recalculation
        self.combo_type.currentIndexChanged.connect(self._update_calculation)
        self.spin_shell_od.valueChanged.connect(self._update_calculation)
        self.spin_shell_thk.valueChanged.connect(self._update_calculation)
        self.spin_flange_id.valueChanged.connect(self._update_calculation)
        self.spin_flange_thk.valueChanged.connect(self._update_calculation)
        self.spin_taper_h.valueChanged.connect(self._update_calculation)
        self.spin_bolt_count.valueChanged.connect(self._update_calculation)
        self.spin_bolt_pcd.valueChanged.connect(self._update_calculation)
        self.spin_stud_dia.valueChanged.connect(self._update_calculation)
        self.spin_moment.valueChanged.connect(self._update_calculation)
        self.spin_axial.valueChanged.connect(self._update_calculation)

    def _update_calculation(self):
        p = self.params
        p.flange_type = self.combo_type.currentData()
        p.tower_shell_od_mm = self.spin_shell_od.value()
        p.tower_shell_thk_mm = self.spin_shell_thk.value()
        p.flange_inner_dia_mm = self.spin_flange_id.value()
        p.flange_thk_mm = self.spin_flange_thk.value()
        p.taper_height_mm = self.spin_taper_h.value()
        p.bolt_count = self.spin_bolt_count.value()
        p.bolt_pcd_mm = self.spin_bolt_pcd.value()
        p.stud_dia_mm = self.spin_stud_dia.value()
        p.overturning_moment_knm = self.spin_moment.value()
        p.axial_compression_kn = self.spin_axial.value()

        self.engine.params = p
        self.current_report = self.engine.calculate()
        r = self.current_report

        self.lbl_stud_tens.setText(f"{r.stud_max_tension_kn:.1f} kN (Util: {r.stud_tension_utilization:.3f})")
        self.lbl_flange_bend.setText(f"{r.flange_bending_stress_mpa:.1f} MPa (Util: {r.flange_bending_utilization:.3f})")
        self.lbl_gapping.setText(f"Gap Ratio: {r.gapping_ratio:.3f} (Util: {r.gapping_utilization:.3f})")
        self.lbl_shell_stress.setText(f"{r.shell_axial_stress_mpa:.1f} MPa (Util: {r.shell_stress_utilization:.3f})")
        self.lbl_weld_stress.setText(f"{r.weld_transition_stress_mpa:.1f} MPa (Util: {r.weld_transition_utilization:.3f})")

        self.canvas.update_data(p, r)

    def _on_apply(self):
        self._update_calculation()
        self.applied.emit(self.params)
