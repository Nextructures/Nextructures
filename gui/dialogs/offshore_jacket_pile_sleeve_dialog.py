"""
gui/dialogs/offshore_jacket_pile_sleeve_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Wind Jacket Pile Sleeve & Grout Annulus (Tekla Macro S44).
Shortcut: Ctrl+Alt+Shift+D.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.offshore_jacket_pile_sleeve_engine import (
    OffshoreJacketPileSleeveParameters, OffshoreJacketPileSleeveReport,
    OffshoreJacketPileSleeveEngine, PileSleeveArrangement
)


class OffshoreJacketPileSleevePreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the Offshore Jacket Pile Sleeve,
    driven pin pile, grout annulus, shear keys, and jacket corner leg connection.
    """

    def __init__(self, params: OffshoreJacketPileSleeveParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreJacketPileSleeveEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreJacketPileSleeveParameters, report: OffshoreJacketPileSleeveReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.40
        cy = h * 0.52

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        scale = min((w * 0.35) / p.sleeve_outer_dia_mm, (h * 0.75) / p.sleeve_length_mm)

        sleeve_r_px = (p.sleeve_outer_dia_mm / 2.0) * scale
        sleeve_h_px = p.sleeve_length_mm * scale
        x_left = cx - sleeve_r_px
        x_right = cx + sleeve_r_px
        y_top = cy - sleeve_h_px * 0.50
        y_bot = y_top + sleeve_h_px

        pile_r_px = (p.pile_outer_dia_mm / 2.0) * scale

        # 1. Driven Pin Pile Stub (Extending beyond bottom and top)
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(cx - pile_r_px, y_top - 30, pile_r_px * 2.0, sleeve_h_px + 60))

        # 2. High-Strength Grout Annulus Layer
        painter.setPen(QPen(QColor("#94a3b8"), 1, Qt.PenStyle.DotLine))
        painter.setBrush(QBrush(QColor("#cbd5e1", 160)))
        # Left annulus
        painter.drawRect(QRectF(x_left + 8, y_top + 15, sleeve_r_px - pile_r_px - 8, sleeve_h_px - 30))
        # Right annulus
        painter.drawRect(QRectF(cx + pile_r_px, y_top + 15, sleeve_r_px - pile_r_px - 8, sleeve_h_px - 30))

        # 3. Outer Heavy Pile Sleeve Barrel
        painter.setPen(QPen(QColor("#475569"), 2.5))
        painter.setBrush(QBrush(QColor("#1e293b", 120)))
        painter.drawRect(QRectF(x_left, y_top, sleeve_r_px * 2.0, sleeve_h_px))

        # 4. Shear Key Weld Rings (Tick marks inside annulus)
        painter.setPen(QPen(QColor("#f59e0b"), 1.5))
        n_keys = min(18, int(p.sleeve_length_mm / p.shear_key_spacing_mm))
        y_step = sleeve_h_px / max(1, n_keys)
        for i in range(1, n_keys):
            yk = y_top + i * y_step
            painter.drawLine(int(x_left + 6), int(yk), int(x_left + 16), int(yk))
            painter.drawLine(int(x_right - 16), int(yk), int(x_right - 6), int(yk))

        # 5. Bottom Elastomeric Grout Packer Collar
        packer_h_px = 24.0
        painter.setPen(QPen(QColor("#0f172a"), 2))
        painter.setBrush(QBrush(QColor("#020617")))
        painter.drawRoundedRect(QRectF(x_left - 8, y_bot - packer_h_px, sleeve_r_px * 2.0 + 16, packer_h_px), 4.0, 4.0)

        # 6. Connecting Diaphragm Shear Plates to Jacket Leg
        leg_cx = cx + sleeve_r_px + 70.0
        leg_r_px = (p.jacket_leg_dia_mm / 2.0) * scale * 0.8
        painter.setPen(QPen(QColor("#3b82f6"), 2))
        painter.setBrush(QBrush(QColor("#1d4ed8", 140)))
        # Upper and lower diaphragm plates
        painter.drawRect(QRectF(x_right, y_top + sleeve_h_px * 0.20, leg_cx - x_right, 30.0))
        painter.drawRect(QRectF(x_right, y_top + sleeve_h_px * 0.65, leg_cx - x_right, 30.0))

        # 7. Battered Jacket Corner Leg Stub
        painter.setPen(QPen(QColor("#1e40af"), 2.5))
        painter.setBrush(QBrush(QColor("#1e3a8a", 200)))
        painter.drawRect(QRectF(leg_cx - leg_r_px, y_top - 20, leg_r_px * 2.0, sleeve_h_px + 40))

        # 8. Top Mechanical Pile Gripper Collar
        painter.setPen(QPen(QColor("#ea580c"), 2))
        painter.setBrush(QBrush(QColor("#c2410c")))
        painter.drawRoundedRect(QRectF(x_left - 6, y_top, sleeve_r_px * 2.0 + 12, 22.0), 3.0, 3.0)

        # 9. Grout Injection Piping Line
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.drawLine(int(x_left - 15), int(y_bot - 100), int(x_left), int(y_bot - 100))
        painter.drawLine(int(x_left - 15), int(y_bot - 100), int(x_left - 15), int(y_top + 50))

        # Title & Annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(15, 25, f"ELEVATION: Jacket Sleeve \u00d8{p.sleeve_outer_dia_mm:.0f}mm / Pin Pile \u00d8{p.pile_outer_dia_mm:.0f}mm (L={p.sleeve_length_mm/1000:.1f}m)")

        # Status Overlay / Legend at Bottom
        painter.setFont(QFont("Segoe UI", 8))
        color_status = QColor("#10b981") if r.status == "PASS" else QColor("#ef4444")
        painter.setPen(color_status)
        painter.drawText(15, h - 12, f"Status: {r.status} (Util: {r.overall_utilization*100:.1f}%) | Governing: {r.governing_mode}")

        painter.setPen(QColor("#64748b"))
        painter.drawText(w - 240, h - 12, "Tekla S44 | Jacket Pile Sleeve")


class OffshoreJacketPileSleeveDialog(QDialog):
    """
    Tekla Structures 2022 Parity Interactive Dialog for Offshore Wind Jacket Pile Sleeve & Grout Annulus (Tekla S44).
    """

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent=None, params: Optional[OffshoreJacketPileSleeveParameters] = None):
        super().__init__(parent)
        self.params = params or OffshoreJacketPileSleeveParameters()
        self.engine = OffshoreJacketPileSleeveEngine(self.params)
        self._updating = True

        self.setWindowTitle("Offshore Wind Jacket Pile Sleeve & Grout Annulus (S44)")
        self.setMinimumSize(880, 560)

        self._init_ui()
        self._sync_inputs_from_params()
        self._updating = False
        self._recalculate()

    def _init_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        self.tabs = QTabWidget()

        # Tab 1: Sleeve & Pin Pile
        tab_geom = QWidget()
        lay_geom = QFormLayout(tab_geom)

        self.cb_arrangement = QComboBox()
        self.cb_arrangement.addItem("Corner Single Battered Sleeve", PileSleeveArrangement.CORNER_SINGLE_BATTERED_SLEEVE)
        self.cb_arrangement.addItem("Twin Cluster Pin Sleeves", PileSleeveArrangement.TWIN_CLUSTER_PIN_SLEEVES)
        self.cb_arrangement.addItem("Skirt Four Pile Template Sleeve", PileSleeveArrangement.SKIRT_FOUR_PILE_TEMPLATE_SLEEVE)
        self.cb_arrangement.currentIndexChanged.connect(self._on_input_changed)
        lay_geom.addRow("Pile Sleeve Configuration:", self.cb_arrangement)

        self.sb_sleeve_od = QDoubleSpinBox()
        self.sb_sleeve_od.setRange(1500.0, 4500.0)
        self.sb_sleeve_od.setSingleStep(100.0)
        self.sb_sleeve_od.setSuffix(" mm")
        self.sb_sleeve_od.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Sleeve Outer Diameter:", self.sb_sleeve_od)

        self.sb_sleeve_wt = QDoubleSpinBox()
        self.sb_sleeve_wt.setRange(20.0, 90.0)
        self.sb_sleeve_wt.setSingleStep(5.0)
        self.sb_sleeve_wt.setSuffix(" mm")
        self.sb_sleeve_wt.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Sleeve Wall Thickness:", self.sb_sleeve_wt)

        self.sb_sleeve_len = QDoubleSpinBox()
        self.sb_sleeve_len.setRange(6000.0, 25000.0)
        self.sb_sleeve_len.setSingleStep(500.0)
        self.sb_sleeve_len.setSuffix(" mm")
        self.sb_sleeve_len.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Sleeve Grouted Length:", self.sb_sleeve_len)

        self.sb_pile_od = QDoubleSpinBox()
        self.sb_pile_od.setRange(1200.0, 4000.0)
        self.sb_pile_od.setSingleStep(100.0)
        self.sb_pile_od.setSuffix(" mm")
        self.sb_pile_od.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Pin Pile Outer Diameter:", self.sb_pile_od)

        self.sb_pile_wt = QDoubleSpinBox()
        self.sb_pile_wt.setRange(25.0, 100.0)
        self.sb_pile_wt.setSingleStep(5.0)
        self.sb_pile_wt.setSuffix(" mm")
        self.sb_pile_wt.valueChanged.connect(self._on_input_changed)
        lay_geom.addRow("Pin Pile Wall Thickness:", self.sb_pile_wt)

        self.tabs.addTab(tab_geom, "Sleeve & Pin Pile")

        # Tab 2: Grout & Shear Keys
        tab_grout = QWidget()
        lay_grout = QFormLayout(tab_grout)

        self.sb_grout_fck = QDoubleSpinBox()
        self.sb_grout_fck.setRange(60.0, 200.0)
        self.sb_grout_fck.setSingleStep(10.0)
        self.sb_grout_fck.setSuffix(" MPa")
        self.sb_grout_fck.valueChanged.connect(self._on_input_changed)
        lay_grout.addRow("Grout Strength fck:", self.sb_grout_fck)

        self.sb_key_h = QDoubleSpinBox()
        self.sb_key_h.setRange(6.0, 25.0)
        self.sb_key_h.setSingleStep(1.0)
        self.sb_key_h.setSuffix(" mm")
        self.sb_key_h.valueChanged.connect(self._on_input_changed)
        lay_grout.addRow("Shear Key Height (h):", self.sb_key_h)

        self.sb_key_s = QDoubleSpinBox()
        self.sb_key_s.setRange(100.0, 500.0)
        self.sb_key_s.setSingleStep(25.0)
        self.sb_key_s.setSuffix(" mm")
        self.sb_key_s.valueChanged.connect(self._on_input_changed)
        lay_grout.addRow("Shear Key Spacing (s):", self.sb_key_s)

        self.sb_packer_p = QDoubleSpinBox()
        self.sb_packer_p.setRange(1.0, 6.0)
        self.sb_packer_p.setSingleStep(0.5)
        self.sb_packer_p.setSuffix(" MPa")
        self.sb_packer_p.valueChanged.connect(self._on_input_changed)
        lay_grout.addRow("Packer Test Pressure:", self.sb_packer_p)

        self.tabs.addTab(tab_grout, "Grout & Keys")

        # Tab 3: Leg & Extreme Loads
        tab_leg = QWidget()
        lay_leg = QFormLayout(tab_leg)

        self.sb_leg_od = QDoubleSpinBox()
        self.sb_leg_od.setRange(1200.0, 3500.0)
        self.sb_leg_od.setSingleStep(100.0)
        self.sb_leg_od.setSuffix(" mm")
        self.sb_leg_od.valueChanged.connect(self._on_input_changed)
        lay_leg.addRow("Jacket Leg Diameter:", self.sb_leg_od)

        self.sb_diaph_t = QDoubleSpinBox()
        self.sb_diaph_t.setRange(20.0, 80.0)
        self.sb_diaph_t.setSingleStep(5.0)
        self.sb_diaph_t.setSuffix(" mm")
        self.sb_diaph_t.valueChanged.connect(self._on_input_changed)
        lay_leg.addRow("Shear Diaphragm Thk:", self.sb_diaph_t)

        self.sb_axial_p = QDoubleSpinBox()
        self.sb_axial_p.setRange(5000.0, 80000.0)
        self.sb_axial_p.setSingleStep(2500.0)
        self.sb_axial_p.setSuffix(" kN")
        self.sb_axial_p.valueChanged.connect(self._on_input_changed)
        lay_leg.addRow("Extreme Axial Storm Load:", self.sb_axial_p)

        self.sb_moment_m = QDoubleSpinBox()
        self.sb_moment_m.setRange(2000.0, 60000.0)
        self.sb_moment_m.setSingleStep(2000.0)
        self.sb_moment_m.setSuffix(" kNm")
        self.sb_moment_m.valueChanged.connect(self._on_input_changed)
        lay_leg.addRow("Extreme Storm Moment:", self.sb_moment_m)

        self.sb_anodes = QSpinBox()
        self.sb_anodes.setRange(4, 32)
        self.sb_anodes.valueChanged.connect(self._on_input_changed)
        lay_leg.addRow("Zinc Anodes Count:", self.sb_anodes)

        self.tabs.addTab(tab_leg, "Leg & Loads")

        left_layout.addWidget(self.tabs)

        # Bottom buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px 16px; border-radius: 4px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)

        self.btn_create = QPushButton("Create Elements")
        self.btn_create.setStyleSheet("background-color: #16a34a; color: white; font-weight: bold; padding: 6px 16px; border-radius: 4px;")
        self.btn_create.clicked.connect(self._on_create_clicked)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_create)
        btn_layout.addWidget(self.btn_close)
        left_layout.addLayout(btn_layout)

        main_layout.addWidget(left_panel, stretch=1)

        # Right Preview Widget
        self.preview_widget = OffshoreJacketPileSleevePreviewWidget(self.params, parent=self)
        main_layout.addWidget(self.preview_widget, stretch=1)

    def _sync_inputs_from_params(self):
        p = self.params
        idx = self.cb_arrangement.findData(p.arrangement)
        if idx >= 0:
            self.cb_arrangement.setCurrentIndex(idx)
        self.sb_sleeve_od.setValue(p.sleeve_outer_dia_mm)
        self.sb_sleeve_wt.setValue(p.sleeve_wall_thk_mm)
        self.sb_sleeve_len.setValue(p.sleeve_length_mm)
        self.sb_pile_od.setValue(p.pile_outer_dia_mm)
        self.sb_pile_wt.setValue(p.pile_wall_thk_mm)
        self.sb_grout_fck.setValue(p.grout_fck_mpa)
        self.sb_key_h.setValue(p.shear_key_height_mm)
        self.sb_key_s.setValue(p.shear_key_spacing_mm)
        self.sb_packer_p.setValue(p.packer_seal_test_pressure_mpa)
        self.sb_leg_od.setValue(p.jacket_leg_dia_mm)
        self.sb_diaph_t.setValue(p.connecting_diaphragm_plate_thk_mm)
        self.sb_axial_p.setValue(p.extreme_pile_axial_load_kn)
        self.sb_moment_m.setValue(p.extreme_pile_moment_knm)
        self.sb_anodes.setValue(p.anode_count)

    def _on_input_changed(self):
        if getattr(self, "_updating", False):
            return
        p = self.params
        p.arrangement = self.cb_arrangement.currentData() or p.arrangement
        p.sleeve_outer_dia_mm = self.sb_sleeve_od.value()
        p.sleeve_wall_thk_mm = self.sb_sleeve_wt.value()
        p.sleeve_length_mm = self.sb_sleeve_len.value()
        p.pile_outer_dia_mm = self.sb_pile_od.value()
        p.pile_wall_thk_mm = self.sb_pile_wt.value()
        p.grout_fck_mpa = self.sb_grout_fck.value()
        p.shear_key_height_mm = self.sb_key_h.value()
        p.shear_key_spacing_mm = self.sb_key_s.value()
        p.packer_seal_test_pressure_mpa = self.sb_packer_p.value()
        p.jacket_leg_dia_mm = self.sb_leg_od.value()
        p.connecting_diaphragm_plate_thk_mm = self.sb_diaph_t.value()
        p.extreme_pile_axial_load_kn = self.sb_axial_p.value()
        p.extreme_pile_moment_knm = self.sb_moment_m.value()
        p.anode_count = self.sb_anodes.value()

        self._recalculate()

    def _recalculate(self):
        report = self.engine.calculate()
        self.preview_widget.update_data(self.params, report)

    def _on_apply_clicked(self):
        report = self.engine.calculate()
        self.applied.emit(report)

    def _on_create_clicked(self):
        report = self.engine.calculate()
        self.create_elements_requested.emit(report)
        self.accept()
