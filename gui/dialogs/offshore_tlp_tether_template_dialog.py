"""
gui/dialogs/offshore_tlp_tether_template_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Offshore TLP Tether Foundation Template & Flex-Joint Anchor Receptacle
(Tekla Component S66).
Shortcut: Ctrl+Shift+9.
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

from core.offshore_tlp_tether_template_engine import (
    OffshoreTlpTetherTemplateParameters, OffshoreTlpTetherTemplateReport,
    OffshoreTlpTetherTemplateEngine, TlpTemplatePattern
)


class OffshoreTlpTetherTemplatePreviewWidget(QFrame):
    """Live 2D CAD plan/elevation preview canvas for TLP Tether Anchor Template S66."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = OffshoreTlpTetherTemplateParameters()
        self.engine = OffshoreTlpTetherTemplateEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: OffshoreTlpTetherTemplateParameters, report: OffshoreTlpTetherTemplateReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Seabed Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.5
        cy = h * 0.48
        scale = min(w / 16000.0, h / 16000.0)

        # 1. Seabed Mudmat / Perimeter Skirt Outline
        frame_sz_px = max(110.0, min(240.0, self.params.template_size_mm * scale))
        half_sz = frame_sz_px * 0.5
        painter.setPen(QPen(QColor("#1e3a8a"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawRect(QRectF(cx - half_sz, cy - half_sz, frame_sz_px, frame_sz_px))

        # 2. Box Girder Framing Grid Lines
        box_w_px = max(8.0, min(20.0, self.params.frame_width_mm * scale))
        painter.setPen(QPen(QColor("#2563eb"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        # Perimeter inner box
        painter.drawRect(QRectF(cx - half_sz + box_w_px, cy - half_sz + box_w_px, frame_sz_px - 2*box_w_px, frame_sz_px - 2*box_w_px))

        # Diagonal bracing / outrigger arms to central collar
        painter.setPen(QPen(QColor("#3b82f6"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(int(cx - half_sz), int(cy - half_sz), int(cx + half_sz), int(cy + half_sz))
        painter.drawLine(int(cx - half_sz), int(cy + half_sz), int(cx + half_sz), int(cy - half_sz))

        # 3. Central Suction Pile Collar Sleeve
        collar_dia_px = max(35.0, min(80.0, self.params.pile_collar_od_mm * scale))
        painter.setPen(QPen(QColor("#0284c7"), 3))
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.drawEllipse(QRectF(cx - collar_dia_px*0.5, cy - collar_dia_px*0.5, collar_dia_px, collar_dia_px))

        # Internal sleeve bore
        inner_dia_px = collar_dia_px * 0.75
        painter.setPen(QPen(QColor("#38bdf8"), 1))
        painter.setBrush(QBrush(QColor("#082f49")))
        painter.drawEllipse(QRectF(cx - inner_dia_px*0.5, cy - inner_dia_px*0.5, inner_dia_px, inner_dia_px))

        # 4. 4 Articulated Tether Latch Receptacles (BTC Porches) & Flared Funnels
        porch_rad_px = max(35.0, min(85.0, self.params.tether_radius_mm * scale))
        rec_dia_px = max(12.0, min(26.0, self.params.receptacle_od_mm * scale * 1.5))
        funnel_dia_px = rec_dia_px * 1.4

        angles = [45.0, 135.0, 225.0, 315.0]
        quad_labels = ["NE", "NW", "SW", "SE"]
        painter.setFont(QFont("Segoe UI", 7))

        for ang, ql in zip(angles, quad_labels):
            rad_ang = math.radians(ang)
            px = cx + porch_rad_px * math.cos(rad_ang)
            py = cy + porch_rad_px * math.sin(rad_ang)

            # Outer guide funnel
            painter.setPen(QPen(QColor("#d97706"), 1))
            painter.setBrush(QBrush(QColor("#78350f")))
            painter.drawEllipse(QRectF(px - funnel_dia_px*0.5, py - funnel_dia_px*0.5, funnel_dia_px, funnel_dia_px))

            # Forged receptacle barrel
            painter.setPen(QPen(QColor("#fbbf24"), 2))
            painter.setBrush(QBrush(QColor("#b45309")))
            painter.drawEllipse(QRectF(px - rec_dia_px*0.5, py - rec_dia_px*0.5, rec_dia_px, rec_dia_px))

            # Bore center
            painter.setPen(QPen(QColor("#fef08a"), 1))
            painter.setBrush(QBrush(QColor("#1e1e1e")))
            painter.drawEllipse(QRectF(px - 3.0, py - 3.0, 6.0, 6.0))

            painter.setPen(QColor("#fcd34d"))
            painter.drawText(int(px + rec_dia_px*0.6), int(py + 4), ql)

        # 5. Sacrificial Anodes on perimeter
        painter.setPen(QPen(QColor("#cbd5e1"), 2))
        painter.setBrush(QBrush(QColor("#94a3b8")))
        anode_offsets = [
            (cx - half_sz * 0.5, cy - half_sz - 4), (cx + half_sz * 0.5, cy - half_sz - 4),
            (cx - half_sz * 0.5, cy + half_sz + 4), (cx + half_sz * 0.5, cy + half_sz + 4),
            (cx - half_sz - 4, cy - half_sz * 0.5), (cx - half_sz - 4, cy + half_sz * 0.5),
            (cx + half_sz + 4, cy - half_sz * 0.5), (cx + half_sz + 4, cy + half_sz * 0.5),
        ]
        for ax, ay in anode_offsets:
            painter.drawRect(QRectF(ax - 5.0, ay - 3.0, 10.0, 6.0))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "TLP TETHER ANCHOR FOUNDATION TEMPLATE (S66)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Suction Collar OD={self.params.pile_collar_od_mm:.0f}mm | {self.params.tether_count}x Porches R={self.params.tether_radius_mm:.0f}mm")

        # Status badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 110, 10, 98, 26), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 100, 27, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class OffshoreTlpTetherTemplateDialog(QDialog):
    """Full-featured Tekla-parity modal dialog for Offshore TLP Tether Template S66."""

    template_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreTlpTetherTemplateParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore TLP Tether Foundation Template (S66) [Ctrl+Shift+9]")
        self.resize(880, 680)

        self.params = params or OffshoreTlpTetherTemplateParameters()
        self.engine = OffshoreTlpTetherTemplateEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Top Preview Canvas
        self.preview_widget = OffshoreTlpTetherTemplatePreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        # Tab Widget
        self.tabs = QTabWidget(self)
        self._create_tab_frame_collar()
        self._create_tab_tether_receptacles()
        self._create_tab_skirts_soil()
        self._create_tab_metocean_anodes()
        main_layout.addWidget(self.tabs)

        # Results summary label
        self.lbl_results = QLabel(self)
        self.lbl_results.setStyleSheet("background-color: #0f172a; color: #f8fafc; padding: 10px; border-radius: 6px; font-family: Segoe UI;")
        main_layout.addWidget(self.lbl_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply", self)
        self.btn_apply.clicked.connect(self._apply)
        self.btn_create = QPushButton("Create 3D Elements", self)
        self.btn_create.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold;")
        self.btn_create.clicked.connect(self._create_3d)
        self.btn_close = QPushButton("Close", self)
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_create)
        btn_layout.addWidget(self.btn_close)
        main_layout.addLayout(btn_layout)

    def _create_tab_frame_collar(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Template Pattern:"), 0, 0)
        self.combo_pattern = QComboBox()
        self.combo_pattern.addItems([e.value for e in TlpTemplatePattern])
        self.combo_pattern.setCurrentText(self.params.pattern.value)
        self.combo_pattern.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_pattern, 0, 1)

        grid.addWidget(QLabel("Frame Outer Size (mm):"), 1, 0)
        self.spin_size = QDoubleSpinBox()
        self.spin_size.setRange(6000.0, 30000.0)
        self.spin_size.setValue(self.params.template_size_mm)
        self.spin_size.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_size, 1, 1)

        grid.addWidget(QLabel("Box Girder Width (mm):"), 2, 0)
        self.spin_frame_w = QDoubleSpinBox()
        self.spin_frame_w.setRange(500.0, 3000.0)
        self.spin_frame_w.setValue(self.params.frame_width_mm)
        self.spin_frame_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_frame_w, 2, 1)

        grid.addWidget(QLabel("Box Girder Depth (mm):"), 3, 0)
        self.spin_frame_h = QDoubleSpinBox()
        self.spin_frame_h.setRange(800.0, 4000.0)
        self.spin_frame_h.setValue(self.params.frame_depth_mm)
        self.spin_frame_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_frame_h, 3, 1)

        grid.addWidget(QLabel("Central Suction Pile Collar OD (mm):"), 4, 0)
        self.spin_collar_od = QDoubleSpinBox()
        self.spin_collar_od.setRange(1500.0, 8000.0)
        self.spin_collar_od.setValue(self.params.pile_collar_od_mm)
        self.spin_collar_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_collar_od, 4, 1)

        grid.addWidget(QLabel("Collar Wall Thickness (mm):"), 5, 0)
        self.spin_collar_wt = QDoubleSpinBox()
        self.spin_collar_wt.setRange(20.0, 120.0)
        self.spin_collar_wt.setValue(self.params.pile_collar_wt_mm)
        self.spin_collar_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_collar_wt, 5, 1)

        grid.setRowStretch(6, 1)
        self.tabs.addTab(tab, "Frame & Suction Collar")

    def _create_tab_tether_receptacles(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Tether Radial Radius (mm):"), 0, 0)
        self.spin_tet_rad = QDoubleSpinBox()
        self.spin_tet_rad.setRange(2000.0, 15000.0)
        self.spin_tet_rad.setValue(self.params.tether_radius_mm)
        self.spin_tet_rad.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tet_rad, 0, 1)

        grid.addWidget(QLabel("Receptacle Forged OD (mm):"), 1, 0)
        self.spin_rec_od = QDoubleSpinBox()
        self.spin_rec_od.setRange(600.0, 2500.0)
        self.spin_rec_od.setValue(self.params.receptacle_od_mm)
        self.spin_rec_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_rec_od, 1, 1)

        grid.addWidget(QLabel("Receptacle Bore ID (mm):"), 2, 0)
        self.spin_rec_id = QDoubleSpinBox()
        self.spin_rec_id.setRange(400.0, 1800.0)
        self.spin_rec_id.setValue(self.params.receptacle_id_mm)
        self.spin_rec_id.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_rec_id, 2, 1)

        grid.addWidget(QLabel("Forging Yield Strength (MPa):"), 3, 0)
        self.spin_forg_fy = QDoubleSpinBox()
        self.spin_forg_fy.setRange(400.0, 1200.0)
        self.spin_forg_fy.setValue(self.params.forging_yield_mpa)
        self.spin_forg_fy.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_forg_fy, 3, 1)

        grid.addWidget(QLabel("Flared Guide Cone Top Dia (mm):"), 4, 0)
        self.spin_cone_dia = QDoubleSpinBox()
        self.spin_cone_dia.setRange(1000.0, 3500.0)
        self.spin_cone_dia.setValue(self.params.guide_cone_top_dia_mm)
        self.spin_cone_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_cone_dia, 4, 1)

        grid.setRowStretch(5, 1)
        self.tabs.addTab(tab, "Tether Receptacles (BTC)")

    def _create_tab_skirts_soil(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Seabed Skirt Depth (mm):"), 0, 0)
        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(300.0, 5000.0)
        self.spin_skirt_d.setValue(self.params.skirt_depth_mm)
        self.spin_skirt_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_skirt_d, 0, 1)

        grid.addWidget(QLabel("Skirt Thickness (mm):"), 1, 0)
        self.spin_skirt_t = QDoubleSpinBox()
        self.spin_skirt_t.setRange(10.0, 50.0)
        self.spin_skirt_t.setValue(self.params.skirt_thk_mm)
        self.spin_skirt_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_skirt_t, 1, 1)

        grid.addWidget(QLabel("Soil Undrained Shear su (kPa):"), 2, 0)
        self.spin_su = QDoubleSpinBox()
        self.spin_su.setRange(5.0, 250.0)
        self.spin_su.setValue(self.params.soil_undrained_shear_kpa)
        self.spin_su.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_su, 2, 1)

        grid.addWidget(QLabel("Steel Yield fy (MPa):"), 3, 0)
        self.spin_steel_fy = QDoubleSpinBox()
        self.spin_steel_fy.setRange(250.0, 690.0)
        self.spin_steel_fy.setValue(self.params.steel_yield_mpa)
        self.spin_steel_fy.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_steel_fy, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Skirts & Geotechnical")

    def _create_tab_metocean_anodes(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Storm Tether Tension (kN):"), 0, 0)
        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(1000.0, 50000.0)
        self.spin_tension.setValue(self.params.tether_storm_tension_kn)
        self.spin_tension.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tension, 0, 1)

        grid.addWidget(QLabel("Tether Misalignment (deg):"), 1, 0)
        self.spin_misalign = QDoubleSpinBox()
        self.spin_misalign.setRange(0.0, 15.0)
        self.spin_misalign.setValue(self.params.tether_misalignment_deg)
        self.spin_misalign.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_misalign, 1, 1)

        grid.addWidget(QLabel("Lateral Wave Base Shear (kN):"), 2, 0)
        self.spin_wave_h = QDoubleSpinBox()
        self.spin_wave_h.setRange(500.0, 20000.0)
        self.spin_wave_h.setValue(self.params.lateral_wave_force_kn)
        self.spin_wave_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_wave_h, 2, 1)

        grid.addWidget(QLabel("Sacrificial Anodes Count:"), 3, 0)
        self.spin_anodes = QDoubleSpinBox()
        self.spin_anodes.setRange(4, 100)
        self.spin_anodes.setDecimals(0)
        self.spin_anodes.setValue(self.params.anode_count)
        self.spin_anodes.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_anodes, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Loads & Cathodic Anodes")

    def _update_params(self):
        self.params.pattern = TlpTemplatePattern(self.combo_pattern.currentText())
        self.params.template_size_mm = self.spin_size.value()
        self.params.frame_width_mm = self.spin_frame_w.value()
        self.params.frame_depth_mm = self.spin_frame_h.value()
        self.params.pile_collar_od_mm = self.spin_collar_od.value()
        self.params.pile_collar_wt_mm = self.spin_collar_wt.value()

        self.params.tether_radius_mm = self.spin_tet_rad.value()
        self.params.receptacle_od_mm = self.spin_rec_od.value()
        self.params.receptacle_id_mm = self.spin_rec_id.value()
        self.params.forging_yield_mpa = self.spin_forg_fy.value()
        self.params.guide_cone_top_dia_mm = self.spin_cone_dia.value()

        self.params.skirt_depth_mm = self.spin_skirt_d.value()
        self.params.skirt_thk_mm = self.spin_skirt_t.value()
        self.params.soil_undrained_shear_kpa = self.spin_su.value()
        self.params.steel_yield_mpa = self.spin_steel_fy.value()

        self.params.tether_storm_tension_kn = self.spin_tension.value()
        self.params.tether_misalignment_deg = self.spin_misalign.value()
        self.params.lateral_wave_force_kn = self.spin_wave_h.value()
        self.params.anode_count = int(self.spin_anodes.value())

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.status == "PASS" else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color}; font-weight:bold;'>{self.report.status}</span> "
            f"(Governing: {self.report.governing_mode} | Util: {self.report.overall_utilization:.2f})<br>"
            f"* Latch Bearing: {self.report.bearing_stress_mpa:.1f} MPa (Util: {self.report.bearing_utilization:.2f}) | Bursting: {self.report.bursting_stress_mpa:.1f} MPa (Util: {self.report.bursting_utilization:.2f})<br>"
            f"* Box Flexure: {self.report.box_girder_moment_kNm:.0f} kNm (Util: {self.report.box_girder_utilization:.2f}) | Collar Shear: {self.report.collar_shear_force_kn:.0f} kN (Util: {self.report.collar_shear_utilization:.2f})<br>"
            f"* Skirt Lateral: {self.report.skirt_lateral_shear_kn:.0f} kN / {self.report.skirt_lateral_capacity_kn:.0f} kN (Util: {self.report.skirt_lateral_utilization:.2f}) | Anodes: {self.report.installed_anode_mass_kg:.0f} kg (Util: {self.report.anode_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.template_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
