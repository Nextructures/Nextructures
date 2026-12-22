"""
gui/dialogs/drilling_cantilever_mast_dialog.py

Interactive Tekla-Themed Dialog for Offshore Cantilever Drilling Mast & Substructure
(Tekla Structures Macro S83 / API Spec 4F / ISO 13624 / IADC / AISC 360 Parity).
Features live 2D CAD elevation canvas, dual heavy box girders extending past hull edge,
elevated drill floor substructure, 45m tapered drilling mast, traveling block hook load, and claw uplift.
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

from core.drilling_cantilever_mast_engine import (
    DrillingCantileverMastParameters, DrillingCantileverMastDesignReport,
    DrillingCantileverMastEngine, DrillingMastType
)


class DrillingCantileverMastPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Offshore Cantilever Drilling Mast & Substructure."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = DrillingCantileverMastParameters()
        self.report: Optional[DrillingCantileverMastDesignReport] = None
        self.setMinimumSize(540, 340)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: DrillingCantileverMastParameters, report: DrillingCantileverMastDesignReport):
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

        origin_x = 50.0
        deck_y = h - 60.0

        L_tot = self.params.cantilever_total_length_m
        L_reach = self.params.cantilever_reach_m
        L_rear = self.params.cantilever_rear_span_m
        H_total = (self.params.box_girder_depth_mm / 1000.0) + self.params.drill_floor_elevation_m + self.params.mast_height_m

        scale_x = (w - origin_x - 60.0) / max(25.0, L_tot + 2.0)
        scale_y = (deck_y - 45.0) / max(35.0, H_total * 0.95)
        scale = min(scale_x, scale_y)

        px_L_tot = L_tot * scale
        px_L_rear = L_rear * scale
        px_L_reach = L_reach * scale
        px_d_box = (self.params.box_girder_depth_mm / 1000.0) * scale

        # Vessel / Rig Hull Deck Line
        edge_x = origin_x + px_L_rear
        painter.setPen(QPen(QColor("#475569"), 3))
        painter.drawLine(int(origin_x - 20), int(deck_y), int(edge_x), int(deck_y))
        
        # Sea / Open Water below Cantilever Reach
        painter.setPen(QPen(QColor("#0369a1"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(edge_x), int(deck_y + 15), int(origin_x + px_L_tot + 30), int(deck_y + 15))

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(int(origin_x), int(deck_y + 18), "DRILLSHIP / RIG DECK")
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(int(edge_x + 15), int(deck_y + 30), "JACKET / SEA OUTREACH")

        # Rear Hold-Down Claws on Deck
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.drawRect(QRectF(origin_x + 5, deck_y - 12, 18, 12))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#ef4444"))
        painter.drawText(int(origin_x - 5), int(deck_y - 18), "HOLD-DOWN CLAW")

        # Heavy Cantilever Box Girders
        box_y = deck_y - px_d_box
        box_rect = QRectF(origin_x, box_y, px_L_tot, px_d_box)
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRect(box_rect)

        # Hull Transverse Edge Pivot Support
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.drawPolygon([
            QPointF(edge_x - 12, deck_y),
            QPointF(edge_x + 12, deck_y),
            QPointF(edge_x, deck_y - 10)
        ])

        # Substructure Rig Floor (Elevated above cantilever tip reach)
        sf_w = self.params.drill_floor_length_m * scale
        sf_h = self.params.drill_floor_elevation_m * scale
        sf_x = origin_x + px_L_tot - sf_w - 10.0
        sf_top_y = box_y - sf_h

        # Substructure braced legs
        painter.setBrush(QBrush(QColor(51, 65, 85, 200)))
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.drawRect(QRectF(sf_x, sf_top_y, sf_w, sf_h))
        # Cross diagonals inside substructure
        painter.drawLine(int(sf_x), int(sf_top_y), int(sf_x + sf_w), int(box_y))
        painter.drawLine(int(sf_x + sf_w), int(sf_top_y), int(sf_x), int(box_y))

        # Drill Floor Slab / Platform
        painter.fillRect(QRectF(sf_x - 8, sf_top_y - 4, sf_w + 16, 6), QColor("#f59e0b"))

        # Drilling Mast / Derrick (45m high lattice tower)
        mast_h = self.params.mast_height_m * scale
        base_spr = self.params.mast_base_spread_m * scale
        top_spr = self.params.mast_top_spread_m * scale

        mast_cen_x = sf_x + sf_w * 0.55
        mast_bot_left = QPointF(mast_cen_x - base_spr / 2.0, sf_top_y - 4)
        mast_bot_right = QPointF(mast_cen_x + base_spr / 2.0, sf_top_y - 4)
        mast_top_left = QPointF(mast_cen_x - top_spr / 2.0, sf_top_y - mast_h)
        mast_top_right = QPointF(mast_cen_x + top_spr / 2.0, sf_top_y - mast_h)

        # Draw Tapered Mast Legs
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawLine(mast_bot_left, mast_top_left)
        painter.drawLine(mast_bot_right, mast_top_right)

        # Mast Crown Block at Top
        crown_w = top_spr + 6.0
        painter.fillRect(QRectF(mast_cen_x - crown_w / 2.0, sf_top_y - mast_h - 6, crown_w, 6), QColor("#eab308"))

        # Mast Horizontal Bays & Cross Braces
        n_mast_bays = 6
        for b in range(1, n_mast_bays + 1):
            t = b / float(n_mast_bays)
            y_b = sf_top_y - 4 - t * mast_h
            lx = (1 - t) * mast_bot_left.x() + t * mast_top_left.x()
            rx = (1 - t) * mast_bot_right.x() + t * mast_top_right.x()
            painter.setPen(QPen(QColor("#0284c7"), 1))
            painter.drawLine(int(lx), int(y_b), int(rx), int(y_b))
            # Diagonals
            if b > 1:
                t_prev = (b - 1) / float(n_mast_bays)
                y_prev = sf_top_y - 4 - t_prev * mast_h
                lx_prev = (1 - t_prev) * mast_bot_left.x() + t_prev * mast_top_left.x()
                rx_prev = (1 - t_prev) * mast_bot_right.x() + t_prev * mast_top_right.x()
                painter.drawLine(int(lx_prev), int(y_prev), int(rx), int(y_b))
                painter.drawLine(int(rx_prev), int(y_prev), int(lx), int(y_b))

        # Well-Center Drill String & Hook Load Line
        painter.setPen(QPen(QColor("#ef4444"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(int(mast_cen_x), int(sf_top_y - mast_h), int(mast_cen_x), int(deck_y + 35))

        # Hook Load Vector Arrow
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#ef4444"))
        painter.drawText(int(mast_cen_x + 8), int(sf_top_y + 20), f"HOOK LOAD {self.params.rated_hook_load_tonnes:.0f} t")

        # Rear Hold-Down Claw Uplift Force Arrow
        if self.report:
            painter.setPen(QPen(QColor("#ef4444"), 2))
            painter.drawLine(int(origin_x + 14), int(deck_y), int(origin_x + 14), int(deck_y - 28))
            painter.drawText(int(origin_x - 10), int(deck_y - 32), f"Uplift {self.report.rear_hold_down_claw_uplift_kn:.0f} kN")

        # Dimension annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(edge_x + px_L_reach / 2.0 - 25), int(box_y - 8), f"Reach {L_reach:.1f} m")
        painter.drawText(int(mast_top_left.x() - 65), int(sf_top_y - mast_h / 2.0), f"Mast H = {self.params.mast_height_m:.0f} m")

        # Top Overlay Summary
        if self.report:
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            badge_color = QColor("#22c55e") if self.report.adequacy == "ADEQUATE" else QColor("#ef4444")
            painter.setPen(badge_color)
            painter.drawText(20, 25, f"STATUS: {self.report.adequacy} | Girder Bending Util: {self.report.girder_flexure_utilization:.2f} | Web Shear Util: {self.report.girder_shear_utilization:.2f}")
            painter.setFont(QFont("Segoe UI", 8))
            painter.setPen(QColor("#94a3b8"))
            painter.drawText(20, 42, f"Payload: {self.report.total_operating_payload_kn:.0f} kN | Overturning M: {self.report.overturning_moment_at_edge_knm:.0f} kNm | Tip Defl: {self.report.tip_deflection_mm:.1f} mm vs Allowable {self.report.allowable_deflection_mm:.1f} mm ({self.report.deflection_status})")


class DrillingCantileverMastDialog(QDialog):
    """Interactive CAD dialog for Tekla Macro S83 - Offshore Cantilever Drilling Mast & Substructure."""

    component_modified = Signal(dict)
    mast_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[DrillingCantileverMastParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Macro S83 - Offshore Cantilever Drilling Mast & Substructure")
        self.resize(860, 720)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; font-family: 'Segoe UI', Arial, sans-serif; }
            QLabel { color: #cbd5e1; font-size: 11px; }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #1e293b; color: #f8fafc; border: 1px solid #334155;
                border-radius: 4px; padding: 4px 6px; font-size: 11px;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {
                border: 1px solid #38bdf8;
            }
            QPushButton {
                background-color: #0284c7; color: white; border: none;
                border-radius: 4px; padding: 6px 14px; font-weight: bold; font-size: 11px;
            }
            QPushButton:hover { background-color: #0369a1; }
            QPushButton#btnClose { background-color: #334155; }
            QPushButton#btnClose:hover { background-color: #475569; }
        """)

        self.params = params or DrillingCantileverMastParameters()
        self.report = DrillingCantileverMastEngine.calculate_design(self.params)

        self._init_ui()
        self._load_params_to_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Header Banner
        header = QFrame()
        header.setStyleSheet("background-color: #1e293b; border-radius: 6px; padding: 6px;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(10, 6, 10, 6)
        lbl_title = QLabel("Tekla Structures Macro S83 - Offshore Cantilever Drilling Mast & Substructure")
        lbl_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #38bdf8;")
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        lbl_std = QLabel("API Spec 4F / ISO 13624 / IADC / AISC 360")
        lbl_std.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_layout.addWidget(lbl_std)
        main_layout.addWidget(header)

        # 2D Preview Widget
        self.preview_widget = DrillingCantileverMastPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=3)

        # Tab Widget for Parameters
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #334155; background: #0f172a; }
            QTabBar::tab { background: #1e293b; color: #94a3b8; padding: 6px 14px; margin-right: 2px; }
            QTabBar::tab:selected { background: #0284c7; color: #ffffff; font-weight: bold; }
        """)

        # Tab 1: Cantilever Outreach & Layout
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.addWidget(QLabel("Cantilever Reach past Hull (m):"), 0, 0)
        self.spn_reach = QDoubleSpinBox()
        self.spn_reach.setRange(5.0, 30.0)
        self.spn_reach.setSingleStep(1.0)
        l1.addWidget(self.spn_reach, 0, 1)

        l1.addWidget(QLabel("Total Cantilever Length (m):"), 0, 2)
        self.spn_total_len = QDoubleSpinBox()
        self.spn_total_len.setRange(15.0, 50.0)
        self.spn_total_len.setSingleStep(1.0)
        l1.addWidget(self.spn_total_len, 0, 3)

        l1.addWidget(QLabel("Beam Spacing C-to-C (m):"), 1, 0)
        self.spn_spacing = QDoubleSpinBox()
        self.spn_spacing.setRange(6.0, 20.0)
        self.spn_spacing.setSingleStep(0.5)
        l1.addWidget(self.spn_spacing, 1, 1)

        l1.addWidget(QLabel("Rear Hold-Down Span (m):"), 1, 2)
        self.spn_rear_span = QDoubleSpinBox()
        self.spn_rear_span.setRange(5.0, 25.0)
        self.spn_rear_span.setSingleStep(0.5)
        l1.addWidget(self.spn_rear_span, 1, 3)

        self.tabs.addTab(tab1, "Cantilever Outreach")

        # Tab 2: Welded Plate Box Girders
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.addWidget(QLabel("Box Girder Depth (mm):"), 0, 0)
        self.spn_box_depth = QDoubleSpinBox()
        self.spn_box_depth.setRange(1500.0, 6000.0)
        self.spn_box_depth.setSingleStep(100.0)
        l2.addWidget(self.spn_box_depth, 0, 1)

        l2.addWidget(QLabel("Flange Width (mm):"), 0, 2)
        self.spn_flg_w = QDoubleSpinBox()
        self.spn_flg_w.setRange(800.0, 3000.0)
        self.spn_flg_w.setSingleStep(50.0)
        l2.addWidget(self.spn_flg_w, 0, 3)

        l2.addWidget(QLabel("Flange Thickness (mm):"), 1, 0)
        self.spn_flg_thk = QDoubleSpinBox()
        self.spn_flg_thk.setRange(20.0, 120.0)
        self.spn_flg_thk.setSingleStep(5.0)
        l2.addWidget(self.spn_flg_thk, 1, 1)

        l2.addWidget(QLabel("Dual Web Thickness (mm):"), 1, 2)
        self.spn_web_thk = QDoubleSpinBox()
        self.spn_web_thk.setRange(12.0, 60.0)
        self.spn_web_thk.setSingleStep(2.0)
        l2.addWidget(self.spn_web_thk, 1, 3)

        l2.addWidget(QLabel("Steel Yield fy (MPa):"), 2, 0)
        self.spn_yield = QDoubleSpinBox()
        self.spn_yield.setRange(355.0, 690.0)
        self.spn_yield.setSingleStep(15.0)
        l2.addWidget(self.spn_yield, 2, 1)

        self.tabs.addTab(tab2, "Welded Box Girders")

        # Tab 3: Substructure & Drilling Mast
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.addWidget(QLabel("Drill Floor Width (m):"), 0, 0)
        self.spn_floor_w = QDoubleSpinBox()
        self.spn_floor_w.setRange(6.0, 20.0)
        l3.addWidget(self.spn_floor_w, 0, 1)

        l3.addWidget(QLabel("Drill Floor Length (m):"), 0, 2)
        self.spn_floor_l = QDoubleSpinBox()
        self.spn_floor_l.setRange(6.0, 20.0)
        l3.addWidget(self.spn_floor_l, 0, 3)

        l3.addWidget(QLabel("Floor Elevation (m):"), 1, 0)
        self.spn_elev = QDoubleSpinBox()
        self.spn_elev.setRange(4.0, 18.0)
        l3.addWidget(self.spn_elev, 1, 1)

        l3.addWidget(QLabel("Mast Height (m):"), 1, 2)
        self.spn_mast_h = QDoubleSpinBox()
        self.spn_mast_h.setRange(25.0, 65.0)
        l3.addWidget(self.spn_mast_h, 1, 3)

        l3.addWidget(QLabel("Mast Base Spread (m):"), 2, 0)
        self.spn_mast_base = QDoubleSpinBox()
        self.spn_mast_base.setRange(5.0, 15.0)
        l3.addWidget(self.spn_mast_base, 2, 1)

        l3.addWidget(QLabel("Mast Top Spread (m):"), 2, 2)
        self.spn_mast_top = QDoubleSpinBox()
        self.spn_mast_top.setRange(1.5, 5.0)
        l3.addWidget(self.spn_mast_top, 2, 3)

        self.tabs.addTab(tab3, "Substructure & Mast")

        # Tab 4: API Spec 4F Operations
        tab4 = QWidget()
        l4 = QGridLayout(tab4)
        l4.addWidget(QLabel("Rated Hook Load (tonnes):"), 0, 0)
        self.spn_hook = QDoubleSpinBox()
        self.spn_hook.setRange(100.0, 1200.0)
        self.spn_hook.setSingleStep(50.0)
        l4.addWidget(self.spn_hook, 0, 1)

        l4.addWidget(QLabel("Setback Pipe Load (tonnes):"), 0, 2)
        self.spn_setback = QDoubleSpinBox()
        self.spn_setback.setRange(50.0, 600.0)
        self.spn_setback.setSingleStep(25.0)
        l4.addWidget(self.spn_setback, 0, 3)

        l4.addWidget(QLabel("Substructure Tare (tonnes):"), 1, 0)
        self.spn_tare = QDoubleSpinBox()
        self.spn_tare.setRange(100.0, 800.0)
        self.spn_tare.setSingleStep(20.0)
        l4.addWidget(self.spn_tare, 1, 1)

        l4.addWidget(QLabel("Operating Wind Speed (m/s):"), 1, 2)
        self.spn_wind = QDoubleSpinBox()
        self.spn_wind.setRange(10.0, 65.0)
        self.spn_wind.setSingleStep(5.0)
        l4.addWidget(self.spn_wind, 1, 3)

        self.tabs.addTab(tab4, "Drilling Operations")

        main_layout.addWidget(self.tabs, stretch=2)

        # Calculation Summary Results Box
        grp_results = QGroupBox("API Spec 4F & AISC 360 Drilling Cantilever Structural Verification")
        grp_results.setStyleSheet("QGroupBox { font-weight: bold; color: #38bdf8; border: 1px solid #334155; margin-top: 6px; padding-top: 10px; }")
        res_layout = QVBoxLayout(grp_results)

        self.lbl_results = QLabel()
        self.lbl_results.setFont(QFont("Consolas", 9))
        self.lbl_results.setStyleSheet("color: #e2e8f0; background: #020617; padding: 8px; border-radius: 4px;")
        res_layout.addWidget(self.lbl_results)

        self.lbl_status = QLabel()
        self.lbl_status.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        res_layout.addWidget(self.lbl_status)

        main_layout.addWidget(grp_results)

        # Dialog Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply")
        self.btn_modify = QPushButton("Modify")
        self.btn_get = QPushButton("Get")
        self.btn_close = QPushButton("Close")
        self.btn_close.setObjectName("btnClose")

        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_modify)
        btn_layout.addWidget(self.btn_get)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

        # Connect signals
        self.btn_close.clicked.connect(self.reject)
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_modify.clicked.connect(self._on_modify)
        self.btn_get.clicked.connect(self._load_params_to_ui)

        self.spn_reach.valueChanged.connect(self._recalculate)
        self.spn_total_len.valueChanged.connect(self._recalculate)
        self.spn_spacing.valueChanged.connect(self._recalculate)
        self.spn_rear_span.valueChanged.connect(self._recalculate)
        self.spn_box_depth.valueChanged.connect(self._recalculate)
        self.spn_flg_w.valueChanged.connect(self._recalculate)
        self.spn_flg_thk.valueChanged.connect(self._recalculate)
        self.spn_web_thk.valueChanged.connect(self._recalculate)
        self.spn_yield.valueChanged.connect(self._recalculate)
        self.spn_floor_w.valueChanged.connect(self._recalculate)
        self.spn_floor_l.valueChanged.connect(self._recalculate)
        self.spn_elev.valueChanged.connect(self._recalculate)
        self.spn_mast_h.valueChanged.connect(self._recalculate)
        self.spn_mast_base.valueChanged.connect(self._recalculate)
        self.spn_mast_top.valueChanged.connect(self._recalculate)
        self.spn_hook.valueChanged.connect(self._recalculate)
        self.spn_setback.valueChanged.connect(self._recalculate)
        self.spn_tare.valueChanged.connect(self._recalculate)
        self.spn_wind.valueChanged.connect(self._recalculate)

    def _load_params_to_ui(self):
        p = self.params
        self.spn_reach.setValue(p.cantilever_reach_m)
        self.spn_total_len.setValue(p.cantilever_total_length_m)
        self.spn_spacing.setValue(p.cantilever_beam_spacing_m)
        self.spn_rear_span.setValue(p.cantilever_rear_span_m)
        self.spn_box_depth.setValue(p.box_girder_depth_mm)
        self.spn_flg_w.setValue(p.box_girder_flange_w_mm)
        self.spn_flg_thk.setValue(p.box_girder_flange_thk_mm)
        self.spn_web_thk.setValue(p.box_girder_web_thk_mm)
        self.spn_yield.setValue(p.yield_strength_mpa)
        self.spn_floor_w.setValue(p.drill_floor_width_m)
        self.spn_floor_l.setValue(p.drill_floor_length_m)
        self.spn_elev.setValue(p.drill_floor_elevation_m)
        self.spn_mast_h.setValue(p.mast_height_m)
        self.spn_mast_base.setValue(p.mast_base_spread_m)
        self.spn_mast_top.setValue(p.mast_top_spread_m)
        self.spn_hook.setValue(p.rated_hook_load_tonnes)
        self.spn_setback.setValue(p.setback_capacity_tonnes)
        self.spn_tare.setValue(p.substructure_tare_tonnes)
        self.spn_wind.setValue(p.operating_wind_speed_ms)

    def _read_params_from_ui(self) -> DrillingCantileverMastParameters:
        return DrillingCantileverMastParameters(
            cantilever_reach_m=self.spn_reach.value(),
            cantilever_total_length_m=self.spn_total_len.value(),
            cantilever_beam_spacing_m=self.spn_spacing.value(),
            cantilever_rear_span_m=self.spn_rear_span.value(),
            box_girder_depth_mm=self.spn_box_depth.value(),
            box_girder_flange_w_mm=self.spn_flg_w.value(),
            box_girder_flange_thk_mm=self.spn_flg_thk.value(),
            box_girder_web_thk_mm=self.spn_web_thk.value(),
            yield_strength_mpa=self.spn_yield.value(),
            drill_floor_width_m=self.spn_floor_w.value(),
            drill_floor_length_m=self.spn_floor_l.value(),
            drill_floor_elevation_m=self.spn_elev.value(),
            mast_height_m=self.spn_mast_h.value(),
            mast_base_spread_m=self.spn_mast_base.value(),
            mast_top_spread_m=self.spn_mast_top.value(),
            rated_hook_load_tonnes=self.spn_hook.value(),
            setback_capacity_tonnes=self.spn_setback.value(),
            substructure_tare_tonnes=self.spn_tare.value(),
            operating_wind_speed_ms=self.spn_wind.value()
        )

    def _recalculate(self):
        self.params = self._read_params_from_ui()
        self.report = DrillingCantileverMastEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        res_txt = (
            f"=== API SPEC 4F DRILLING CANTILEVER VERIFICATION ===\n"
            f"Cantilever Outreach:Reach = {self.params.cantilever_reach_m:.1f} m | Total L = {self.params.cantilever_total_length_m:.1f} m | Rear Hold-Down Span = {self.params.cantilever_rear_span_m:.1f} m\n"
            f"Drilling Loads:     Hook Load = {self.params.rated_hook_load_tonnes:.0f} t (1,000,000 lbs) | Setback = {self.params.setback_capacity_tonnes:.0f} t | Total Payload = {self.report.total_operating_payload_kn:.0f} kN\n"
            f"Overturning Moment: M_edge = {self.report.overturning_moment_at_edge_knm:.0f} kNm | Hold-Down Uplift: {self.report.rear_hold_down_claw_uplift_kn:.0f} kN\n"
            f"Box Girder Flexure: \u03c3_b = {self.report.girder_bending_stress_mpa:.1f} MPa vs Allowable {self.report.girder_allowable_bending_mpa:.1f} MPa (util={self.report.girder_flexure_utilization:.2f})\n"
            f"Box Girder Shear:   \u03c4_v = {self.report.girder_web_shear_stress_mpa:.1f} MPa (util={self.report.girder_shear_utilization:.2f})\n"
            f"Tip Outreach Sag:   Deflection = {self.report.tip_deflection_mm:.1f} mm vs Allowable {self.report.allowable_deflection_mm:.1f} mm ({self.report.deflection_status})\n"
            f"OVERALL STATUS:     {self.report.adequacy}\n"
        )
        self.lbl_results.setText(res_txt)
        status_color = "#22c55e" if self.report.adequacy == "ADEQUATE" else "#ef4444"
        self.lbl_status.setStyleSheet(f"color: {status_color};")
        self.lbl_status.setText(f"Status: {self.report.adequacy} | Flexure Util: {self.report.girder_flexure_utilization:.2f} | Shear Util: {self.report.girder_shear_utilization:.2f}")

    def _on_modify(self):
        self._recalculate()
        data = {"type": "DRILLING_CANTILEVER_MAST_S83", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.mast_applied.emit(data)

    def _on_apply(self):
        self._recalculate()
        data = {"type": "DRILLING_CANTILEVER_MAST_S83", "params": self.params, "report": self.report}
        self.component_modified.emit(data)
        self.mast_applied.emit(data)
