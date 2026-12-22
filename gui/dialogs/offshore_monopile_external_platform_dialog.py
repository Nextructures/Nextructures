"""
gui/dialogs/offshore_monopile_external_platform_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Wind Monopile
External Work Platform & J-Tube Caisson Clamping Collar (Tekla Macro S30).
Shortcut: Ctrl+Alt+Shift+X.
"""

import os
import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.offshore_monopile_external_platform_engine import (
    OffshoreMonopileExternalPlatformParameters, OffshoreMonopileExternalPlatformReport,
    OffshoreMonopileExternalPlatformEngine, MonopileClampType
)


class OffshoreMonopileExternalPlatformPreviewWidget(QWidget):
    """
    Real-time 2D CAD plan canvas rendering monopile circular hull,
    friction clamping collar ring, radial outrigger arms, outer fascia ring,
    grating deck panels, J-Tube caisson guide sleeves, and handrails.
    """

    def __init__(self, params: OffshoreMonopileExternalPlatformParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreMonopileExternalPlatformEngine(params).calculate()
        self.setMinimumSize(480, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreMonopileExternalPlatformParameters, report: OffshoreMonopileExternalPlatformReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor(30, 41, 59), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        max_dim = p.monopile_od_mm + 2.0 * p.platform_width_mm + 1200.0
        scale = min(w, h) / max_dim

        r_mono = (p.monopile_od_mm / 2.0) * scale
        r_outer = r_mono + (p.platform_width_mm * scale)

        # 1. Monopile Central Shell
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawEllipse(QPointF(cx, cy), r_mono, r_mono)

        # 2. Friction Clamping Collar Ring
        collar_r = r_mono + (p.collar_thk_mm * scale)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#f59e0b"), 4))
        painter.drawEllipse(QPointF(cx, cy), collar_r, collar_r)

        # 3. Grating Deck Annulus (Background Fill)
        painter.setBrush(QBrush(QColor(100, 116, 139, 45)))
        painter.setPen(QPen(QColor("#0369a1"), 2))
        painter.drawEllipse(QPointF(cx, cy), r_outer, r_outer)

        # 4. Radial Cantilever Outrigger Beams
        painter.setPen(QPen(QColor("#0284c7"), 3))
        for i in range(p.radial_outrigger_count):
            ang = (2.0 * math.pi * i) / p.radial_outrigger_count
            x1 = cx + collar_r * math.cos(ang)
            y1 = cy + collar_r * math.sin(ang)
            x2 = cx + r_outer * math.cos(ang)
            y2 = cy + r_outer * math.sin(ang)
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        # 5. J-Tube Caisson Guide Sleeves
        j_step = math.pi / 6.0
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.setPen(QPen(QColor("#059669"), 2))
        for i in range(p.jtube_count):
            ang = j_step * (i + 1)
            mid_r = (r_mono + r_outer) / 2.0
            jx = cx + mid_r * math.cos(ang)
            jy = cy + mid_r * math.sin(ang)
            jr = (p.jtube_od_mm / 2.0) * scale
            painter.drawEllipse(QPointF(jx, jy), jr + 4, jr + 4)
            painter.setBrush(QBrush(QColor("#047857")))
            painter.drawEllipse(QPointF(jx, jy), jr, jr)

        # 6. Outer Handrail Perimeter
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#eab308"), 1.5, Qt.PenStyle.DashLine))
        painter.drawEllipse(QPointF(cx, cy), r_outer + 8, r_outer + 8)

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Offshore Monopile External Work Platform (Tekla S30)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"Monopile \u00d8: {p.monopile_od_mm:.0f} mm | Cantilever W: {p.platform_width_mm:.0f} mm | Outriggers: {p.radial_outrigger_count}")
        painter.drawText(20, 64, f"Friction Grip Cap: {r.collar_friction_capacity_kn:.1f} kN vs Vert Load {r.total_factored_vertical_load_kn:.1f} kN (Util: {r.friction_slip_utilization:.3f})")
        painter.drawText(20, 80, f"Outrigger Moment: {r.cantilever_bending_moment_knm:.1f} kN.m | Stress: {r.cantilever_bending_stress_mpa:.1f} MPa (Util: {r.cantilever_bending_utilization:.3f})")
        painter.drawText(20, 96, f"Grating Deflection: {r.grating_deflection_mm:.2f} mm | J-Tube Slam Shear: {r.jtube_guide_shear_stress_mpa:.1f} MPa")

        # Status badge
        is_pass = r.status == "PASS"
        badge_bg = QColor("#10b981") if is_pass else QColor("#ef4444")
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 180, 16, 160, 28), 6, 6)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 180, 16, 160, 28), Qt.AlignmentFlag.AlignCenter,
                         f"{r.status}: UTIL {r.overall_utilization:.3f}")


class OffshoreMonopileExternalPlatformDialog(QDialog):
    """
    Tekla Structures 2022 Parity interactive dialog for Offshore Wind Monopile
    External Work Platform & J-Tube Caisson Clamping Collar (Macro S30 / Ctrl+Alt+Shift+X).
    """

    platform_applied = Signal(dict)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj or {}
        self.params = OffshoreMonopileExternalPlatformParameters()
        self._updating = False

        self.setWindowTitle("Offshore Monopile External Work Platform (Tekla S30) - DNV-ST-0126 / ISO 19902")
        self.resize(1020, 660)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Platform & Monopile
        tab_platform = QWidget()
        form_plat = QFormLayout(tab_platform)

        self.combo_clamp = QComboBox()
        for t in MonopileClampType:
            self.combo_clamp.addItem(t.value.replace("_", " ").title(), t)
        self.combo_clamp.currentIndexChanged.connect(self._on_param_changed)
        form_plat.addRow("Clamp Type:", self.combo_clamp)

        self.spin_mono_od = QDoubleSpinBox()
        self.spin_mono_od.setRange(4000.0, 12000.0)
        self.spin_mono_od.setSuffix(" mm")
        self.spin_mono_od.valueChanged.connect(self._on_param_changed)
        form_plat.addRow("Monopile Outer Dia:", self.spin_mono_od)

        self.spin_plat_w = QDoubleSpinBox()
        self.spin_plat_w.setRange(1200.0, 3500.0)
        self.spin_plat_w.setSuffix(" mm")
        self.spin_plat_w.valueChanged.connect(self._on_param_changed)
        form_plat.addRow("Walkway Radial Width:", self.spin_plat_w)

        self.spin_collar_h = QDoubleSpinBox()
        self.spin_collar_h.setRange(600.0, 2500.0)
        self.spin_collar_h.setSuffix(" mm")
        self.spin_collar_h.valueChanged.connect(self._on_param_changed)
        form_plat.addRow("Collar Axial Height:", self.spin_collar_h)

        self.spin_collar_thk = QDoubleSpinBox()
        self.spin_collar_thk.setRange(20.0, 80.0)
        self.spin_collar_thk.setSuffix(" mm")
        self.spin_collar_thk.valueChanged.connect(self._on_param_changed)
        form_plat.addRow("Collar Plate Thk:", self.spin_collar_thk)

        self.spin_outriggers = QSpinBox()
        self.spin_outriggers.setRange(6, 20)
        self.spin_outriggers.valueChanged.connect(self._on_param_changed)
        form_plat.addRow("Outrigger Beam Count:", self.spin_outriggers)

        self.tabs.addTab(tab_platform, "Platform & Monopile")

        # Tab 2: Bolting & J-Tubes
        tab_bolting = QWidget()
        form_bolt = QFormLayout(tab_bolting)

        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(30.0, 64.0)
        self.spin_bolt_dia.setSuffix(" mm")
        self.spin_bolt_dia.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("Clamping Stud Dia:", self.spin_bolt_dia)

        self.spin_bolt_count = QSpinBox()
        self.spin_bolt_count.setRange(12, 48)
        self.spin_bolt_count.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("Total Clamping Studs:", self.spin_bolt_count)

        self.spin_bolt_preload = QDoubleSpinBox()
        self.spin_bolt_preload.setRange(300.0, 1500.0)
        self.spin_bolt_preload.setSuffix(" kN")
        self.spin_bolt_preload.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("Bolt Pre-Tension Load:", self.spin_bolt_preload)

        self.spin_live_load = QDoubleSpinBox()
        self.spin_live_load.setRange(2.0, 10.0)
        self.spin_live_load.setSuffix(" kPa")
        self.spin_live_load.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("Design Live Load:", self.spin_live_load)

        self.spin_jtube_count = QSpinBox()
        self.spin_jtube_count.setRange(0, 4)
        self.spin_jtube_count.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("J-Tube Caisson Sleeves:", self.spin_jtube_count)

        self.spin_jtube_slam = QDoubleSpinBox()
        self.spin_jtube_slam.setRange(20.0, 200.0)
        self.spin_jtube_slam.setSuffix(" kN")
        self.spin_jtube_slam.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("Wave Slamming Force:", self.spin_jtube_slam)

        self.spin_anodes = QSpinBox()
        self.spin_anodes.setRange(2, 16)
        self.spin_anodes.valueChanged.connect(self._on_param_changed)
        form_bolt.addRow("Sacrificial Anodes:", self.spin_anodes)

        self.tabs.addTab(tab_bolting, "Bolting & J-Tubes")
        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+X)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = OffshoreMonopileExternalPlatformPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_clamp.findData(p.clamp_type)
        if idx >= 0:
            self.combo_clamp.setCurrentIndex(idx)
        self.spin_mono_od.setValue(p.monopile_od_mm)
        self.spin_plat_w.setValue(p.platform_width_mm)
        self.spin_collar_h.setValue(p.collar_height_mm)
        self.spin_collar_thk.setValue(p.collar_thk_mm)
        self.spin_outriggers.setValue(p.radial_outrigger_count)
        self.spin_bolt_dia.setValue(p.clamp_bolt_dia_mm)
        self.spin_bolt_count.setValue(p.clamp_bolt_count)
        self.spin_bolt_preload.setValue(p.clamp_bolt_pretension_kn)
        self.spin_live_load.setValue(p.live_load_kpa)
        self.spin_jtube_count.setValue(p.jtube_count)
        self.spin_jtube_slam.setValue(p.jtube_wave_slam_kn)
        self.spin_anodes.setValue(p.anode_count)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.clamp_type = self.combo_clamp.currentData()
        p.monopile_od_mm = self.spin_mono_od.value()
        p.platform_width_mm = self.spin_plat_w.value()
        p.collar_height_mm = self.spin_collar_h.value()
        p.collar_thk_mm = self.spin_collar_thk.value()
        p.radial_outrigger_count = self.spin_outriggers.value()
        p.clamp_bolt_dia_mm = self.spin_bolt_dia.value()
        p.clamp_bolt_count = self.spin_bolt_count.value()
        p.clamp_bolt_pretension_kn = self.spin_bolt_preload.value()
        p.live_load_kpa = self.spin_live_load.value()
        p.jtube_count = self.spin_jtube_count.value()
        p.jtube_wave_slam_kn = self.spin_jtube_slam.value()
        p.anode_count = self.spin_anodes.value()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreMonopileExternalPlatformEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        is_pass = report.status == "PASS"
        color = "#10b981" if is_pass else "#ef4444"
        self.lbl_status.setText(
            f"Status: {report.status} | Util: {report.overall_utilization:.3f} | Governing: {report.governing_mode}"
        )
        self.lbl_status.setStyleSheet(
            f"padding: 6px; font-weight: bold; border-radius: 4px; background-color: {color}; color: white;"
        )

    def _on_apply(self):
        data = {
            "component": "OffshoreMonopileExternalPlatform",
            "macro": "S30",
            "params": self.params,
            "report": OffshoreMonopileExternalPlatformEngine(self.params).calculate()
        }
        self.platform_applied.emit(data)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            self.accept()
