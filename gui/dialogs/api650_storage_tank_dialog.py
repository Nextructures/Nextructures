"""
gui/dialogs/api650_storage_tank_dialog.py

Interactive Tekla-Themed Dialog for API 650 Welded Ground Storage Tanks & Floating Roofs
(Tekla Structures Macro S86 / API 650 12th & 13th Ed. / BS 2654 / EN 14015 Parity).
Features live 2D CAD cross-section canvas, 1-Foot Method course plate thickness schedule,
top & intermediate wind girders, annular pontoon buoyancy reserve, and tracking rolling ladder.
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

from core.api650_storage_tank_engine import (
    Api650StorageTankParameters, Api650StorageTankDesignReport, Api650StorageTankEngine,
    FloatingRoofType
)


class Api650StorageTankPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering API 650 tank shell courses, wind girders, and floating roof."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = Api650StorageTankParameters()
        self.report: Optional[Api650StorageTankDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: Api650StorageTankParameters, report: Api650StorageTankDesignReport):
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
        ground_y = h - 45.0

        # Ground line
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(20, int(ground_y), w - 20, int(ground_y))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(25, int(ground_y) + 15, "FOUNDATION BERM \u00b10.000m")

        # Dimensions & Scaling
        D_mm = self.params.tank_diameter_mm
        H_mm = self.params.tank_height_mm
        total_h_mm = H_mm + 3000.0

        scale = (h - 90.0) / max(1000.0, total_h_mm)
        scale = min(scale, (w - 80.0) / max(1000.0, D_mm * 1.15))

        r_px = (D_mm / 2.0) * scale
        h_px = H_mm * scale
        y_shell_top = ground_y - h_px

        # 1. Annular Bottom Rim Plate
        painter.setPen(QPen(QColor("#1e293b"), 1))
        painter.setBrush(QBrush(QColor("#334155")))
        bp_w = (r_px + 8.0) * 2.0
        painter.drawRect(QRectF(cx - bp_w / 2.0, ground_y - 3, bp_w, 3))

        # 2. Multi-Course Welded Shell Cylinders
        N_courses = max(1, self.params.num_shell_courses)
        course_h_px = h_px / N_courses

        for i in range(N_courses):
            # Course 0 is bottom
            y_c_bot = ground_y - i * course_h_px
            y_c_top = ground_y - (i + 1) * course_h_px

            # Plate thickness shading: bottom courses are thicker/darker
            color_shade = QColor(14, 165, 233, 40 + i * 8)
            painter.setPen(QPen(QColor("#0ea5e9"), 1.2))
            painter.setBrush(QBrush(color_shade))

            # Left wall plate
            painter.drawRect(QRectF(cx - r_px, y_c_top, 6, course_h_px))
            # Right wall plate
            painter.drawRect(QRectF(cx + r_px - 6, y_c_top, 6, course_h_px))

            # Horizontal circumferential weld seam
            painter.setPen(QPen(QColor(255, 255, 255, 30), 1, Qt.PenStyle.DashLine))
            painter.drawLine(int(cx - r_px), int(y_c_top), int(cx + r_px), int(y_c_top))

        # 3. Top Wind Girder (Stiffening ring at top curb angle)
        painter.setPen(QPen(QColor("#f59e0b"), 1.5))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRect(QRectF(cx - r_px - 8, y_shell_top - 3, 10, 5))
        painter.drawRect(QRectF(cx + r_px - 2, y_shell_top - 3, 10, 5))

        # Intermediate Wind Girder at ~55% height
        y_int_wg = ground_y - h_px * 0.55
        painter.drawRect(QRectF(cx - r_px - 6, y_int_wg - 2, 8, 4))
        painter.drawRect(QRectF(cx + r_px - 2, y_int_wg - 2, 8, 4))

        # 4. Floating Roof (Rendered at ~65% liquid height)
        H_liq_mm = self.params.design_liquid_level_mm
        z_roof_px = (H_liq_mm * 0.65) * scale
        y_roof = ground_y - z_roof_px

        # Liquid level fill shading below floating roof
        painter.fillRect(QRectF(cx - r_px + 6, y_roof, (r_px - 6) * 2.0, ground_y - y_roof), QColor(245, 158, 11, 40))

        # Annular Pontoon Ring
        w_pont_px = max(10.0, (self.params.pontoon_outer_rim_width_mm * scale))
        h_pont_px = max(6.0, (self.params.pontoon_rim_height_mm * scale))
        r_inner_deck_px = r_px - 8.0 - w_pont_px

        painter.setPen(QPen(QColor("#10b981"), 1.5))
        painter.setBrush(QBrush(QColor(16, 185, 129, 140)))
        # Left pontoon box
        painter.drawRect(QRectF(cx - r_px + 8.0, y_roof - h_pont_px, w_pont_px, h_pont_px))
        # Right pontoon box
        painter.drawRect(QRectF(cx + r_inner_deck_px, y_roof - h_pont_px, w_pont_px, h_pont_px))

        # Center Membrane Deck Plate
        painter.setPen(QPen(QColor("#059669"), 2))
        painter.drawLine(int(cx - r_inner_deck_px), int(y_roof), int(cx + r_inner_deck_px), int(y_roof))

        # 5. Tracking Rolling Ladder (from top platform to roof deck)
        p_ladder_top = QPointF(cx + r_px - 15, y_shell_top)
        p_ladder_bot = QPointF(cx + r_inner_deck_px * 0.4, y_roof)
        painter.setPen(QPen(QColor("#facc15"), 2))
        painter.drawLine(p_ladder_top, p_ladder_bot)
        # Small roller wheels at ladder bottom
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.drawEllipse(p_ladder_bot, 3.5, 3.5)

        # Top Platform & Spiral Stair Top Landing
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.setBrush(QBrush(QColor("#475569")))
        painter.drawRect(QRectF(cx + r_px - 5, y_shell_top - 12, 25, 12))

        # 6. Annotations & Dimension Markers
        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(cx - 50), int(ground_y + 15), f"Tank \u00d8 {D_mm/1000:.1f}m")
        painter.drawText(int(cx + r_px + 10), int((y_shell_top + ground_y) / 2), f"H={H_mm/1000:.1f}m ({N_courses} courses)")

        # 7. Status Watermark Badges
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, "API 650 STORAGE TANK S86 | FLOATING ROOF PONTOONS")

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
            painter.drawText(15, 40, f"Cap: {self.report.nominal_capacity_m3:.0f} m\u00b3 ({self.report.operating_liquid_mass_tonnes:.0f} t) | Shell Mass: {self.report.total_shell_steel_weight_tonnes:.0f} t")
            painter.drawText(15, 54, f"1-Foot Method: Bot Course {self.report.bottom_course_thickness_mm:.0f} mm | Top Course {self.report.top_course_thickness_mm:.0f} mm")
            painter.drawText(15, 68, f"Pontoon Buoyancy Reserve: FS={self.report.punctured_case_buoyancy_reserve_factor:.2f} (min 2.0) [{self.report.buoyancy_reserve_status}] | Ladder Angle: {self.report.max_operating_ladder_angle_deg:.1f}\u00b0")


class Api650StorageTankDialog(QDialog):
    """
    Tekla Structures 2022 Dark Theme CAD Dialog for API 650 Ground Storage Tanks & Floating Roofs (Macro S86).
    """
    tank_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[Api650StorageTankParameters] = None):
        super().__init__(parent)
        self.params = params or Api650StorageTankParameters()
        self.report: Optional[Api650StorageTankDesignReport] = None

        self.setWindowTitle("API 650 Welded Storage Tank & Floating Roof (S86)")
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

        # TAB 1: Tank Shell & Courses
        tab_shell = QWidget()
        l_shell = QVBoxLayout(tab_shell)

        gb_shell = QGroupBox("Cylindrical Welded Shell (API 650 1-Foot Method)")
        grid_shell = QGridLayout(gb_shell)

        grid_shell.addWidget(QLabel("Tank Inside Diameter (mm):"), 0, 0)
        self.spn_diam = QDoubleSpinBox()
        self.spn_diam.setRange(10000.0, 100000.0)
        self.spn_diam.setSingleStep(1000.0)
        self.spn_diam.setValue(self.params.tank_diameter_mm)
        self.spn_diam.valueChanged.connect(self._on_param_changed)
        grid_shell.addWidget(self.spn_diam, 0, 1)

        grid_shell.addWidget(QLabel("Total Shell Height (mm):"), 1, 0)
        self.spn_height = QDoubleSpinBox()
        self.spn_height.setRange(5000.0, 30000.0)
        self.spn_height.setSingleStep(1000.0)
        self.spn_height.setValue(self.params.tank_height_mm)
        self.spn_height.valueChanged.connect(self._on_param_changed)
        grid_shell.addWidget(self.spn_height, 1, 1)

        grid_shell.addWidget(QLabel("Number of Courses:"), 2, 0)
        self.spn_courses = QSpinBox()
        self.spn_courses.setRange(2, 16)
        self.spn_courses.setValue(self.params.num_shell_courses)
        self.spn_courses.valueChanged.connect(self._on_param_changed)
        grid_shell.addWidget(self.spn_courses, 2, 1)

        grid_shell.addWidget(QLabel("Max Liquid Level (mm):"), 3, 0)
        self.spn_liq = QDoubleSpinBox()
        self.spn_liq.setRange(4000.0, 29000.0)
        self.spn_liq.setValue(self.params.design_liquid_level_mm)
        self.spn_liq.valueChanged.connect(self._on_param_changed)
        grid_shell.addWidget(self.spn_liq, 3, 1)

        grid_shell.addWidget(QLabel("Liquid Specific Gravity:"), 4, 0)
        self.spn_sg = QDoubleSpinBox()
        self.spn_sg.setRange(0.60, 1.20)
        self.spn_sg.setSingleStep(0.05)
        self.spn_sg.setValue(self.params.liquid_specific_gravity)
        self.spn_sg.valueChanged.connect(self._on_param_changed)
        grid_shell.addWidget(self.spn_sg, 4, 1)

        grid_shell.addWidget(QLabel("Corrosion Allowance (mm):"), 5, 0)
        self.spn_ca = QDoubleSpinBox()
        self.spn_ca.setRange(0.0, 10.0)
        self.spn_ca.setValue(self.params.corrosion_allowance_mm)
        self.spn_ca.valueChanged.connect(self._on_param_changed)
        grid_shell.addWidget(self.spn_ca, 5, 1)

        grid_shell.addWidget(QLabel("Material Plate Grade:"), 6, 0)
        self.cmb_mat = QComboBox()
        self.cmb_mat.addItems(["ASTM A36 / S275", "ASTM A516 Gr 70", "ASTM A283 Gr C", "S355J2+N"])
        self.cmb_mat.setCurrentText(self.params.material_grade)
        self.cmb_mat.currentTextChanged.connect(self._on_param_changed)
        grid_shell.addWidget(self.cmb_mat, 6, 1)

        l_shell.addWidget(gb_shell)
        l_shell.addStretch()
        self.tabs.addTab(tab_shell, "Shell & Courses")

        # TAB 2: Floating Roof & Pontoons
        tab_roof = QWidget()
        l_roof = QVBoxLayout(tab_roof)

        gb_roof = QGroupBox("Floating Roof & Buoyancy (API 650 App C)")
        grid_roof = QGridLayout(gb_roof)

        grid_roof.addWidget(QLabel("Floating Roof Type:"), 0, 0)
        self.cmb_roof_type = QComboBox()
        self.cmb_roof_type.addItems(["SINGLE_DECK_PONTOON", "DOUBLE_DECK", "INTERNAL_PAN"])
        self.cmb_roof_type.setCurrentText(self.params.roof_type.value)
        self.cmb_roof_type.currentTextChanged.connect(self._on_param_changed)
        grid_roof.addWidget(self.cmb_roof_type, 0, 1)

        grid_roof.addWidget(QLabel("Pontoon Rim Width (mm):"), 1, 0)
        self.spn_pont_w = QDoubleSpinBox()
        self.spn_pont_w.setRange(1500.0, 5000.0)
        self.spn_pont_w.setSingleStep(100.0)
        self.spn_pont_w.setValue(self.params.pontoon_outer_rim_width_mm)
        self.spn_pont_w.valueChanged.connect(self._on_param_changed)
        grid_roof.addWidget(self.spn_pont_w, 1, 1)

        grid_roof.addWidget(QLabel("Pontoon Rim Depth (mm):"), 2, 0)
        self.spn_pont_h = QDoubleSpinBox()
        self.spn_pont_h.setRange(500.0, 2000.0)
        self.spn_pont_h.setSingleStep(50.0)
        self.spn_pont_h.setValue(self.params.pontoon_rim_height_mm)
        self.spn_pont_h.valueChanged.connect(self._on_param_changed)
        grid_roof.addWidget(self.spn_pont_h, 2, 1)

        grid_roof.addWidget(QLabel("Pontoon Compartments:"), 3, 0)
        self.spn_comp = QSpinBox()
        self.spn_comp.setRange(6, 40)
        self.spn_comp.setValue(self.params.num_pontoon_compartments)
        self.spn_comp.valueChanged.connect(self._on_param_changed)
        grid_roof.addWidget(self.spn_comp, 3, 1)

        grid_roof.addWidget(QLabel("Center Deck Plate (mm):"), 4, 0)
        self.spn_deck_t = QDoubleSpinBox()
        self.spn_deck_t.setRange(4.0, 12.0)
        self.spn_deck_t.setValue(self.params.center_deck_plate_thickness_mm)
        self.spn_deck_t.valueChanged.connect(self._on_param_changed)
        grid_roof.addWidget(self.spn_deck_t, 4, 1)

        grid_roof.addWidget(QLabel("Wind Velocity (m/s):"), 5, 0)
        self.spn_wind = QDoubleSpinBox()
        self.spn_wind.setRange(25.0, 70.0)
        self.spn_wind.setValue(self.params.wind_speed_ms)
        self.spn_wind.valueChanged.connect(self._on_param_changed)
        grid_roof.addWidget(self.spn_wind, 5, 1)

        l_roof.addWidget(gb_roof)
        l_roof.addStretch()
        self.tabs.addTab(tab_roof, "Floating Roof")

        # TAB 3: Course Schedule & Design Audit
        tab_sched = QWidget()
        l_sched = QVBoxLayout(tab_sched)
        self.lbl_audit_text = QLabel("Calculating...")
        self.lbl_audit_text.setStyleSheet("font-family: 'Consolas'; font-size: 11px; color: #cbd5e1; background: #0f172a; padding: 10px; border-radius: 4px;")
        self.lbl_audit_text.setWordWrap(True)
        l_sched.addWidget(self.lbl_audit_text)
        l_sched.addStretch()
        self.tabs.addTab(tab_sched, "Course Schedule")

        content_layout.addWidget(self.tabs, stretch=4)

        # Right Preview Canvas
        self.preview_widget = Api650StorageTankPreviewWidget()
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
        self.params.tank_diameter_mm = self.spn_diam.value()
        self.params.tank_height_mm = self.spn_height.value()
        self.params.num_shell_courses = self.spn_courses.value()
        self.params.design_liquid_level_mm = self.spn_liq.value()
        self.params.liquid_specific_gravity = self.spn_sg.value()
        self.params.corrosion_allowance_mm = self.spn_ca.value()
        self.params.material_grade = self.cmb_mat.currentText()

        self.params.roof_type = FloatingRoofType(self.cmb_roof_type.currentText())
        self.params.pontoon_outer_rim_width_mm = self.spn_pont_w.value()
        self.params.pontoon_rim_height_mm = self.spn_pont_h.value()
        self.params.num_pontoon_compartments = self.spn_comp.value()
        self.params.center_deck_plate_thickness_mm = self.spn_deck_t.value()
        self.params.wind_speed_ms = self.spn_wind.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = Api650StorageTankEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        r = self.report
        p = self.params
        sched_lines = "\n".join([
            f"  Course {c.course_number}: El {c.elevation_bottom_m:.1f}m-{c.elevation_top_m:.1f}m | "
            f"td={c.required_thickness_design_mm:.1f}mm, tt={c.required_thickness_test_mm:.1f}mm -> Nom {c.nominal_thickness_mm:.0f}mm ({c.course_weight_tonnes:.1f}t)"
            for c in r.course_schedule
        ])

        audit_text = (
            f"=== API 650 1-FOOT METHOD & FLOATING ROOF AUDIT ===\n\n"
            f"* Tank Dimensions: \u00d8 {p.tank_diameter_mm/1000:.1f} m x H {p.tank_height_mm/1000:.1f} m | Vol: {r.nominal_capacity_m3:.0f} m\u00b3\n"
            f"* Total Shell Steel: {r.total_shell_steel_weight_tonnes:.0f} t | Floating Roof: {r.floating_roof_weight_tonnes:.0f} t\n\n"
            f"SHELL COURSES SCHEDULE (API 650 Section 5.6.3):\n"
            f"{sched_lines}\n\n"
            f"WIND STABILITY & GIRDERS (Section 5.9):\n"
            f"* Max Unstiffened Height: {r.max_unstiffened_shell_height_m:.2f} m\n"
            f"* Top Wind Girder Required Z: {r.top_wind_girder_required_z_cm3:.0f} cm\u00b3\n"
            f"* Required Intermediate Wind Girders: {r.num_intermediate_wind_girders_required}\n\n"
            f"FLOATING ROOF PONTOON BUOYANCY (Appendix C.3.4):\n"
            f"* Operating Submergence: {r.operating_pontoon_submergence_mm:.0f} mm\n"
            f"* Punctured Reserve Factor: FS = {r.punctured_case_buoyancy_reserve_factor:.2f} (Code min 2.00) [{r.buoyancy_reserve_status}]\n"
            f"* Rolling Ladder Max Angle: {r.max_operating_ladder_angle_deg:.1f}\u00b0\n\n"
            f"OVERALL STATUS: {r.adequacy}"
        )
        self.lbl_audit_text.setText(audit_text)

    def _on_param_changed(self):
        self._recalculate()

    def _on_apply(self):
        self._recalculate()
        self.tank_applied.emit({
            "diameter": self.params.tank_diameter_mm,
            "height": self.params.tank_height_mm,
            "courses": self.params.num_shell_courses,
            "roof_type": self.params.roof_type.value,
            "bottom_thickness": self.report.bottom_course_thickness_mm if self.report else 0.0,
            "adequacy": self.report.adequacy if self.report else "UNKNOWN"
        })

    def _on_ok(self):
        self._on_apply()
        self.accept()
