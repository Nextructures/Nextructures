"""
gui/dialogs/offshore_escape_chute_platform_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore Topsides Cantilever Escape Chute & Lifeboat Muster Platform (Tekla S16 / Ctrl+Shift+F12).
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

from core.offshore_escape_chute_platform_engine import (
    OffshoreEscapeChutePlatformParameters, OffshoreEscapeChutePlatformEngine,
    OffshoreEscapeChutePlatformReport, EscapeChuteDeployType
)


class OffshoreEscapeChutePlatformPreviewWidget(QWidget):
    """Real-time 2D CAD canvas rendering Offshore Escape Chute Platform."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[OffshoreEscapeChutePlatformParameters] = None
        self.report: Optional[OffshoreEscapeChutePlatformReport] = None

    def update_data(self, params: OffshoreEscapeChutePlatformParameters, report: OffshoreEscapeChutePlatformReport):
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

        cx = w * 0.22
        cy = h * 0.46
        scale = min((w - 110) / (p.cantilever_length_mm * 1.15), (h - 100) / 3800.0)

        cant_l_px = p.cantilever_length_mm * scale
        beam_d_px = p.beam_depth_mm * scale
        raker_d_px = max(4.0, p.raker_dia_mm * scale * 0.6)
        chute_dia_px = p.chute_opening_dia_mm * scale

        # Cellar deck root line (Left)
        painter.setPen(QPen(QColor("#475569"), 3.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(cx), 0, int(cx), h)

        # 1. Primary Cantilever Beam (HE 300 B)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawRect(QRectF(cx, cy, cant_l_px, beam_d_px))

        # 2. Diagonal Raker Strut
        raker_x = cx + cant_l_px * 0.65
        raker_y_bottom = cy + 2200.0 * scale
        painter.setPen(QPen(QColor("#64748b"), raker_d_px, Qt.PenStyle.SolidLine))
        painter.drawLine(QPointF(raker_x, cy + beam_d_px), QPointF(cx, raker_y_bottom))

        # Raker Pinned Hinge Node
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.5))
        painter.drawEllipse(QPointF(cx, raker_y_bottom), 8.0, 8.0)
        painter.drawEllipse(QPointF(raker_x, cy + beam_d_px), 7.0, 7.0)

        # 3. Escape Chute Drop Barrel & Storm Hatch
        chute_x = cx + cant_l_px * 0.70
        # Barrel throat
        painter.setBrush(QBrush(QColor("#1e1b4b")))
        painter.setPen(QPen(QColor("#e11d48"), 2.0))
        painter.drawRect(QRectF(chute_x - chute_dia_px / 2.0, cy - 20.0, chute_dia_px, beam_d_px + 40.0))

        # Storm hatch cover (open slightly at angle)
        painter.setBrush(QBrush(QColor("#f43f5e")))
        painter.setPen(QPen(QColor("#fda4af"), 1.8))
        hatch_p = [
            QPointF(chute_x - chute_dia_px / 2.0 - 15.0, cy - 20.0),
            QPointF(chute_x + chute_dia_px / 2.0 + 10.0, cy - 65.0),
            QPointF(chute_x + chute_dia_px / 2.0 + 10.0, cy - 55.0),
            QPointF(chute_x - chute_dia_px / 2.0 - 15.0, cy - 10.0),
        ]
        painter.drawPolygon(hatch_p)

        # 4. Galvanized Muster Floor Grating
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.0))
        painter.drawRect(QRectF(cx, cy - 12.0, cant_l_px, 12.0))

        # 5. Handrail System
        hr_h_px = p.handrail_height_mm * scale
        painter.setPen(QPen(QColor("#facc15"), 2.0))
        # Top rail
        painter.drawLine(int(cx), int(cy - 12.0 - hr_h_px), int(cx + cant_l_px), int(cy - 12.0 - hr_h_px))
        # Mid rail
        painter.drawLine(int(cx), int(cy - 12.0 - hr_h_px / 2.0), int(cx + cant_l_px), int(cy - 12.0 - hr_h_px / 2.0))
        # Stanchions
        for frac in (0.0, 0.25, 0.50, 0.75, 1.0):
            sx = cx + cant_l_px * frac
            painter.drawLine(int(sx), int(cy - 12.0), int(sx), int(cy - 12.0 - hr_h_px))

        # Outboard vertical rail
        painter.drawLine(int(cx + cant_l_px), int(cy - 12.0), int(cx + cant_l_px), int(cy - 12.0 - hr_h_px))

        # 6. Life Raft Container (Mounted inboard)
        raft_x = cx + cant_l_px * 0.35
        raft_y = cy - 12.0 - 45.0
        painter.setBrush(QBrush(QColor("#f97316")))
        painter.setPen(QPen(QColor("#fdba74"), 1.5))
        painter.drawRoundedRect(QRectF(raft_x - 35.0, raft_y, 70.0, 35.0), 12.0, 12.0)
        # Cradle legs
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawLine(int(raft_x - 25.0), int(raft_y + 35.0), int(raft_x - 25.0), int(cy - 12.0))
        painter.drawLine(int(raft_x + 25.0), int(raft_y + 35.0), int(raft_x + 25.0), int(cy - 12.0))

        # Dimension / Status HUD Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(int(cx + cant_l_px / 2.0 - 50), int(cy + beam_d_px + 30), f"L = {p.cantilever_length_mm:.0f}mm")
        painter.drawText(int(chute_x - 45), int(cy + beam_d_px + 70), f"Chute \u00d8{p.chute_opening_dia_mm:.0f}mm")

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


class OffshoreEscapeChutePlatformDialog(QDialog):
    """Configuration Dialog for Offshore Escape Chute Platform (Tekla S16)."""
    applied = Signal(object)
    escape_chute_applied = applied

    def __init__(self, initial_params: Optional[OffshoreEscapeChutePlatformParameters] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Topsides Cantilever Escape Chute & Muster Platform (Tekla S16)")
        self.resize(920, 560)
        self.params = initial_params or OffshoreEscapeChutePlatformParameters()
        self.engine = OffshoreEscapeChutePlatformEngine(self.params)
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

        # Tab 1: Platform & Frame Dimensions
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_type = QComboBox()
        for t in EscapeChuteDeployType:
            self.combo_type.addItem(t.value, t)
        form_geom.addRow("Chute Deployment:", self.combo_type)

        self.spin_cant_len = QDoubleSpinBox()
        self.spin_cant_len.setRange(2500.0, 8000.0)
        self.spin_cant_len.setSingleStep(100.0)
        self.spin_cant_len.setValue(self.params.cantilever_length_mm)
        self.spin_cant_len.setSuffix(" mm")
        form_geom.addRow("Cantilever Extension (L):", self.spin_cant_len)

        self.spin_plat_w = QDoubleSpinBox()
        self.spin_plat_w.setRange(2000.0, 6000.0)
        self.spin_plat_w.setSingleStep(100.0)
        self.spin_plat_w.setValue(self.params.platform_width_mm)
        self.spin_plat_w.setSuffix(" mm")
        form_geom.addRow("Platform Muster Width:", self.spin_plat_w)

        self.spin_beam_d = QDoubleSpinBox()
        self.spin_beam_d.setRange(200.0, 600.0)
        self.spin_beam_d.setValue(self.params.beam_depth_mm)
        self.spin_beam_d.setSuffix(" mm")
        form_geom.addRow("Cantilever Beam Depth:", self.spin_beam_d)

        self.spin_raker_dia = QDoubleSpinBox()
        self.spin_raker_dia.setRange(140.0, 400.0)
        self.spin_raker_dia.setValue(self.params.raker_dia_mm)
        self.spin_raker_dia.setSuffix(" mm")
        form_geom.addRow("Raker Strut CHS Dia:", self.spin_raker_dia)

        self.spin_chute_dia = QDoubleSpinBox()
        self.spin_chute_dia.setRange(1000.0, 2200.0)
        self.spin_chute_dia.setValue(self.params.chute_opening_dia_mm)
        self.spin_chute_dia.setSuffix(" mm")
        form_geom.addRow("Escape Chute Drop Throat:", self.spin_chute_dia)

        tabs.addTab(tab_geom, "Platform & Frame")

        # Tab 2: Muster Live & Chute Dynamic Loads
        tab_loads = QWidget()
        form_loads = QFormLayout(tab_loads)

        self.spin_live_load = QDoubleSpinBox()
        self.spin_live_load.setRange(2.0, 10.0)
        self.spin_live_load.setValue(self.params.muster_live_load_kpa)
        self.spin_live_load.setSuffix(" kPa")
        form_loads.addRow("Muster Live Load (NORSOK):", self.spin_live_load)

        self.spin_chute_load = QDoubleSpinBox()
        self.spin_chute_load.setRange(20.0, 150.0)
        self.spin_chute_load.setValue(self.params.chute_dynamic_load_kn)
        self.spin_chute_load.setSuffix(" kN")
        form_loads.addRow("Chute Deployment Impact:", self.spin_chute_load)

        self.spin_handrail = QDoubleSpinBox()
        self.spin_handrail.setRange(900.0, 1400.0)
        self.spin_handrail.setValue(self.params.handrail_height_mm)
        self.spin_handrail.setSuffix(" mm")
        form_loads.addRow("Safety Handrail Height:", self.spin_handrail)

        tabs.addTab(tab_loads, "Muster Loads")

        left_layout.addWidget(tabs)

        # Engineering Report Group
        grp_report = QGroupBox("SOLAS III / DNV-OS-E406 Verification")
        lay_rep = QGridLayout(grp_report)

        self.lbl_beam_bend = QLabel("-")
        self.lbl_beam_shear = QLabel("-")
        self.lbl_raker_buckle = QLabel("-")
        self.lbl_defl = QLabel("-")
        self.lbl_rim = QLabel("-")

        lay_rep.addWidget(QLabel("Cantilever Beam Bending:"), 0, 0)
        lay_rep.addWidget(self.lbl_beam_bend, 0, 1)
        lay_rep.addWidget(QLabel("Cantilever Beam Shear:"), 1, 0)
        lay_rep.addWidget(self.lbl_beam_shear, 1, 1)
        lay_rep.addWidget(QLabel("Raker Strut Buckling:"), 2, 0)
        lay_rep.addWidget(self.lbl_raker_buckle, 2, 1)
        lay_rep.addWidget(QLabel("Cantilever Tip Deflection:"), 3, 0)
        lay_rep.addWidget(self.lbl_defl, 3, 1)
        lay_rep.addWidget(QLabel("Chute Opening Rim Stress:"), 4, 0)
        lay_rep.addWidget(self.lbl_rim, 4, 1)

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
        self.canvas = OffshoreEscapeChutePlatformPreviewWidget(self)
        main_layout.addWidget(self.canvas, 2)

        # Wire inputs to live recalculation
        self.combo_type.currentIndexChanged.connect(self._update_calculation)
        self.spin_cant_len.valueChanged.connect(self._update_calculation)
        self.spin_plat_w.valueChanged.connect(self._update_calculation)
        self.spin_beam_d.valueChanged.connect(self._update_calculation)
        self.spin_raker_dia.valueChanged.connect(self._update_calculation)
        self.spin_chute_dia.valueChanged.connect(self._update_calculation)
        self.spin_live_load.valueChanged.connect(self._update_calculation)
        self.spin_chute_load.valueChanged.connect(self._update_calculation)
        self.spin_handrail.valueChanged.connect(self._update_calculation)

    def _update_calculation(self):
        p = self.params
        p.chute_type = self.combo_type.currentData()
        p.cantilever_length_mm = self.spin_cant_len.value()
        p.platform_width_mm = self.spin_plat_w.value()
        p.beam_depth_mm = self.spin_beam_d.value()
        p.raker_dia_mm = self.spin_raker_dia.value()
        p.chute_opening_dia_mm = self.spin_chute_dia.value()
        p.muster_live_load_kpa = self.spin_live_load.value()
        p.chute_dynamic_load_kn = self.spin_chute_load.value()
        p.handrail_height_mm = self.spin_handrail.value()

        self.engine.params = p
        self.current_report = self.engine.calculate()
        r = self.current_report

        self.lbl_beam_bend.setText(f"{r.cantilever_bending_stress_mpa:.1f} MPa (Util: {r.cantilever_bending_utilization:.3f})")
        self.lbl_beam_shear.setText(f"{r.cantilever_shear_stress_mpa:.1f} MPa (Util: {r.cantilever_shear_utilization:.3f})")
        self.lbl_raker_buckle.setText(f"{r.raker_compression_kn:.1f} kN (Util: {r.raker_buckling_utilization:.3f})")
        self.lbl_defl.setText(f"{r.tip_deflection_mm:.1f} mm (Util: {r.deflection_utilization:.3f})")
        self.lbl_rim.setText(f"{r.chute_rim_stress_mpa:.1f} MPa (Util: {r.chute_rim_utilization:.3f})")

        self.canvas.update_data(p, r)

    def _on_apply(self):
        self._update_calculation()
        self.applied.emit(self.params)
