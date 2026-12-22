"""
gui/dialogs/subsea_pipeline_pig_catcher_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Pipeline Pig Catcher Trap Basket & Perforated Strainer Barrel (Tekla Component 1049).
Shortcut: Ctrl+Alt+Shift+I.
"""

import os
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.subsea_pipeline_pig_catcher_engine import (
    SubseaPipelinePigCatcherParameters, SubseaPipelinePigCatcherReport,
    SubseaPipelinePigCatcherEngine, PigCatcherArrangement
)


class SubseaPipelinePigCatcherPreviewWidget(QWidget):
    """
    Real-time 2D CAD cross-section canvas rendering the Subsea Pig Catcher Assembly,
    outer pressure housing barrel, flanged tie-in hub, perforated duplex strainer basket,
    polyurethane landing shock pad, and fluid bypass kicker nozzle.
    """

    def __init__(self, params: SubseaPipelinePigCatcherParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaPipelinePigCatcherEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaPipelinePigCatcherParameters, report: SubseaPipelinePigCatcherReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.50

        p = self.params
        r = self.report

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Scale factor
        scale = min((w * 0.70) / max(100.0, p.strainer_basket_length_mm + 600.0), (h * 0.50) / max(100.0, p.outer_pressure_housing_od_mm + 250.0))

        l_barrel_px = (p.strainer_basket_length_mm + 600.0) * scale
        r_housing_px = (p.outer_pressure_housing_od_mm / 2.0) * scale
        r_basket_px = (p.strainer_basket_od_mm / 2.0) * scale

        x_left = cx - l_barrel_px / 2.0
        x_right = cx + l_barrel_px / 2.0

        # 1. Outer Pressure Housing Barrel
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(x_left, cy - r_housing_px, l_barrel_px, r_housing_px * 2.0))

        # 2. Main Tie-In Flange (Left end)
        flange_w_px = 30.0
        flange_r_px = r_housing_px + 35.0
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(x_left - flange_w_px, cy - flange_r_px, flange_w_px, flange_r_px * 2.0))

        # Flange Studs
        painter.setBrush(QBrush(QColor("#f8fafc")))
        painter.drawEllipse(QPointF(x_left - flange_w_px / 2.0, cy - flange_r_px + 10), 3, 3)
        painter.drawEllipse(QPointF(x_left - flange_w_px / 2.0, cy + flange_r_px - 10), 3, 3)

        # 3. Internal Perforated Duplex Strainer Basket
        l_basket_px = p.strainer_basket_length_mm * scale
        x_basket_start = x_left + 150.0 * scale
        painter.setPen(QPen(QColor("#0ea5e9"), 1.5, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor(3, 105, 161, 100)))
        painter.drawRect(QRectF(x_basket_start, cy - r_basket_px, l_basket_px, r_basket_px * 2.0))

        # Perforation dots pattern inside basket
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(56, 189, 248, 150)))
        for dx in range(int(x_basket_start) + 20, int(x_basket_start + l_basket_px) - 20, 25):
            for dy in [-r_basket_px * 0.5, 0, r_basket_px * 0.5]:
                painter.drawEllipse(QPointF(dx, cy + dy), 2, 2)

        # 4. Slotted Steel Buffer Stop Endplate
        stop_w_px = max(6.0, p.buffer_stop_plate_thk_mm * scale * 2.0)
        x_stop = x_basket_start + l_basket_px - stop_w_px
        painter.setPen(QPen(QColor("#f8fafc"), 2))
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.drawRect(QRectF(x_stop, cy - r_basket_px, stop_w_px, r_basket_px * 2.0))

        # 5. Polyurethane Shock Landing Cushion
        cushion_w_px = max(8.0, p.polyurethane_cushion_thk_mm * scale * 2.0)
        x_cushion = x_stop - cushion_w_px
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.drawRect(QRectF(x_cushion, cy - r_basket_px * 0.85, cushion_w_px, r_basket_px * 1.7))

        # 6. Incoming Pig Indicator Graphic
        pig_w_px = 60.0
        pig_x = x_cushion - pig_w_px - 30.0
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor(220, 38, 38, 180)))
        painter.drawRoundedRect(QRectF(pig_x, cy - r_basket_px * 0.80, pig_w_px, r_basket_px * 1.6), 8, 8)
        painter.setPen(QPen(QColor("#ffffff")))
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        painter.drawText(int(pig_x + 10), int(cy + 4), f"PIG: {p.pig_mass_kg:.0f}kg")

        # 7. Fluid Bypass Kicker Nozzle
        nozzle_w_px = 24.0
        nozzle_h_px = 45.0
        x_nozzle = x_right - 120.0 * scale
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.drawRect(QRectF(x_nozzle, cy - r_housing_px - nozzle_h_px, nozzle_w_px, nozzle_h_px))

        # 8. Status HUD Badge
        util = r.overall_utilization
        badge_bg = QColor("#15803d") if util <= 1.0 else QColor("#b91c1c")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_bg))
        painter.drawRoundedRect(QRectF(15, 15, 310, 48), 6, 6)

        painter.setPen(QPen(QColor("#ffffff")))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(25, 34, f"ASME B31.8 / API 17D: {r.status} (Util: {util:.3f})")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(25, 52, f"Gov: {r.governing_mode} | Impact: {r.cushion_deceleration_force_kn:.0f} kN")


class SubseaPipelinePigCatcherDialog(QDialog):
    """
    Parametric dialog for Subsea Pipeline Pig Catcher Trap Basket & Perforated Strainer Barrel (Tekla Component 1049).
    """
    pig_catcher_applied = Signal(dict)

    def __init__(self, target_obj: Optional[dict] = None, parent=None):
        super().__init__(parent)
        self.target_obj = target_obj or {}
        self.params = SubseaPipelinePigCatcherParameters()
        self._updating = False

        self.setWindowTitle("Subsea Pipeline Pig Catcher Trap Basket & Strainer (Component 1049)")
        self.setMinimumSize(850, 620)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #1e293b; border-radius: 6px; }
            QTabBar::tab { background-color: #0f172a; color: #94a3b8; padding: 8px 16px; border-top-left-radius: 4px; border-top-right-radius: 4px; }
            QTabBar::tab:selected { background-color: #1e293b; color: #38bdf8; font-weight: bold; }
            QGroupBox { border: 1px solid #334155; border-radius: 6px; margin-top: 10px; font-weight: bold; color: #38bdf8; padding-top: 10px; }
            QLabel { color: #f8fafc; }
            QDoubleSpinBox, QSpinBox, QComboBox { background-color: #0f172a; border: 1px solid #475569; color: #f8fafc; border-radius: 4px; padding: 4px; }
            QPushButton { background-color: #0284c7; color: white; border-radius: 4px; padding: 8px 16px; font-weight: bold; }
            QPushButton:hover { background-color: #0369a1; }
        """)

        self._build_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _build_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Barrel & Basket Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_arr = QComboBox()
        for a in PigCatcherArrangement:
            self.combo_arr.addItem(a.value.replace("_", " "), a)
        self.combo_arr.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Arrangement:", self.combo_arr)

        self.spin_basket_od = QDoubleSpinBox()
        self.spin_basket_od.setRange(300.0, 1200.0)
        self.spin_basket_od.setSuffix(" mm")
        self.spin_basket_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Basket Outer Dia:", self.spin_basket_od)

        self.spin_basket_len = QDoubleSpinBox()
        self.spin_basket_len.setRange(1000.0, 5000.0)
        self.spin_basket_len.setSuffix(" mm")
        self.spin_basket_len.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Basket Length:", self.spin_basket_len)

        self.spin_housing_od = QDoubleSpinBox()
        self.spin_housing_od.setRange(400.0, 1500.0)
        self.spin_housing_od.setSuffix(" mm")
        self.spin_housing_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Pressure Housing OD:", self.spin_housing_od)

        self.spin_housing_thk = QDoubleSpinBox()
        self.spin_housing_thk.setRange(15.0, 80.0)
        self.spin_housing_thk.setSuffix(" mm")
        self.spin_housing_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Housing Wall Thk:", self.spin_housing_thk)

        self.spin_open_area = QDoubleSpinBox()
        self.spin_open_area.setRange(0.20, 0.60)
        self.spin_open_area.setSingleStep(0.05)
        self.spin_open_area.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Perforation Open Ratio:", self.spin_open_area)

        self.tabs.addTab(tab_geom, "Barrel & Basket")

        # Tab 2: Pigging Impact & Pressure
        tab_pig = QWidget()
        form_pig = QFormLayout(tab_pig)

        self.spin_pig_mass = QDoubleSpinBox()
        self.spin_pig_mass.setRange(50.0, 2500.0)
        self.spin_pig_mass.setSuffix(" kg")
        self.spin_pig_mass.valueChanged.connect(self._on_param_changed)
        form_pig.addRow("Pig Mass:", self.spin_pig_mass)

        self.spin_pig_vel = QDoubleSpinBox()
        self.spin_pig_vel.setRange(0.5, 10.0)
        self.spin_pig_vel.setSuffix(" m/s")
        self.spin_pig_vel.valueChanged.connect(self._on_param_changed)
        form_pig.addRow("Pig Velocity:", self.spin_pig_vel)

        self.spin_cushion_thk = QDoubleSpinBox()
        self.spin_cushion_thk.setRange(20.0, 150.0)
        self.spin_cushion_thk.setSuffix(" mm")
        self.spin_cushion_thk.valueChanged.connect(self._on_param_changed)
        form_pig.addRow("Polyurethane Cushion Thk:", self.spin_cushion_thk)

        self.spin_p_int = QDoubleSpinBox()
        self.spin_p_int.setRange(5.0, 50.0)
        self.spin_p_int.setSuffix(" MPa")
        self.spin_p_int.valueChanged.connect(self._on_param_changed)
        form_pig.addRow("Internal Design Pressure:", self.spin_p_int)

        self.tabs.addTab(tab_pig, "Impact & Pressure")

        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+I)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = SubseaPipelinePigCatcherPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_arr.findData(p.arrangement)
        if idx >= 0:
            self.combo_arr.setCurrentIndex(idx)
        self.spin_basket_od.setValue(p.strainer_basket_od_mm)
        self.spin_basket_len.setValue(p.strainer_basket_length_mm)
        self.spin_housing_od.setValue(p.outer_pressure_housing_od_mm)
        self.spin_housing_thk.setValue(p.outer_pressure_housing_thk_mm)
        self.spin_open_area.setValue(p.perforation_open_area_ratio)
        self.spin_pig_mass.setValue(p.pig_mass_kg)
        self.spin_pig_vel.setValue(p.pig_arrival_velocity_m_s)
        self.spin_cushion_thk.setValue(p.polyurethane_cushion_thk_mm)
        self.spin_p_int.setValue(p.design_internal_pressure_mpa)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.arrangement = self.combo_arr.currentData()
        p.strainer_basket_od_mm = self.spin_basket_od.value()
        p.strainer_basket_length_mm = self.spin_basket_len.value()
        p.outer_pressure_housing_od_mm = self.spin_housing_od.value()
        p.outer_pressure_housing_thk_mm = self.spin_housing_thk.value()
        p.perforation_open_area_ratio = self.spin_open_area.value()
        p.pig_mass_kg = self.spin_pig_mass.value()
        p.pig_arrival_velocity_m_s = self.spin_pig_vel.value()
        p.polyurethane_cushion_thk_mm = self.spin_cushion_thk.value()
        p.design_internal_pressure_mpa = self.spin_p_int.value()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaPipelinePigCatcherEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.pig_catcher_applied.emit({
            "component_type": "SUBSEA_PIPELINE_PIG_CATCHER_1049",
            "macro_number": 1049,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
