"""
coating_schedule_dialog.py

Interactive Studio Dialog for:
- Surface Treatment & Protective Paint Systems (ISO 12944 / SSPC)
- Passive Fire Protection (PFP) Section Factor (Ap/V) & Thickness Calculations (UL 263 / BS 476 / EN 13381)
- 3D Fireproofing Envelope, Connection Block-Out Clearances & 2D CAD Cross-Section Canvas
Strict Zero-Emoji Policy across all controls, canvases, tables, and dialog titles.
"""

import os
from typing import Dict, List, Optional, Any, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QLineEdit, QMessageBox, QFileDialog, QFrame, QSplitter
)
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QPolygonF

from core.coating.coating_engine import (
    CorrosivityCategory, SurfacePrepGrade, SspcStandard, PfpType,
    ExposureType, PaintCoat, CoatingSystemSpec, SectionFactorCalculator,
    SectionFactorResult, PfpCalculationResult, CoatingCalculationResult, CoatingEngine
)
from core.coating.fireproofing_engine import (
    FireproofingJacketType, BlockoutInterval, FireproofingJacket,
    FireproofingScheduleManager
)


class PfpCrossSectionPreviewWidget(QWidget):
    """
    Live 2D CAD Cross-Section preview canvas rendering steel profile,
    contour/boxed fireproofing jacket envelope, and dimension HUD.
    """
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(320, 260)
        self.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 6px;")

        # Active parameters for rendering
        self.depth_mm: float = 300.0
        self.flange_width_mm: float = 150.0
        self.flange_thk_mm: float = 15.0
        self.web_thk_mm: float = 10.0
        self.jacket_type: FireproofingJacketType = FireproofingJacketType.CONTOUR
        self.thickness_mm: float = 20.0
        self.fire_rating_min: int = 60
        self.section_factor_m_inv: float = 145.0

    def update_params(
        self,
        depth: float,
        flange_width: float,
        flange_thk: float,
        web_thk: float,
        jacket_type: FireproofingJacketType,
        thickness: float,
        fire_rating: int,
        section_factor: float
    ):
        self.depth_mm = depth
        self.flange_width_mm = flange_width
        self.flange_thk_mm = flange_thk
        self.web_thk_mm = web_thk
        self.jacket_type = jacket_type
        self.thickness_mm = thickness
        self.fire_rating_min = fire_rating
        self.section_factor_m_inv = section_factor
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Background grid
        painter.fillRect(0, 0, w, h, QColor("#0f172a"))
        grid_pen = QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine)
        painter.setPen(grid_pen)
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        # Scale factor
        total_d = self.depth_mm + 2.0 * self.thickness_mm
        total_w = self.flange_width_mm + 2.0 * self.thickness_mm
        max_dim = max(total_d, total_w, 100.0)
        scale = min((w - 80) / max_dim, (h - 80) / max_dim)

        cx = w / 2.0
        cy = h / 2.0

        # Create jacket instance to retrieve 2D polygons
        dummy_jacket = FireproofingJacket(
            element_id=0, mark="PREVIEW", profile="PROFILE", member_type="BEAM",
            length_mm=1000.0, depth_mm=self.depth_mm, flange_width_mm=self.flange_width_mm,
            flange_thk_mm=self.flange_thk_mm, web_thk_mm=self.web_thk_mm,
            jacket_type=self.jacket_type, thickness_mm=self.thickness_mm
        )
        steel_pts, pfp_pts = dummy_jacket.get_contour_2d_points()

        # Draw Fireproofing Jacket Envelope
        pfp_poly = QPolygonF([QPointF(cx + px * scale, cy - py * scale) for px, py in pfp_pts])
        pfp_brush = QBrush(QColor(234, 179, 8, 120))  # Amber translucent
        pfp_pen = QPen(QColor("#eab308"), 2, Qt.PenStyle.DashLine)
        painter.setPen(pfp_pen)
        painter.setBrush(pfp_brush)
        painter.drawPolygon(pfp_poly)

        # Draw Structural Steel Profile
        steel_poly = QPolygonF([QPointF(cx + px * scale, cy - py * scale) for px, py in steel_pts])
        steel_brush = QBrush(QColor("#334155"))
        steel_pen = QPen(QColor("#94a3b8"), 2)
        painter.setPen(steel_pen)
        painter.setBrush(steel_brush)
        painter.drawPolygon(steel_poly)

        # Dimension / HUD Overlay text
        painter.setPen(QColor("#f8fafc"))
        font = QFont("Consolas", 9)
        painter.setFont(font)
        hud_lines = [
            f"Steel Profile: {self.depth_mm:.0f}x{self.flange_width_mm:.0f}mm",
            f"PFP Jacket: {self.jacket_type.value}",
            f"Thickness: {self.thickness_mm:.1f} mm | Rating: {self.fire_rating_min} min",
            f"Section Factor Ap/V: {self.section_factor_m_inv:.1f} m^-1"
        ]
        y_offset = 20
        for line in hud_lines:
            painter.drawText(14, y_offset, line)
            y_offset += 16


class CoatingScheduleDialog(QDialog):
    """
    Surface Treatment, Protective Coatings & Fireproofing Schedule Studio Dialog.
    """
    def __init__(
        self,
        scene_objects: Optional[List[Dict[str, Any]]] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Surface Treatment and Fireproofing Schedule Studio")
        self.resize(1080, 700)

        self.scene_objects = scene_objects or []
        self.schedule_manager = FireproofingScheduleManager()
        self._init_defaults_from_scene()

        self._init_ui()
        self._on_preset_changed()
        self._recalculate_pfp()

    def _init_defaults_from_scene(self):
        """Populate initial fireproofing jackets from scene objects or defaults."""
        if self.scene_objects:
            for idx, obj in enumerate(self.scene_objects, 1):
                elem_type = obj.get("type", "BEAM")
                mark = obj.get("part_mark", obj.get("assembly_mark", f"M{idx}"))
                profile = obj.get("profile", "W14X90")
                d = float(obj.get("dz", 356.0) if elem_type != "COLUMN" else obj.get("dy", 356.0))
                bf = float(obj.get("dy", 370.0) if elem_type != "COLUMN" else obj.get("dx", 370.0))
                length = float(obj.get("dx", 6000.0) if elem_type != "COLUMN" else obj.get("dz", 4000.0))

                jacket = FireproofingJacket(
                    element_id=obj.get("id", idx),
                    mark=mark,
                    profile=profile,
                    member_type=elem_type,
                    length_mm=length,
                    depth_mm=max(100.0, d),
                    flange_width_mm=max(50.0, bf),
                    flange_thk_mm=16.0,
                    web_thk_mm=10.0,
                    jacket_type=FireproofingJacketType.CONTOUR,
                    thickness_mm=18.0,
                    fire_rating_min=60
                )
                jacket.add_bolted_splice_blockout(center_x_mm=length / 2.0, splice_length_mm=300.0, clearance_mm=100.0)
                jacket.add_field_weld_cutback(weld_x_mm=length, cutback_mm=50.0)
                self.schedule_manager.add_jacket(jacket)
        else:
            # High-fidelity realistic standard structural beams and columns
            defaults = [
                FireproofingJacket(1, "C101", "W14X90", "COLUMN", 4200.0, 356.0, 370.0, 18.0, 11.2, FireproofingJacketType.CONTOUR, 22.0, 90),
                FireproofingJacket(2, "C102", "W14X132", "COLUMN", 4200.0, 371.0, 373.0, 26.2, 16.4, FireproofingJacketType.CONTOUR, 18.0, 60),
                FireproofingJacket(3, "B501", "W24X68", "BEAM", 9000.0, 603.0, 227.0, 14.9, 10.5, FireproofingJacketType.CONTOUR, 16.0, 60),
                FireproofingJacket(4, "B502", "W16X31", "BEAM", 6000.0, 403.0, 140.0, 11.2, 7.0, FireproofingJacketType.CONTOUR, 24.0, 60),
                FireproofingJacket(5, "TR101", "HSS8X8X1/2", "BRACE", 7500.0, 203.2, 203.2, 12.7, 12.7, FireproofingJacketType.BOXED_SOLID, 25.0, 120),
            ]
            for j in defaults:
                j.add_bolted_splice_blockout(center_x_mm=j.length_mm / 2.0, splice_length_mm=250.0, clearance_mm=100.0)
                j.add_field_weld_cutback(weld_x_mm=j.length_mm, cutback_mm=50.0)
                self.schedule_manager.add_jacket(j)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Header Title Frame
        hdr_frame = QFrame()
        hdr_frame.setStyleSheet("background-color: #1e293b; border-radius: 6px; padding: 6px 12px;")
        hdr_layout = QHBoxLayout(hdr_frame)
        hdr_layout.setContentsMargins(8, 6, 8, 6)

        title_lbl = QLabel("Surface Treatment, Protective Coatings and Fireproofing Studio")
        title_lbl.setStyleSheet("color: #ffffff; font-size: 15px; font-weight: bold;")
        hdr_layout.addWidget(title_lbl)
        hdr_layout.addStretch()

        std_lbl = QLabel("ISO 12944 / SSPC / UL 263 / EN 13381 / Tekla Parity")
        std_lbl.setStyleSheet("color: #94a3b8; font-size: 11px;")
        hdr_layout.addWidget(std_lbl)
        main_layout.addWidget(hdr_frame)

        # Tabs
        self.tabs = QTabWidget()
        self.tab_coating = QWidget()
        self.tab_pfp = QWidget()
        self.tab_geometry = QWidget()

        self._build_coating_tab()
        self._build_pfp_tab()
        self._build_geometry_tab()

        self.tabs.addTab(self.tab_coating, "Protective Coatings and Surface Preparation")
        self.tabs.addTab(self.tab_pfp, "Passive Fire Protection (PFP)")
        self.tabs.addTab(self.tab_geometry, "Jacket Geometry and Block-Outs")
        main_layout.addWidget(self.tabs)

        # Bottom Bar
        btm_layout = QHBoxLayout()
        self.status_lbl = QLabel("Ready.")
        self.status_lbl.setStyleSheet("color: #475569; font-size: 12px;")
        btm_layout.addWidget(self.status_lbl)
        btm_layout.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btm_layout.addWidget(self.btn_close)
        main_layout.addLayout(btm_layout)

    # -------------------------------------------------------------------------
    # TAB 1: Protective Coatings & Surface Prep
    # -------------------------------------------------------------------------
    def _build_coating_tab(self):
        layout = QVBoxLayout(self.tab_coating)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Preset System Bar
        grp_preset = QGroupBox("Specification Standards and Preset Coating Systems")
        p_layout = QHBoxLayout(grp_preset)

        p_layout.addWidget(QLabel("Preset System:"))
        self.cmb_preset = QComboBox()
        self.cmb_preset.addItems([
            "ISO 12944-C1 Alkyd (Interior)",
            "ISO 12944-C2 Epoxy/PU (Low Corrosivity)",
            "ISO 12944-C3 Zinc/MIO/PU (Urban / Industrial)",
            "ISO 12944-C4 Heavy Industrial (High Salinity)",
            "ISO 12944-C5 Offshore Marine (Severe Marine)",
            "ISO 12944-CX Extreme Marine Splash (Offshore)",
            "ISO 1461 Hot-Dip Galvanizing (85 um Zinc)"
        ])
        self.cmb_preset.setCurrentIndex(2)  # C3 by default
        self.cmb_preset.currentIndexChanged.connect(self._on_preset_changed)
        p_layout.addWidget(self.cmb_preset)

        p_layout.addWidget(QLabel("Surface Prep (ISO 8501-1):"))
        self.cmb_prep = QComboBox()
        for p in SurfacePrepGrade:
            self.cmb_prep.addItem(p.value)
        self.cmb_prep.setCurrentText(SurfacePrepGrade.SA_2_5.value)
        self.cmb_prep.currentIndexChanged.connect(self._on_prep_changed)
        p_layout.addWidget(self.cmb_prep)

        self.lbl_sspc = QLabel("SSPC Equivalent: SSPC-SP 10 Near-White Metal")
        self.lbl_sspc.setStyleSheet("color: #2563eb; font-weight: bold; font-size: 11px;")
        p_layout.addWidget(self.lbl_sspc)
        p_layout.addStretch()
        layout.addWidget(grp_preset)

        # Area and Consumption Takeoff Bar
        grp_area = QGroupBox("Surface Area Deductions and Paint Takeoff Parameters")
        a_layout = QHBoxLayout(grp_area)

        a_layout.addWidget(QLabel("Gross Area (m2):"))
        self.spn_gross = QDoubleSpinBox()
        self.spn_gross.setRange(0.1, 10000.0)
        self.spn_gross.setValue(125.0)
        self.spn_gross.valueChanged.connect(self._recalculate_coating_takeoff)
        a_layout.addWidget(self.spn_gross)

        a_layout.addWidget(QLabel("Faying Joint Deduction (m2):"))
        self.spn_deduct = QDoubleSpinBox()
        self.spn_deduct.setRange(0.0, 500.0)
        self.spn_deduct.setValue(14.5)
        self.spn_deduct.valueChanged.connect(self._recalculate_coating_takeoff)
        a_layout.addWidget(self.spn_deduct)

        self.lbl_net_area = QLabel("Net Coated Area: 110.5 m2")
        self.lbl_net_area.setStyleSheet("font-weight: bold; color: #0f172a;")
        a_layout.addWidget(self.lbl_net_area)

        self.lbl_total_paint = QLabel("Total Paint: 42.8 L ($980.00)")
        self.lbl_total_paint.setStyleSheet("font-weight: bold; color: #16a34a;")
        a_layout.addWidget(self.lbl_total_paint)
        a_layout.addStretch()
        layout.addWidget(grp_area)

        # Paint Coats Table
        self.table_coats = QTableWidget()
        self.table_coats.setColumnCount(8)
        self.table_coats.setHorizontalHeaderLabels([
            "Coat #", "Type", "Product Name", "Generic Resin",
            "DFT (um)", "Solids %", "Coverage (m2/L)", "Color"
        ])
        self.table_coats.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table_coats.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table_coats.setAlternatingRowColors(True)
        layout.addWidget(self.table_coats)

    def _on_preset_changed(self):
        idx = self.cmb_preset.currentIndex()
        cat_map = [
            CorrosivityCategory.C1,
            CorrosivityCategory.C2,
            CorrosivityCategory.C3,
            CorrosivityCategory.C4,
            CorrosivityCategory.C5,
            CorrosivityCategory.CX,
            CorrosivityCategory.C4  # Galvanizing
        ]
        cat = cat_map[min(idx, len(cat_map) - 1)]
        spec = CoatingEngine.PRESET_SYSTEMS[cat]

        self.cmb_prep.setCurrentText(spec.prep_grade.value)
        self._on_prep_changed()
        self._populate_coats_table(spec.coats)
        self._recalculate_coating_takeoff()

    def _on_prep_changed(self):
        val = self.cmb_prep.currentText()
        try:
            grade = SurfacePrepGrade(val)
            sspc = CoatingEngine.get_sspc_equivalent(grade)
            self.lbl_sspc.setText(f"SSPC Equivalent: {sspc}")
        except Exception:
            pass

    def _populate_coats_table(self, coats: List[PaintCoat]):
        self.table_coats.setRowCount(len(coats))
        for row, c in enumerate(coats):
            self.table_coats.setItem(row, 0, QTableWidgetItem(f"Coat {row + 1}"))
            self.table_coats.setItem(row, 1, QTableWidgetItem(c.coat_type))
            self.table_coats.setItem(row, 2, QTableWidgetItem(c.product_name))
            self.table_coats.setItem(row, 3, QTableWidgetItem(c.generic_type))
            self.table_coats.setItem(row, 4, QTableWidgetItem(f"{c.dft_um:.0f}"))
            self.table_coats.setItem(row, 5, QTableWidgetItem(f"{c.volume_solids_pct:.0f}%"))
            self.table_coats.setItem(row, 6, QTableWidgetItem(f"{c.practical_coverage_m2_l:.2f}"))
            self.table_coats.setItem(row, 7, QTableWidgetItem(c.color_ral))

    def _recalculate_coating_takeoff(self):
        gross = self.spn_gross.value()
        deduct = self.spn_deduct.value()
        net = max(0.1, gross - deduct)
        self.lbl_net_area.setText(f"Net Coated Area: {net:.1f} m2")

        # Sum coats
        idx = self.cmb_preset.currentIndex()
        cat_map = [
            CorrosivityCategory.C1, CorrosivityCategory.C2, CorrosivityCategory.C3,
            CorrosivityCategory.C4, CorrosivityCategory.C5, CorrosivityCategory.CX, CorrosivityCategory.C4
        ]
        cat = cat_map[min(idx, len(cat_map) - 1)]
        res = CoatingEngine.calculate_assembly_coating("BATCH", gross, deduct, cat)
        self.lbl_total_paint.setText(f"Total Paint: {res.total_paint_liters:.1f} L (${res.estimated_paint_cost:,.2f})")

    # -------------------------------------------------------------------------
    # TAB 2: Passive Fire Protection (PFP)
    # -------------------------------------------------------------------------
    def _build_pfp_tab(self):
        layout = QVBoxLayout(self.tab_pfp)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Controls Grid
        grp_ctrl = QGroupBox("PFP System & Section Factor (Ap/V) Parameters")
        c_layout = QHBoxLayout(grp_ctrl)

        # PFP Type
        c_layout.addWidget(QLabel("PFP Type:"))
        self.cmb_pfp_type = QComboBox()
        self.cmb_pfp_type.addItem("Intumescent Thin-Film", PfpType.INTUMESCENT_THIN_FILM)
        self.cmb_pfp_type.addItem("Cementitious Spray", PfpType.CEMENTITIOUS_SPRAY)
        self.cmb_pfp_type.addItem("Rigid Board Encasement", PfpType.RIGID_BOARD_ENCASEMENT)
        self.cmb_pfp_type.currentIndexChanged.connect(self._recalculate_pfp)
        c_layout.addWidget(self.cmb_pfp_type)

        # Fire Rating
        c_layout.addWidget(QLabel("Rating:"))
        self.cmb_fire_rating = QComboBox()
        self.cmb_fire_rating.addItems(["30 min", "60 min", "90 min", "120 min", "180 min"])
        self.cmb_fire_rating.setCurrentIndex(1)  # 60 min default
        self.cmb_fire_rating.currentIndexChanged.connect(self._recalculate_pfp)
        c_layout.addWidget(self.cmb_fire_rating)

        # Exposure
        c_layout.addWidget(QLabel("Exposure:"))
        self.cmb_exposure = QComboBox()
        self.cmb_exposure.addItem("4-Sided (Columns / Free Beams)", ExposureType.FOUR_SIDED)
        self.cmb_exposure.addItem("3-Sided (Beams with Slab)", ExposureType.THREE_SIDED)
        self.cmb_exposure.currentIndexChanged.connect(self._recalculate_pfp)
        c_layout.addWidget(self.cmb_exposure)

        # Critical Temperature
        c_layout.addWidget(QLabel("T_crit (C):"))
        self.spn_tcrit = QDoubleSpinBox()
        self.spn_tcrit.setRange(400.0, 750.0)
        self.spn_tcrit.setValue(550.0)
        self.spn_tcrit.valueChanged.connect(self._recalculate_pfp)
        c_layout.addWidget(self.spn_tcrit)

        c_layout.addStretch()
        layout.addWidget(grp_ctrl)

        # Section Dimension Inputs
        grp_sec = QGroupBox("Member Dimensions (I-Section / Wide Flange)")
        s_layout = QHBoxLayout(grp_sec)

        s_layout.addWidget(QLabel("Depth (d):"))
        self.spn_d = QDoubleSpinBox()
        self.spn_d.setRange(80.0, 1500.0)
        self.spn_d.setValue(356.0)
        self.spn_d.valueChanged.connect(self._recalculate_pfp)
        s_layout.addWidget(self.spn_d)

        s_layout.addWidget(QLabel("Flange Width (bf):"))
        self.spn_bf = QDoubleSpinBox()
        self.spn_bf.setRange(40.0, 800.0)
        self.spn_bf.setValue(370.0)
        self.spn_bf.valueChanged.connect(self._recalculate_pfp)
        s_layout.addWidget(self.spn_bf)

        s_layout.addWidget(QLabel("Flange Thk (tf):"))
        self.spn_tf = QDoubleSpinBox()
        self.spn_tf.setRange(4.0, 120.0)
        self.spn_tf.setValue(18.0)
        self.spn_tf.valueChanged.connect(self._recalculate_pfp)
        s_layout.addWidget(self.spn_tf)

        s_layout.addWidget(QLabel("Web Thk (tw):"))
        self.spn_tw = QDoubleSpinBox()
        self.spn_tw.setRange(3.0, 80.0)
        self.spn_tw.setValue(11.2)
        self.spn_tw.valueChanged.connect(self._recalculate_pfp)
        s_layout.addWidget(self.spn_tw)

        s_layout.addStretch()
        layout.addWidget(grp_sec)

        # KPI Summary Cards for PFP Results
        kpi_layout = QHBoxLayout()
        self.card_sec_factor = self._create_kpi_card("Section Factor (Ap/V)", "0.0 m^-1", "W/D: 0.0")
        self.card_thickness = self._create_kpi_card("Required Thickness", "0.0 mm", "0 um DFT")
        self.card_dead_load = self._create_kpi_card("Added Dead Load", "0.0 kg/m", "0.00 tonnes total")
        self.card_code = self._create_kpi_card("Design Standard", "EN 13381-8", "BS 476 / UL 263")

        kpi_layout.addWidget(self.card_sec_factor)
        kpi_layout.addWidget(self.card_thickness)
        kpi_layout.addWidget(self.card_dead_load)
        kpi_layout.addWidget(self.card_code)
        layout.addLayout(kpi_layout)

        # Work Order Summary Box
        self.txt_pfp_summary = QLabel()
        self.txt_pfp_summary.setStyleSheet("background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px; font-family: Consolas; font-size: 11px;")
        layout.addWidget(self.txt_pfp_summary)

    def _recalculate_pfp(self):
        d = self.spn_d.value()
        bf = self.spn_bf.value()
        tf = self.spn_tf.value()
        tw = self.spn_tw.value()
        exposure = self.cmb_exposure.currentData()
        pfp_type = self.cmb_pfp_type.currentData()
        rating_mins = [30, 60, 90, 120, 180][self.cmb_fire_rating.currentIndex()]
        t_crit = self.spn_tcrit.value()

        # Compute Ap/V
        sec_res = SectionFactorCalculator.compute_i_section(d, bf, tf, tw, exposure)
        pfp_res = CoatingEngine.calculate_pfp(
            section_factor_m_inv=sec_res.section_factor_m_inv,
            fire_rating_min=rating_mins,
            pfp_type=pfp_type,
            exposure=exposure,
            critical_temp_c=t_crit,
            member_length_m=6.0,
            exposed_perimeter_m=sec_res.perimeter_m
        )

        # Update KPI Cards
        self.card_sec_factor.lbl_main.setText(f"{sec_res.section_factor_m_inv:.1f} m^-1")
        self.card_sec_factor.lbl_sub.setText(f"W/D: {sec_res.w_over_d_imperial:.2f} | P: {sec_res.perimeter_m:.2f}m")

        self.card_thickness.lbl_main.setText(f"{pfp_res.required_thickness_mm:.2f} mm")
        self.card_thickness.lbl_sub.setText(f"{pfp_res.required_dft_um:.0f} um DFT")

        self.card_dead_load.lbl_main.setText(f"{pfp_res.added_dead_load_kg_m:.2f} kg/m")
        self.card_dead_load.lbl_sub.setText(f"Volume: {pfp_res.total_material_volume_m3:.3f} m3")

        self.txt_pfp_summary.setText(pfp_res.work_order_summary)

        # Sync with preview canvas in Tab 3
        if hasattr(self, 'preview_canvas'):
            j_type = FireproofingJacketType.CONTOUR if pfp_type == PfpType.INTUMESCENT_THIN_FILM else FireproofingJacketType.BOXED_SOLID
            self.preview_canvas.update_params(
                depth=d, flange_width=bf, flange_thk=tf, web_thk=tw,
                jacket_type=j_type, thickness=pfp_res.required_thickness_mm,
                fire_rating=rating_mins, section_factor=sec_res.section_factor_m_inv
            )

    # -------------------------------------------------------------------------
    # TAB 3: Jacket Geometry, Block-Outs & 2D Preview
    # -------------------------------------------------------------------------
    def _build_geometry_tab(self):
        layout = QVBoxLayout(self.tab_geometry)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Splitter between Canvas and Schedule Table
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left Column: Canvas and Block-out controls
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(6)

        self.preview_canvas = PfpCrossSectionPreviewWidget()
        left_layout.addWidget(self.preview_canvas)

        # Block-out Parameters
        grp_block = QGroupBox("Connection Block-Out & Clearance Rules")
        b_layout = QVBoxLayout(grp_block)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Bolted Splice Clearance (mm):"))
        self.spn_splice_clear = QDoubleSpinBox()
        self.spn_splice_clear.setRange(20.0, 300.0)
        self.spn_splice_clear.setValue(100.0)
        r1.addWidget(self.spn_splice_clear)
        b_layout.addLayout(r1)

        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Field Weld Cutback (mm):"))
        self.spn_weld_cut = QDoubleSpinBox()
        self.spn_weld_cut.setRange(20.0, 200.0)
        self.spn_weld_cut.setValue(50.0)
        r2.addWidget(self.spn_weld_cut)
        b_layout.addLayout(r2)

        self.chk_faying = QCheckBox("Mask Slip-Critical Faying Surfaces (RCSC Class A/B)")
        self.chk_faying.setChecked(True)
        b_layout.addWidget(self.chk_faying)

        left_layout.addWidget(grp_block)
        splitter.addWidget(left_widget)

        # Right Column: Fireproofing Schedule Table & Exports
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)

        self.table_schedule = QTableWidget()
        self.table_schedule.setColumnCount(8)
        self.table_schedule.setHorizontalHeaderLabels([
            "Mark", "Profile", "Type", "Rating", "Thk (mm)",
            "Net Len (m)", "PFP Vol (m3)", "Dead Wt (kg)"
        ])
        self.table_schedule.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table_schedule.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table_schedule.setAlternatingRowColors(True)
        right_layout.addWidget(self.table_schedule)

        # Action Buttons
        btn_bar = QHBoxLayout()
        self.btn_export_csv = QPushButton("Export Schedule CSV...")
        self.btn_export_csv.clicked.connect(self._on_export_csv)
        self.btn_export_json = QPushButton("Export Schedule JSON...")
        self.btn_export_json.clicked.connect(self._on_export_json)

        btn_bar.addWidget(self.btn_export_csv)
        btn_bar.addWidget(self.btn_export_json)
        btn_bar.addStretch()
        right_layout.addLayout(btn_bar)

        splitter.addWidget(right_widget)
        layout.addWidget(splitter)

        self._refresh_schedule_table()

    def _refresh_schedule_table(self):
        jackets = self.schedule_manager.get_all_jackets()
        self.table_schedule.setRowCount(len(jackets))
        for row, j in enumerate(jackets):
            self.table_schedule.setItem(row, 0, QTableWidgetItem(j.mark))
            self.table_schedule.setItem(row, 1, QTableWidgetItem(j.profile))
            self.table_schedule.setItem(row, 2, QTableWidgetItem(j.jacket_type.value))
            self.table_schedule.setItem(row, 3, QTableWidgetItem(f"{j.fire_rating_min} min"))
            self.table_schedule.setItem(row, 4, QTableWidgetItem(f"{j.thickness_mm:.1f}"))
            self.table_schedule.setItem(row, 5, QTableWidgetItem(f"{j.net_fireproofed_length_mm / 1000.0:.2f}"))
            self.table_schedule.setItem(row, 6, QTableWidgetItem(f"{j.net_jacket_volume_m3:.3f}"))
            self.table_schedule.setItem(row, 7, QTableWidgetItem(f"{j.added_dead_weight_kg:.1f}"))

    def _create_kpi_card(self, title: str, main_val: str, sub_val: str) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet("background-color: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px;")
        vbox = QVBoxLayout(frame)
        vbox.setContentsMargins(6, 4, 6, 4)
        vbox.setSpacing(2)

        lbl_t = QLabel(title.upper())
        lbl_t.setStyleSheet("font-size: 10px; color: #64748b; font-weight: bold;")
        lbl_m = QLabel(main_val)
        lbl_m.setStyleSheet("font-size: 18px; color: #0f172a; font-weight: bold;")
        lbl_s = QLabel(sub_val)
        lbl_s.setStyleSheet("font-size: 11px; color: #475569;")

        frame.lbl_title = lbl_t
        frame.lbl_main = lbl_m
        frame.lbl_sub = lbl_s

        vbox.addWidget(lbl_t)
        vbox.addWidget(lbl_m)
        vbox.addWidget(lbl_s)
        return frame

    def _on_export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Fireproofing Schedule", "fireproofing_schedule.csv", "CSV Files (*.csv)")
        if path:
            self.schedule_manager.export_schedule_csv(path)
            self.status_lbl.setText(f"Exported CSV to {os.path.basename(path)}")

    def _on_export_json(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Fireproofing JSON", "fireproofing_schedule.json", "JSON Files (*.json)")
        if path:
            self.schedule_manager.export_schedule_json(path)
            self.status_lbl.setText(f"Exported JSON to {os.path.basename(path)}")
