"""
gui/dialogs/offshore_subsea_template_dialog.py

Interactive Tekla-Themed Dialog for Subsea Drilling Mudline Template & Wellhead Guide Base
(Tekla Structures Macro S93 / API Spec 17D / ISO 13628-4 / NORSOK U-001 Parity).
Features live 2D CAD plan/elevation canvas, mudmat foundation plates, conductor guide funnels,
permanent guide base (PGB) guideposts, corner leveling piles, and overtrawlable deflector canopy.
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

from core.offshore_subsea_template_engine import (
    OffshoreSubseaTemplateParameters, OffshoreSubseaTemplateDesignReport,
    OffshoreSubseaTemplateEngine, TemplateSlotLayout
)


class OffshoreSubseaTemplatePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Subsea Mudline Drilling Template (Macro S93)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreSubseaTemplateParameters()
        self.report: Optional[OffshoreSubseaTemplateDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: OffshoreSubseaTemplateParameters, report: OffshoreSubseaTemplateDesignReport):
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

        if not self.report:
            return

        cx = w / 2.0
        cy = h / 2.0

        # Scale based on footprint
        fp_l = self.report.template_footprint_length_m
        fp_w = self.report.template_footprint_width_m
        scale_x = (w - 140.0) / max(6.0, fp_l)
        scale_y = (h - 100.0) / max(6.0, fp_w)
        scale = min(scale_x, scale_y)

        draw_l = fp_l * scale
        draw_w = fp_w * scale

        # Mudmat foundation perimeter
        rect_x = cx - draw_l / 2.0
        rect_y = cy - draw_w / 2.0
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 25)))
        painter.drawRect(QRectF(rect_x, rect_y, draw_l, draw_w))

        # Sloped deflector canopy dashed borders
        painter.setPen(QPen(QColor("#f97316"), 1.5, Qt.PenStyle.DashLine))
        deflector_inset = 0.8 * scale
        painter.drawRect(QRectF(rect_x + deflector_inset, rect_y + deflector_inset,
                                draw_l - 2 * deflector_inset, draw_w - 2 * deflector_inset))

        # Well Slot Slots & Conductor Funnels
        cols = 2
        rows = 2
        if self.params.slot_layout == TemplateSlotLayout.SIX_SLOT_2X3:
            cols = 3
        elif self.params.slot_layout == TemplateSlotLayout.EIGHT_SLOT_2X4:
            cols = 4

        sx_scaled = self.params.slot_spacing_x_m * scale
        sy_scaled = self.params.slot_spacing_y_m * scale
        guide_r = (self.params.conductor_guide_dia_mm / 2000.0) * scale

        painter.setFont(QFont("Segoe UI", 8))
        for r_idx in range(rows):
            for c_idx in range(cols):
                slot_cx = cx + (c_idx - (cols - 1) / 2.0) * sx_scaled
                slot_cy = cy + (r_idx - (rows - 1) / 2.0) * sy_scaled

                # Guide funnel circle
                painter.setPen(QPen(QColor("#eab308"), 2))
                painter.setBrush(QBrush(QColor(234, 179, 8, 45)))
                painter.drawEllipse(QPointF(slot_cx, slot_cy), guide_r, guide_r)

                # Inner casing bore
                painter.setPen(QPen(QColor("#64748b"), 1))
                painter.setBrush(QBrush(QColor(15, 23, 42)))
                painter.drawEllipse(QPointF(slot_cx, slot_cy), guide_r * 0.7, guide_r * 0.7)

                # Center crosshairs
                painter.setPen(QPen(QColor("#94a3b8"), 1, Qt.PenStyle.DotLine))
                painter.drawLine(int(slot_cx - guide_r - 4), int(slot_cy), int(slot_cx + guide_r + 4), int(slot_cy))
                painter.drawLine(int(slot_cx), int(slot_cy - guide_r - 4), int(slot_cx), int(slot_cy + guide_r + 4))

                # PGB Guideposts (4 around slot)
                pgb_off = guide_r * 1.5
                painter.setPen(QPen(QColor("#f59e0b"), 1))
                painter.setBrush(QBrush(QColor("#f59e0b")))
                for sign_x in [-1, 1]:
                    for sign_y in [-1, 1]:
                        px = slot_cx + sign_x * pgb_off
                        py = slot_cy + sign_y * pgb_off
                        painter.drawEllipse(QPointF(px, py), 3, 3)

        # 4 Corner Leveling Foundation Piles
        pile_r = (self.params.leveling_pile_outer_dia_mm / 2000.0) * scale
        pile_inset = 0.5 * scale
        corners = [
            (rect_x + pile_inset, rect_y + pile_inset),
            (rect_x + draw_l - pile_inset, rect_y + pile_inset),
            (rect_x + draw_l - pile_inset, rect_y + draw_w - pile_inset),
            (rect_x + pile_inset, rect_y + draw_w - pile_inset)
        ]
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor(16, 185, 129, 60)))
        for idx, (px, py) in enumerate(corners):
            painter.drawEllipse(QPointF(px, py), pile_r, pile_r)
            painter.setPen(QColor("#10b981"))
            painter.drawText(int(px - 10), int(py - pile_r - 4), f"P{idx + 1}")

        # Dimension / Spec Labels
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 25, f"MUDLINE TEMPLATE S81 | FOOTPRINT: {fp_l:.1f}m x {fp_w:.1f}m")
        painter.drawText(20, 42, f"WATER DEPTH: {self.params.water_depth_m:.0f} m | SLOTS: {self.report.num_slots}")
        painter.drawText(20, 59, f"MUDMAT BEARING: {self.report.seabed_contact_pressure_kpa:.1f} kPa / {self.params.seabed_soil_bearing_kpa:.1f} kPa")

        # Status badge
        is_ok = self.report.adequacy == "ADEQUATE"
        badge_color = QColor("#10b981") if is_ok else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 170, 15, 150, 28), 4, 4)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_text = "API 17D: ADEQUATE" if is_ok else "REINFORCE REQUIRED"
        painter.drawText(QRectF(w - 170, 15, 150, 28), Qt.AlignmentFlag.AlignCenter, status_text)


class OffshoreSubseaTemplateDialog(QDialog):
    """
    Subsea Drilling Mudline Template & Wellhead Guide Base Dialog (Macro S93).
    Accessible via Alt+Shift+N or Steel tab menu / catalog.
    """
    component_modified = Signal(dict)
    template_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreSubseaTemplateParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Subsea Drilling Mudline Template & Wellhead Guide Base (Macro S81)")
        self.resize(980, 680)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e222b;
                color: #e2e8f0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e222b;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 8px 16px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #1e222b;
                color: #38bdf8;
                border-bottom: 1px solid #1e222b;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 10px;
                font-weight: bold;
                color: #cbd5e1;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QLabel {
                color: #94a3b8;
                font-size: 9pt;
            }
            QDoubleSpinBox, QSpinBox, QComboBox, QLineEdit {
                background-color: #0f172a;
                border: 1px solid #334155;
                color: #e2e8f0;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 9pt;
            }
            QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus, QLineEdit:focus {
                border-color: #38bdf8;
            }
            QPushButton {
                background-color: #2563eb;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 16px;
                border-radius: 4px;
                border: none;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
            QPushButton#btn_cancel {
                background-color: #475569;
            }
            QPushButton#btn_cancel:hover {
                background-color: #334155;
            }
        """)

        self.params = params or OffshoreSubseaTemplateParameters()
        self.report = OffshoreSubseaTemplateEngine.calculate_design(self.params)

        self._build_ui()
        self._populate_fields(self.params)
        self._recalculate()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)

        # Header Info Bar
        hdr_layout = QHBoxLayout()
        title_lbl = QLabel("Subsea Drilling Mudline Template & Wellhead Guide Base (Macro S93)")
        title_lbl.setStyleSheet("font-size: 13pt; font-weight: bold; color: #38bdf8;")
        hdr_layout.addWidget(title_lbl)
        hdr_layout.addStretch()

        self.lbl_status = QLabel("Status: API 17D ADEQUATE")
        self.lbl_status.setStyleSheet("font-weight: bold; color: #22c55e;")
        hdr_layout.addWidget(self.lbl_status)
        main_layout.addLayout(hdr_layout)

        # Body: Left Tabs + Right 2D CAD Preview
        body_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_tab_slots(), "Template & Slots")
        self.tabs.addTab(self._build_tab_foundation(), "Mudmat & Soil")
        self.tabs.addTab(self._build_tab_leveling(), "Piles & Structural")
        body_layout.addWidget(self.tabs, stretch=4)

        # Right Preview Area
        right_panel = QVBoxLayout()
        preview_group = QGroupBox("2D Plan & Elevation CAD Canvas")
        preview_layout = QVBoxLayout(preview_group)
        self.preview_widget = OffshoreSubseaTemplatePreviewWidget()
        preview_layout.addWidget(self.preview_widget)
        right_panel.addWidget(preview_group, stretch=3)

        # Verification Output Group
        results_group = QGroupBox("API Spec 17D / NORSOK U-001 Verification Results")
        results_layout = QVBoxLayout(results_group)
        self.lbl_results = QLabel("Verification calculations initializing...")
        self.lbl_results.setStyleSheet("font-family: Consolas, monospace; font-size: 8pt; color: #cbd5e1;")
        self.lbl_results.setWordWrap(True)
        results_layout.addWidget(self.lbl_results)
        right_panel.addWidget(results_group, stretch=2)

        body_layout.addLayout(right_panel, stretch=5)
        main_layout.addLayout(body_layout)

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_modify = QPushButton("Modify")
        self.btn_modify.clicked.connect(self._on_modify)
        btn_layout.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setObjectName("btn_cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        main_layout.addLayout(btn_layout)

    def _build_tab_slots(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp_slots = QGroupBox("Well Slots Architecture")
        grid = QGridLayout(grp_slots)

        grid.addWidget(QLabel("Slot Layout Pattern:"), 0, 0)
        self.cmb_layout = QComboBox()
        self.cmb_layout.addItems([e.value for e in TemplateSlotLayout])
        self.cmb_layout.currentIndexChanged.connect(self._recalculate)
        grid.addWidget(self.cmb_layout, 0, 1)

        grid.addWidget(QLabel("Slot Spacing X (m):"), 1, 0)
        self.spn_spc_x = QDoubleSpinBox()
        self.spn_spc_x.setRange(2.0, 15.0)
        self.spn_spc_x.setSingleStep(0.5)
        self.spn_spc_x.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_spc_x, 1, 1)

        grid.addWidget(QLabel("Slot Spacing Y (m):"), 2, 0)
        self.spn_spc_y = QDoubleSpinBox()
        self.spn_spc_y.setRange(2.0, 15.0)
        self.spn_spc_y.setSingleStep(0.5)
        self.spn_spc_y.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_spc_y, 2, 1)

        grid.addWidget(QLabel("Conductor Guide Dia (mm):"), 3, 0)
        self.spn_cond_dia = QDoubleSpinBox()
        self.spn_cond_dia.setRange(500.0, 1500.0)
        self.spn_cond_dia.setSingleStep(10.0)
        self.spn_cond_dia.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_cond_dia, 3, 1)

        grid.addWidget(QLabel("Conductor Wall Thk (mm):"), 4, 0)
        self.spn_cond_thk = QDoubleSpinBox()
        self.spn_cond_thk.setRange(10.0, 60.0)
        self.spn_cond_thk.setSingleStep(2.0)
        self.spn_cond_thk.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_cond_thk, 4, 1)

        grid.addWidget(QLabel("Guide Funnel Height (m):"), 5, 0)
        self.spn_cond_h = QDoubleSpinBox()
        self.spn_cond_h.setRange(1.0, 8.0)
        self.spn_cond_h.setSingleStep(0.2)
        self.spn_cond_h.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_cond_h, 5, 1)

        layout.addWidget(grp_slots)
        layout.addStretch()
        return widget

    def _build_tab_foundation(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp_mudmat = QGroupBox("Seabed Mudmat & Geotechnical Bearing")
        grid = QGridLayout(grp_mudmat)

        grid.addWidget(QLabel("Mudmat Perimeter Overhang (m):"), 0, 0)
        self.spn_overhang = QDoubleSpinBox()
        self.spn_overhang.setRange(0.2, 5.0)
        self.spn_overhang.setSingleStep(0.2)
        self.spn_overhang.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_overhang, 0, 1)

        grid.addWidget(QLabel("Mudmat Plate Thk (mm):"), 1, 0)
        self.spn_mat_thk = QDoubleSpinBox()
        self.spn_mat_thk.setRange(10.0, 50.0)
        self.spn_mat_thk.setSingleStep(5.0)
        self.spn_mat_thk.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_mat_thk, 1, 1)

        grid.addWidget(QLabel("Allowable Soil Bearing (kPa):"), 2, 0)
        self.spn_bearing = QDoubleSpinBox()
        self.spn_bearing.setRange(10.0, 500.0)
        self.spn_bearing.setSingleStep(5.0)
        self.spn_bearing.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_bearing, 2, 1)

        grid.addWidget(QLabel("Template Dry Mass (tonnes):"), 3, 0)
        self.spn_mass = QDoubleSpinBox()
        self.spn_mass.setRange(20.0, 1000.0)
        self.spn_mass.setSingleStep(10.0)
        self.spn_mass.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_mass, 3, 1)

        grid.addWidget(QLabel("Water Depth (m):"), 4, 0)
        self.spn_depth = QDoubleSpinBox()
        self.spn_depth.setRange(50.0, 4000.0)
        self.spn_depth.setSingleStep(50.0)
        self.spn_depth.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_depth, 4, 1)

        layout.addWidget(grp_mudmat)
        layout.addStretch()
        return widget

    def _build_tab_leveling(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        grp_piles = QGroupBox("Corner Foundation Leveling Piles & Protection")
        grid = QGridLayout(grp_piles)

        grid.addWidget(QLabel("Leveling Pile Outer Dia (mm):"), 0, 0)
        self.spn_pile_dia = QDoubleSpinBox()
        self.spn_pile_dia.setRange(400.0, 1500.0)
        self.spn_pile_dia.setSingleStep(50.0)
        self.spn_pile_dia.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pile_dia, 0, 1)

        grid.addWidget(QLabel("Leveling Pile Wall Thk (mm):"), 1, 0)
        self.spn_pile_thk = QDoubleSpinBox()
        self.spn_pile_thk.setRange(10.0, 50.0)
        self.spn_pile_thk.setSingleStep(2.0)
        self.spn_pile_thk.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_pile_thk, 1, 1)

        grid.addWidget(QLabel("BOP Dynamic Landing Load (kN):"), 2, 0)
        self.spn_bop_load = QDoubleSpinBox()
        self.spn_bop_load.setRange(100.0, 5000.0)
        self.spn_bop_load.setSingleStep(50.0)
        self.spn_bop_load.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_bop_load, 2, 1)

        grid.addWidget(QLabel("Trawl Board Impact Pull (kN):"), 3, 0)
        self.spn_trawl = QDoubleSpinBox()
        self.spn_trawl.setRange(50.0, 3000.0)
        self.spn_trawl.setSingleStep(50.0)
        self.spn_trawl.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_trawl, 3, 1)

        grid.addWidget(QLabel("Canopy Deflector Slope (deg):"), 4, 0)
        self.spn_canopy_deg = QDoubleSpinBox()
        self.spn_canopy_deg.setRange(15.0, 60.0)
        self.spn_canopy_deg.setSingleStep(5.0)
        self.spn_canopy_deg.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_canopy_deg, 4, 1)

        grid.addWidget(QLabel("Steel Grade:"), 5, 0)
        self.txt_grade = QLineEdit("S355ML / Subsea Structural")
        grid.addWidget(self.txt_grade, 5, 1)

        grid.addWidget(QLabel("Yield Strength fy (MPa):"), 6, 0)
        self.spn_fy = QDoubleSpinBox()
        self.spn_fy.setRange(250.0, 690.0)
        self.spn_fy.setSingleStep(10.0)
        self.spn_fy.valueChanged.connect(self._recalculate)
        grid.addWidget(self.spn_fy, 6, 1)

        layout.addWidget(grp_piles)
        layout.addStretch()
        return widget

    def _populate_fields(self, p: OffshoreSubseaTemplateParameters):
        self.cmb_layout.setCurrentText(p.slot_layout.value)
        self.spn_spc_x.setValue(p.slot_spacing_x_m)
        self.spn_spc_y.setValue(p.slot_spacing_y_m)
        self.spn_cond_dia.setValue(p.conductor_guide_dia_mm)
        self.spn_cond_thk.setValue(p.conductor_guide_thk_mm)
        self.spn_cond_h.setValue(p.conductor_guide_height_m)
        self.spn_overhang.setValue(p.mudmat_perimeter_overhang_m)
        self.spn_mat_thk.setValue(p.mudmat_plate_thk_mm)
        self.spn_bearing.setValue(p.seabed_soil_bearing_kpa)
        self.spn_mass.setValue(p.template_dry_mass_tonnes)
        self.spn_depth.setValue(p.water_depth_m)
        self.spn_pile_dia.setValue(p.leveling_pile_outer_dia_mm)
        self.spn_pile_thk.setValue(p.leveling_pile_wall_thk_mm)
        self.spn_bop_load.setValue(p.bop_landing_impact_kn)
        self.spn_trawl.setValue(p.trawl_board_impact_kn)
        self.spn_canopy_deg.setValue(p.overtrawlable_angle_deg)
        self.txt_grade.setText(p.steel_grade)
        self.spn_fy.setValue(p.yield_strength_mpa)

    def _read_params_from_ui(self) -> OffshoreSubseaTemplateParameters:
        return OffshoreSubseaTemplateParameters(
            slot_layout=TemplateSlotLayout(self.cmb_layout.currentText()),
            slot_spacing_x_m=self.spn_spc_x.value(),
            slot_spacing_y_m=self.spn_spc_y.value(),
            conductor_guide_dia_mm=self.spn_cond_dia.value(),
            conductor_guide_thk_mm=self.spn_cond_thk.value(),
            conductor_guide_height_m=self.spn_cond_h.value(),
            mudmat_perimeter_overhang_m=self.spn_overhang.value(),
            mudmat_plate_thk_mm=self.spn_mat_thk.value(),
            seabed_soil_bearing_kpa=self.spn_bearing.value(),
            template_dry_mass_tonnes=self.spn_mass.value(),
            water_depth_m=self.spn_depth.value(),
            leveling_pile_outer_dia_mm=self.spn_pile_dia.value(),
            leveling_pile_wall_thk_mm=self.spn_pile_thk.value(),
            bop_landing_impact_kn=self.spn_bop_load.value(),
            trawl_board_impact_kn=self.spn_trawl.value(),
            overtrawlable_angle_deg=self.spn_canopy_deg.value(),
            steel_grade=self.txt_grade.text(),
            yield_strength_mpa=self.spn_fy.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = OffshoreSubseaTemplateEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        res_txt = (
            f"=== API SPEC 17D / NORSOK U-001 SUBSEA TEMPLATE VERIFICATION ===\n"
            f"Slots & Size:      {self.report.num_slots} Slots | Footprint = {self.report.template_footprint_length_m:.1f} m x {self.report.template_footprint_width_m:.1f} m\n"
            f"Seabed Mudmat:     Total Area = {self.report.mudmat_bearing_area_m2:.1f} m2 | Soil q = {self.report.seabed_contact_pressure_kpa:.1f} kPa vs Allowable {self.report.allowable_soil_bearing_kpa:.1f} kPa (util={self.report.mudmat_bearing_utilization:.2f})\n"
            f"Conductor Guide:   BOP Stress = {self.report.conductor_bending_stress_mpa:.1f} MPa (util={self.report.conductor_flexure_utilization:.2f})\n"
            f"Overtrawl Canopy:  Snag Sigma = {self.report.trawl_deflector_stress_mpa:.1f} MPa (util={self.report.trawl_deflector_utilization:.2f})\n"
            f"Leveling Piles:    Max Pile Thrust = {self.report.pile_axial_load_kn:.1f} kN vs Capacity {self.report.pile_axial_capacity_kn:.1f} kN (util={self.report.pile_utilization:.2f})\n"
            f"OVERALL STATUS:    {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        status_color = "#22c55e" if self.report.adequacy == "ADEQUATE" else "#ef4444"
        self.lbl_status.setStyleSheet(f"color: {status_color}; font-weight: bold;")
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Mudmat Util: {self.report.mudmat_bearing_utilization:.2f} | Trawl Util: {self.report.trawl_deflector_utilization:.2f}")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "OFFSHORE_SUBSEA_TEMPLATE_S81", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.template_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "OFFSHORE_SUBSEA_TEMPLATE_S81", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.template_applied.emit(data)
