"""
gui/dialogs/offshore_jacket_skirt_sleeve_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Offshore Wind Jacket Foundation Leg Skirt Sleeve Pile Cluster & High-Strength Grout Seal
(Tekla Macro S61).
Shortcut: Ctrl+Shift+3.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.offshore_jacket_skirt_sleeve_engine import (
    OffshoreJacketSkirtSleeveParameters, OffshoreJacketSkirtSleeveReport,
    OffshoreJacketSkirtSleeveEngine, SkirtSleeveConfiguration
)


class OffshoreJacketSkirtSleevePreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Jacket Skirt Sleeve S61."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = OffshoreJacketSkirtSleeveParameters()
        self.engine = OffshoreJacketSkirtSleeveEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: OffshoreJacketSkirtSleeveParameters, report: OffshoreJacketSkirtSleeveReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Underwater Seabed Mudline Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        seabed_y = int(h * 0.82)
        painter.fillRect(0, seabed_y, w, h - seabed_y, QColor("#1e293b"))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, seabed_y, w, seabed_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, seabed_y + 16, "Seabed Mudline Level (+0.00m) / Driven Foundation Pile Penetration")

        # Geometry Center and Scaling
        scale = min(w / 6500.0, h / 14000.0)

        # 1. Main Jacket Corner Leg (Left)
        leg_x = w * 0.28
        leg_w_px = max(35.0, min(65.0, self.params.jacket_leg_od_mm * scale))
        leg_h_px = max(120.0, min(180.0, self.params.jacket_leg_height_mm * scale))
        leg_top_y = seabed_y - leg_h_px

        painter.setPen(QPen(QColor("#ca8a04"), 2))
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.drawRect(QRectF(leg_x - leg_w_px * 0.5, leg_top_y, leg_w_px, leg_h_px))

        # Bottom Closure Diaphragm
        painter.setPen(QPen(QColor("#334155"), 2))
        painter.drawLine(int(leg_x - leg_w_px * 0.5), int(seabed_y - 10),
                         int(leg_x + leg_w_px * 0.5), int(seabed_y - 10))

        # 2. Skirt Pile Sleeve Outer Cylinder (Right)
        sleeve_x = w * 0.68
        sleeve_w_px = max(45.0, min(80.0, self.params.sleeve_od_mm * scale))
        sleeve_h_px = max(110.0, min(160.0, self.params.sleeve_length_mm * scale))
        sleeve_top_y = seabed_y - sleeve_h_px

        # 3. Driven Pin Pile (Inner cylinder penetrating into seabed)
        pile_w_px = max(38.0, min(70.0, self.params.pile_od_mm * scale))
        pile_stickup_px = max(12.0, min(30.0, self.params.pile_stickup_mm * scale))
        pile_top_y = sleeve_top_y - pile_stickup_px
        pile_penetration_px = 35.0

        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor("#475569")))
        painter.drawRect(QRectF(sleeve_x - pile_w_px * 0.5, pile_top_y, pile_w_px, (seabed_y - pile_top_y) + pile_penetration_px))

        # 4. High-Strength Grout Annulus (Translucent Emerald Green)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(16, 185, 129, 140)))
        grout_gap_px = (sleeve_w_px - pile_w_px) * 0.5
        painter.drawRect(QRectF(sleeve_x - sleeve_w_px * 0.5, sleeve_top_y + 15, sleeve_w_px, sleeve_h_px - 25))

        # 5. Skirt Sleeve Steel Shell Outer Lines
        painter.setPen(QPen(QColor("#94a3b8"), 3))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(sleeve_x - sleeve_w_px * 0.5, sleeve_top_y, sleeve_w_px, sleeve_h_px))

        # 6. Connecting Yoke Shear Diaphragm Bracket Plates
        yoke_left_x = leg_x + leg_w_px * 0.5
        yoke_right_x = sleeve_x - sleeve_w_px * 0.5
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11, 70)))
        yoke_h_px = sleeve_h_px * 0.65
        painter.drawRect(QRectF(yoke_left_x, seabed_y - yoke_h_px, yoke_right_x - yoke_left_x, yoke_h_px))

        # 7. Flared Top Pile Guide Funnel / Cone
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(QBrush(QColor(234, 179, 8, 80)))
        funnel_path = QPainterPath()
        funnel_path.moveTo(sleeve_x - sleeve_w_px * 0.5, sleeve_top_y)
        funnel_path.lineTo(sleeve_x - sleeve_w_px * 0.5 - 12.0, sleeve_top_y - 18.0)
        funnel_path.lineTo(sleeve_x + sleeve_w_px * 0.5 + 12.0, sleeve_top_y - 18.0)
        funnel_path.lineTo(sleeve_x + sleeve_w_px * 0.5, sleeve_top_y)
        funnel_path.closeSubpath()
        painter.drawPath(funnel_path)

        # 8. Bottom Inflatable Rubber Grout Packer Seal Ring
        painter.setPen(QPen(QColor("#1e293b"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawRect(QRectF(sleeve_x - sleeve_w_px * 0.5, seabed_y - 16.0, sleeve_w_px, 12.0))

        # 9. Shear Key Rings Marker
        painter.setPen(QPen(QColor("#f97316"), 1, Qt.PenStyle.DashLine))
        for ky in range(int(sleeve_top_y + 30), int(seabed_y - 25), 18):
            painter.drawLine(int(sleeve_x - sleeve_w_px * 0.5), ky, int(sleeve_x + sleeve_w_px * 0.5), ky)

        # Text Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#fbbf24"))
        painter.drawText(15, 22, f"Skirt Sleeve: \u00d8{self.params.sleeve_od_mm:.0f}mm | Pile: \u00d8{self.params.pile_od_mm:.0f}mm (Gap: {self.report.annulus_radial_gap_mm:.1f}mm)")
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 38, f"Grout Bond fbk: {self.report.grout_bond_strength_fbk_mpa:.2f} MPa | Axial Cap: {self.report.axial_grout_capacity_kn:.0f} kN (Util: {self.report.axial_grout_utilization:.2f})")
        painter.drawText(15, 54, f"Yoke Shear Util: {self.report.yoke_shear_utilization:.2f} | Packer Head: {self.report.grout_hydrostatic_head_bar:.1f} bar (Util: {self.report.packer_seal_utilization:.2f})")

        # Adequacy Badge
        badge_rect = QRectF(w - 130, 12, 115, 24)
        badge_bg = QColor("#10b981") if self.report.is_adequate else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_bg))
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        badge_txt = "ADEQUATE" if self.report.is_adequate else "CHECK NEEDED"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"Status: {badge_txt}")


class OffshoreJacketSkirtSleeveDialog(QDialog):
    """
    Offshore Wind Jacket Foundation Leg Skirt Sleeve Pile Cluster & Grout Seal Dialog (Macro S61).
    Shortcut: Ctrl+Shift+3.
    """
    sleeve_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreJacketSkirtSleeveParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Jacket Skirt Sleeve Pile Foundation (S61)")
        self.resize(800, 530)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #1e293b; }
            QTabBar::tab { background: #0f172a; color: #94a3b8; padding: 6px 14px; border: 1px solid #334155; }
            QTabBar::tab:selected { background: #1e293b; color: #38bdf8; font-weight: bold; }
            QLabel { color: #f8fafc; font-size: 11px; }
            QDoubleSpinBox, QComboBox { background-color: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 4px; padding: 3px; }
            QPushButton { background-color: #0284c7; color: white; border-radius: 4px; padding: 6px 14px; font-weight: bold; }
            QPushButton:hover { background-color: #0369a1; }
        """)

        self.params = params or OffshoreJacketSkirtSleeveParameters()
        self.engine = OffshoreJacketSkirtSleeveEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        header = QLabel("Offshore Wind Jacket Leg Skirt Sleeve Pile Cluster & Grout Connection (Macro S61)\n"
                        "Compliant with DNV-ST-0126, ISO 19902, API RP 2A-WSD, & EN 1993-1-8 [Ctrl+Shift+3]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_sleeve_tab()
        self._create_pile_grout_tab()
        self._create_shear_keys_tab()
        self._create_yoke_tab()
        content_layout.addWidget(self.tabs, stretch=1)

        self.preview_widget = OffshoreJacketSkirtSleevePreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=1)
        main_layout.addLayout(content_layout)

        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_apply = QPushButton("Apply (Ctrl+Shift+3)")
        btn_apply.clicked.connect(self._apply)
        btn_layout.addWidget(btn_apply)

        btn_create = QPushButton("Create 3D Elements")
        btn_create.clicked.connect(self._create_3d)
        btn_layout.addWidget(btn_create)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(btn_close)

        main_layout.addLayout(btn_layout)

    def _create_sleeve_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Configuration:"), 0, 0)
        self.combo_config = QComboBox()
        for c in SkirtSleeveConfiguration:
            self.combo_config.addItem(c.value)
        self.combo_config.setCurrentText(self.params.configuration.value)
        self.combo_config.currentIndexChanged.connect(self._update_params)
        grid.addWidget(self.combo_config, 0, 1)

        grid.addWidget(QLabel("Jacket Leg OD (mm):"), 1, 0)
        self.spin_leg_od = QDoubleSpinBox()
        self.spin_leg_od.setRange(1400.0, 3000.0)
        self.spin_leg_od.setValue(self.params.jacket_leg_od_mm)
        self.spin_leg_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_leg_od, 1, 1)

        grid.addWidget(QLabel("Sleeve OD (mm):"), 2, 0)
        self.spin_sleeve_od = QDoubleSpinBox()
        self.spin_sleeve_od.setRange(2000.0, 4000.0)
        self.spin_sleeve_od.setValue(self.params.sleeve_od_mm)
        self.spin_sleeve_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_sleeve_od, 2, 1)

        grid.addWidget(QLabel("Sleeve Length (mm):"), 3, 0)
        self.spin_sleeve_len = QDoubleSpinBox()
        self.spin_sleeve_len.setRange(8000.0, 25000.0)
        self.spin_sleeve_len.setValue(self.params.sleeve_length_mm)
        self.spin_sleeve_len.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_sleeve_len, 3, 1)

        grid.addWidget(QLabel("Sleeve Offset (mm):"), 4, 0)
        self.spin_offset = QDoubleSpinBox()
        self.spin_offset.setRange(1500.0, 4000.0)
        self.spin_offset.setValue(self.params.sleeve_offset_mm)
        self.spin_offset.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_offset, 4, 1)

        grid.setRowStretch(5, 1)
        self.tabs.addTab(tab, "Jacket Leg & Sleeve")

    def _create_pile_grout_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Driven Pile OD (mm):"), 0, 0)
        self.spin_pile_od = QDoubleSpinBox()
        self.spin_pile_od.setRange(1600.0, 3500.0)
        self.spin_pile_od.setValue(self.params.pile_od_mm)
        self.spin_pile_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pile_od, 0, 1)

        grid.addWidget(QLabel("Driven Pile WT (mm):"), 1, 0)
        self.spin_pile_wt = QDoubleSpinBox()
        self.spin_pile_wt.setRange(30.0, 80.0)
        self.spin_pile_wt.setValue(self.params.pile_wt_mm)
        self.spin_pile_wt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pile_wt, 1, 1)

        grid.addWidget(QLabel("Grout fck (MPa):"), 2, 0)
        self.spin_grout_fck = QDoubleSpinBox()
        self.spin_grout_fck.setRange(60.0, 180.0)
        self.spin_grout_fck.setValue(self.params.grout_fck_mpa)
        self.spin_grout_fck.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_grout_fck, 2, 1)

        grid.addWidget(QLabel("Design Axial Load (kN):"), 3, 0)
        self.spin_axial = QDoubleSpinBox()
        self.spin_axial.setRange(10000.0, 80000.0)
        self.spin_axial.setValue(self.params.design_axial_load_kn)
        self.spin_axial.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_axial, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Driven Pile & Grout")

    def _create_shear_keys_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Shear Key Height (mm):"), 0, 0)
        self.spin_key_h = QDoubleSpinBox()
        self.spin_key_h.setRange(6.0, 25.0)
        self.spin_key_h.setValue(self.params.shear_key_height_mm)
        self.spin_key_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_key_h, 0, 1)

        grid.addWidget(QLabel("Shear Key Spacing (mm):"), 1, 0)
        self.spin_key_s = QDoubleSpinBox()
        self.spin_key_s.setRange(120.0, 500.0)
        self.spin_key_s.setValue(self.params.shear_key_spacing_mm)
        self.spin_key_s.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_key_s, 1, 1)

        grid.addWidget(QLabel("Packer Seal Rating (bar):"), 2, 0)
        self.spin_packer = QDoubleSpinBox()
        self.spin_packer.setRange(10.0, 50.0)
        self.spin_packer.setValue(self.params.packer_seal_rating_bar)
        self.spin_packer.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_packer, 2, 1)

        grid.setRowStretch(3, 1)
        self.tabs.addTab(tab, "Shear Keys & Packer")

    def _create_yoke_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Yoke Plate Count:"), 0, 0)
        self.spin_yoke_cnt = QDoubleSpinBox()
        self.spin_yoke_cnt.setRange(2.0, 8.0)
        self.spin_yoke_cnt.setDecimals(0)
        self.spin_yoke_cnt.setValue(float(self.params.yoke_plate_count))
        self.spin_yoke_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_yoke_cnt, 0, 1)

        grid.addWidget(QLabel("Yoke Plate Thk (mm):"), 1, 0)
        self.spin_yoke_thk = QDoubleSpinBox()
        self.spin_yoke_thk.setRange(35.0, 100.0)
        self.spin_yoke_thk.setValue(self.params.yoke_plate_thk_mm)
        self.spin_yoke_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_yoke_thk, 1, 1)

        grid.addWidget(QLabel("Yoke Height (mm):"), 2, 0)
        self.spin_yoke_h = QDoubleSpinBox()
        self.spin_yoke_h.setRange(3000.0, 12000.0)
        self.spin_yoke_h.setValue(self.params.yoke_plate_height_mm)
        self.spin_yoke_h.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_yoke_h, 2, 1)

        grid.setRowStretch(3, 1)
        self.tabs.addTab(tab, "Connecting Yoke")

    def _update_params(self):
        self.params.configuration = SkirtSleeveConfiguration(self.combo_config.currentText())
        self.params.jacket_leg_od_mm = self.spin_leg_od.value()
        self.params.sleeve_od_mm = self.spin_sleeve_od.value()
        self.params.sleeve_length_mm = self.spin_sleeve_len.value()
        self.params.sleeve_offset_mm = self.spin_offset.value()

        self.params.pile_od_mm = self.spin_pile_od.value()
        self.params.pile_wt_mm = self.spin_pile_wt.value()
        self.params.grout_fck_mpa = self.spin_grout_fck.value()
        self.params.design_axial_load_kn = self.spin_axial.value()

        self.params.shear_key_height_mm = self.spin_key_h.value()
        self.params.shear_key_spacing_mm = self.spin_key_s.value()
        self.params.packer_seal_rating_bar = self.spin_packer.value()

        self.params.yoke_plate_count = int(self.spin_yoke_cnt.value())
        self.params.yoke_plate_thk_mm = self.spin_yoke_thk.value()
        self.params.yoke_plate_height_mm = self.spin_yoke_h.value()

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Annulus Radial Gap: {self.report.annulus_radial_gap_mm:.1f} mm | Grout Bond Strength fbk: {self.report.grout_bond_strength_fbk_mpa:.2f} MPa<br>"
            f"* Axial Grout Capacity: {self.report.axial_grout_capacity_kn:.0f} kN / {self.params.design_axial_load_kn:.0f} kN (Util: {self.report.axial_grout_utilization:.2f})<br>"
            f"* Yoke Shear Stress: {self.report.yoke_shear_stress_mpa:.1f} MPa (Util: {self.report.yoke_shear_utilization:.2f}) | Packer Hydrostatic Head: {self.report.grout_hydrostatic_head_bar:.1f} bar (Util: {self.report.packer_seal_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.sleeve_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
