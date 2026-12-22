"""
gui/dialogs/offshore_drilling_rotary_table_substructure_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Offshore Drilling Floor Rotary Table Substructure & Setback Truss
(Tekla Component S69).
Shortcut: Ctrl+Alt+6.
"""

import math
from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.offshore_drilling_rotary_table_substructure_engine import (
    OffshoreDrillingRotaryTableSubstructureParameters, OffshoreDrillingRotaryTableSubstructureReport,
    OffshoreDrillingRotaryTableSubstructureEngine, DrillFloorSubstructureType
)


class OffshoreDrillingRotaryTableSubstructurePreviewWidget(QFrame):
    """Live 2D CAD plan/elevation preview canvas for Offshore Drilling Rotary Substructure S69."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(440, 270)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = OffshoreDrillingRotaryTableSubstructureParameters()
        self.engine = OffshoreDrillingRotaryTableSubstructureEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: OffshoreDrillingRotaryTableSubstructureParameters, report: OffshoreDrillingRotaryTableSubstructureReport):
        self.params = params
        self.report = report
        self.update()

    def update_data(self, params: OffshoreDrillingRotaryTableSubstructureParameters, report: OffshoreDrillingRotaryTableSubstructureReport):
        self.set_data(params, report)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Drill floor industrial dark background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.48
        cy = h * 0.50

        # Drafting grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 12000.0, h / 12000.0)

        # 1. Primary Twin Rotary Table Box Girders (Longitudinal Beams)
        girder_len_px = max(110.0, min(260.0, self.params.rotary_girder_span_mm * scale))
        girder_w_px = max(14.0, min(36.0, self.params.rotary_girder_width_mm * scale))
        girder_spacing_px = max(38.0, min(75.0, (self.params.master_bushing_seat_od_mm + 400.0) * scale))

        half_len = girder_len_px * 0.5
        y_top = cy - girder_spacing_px * 0.5 - girder_w_px
        y_bot = cy + girder_spacing_px * 0.5

        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        # Top rotary box girder
        painter.drawRect(QRectF(cx - half_len, y_top, girder_len_px, girder_w_px))
        # Bottom rotary box girder
        painter.drawRect(QRectF(cx - half_len, y_bot, girder_len_px, girder_w_px))

        # 2. Transverse Setback Beams (Drill pipe racking deck)
        setback_x_start = cx + 25.0
        setback_w = half_len - 25.0
        painter.setPen(QPen(QColor("#f59e0b"), 1, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor(245, 158, 11, 25)))
        painter.drawRect(QRectF(setback_x_start, y_top + girder_w_px, setback_w, girder_spacing_px))

        # Racking floor cross-hatching
        painter.setPen(QPen(QColor("#d97706"), 1, Qt.PenStyle.DotLine))
        for xs in range(int(setback_x_start + 15), int(cx + half_len - 5), 20):
            painter.drawLine(QPointF(xs, y_top + girder_w_px), QPointF(xs, y_bot))

        # 3. Center Rotary Table Well Opening & Master Bushing Seat
        well_dia_px = max(26.0, min(60.0, self.params.master_bushing_seat_od_mm * scale))
        bore_dia_px = max(18.0, min(45.0, self.params.rotary_table_opening_dia_mm * scale))

        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor("#c2410c")))
        painter.drawEllipse(QPointF(cx - 30.0, cy), well_dia_px * 0.5, well_dia_px * 0.5)

        # Center bore opening (drill string axis)
        painter.setPen(QPen(QColor("#f8fafc"), 2))
        painter.setBrush(QBrush(QColor("#020617")))
        painter.drawEllipse(QPointF(cx - 30.0, cy), bore_dia_px * 0.5, bore_dia_px * 0.5)

        # 4. Mousehole & Rathole Sleeves
        mh_dia_px = max(6.0, min(14.0, self.params.mousehole_dia_mm * scale))
        painter.setPen(QPen(QColor("#a855f7"), 2))
        painter.setBrush(QBrush(QColor("#6b21a8")))
        # Mousehole (near rotary well)
        painter.drawEllipse(QPointF(cx + 8.0, cy - 14.0), mh_dia_px * 0.5, mh_dia_px * 0.5)
        # Rathole
        painter.drawEllipse(QPointF(cx + 8.0, cy + 14.0), mh_dia_px * 0.5, mh_dia_px * 0.5)

        # 5. Heavy Knee Braces (Diagonal struts at girder ends)
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.drawLine(QPointF(cx - half_len, y_top), QPointF(cx - half_len + 35, y_top + girder_w_px + 12))
        painter.drawLine(QPointF(cx - half_len, y_bot + girder_w_px), QPointF(cx - half_len + 35, y_bot - 12))
        painter.drawLine(QPointF(cx + half_len, y_top), QPointF(cx + half_len - 35, y_top + girder_w_px + 12))
        painter.drawLine(QPointF(cx + half_len, y_bot + girder_w_px), QPointF(cx + half_len - 35, y_bot - 12))

        # 6. Rotary Hook Load & Drilling Torque Annotations
        rotary_cx = cx - 30.0
        painter.setPen(QPen(QColor("#ef4444"), 2))
        # Dynamic Hook Load Downward Indicator
        painter.drawLine(QPointF(rotary_cx, cy - 25), QPointF(rotary_cx, cy - 5))
        painter.drawLine(QPointF(rotary_cx, cy - 5), QPointF(rotary_cx - 4, cy - 10))
        painter.drawLine(QPointF(rotary_cx, cy - 5), QPointF(rotary_cx + 4, cy - 10))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "OFFSHORE DRILLING ROTARY SUBSTRUCTURE (S69)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Twin Rotary Box Girders {self.params.rotary_girder_span_mm/1000:.1f}m Span | \u00d8{self.params.rotary_table_opening_dia_mm:.0f}mm Well Bore | Setback {self.params.setback_area_m2:.0f} m\u00b2")
        painter.drawText(12, 54, f"Hook Load: {self.params.rotary_hook_capacity_tonnes:.0f} t | Girder Flex Util: {self.report.rotary_flexure_utilization:.2f} | Knee Brace Util: {self.report.knee_brace_buckling_utilization:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class OffshoreDrillingRotaryTableSubstructureDialog(QDialog):
    """Tekla Structures Dialog for Offshore Drilling Rotary Table Substructure (Component S69)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    rotary_substructure_applied = Signal(object)

    def __init__(self, params: Optional[OffshoreDrillingRotaryTableSubstructureParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or OffshoreDrillingRotaryTableSubstructureParameters()
        self.setWindowTitle("Offshore Drilling Rotary Table Substructure (S69) [Ctrl+Alt+6]")
        self.resize(890, 640)
        self.setStyleSheet("""
            QDialog { background-color: #1e293b; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #0f172a; }
            QTabBar::tab { background-color: #1e293b; color: #94a3b8; padding: 8px 16px; border: 1px solid #334155; }
            QTabBar::tab:selected { background-color: #0f172a; color: #38bdf8; font-weight: bold; }
            QGroupBox { border: 1px solid #334155; border-radius: 4px; margin-top: 10px; font-weight: bold; color: #38bdf8; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 4px; }
            QLabel { color: #f8fafc; font-size: 11px; }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f172a; border: 1px solid #334155; color: #f8fafc;
                border-radius: 3px; padding: 3px 6px; font-size: 11px;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
            QPushButton {
                background-color: #0284c7; color: white; border-radius: 4px;
                padding: 6px 14px; font-weight: bold; font-size: 11px;
            }
            QPushButton:hover { background-color: #0369a1; }
            QPushButton#secondaryBtn { background-color: #334155; }
            QPushButton#secondaryBtn:hover { background-color: #475569; }
        """)

        self._build_ui()
        self._recalculate()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 2D Live Preview Canvas
        self.preview_widget = OffshoreDrillingRotaryTableSubstructurePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Primary Rotary Box Girders
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Girder Clear Span (mm):"), 0, 0)
        self.spin_span = QDoubleSpinBox()
        self.spin_span.setRange(5000.0, 15000.0)
        self.spin_span.setValue(self.params.rotary_girder_span_mm)
        self.spin_span.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_span, 0, 1)

        l1.addWidget(QLabel("Girder Width (mm):"), 0, 2)
        self.spin_g_w = QDoubleSpinBox()
        self.spin_g_w.setRange(750.0, 2500.0)
        self.spin_g_w.setValue(self.params.rotary_girder_width_mm)
        self.spin_g_w.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_g_w, 0, 3)

        l1.addWidget(QLabel("Girder Depth (mm):"), 1, 0)
        self.spin_g_d = QDoubleSpinBox()
        self.spin_g_d.setRange(1200.0, 3500.0)
        self.spin_g_d.setValue(self.params.rotary_girder_depth_mm)
        self.spin_g_d.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_g_d, 1, 1)

        l1.addWidget(QLabel("Girder Wall Thk (mm):"), 1, 2)
        self.spin_g_thk = QDoubleSpinBox()
        self.spin_g_thk.setRange(20.0, 90.0)
        self.spin_g_thk.setValue(self.params.rotary_girder_wall_thk_mm)
        self.spin_g_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_g_thk, 1, 3)

        self.tabs.addTab(tab1, "Primary Rotary Box Girders")

        # Tab 2: Rotary Well & Setback Floor
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Substructure Type:"), 0, 0)
        self.combo_type = QComboBox()
        self.combo_type.addItems([t.value for t in DrillFloorSubstructureType])
        self.combo_type.setCurrentText(self.params.substructure_type.value)
        self.combo_type.currentTextChanged.connect(self._on_param_change)
        l2.addWidget(self.combo_type, 0, 1)

        l2.addWidget(QLabel("Rotary Bore Opening Dia (mm):"), 0, 2)
        self.spin_well_dia = QDoubleSpinBox()
        self.spin_well_dia.setRange(1000.0, 2200.0)
        self.spin_well_dia.setValue(self.params.rotary_table_opening_dia_mm)
        self.spin_well_dia.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_well_dia, 0, 3)

        l2.addWidget(QLabel("Master Bushing Seat OD (mm):"), 1, 0)
        self.spin_seat_od = QDoubleSpinBox()
        self.spin_seat_od.setRange(1200.0, 2600.0)
        self.spin_seat_od.setValue(self.params.master_bushing_seat_od_mm)
        self.spin_seat_od.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_seat_od, 1, 1)

        l2.addWidget(QLabel("Well Collar Thk (mm):"), 1, 2)
        self.spin_collar_t = QDoubleSpinBox()
        self.spin_collar_t.setRange(25.0, 100.0)
        self.spin_collar_t.setValue(self.params.well_collar_thk_mm)
        self.spin_collar_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_collar_t, 1, 3)

        l2.addWidget(QLabel("Setback Area (m\u00b2):"), 2, 0)
        self.spin_sb_area = QDoubleSpinBox()
        self.spin_sb_area.setRange(20.0, 100.0)
        self.spin_sb_area.setValue(self.params.setback_area_m2)
        self.spin_sb_area.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_sb_area, 2, 1)

        l2.addWidget(QLabel("Floor Wear Plate Thk (mm):"), 2, 2)
        self.spin_wear_t = QDoubleSpinBox()
        self.spin_wear_t.setRange(10.0, 40.0)
        self.spin_wear_t.setValue(self.params.wear_plate_thk_mm)
        self.spin_wear_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_wear_t, 2, 3)

        self.tabs.addTab(tab2, "Rotary Well & Setback Floor")

        # Tab 3: Knee Braces & Hook Loads
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Knee Brace Pipe OD (mm):"), 0, 0)
        self.spin_brace_od = QDoubleSpinBox()
        self.spin_brace_od.setRange(300.0, 800.0)
        self.spin_brace_od.setValue(self.params.knee_brace_od_mm)
        self.spin_brace_od.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_brace_od, 0, 1)

        l3.addWidget(QLabel("Knee Brace Pipe WT (mm):"), 0, 2)
        self.spin_brace_wt = QDoubleSpinBox()
        self.spin_brace_wt.setRange(14.0, 50.0)
        self.spin_brace_wt.setValue(self.params.knee_brace_wt_mm)
        self.spin_brace_wt.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_brace_wt, 0, 3)

        l3.addWidget(QLabel("Mousehole Sleeve Dia (mm):"), 1, 0)
        self.spin_mh_dia = QDoubleSpinBox()
        self.spin_mh_dia.setRange(200.0, 600.0)
        self.spin_mh_dia.setValue(self.params.mousehole_dia_mm)
        self.spin_mh_dia.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_mh_dia, 1, 1)

        l3.addWidget(QLabel("Rotary Hook Capacity (t):"), 1, 2)
        self.spin_hook_cap = QDoubleSpinBox()
        self.spin_hook_cap.setRange(400.0, 2500.0)
        self.spin_hook_cap.setValue(self.params.rotary_hook_capacity_tonnes)
        self.spin_hook_cap.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_hook_cap, 1, 3)

        l3.addWidget(QLabel("Setback Capacity (t):"), 2, 0)
        self.spin_sb_cap = QDoubleSpinBox()
        self.spin_sb_cap.setRange(300.0, 1800.0)
        self.spin_sb_cap.setValue(self.params.setback_capacity_tonnes)
        self.spin_sb_cap.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_sb_cap, 2, 1)

        l3.addWidget(QLabel("Drilling Torque (kNm):"), 2, 2)
        self.spin_torque = QDoubleSpinBox()
        self.spin_torque.setRange(30.0, 300.0)
        self.spin_torque.setValue(self.params.drilling_torque_knm)
        self.spin_torque.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_torque, 2, 3)

        self.tabs.addTab(tab3, "Braces & Hook/Torque Ratings")

        # Bottom Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_create = QPushButton("Create Elements (3D)")
        self.btn_create.clicked.connect(self._on_create_clicked)
        btn_layout.addWidget(self.btn_create)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.setObjectName("secondaryBtn")
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

    def _on_param_change(self):
        self.params.rotary_girder_span_mm = self.spin_span.value()
        self.params.rotary_girder_width_mm = self.spin_g_w.value()
        self.params.rotary_girder_depth_mm = self.spin_g_d.value()
        self.params.rotary_girder_wall_thk_mm = self.spin_g_thk.value()
        self.params.substructure_type = DrillFloorSubstructureType(self.combo_type.currentText())
        self.params.rotary_table_opening_dia_mm = self.spin_well_dia.value()
        self.params.master_bushing_seat_od_mm = self.spin_seat_od.value()
        self.params.well_collar_thk_mm = self.spin_collar_t.value()
        self.params.setback_area_m2 = self.spin_sb_area.value()
        self.params.wear_plate_thk_mm = self.spin_wear_t.value()
        self.params.knee_brace_od_mm = self.spin_brace_od.value()
        self.params.knee_brace_wt_mm = self.spin_brace_wt.value()
        self.params.mousehole_dia_mm = self.spin_mh_dia.value()
        self.params.rotary_hook_capacity_tonnes = self.spin_hook_cap.value()
        self.params.setback_capacity_tonnes = self.spin_sb_cap.value()
        self.params.drilling_torque_knm = self.spin_torque.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreDrillingRotaryTableSubstructureEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.rotary_substructure_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.rotary_substructure_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked

