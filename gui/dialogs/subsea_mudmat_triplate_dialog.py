"""
gui/dialogs/subsea_mudmat_triplate_dialog.py

Tekla Structures 2022 Parity Interactive CAD Dialog for Subsea Mudmat Deployment Lifting Bridle & Triplate Rigging Node (Tekla Component 1050).
Shortcut: Ctrl+Alt+Shift+G.
"""

import os
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QComboBox, QGroupBox, QFormLayout
)

from core.subsea_mudmat_triplate_engine import (
    SubseaMudmatTriplateParameters, SubseaMudmatTriplateReport,
    SubseaMudmatTriplateEngine, TriplateArrangement
)


class SubseaMudmatTriplatePreviewWidget(QWidget):
    """
    Real-time 2D CAD elevation canvas rendering the Subsea Triplate Lifting Node,
    delta plate body, top shackle pinhole, lower bridle spread pinholes, cheek doublers,
    internal stiffeners, and bridle sling departure lines.
    """

    def __init__(self, params: SubseaMudmatTriplateParameters, parent=None):
        super().__init__(parent)
        self.params = params
        self.report = SubseaMudmatTriplateEngine(params).calculate()
        self.setMinimumSize(460, 480)
        self.setStyleSheet("background-color: #0f172a; border-radius: 8px;")

    def update_data(self, params: SubseaMudmatTriplateParameters, report: SubseaMudmatTriplateReport):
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
        scale = min((w * 0.75) / max(100.0, p.triplate_base_width_mm), (h * 0.65) / max(100.0, p.triplate_height_mm))

        plate_w_px = p.triplate_base_width_mm * scale
        plate_h_px = p.triplate_height_mm * scale

        top_x = cx
        top_y = cy - plate_h_px / 2.0
        bot_left_x = cx - plate_w_px / 2.0
        bot_left_y = cy + plate_h_px / 2.0
        bot_right_x = cx + plate_w_px / 2.0
        bot_right_y = cy + plate_h_px / 2.0

        # 1. Main Delta Triangular Plate Body
        painter.setPen(QPen(QColor("#38bdf8"), 2.5))
        painter.setBrush(QBrush(QColor("#334155")))
        poly = QPolygonF([
            QPointF(top_x, top_y),
            QPointF(bot_right_x, bot_right_y),
            QPointF(bot_left_x, bot_left_y)
        ])
        painter.drawPolygon(poly)

        # 2. Internal Stiffener Ribs
        painter.setPen(QPen(QColor("#0ea5e9"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(int(top_x), int(top_y + 40), int(bot_left_x + 40), int(bot_left_y - 20))
        painter.drawLine(int(top_x), int(top_y + 40), int(bot_right_x - 40), int(bot_right_y - 20))
        painter.drawLine(int(bot_left_x + 40), int(bot_left_y - 20), int(bot_right_x - 40), int(bot_right_y - 20))

        # 3. Top Crane Shackle Pinhole & Cheek Doubler
        top_pin_r_px = (p.top_pin_hole_dia_mm / 2.0) * scale * 1.5
        top_cheek_r_px = (p.pin_edge_distance_top_mm) * scale

        # Cheek doubler outer ring
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor(71, 85, 105, 180)))
        painter.drawEllipse(QPointF(top_x, top_y + top_cheek_r_px), top_cheek_r_px, top_cheek_r_px)

        # Pinhole inner bore
        painter.setPen(QPen(QColor("#f8fafc"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawEllipse(QPointF(top_x, top_y + top_cheek_r_px), top_pin_r_px, top_pin_r_px)

        # Crane Hook Link indicator
        painter.setPen(QPen(QColor("#f59e0b"), 3))
        painter.drawLine(int(top_x), int(top_y + top_cheek_r_px), int(top_x), int(top_y - 50))
        painter.drawText(int(top_x + 10), int(top_y - 30), f"HOOK WLL: {p.rigging_wll_kn:.0f} kN")

        # 4. Lower Left Bridle Pinhole & Cheek Doubler
        lower_pin_r_px = (p.lower_pin_hole_dia_mm / 2.0) * scale * 1.5
        lower_cheek_r_px = (p.pin_edge_distance_lower_mm) * scale

        ll_center_x = bot_left_x + lower_cheek_r_px
        ll_center_y = bot_left_y - lower_cheek_r_px

        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor(71, 85, 105, 180)))
        painter.drawEllipse(QPointF(ll_center_x, ll_center_y), lower_cheek_r_px, lower_cheek_r_px)

        painter.setPen(QPen(QColor("#f8fafc"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawEllipse(QPointF(ll_center_x, ll_center_y), lower_pin_r_px, lower_pin_r_px)

        # 5. Lower Right Bridle Pinhole & Cheek Doubler
        lr_center_x = bot_right_x - lower_cheek_r_px
        lr_center_y = bot_right_y - lower_cheek_r_px

        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor(71, 85, 105, 180)))
        painter.drawEllipse(QPointF(lr_center_x, lr_center_y), lower_cheek_r_px, lower_cheek_r_px)

        painter.setPen(QPen(QColor("#f8fafc"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawEllipse(QPointF(lr_center_x, lr_center_y), lower_pin_r_px, lower_pin_r_px)

        # 6. Bridle Sling Lines
        painter.setPen(QPen(QColor("#10b981"), 2.5, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(ll_center_x), int(ll_center_y), int(ll_center_x - 50), int(bot_left_y + 60))
        painter.drawLine(int(lr_center_x), int(lr_center_y), int(lr_center_x + 50), int(bot_right_y + 60))

        # 7. Status HUD Badge
        util = r.overall_utilization
        badge_bg = QColor("#15803d") if util <= 1.0 else QColor("#b91c1c")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_bg))
        painter.drawRoundedRect(QRectF(15, 15, 300, 48), 6, 6)

        painter.setPen(QPen(QColor("#ffffff")))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(25, 34, f"DNV-ST-N001 / BTH-1: {r.status} (Util: {util:.3f})")
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(25, 52, f"Gov: {r.governing_mode} | Sling: {r.lower_sling_tension_kn:.0f} kN")


class SubseaMudmatTriplateDialog(QDialog):
    """
    Parametric dialog for Subsea Mudmat Deployment Lifting Bridle & Triplate Rigging Node (Tekla Component 1050).
    """
    triplate_applied = Signal(dict)

    def __init__(self, target_obj: Optional[dict] = None, parent=None):
        super().__init__(parent)
        self.target_obj = target_obj or {}
        self.params = SubseaMudmatTriplateParameters()
        self._updating = False

        self.setWindowTitle("Subsea Mudmat Lifting Bridle Triplate Rigging Node (Component 1050)")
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

        # Left panel: tabs
        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Delta Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.combo_arr = QComboBox()
        for a in TriplateArrangement:
            self.combo_arr.addItem(a.value.replace("_", " "), a)
        self.combo_arr.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Arrangement:", self.combo_arr)

        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(800.0, 3000.0)
        self.spin_height.setSuffix(" mm")
        self.spin_height.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Plate Height:", self.spin_height)

        self.spin_width = QDoubleSpinBox()
        self.spin_width.setRange(1000.0, 3500.0)
        self.spin_width.setSuffix(" mm")
        self.spin_width.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Base Width:", self.spin_width)

        self.spin_thk = QDoubleSpinBox()
        self.spin_thk.setRange(40.0, 150.0)
        self.spin_thk.setSuffix(" mm")
        self.spin_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Main Plate Thickness:", self.spin_thk)

        self.spin_cheek_thk = QDoubleSpinBox()
        self.spin_cheek_thk.setRange(10.0, 60.0)
        self.spin_cheek_thk.setSuffix(" mm")
        self.spin_cheek_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Cheek Doubler (each side):", self.spin_cheek_thk)

        self.spin_spread_angle = QDoubleSpinBox()
        self.spin_spread_angle.setRange(30.0, 90.0)
        self.spin_spread_angle.setSuffix(" deg")
        self.spin_spread_angle.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Bridle Spread Angle:", self.spin_spread_angle)

        self.tabs.addTab(tab_geom, "Delta Geometry")

        # Tab 2: Pinhole & Rigging Loads
        tab_load = QWidget()
        form_load = QFormLayout(tab_load)

        self.spin_wll = QDoubleSpinBox()
        self.spin_wll.setRange(500.0, 20000.0)
        self.spin_wll.setSuffix(" kN")
        self.spin_wll.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Crane Hook WLL:", self.spin_wll)

        self.spin_daf = QDoubleSpinBox()
        self.spin_daf.setRange(1.0, 2.5)
        self.spin_daf.setSingleStep(0.05)
        self.spin_daf.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Splash Zone DAF:", self.spin_daf)

        self.spin_top_hole = QDoubleSpinBox()
        self.spin_top_hole.setRange(80.0, 300.0)
        self.spin_top_hole.setSuffix(" mm")
        self.spin_top_hole.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Top Pin Hole Dia:", self.spin_top_hole)

        self.spin_top_edge = QDoubleSpinBox()
        self.spin_top_edge.setRange(150.0, 600.0)
        self.spin_top_edge.setSuffix(" mm")
        self.spin_top_edge.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Top Edge Distance:", self.spin_top_edge)

        self.spin_lower_hole = QDoubleSpinBox()
        self.spin_lower_hole.setRange(80.0, 280.0)
        self.spin_lower_hole.setSuffix(" mm")
        self.spin_lower_hole.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Lower Pin Hole Dia:", self.spin_lower_hole)

        self.spin_lower_edge = QDoubleSpinBox()
        self.spin_lower_edge.setRange(120.0, 500.0)
        self.spin_lower_edge.setSuffix(" mm")
        self.spin_lower_edge.valueChanged.connect(self._on_param_changed)
        form_load.addRow("Lower Edge Distance:", self.spin_lower_edge)

        self.tabs.addTab(tab_load, "Pinhole & Loads")

        left_panel.addWidget(self.tabs)

        # Status and Action Buttons
        self.lbl_status = QLabel("Calculating...")
        self.lbl_status.setStyleSheet("padding: 6px; font-weight: bold; border-radius: 4px;")
        left_panel.addWidget(self.lbl_status)

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+G)")
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, stretch=1)

        # Right panel: 2D Live CAD preview
        self.preview = SubseaMudmatTriplatePreviewWidget(self.params)
        main_layout.addWidget(self.preview, stretch=1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        idx = self.combo_arr.findData(p.arrangement)
        if idx >= 0:
            self.combo_arr.setCurrentIndex(idx)
        self.spin_height.setValue(p.triplate_height_mm)
        self.spin_width.setValue(p.triplate_base_width_mm)
        self.spin_thk.setValue(p.main_plate_thk_mm)
        self.spin_cheek_thk.setValue(p.cheek_doubler_thk_mm)
        self.spin_spread_angle.setValue(p.apex_spread_angle_deg)
        self.spin_wll.setValue(p.rigging_wll_kn)
        self.spin_daf.setValue(p.dynamic_amplification_factor_daf)
        self.spin_top_hole.setValue(p.top_pin_hole_dia_mm)
        self.spin_top_edge.setValue(p.pin_edge_distance_top_mm)
        self.spin_lower_hole.setValue(p.lower_pin_hole_dia_mm)
        self.spin_lower_edge.setValue(p.pin_edge_distance_lower_mm)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.arrangement = self.combo_arr.currentData()
        p.triplate_height_mm = self.spin_height.value()
        p.triplate_base_width_mm = self.spin_width.value()
        p.main_plate_thk_mm = self.spin_thk.value()
        p.cheek_doubler_thk_mm = self.spin_cheek_thk.value()
        p.apex_spread_angle_deg = self.spin_spread_angle.value()
        p.rigging_wll_kn = self.spin_wll.value()
        p.dynamic_amplification_factor_daf = self.spin_daf.value()
        p.top_pin_hole_dia_mm = self.spin_top_hole.value()
        p.pin_edge_distance_top_mm = self.spin_top_edge.value()
        p.lower_pin_hole_dia_mm = self.spin_lower_hole.value()
        p.pin_edge_distance_lower_mm = self.spin_lower_edge.value()
        self._recalculate()

    def _recalculate(self):
        engine = SubseaMudmatTriplateEngine(self.params)
        report = engine.calculate()
        self.preview.update_data(self.params, report)

        bg = "#15803d" if report.status == "PASS" else "#b91c1c"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: white; padding: 6px; font-weight: bold; border-radius: 4px;")
        self.lbl_status.setText(f"{report.status} | Util: {report.overall_utilization:.3f} | Gov: {report.governing_mode}")

    def _on_apply(self):
        self.triplate_applied.emit({
            "component_type": "SUBSEA_MUDMAT_TRI_PLATE_1050",
            "macro_number": 1050,
            "params": self.params,
            "target_obj": self.target_obj
        })
        self.accept()
