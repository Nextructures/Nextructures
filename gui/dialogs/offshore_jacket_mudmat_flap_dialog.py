"""
gui/dialogs/offshore_jacket_mudmat_flap_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Offshore Jacket Mudmat Corner Fold-Down Flap & Hinged Deployment Strut (Tekla Macro S50).
Shortcut: Ctrl+Alt+Shift+J.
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

from core.offshore_jacket_mudmat_flap_engine import (
    OffshoreJacketMudmatFlapParameters, OffshoreJacketMudmatFlapReport,
    OffshoreJacketMudmatFlapEngine, MudmatFlapArrangement
)


class OffshoreJacketMudmatFlapPreviewWidget(QWidget):
    """
    Real-time 2D CAD plan canvas rendering the Offshore Jacket Corner Mudmat,
    main foundation base plate, articulated fold-down expansion flap, hinge knuckles,
    diagonal locking prop struts, and perimeter penetration skirts.
    """

    def __init__(self, params: OffshoreJacketMudmatFlapParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = OffshoreJacketMudmatFlapEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: OffshoreJacketMudmatFlapParameters, report: OffshoreJacketMudmatFlapReport):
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
        total_len_mm = p.main_mat_length_mm + p.flap_length_mm + 500.0
        total_w_mm = max(p.main_mat_width_mm, p.flap_width_mm) + 500.0
        scale = min((w * 0.75) / max(100.0, total_len_mm), (h * 0.65) / max(100.0, total_w_mm))

        l_main_px = p.main_mat_length_mm * scale
        w_main_px = p.main_mat_width_mm * scale
        l_flap_px = p.flap_length_mm * scale
        w_flap_px = p.flap_width_mm * scale

        x_start = cx - (l_main_px + l_flap_px) / 2.0
        y_top = cy - w_main_px / 2.0

        # 1. Main Corner Mudmat Base Plate
        painter.setPen(QPen(QColor("#0ea5e9"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(x_start, y_top, l_main_px, w_main_px))

        # Main Mat Stiffener Grids
        painter.setPen(QPen(QColor("#334155"), 1, Qt.PenStyle.DashLine))
        for gx in range(int(x_start) + 30, int(x_start + l_main_px), 35):
            painter.drawLine(gx, int(y_top), gx, int(y_top + w_main_px))
        for gy in range(int(y_top) + 30, int(y_top + w_main_px), 35):
            painter.drawLine(int(x_start), gy, int(x_start + l_main_px), gy)

        # 2. Articulated Fold-Down Flap Wing
        x_hinge = x_start + l_main_px
        painter.setPen(QPen(QColor("#38bdf8"), 2.5))
        painter.setBrush(QBrush(QColor(3, 105, 161, 160)))
        painter.drawRect(QRectF(x_hinge, y_top, l_flap_px, w_flap_px))

        # 3. Line-Bored Double Shear Hinge Knuckle Assemblies
        hinge_count = max(2, p.hinge_assembly_count)
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#d97706")))
        dy_hinge = w_main_px / (hinge_count + 1)
        for i in range(1, hinge_count + 1):
            hy = y_top + i * dy_hinge
            painter.drawRoundedRect(QRectF(x_hinge - 8, hy - 12, 16, 24), 3, 3)

        # 4. Diagonal Deployment Locking Prop Struts
        painter.setPen(QPen(QColor("#f1f5f9"), 2.5))
        painter.drawLine(int(x_start + l_main_px * 0.65), int(y_top + w_main_px * 0.3), int(x_hinge + l_flap_px * 0.70), int(y_top + w_flap_px * 0.3))
        painter.drawLine(int(x_start + l_main_px * 0.65), int(y_top + w_main_px * 0.7), int(x_hinge + l_flap_px * 0.70), int(y_top + w_flap_px * 0.7))

        # 5. ROV Release Trigger Latch Box
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#b91c1c")))
        painter.drawRect(QRectF(x_hinge - 15, cy - 15, 30, 30))

        # 6. Status HUD Badge
        util = r.overall_utilization
        badge_bg = QColor("#15803d") if util <= 1.0 else QColor("#b91c1c")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_bg))
        painter.drawRoundedRect(QRectF(15, 15, 310, 48), 6, 6)

        painter.setPen(QPen(QColor("#ffffff")))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(25, 34, f"ISO 19902 / DNV: {r.status} (Util: {util:.3f})")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(25, 52, f"Gov: {r.governing_mode} | Area: {r.total_bearing_area_with_flaps_m2:.1f} m\u00b2 (+{r.area_expansion_ratio:.1f}x)")


class OffshoreJacketMudmatFlapDialog(QDialog):
    """
    Parametric dialog for Offshore Jacket Mudmat Corner Fold-Down Flap & Hinged Deployment Strut (Tekla Macro S50).
    """
    mudmat_flap_applied = Signal(dict)

    def __init__(self, target_obj: Optional[dict] = None, parent=None):
        super().__init__(parent)
        self.target_obj = target_obj or {}
        self.params = OffshoreJacketMudmatFlapParameters()
        self._updating = False

        self.setWindowTitle("Offshore Jacket Mudmat Fold-Down Flap & Deployment Strut (Macro S50)")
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

        # Tab 1: Mudmat & Flap Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_arr = QComboBox()
        for a in MudmatFlapArrangement:
            self.combo_arr.addItem(a.value.replace("_", " "), a)
        self.combo_arr.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Arrangement:", self.combo_arr)

        self.spin_main_len = QDoubleSpinBox()
        self.spin_main_len.setRange(4000.0, 16000.0)
        self.spin_main_len.setSuffix(" mm")
        self.spin_main_len.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Main Mat Length:", self.spin_main_len)

        self.spin_main_w = QDoubleSpinBox()
        self.spin_main_w.setRange(3000.0, 12000.0)
        self.spin_main_w.setSuffix(" mm")
        self.spin_main_w.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Main Mat Width:", self.spin_main_w)

        self.spin_flap_len = QDoubleSpinBox()
        self.spin_flap_len.setRange(1500.0, 8000.0)
        self.spin_flap_len.setSuffix(" mm")
        self.spin_flap_len.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Fold-Down Flap Length:", self.spin_flap_len)

        self.spin_skirt_depth = QDoubleSpinBox()
        self.spin_skirt_depth.setRange(200.0, 2000.0)
        self.spin_skirt_depth.setSuffix(" mm")
        self.spin_skirt_depth.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Soil Skirt Depth:", self.spin_skirt_depth)

        self.tabs.addTab(tab_geom, "Mudmat & Flap")

        # Tab 2: Geotechnical & Hinges
        tab_geo = QWidget()
        form_geo = QFormLayout(tab_geo)

        self.spin_weight = QDoubleSpinBox()
        self.spin_weight.setRange(500.0, 20000.0)
        self.spin_weight.setSuffix(" kN")
        self.spin_weight.valueChanged.connect(self._on_param_changed)
        form_geo.addRow("Corner Dead Weight:", self.spin_weight)

        self.spin_moment = QDoubleSpinBox()
        self.spin_moment.setRange(500.0, 15000.0)
        self.spin_moment.setSuffix(" kNm")
        self.spin_moment.valueChanged.connect(self._on_param_changed)
        form_geo.addRow("Overturning Moment:", self.spin_moment)

        self.spin_shear = QDoubleSpinBox()
        self.spin_shear.setRange(100.0, 3000.0)
        self.spin_shear.setSuffix(" kN")
        self.spin_shear.valueChanged.connect(self._on_param_changed)
        form_geo.addRow("Horizontal Base Shear:", self.spin_shear)

        self.spin_soil_q = QDoubleSpinBox()
        self.spin_soil_q.setRange(50.0, 400.0)
        self.spin_soil_q.setSuffix(" kPa")
        self.spin_soil_q.valueChanged.connect(self._on_param_changed)
        form_geo.addRow("Allowable Soil Bearing:", self.spin_soil_q)

        self.spin_pin_dia = QDoubleSpinBox()
        self.spin_pin_dia.setRange(60.0, 250.0)
        self.spin_pin_dia.setSuffix(" mm")
        self.spin_pin_dia.valueChanged.connect(self._on_param_changed)
        form_geo.addRow("Hinge Pin Dia:", self.spin_pin_dia)

        self.tabs.addTab(tab_geo, "Geotechnical & Hinges")

        left_panel.addWidget(self.tabs)

        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+J)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        self.preview = OffshoreJacketMudmatFlapPreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_arr.findData(p.arrangement)
        if idx >= 0:
            self.combo_arr.setCurrentIndex(idx)
        self.spin_main_len.setValue(p.main_mat_length_mm)
        self.spin_main_w.setValue(p.main_mat_width_mm)
        self.spin_flap_len.setValue(p.flap_length_mm)
        self.spin_skirt_depth.setValue(p.skirt_depth_mm)
        self.spin_weight.setValue(p.jacket_corner_dead_weight_kn)
        self.spin_moment.setValue(p.wave_current_overturning_moment_knm)
        self.spin_shear.setValue(p.wave_horizontal_base_shear_kn)
        self.spin_soil_q.setValue(p.soil_bearing_capacity_allow_kpa)
        self.spin_pin_dia.setValue(p.hinge_pin_dia_mm)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.arrangement = self.combo_arr.currentData()
        p.main_mat_length_mm = self.spin_main_len.value()
        p.main_mat_width_mm = self.spin_main_w.value()
        p.flap_length_mm = self.spin_flap_len.value()
        p.skirt_depth_mm = self.spin_skirt_depth.value()
        p.jacket_corner_dead_weight_kn = self.spin_weight.value()
        p.wave_current_overturning_moment_knm = self.spin_moment.value()
        p.wave_horizontal_base_shear_kn = self.spin_shear.value()
        p.soil_bearing_capacity_allow_kpa = self.spin_soil_q.value()
        p.hinge_pin_dia_mm = self.spin_pin_dia.value()
        self._recalculate()

    def _recalculate(self):
        engine = OffshoreJacketMudmatFlapEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.mudmat_flap_applied.emit({
            "component_type": "OFFSHORE_JACKET_MUDMAT_FLAP_S50",
            "macro_number": 50,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
