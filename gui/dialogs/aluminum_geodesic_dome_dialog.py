"""
gui/dialogs/aluminum_geodesic_dome_dialog.py

Interactive Tekla-Themed Dialog for Reticulated Aluminum Geodesic Domed Roofs
(Tekla Structures Component 1099 / API 650 Appendix G / AWWA D108 / ASCE 7 / AA ADM Parity).
Features live 2D CAD elevation & lattice canvas, Tsien classical non-linear snap-through buckling,
strut weak/strong axis Euler buckling, star hub shear connection, and sliding shoe thermal breathing.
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

from core.aluminum_geodesic_dome_engine import (
    AluminumGeodesicDomeParameters, AluminumGeodesicDomeDesignReport, AluminumGeodesicDomeEngine,
    DomeHubType
)


class AluminumGeodesicDomePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Aluminum Geodesic Dome spherical lattice, hubs, and sliding shoes."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = AluminumGeodesicDomeParameters()
        self.report: Optional[AluminumGeodesicDomeDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: AluminumGeodesicDomeParameters, report: AluminumGeodesicDomeDesignReport):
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

        cx = w * 0.50
        base_y = h - 60.0

        # Tank top curb angle datum line
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(20, int(base_y), w - 20, int(base_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(25, int(base_y) + 16, "TANK TOP CURB ANGLE EL")

        # Dimensions & Scaling
        D_mm = self.params.dome_span_diameter_mm
        f_mm = self.params.dome_rise_height_mm
        total_w_mm = D_mm * 1.25
        total_h_mm = f_mm * 2.5 + 1000.0

        scale = (w - 80.0) / max(1000.0, total_w_mm)
        scale = min(scale, (h - 110.0) / max(500.0, f_mm * 1.6))

        r_span_px = (D_mm / 2.0) * scale
        f_px = f_mm * scale
        apex_y = base_y - f_px

        # 1. Perimeter Curb Angle & Sliding Shoe Expansion Bearings
        N_shoes = min(12, max(4, self.params.num_perimeter_support_shoes))
        painter.setPen(QPen(QColor("#ef4444"), 1.5))
        painter.setBrush(QBrush(QColor("#dc2626")))
        # Left and Right sliding shoes
        painter.drawRect(QRectF(cx - r_span_px - 8, base_y - 4, 16, 6))
        painter.drawRect(QRectF(cx + r_span_px - 8, base_y - 4, 16, 6))

        # 2. Spherical Geodesic Reticulated Arch Profile
        dome_path = QPainterPath()
        dome_path.moveTo(cx - r_span_px, base_y)
        dome_path.quadTo(cx, base_y - f_px * 2.0, cx + r_span_px, base_y)
        painter.setPen(QPen(QColor("#38bdf8"), 2.5))
        painter.drawPath(dome_path)

        # Subtle translucent cladding fill
        painter.setPen(Qt.PenStyle.NoPen)
        fill_path = QPainterPath(dome_path)
        fill_path.lineTo(cx + r_span_px, base_y)
        fill_path.lineTo(cx - r_span_px, base_y)
        fill_path.closeSubpath()
        painter.fillPath(fill_path, QColor(56, 189, 248, 25))

        # 3. Geodesic Rings and Triangular Lattice Struts
        freq_display = min(5, max(2, self.params.frequency_division))
        level_nodes = []

        for ring_idx in range(freq_display + 1):
            frac = ring_idx / freq_display
            r_k = r_span_px * (1.0 - frac)
            y_k = base_y - f_px * (1.0 - (r_k / r_span_px)**2)

            num_pts = max(1, ring_idx * 2 + 1)
            pts_this_level = []
            if ring_idx == 0:
                pts_this_level.append(QPointF(cx, apex_y))
            else:
                for n in range(num_pts):
                    sub_frac = n / (num_pts - 1) if num_pts > 1 else 0.5
                    x_pt = (cx - r_k) + sub_frac * (2.0 * r_k)
                    pts_this_level.append(QPointF(x_pt, y_k))

            level_nodes.append(pts_this_level)

        # Draw triangulation struts between concentric geodesic levels
        painter.setPen(QPen(QColor("#0284c7"), 1.2))
        for l in range(len(level_nodes) - 1):
            curr_pts = level_nodes[l]
            next_pts = level_nodes[l + 1]

            # Horizontal ring struts
            if len(next_pts) > 1:
                for i in range(len(next_pts) - 1):
                    painter.drawLine(next_pts[i], next_pts[i + 1])

            # Cross diagonal struts connecting levels
            for p_c in curr_pts:
                for p_n in next_pts:
                    if abs(p_c.x() - p_n.x()) <= (r_span_px / freq_display) * 1.5:
                        painter.drawLine(p_c, p_n)

        # Draw Star Node Hubs
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setBrush(QBrush(QColor("#f8fafc")))
        for pts in level_nodes:
            for pt in pts:
                painter.drawEllipse(pt, 2.5, 2.5)

        # Central Apex Star Hub & Vent Hood
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawEllipse(QPointF(cx, apex_y), 5.0, 5.0)
        # Apex hood hat
        hood_path = QPainterPath()
        hood_path.moveTo(cx - 15, apex_y - 2)
        hood_path.lineTo(cx, apex_y - 12)
        hood_path.lineTo(cx + 15, apex_y - 2)
        hood_path.closeSubpath()
        painter.drawPath(hood_path)

        # 4. Dimension Annotations
        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(cx - 60), int(base_y + 16), f"Span \u00d8 {D_mm/1000:.1f}m")
        painter.drawText(int(cx + 15), int((apex_y + base_y) / 2), f"Rise f={f_mm/1000:.2f}m (1/{D_mm/f_mm:.1f})")

        # 5. Status Watermark Badges
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, "ALUMINUM GEODESIC DOME 1099 | API 650 APP G / AA ADM")

        if self.report:
            is_ok = (self.report.adequacy == "ADEQUATE")
            badge_color = QColor("#10b981") if is_ok else QColor("#ef4444")
            painter.setPen(QPen(badge_color, 1.5))
            painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 40)))
            painter.drawRoundedRect(QRectF(w - 145, 12, 130, 26), 4, 4)
            painter.setPen(badge_color)
            painter.drawText(w - 135, 29, f"STATUS: {self.report.adequacy}")

            painter.setFont(QFont("Consolas", 8))
            painter.setPen(QColor("#cbd5e1"))
            painter.drawText(15, 40, f"Dome Mass: {self.report.total_dome_dead_weight_tonnes:.1f} t | R_sph: {self.report.spherical_radius_mm/1000:.1f} m | \u03b8_apex: {self.report.half_apex_angle_deg:.1f}\u00b0")
            painter.drawText(15, 54, f"Tsien Buckling FS: {self.report.global_buckling_factor_of_safety:.2f} (allowable {self.report.allowable_buckling_pressure_kpa:.2f} kPa vs {self.report.factored_downward_pressure_kpa:.2f} kPa)")
            painter.drawText(15, 68, f"Struts (6061-T6): util {self.report.strut_buckling_utilization:.2f} | Hub Bolts util {self.report.hub_connection_utilization:.2f} | Thermal \u0394R: {self.report.thermal_radial_expansion_mm:.1f} mm")


class AluminumGeodesicDomeDialog(QDialog):
    """
    Tekla Structures 2022 Dark Theme CAD Dialog for Reticulated Aluminum Geodesic Domed Roofs (Component 1099).
    """
    dome_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[AluminumGeodesicDomeParameters] = None):
        super().__init__(parent)
        self.params = params or AluminumGeodesicDomeParameters()
        self.report: Optional[AluminumGeodesicDomeDesignReport] = None

        self.setWindowTitle("Aluminum Geodesic Domed Roof (1099)")
        self.resize(1020, 680)
        self.setStyleSheet("""
            QDialog { background-color: #1e293b; color: #f8fafc; font-family: 'Segoe UI'; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #0f172a; border-radius: 4px; }
            QTabBar::tab { background-color: #1e293b; color: #94a3b8; padding: 8px 16px; border-top-left-radius: 4px; border-top-right-radius: 4px; margin-right: 2px; }
            QTabBar::tab:selected { background-color: #0f172a; color: #38bdf8; font-weight: bold; border: 1px solid #334155; border-bottom: none; }
            QGroupBox { border: 1px solid #334155; border-radius: 6px; margin-top: 10px; font-weight: bold; color: #38bdf8; padding-top: 14px; }
            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 6px; }
            QLabel { color: #cbd5e1; font-size: 11px; }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox { background-color: #1e293b; border: 1px solid #475569; border-radius: 4px; color: #f8fafc; padding: 4px; min-height: 20px; font-size: 11px; }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
            QPushButton { background-color: #0284c7; color: white; border: none; border-radius: 4px; padding: 6px 14px; font-weight: bold; font-size: 11px; }
            QPushButton:hover { background-color: #0369a1; }
            QPushButton#cancelBtn { background-color: #475569; }
            QPushButton#cancelBtn:hover { background-color: #334155; }
        """)

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(12)

        self.tabs = QTabWidget()

        # TAB 1: Dome Geometry & Subdivision
        tab_geom = QWidget()
        l_geom = QVBoxLayout(tab_geom)

        gb_dome = QGroupBox("Spherical Geodesic Space Frame Geometry")
        grid_dome = QGridLayout(gb_dome)

        grid_dome.addWidget(QLabel("Dome Span Diameter (mm):"), 0, 0)
        self.spn_span = QDoubleSpinBox()
        self.spn_span.setRange(10000.0, 100000.0)
        self.spn_span.setSingleStep(1000.0)
        self.spn_span.setValue(self.params.dome_span_diameter_mm)
        self.spn_span.valueChanged.connect(self._on_param_changed)
        grid_dome.addWidget(self.spn_span, 0, 1)

        grid_dome.addWidget(QLabel("Dome Apex Rise (mm):"), 1, 0)
        self.spn_rise = QDoubleSpinBox()
        self.spn_rise.setRange(2000.0, 25000.0)
        self.spn_rise.setSingleStep(500.0)
        self.spn_rise.setValue(self.params.dome_rise_height_mm)
        self.spn_rise.valueChanged.connect(self._on_param_changed)
        grid_dome.addWidget(self.spn_rise, 1, 1)

        grid_dome.addWidget(QLabel("Geodesic Frequency (\u03bd):"), 2, 0)
        self.spn_freq = QSpinBox()
        self.spn_freq.setRange(2, 16)
        self.spn_freq.setValue(self.params.frequency_division)
        self.spn_freq.valueChanged.connect(self._on_param_changed)
        grid_dome.addWidget(self.spn_freq, 2, 1)

        grid_dome.addWidget(QLabel("Node Hub Connection Type:"), 3, 0)
        self.cmb_hub = QComboBox()
        self.cmb_hub.addItems(["EXTRUDED_STAR_HUB", "GUSSET_SANDWICH_HUB", "SOLID_FORGED_NODE"])
        self.cmb_hub.setCurrentText(self.params.hub_type.value)
        self.cmb_hub.currentTextChanged.connect(self._on_param_changed)
        grid_dome.addWidget(self.cmb_hub, 3, 1)

        grid_dome.addWidget(QLabel("Maintenance Live Load (kPa):"), 4, 0)
        self.spn_ll = QDoubleSpinBox()
        self.spn_ll.setRange(0.50, 4.0)
        self.spn_ll.setSingleStep(0.10)
        self.spn_ll.setValue(self.params.live_load_kpa)
        self.spn_ll.valueChanged.connect(self._on_param_changed)
        grid_dome.addWidget(self.spn_ll, 4, 1)

        grid_dome.addWidget(QLabel("Design Wind Velocity (m/s):"), 5, 0)
        self.spn_wind = QDoubleSpinBox()
        self.spn_wind.setRange(25.0, 70.0)
        self.spn_wind.setValue(self.params.wind_speed_ms)
        self.spn_wind.valueChanged.connect(self._on_param_changed)
        grid_dome.addWidget(self.spn_wind, 5, 1)

        l_geom.addWidget(gb_dome)
        l_geom.addStretch()
        self.tabs.addTab(tab_geom, "Dome Geometry")

        # TAB 2: Strut Profile & Bearings
        tab_strut = QWidget()
        l_strut = QVBoxLayout(tab_strut)

        gb_ext = QGroupBox("Aluminum Strut Extrusion (AA 6061-T6)")
        grid_ext = QGridLayout(gb_ext)

        grid_ext.addWidget(QLabel("Strut Depth (mm):"), 0, 0)
        self.spn_depth = QDoubleSpinBox()
        self.spn_depth.setRange(100.0, 300.0)
        self.spn_depth.setValue(self.params.strut_depth_mm)
        self.spn_depth.valueChanged.connect(self._on_param_changed)
        grid_ext.addWidget(self.spn_depth, 0, 1)

        grid_ext.addWidget(QLabel("Flange Width (mm):"), 1, 0)
        self.spn_flange = QDoubleSpinBox()
        self.spn_flange.setRange(60.0, 180.0)
        self.spn_flange.setValue(self.params.strut_flange_width_mm)
        self.spn_flange.valueChanged.connect(self._on_param_changed)
        grid_ext.addWidget(self.spn_flange, 1, 1)

        grid_ext.addWidget(QLabel("Web Thickness (mm):"), 2, 0)
        self.spn_tw = QDoubleSpinBox()
        self.spn_tw.setRange(3.0, 15.0)
        self.spn_tw.setValue(self.params.strut_web_thickness_mm)
        self.spn_tw.valueChanged.connect(self._on_param_changed)
        grid_ext.addWidget(self.spn_tw, 2, 1)

        grid_ext.addWidget(QLabel("Flange Thickness (mm):"), 3, 0)
        self.spn_tf = QDoubleSpinBox()
        self.spn_tf.setRange(4.0, 20.0)
        self.spn_tf.setValue(self.params.strut_flange_thickness_mm)
        self.spn_tf.valueChanged.connect(self._on_param_changed)
        grid_ext.addWidget(self.spn_tf, 3, 1)

        grid_ext.addWidget(QLabel("Hub Bolt Diameter (mm):"), 4, 0)
        self.spn_bolt_d = QDoubleSpinBox()
        self.spn_bolt_d.setRange(12.0, 30.0)
        self.spn_bolt_d.setValue(self.params.hub_bolt_diameter_mm)
        self.spn_bolt_d.valueChanged.connect(self._on_param_changed)
        grid_ext.addWidget(self.spn_bolt_d, 4, 1)

        l_strut.addWidget(gb_ext)

        gb_shoe = QGroupBox("Perimeter Sliding Shoe Expansion Bearings")
        grid_shoe = QGridLayout(gb_shoe)

        grid_shoe.addWidget(QLabel("Number of Shoes:"), 0, 0)
        self.spn_num_shoes = QSpinBox()
        self.spn_num_shoes.setRange(8, 48)
        self.spn_num_shoes.setValue(self.params.num_perimeter_support_shoes)
        self.spn_num_shoes.valueChanged.connect(self._on_param_changed)
        grid_shoe.addWidget(self.spn_num_shoes, 0, 1)

        grid_shoe.addWidget(QLabel("Slide Slot Length (mm):"), 1, 0)
        self.spn_slot_len = QDoubleSpinBox()
        self.spn_slot_len.setRange(40.0, 250.0)
        self.spn_slot_len.setValue(self.params.shoe_slide_slot_length_mm)
        self.spn_slot_len.valueChanged.connect(self._on_param_changed)
        grid_shoe.addWidget(self.spn_slot_len, 1, 1)

        l_strut.addWidget(gb_shoe)
        l_strut.addStretch()
        self.tabs.addTab(tab_strut, "Extrusions & Bearings")

        # TAB 3: Design Audit
        tab_audit = QWidget()
        l_audit = QVBoxLayout(tab_audit)
        self.lbl_audit_text = QLabel("Calculating...")
        self.lbl_audit_text.setStyleSheet("font-family: 'Consolas'; font-size: 11px; color: #cbd5e1; background: #0f172a; padding: 10px; border-radius: 4px;")
        self.lbl_audit_text.setWordWrap(True)
        l_audit.addWidget(self.lbl_audit_text)
        l_audit.addStretch()
        self.tabs.addTab(tab_audit, "Design Audit")

        content_layout.addWidget(self.tabs, stretch=4)

        # Right Preview Canvas
        self.preview_widget = AluminumGeodesicDomePreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=6)

        main_layout.addLayout(content_layout)

        # Bottom Action Bar
        btn_bar = QHBoxLayout()
        btn_bar.addStretch()

        self.btn_apply = QPushButton("Apply (Modify)")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self._on_ok)
        btn_bar.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setObjectName("cancelBtn")
        self.btn_cancel.clicked.connect(self.reject)
        btn_bar.addWidget(self.btn_cancel)

        main_layout.addLayout(btn_bar)

    def _sync_params_from_ui(self):
        self.params.dome_span_diameter_mm = self.spn_span.value()
        self.params.dome_rise_height_mm = self.spn_rise.value()
        self.params.frequency_division = self.spn_freq.value()
        self.params.hub_type = DomeHubType(self.cmb_hub.currentText())
        self.params.live_load_kpa = self.spn_ll.value()
        self.params.wind_speed_ms = self.spn_wind.value()

        self.params.strut_depth_mm = self.spn_depth.value()
        self.params.strut_flange_width_mm = self.spn_flange.value()
        self.params.strut_web_thickness_mm = self.spn_tw.value()
        self.params.strut_flange_thickness_mm = self.spn_tf.value()
        self.params.hub_bolt_diameter_mm = self.spn_bolt_d.value()

        self.params.num_perimeter_support_shoes = self.spn_num_shoes.value()
        self.params.shoe_slide_slot_length_mm = self.spn_slot_len.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = AluminumGeodesicDomeEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        r = self.report
        p = self.params
        audit_text = (
            f"=== API 650 APPENDIX G & AA ADM COMPLIANCE AUDIT ===\n\n"
            f"* Dome Dimensions: Span \u00d8 {p.dome_span_diameter_mm/1000:.1f} m x Rise {p.dome_rise_height_mm/1000:.2f} m\n"
            f"* Spherical Radius: {r.spherical_radius_mm/1000:.1f} m | Apex Half-Angle: {r.half_apex_angle_deg:.1f}\u00b0\n"
            f"* Total Aluminum Mass: {r.total_dome_dead_weight_tonnes:.1f} t | Avg Strut Length: {r.average_strut_length_mm:.0f} mm\n\n"
            f"GLOBAL SNAP-THROUGH BUCKLING (TSIEN / G.4.2.2):\n"
            f"* Factored Downward Pressure: {r.factored_downward_pressure_kpa:.2f} kPa\n"
            f"* Allowable Buckling Pressure: {r.allowable_buckling_pressure_kpa:.2f} kPa\n"
            f"* Global Factor of Safety: FS = {r.global_buckling_factor_of_safety:.2f} (Code min 1.00) [{r.global_stability_status}]\n\n"
            f"INDIVIDUAL STRUT BUCKLING (6061-T6 / AA ADM 3.4.7):\n"
            f"* Strut Axial Thrust: {r.strut_axial_compression_kn:.1f} kN\n"
            f"* Out-of-Plane Buckling Capacity: {r.strut_allowable_compressive_capacity_kn:.1f} kN (\u03bb={r.strut_slenderness_ratio:.1f})\n"
            f"* Strut Buckling Utilization: {r.strut_buckling_utilization:.3f} [{ 'PASS' if r.strut_buckling_utilization <= 1.0 else 'FAIL' }]\n\n"
            f"NODE HUB BOLTS & SLIDING EXPANSION:\n"
            f"* Hub Bolt Shear Utilization: {r.hub_connection_utilization:.3f}\n"
            f"* Thermal Expansion \u0394R: {r.thermal_radial_expansion_mm:.1f} mm vs Slot Travel {r.allowable_slot_travel_mm:.1f} mm [{r.thermal_breathing_status}]\n"
            f"* Wind Uplift Anchorage: util {r.anchorage_utilization:.3f}\n\n"
            f"OVERALL STATUS: {r.adequacy}"
        )
        self.lbl_audit_text.setText(audit_text)

    def _on_param_changed(self):
        self._recalculate()

    def _on_apply(self):
        self._recalculate()
        self.dome_applied.emit({
            "span_diameter": self.params.dome_span_diameter_mm,
            "rise_height": self.params.dome_rise_height_mm,
            "frequency": self.params.frequency_division,
            "hub_type": self.params.hub_type.value,
            "strut_depth": self.params.strut_depth_mm,
            "adequacy": self.report.adequacy if self.report else "UNKNOWN"
        })

    def _on_ok(self):
        self._on_apply()
        self.accept()
