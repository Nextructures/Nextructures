"""
gui/dialogs/conveyor_gallery_dialog.py

Interactive Tekla-Themed Dialog for Overland & Plant Belt Conveyor Truss Galleries & Bents
(Tekla Structures Macro S95 / CEMA / ISO 5048 / DIN 22101 Parity).
Features live 2D CAD elevation preview canvas, CEMA deflection verification (L/600 limit),
chords axial capacity, and support bent stability analysis.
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

from core.conveyor_gallery_engine import (
    ConveyorGalleryParameters, ConveyorGalleryDesignReport, ConveyorGalleryEngine,
    GalleryCrossSectionType, BentSupportType
)


class ConveyorGalleryPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the conveyor truss gallery elevation, belt bed, and support bents."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = ConveyorGalleryParameters()
        self.report: Optional[ConveyorGalleryDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: ConveyorGalleryParameters, report: ConveyorGalleryDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#0d1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        cx = w * 0.50
        base_y = h - 35.0
        avail_h = h - 75.0

        span_m = max(10.0, float(self.params.gallery_span_m))
        h_gal_m = max(1.8, float(self.params.gallery_height_m))
        h_bent_m = max(3.0, float(self.params.bent_height_m))
        tot_h_m = h_bent_m + h_gal_m

        scale_x = (w - 180.0) / span_m
        scale_y = avail_h / tot_h_m
        scale = min(scale_x, scale_y)

        draw_span = span_m * scale
        draw_h_gal = h_gal_m * scale
        draw_h_bent = h_bent_m * scale

        x_left = cx - draw_span / 2.0
        x_right = cx + draw_span / 2.0
        y_bot_chord = base_y - draw_h_bent
        y_top_chord = y_bot_chord - draw_h_gal

        # 1. Ground Level Baseline
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(20, int(base_y), int(w - 20), int(base_y))

        # 2. Support Bents (Left and Right A-Frames)
        spread_px = float(self.params.bent_base_spread_m) * scale * 0.75
        painter.setPen(QPen(QColor("#64748b"), 3))
        # Left bent legs
        painter.drawLine(int(x_left - spread_px / 2.0), int(base_y), int(x_left), int(y_bot_chord))
        painter.drawLine(int(x_left + spread_px / 2.0), int(base_y), int(x_left), int(y_bot_chord))
        # Right bent legs
        painter.drawLine(int(x_right - spread_px / 2.0), int(base_y), int(x_right), int(y_bot_chord))
        painter.drawLine(int(x_right + spread_px / 2.0), int(base_y), int(x_right), int(y_bot_chord))

        # Bent footings
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.drawRect(QRectF(x_left - spread_px / 2.0 - 8.0, base_y - 4.0, 16.0, 6.0))
        painter.drawRect(QRectF(x_left + spread_px / 2.0 - 8.0, base_y - 4.0, 16.0, 6.0))
        painter.drawRect(QRectF(x_right - spread_px / 2.0 - 8.0, base_y - 4.0, 16.0, 6.0))
        painter.drawRect(QRectF(x_right + spread_px / 2.0 - 8.0, base_y - 4.0, 16.0, 6.0))

        # 3. Gallery Box Truss Enclosure Outline
        gal_rect = QRectF(x_left, y_top_chord, draw_span, draw_h_gal)
        painter.setBrush(QBrush(QColor(41, 128, 185, 30)))
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.drawRect(gal_rect)

        # 4. Top & Bottom Longitudinal Chords
        painter.setPen(QPen(QColor("#0284c7"), 3))
        painter.drawLine(int(x_left), int(y_top_chord), int(x_right), int(y_top_chord))
        painter.drawLine(int(x_left), int(y_bot_chord), int(x_right), int(y_bot_chord))

        # 5. Warren Truss Posts & Diagonal Lacing
        n_panels = max(4, int(span_m / max(1.0, float(self.params.bay_panel_length_m))))
        panel_w = draw_span / n_panels
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        for p in range(n_panels + 1):
            px = x_left + p * panel_w
            painter.drawLine(int(px), int(y_top_chord), int(px), int(y_bot_chord))
            if p < n_panels:
                # Diagonal lace
                if p % 2 == 0:
                    painter.drawLine(int(px), int(y_bot_chord), int(px + panel_w), int(y_top_chord))
                else:
                    painter.drawLine(int(px), int(y_top_chord), int(px + panel_w), int(y_bot_chord))

        # 6. Conveyor Belt & Idler Centerline
        y_belt = y_bot_chord - draw_h_gal * 0.35
        painter.setPen(QPen(QColor("#2c3e50"), 3))
        painter.drawLine(int(x_left), int(y_belt), int(x_right), int(y_belt))

        # Belt idler rolls indicators
        painter.setPen(QPen(QColor("#e67e22"), 2))
        for p in range(n_panels):
            px = x_left + (p + 0.5) * panel_w
            painter.drawLine(int(px - 6), int(y_belt + 3), int(px + 6), int(y_belt + 3))

        # 7. Annotations
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 20, f"Conveyor Gallery: Span L = {self.params.gallery_span_m:.1f}m | H_bent = {self.params.bent_height_m:.1f}m | Belt = {self.params.belt_width_mm:.0f}mm ({self.params.conveyor_capacity_tph:.0f} t/h)")
        painter.drawText(15, 38, f"CEMA Deflection: Delta = {self.report.midspan_deflection_mm:.1f} mm <= {self.report.allowable_deflection_mm:.1f} mm (L/600 Limit)")
        painter.drawText(int(w - 230), 20, f"Chord Stress Ratio: {self.report.chord_stress_ratio:.2f}")
        painter.drawText(int(w - 230), 38, f"Bent Stability Ratio: {self.report.bent_stress_ratio:.2f}")
        painter.drawText(int(w - 230), 56, f"Factored Load: {self.report.total_factored_vertical_load_kn_per_m:.2f} kN/m")


class ConveyorGalleryDialog(QDialog):
    """Tekla-Themed Dialog for Conveyor Truss Gallery & Bents (Macro S95)."""

    conveyor_gallery_applied = Signal(dict)

    def __init__(self, params: Optional[ConveyorGalleryParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or ConveyorGalleryParameters()
        self.report: Optional[ConveyorGalleryDesignReport] = None

        self.setWindowTitle("Belt Conveyor Truss Gallery & Bents S95 - CEMA / ISO 5048")
        self.setMinimumSize(880, 680)
        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #1e222b;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e222b;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 7px 16px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #1e222b;
                color: #38bdf8;
                font-weight: bold;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 12px;
                font-weight: bold;
                color: #38bdf8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
            QLabel {
                color: #cbd5e1;
            }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 3px;
                color: #f8fafc;
                padding: 4px 6px;
            }
            QPushButton {
                background-color: #334155;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 14px;
                min-width: 75px;
            }
            QPushButton:hover {
                background-color: #475569;
            }
            QPushButton#primary_btn {
                background-color: #0284c7;
                border: 1px solid #0369a1;
            }
            QPushButton#primary_btn:hover {
                background-color: #0369a1;
            }
        """)

        main_layout = QVBoxLayout(self)

        self.preview_widget = ConveyorGalleryPreviewWidget()
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget()

        # Tab 1: Gallery Geometry & Bents
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Gallery Mark:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Cross-Section:"), 0, 2)
        self.cb_cross_sect = QComboBox()
        for cs in GalleryCrossSectionType:
            self.cb_cross_sect.addItem(cs.value, cs)
        l_geom.addWidget(self.cb_cross_sect, 0, 3)

        l_geom.addWidget(QLabel("Gallery Span (m):"), 1, 0)
        self.sp_span = QDoubleSpinBox()
        self.sp_span.setRange(8.0, 75.0)
        self.sp_span.setValue(self.params.gallery_span_m)
        l_geom.addWidget(self.sp_span, 1, 1)

        l_geom.addWidget(QLabel("Gallery Width (m):"), 1, 2)
        self.sp_width = QDoubleSpinBox()
        self.sp_width.setRange(1.8, 6.0)
        self.sp_width.setValue(self.params.gallery_width_m)
        l_geom.addWidget(self.sp_width, 1, 3)

        l_geom.addWidget(QLabel("Gallery Height (m):"), 2, 0)
        self.sp_height = QDoubleSpinBox()
        self.sp_height.setRange(1.8, 5.0)
        self.sp_height.setValue(self.params.gallery_height_m)
        l_geom.addWidget(self.sp_height, 2, 1)

        l_geom.addWidget(QLabel("Truss Panel Length (m):"), 2, 2)
        self.sp_panel_len = QDoubleSpinBox()
        self.sp_panel_len.setRange(1.5, 6.0)
        self.sp_panel_len.setValue(self.params.bay_panel_length_m)
        l_geom.addWidget(self.sp_panel_len, 2, 3)

        l_geom.addWidget(QLabel("Support Bent Height (m):"), 3, 0)
        self.sp_bent_h = QDoubleSpinBox()
        self.sp_bent_h.setRange(2.0, 35.0)
        self.sp_bent_h.setValue(self.params.bent_height_m)
        l_geom.addWidget(self.sp_bent_h, 3, 1)

        l_geom.addWidget(QLabel("Bent Base Spread (m):"), 3, 2)
        self.sp_bent_spread = QDoubleSpinBox()
        self.sp_bent_spread.setRange(1.5, 12.0)
        self.sp_bent_spread.setValue(self.params.bent_base_spread_m)
        l_geom.addWidget(self.sp_bent_spread, 3, 3)

        tab_geom.setLayout(l_geom)
        self.tabs.addTab(tab_geom, "Gallery Geometry & Bents")

        # Tab 2: Conveyor & Material Demands (CEMA)
        tab_cema = QWidget()
        l_cema = QGridLayout(tab_cema)

        l_cema.addWidget(QLabel("Belt Width (mm):"), 0, 0)
        self.sp_belt_w = QDoubleSpinBox()
        self.sp_belt_w.setRange(600.0, 3000.0)
        self.sp_belt_w.setValue(self.params.belt_width_mm)
        l_cema.addWidget(self.sp_belt_w, 0, 1)

        l_cema.addWidget(QLabel("Trough Angle (deg):"), 0, 2)
        self.sp_trough = QDoubleSpinBox()
        self.sp_trough.setRange(20.0, 45.0)
        self.sp_trough.setValue(self.params.idler_trough_angle_deg)
        l_cema.addWidget(self.sp_trough, 0, 3)

        l_cema.addWidget(QLabel("Capacity (t/h):"), 1, 0)
        self.sp_tph = QDoubleSpinBox()
        self.sp_tph.setRange(100.0, 20000.0)
        self.sp_tph.setValue(self.params.conveyor_capacity_tph)
        l_cema.addWidget(self.sp_tph, 1, 1)

        l_cema.addWidget(QLabel("Bulk Density (t/m3):"), 1, 2)
        self.sp_rho = QDoubleSpinBox()
        self.sp_rho.setRange(0.5, 3.5)
        self.sp_rho.setValue(self.params.bulk_material_density_t_m3)
        l_cema.addWidget(self.sp_rho, 1, 3)

        l_cema.addWidget(QLabel("Belt Speed (m/s):"), 2, 0)
        self.sp_speed = QDoubleSpinBox()
        self.sp_speed.setRange(0.5, 8.0)
        self.sp_speed.setValue(self.params.belt_speed_m_s)
        l_cema.addWidget(self.sp_speed, 2, 1)

        l_cema.addWidget(QLabel("Wind Speed (m/s):"), 2, 2)
        self.sp_wind = QDoubleSpinBox()
        self.sp_wind.setRange(20.0, 60.0)
        self.sp_wind.setValue(self.params.basic_wind_speed_m_s)
        l_cema.addWidget(self.sp_wind, 2, 3)

        self.chk_dual_walkways = QCheckBox("Dual Walkways (Both Sides)")
        self.chk_dual_walkways.setChecked(self.params.has_dual_walkways)
        l_cema.addWidget(self.chk_dual_walkways, 3, 0)

        self.chk_enclosed = QCheckBox("Enclosed Roof & Wall Cladding")
        self.chk_enclosed.setChecked(self.params.has_roof_and_wall_cladding)
        l_cema.addWidget(self.chk_enclosed, 3, 2)

        tab_cema.setLayout(l_cema)
        self.tabs.addTab(tab_cema, "Conveyor & Material Demands")

        # Tab 3: Structural Sections & Steel
        tab_sec = QWidget()
        l_sec = QGridLayout(tab_sec)

        l_sec.addWidget(QLabel("Chord Section:"), 0, 0)
        self.ed_chord_sec = QLineEdit(self.params.chord_section)
        l_sec.addWidget(self.ed_chord_sec, 0, 1)

        l_sec.addWidget(QLabel("Chord Area (cm2):"), 0, 2)
        self.sp_chord_area = QDoubleSpinBox()
        self.sp_chord_area.setRange(30.0, 400.0)
        self.sp_chord_area.setValue(self.params.chord_area_cm2)
        l_sec.addWidget(self.sp_chord_area, 0, 3)

        l_sec.addWidget(QLabel("Steel Grade:"), 1, 0)
        self.ed_steel = QLineEdit(self.params.steel_grade)
        l_sec.addWidget(self.ed_steel, 1, 1)

        l_sec.addWidget(QLabel("Yield Strength Fy (MPa):"), 1, 2)
        self.sp_fy = QDoubleSpinBox()
        self.sp_fy.setRange(200.0, 650.0)
        self.sp_fy.setValue(self.params.steel_yield_mpa)
        l_sec.addWidget(self.sp_fy, 1, 3)

        tab_sec.setLayout(l_sec)
        self.tabs.addTab(tab_sec, "Structural Profiles")

        # Tab 4: Design Report
        tab_rep = QWidget()
        l_rep = QVBoxLayout(tab_rep)
        self.lbl_report_status = QLabel("STATUS: CALCULATING...")
        self.lbl_report_status.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px;")
        l_rep.addWidget(self.lbl_report_status)

        self.lbl_report_details = QLabel()
        self.lbl_report_details.setWordWrap(True)
        self.lbl_report_details.setStyleSheet("font-family: 'Consolas', monospace; font-size: 11px; background-color: #0f172a; padding: 8px; border-radius: 4px;")
        l_rep.addWidget(self.lbl_report_details)

        tab_rep.setLayout(l_rep)
        self.tabs.addTab(tab_rep, "CEMA / ISO 5048 Report")

        main_layout.addWidget(self.tabs)

        # Bottom Action Buttons
        btn_bar = QHBoxLayout()
        self.btn_recalc = QPushButton("Verify CEMA / ISO")
        self.btn_recalc.clicked.connect(self._recalculate)
        btn_bar.addWidget(self.btn_recalc)

        btn_bar.addStretch()

        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_bar.addWidget(self.btn_close)

        main_layout.addLayout(btn_bar)

        # Live update hooks
        self.sp_span.valueChanged.connect(self._recalculate)
        self.sp_width.valueChanged.connect(self._recalculate)
        self.sp_height.valueChanged.connect(self._recalculate)
        self.sp_tph.valueChanged.connect(self._recalculate)
        self.sp_speed.valueChanged.connect(self._recalculate)
        self.sp_bent_h.valueChanged.connect(self._recalculate)
        self.sp_chord_area.valueChanged.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.gallery_cross_section = self.cb_cross_sect.currentData()
        self.params.gallery_span_m = self.sp_span.value()
        self.params.gallery_width_m = self.sp_width.value()
        self.params.gallery_height_m = self.sp_height.value()
        self.params.bay_panel_length_m = self.sp_panel_len.value()
        self.params.bent_height_m = self.sp_bent_h.value()
        self.params.bent_base_spread_m = self.sp_bent_spread.value()
        self.params.belt_width_mm = self.sp_belt_w.value()
        self.params.idler_trough_angle_deg = self.sp_trough.value()
        self.params.conveyor_capacity_tph = self.sp_tph.value()
        self.params.bulk_material_density_t_m3 = self.sp_rho.value()
        self.params.belt_speed_m_s = self.sp_speed.value()
        self.params.basic_wind_speed_m_s = self.sp_wind.value()
        self.params.has_dual_walkways = self.chk_dual_walkways.isChecked()
        self.params.has_roof_and_wall_cladding = self.chk_enclosed.isChecked()
        self.params.chord_section = self.ed_chord_sec.text()
        self.params.chord_area_cm2 = self.sp_chord_area.value()
        self.params.steel_grade = self.ed_steel.text()
        self.params.steel_yield_mpa = self.sp_fy.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = ConveyorGalleryEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"MATERIAL LINEAR LOAD:       {self.report.material_linear_load_kn_per_m:.2f} kN/m ({self.params.conveyor_capacity_tph:.0f} t/h at {self.params.belt_speed_m_s:.1f} m/s)\n"
            f"TOTAL VERTICAL ULS LOAD:    {self.report.total_factored_vertical_load_kn_per_m:.2f} kN/m\n"
            f"LATERAL WIND LOAD:          {self.report.lateral_wind_load_kn_per_m:.2f} kN/m\n"
            f"GALLERY MAX MOMENT:         {self.report.gallery_max_moment_knm:.1f} kNm\n"
            f"CHORD AXIAL FORCE N_Ed:     {self.report.chord_axial_force_kn:.1f} kN / {self.report.chord_capacity_kn:.1f} kN (Cap)\n"
            f"CHORD STRESS RATIO:         {self.report.chord_stress_ratio:.2f} <= 1.00 ({'PASS' if self.report.chord_stress_ok else 'FAIL'})\n"
            f"MIDSPAN DEFLECTION:         {self.report.midspan_deflection_mm:.1f} mm <= {self.report.allowable_deflection_mm:.1f} mm (CEMA L/600 Limit: {'PASS' if self.report.deflection_ok else 'FAIL'})\n"
            f"BENT COLUMN LEG COMPRESSION:{self.report.bent_axial_compression_kn:.1f} kN / {self.report.bent_column_capacity_kn:.1f} kN (Cap)\n"
            f"BENT STABILITY RATIO:       {self.report.bent_stress_ratio:.2f} <= 1.00 ({'PASS' if self.report.bent_stability_ok else 'FAIL'})\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.conveyor_gallery_applied.emit({
            "name": self.params.name,
            "span_m": self.params.gallery_span_m,
            "belt_width_mm": self.params.belt_width_mm,
            "capacity_tph": self.params.conveyor_capacity_tph,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
