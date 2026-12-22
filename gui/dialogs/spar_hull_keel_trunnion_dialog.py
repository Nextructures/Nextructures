"""
gui/dialogs/spar_hull_keel_trunnion_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Offshore Floating Production Spar Hull Hard Tank Keel Trunnion & Mid-Depth Truss Node
(Tekla Component 1090).
Shortcut: Ctrl+Shift+2.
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

from core.spar_hull_keel_trunnion_engine import (
    SparHullKeelTrunnionParameters, SparHullKeelTrunnionReport,
    SparHullKeelTrunnionEngine, SparHullTrunnionType
)


class SparHullKeelTrunnionPreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Spar Keel Trunnion 1090."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = SparHullKeelTrunnionParameters()
        self.engine = SparHullKeelTrunnionEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: SparHullKeelTrunnionParameters, report: SparHullKeelTrunnionReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Water Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))

        # Geometry Center and Scaling
        cx = w * 0.35
        cy = h * 0.50

        # 1. Hard Tank Cylindrical Shell Section (Curved arc representing shell skin)
        painter.setPen(QPen(QColor("#475569"), 6))
        painter.setBrush(QBrush(QColor("#1e293b")))
        shell_path = QPainterPath()
        shell_path.moveTo(cx, cy - 110)
        shell_path.quadTo(cx + 35, cy, cx, cy + 110)
        painter.drawPath(shell_path)

        # 2. Internal Annular Diaphragm Ring Plate (Inside shell)
        painter.setPen(QPen(QColor("#334155"), 3))
        painter.drawLine(int(cx - 85), int(cy), int(cx + 30), int(cy))

        # Radial Gusset Stiffeners
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(cx - 85), int(cy - 40), int(cx + 25), int(cy - 20))
        painter.drawLine(int(cx - 85), int(cy + 40), int(cx + 25), int(cy + 20))

        # 3. Heavy Twin Trunnion Cheek Bracket Projection (External)
        proj_px = 75.0
        painter.setPen(QPen(QColor("#eab308"), 3))
        painter.setBrush(QBrush(QColor(234, 179, 8, 45)))
        cheek_path = QPainterPath()
        cheek_path.moveTo(cx + 30, cy - 50)
        cheek_path.lineTo(cx + 30 + proj_px, cy - 30)
        cheek_path.arcTo(QRectF(cx + 30 + proj_px - 25, cy - 25, 50, 50), 90, -180)
        cheek_path.lineTo(cx + 30, cy + 50)
        cheek_path.closeSubpath()
        painter.drawPath(cheek_path)

        # 4. Machined Forged Alloy Trunnion Pin
        pin_cx = cx + 30 + proj_px
        pin_cy = cy
        pin_r = 18.0
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.drawEllipse(QRectF(pin_cx - pin_r, pin_cy - pin_r, pin_r * 2.0, pin_r * 2.0))

        # Inner pin eye / bore
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.setBrush(QBrush(QColor("#991b1b")))
        painter.drawEllipse(QRectF(pin_cx - 6.0, pin_cy - 6.0, 12.0, 12.0))

        # Pin Retaining Keeper Collar Ring
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QRectF(pin_cx - pin_r - 5.0, pin_cy - pin_r - 5.0, (pin_r + 5.0) * 2.0, (pin_r + 5.0) * 2.0))

        # 5. Mid-Depth Space-Frame Truss Chord Stub (Downwards)
        painter.setPen(QPen(QColor("#0284c7"), 4))
        painter.drawLine(int(cx + 15), int(cy + 60), int(cx + 15), int(cy + 120))

        # Diagonal Brace Stub (Inclined)
        painter.setPen(QPen(QColor("#38bdf8"), 3))
        painter.drawLine(int(cx + 15), int(cy + 75), int(cx - 75), int(cy + 120))

        # Upending Load Vector Line
        rad_angle = math.radians(self.params.load_angle_deg)
        fx = math.cos(rad_angle) * 65.0
        fy = math.sin(rad_angle) * 65.0
        painter.setPen(QPen(QColor("#38bdf8"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(int(pin_cx), int(pin_cy), int(pin_cx + fx), int(pin_cy - fy))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(int(pin_cx + fx - 10), int(pin_cy - fy - 5), f"{self.params.design_tension_kn:.0f} kN")

        # 6. Sacrificial Bracelet Anode Block
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.drawRect(QRectF(cx + 15, cy - 80, 12.0, 8.0))

        # Text Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#fbbf24"))
        painter.drawText(15, 22, f"Spar Hull Keel: \u00d8{self.params.hard_tank_diameter_mm/1000:.1f}m Shell | Pin \u00d8{self.params.trunnion_pin_dia_mm:.0f}mm")
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 38, f"Pin Shear Util: {self.report.pin_shear_utilization:.2f} | Cheek Bearing: {self.report.cheek_bearing_utilization:.2f}")
        painter.drawText(15, 54, f"Diaphragm Util: {self.report.diaphragm_utilization:.2f} | 25yr Fatigue D: {self.report.fatigue_damage_25yr:.3f}")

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


class SparHullKeelTrunnionDialog(QDialog):
    """
    Offshore Floating Production Spar Hull Hard Tank Keel Trunnion & Mid-Depth Truss Node Dialog (1090).
    Shortcut: Ctrl+Shift+2.
    """
    trunnion_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SparHullKeelTrunnionParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Spar Hull Keel Trunnion & Mid-Depth Truss Node (1090)")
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

        self.params = params or SparHullKeelTrunnionParameters()
        self.engine = SparHullKeelTrunnionEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        header = QLabel("Spar Hard Tank Keel Trunnion & Mid-Depth Space-Truss Node (1090)\n"
                        "Compliant with ABS Spar Rules, DNVGL-OS-C102, API RP 2SK, & DNV-RP-C203 [Ctrl+Shift+2]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_hull_tab()
        self._create_pin_tab()
        self._create_diaphragm_tab()
        self._create_truss_tab()
        content_layout.addWidget(self.tabs, stretch=1)

        self.preview_widget = SparHullKeelTrunnionPreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=1)
        main_layout.addLayout(content_layout)

        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_apply = QPushButton("Apply (Ctrl+Shift+2)")
        btn_apply.clicked.connect(self._apply)
        btn_layout.addWidget(btn_apply)

        btn_create = QPushButton("Create 3D Elements")
        btn_create.clicked.connect(self._create_3d)
        btn_layout.addWidget(btn_create)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(btn_close)

        main_layout.addLayout(btn_layout)

    def _create_hull_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Trunnion Purpose:"), 0, 0)
        self.combo_type = QComboBox()
        for t in SparHullTrunnionType:
            self.combo_type.addItem(t.value)
        self.combo_type.setCurrentText(self.params.trunnion_type.value)
        self.combo_type.currentIndexChanged.connect(self._update_params)
        grid.addWidget(self.combo_type, 0, 1)

        grid.addWidget(QLabel("Hard Tank Dia (mm):"), 1, 0)
        self.spin_dia = QDoubleSpinBox()
        self.spin_dia.setRange(18000.0, 45000.0)
        self.spin_dia.setValue(self.params.hard_tank_diameter_mm)
        self.spin_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_dia, 1, 1)

        grid.addWidget(QLabel("Hull Shell Thk (mm):"), 2, 0)
        self.spin_shell_thk = QDoubleSpinBox()
        self.spin_shell_thk.setRange(25.0, 75.0)
        self.spin_shell_thk.setValue(self.params.hard_tank_shell_thk_mm)
        self.spin_shell_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_shell_thk, 2, 1)

        grid.addWidget(QLabel("Design Tension (kN):"), 3, 0)
        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(3000.0, 30000.0)
        self.spin_tension.setValue(self.params.design_tension_kn)
        self.spin_tension.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tension, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Hull & Loads")

    def _create_pin_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Trunnion Pin OD (mm):"), 0, 0)
        self.spin_pin_od = QDoubleSpinBox()
        self.spin_pin_od.setRange(250.0, 700.0)
        self.spin_pin_od.setValue(self.params.trunnion_pin_dia_mm)
        self.spin_pin_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pin_od, 0, 1)

        grid.addWidget(QLabel("Cheek Plate Thk (mm):"), 1, 0)
        self.spin_cheek_thk = QDoubleSpinBox()
        self.spin_cheek_thk.setRange(40.0, 150.0)
        self.spin_cheek_thk.setValue(self.params.cheek_plate_thk_mm)
        self.spin_cheek_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_cheek_thk, 1, 1)

        grid.addWidget(QLabel("Cheek Width (mm):"), 2, 0)
        self.spin_cheek_w = QDoubleSpinBox()
        self.spin_cheek_w.setRange(800.0, 2500.0)
        self.spin_cheek_w.setValue(self.params.cheek_plate_width_mm)
        self.spin_cheek_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_cheek_w, 2, 1)

        grid.addWidget(QLabel("Cheek Projection (mm):"), 3, 0)
        self.spin_proj = QDoubleSpinBox()
        self.spin_proj.setRange(600.0, 2000.0)
        self.spin_proj.setValue(self.params.cheek_projection_mm)
        self.spin_proj.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_proj, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Pin & Cheeks")

    def _create_diaphragm_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Diaphragm Depth (mm):"), 0, 0)
        self.spin_diaph_d = QDoubleSpinBox()
        self.spin_diaph_d.setRange(800.0, 3000.0)
        self.spin_diaph_d.setValue(self.params.diaphragm_ring_depth_mm)
        self.spin_diaph_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_diaph_d, 0, 1)

        grid.addWidget(QLabel("Diaphragm Thk (mm):"), 1, 0)
        self.spin_diaph_t = QDoubleSpinBox()
        self.spin_diaph_t.setRange(25.0, 90.0)
        self.spin_diaph_t.setValue(self.params.diaphragm_ring_thk_mm)
        self.spin_diaph_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_diaph_t, 1, 1)

        grid.addWidget(QLabel("Radial Bracket Count:"), 2, 0)
        self.spin_rad_cnt = QDoubleSpinBox()
        self.spin_rad_cnt.setRange(4.0, 16.0)
        self.spin_rad_cnt.setDecimals(0)
        self.spin_rad_cnt.setValue(float(self.params.radial_stiffener_count))
        self.spin_rad_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_rad_cnt, 2, 1)

        grid.addWidget(QLabel("Radial Bracket Thk (mm):"), 3, 0)
        self.spin_rad_t = QDoubleSpinBox()
        self.spin_rad_t.setRange(15.0, 60.0)
        self.spin_rad_t.setValue(self.params.radial_stiffener_thk_mm)
        self.spin_rad_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_rad_t, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Diaphragm Ring")

    def _create_truss_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Truss Chord OD (mm):"), 0, 0)
        self.spin_chord_od = QDoubleSpinBox()
        self.spin_chord_od.setRange(1200.0, 2600.0)
        self.spin_chord_od.setValue(self.params.truss_chord_od_mm)
        self.spin_chord_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_chord_od, 0, 1)

        grid.addWidget(QLabel("Diagonal Brace OD (mm):"), 1, 0)
        self.spin_brace_od = QDoubleSpinBox()
        self.spin_brace_od.setRange(600.0, 1600.0)
        self.spin_brace_od.setValue(self.params.truss_brace_od_mm)
        self.spin_brace_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_brace_od, 1, 1)

        grid.addWidget(QLabel("Brace Angle (deg):"), 2, 0)
        self.spin_brace_ang = QDoubleSpinBox()
        self.spin_brace_ang.setRange(30.0, 60.0)
        self.spin_brace_ang.setValue(self.params.brace_angle_deg)
        self.spin_brace_ang.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_brace_ang, 2, 1)

        grid.addWidget(QLabel("Load Angle (deg):"), 3, 0)
        self.spin_load_ang = QDoubleSpinBox()
        self.spin_load_ang.setRange(15.0, 75.0)
        self.spin_load_ang.setValue(self.params.load_angle_deg)
        self.spin_load_ang.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_load_ang, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Truss Stubs")

    def _update_params(self):
        self.params.trunnion_type = SparHullTrunnionType(self.combo_type.currentText())
        self.params.hard_tank_diameter_mm = self.spin_dia.value()
        self.params.hard_tank_shell_thk_mm = self.spin_shell_thk.value()
        self.params.design_tension_kn = self.spin_tension.value()

        self.params.trunnion_pin_dia_mm = self.spin_pin_od.value()
        self.params.cheek_plate_thk_mm = self.spin_cheek_thk.value()
        self.params.cheek_plate_width_mm = self.spin_cheek_w.value()
        self.params.cheek_projection_mm = self.spin_proj.value()

        self.params.diaphragm_ring_depth_mm = self.spin_diaph_d.value()
        self.params.diaphragm_ring_thk_mm = self.spin_diaph_t.value()
        self.params.radial_stiffener_count = int(self.spin_rad_cnt.value())
        self.params.radial_stiffener_thk_mm = self.spin_rad_t.value()

        self.params.truss_chord_od_mm = self.spin_chord_od.value()
        self.params.truss_brace_od_mm = self.spin_brace_od.value()
        self.params.brace_angle_deg = self.spin_brace_ang.value()
        self.params.load_angle_deg = self.spin_load_ang.value()

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Trunnion Pin Shear: {self.report.pin_double_shear_stress_mpa:.1f} MPa / {self.report.allowable_pin_shear_mpa:.1f} MPa (Util: {self.report.pin_shear_utilization:.2f}) | Cheek Bearing: {self.report.cheek_bearing_stress_mpa:.1f} MPa (Util: {self.report.cheek_bearing_utilization:.2f})<br>"
            f"* Diaphragm Radial Stress: {self.report.diaphragm_radial_stress_mpa:.1f} MPa / {self.report.allowable_diaphragm_stress_mpa:.1f} MPa (Util: {self.report.diaphragm_utilization:.2f}) | Knuckle Shell Stress: {self.report.shell_knuckle_hoop_stress_mpa:.1f} MPa (Util: {self.report.shell_stress_utilization:.2f})<br>"
            f"* 25-Year Cumulative Fatigue Damage D: {self.report.fatigue_damage_25yr:.3f} / {self.report.fatigue_limit:.2f} (Util: {self.report.fatigue_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.trunnion_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
