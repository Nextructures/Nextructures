"""
gui/dialogs/offshore_wind_tp_rest_platform_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore Wind TP Internal Intermediate Rest Platform & Grating Trapdoor (Tekla S27 / Ctrl+Alt+F6).
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPaintEvent
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QDoubleSpinBox, QSpinBox, QComboBox,
    QPushButton, QGroupBox, QFormLayout
)

from core.offshore_wind_tp_rest_platform_engine import (
    OffshoreWindTpRestPlatformParameters, OffshoreWindTpRestPlatformEngine,
    OffshoreWindTpRestPlatformReport, TrapdoorHatchType
)


class OffshoreWindTpRestPlatformPreviewWidget(QWidget):
    """Real-time 2D CAD plan view canvas rendering the TP circular rest platform."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 400)
        self.params: Optional[OffshoreWindTpRestPlatformParameters] = None
        self.report: Optional[OffshoreWindTpRestPlatformReport] = None

    def update_data(self, params: OffshoreWindTpRestPlatformParameters, report: OffshoreWindTpRestPlatformReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#0f172a"))

        # CAD grid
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

        cx = w / 2.0
        cy = h / 2.0 + 15.0
        scale = min(w / (p.tp_inner_dia_mm * 1.25), h / (p.tp_inner_dia_mm * 1.25))

        r_tp = (p.tp_inner_dia_mm * scale) / 2.0

        # 1. Outer Transition Piece Wall (Dark Slate Ring)
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#475569"), 3.0))
        painter.drawEllipse(QPointF(cx, cy), r_tp + 8.0, r_tp + 8.0)

        # 2. Continuous Circumferential Support Ring Angle
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.drawEllipse(QPointF(cx, cy), r_tp, r_tp)

        # 3. Bar Grating Flooring Deck Fill
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashLine))
        painter.drawEllipse(QPointF(cx, cy), r_tp - 6.0, r_tp - 6.0)

        # 4. Primary Transverse Support Girders (HE 220 B)
        bm_thk = max(6.0, 220.0 * scale)
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))

        # Center beam
        painter.drawRect(QRectF(cx - r_tp + 6.0, cy - bm_thk / 2.0, (r_tp - 6.0) * 2.0, bm_thk))

        # North beam
        y_n = cy - r_tp * 0.5
        chord_n = math.sqrt(max(100.0, r_tp**2 - (r_tp * 0.5)**2))
        painter.drawRect(QRectF(cx - chord_n + 6.0, y_n - bm_thk / 2.0, (chord_n - 6.0) * 2.0, bm_thk))

        # South beam
        y_s = cy + r_tp * 0.5
        painter.drawRect(QRectF(cx - chord_n + 6.0, y_s - bm_thk / 2.0, (chord_n - 6.0) * 2.0, bm_thk))

        # 5. Ladder Access Aperture with Kickplate & Trapdoor
        hx = p.trapdoor_length_mm * scale
        hy = p.trapdoor_width_mm * scale
        hx_pos = cx + r_tp * 0.45 - hx / 2.0
        hy_pos = cy - r_tp * 0.35 - hy / 2.0

        # Kickplate border
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#fbbf24"), 1.5))
        painter.drawRect(QRectF(hx_pos - 4.0, hy_pos - 4.0, hx + 8.0, hy + 8.0))

        # Trapdoor hatch cover
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.setPen(QPen(QColor("#6ee7b7"), 1.8))
        painter.drawRect(QRectF(hx_pos, hy_pos, hx, hy))

        # Hatch diagonals
        painter.setPen(QPen(QColor("#047857"), 1.2))
        painter.drawLine(int(hx_pos), int(hy_pos), int(hx_pos + hx), int(hy_pos + hy))
        painter.drawLine(int(hx_pos + hx), int(hy_pos), int(hx_pos), int(hy_pos + hy))

        # 6. Safety Handrail Barrier Arc
        painter.setPen(QPen(QColor("#cbd5e1"), 2.0, Qt.PenStyle.DashDotLine))
        painter.drawArc(QRectF(cx - r_tp * 0.85, cy - r_tp * 0.85, r_tp * 1.7, r_tp * 1.7), 45 * 16, 180 * 16)

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Offshore Wind TP Intermediate Rest Platform (Tekla S27)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"TP Inner ID: \u00d8{p.tp_inner_dia_mm:.0f} mm | Area: {r.total_platform_area_m2:.1f} m\u00b2 | Deck Load: {p.design_live_load_kpa:.2f} kPa")
        painter.drawText(20, 64, f"Primary Beam: {p.primary_beam_profile} (Stress: {r.primary_beam_bending_stress_mpa:.1f} MPa, Util: {r.beam_flexure_utilization:.3f})")
        painter.drawText(20, 80, f"Grating Deflection: {r.grating_max_deflection_mm:.1f} mm (Util: {r.deflection_utilization:.3f}) | Ring Weld: {r.ring_weld_shear_stress_mpa:.1f} MPa")
        painter.drawText(20, 96, f"Trapdoor: {p.trapdoor_type.value} | Governed By: {r.governing_mode}")

        # Status badge
        is_pass = (r.status == "PASS")
        badge_color = QColor("#16a34a") if is_pass else QColor("#dc2626")
        painter.setBrush(QBrush(badge_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 110, 16, 90, 26), 4.0, 4.0)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_txt = f"{r.status} {r.overall_utilization:.2f}"
        painter.drawText(QRectF(w - 110, 16, 90, 26), Qt.AlignmentFlag.AlignCenter, status_txt)


class OffshoreWindTpRestPlatformDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Offshore Wind TP Rest Platform S27."""

    platform_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = OffshoreWindTpRestPlatformParameters()
        self._updating = False

        self.setWindowTitle("Offshore Wind TP Rest Platform & Trapdoor (Tekla S27) - DNV-ST-0126 / EN ISO 14122")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: TP & Platform Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_dia = QDoubleSpinBox()
        self.spin_dia.setRange(4000.0, 10000.0)
        self.spin_dia.setSuffix(" mm")
        self.spin_dia.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("TP Shell Inner Dia:", self.spin_dia)

        self.spin_elev = QDoubleSpinBox()
        self.spin_elev.setRange(2000.0, 30000.0)
        self.spin_elev.setSuffix(" mm")
        self.spin_elev.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Platform Elevation:", self.spin_elev)

        self.spin_beams = QSpinBox()
        self.spin_beams.setRange(2, 6)
        self.spin_beams.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Primary Beam Count:", self.spin_beams)

        self.spin_live_load = QDoubleSpinBox()
        self.spin_live_load.setRange(2.0, 7.5)
        self.spin_live_load.setSingleStep(0.25)
        self.spin_live_load.setSuffix(" kPa")
        self.spin_live_load.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Design Live Load:", self.spin_live_load)

        self.tabs.addTab(tab_geom, "TP Platform Geometry")

        # Tab 2: Trapdoor & Access
        tab_hatch = QWidget()
        form_hatch = QFormLayout(tab_hatch)

        self.spin_hatch_l = QDoubleSpinBox()
        self.spin_hatch_l.setRange(600.0, 1200.0)
        self.spin_hatch_l.setSuffix(" mm")
        self.spin_hatch_l.valueChanged.connect(self._on_param_changed)
        form_hatch.addRow("Trapdoor Length:", self.spin_hatch_l)

        self.spin_hatch_w = QDoubleSpinBox()
        self.spin_hatch_w.setRange(600.0, 1200.0)
        self.spin_hatch_w.setSuffix(" mm")
        self.spin_hatch_w.valueChanged.connect(self._on_param_changed)
        form_hatch.addRow("Trapdoor Width:", self.spin_hatch_w)

        self.combo_type = QComboBox()
        for t in TrapdoorHatchType:
            self.combo_type.addItem(t.value, t)
        self.combo_type.currentIndexChanged.connect(self._on_param_changed)
        form_hatch.addRow("Trapdoor Type:", self.combo_type)

        self.spin_toeboard = QDoubleSpinBox()
        self.spin_toeboard.setRange(100.0, 250.0)
        self.spin_toeboard.setSuffix(" mm")
        self.spin_toeboard.valueChanged.connect(self._on_param_changed)
        form_hatch.addRow("Kickplate Height:", self.spin_toeboard)

        self.spin_handrail = QDoubleSpinBox()
        self.spin_handrail.setRange(900.0, 1300.0)
        self.spin_handrail.setSuffix(" mm")
        self.spin_handrail.valueChanged.connect(self._on_param_changed)
        form_hatch.addRow("Handrail Height:", self.spin_handrail)

        self.tabs.addTab(tab_hatch, "Trapdoor & Safety")

        left_panel.addWidget(self.tabs)

        # Summary HUD Group
        grp_results = QGroupBox("DNV-ST-0126 / EN ISO 14122 Verification")
        vbox_res = QVBoxLayout(grp_results)

        self.lbl_status = QLabel("STATUS: CALCULATING...")
        self.lbl_status.setStyleSheet("font-weight: bold; font-size: 13px; color: #38bdf8;")
        vbox_res.addWidget(self.lbl_status)

        self.lbl_details = QLabel()
        self.lbl_details.setStyleSheet("font-size: 11px; color: #cbd5e1;")
        vbox_res.addWidget(self.lbl_details)

        left_panel.addWidget(grp_results)

        # Buttons
        h_btn = QHBoxLayout()
        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        h_btn.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        h_btn.addWidget(self.btn_close)

        left_panel.addLayout(h_btn)
        main_layout.addLayout(left_panel, 1)

        # Right 2D live preview canvas
        self.preview = OffshoreWindTpRestPlatformPreviewWidget(self)
        main_layout.addWidget(self.preview, 2)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_dia.setValue(p.tp_inner_dia_mm)
        self.spin_elev.setValue(p.platform_level_elev_mm)
        self.spin_beams.setValue(p.primary_beam_count)
        self.spin_live_load.setValue(p.design_live_load_kpa)
        self.spin_hatch_l.setValue(p.trapdoor_length_mm)
        self.spin_hatch_w.setValue(p.trapdoor_width_mm)
        idx = self.combo_type.findData(p.trapdoor_type)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self.spin_toeboard.setValue(p.toeboard_height_mm)
        self.spin_handrail.setValue(p.handrail_height_mm)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.tp_inner_dia_mm = self.spin_dia.value()
        p.platform_level_elev_mm = self.spin_elev.value()
        p.primary_beam_count = self.spin_beams.value()
        p.design_live_load_kpa = self.spin_live_load.value()
        p.trapdoor_length_mm = self.spin_hatch_l.value()
        p.trapdoor_width_mm = self.spin_hatch_w.value()
        p.trapdoor_type = self.combo_type.currentData()
        p.toeboard_height_mm = self.spin_toeboard.value()
        p.handrail_height_mm = self.spin_handrail.value()

        self._recalculate()

    def _recalculate(self):
        engine = OffshoreWindTpRestPlatformEngine(self.params)
        report = engine.calculate()

        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Primary Beam Bending Stress: {report.primary_beam_bending_stress_mpa:.1f} MPa (Util: {report.beam_flexure_utilization:.3f})\n"
            f"Grating Max Deflection: {report.grating_max_deflection_mm:.2f} mm (Util: {report.deflection_utilization:.3f})\n"
            f"Circumferential Ring Weld: {report.ring_weld_shear_stress_mpa:.1f} MPa (Util: {report.ring_weld_utilization:.3f})\n"
            f"Trapdoor Hinge Pin Shear: {report.trapdoor_hinge_shear_stress_mpa:.1f} MPa (Util: {report.trapdoor_hinge_utilization:.3f})\n"
            f"Governing Failure Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.platform_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
