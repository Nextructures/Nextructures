"""
gui/dialogs/subsea_wellhead_debris_cap_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Wellhead Protective Debris Cap & ROV Receptacle (Tekla 1025 / Ctrl+Shift+F11).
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

from core.subsea_wellhead_debris_cap_engine import (
    SubseaWellheadDebrisCapParameters, SubseaWellheadDebrisCapEngine,
    SubseaWellheadDebrisCapReport, DebrisCapLockingMechanism
)


class SubseaWellheadDebrisCapPreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Subsea Wellhead Protective Debris Cap."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[SubseaWellheadDebrisCapParameters] = None
        self.report: Optional[SubseaWellheadDebrisCapReport] = None

    def update_data(self, params: SubseaWellheadDebrisCapParameters, report: SubseaWellheadDebrisCapReport):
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
        cy = h * 0.62
        scale = min((w - 90) / (p.rov_cage_od_mm * 1.25), (h - 90) / (p.dome_height_mm + p.rov_mandrel_height_mm + 350.0))

        wh_dia_px = p.wellhead_housing_dia_mm * scale
        dome_od_px = p.dome_shell_od_mm * scale
        dome_h_px = p.dome_height_mm * scale
        mandrel_dia_px = p.rov_mandrel_dia_mm * scale
        mandrel_h_px = p.rov_mandrel_height_mm * scale
        cage_od_px = p.rov_cage_od_mm * scale

        # Centerline
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx), int(cy - dome_h_px - mandrel_h_px - 30), int(cx), int(cy + 120))

        # 1. 18-3/4" Wellhead Housing Mating Stub (Bottom)
        wh_left = cx - wh_dia_px / 2.0
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#334155"), 2.0))
        painter.drawRect(QRectF(wh_left, cy, wh_dia_px, 90.0 * scale))

        # 2. Base Guide Skirt
        skirt_w = (p.wellhead_housing_dia_mm + 50.0) * scale
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        painter.drawRect(QRectF(cx - skirt_w / 2.0, cy - 40.0 * scale, skirt_w, 40.0 * scale))

        # 3. Main Protective Conical Dome Shell
        dome_pts = [
            QPointF(cx - dome_od_px / 2.0, cy - 40.0 * scale),
            QPointF(cx - mandrel_dia_px * 0.8, cy - dome_h_px),
            QPointF(cx + mandrel_dia_px * 0.8, cy - dome_h_px),
            QPointF(cx + dome_od_px / 2.0, cy - 40.0 * scale),
        ]
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 2.0))
        painter.drawPolygon(dome_pts)

        # 4. Central ROV Running Tool Receptacle Mandrel
        mandrel_y = cy - dome_h_px - mandrel_h_px
        painter.setBrush(QBrush(QColor("#38bdf8")))
        painter.setPen(QPen(QColor("#0284c7"), 2.0))
        painter.drawRect(QRectF(cx - mandrel_dia_px / 2.0, mandrel_y, mandrel_dia_px, mandrel_h_px))

        # API 17H Dual Latch Profile Keyway
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.drawRect(QRectF(cx - mandrel_dia_px * 0.6, mandrel_y + mandrel_h_px * 0.25, mandrel_dia_px * 1.2, 22.0 * scale))

        # 5. ROV Manipulator Perimeter Grab Bar Ring & Stanchions
        cage_y = cy - dome_h_px * 0.70
        bar_r = max(3.0, p.rov_grab_bar_dia_mm * scale * 0.5)

        # Stanchions
        painter.setPen(QPen(QColor("#eab308"), 2.0))
        painter.drawLine(QPointF(cx - cage_od_px / 2.0, cage_y), QPointF(cx - dome_od_px * 0.40, cy - 40.0 * scale))
        painter.drawLine(QPointF(cx + cage_od_px / 2.0, cage_y), QPointF(cx + dome_od_px * 0.40, cy - 40.0 * scale))

        # Grab bar cross-sections
        painter.setBrush(QBrush(QColor("#facc15")))
        painter.setPen(QPen(QColor("#ca8a04"), 1.5))
        painter.drawEllipse(QPointF(cx - cage_od_px / 2.0, cage_y), bar_r, bar_r)
        painter.drawEllipse(QPointF(cx + cage_od_px / 2.0, cage_y), bar_r, bar_r)

        # Connective Grab Rail arc
        painter.setPen(QPen(QColor("#facc15"), 3.0))
        painter.drawArc(QRectF(cx - cage_od_px / 2.0, cage_y - 15.0, cage_od_px, 30.0), 0, 180 * 16)

        # 6. Check Valve & Lock Indicator
        # Valve (Left)
        v_x = cx - dome_od_px * 0.30
        v_y = cy - dome_h_px * 0.50
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.setPen(QPen(QColor("#34d399"), 1.2))
        painter.drawRect(QRectF(v_x - 10.0, v_y - 20.0, 20.0, 20.0))

        # Pop-Up Lock Pin (Right)
        pin_x = cx + dome_od_px * 0.30
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#f87171"), 1.2))
        painter.drawRect(QRectF(pin_x - 6.0, v_y - 25.0, 12.0, 25.0))

        # 7. Sacrificial Anode Blocks
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.2))
        painter.drawRect(QRectF(cx - dome_od_px * 0.42, cy - 25.0 * scale, 30.0, 15.0))
        painter.drawRect(QRectF(cx + dome_od_px * 0.42 - 30.0, cy - 25.0 * scale, 30.0, 15.0))

        # Dimension / Status Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(int(cx - dome_od_px / 2.0), int(cy + 45), f"18-3/4\" Wellhead (\u00d8{p.wellhead_housing_dia_mm:.0f}mm)")
        painter.drawText(int(cx + 20), int(mandrel_y - 10), f"API 17H Receptacle (\u00d8{p.rov_mandrel_dia_mm:.0f}mm)")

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


class SubseaWellheadDebrisCapDialog(QDialog):
    """Configuration Dialog for Subsea Wellhead Debris Cap (Tekla 1025)."""
    applied = Signal(object)
    debris_cap_applied = applied

    def __init__(self, initial_params: Optional[SubseaWellheadDebrisCapParameters] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Wellhead Protective Debris Cap & ROV Receptacle (Tekla 1025)")
        self.resize(920, 560)
        self.params = initial_params or SubseaWellheadDebrisCapParameters()
        self.engine = SubseaWellheadDebrisCapEngine(self.params)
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

        # Tab 1: Dome & Housing Dimensions
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_type = QComboBox()
        for t in DebrisCapLockingMechanism:
            self.combo_type.addItem(t.value, t)
        form_geom.addRow("Locking Mechanism:", self.combo_type)

        self.spin_wh_dia = QDoubleSpinBox()
        self.spin_wh_dia.setRange(500.0, 1200.0)
        self.spin_wh_dia.setValue(self.params.wellhead_housing_dia_mm)
        self.spin_wh_dia.setSuffix(" mm")
        form_geom.addRow("Wellhead Housing Dia:", self.spin_wh_dia)

        self.spin_dome_od = QDoubleSpinBox()
        self.spin_dome_od.setRange(600.0, 1400.0)
        self.spin_dome_od.setValue(self.params.dome_shell_od_mm)
        self.spin_dome_od.setSuffix(" mm")
        form_geom.addRow("Dome Cover Shell OD:", self.spin_dome_od)

        self.spin_dome_h = QDoubleSpinBox()
        self.spin_dome_h.setRange(350.0, 1200.0)
        self.spin_dome_h.setValue(self.params.dome_height_mm)
        self.spin_dome_h.setSuffix(" mm")
        form_geom.addRow("Dome Shell Height:", self.spin_dome_h)

        self.spin_dome_thk = QDoubleSpinBox()
        self.spin_dome_thk.setRange(8.0, 35.0)
        self.spin_dome_thk.setValue(self.params.dome_thk_mm)
        self.spin_dome_thk.setSuffix(" mm")
        form_geom.addRow("Dome Shell Thickness:", self.spin_dome_thk)

        tabs.addTab(tab_geom, "Dome & Housing")

        # Tab 2: ROV Tooling & Loads
        tab_rov = QWidget()
        form_rov = QFormLayout(tab_rov)

        self.spin_mandrel_dia = QDoubleSpinBox()
        self.spin_mandrel_dia.setRange(140.0, 350.0)
        self.spin_mandrel_dia.setValue(self.params.rov_mandrel_dia_mm)
        self.spin_mandrel_dia.setSuffix(" mm")
        form_rov.addRow("API 17H Mandrel Hub Dia:", self.spin_mandrel_dia)

        self.spin_mandrel_h = QDoubleSpinBox()
        self.spin_mandrel_h.setRange(200.0, 700.0)
        self.spin_mandrel_h.setValue(self.params.rov_mandrel_height_mm)
        self.spin_mandrel_h.setSuffix(" mm")
        form_rov.addRow("Mandrel Stick-Up Height:", self.spin_mandrel_h)

        self.spin_cage_od = QDoubleSpinBox()
        self.spin_cage_od.setRange(800.0, 1600.0)
        self.spin_cage_od.setValue(self.params.rov_cage_od_mm)
        self.spin_cage_od.setSuffix(" mm")
        form_rov.addRow("ROV Grab Bar Cage OD:", self.spin_cage_od)

        self.spin_silt_load = QDoubleSpinBox()
        self.spin_silt_load.setRange(5.0, 80.0)
        self.spin_silt_load.setValue(self.params.silt_drop_load_kn)
        self.spin_silt_load.setSuffix(" kN")
        form_rov.addRow("Silt Drop Weight Load:", self.spin_silt_load)

        self.spin_rov_pull = QDoubleSpinBox()
        self.spin_rov_pull.setRange(1.0, 25.0)
        self.spin_rov_pull.setValue(self.params.rov_pull_load_kn)
        self.spin_rov_pull.setSuffix(" kN")
        form_rov.addRow("ROV Manipulator Pull Load:", self.spin_rov_pull)

        tabs.addTab(tab_rov, "ROV Tooling & Loads")

        left_layout.addWidget(tabs)

        # Engineering Report Group
        grp_report = QGroupBox("API Spec 17D / API RP 17H Verification")
        lay_rep = QGridLayout(grp_report)

        self.lbl_dome_crush = QLabel("-")
        self.lbl_mandrel = QLabel("-")
        self.lbl_grab_bar = QLabel("-")
        self.lbl_dog_shear = QLabel("-")
        self.lbl_seal = QLabel("-")

        lay_rep.addWidget(QLabel("Dome Silt Load Stress:"), 0, 0)
        lay_rep.addWidget(self.lbl_dome_crush, 0, 1)
        lay_rep.addWidget(QLabel("Running Tool Mandrel:"), 1, 0)
        lay_rep.addWidget(self.lbl_mandrel, 1, 1)
        lay_rep.addWidget(QLabel("ROV Grab Bar Bending:"), 2, 0)
        lay_rep.addWidget(self.lbl_grab_bar, 2, 1)
        lay_rep.addWidget(QLabel("Collet Dogs Shear:"), 3, 0)
        lay_rep.addWidget(self.lbl_dog_shear, 3, 1)
        lay_rep.addWidget(QLabel("Wiper Seal Pressure:"), 4, 0)
        lay_rep.addWidget(self.lbl_seal, 4, 1)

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
        self.canvas = SubseaWellheadDebrisCapPreviewWidget(self)
        main_layout.addWidget(self.canvas, 2)

        # Wire inputs to live recalculation
        self.combo_type.currentIndexChanged.connect(self._update_calculation)
        self.spin_wh_dia.valueChanged.connect(self._update_calculation)
        self.spin_dome_od.valueChanged.connect(self._update_calculation)
        self.spin_dome_h.valueChanged.connect(self._update_calculation)
        self.spin_dome_thk.valueChanged.connect(self._update_calculation)
        self.spin_mandrel_dia.valueChanged.connect(self._update_calculation)
        self.spin_mandrel_h.valueChanged.connect(self._update_calculation)
        self.spin_cage_od.valueChanged.connect(self._update_calculation)
        self.spin_silt_load.valueChanged.connect(self._update_calculation)
        self.spin_rov_pull.valueChanged.connect(self._update_calculation)

    def _update_calculation(self):
        p = self.params
        p.locking_type = self.combo_type.currentData()
        p.wellhead_housing_dia_mm = self.spin_wh_dia.value()
        p.dome_shell_od_mm = self.spin_dome_od.value()
        p.dome_height_mm = self.spin_dome_h.value()
        p.dome_thk_mm = self.spin_dome_thk.value()
        p.rov_mandrel_dia_mm = self.spin_mandrel_dia.value()
        p.rov_mandrel_height_mm = self.spin_mandrel_h.value()
        p.rov_cage_od_mm = self.spin_cage_od.value()
        p.silt_drop_load_kn = self.spin_silt_load.value()
        p.rov_pull_load_kn = self.spin_rov_pull.value()

        self.engine.params = p
        self.current_report = self.engine.calculate()
        r = self.current_report

        self.lbl_dome_crush.setText(f"{r.dome_crush_stress_mpa:.1f} MPa (Util: {r.dome_crush_utilization:.3f})")
        self.lbl_mandrel.setText(f"{r.mandrel_pull_stress_mpa:.1f} MPa (Util: {r.mandrel_pull_utilization:.3f})")
        self.lbl_grab_bar.setText(f"{r.grab_bar_bending_stress_mpa:.1f} MPa (Util: {r.grab_bar_bending_utilization:.3f})")
        self.lbl_dog_shear.setText(f"{r.dog_shear_stress_mpa:.1f} MPa (Util: {r.dog_shear_utilization:.3f})")
        self.lbl_seal.setText(f"{r.seal_contact_pressure_mpa:.1f} MPa (Util: {r.seal_contact_utilization:.3f})")

        self.canvas.update_data(p, r)

    def _on_apply(self):
        self._update_calculation()
        self.applied.emit(self.params)
