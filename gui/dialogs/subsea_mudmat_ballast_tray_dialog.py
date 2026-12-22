"""
gui/dialogs/subsea_mudmat_ballast_tray_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Mudmat Ballast Tray & Clump Weight Receptacle (Tekla 1028 / Ctrl+Shift+F5).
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

from core.subsea_mudmat_ballast_tray_engine import (
    SubseaMudmatBallastTrayParameters, SubseaMudmatBallastTrayEngine,
    SubseaMudmatBallastTrayReport, BallastMaterialType
)


class SubseaMudmatBallastTrayPreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Subsea Mudmat Ballast Tray & Clump Weight Receptacle."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[SubseaMudmatBallastTrayParameters] = None
        self.report: Optional[SubseaMudmatBallastTrayReport] = None

    def update_data(self, params: SubseaMudmatBallastTrayParameters, report: SubseaMudmatBallastTrayReport):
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
        cy = h * 0.50
        scale = min((w - 60) / (p.mudmat_length_mm * 1.15), (h - 60) / (p.mudmat_width_mm * 1.15))

        ml_px = p.mudmat_length_mm * scale
        mw_px = p.mudmat_width_mm * scale

        # 1. Mudmat Outer Perimeter Grillage Frame
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawRect(QRectF(cx - ml_px / 2.0, cy - mw_px / 2.0, ml_px, mw_px))

        # 2. Central Division Cruciform Beams
        painter.setPen(QPen(QColor("#64748b"), 2.0))
        painter.drawLine(int(cx - ml_px / 2.0), int(cy), int(cx + ml_px / 2.0), int(cy))
        painter.drawLine(int(cx), int(cy - mw_px / 2.0), int(cx), int(cy + mw_px / 2.0))

        # 3. Modular Ballast Pockets & Clump Weight Blocks (4 quadrants)
        gap_px = 8.0
        bw_px = (ml_px / 2.0) - gap_px * 2.0
        bh_px = (mw_px / 2.0) - gap_px * 2.0

        pockets_coords = [
            (cx - ml_px / 4.0 - gap_px / 2.0, cy - mw_px / 4.0 - gap_px / 2.0),
            (cx + ml_px / 4.0 + gap_px / 2.0, cy - mw_px / 4.0 - gap_px / 2.0),
            (cx - ml_px / 4.0 - gap_px / 2.0, cy + mw_px / 4.0 + gap_px / 2.0),
            (cx + ml_px / 4.0 + gap_px / 2.0, cy + mw_px / 4.0 + gap_px / 2.0),
        ]

        painter.setBrush(QBrush(QColor("#78716c")))  # Concrete / cast iron grey
        painter.setPen(QPen(QColor("#a8a29e"), 1.5))
        for px, py in pockets_coords:
            painter.drawRoundedRect(QRectF(px - bw_px / 2.0, py - bh_px / 2.0, bw_px, bh_px), 4.0, 4.0)

        # 4. Drainage Perforations on Tray Floor
        painter.setPen(QPen(QColor("#38bdf8"), 1.0, Qt.PenStyle.DotLine))
        for px, py in pockets_coords:
            for dx in [-bw_px * 0.25, 0.0, bw_px * 0.25]:
                for dy in [-bh_px * 0.25, 0.0, bh_px * 0.25]:
                    painter.drawEllipse(QPointF(px + dx, py + dy), 2.5, 2.5)

        # 5. Corner Ballast Guide Horns (4 corners)
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#fbbf24"), 1.2))
        horn_size = 14.0
        corners = [
            (cx - ml_px / 2.0 + 4, cy - mw_px / 2.0 + 4),
            (cx + ml_px / 2.0 - horn_size - 4, cy - mw_px / 2.0 + 4),
            (cx - ml_px / 2.0 + 4, cy + mw_px / 2.0 - horn_size - 4),
            (cx + ml_px / 2.0 - horn_size - 4, cy + mw_px / 2.0 - horn_size - 4),
        ]
        for hx, hy in corners:
            painter.drawRect(QRectF(hx, hy, horn_size, horn_size))

        # 6. Rigging Lifting Padeyes (4 corners)
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.setPen(QPen(QColor("#fef08a"), 1.0))
        for hx, hy in corners:
            painter.drawEllipse(QPointF(hx + horn_size / 2.0, hy + horn_size / 2.0), 3.5, 3.5)

        # 7. Sacrificial Zinc Anodes
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#f8fafc"), 1.0))
        for ax in [cx - ml_px * 0.35, cx, cx + ml_px * 0.35]:
            painter.drawRect(QRectF(ax - 8.0, cy - mw_px / 2.0 - 12.0, 16.0, 8.0))
            painter.drawRect(QRectF(ax - 8.0, cy + mw_px / 2.0 + 4.0, 16.0, 8.0))

        # Text Dimension Labels
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(QRectF(cx - ml_px / 2.0, cy + mw_px / 2.0 + 16.0, ml_px, 18.0),
                         Qt.AlignmentFlag.AlignCenter, f"Length {p.mudmat_length_mm:.0f} mm")
        painter.drawText(QRectF(cx - ml_px / 2.0 - 110.0, cy - 10.0, 100.0, 20.0),
                         Qt.AlignmentFlag.AlignRight, f"Width {p.mudmat_width_mm:.0f} mm")

        # 8. HUD Engineering Data Box
        hud_w = 230
        hud_h = 95
        hud_x = w - hud_w - 15
        hud_y = 15

        painter.setBrush(QBrush(QColor(15, 23, 42, 225)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(QRectF(hud_x, hud_y, hud_w, hud_h), 6.0, 6.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(hud_x + 10, hud_y + 18, f"Total Ballast: {r.total_ballast_mass_tonnes:.1f} tonnes")
        painter.drawText(hud_x + 10, hud_y + 34, f"Sliding Capacity: {r.geotechnical_sliding_capacity_kn:.1f} kN")
        painter.drawText(hud_x + 10, hud_y + 50, f"Sliding FOS: {r.sliding_factor_of_safety:.2f} (Util: {r.sliding_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 66, f"Seabed Bearing: {r.mudmat_bearing_pressure_kpa:.1f} kPa ({r.bearing_utilization * 100:.1f}%)")
        painter.drawText(hud_x + 10, hud_y + 82, f"Floor Plate Flex: {r.tray_floor_bending_stress_mpa:.1f} MPa ({r.tray_floor_utilization * 100:.1f}%)")

        # 9. Status & Utilization Badge
        badge_color = QColor("#22c55e") if r.status == "PASS" else QColor("#ef4444")
        painter.setBrush(QBrush(badge_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(15, 15, 170, 30), 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(15, 15, 170, 30), Qt.AlignmentFlag.AlignCenter,
                         f"{r.status} (UR: {r.overall_utilization:.3f})")


class SubseaMudmatBallastTrayDialog(QDialog):
    """
    Parameter configuration dialog for Subsea Mudmat Ballast Tray & Clump Weight Receptacle (Tekla 1028).
    """
    ballast_tray_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Mudmat Ballast Tray & Clump Weight Receptacle (Tekla 1028)")
        self.resize(920, 620)
        self.params = SubseaMudmatBallastTrayParameters()
        self.report: Optional[SubseaMudmatBallastTrayReport] = None
        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QHBoxLayout(self)

        # Left Column: Tabs
        left_layout = QVBoxLayout()
        tabs = QTabWidget()

        # Tab 1: Mudmat Frame & Tray
        tab_frame = QWidget()
        form_frame = QFormLayout(tab_frame)

        self.spin_mudmat_len = QDoubleSpinBox()
        self.spin_mudmat_len.setRange(3000.0, 18000.0)
        self.spin_mudmat_len.setValue(self.params.mudmat_length_mm)
        self.spin_mudmat_len.setSuffix(" mm")
        self.spin_mudmat_len.valueChanged.connect(self._on_values_changed)
        form_frame.addRow("Mudmat Length:", self.spin_mudmat_len)

        self.spin_mudmat_width = QDoubleSpinBox()
        self.spin_mudmat_width.setRange(2000.0, 10000.0)
        self.spin_mudmat_width.setValue(self.params.mudmat_width_mm)
        self.spin_mudmat_width.setSuffix(" mm")
        self.spin_mudmat_width.valueChanged.connect(self._on_values_changed)
        form_frame.addRow("Mudmat Width:", self.spin_mudmat_width)

        self.spin_tray_depth = QDoubleSpinBox()
        self.spin_tray_depth.setRange(300.0, 1500.0)
        self.spin_tray_depth.setValue(self.params.tray_depth_mm)
        self.spin_tray_depth.setSuffix(" mm")
        self.spin_tray_depth.valueChanged.connect(self._on_values_changed)
        form_frame.addRow("Ballast Tray Depth:", self.spin_tray_depth)

        self.spin_floor_thk = QDoubleSpinBox()
        self.spin_floor_thk.setRange(12.0, 60.0)
        self.spin_floor_thk.setValue(self.params.floor_plate_thk_mm)
        self.spin_floor_thk.setSuffix(" mm")
        self.spin_floor_thk.valueChanged.connect(self._on_values_changed)
        form_frame.addRow("Floor Plate Thickness:", self.spin_floor_thk)

        tabs.addTab(tab_frame, "Mudmat Frame")

        # Tab 2: Clump Weights & Ballast Material
        tab_ballast = QWidget()
        form_ballast = QFormLayout(tab_ballast)

        self.spin_clump_mass = QDoubleSpinBox()
        self.spin_clump_mass.setRange(2.0, 50.0)
        self.spin_clump_mass.setValue(self.params.clump_mass_per_pocket_tonnes)
        self.spin_clump_mass.setSuffix(" tonnes")
        self.spin_clump_mass.valueChanged.connect(self._on_values_changed)
        form_ballast.addRow("Clump Mass Per Pocket:", self.spin_clump_mass)

        self.combo_ballast = QComboBox()
        for b in BallastMaterialType:
            self.combo_ballast.addItem(b.value, b)
        self.combo_ballast.currentIndexChanged.connect(self._on_values_changed)
        form_ballast.addRow("Ballast Material:", self.combo_ballast)

        self.spin_drain_ratio = QDoubleSpinBox()
        self.spin_drain_ratio.setRange(0.05, 0.40)
        self.spin_drain_ratio.setValue(self.params.drainage_perforation_ratio)
        self.spin_drain_ratio.setSingleStep(0.05)
        self.spin_drain_ratio.valueChanged.connect(self._on_values_changed)
        form_ballast.addRow("Drainage Perforation:", self.spin_drain_ratio)

        tabs.addTab(tab_ballast, "Clump Weights")

        # Tab 3: Geotechnics & Stability
        tab_geo = QWidget()
        form_geo = QFormLayout(tab_geo)

        self.spin_fric_coeff = QDoubleSpinBox()
        self.spin_fric_coeff.setRange(0.15, 0.60)
        self.spin_fric_coeff.setValue(self.params.seabed_sliding_friction_coeff)
        self.spin_fric_coeff.setSingleStep(0.05)
        self.spin_fric_coeff.valueChanged.connect(self._on_values_changed)
        form_geo.addRow("Soil Interface Friction:", self.spin_fric_coeff)

        self.spin_su = QDoubleSpinBox()
        self.spin_su.setRange(5.0, 150.0)
        self.spin_su.setValue(self.params.seabed_undrained_shear_su_kpa)
        self.spin_su.setSuffix(" kPa")
        self.spin_su.valueChanged.connect(self._on_values_changed)
        form_geo.addRow("Soil Shear Strength (su):", self.spin_su)

        self.spin_piping_thrust = QDoubleSpinBox()
        self.spin_piping_thrust.setRange(50.0, 1500.0)
        self.spin_piping_thrust.setValue(self.params.horizontal_piping_thrust_kn)
        self.spin_piping_thrust.setSuffix(" kN")
        self.spin_piping_thrust.valueChanged.connect(self._on_values_changed)
        form_geo.addRow("Pipeline Thermal Thrust:", self.spin_piping_thrust)

        self.spin_drag_force = QDoubleSpinBox()
        self.spin_drag_force.setRange(10.0, 500.0)
        self.spin_drag_force.setValue(self.params.wave_current_seabed_drag_kn)
        self.spin_drag_force.setSuffix(" kN")
        self.spin_drag_force.valueChanged.connect(self._on_values_changed)
        form_geo.addRow("Wave/Current Drag Force:", self.spin_drag_force)

        tabs.addTab(tab_geo, "Geotechnics")

        left_layout.addWidget(tabs)

        # Dialog Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Tekla 1028)")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)

        left_layout.addLayout(btn_layout)
        main_layout.addLayout(left_layout, 1)

        # Right Column: Live 2D Preview Canvas
        self.preview = SubseaMudmatBallastTrayPreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _on_values_changed(self):
        self.params.mudmat_length_mm = self.spin_mudmat_len.value()
        self.params.mudmat_width_mm = self.spin_mudmat_width.value()
        self.params.tray_depth_mm = self.spin_tray_depth.value()
        self.params.floor_plate_thk_mm = self.spin_floor_thk.value()
        self.params.clump_mass_per_pocket_tonnes = self.spin_clump_mass.value()
        self.params.ballast_type = self.combo_ballast.currentData()
        self.params.drainage_perforation_ratio = self.spin_drain_ratio.value()
        self.params.seabed_sliding_friction_coeff = self.spin_fric_coeff.value()
        self.params.seabed_undrained_shear_su_kpa = self.spin_su.value()
        self.params.horizontal_piping_thrust_kn = self.spin_piping_thrust.value()
        self.params.wave_current_seabed_drag_kn = self.spin_drag_force.value()

        self._recalculate()

    def _sync_inputs_from_params(self):
        self.spin_mudmat_len.setValue(self.params.mudmat_length_mm)
        self.spin_mudmat_width.setValue(self.params.mudmat_width_mm)
        self.spin_tray_depth.setValue(self.params.tray_depth_mm)
        self.spin_floor_thk.setValue(self.params.floor_plate_thk_mm)
        self.spin_clump_mass.setValue(self.params.clump_mass_per_pocket_tonnes)
        idx_b = self.combo_ballast.findData(self.params.ballast_type)
        if idx_b >= 0:
            self.combo_ballast.setCurrentIndex(idx_b)
        self.spin_drain_ratio.setValue(self.params.drainage_perforation_ratio)
        self.spin_fric_coeff.setValue(self.params.seabed_sliding_friction_coeff)
        self.spin_su.setValue(self.params.seabed_undrained_shear_su_kpa)
        self.spin_piping_thrust.setValue(self.params.horizontal_piping_thrust_kn)
        self.spin_drag_force.setValue(self.params.wave_current_seabed_drag_kn)

    def _recalculate(self):
        engine = SubseaMudmatBallastTrayEngine(self.params)
        self.report = engine.calculate()
        self.preview.update_data(self.params, self.report)

    def _on_apply_clicked(self):
        self._recalculate()
        self.ballast_tray_applied.emit(self.report)
        self.accept()
