"""
gui/dialogs/offshore_jacket_caisson_guide_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore Jacket Submerged Pump Caisson Guide Funnel & Resilient Centralizer (Tekla S18 / Ctrl+Shift+F8).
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

from core.offshore_jacket_caisson_guide_engine import (
    OffshoreJacketCaissonGuideParameters, OffshoreJacketCaissonGuideEngine,
    OffshoreJacketCaissonGuideReport, CentralizerLinerMaterial
)


class OffshoreJacketCaissonGuidePreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Jacket Caisson Guide Funnel & Resilient Centralizer."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[OffshoreJacketCaissonGuideParameters] = None
        self.report: Optional[OffshoreJacketCaissonGuideReport] = None

    def update_data(self, params: OffshoreJacketCaissonGuideParameters, report: OffshoreJacketCaissonGuideReport):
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

        cx = w * 0.60
        cy = h * 0.50
        scale = min((w - 70) / (p.bracket_standoff_mm * 2.2), (h - 70) / 2800.0)

        so_px = p.bracket_standoff_mm * scale
        chord_r_px = (p.jacket_chord_od_mm / 2.0) * scale
        barrel_r_px = (p.guide_barrel_id_mm / 2.0) * scale
        funnel_r_px = (p.funnel_top_dia_mm / 2.0) * scale
        caisson_r_px = (p.caisson_od_mm / 2.0) * scale
        gb_h_px = p.guide_barrel_height_mm * scale
        fn_h_px = p.funnel_height_mm * scale

        chord_x = cx - so_px

        # 1. Jacket Horizontal Chord (Left vertical cylinder section)
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawRect(QRectF(chord_x - chord_r_px, 30, chord_r_px * 2.0, h - 60))

        # Centerline of chord
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(chord_x), 20, int(chord_x), int(h - 20))

        # 2. Wrapper Doubler Plate on Chord Face
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        doub_w = 18.0
        painter.drawRect(QRectF(chord_x + chord_r_px - 2.0, cy - p.bracket_depth_mm * scale / 2.0 - 20.0,
                                doub_w, p.bracket_depth_mm * scale + 40.0))

        # 3. Cantilever Bracket Support Arms (Top & Bottom Trapezes)
        arm_top_y = cy - p.bracket_depth_mm * scale / 2.0
        arm_bot_y = cy + p.bracket_depth_mm * scale / 2.0
        bracket_x1 = chord_x + chord_r_px + doub_w
        bracket_x2 = cx - barrel_r_px

        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        # Top Arm
        painter.drawRect(QRectF(bracket_x1, arm_top_y, bracket_x2 - bracket_x1, 14.0))
        # Bottom Arm
        painter.drawRect(QRectF(bracket_x1, arm_bot_y - 14.0, bracket_x2 - bracket_x1, 14.0))

        # Twin Web Stiffeners (Diagonal Truss Struts)
        painter.setPen(QPen(QColor("#64748b"), 2.0))
        painter.drawLine(int(bracket_x1), int(arm_top_y + 14.0), int(bracket_x2), int(cy))
        painter.drawLine(int(bracket_x1), int(arm_bot_y - 14.0), int(bracket_x2), int(cy))

        # 4. Caisson Pipe (Vertical Centerline & Cylinder)
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx), 15, int(cx), int(h - 15))

        painter.setBrush(QBrush(QColor("#78716c")))
        painter.setPen(QPen(QColor("#a8a29e"), 1.5))
        painter.drawRect(QRectF(cx - caisson_r_px, 25, caisson_r_px * 2.0, h - 50))

        # 5. Cylindrical Guide Barrel
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        # Left barrel wall
        painter.drawRect(QRectF(cx - barrel_r_px - 14.0, cy - gb_h_px / 2.0, 14.0, gb_h_px))
        # Right barrel wall
        painter.drawRect(QRectF(cx + barrel_r_px, cy - gb_h_px / 2.0, 14.0, gb_h_px))

        # 6. Upper Flared Stabbing Entry Funnel
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.setPen(QPen(QColor("#7dd3fc"), 1.8))
        p_fl1 = QPointF(cx - funnel_r_px, cy - gb_h_px / 2.0 - fn_h_px)
        p_fl2 = QPointF(cx - barrel_r_px, cy - gb_h_px / 2.0)
        p_fl3 = QPointF(cx - barrel_r_px - 14.0, cy - gb_h_px / 2.0)
        p_fl4 = QPointF(cx - funnel_r_px - 14.0, cy - gb_h_px / 2.0 - fn_h_px)
        painter.drawPolygon([p_fl1, p_fl2, p_fl3, p_fl4])

        p_fr1 = QPointF(cx + funnel_r_px, cy - gb_h_px / 2.0 - fn_h_px)
        p_fr2 = QPointF(cx + barrel_r_px, cy - gb_h_px / 2.0)
        p_fr3 = QPointF(cx + barrel_r_px + 14.0, cy - gb_h_px / 2.0)
        p_fr4 = QPointF(cx + funnel_r_px + 14.0, cy - gb_h_px / 2.0 - fn_h_px)
        painter.drawPolygon([p_fr1, p_fr2, p_fr3, p_fr4])

        # 7. Resilient Polyurethane Damping Centralizer Liner Pads
        painter.setBrush(QBrush(QColor("#f97316")))
        painter.setPen(QPen(QColor("#fdba74"), 1.2))
        pad_t_px = max(6.0, p.centralizer_pad_thk_mm * scale * 1.5)
        # Left pad
        painter.drawRect(QRectF(cx - barrel_r_px, cy - gb_h_px * 0.35, pad_t_px, gb_h_px * 0.7))
        # Right pad
        painter.drawRect(QRectF(cx + barrel_r_px - pad_t_px, cy - gb_h_px * 0.35, pad_t_px, gb_h_px * 0.7))

        # 8. Jackscrew Adjustors & Clamp Flanges
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.setPen(QPen(QColor("#fef08a"), 1.0))
        painter.drawRect(QRectF(cx + barrel_r_px + 14.0, cy - 12.0, 16.0, 24.0))

        # Dimension & Text Labels
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(QRectF(chord_x - 50.0, 35, 100.0, 18.0),
                         Qt.AlignmentFlag.AlignCenter, f"Chord \u00d8{p.jacket_chord_od_mm:.0f}")
        painter.drawText(QRectF(cx - 60.0, 35, 120.0, 18.0),
                         Qt.AlignmentFlag.AlignCenter, f"Caisson \u00d8{p.caisson_od_mm:.0f}")
        painter.drawText(QRectF(chord_x, arm_bot_y + 16.0, cx - chord_x, 18.0),
                         Qt.AlignmentFlag.AlignCenter, f"Standoff {p.bracket_standoff_mm:.0f} mm")

        # 9. HUD Engineering Data Box
        hud_w = 230
        hud_h = 95
        hud_x = w - hud_w - 15
        hud_y = 15

        painter.setBrush(QBrush(QColor(15, 23, 42, 225)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(QRectF(hud_x, hud_y, hud_w, hud_h), 6.0, 6.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(hud_x + 10, hud_y + 18, f"Wave Slam Force: {p.extreme_wave_slam_force_kn:.0f} kN")
        painter.drawText(hud_x + 10, hud_y + 34, f"Bracket Flexure: {r.bracket_root_bending_stress_mpa:.1f} MPa ({r.bracket_bending_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 50, f"Twin Web Shear: {r.bracket_web_shear_stress_mpa:.1f} MPa ({r.bracket_shear_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 66, f"Centralizer Pad: {r.centralizer_pad_bearing_stress_mpa:.1f} MPa ({r.centralizer_pad_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 82, f"Chord Punching: {r.chord_punching_shear_mpa:.1f} MPa ({r.chord_punching_utilization * 100:.1f}%)")

        # 10. Status & Utilization Badge
        badge_color = QColor("#22c55e") if r.status == "PASS" else QColor("#ef4444")
        painter.setBrush(QBrush(badge_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(15, 15, 170, 30), 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(15, 15, 170, 30), Qt.AlignmentFlag.AlignCenter,
                         f"{r.status} (UR: {r.overall_utilization:.3f})")


class OffshoreJacketCaissonGuideDialog(QDialog):
    """
    Parameter configuration dialog for Offshore Jacket Caisson Guide Funnel & Centralizer (Tekla S18).
    """
    caisson_guide_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Jacket Caisson Guide Funnel & Centralizer (Tekla S18)")
        self.resize(920, 620)
        self.params = OffshoreJacketCaissonGuideParameters()
        self.report: Optional[OffshoreJacketCaissonGuideReport] = None
        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QHBoxLayout(self)

        # Left Column: Tabs
        left_layout = QVBoxLayout()
        tabs = QTabWidget()

        # Tab 1: Caisson & Guide Barrel
        tab_caisson = QWidget()
        form_caisson = QFormLayout(tab_caisson)

        self.spin_caisson_od = QDoubleSpinBox()
        self.spin_caisson_od.setRange(300.0, 1800.0)
        self.spin_caisson_od.setValue(self.params.caisson_od_mm)
        self.spin_caisson_od.setSuffix(" mm")
        self.spin_caisson_od.valueChanged.connect(self._on_values_changed)
        form_caisson.addRow("Caisson Pipe OD:", self.spin_caisson_od)

        self.spin_barrel_id = QDoubleSpinBox()
        self.spin_barrel_id.setRange(400.0, 2200.0)
        self.spin_barrel_id.setValue(self.params.guide_barrel_id_mm)
        self.spin_barrel_id.setSuffix(" mm")
        self.spin_barrel_id.valueChanged.connect(self._on_values_changed)
        form_caisson.addRow("Guide Barrel ID:", self.spin_barrel_id)

        self.spin_funnel_top = QDoubleSpinBox()
        self.spin_funnel_top.setRange(600.0, 3000.0)
        self.spin_funnel_top.setValue(self.params.funnel_top_dia_mm)
        self.spin_funnel_top.setSuffix(" mm")
        self.spin_funnel_top.valueChanged.connect(self._on_values_changed)
        form_caisson.addRow("Entry Funnel Top Dia:", self.spin_funnel_top)

        self.spin_barrel_height = QDoubleSpinBox()
        self.spin_barrel_height.setRange(500.0, 3000.0)
        self.spin_barrel_height.setValue(self.params.guide_barrel_height_mm)
        self.spin_barrel_height.setSuffix(" mm")
        self.spin_barrel_height.valueChanged.connect(self._on_values_changed)
        form_caisson.addRow("Guide Barrel Height:", self.spin_barrel_height)

        tabs.addTab(tab_caisson, "Caisson & Barrel")

        # Tab 2: Standoff Bracket & Jacket Chord
        tab_bracket = QWidget()
        form_bracket = QFormLayout(tab_bracket)

        self.spin_chord_od = QDoubleSpinBox()
        self.spin_chord_od.setRange(500.0, 2500.0)
        self.spin_chord_od.setValue(self.params.jacket_chord_od_mm)
        self.spin_chord_od.setSuffix(" mm")
        self.spin_chord_od.valueChanged.connect(self._on_values_changed)
        form_bracket.addRow("Jacket Chord OD:", self.spin_chord_od)

        self.spin_chord_thk = QDoubleSpinBox()
        self.spin_chord_thk.setRange(15.0, 80.0)
        self.spin_chord_thk.setValue(self.params.jacket_chord_thk_mm)
        self.spin_chord_thk.setSuffix(" mm")
        self.spin_chord_thk.valueChanged.connect(self._on_values_changed)
        form_bracket.addRow("Chord Wall Thickness:", self.spin_chord_thk)

        self.spin_standoff = QDoubleSpinBox()
        self.spin_standoff.setRange(600.0, 3000.0)
        self.spin_standoff.setValue(self.params.bracket_standoff_mm)
        self.spin_standoff.setSuffix(" mm")
        self.spin_standoff.valueChanged.connect(self._on_values_changed)
        form_bracket.addRow("Bracket Standoff:", self.spin_standoff)

        self.spin_bracket_thk = QDoubleSpinBox()
        self.spin_bracket_thk.setRange(15.0, 70.0)
        self.spin_bracket_thk.setValue(self.params.bracket_plate_thk_mm)
        self.spin_bracket_thk.setSuffix(" mm")
        self.spin_bracket_thk.valueChanged.connect(self._on_values_changed)
        form_bracket.addRow("Bracket Plate Thickness:", self.spin_bracket_thk)

        tabs.addTab(tab_bracket, "Bracket & Chord")

        # Tab 3: Centralizer Liners & Hydrodynamics
        tab_hydro = QWidget()
        form_hydro = QFormLayout(tab_hydro)

        self.spin_pad_thk = QDoubleSpinBox()
        self.spin_pad_thk.setRange(20.0, 120.0)
        self.spin_pad_thk.setValue(self.params.centralizer_pad_thk_mm)
        self.spin_pad_thk.setSuffix(" mm")
        self.spin_pad_thk.valueChanged.connect(self._on_values_changed)
        form_hydro.addRow("Centralizer Pad Thk:", self.spin_pad_thk)

        self.spin_pad_count = QSpinBox()
        self.spin_pad_count.setRange(3, 16)
        self.spin_pad_count.setValue(self.params.centralizer_pad_count)
        self.spin_pad_count.valueChanged.connect(self._on_values_changed)
        form_hydro.addRow("Centralizer Pad Count:", self.spin_pad_count)

        self.combo_liner = QComboBox()
        for m in CentralizerLinerMaterial:
            self.combo_liner.addItem(m.value, m)
        self.combo_liner.currentIndexChanged.connect(self._on_values_changed)
        form_hydro.addRow("Liner Material:", self.combo_liner)

        self.spin_wave_slam = QDoubleSpinBox()
        self.spin_wave_slam.setRange(50.0, 1500.0)
        self.spin_wave_slam.setValue(self.params.extreme_wave_slam_force_kn)
        self.spin_wave_slam.setSuffix(" kN")
        self.spin_wave_slam.valueChanged.connect(self._on_values_changed)
        form_hydro.addRow("Wave Slam Lateral Force:", self.spin_wave_slam)

        self.spin_viv = QDoubleSpinBox()
        self.spin_viv.setRange(10.0, 500.0)
        self.spin_viv.setValue(self.params.viv_cross_flow_fatigue_kn)
        self.spin_viv.setSuffix(" kN")
        self.spin_viv.valueChanged.connect(self._on_values_changed)
        form_hydro.addRow("VIV Cyclic Lateral Load:", self.spin_viv)

        tabs.addTab(tab_hydro, "Liners & Hydrodynamics")

        left_layout.addWidget(tabs)

        # Dialog Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Tekla S18)")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)

        left_layout.addLayout(btn_layout)
        main_layout.addLayout(left_layout, 1)

        # Right Column: Live 2D Preview Canvas
        self.preview = OffshoreJacketCaissonGuidePreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _on_values_changed(self):
        self.params.caisson_od_mm = self.spin_caisson_od.value()
        self.params.guide_barrel_id_mm = self.spin_barrel_id.value()
        self.params.funnel_top_dia_mm = self.spin_funnel_top.value()
        self.params.guide_barrel_height_mm = self.spin_barrel_height.value()
        self.params.jacket_chord_od_mm = self.spin_chord_od.value()
        self.params.jacket_chord_thk_mm = self.spin_chord_thk.value()
        self.params.bracket_standoff_mm = self.spin_standoff.value()
        self.params.bracket_plate_thk_mm = self.spin_bracket_thk.value()
        self.params.centralizer_pad_thk_mm = self.spin_pad_thk.value()
        self.params.centralizer_pad_count = self.spin_pad_count.value()
        self.params.liner_material = self.combo_liner.currentData()
        self.params.extreme_wave_slam_force_kn = self.spin_wave_slam.value()
        self.params.viv_cross_flow_fatigue_kn = self.spin_viv.value()

        self._recalculate()

    def _sync_inputs_from_params(self):
        self.spin_caisson_od.setValue(self.params.caisson_od_mm)
        self.spin_barrel_id.setValue(self.params.guide_barrel_id_mm)
        self.spin_funnel_top.setValue(self.params.funnel_top_dia_mm)
        self.spin_barrel_height.setValue(self.params.guide_barrel_height_mm)
        self.spin_chord_od.setValue(self.params.jacket_chord_od_mm)
        self.spin_chord_thk.setValue(self.params.jacket_chord_thk_mm)
        self.spin_standoff.setValue(self.params.bracket_standoff_mm)
        self.spin_bracket_thk.setValue(self.params.bracket_plate_thk_mm)
        self.spin_pad_thk.setValue(self.params.centralizer_pad_thk_mm)
        self.spin_pad_count.setValue(self.params.centralizer_pad_count)
        idx_m = self.combo_liner.findData(self.params.liner_material)
        if idx_m >= 0:
            self.combo_liner.setCurrentIndex(idx_m)
        self.spin_wave_slam.setValue(self.params.extreme_wave_slam_force_kn)
        self.spin_viv.setValue(self.params.viv_cross_flow_fatigue_kn)

    def _recalculate(self):
        engine = OffshoreJacketCaissonGuideEngine(self.params)
        self.report = engine.calculate()
        self.preview.update_data(self.params, self.report)

    def _on_apply_clicked(self):
        self._recalculate()
        self.caisson_guide_applied.emit(self.report)
        self.accept()
