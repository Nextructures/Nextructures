"""
gui/dialogs/offshore_spar_truss_node_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Offshore Semi-Sub / Spar Truss Bracing Cast Node & Internal Diaphragm Ring
(Tekla Macro S62).
Shortcut: Alt+Shift+8.
"""

from typing import Optional
import math
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.offshore_spar_truss_node_engine import (
    OffshoreSparTrussNodeParameters, OffshoreSparTrussNodeReport,
    OffshoreSparTrussNodeEngine, CastNodeMaterialGrade
)


class OffshoreSparTrussNodePreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Offshore Cast Node Macro S62."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = OffshoreSparTrussNodeParameters()
        self.engine = OffshoreSparTrussNodeEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: OffshoreSparTrussNodeParameters, report: OffshoreSparTrussNodeReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Offshore Deepwater Blue Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))

        # Geometry Center and Scaling
        cx = w * 0.38
        cy = h * 0.52
        scale = min(0.06, 120.0 / max(100.0, self.params.chord_outer_dia_mm))

        r_chord_px = (self.params.chord_outer_dia_mm * 0.5) * scale
        r_chord_px = max(35.0, min(80.0, r_chord_px))
        h_chord_px = min(220.0, max(140.0, self.params.chord_segment_length_m * 20.0))

        # 1. Main Chord Cylindrical Body (Vertical Column)
        painter.setPen(QPen(QColor("#334155"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        chord_rect = QRectF(cx - r_chord_px, cy - h_chord_px * 0.5, r_chord_px * 2.0, h_chord_px)
        painter.drawRect(chord_rect)

        # 2. Internal Circumferential Ring Diaphragm & Radial Stiffeners
        ring_d_px = (self.params.ring_diaphragm_depth_mm * scale)
        ring_d_px = max(10.0, min(25.0, ring_d_px))
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor(249, 115, 22, 100)))
        # Left and Right internal ring projections
        painter.drawRect(QRectF(cx - r_chord_px + 3.0, cy - 6.0, ring_d_px, 12.0))
        painter.drawRect(QRectF(cx + r_chord_px - 3.0 - ring_d_px, cy - 6.0, ring_d_px, 12.0))

        # Internal NDT Manhole Opening
        painter.setPen(QPen(QColor("#10b981"), 1, Qt.PenStyle.DashLine))
        painter.drawEllipse(QRectF(cx - 10.0, cy - 10.0, 20.0, 20.0))

        # 3. Monolithic Cast Node Transition Hub & Knuckle Radius
        r_fillet_px = max(12.0, min(28.0, self.params.cast_transition_radius_mm * scale))
        painter.setPen(QPen(QColor("#e2e8f0"), 2))
        painter.setBrush(QBrush(QColor(226, 232, 240, 160)))
        # Cast collar surrounding chord junction
        painter.drawRect(QRectF(cx + r_chord_px, cy - 40.0, 15.0, 80.0))

        # 4. Primary Diagonal Incoming Brace Spigot & Tube
        theta_rad = math.radians(self.params.diag_brace_angle_deg)
        d_diag_px = max(18.0, min(40.0, self.params.diag_brace_outer_dia_mm * scale))
        l_diag_px = 95.0
        diag_x2 = cx + r_chord_px + 15.0 + l_diag_px * math.cos(theta_rad)
        diag_y2 = cy - l_diag_px * math.sin(theta_rad)

        painter.setPen(QPen(QColor("#0284c7"), int(d_diag_px), Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        painter.drawLine(int(cx + r_chord_px + 15.0), int(cy - 10.0), int(diag_x2), int(diag_y2))

        # Cast Spigot Smooth Fillet Transition
        painter.setPen(QPen(QColor("#cbd5e1"), 2))
        painter.setBrush(QBrush(QColor("#94a3b8")))
        fillet_path = QPainterPath()
        fillet_path.moveTo(cx + r_chord_px, cy - 40.0)
        fillet_path.quadTo(cx + r_chord_px + r_fillet_px, cy - 40.0, cx + r_chord_px + 15.0, cy - 10.0 - d_diag_px * 0.5)
        fillet_path.lineTo(cx + r_chord_px, cy - 10.0)
        fillet_path.closeSubpath()
        painter.drawPath(fillet_path)

        # 5. Secondary Horizontal Incoming Brace Spigot & Tube
        d_horiz_px = max(14.0, min(30.0, self.params.horiz_brace_outer_dia_mm * scale))
        l_horiz_px = 75.0
        painter.setPen(QPen(QColor("#0ea5e9"), int(d_horiz_px), Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
        painter.drawLine(int(cx + r_chord_px + 15.0), int(cy + 22.0), int(cx + r_chord_px + 15.0 + l_horiz_px), int(cy + 22.0))

        # Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, f"Spar Truss Cast Node S62: \u00d8{self.params.chord_outer_dia_mm:.0f}x{self.params.chord_wall_thk_mm:.0f}mm Chord")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#e2e8f0"))
        painter.drawText(15, 40, f"Cast Material: {self.params.cast_steel_grade.value} (fy={self.report.cast_yield_strength_mpa:.0f} MPa) | Knuckle R={self.params.cast_transition_radius_mm:.0f}mm")
        painter.drawText(15, 55, f"Cast SCF: {self.report.cast_scf_actual:.2f} (Welded ~3.0) | Hot-Spot Stress: {self.report.cast_hot_spot_stress_mpa:.1f} MPa (Util: {self.report.cast_hot_spot_utilization:.2f})")
        painter.drawText(15, 70, f"Ring Stress: {self.report.chord_internal_ring_stress_mpa:.1f} MPa (Util: {self.report.chord_ring_utilization:.2f}) | Fatigue Damage: {self.report.cumulative_fatigue_damage:.4f} <= {self.report.allowable_fatigue_damage:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.is_adequate else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        badge_rect = QRectF(w - 180, 10, 165, 30)
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        badge_txt = "ADEQUATE" if self.report.is_adequate else "OVERSTRESSED"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"Status: {badge_txt}")


class OffshoreSparTrussNodeDialog(QDialog):
    """
    Offshore Semi-Sub / Spar Truss Cast Node Dialog (Tekla Macro S62).
    Shortcut: Alt+Shift+8.
    """
    node_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreSparTrussNodeParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Semi-Sub / Spar Truss Cast Node & Diaphragms (S62)")
        self.resize(780, 520)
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

        self.params = params or OffshoreSparTrussNodeParameters()
        self.engine = OffshoreSparTrussNodeEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Header
        header = QLabel("Offshore Truss Bracing Cast Node & Internal Ring Diaphragm (Tekla Macro S62)\n"
                        "Compliant with DNVGL-OS-C101, API RP 2A, ISO 19902, & DNV-RP-C203 [Alt+Shift+8]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        # Content Layout
        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_chord_tab()
        self._create_braces_tab()
        self._create_fatigue_tab()
        content_layout.addWidget(self.tabs, stretch=3)

        self.preview_widget = OffshoreSparTrussNodePreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=4)
        main_layout.addLayout(content_layout)

        # Results Summary Banner
        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_modify = QPushButton("Modify")
        btn_apply = QPushButton("Apply")
        btn_create = QPushButton("Create 3D")
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setStyleSheet("background-color: #475569;")

        btn_modify.clicked.connect(self._update_calculation)
        btn_apply.clicked.connect(self._apply)
        btn_create.clicked.connect(self._create_3d)
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(btn_modify)
        btn_layout.addWidget(btn_apply)
        btn_layout.addWidget(btn_create)
        btn_layout.addWidget(btn_cancel)
        main_layout.addLayout(btn_layout)

    def _create_chord_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Cast Material Grade:"), 0, 0)
        self.combo_grade = QComboBox()
        self.combo_grade.addItems([e.value for e in CastNodeMaterialGrade])
        self.combo_grade.setCurrentText(self.params.cast_steel_grade.value)
        self.combo_grade.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_grade, 0, 1)

        grid.addWidget(QLabel("Main Chord OD (mm):"), 1, 0)
        self.spin_chord_od = QDoubleSpinBox()
        self.spin_chord_od.setRange(1000.0, 4500.0)
        self.spin_chord_od.setValue(self.params.chord_outer_dia_mm)
        self.spin_chord_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_chord_od, 1, 1)

        grid.addWidget(QLabel("Main Chord Wall (mm):"), 2, 0)
        self.spin_chord_thk = QDoubleSpinBox()
        self.spin_chord_thk.setRange(25.0, 120.0)
        self.spin_chord_thk.setValue(self.params.chord_wall_thk_mm)
        self.spin_chord_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_chord_thk, 2, 1)

        grid.addWidget(QLabel("Knuckle Fillet R (mm):"), 3, 0)
        self.spin_fillet_r = QDoubleSpinBox()
        self.spin_fillet_r.setRange(100.0, 600.0)
        self.spin_fillet_r.setValue(self.params.cast_transition_radius_mm)
        self.spin_fillet_r.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_fillet_r, 3, 1)

        grid.addWidget(QLabel("Ring Diaphragm Depth (mm):"), 4, 0)
        self.spin_ring_d = QDoubleSpinBox()
        self.spin_ring_d.setRange(200.0, 900.0)
        self.spin_ring_d.setValue(self.params.ring_diaphragm_depth_mm)
        self.spin_ring_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_ring_d, 4, 1)

        grid.setRowStretch(5, 1)
        self.tabs.addTab(tab, "Chord & Cast Hub")

    def _create_braces_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Diagonal Brace OD (mm):"), 0, 0)
        self.spin_diag_od = QDoubleSpinBox()
        self.spin_diag_od.setRange(600.0, 2500.0)
        self.spin_diag_od.setValue(self.params.diag_brace_outer_dia_mm)
        self.spin_diag_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_diag_od, 0, 1)

        grid.addWidget(QLabel("Diagonal Brace Wall (mm):"), 1, 0)
        self.spin_diag_thk = QDoubleSpinBox()
        self.spin_diag_thk.setRange(20.0, 80.0)
        self.spin_diag_thk.setValue(self.params.diag_brace_wall_thk_mm)
        self.spin_diag_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_diag_thk, 1, 1)

        grid.addWidget(QLabel("Diagonal Incline Angle (\u00b0):"), 2, 0)
        self.spin_diag_ang = QDoubleSpinBox()
        self.spin_diag_ang.setRange(25.0, 75.0)
        self.spin_diag_ang.setValue(self.params.diag_brace_angle_deg)
        self.spin_diag_ang.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_diag_ang, 2, 1)

        grid.addWidget(QLabel("Horizontal Brace OD (mm):"), 3, 0)
        self.spin_horiz_od = QDoubleSpinBox()
        self.spin_horiz_od.setRange(400.0, 1800.0)
        self.spin_horiz_od.setValue(self.params.horiz_brace_outer_dia_mm)
        self.spin_horiz_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_horiz_od, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Incoming Braces")

    def _create_fatigue_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Storm Axial Load (kN):"), 0, 0)
        self.spin_storm_load = QDoubleSpinBox()
        self.spin_storm_load.setRange(5000.0, 40000.0)
        self.spin_storm_load.setSingleStep(500.0)
        self.spin_storm_load.setValue(self.params.storm_brace_axial_kn)
        self.spin_storm_load.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_storm_load, 0, 1)

        grid.addWidget(QLabel("Eq Cyclic Stress Range (MPa):"), 1, 0)
        self.spin_cyclic = QDoubleSpinBox()
        self.spin_cyclic.setRange(5.0, 50.0)
        self.spin_cyclic.setValue(self.params.wave_cyclic_stress_range_mpa)
        self.spin_cyclic.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_cyclic, 1, 1)

        grid.addWidget(QLabel("Design Life (years):"), 2, 0)
        self.spin_life = QDoubleSpinBox()
        self.spin_life.setRange(10.0, 60.0)
        self.spin_life.setValue(self.params.design_life_years)
        self.spin_life.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_life, 2, 1)

        grid.addWidget(QLabel("Target DFF:"), 3, 0)
        self.spin_dff = QDoubleSpinBox()
        self.spin_dff.setRange(1.0, 20.0)
        self.spin_dff.setValue(self.params.target_dff)
        self.spin_dff.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_dff, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Storm & Fatigue")

    def _update_params(self):
        self.params.cast_steel_grade = CastNodeMaterialGrade(self.combo_grade.currentText())
        self.params.chord_outer_dia_mm = self.spin_chord_od.value()
        self.params.chord_wall_thk_mm = self.spin_chord_thk.value()
        self.params.cast_transition_radius_mm = self.spin_fillet_r.value()
        self.params.ring_diaphragm_depth_mm = self.spin_ring_d.value()
        self.params.diag_brace_outer_dia_mm = self.spin_diag_od.value()
        self.params.diag_brace_wall_thk_mm = self.spin_diag_thk.value()
        self.params.diag_brace_angle_deg = self.spin_diag_ang.value()
        self.params.horiz_brace_outer_dia_mm = self.spin_horiz_od.value()
        self.params.storm_brace_axial_kn = self.spin_storm_load.value()
        self.params.wave_cyclic_stress_range_mpa = self.spin_cyclic.value()
        self.params.design_life_years = self.spin_life.value()
        self.params.target_dff = self.spin_dff.value()
        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Brace Axial Stress: {self.report.brace_nominal_axial_stress_mpa:.1f} MPa (Util: {self.report.brace_stress_utilization:.2f}) | Cast SCF: {self.report.cast_scf_actual:.2f}<br>"
            f"* Cast Hot-Spot Stress: {self.report.cast_hot_spot_stress_mpa:.1f} MPa / {self.report.allowable_hot_spot_stress_mpa:.1f} MPa (Util: {self.report.cast_hot_spot_utilization:.2f})<br>"
            f"* Internal Ring Stress: {self.report.chord_internal_ring_stress_mpa:.1f} MPa (Util: {self.report.chord_ring_utilization:.2f}) | Fatigue Damage: {self.report.cumulative_fatigue_damage:.4f} / {self.report.allowable_fatigue_damage:.2f}"
        )

    def _apply(self):
        self._update_calculation()
        self.node_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
