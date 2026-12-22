"""
gui/dialogs/cantilever_helideck_dialog.py

Interactive Tekla-Themed Dialog for Cantilever Helideck & Safety Mesh
(Tekla Structures Component 1094 / CAP 437 / ICAO Annex 14 Parity).
Features live 2D CAD canvas rendering octagonal deck, center landing 'H' markings,
perimeter safety net trough, tapered cantilever girders, and tubular raker struts.
"""

from __future__ import annotations
import math
from typing import Optional

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QPushButton, QGroupBox, QTabWidget, QWidget, QFrame, QSizePolicy
)
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath
)

from core.cantilever_helideck_engine import (
    CantileverHelideckParameters, CantileverHelideckDesignReport, CantileverHelideckEngine,
    HelideckGeometry
)


class CantileverHelideckPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Cantilever Helideck plan/elevation and safety net."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = CantileverHelideckParameters()
        self.report: Optional[CantileverHelideckDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: CantileverHelideckParameters, report: CantileverHelideckDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Dark CAD background
        painter.fillRect(0, 0, w, h, QColor("#0d1117"))

        # Faint CAD grid
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        origin_x = 75.0
        ground_y = h * 0.45

        # Platform jacket column interface
        painter.setPen(QPen(QColor("#475569"), 3))
        painter.drawLine(int(origin_x), 30, int(origin_x), h - 30)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(15, int(ground_y), "JACKET")
        painter.drawText(15, int(ground_y) + 14, "COLUMN")

        L_cant = self.params.cantilever_reach_m
        D_deck = self.params.d_value_m
        total_reach = L_cant + D_deck / 2.0

        scale = (w - origin_x - 60.0) / max(15.0, total_reach)
        scale = min(scale, (h - 80.0) / max(15.0, D_deck * 1.2))

        # Cantilever Primary Tapered Girder
        girder_len_px = L_cant * scale
        root_d_px = (self.params.girder_root_depth_mm / 1000.0) * scale
        tip_d_px = (self.params.girder_tip_depth_mm / 1000.0) * scale

        girder_poly = QPainterPath()
        girder_poly.moveTo(origin_x, ground_y - 4)
        girder_poly.lineTo(origin_x + girder_len_px, ground_y - 4)
        girder_poly.lineTo(origin_x + girder_len_px, ground_y + tip_d_px)
        girder_poly.lineTo(origin_x, ground_y + root_d_px)
        girder_poly.closeSubpath()

        painter.setBrush(QBrush(QColor(59, 130, 246, 120)))
        painter.setPen(QPen(QColor("#3b82f6"), 2))
        painter.drawPath(girder_poly)

        # Inclined Raker Strut
        raker_bot_y = ground_y + root_d_px * 2.2
        raker_attach_x = origin_x + girder_len_px * 0.70
        painter.setPen(QPen(QColor("#1d4ed8"), 3))
        painter.drawLine(QPointF(origin_x, raker_bot_y), QPointF(raker_attach_x, ground_y + tip_d_px))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(int((origin_x + raker_attach_x) / 2 - 10), int((raker_bot_y + ground_y) / 2 + 10), "RAKER STRUT")

        # Helideck Octagonal Surface in Elevation/Perspective Plan
        center_deck_x = origin_x + girder_len_px * 0.60
        r_deck_px = (D_deck / 2.0) * scale

        # Deck Elevation Bar
        deck_thick_px = max(6.0, (self.params.plank_extrusion_depth_mm / 1000.0) * scale)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.drawRect(QRectF(center_deck_x - r_deck_px, ground_y - deck_thick_px - 4, r_deck_px * 2.0, deck_thick_px))

        # Perimeter Safety Net Trough (10\u00b0 upward incline)
        net_w_px = self.params.safety_net_width_m * scale
        net_lift_px = net_w_px * math.sin(math.radians(self.params.safety_net_incline_deg))

        # Left Net Trough
        painter.setPen(QPen(QColor("#22c55e"), 2))
        painter.drawLine(
            QPointF(center_deck_x - r_deck_px, ground_y - 4),
            QPointF(center_deck_x - r_deck_px - net_w_px, ground_y - 4 - net_lift_px)
        )
        # Right Net Trough
        painter.drawLine(
            QPointF(center_deck_x + r_deck_px, ground_y - 4),
            QPointF(center_deck_x + r_deck_px + net_w_px, ground_y - 4 - net_lift_px)
        )

        # Draw Plan View Inset on right side
        inset_cx = w - 120.0
        inset_cy = h - 110.0
        inset_r = 55.0

        painter.setPen(QPen(QColor("#475569"), 1, Qt.PenStyle.DashLine))
        painter.drawText(int(inset_cx - 45), int(inset_cy - inset_r - 8), "PLAN VIEW (CAP 437)")

        # Octagonal deck outline in plan
        oct_path = QPainterPath()
        N_sides = 8
        for i in range(N_sides):
            ang = math.radians(i * 45.0 + 22.5)
            px = inset_cx + inset_r * math.cos(ang)
            py = inset_cy + inset_r * math.sin(ang)
            if i == 0:
                oct_path.moveTo(px, py)
            else:
                oct_path.lineTo(px, py)
        oct_path.closeSubpath()

        painter.setBrush(QBrush(QColor(30, 41, 59, 220)))
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.drawPath(oct_path)

        # Yellow TDPC circle
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.drawEllipse(QPointF(inset_cx, inset_cy), inset_r * 0.50, inset_r * 0.50)

        # White 'H' Landing Symbol
        painter.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(inset_cx - 15, inset_cy - 12, 30, 24), Qt.AlignmentFlag.AlignCenter, "H")

        # Green LED lights around perimeter
        painter.setBrush(QBrush(QColor("#10b981")))
        painter.setPen(Qt.PenStyle.NoPen)
        for i in range(12):
            ang = math.radians(i * 30.0)
            lx = inset_cx + (inset_r + 3) * math.cos(ang)
            ly = inset_cy + (inset_r + 3) * math.sin(ang)
            painter.drawEllipse(QPointF(lx, ly), 2.5, 2.5)

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, f"CANTILEVER HELIDECK 1094: D={D_deck:.1f}m ({self.params.helicopter_type})")

        if self.report:
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(QColor("#e2e8f0"))
            painter.drawText(15, 40, f"Deck Area: {self.report.deck_surface_area_m2:.0f} m\u00b2 | Dead Weight: {self.report.total_deck_dead_weight_kn:.0f} kN | 2.5xMTOM Impact: {self.report.total_emergency_impact_load_kn:.0f} kN")
            painter.drawText(15, 56, f"Planks Util: {self.report.plank_stress_utilization:.2f} | Girder Util: {self.report.girder_flexure_utilization:.2f} | Raker Util: {self.report.raker_buckling_utilization:.2f} | Tip Sag: {self.report.tip_deflection_mm:.1f}mm")

            # Status badge
            is_ok = self.report.adequacy == "ADEQUATE"
            badge_color = QColor("#16a34a") if is_ok else QColor("#dc2626")
            painter.setBrush(QBrush(badge_color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(QRectF(w - 110, 12, 95, 24), 4, 4)
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.setPen(QColor("#ffffff"))
            painter.drawText(QRectF(w - 110, 12, 95, 24), Qt.AlignmentFlag.AlignCenter, self.report.adequacy)


class CantileverHelideckDialog(QDialog):
    """Interactive Tekla CAD dialog for Cantilever Helideck & Safety Mesh (Tekla Component 1094)."""

    component_modified = Signal(dict)
    helideck_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[CantileverHelideckParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Cantilever Helideck & Safety Mesh (Component 1094)")
        self.setMinimumSize(880, 680)
        self.params = params or CantileverHelideckParameters()
        self.report = CantileverHelideckEngine.calculate_design(self.params)

        self._init_ui()
        self._load_params_to_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Header Banner
        header = QFrame()
        header.setStyleSheet("background-color: #1e293b; border-radius: 6px; padding: 6px;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(10, 6, 10, 6)
        lbl_title = QLabel("Tekla Structures Component 1094 - Cantilever Helideck & Mesh")
        lbl_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #38bdf8;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        lbl_std = QLabel("CAP 437 / ICAO Annex 14 / DNV-ST-E401 / AISC 360")
        lbl_std.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_std)
        main_layout.addWidget(header)

        # 2D Preview Widget
        self.preview_widget = CantileverHelideckPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=3)

        # Tab Widget for Parameters
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #334155; background: #0f172a; }
            QTabBar::tab { background: #1e293b; color: #94a3b8; padding: 6px 14px; margin-right: 2px; }
            QTabBar::tab:selected { background: #0284c7; color: #ffffff; font-weight: bold; }
        """)

        # Tab 1: Helicopter & Geometry
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.addWidget(QLabel("Helicopter Design Class:"), 0, 0)
        self.txt_heli = QLineEdit("Sikorsky S-92 / AW101")
        l1.addWidget(self.txt_heli, 0, 1)

        l1.addWidget(QLabel("D-Value (m):"), 0, 2)
        self.spn_d_val = QDoubleSpinBox()
        self.spn_d_val.setRange(10.0, 35.0)
        self.spn_d_val.setSingleStep(0.5)
        l1.addWidget(self.spn_d_val, 0, 3)

        l1.addWidget(QLabel("Max Take-Off Mass (MTOM t):"), 1, 0)
        self.spn_mtom = QDoubleSpinBox()
        self.spn_mtom.setRange(2.0, 25.0)
        self.spn_mtom.setSingleStep(0.5)
        l1.addWidget(self.spn_mtom, 1, 1)

        l1.addWidget(QLabel("Cantilever Reach (m):"), 1, 2)
        self.spn_reach = QDoubleSpinBox()
        self.spn_reach.setRange(5.0, 30.0)
        l1.addWidget(self.spn_reach, 1, 3)

        l1.addWidget(QLabel("Deck Geometry:"), 2, 0)
        self.cmb_geom = QComboBox()
        self.cmb_geom.addItems([e.value for e in HelideckGeometry])
        l1.addWidget(self.cmb_geom, 2, 1)
        self.tabs.addTab(tab1, "Helicopter & Geometry")

        # Tab 2: Cantilever Girders & Rakers
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.addWidget(QLabel("Number of Girders:"), 0, 0)
        self.spn_num_girders = QSpinBox()
        self.spn_num_girders.setRange(2, 8)
        l2.addWidget(self.spn_num_girders, 0, 1)

        l2.addWidget(QLabel("Girder Root / Tip Depth (mm):"), 0, 2)
        self.spn_root_d = QDoubleSpinBox()
        self.spn_root_d.setRange(600.0, 3000.0)
        l2.addWidget(self.spn_root_d, 0, 3)

        self.spn_tip_d = QDoubleSpinBox()
        self.spn_tip_d.setRange(400.0, 1500.0)
        l2.addWidget(self.spn_tip_d, 1, 3)

        l2.addWidget(QLabel("Raker Pipe Dia x Thk (mm):"), 1, 0)
        self.spn_raker_dia = QDoubleSpinBox()
        self.spn_raker_dia.setRange(200.0, 800.0)
        l2.addWidget(self.spn_raker_dia, 1, 1)

        self.spn_raker_thk = QDoubleSpinBox()
        self.spn_raker_thk.setRange(8.0, 40.0)
        l2.addWidget(self.spn_raker_thk, 2, 1)

        l2.addWidget(QLabel("Steel Grade:"), 2, 2)
        self.txt_steel = QLineEdit("S355ML / API 2W Gr 50")
        l2.addWidget(self.txt_steel, 2, 3)
        self.tabs.addTab(tab2, "Steel Girders & Rakers")

        # Tab 3: Deck Planking & Safety Net
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.addWidget(QLabel("Plank Depth / Spacing (mm):"), 0, 0)
        self.spn_plank_d = QDoubleSpinBox()
        self.spn_plank_d.setRange(80.0, 250.0)
        l3.addWidget(self.spn_plank_d, 0, 1)

        self.spn_rib_s = QDoubleSpinBox()
        self.spn_rib_s.setRange(150.0, 500.0)
        l3.addWidget(self.spn_rib_s, 0, 3)

        l3.addWidget(QLabel("Safety Net Width (m):"), 1, 0)
        self.spn_net_w = QDoubleSpinBox()
        self.spn_net_w.setRange(1.0, 3.0)
        l3.addWidget(self.spn_net_w, 1, 1)

        l3.addWidget(QLabel("Net Upward Incline (deg):"), 1, 2)
        self.spn_net_ang = QDoubleSpinBox()
        self.spn_net_ang.setRange(5.0, 25.0)
        l3.addWidget(self.spn_net_ang, 1, 3)

        l3.addWidget(QLabel("DIFFS Foam Nozzles:"), 2, 0)
        self.spn_diffs = QSpinBox()
        self.spn_diffs.setRange(4, 20)
        l3.addWidget(self.spn_diffs, 2, 1)
        self.tabs.addTab(tab3, "Deck & Safety Net")

        # Tab 4: Results & Capacity
        tab4 = QWidget()
        l4 = QVBoxLayout(tab4)
        self.lbl_results = QLabel("Design results will appear here...")
        self.lbl_results.setStyleSheet("font-family: Consolas; font-size: 11px; color: #e2e8f0; background: #0b1329; padding: 10px; border-radius: 4px;")
        l4.addWidget(self.lbl_results)
        self.tabs.addTab(tab4, "Design Results")

        main_layout.addWidget(self.tabs, stretch=2)

        # Status & Action Buttons
        bot_layout = QHBoxLayout()
        self.lbl_status = QLabel("Ready")
        self.lbl_status.setStyleSheet("color: #94a3b8; font-size: 11px;")
        bot_layout.addWidget(self.lbl_status)
        bot_layout.addStretch()

        btn_modify = QPushButton("Modify")
        btn_modify.setStyleSheet("background-color: #0284c7; color: white; padding: 5px 15px; border-radius: 4px; font-weight: bold;")
        btn_modify.clicked.connect(self._on_modify)
        bot_layout.addWidget(btn_modify)

        btn_apply = QPushButton("Apply")
        btn_apply.clicked.connect(self._on_apply)
        bot_layout.addWidget(btn_apply)

        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(self.accept)
        bot_layout.addWidget(btn_ok)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        bot_layout.addWidget(btn_cancel)

        main_layout.addLayout(bot_layout)

        # Signals
        self.spn_d_val.valueChanged.connect(self._recalculate)
        self.spn_mtom.valueChanged.connect(self._recalculate)
        self.spn_reach.valueChanged.connect(self._recalculate)
        self.cmb_geom.currentIndexChanged.connect(self._recalculate)
        self.spn_num_girders.valueChanged.connect(self._recalculate)
        self.spn_root_d.valueChanged.connect(self._recalculate)
        self.spn_tip_d.valueChanged.connect(self._recalculate)
        self.spn_raker_dia.valueChanged.connect(self._recalculate)
        self.spn_raker_thk.valueChanged.connect(self._recalculate)
        self.spn_plank_d.valueChanged.connect(self._recalculate)
        self.spn_rib_s.valueChanged.connect(self._recalculate)
        self.spn_net_w.valueChanged.connect(self._recalculate)
        self.spn_net_ang.valueChanged.connect(self._recalculate)

    def _load_params_to_ui(self):
        p = self.params
        self.txt_heli.setText(p.helicopter_type)
        self.spn_d_val.setValue(p.d_value_m)
        self.spn_mtom.setValue(p.mtom_tonnes)
        self.spn_reach.setValue(p.cantilever_reach_m)
        self.cmb_geom.setCurrentText(p.deck_geometry.value)
        self.spn_num_girders.setValue(p.num_cantilever_girders)
        self.spn_root_d.setValue(p.girder_root_depth_mm)
        self.spn_tip_d.setValue(p.girder_tip_depth_mm)
        self.spn_raker_dia.setValue(p.raker_pipe_dia_mm)
        self.spn_raker_thk.setValue(p.raker_pipe_thk_mm)
        self.spn_plank_d.setValue(p.plank_extrusion_depth_mm)
        self.spn_rib_s.setValue(p.plank_rib_spacing_mm)
        self.spn_net_w.setValue(p.safety_net_width_m)
        self.spn_net_ang.setValue(p.safety_net_incline_deg)
        self.spn_diffs.setValue(p.diffs_nozzles_count)

    def _read_params_from_ui(self) -> CantileverHelideckParameters:
        return CantileverHelideckParameters(
            helicopter_type=self.txt_heli.text(),
            d_value_m=self.spn_d_val.value(),
            mtom_tonnes=self.spn_mtom.value(),
            cantilever_reach_m=self.spn_reach.value(),
            deck_geometry=HelideckGeometry(self.cmb_geom.currentText()),
            num_cantilever_girders=self.spn_num_girders.value(),
            girder_root_depth_mm=self.spn_root_d.value(),
            girder_tip_depth_mm=self.spn_tip_d.value(),
            raker_pipe_dia_mm=self.spn_raker_dia.value(),
            raker_pipe_thk_mm=self.spn_raker_thk.value(),
            plank_extrusion_depth_mm=self.spn_plank_d.value(),
            plank_rib_spacing_mm=self.spn_rib_s.value(),
            safety_net_width_m=self.spn_net_w.value(),
            safety_net_incline_deg=self.spn_net_ang.value(),
            diffs_nozzles_count=self.spn_diffs.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = CantileverHelideckEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        res_txt = (
            f"=== CAP 437 / ICAO ANNEX 14 STRUCTURAL VERIFICATION ===\n"
            f"Helideck Layout:      D={self.report.d_value_m:.1f} m ({self.params.deck_geometry.value}) | Area: {self.report.deck_surface_area_m2:.1f} m\u00b2\n"
            f"Emergency Touchdown:  Factor: {self.report.emergency_impact_factor:.1f}x MTOM -> Impact Load: {self.report.total_emergency_impact_load_kn:.0f} kN (Gear Punch: {self.report.single_gear_punch_load_kn:.0f} kN)\n"
            f"Aluminum Planking:    Bending: {self.report.plank_bending_stress_mpa:.1f} MPa (allowable {self.report.plank_allowable_stress_mpa:.1f} MPa, util={self.report.plank_stress_utilization:.2f})\n"
            f"Cantilever Girders:   Max Moment: {self.report.max_cantilever_moment_knm:.0f} kNm | Stress: {self.report.girder_bending_stress_mpa:.1f} MPa (util={self.report.girder_flexure_utilization:.2f})\n"
            f"Raker Struts:         Thrust P={self.report.raker_axial_compression_kn:.0f} kN | Capacity={self.report.raker_allowable_capacity_kn:.0f} kN (util={self.report.raker_buckling_utilization:.2f}, \u03bb={self.report.raker_slenderness_ratio:.1f})\n"
            f"Tip Dynamic Sag:      Sag: {self.report.tip_deflection_mm:.2f} mm vs Allowable {self.report.allowable_deflection_mm:.2f} mm (Status: {self.report.deflection_status})\n"
            f"OVERALL STATUS:       {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Girders Util {self.report.girder_flexure_utilization:.2f} | Raker Util {self.report.raker_buckling_utilization:.2f}")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "CANTILEVER_HELIDECK_1094", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.helideck_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "CANTILEVER_HELIDECK_1094", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.helideck_applied.emit(data)
