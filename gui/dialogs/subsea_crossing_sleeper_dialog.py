"""
gui/dialogs/subsea_crossing_sleeper_dialog.py

Tekla Structures Style Interactive CAD Dialog for Subsea Pipeline Crossing Bridge
Sleeper & Separation Mattress (Component 1073).
Compliant with DNV-ST-F101 / ISO 13628-15 / API RP 2RD.
"""

from __future__ import annotations
import math
from typing import Optional, Dict, Any

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath
)
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QDoubleSpinBox, QSpinBox, QComboBox,
    QTabWidget, QGroupBox
)

from core.subsea_crossing_sleeper_engine import (
    SubseaCrossingSleeperParameters, SubseaCrossingSleeperDesignReport,
    SubseaCrossingSleeperEngine, SleeperMaterialType, SeparationCushionType
)


class SubseaCrossingSleeperPreviewWidget(QWidget):
    """Interactive 2D CAD cross-section & elevation preview for Subsea Crossing Sleeper (1073)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(480, 280)
        self.setStyleSheet("background-color: #0d1117; border-radius: 4px;")
        self.params = SubseaCrossingSleeperParameters()
        self.report = SubseaCrossingSleeperEngine.calculate_design(self.params)

    def update_data(self, params: SubseaCrossingSleeperParameters, report: SubseaCrossingSleeperDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h * 0.58

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 14.0, h / 4.8)

        # Seabed line
        seabed_y = cy + 20.0
        painter.setPen(QPen(QColor("#78716c"), 2, Qt.PenStyle.DashLine))
        painter.drawLine(10, int(seabed_y), w - 10, int(seabed_y))

        L_tot = self.params.bridge_total_length_m * scale
        L_span = self.params.clear_span_length_m * scale
        H_tot = self.params.bridge_height_m * scale
        d_lower = (self.params.existing_pipe_od_mm / 1000.0) * scale
        d_upper = (self.params.crossing_pipe_od_mm / 1000.0) * scale

        # 1. Anti-Scour Mud Skirts
        skirt_d = (self.params.mudmat_skirt_depth_mm / 1000.0) * scale
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawLine(int(cx - L_tot / 2.0), int(seabed_y), int(cx - L_tot / 2.0), int(seabed_y + skirt_d))
        painter.drawLine(int(cx + L_tot / 2.0), int(seabed_y), int(cx + L_tot / 2.0), int(seabed_y + skirt_d))

        # 2. Sleeper Abutments (Left & Right)
        abut_w = (L_tot - L_span) / 2.0
        arch_col = QColor("#94a3b8") if self.params.sleeper_material == SleeperMaterialType.REINFORCED_CONCRETE else QColor("#38bdf8")
        painter.setPen(QPen(arch_col, 2))
        painter.setBrush(QBrush(QColor(arch_col.red(), arch_col.green(), arch_col.blue(), 50)))

        # Left Abutment
        painter.drawRect(QRectF(cx - L_tot / 2.0, seabed_y - H_tot, abut_w, H_tot))
        # Right Abutment
        painter.drawRect(QRectF(cx + L_span / 2.0, seabed_y - H_tot, abut_w, H_tot))

        # 3. Center Arch Bridge Deck
        deck_thk = 0.45 * scale
        deck_rect = QRectF(cx - L_span / 2.0, seabed_y - H_tot, L_span, deck_thk)
        painter.drawRect(deck_rect)

        # 4. Existing Lower Pipeline (Resting on seabed through center span opening)
        lower_x = cx
        lower_y = seabed_y - d_lower / 2.0 - 2.0
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(QBrush(QColor(234, 179, 8, 80)))
        painter.drawEllipse(QPointF(lower_x, lower_y), d_lower / 2.0, d_lower / 2.0)

        # 5. Polyurethane Cradle Saddle
        saddle_h = 0.15 * scale
        saddle_w = d_upper * 1.8
        painter.setPen(QPen(QColor("#06b6d4"), 2))
        painter.setBrush(QBrush(QColor(6, 182, 212, 120)))
        painter.drawRect(QRectF(cx - saddle_w / 2.0, seabed_y - H_tot - saddle_h, saddle_w, saddle_h))

        # 6. Upper Crossing Pipeline (Crossing overhead on saddle)
        upper_x = cx
        upper_y = seabed_y - H_tot - saddle_h - d_upper / 2.0
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor(249, 115, 22, 100)))
        painter.drawEllipse(QPointF(upper_x, upper_y), d_upper / 2.0, d_upper / 2.0)

        # 7. Lateral Red Guide Horn Posts
        painter.setPen(QPen(QColor("#ef4444"), 2))
        for sign in [-1, 1]:
            hx = cx + sign * (saddle_w / 2.0 + 8.0)
            painter.drawLine(int(hx), int(seabed_y - H_tot), int(hx), int(upper_y - d_upper / 2.0 - 10.0))

        # 8. Vertical Separation Clearance Dimension Line
        gap_bot = lower_y - d_lower / 2.0
        gap_top = upper_y + d_upper / 2.0
        dim_x = cx + d_lower * 1.2
        painter.setPen(QPen(QColor("#22c55e"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(dim_x), int(gap_bot), int(dim_x), int(gap_top))

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#22c55e")))
        painter.drawText(int(dim_x + 6), int((gap_bot + gap_top) / 2.0 + 4), f"\u0394 = {self.params.vertical_separation_clearance_mm:.0f} mm")

        # Text Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8")))
        painter.drawText(15, 22, "Tekla Component 1073: Subsea Pipeline Crossing Bridge Sleeper")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(15, 40, f"Span: {self.params.clear_span_length_m:.1f}m | Total L: {self.params.bridge_total_length_m:.1f}m | H: {self.params.bridge_height_m:.1f}m | {self.params.sleeper_material.value}")
        painter.drawText(15, 56, f"Lower: \u00d8{int(self.params.existing_pipe_od_mm)}mm | Upper: \u00d8{int(self.params.crossing_pipe_od_mm)}mm | Soil Su: {self.params.seabed_undrained_shear_su_kpa:.0f} kPa")

        # Status Badge
        badge_col = QColor("#22c55e") if self.report.adequacy == "ADEQUATE" else QColor("#ef4444")
        painter.setPen(QPen(badge_col, 2))
        painter.setBrush(QBrush(QColor(badge_col.red(), badge_col.green(), badge_col.blue(), 40)))
        painter.drawRoundedRect(QRectF(w - 180, 12, 165, 55), 4, 4)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(badge_col))
        painter.drawText(w - 170, 32, f"STATUS: {self.report.adequacy}")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#f8fafc")))
        painter.drawText(w - 170, 50, f"Mudmat Util: {self.report.soil_bearing_utilization:.2f}")
        painter.drawText(w - 170, 62, f"Sliding FOS: {self.report.sliding_factor_of_safety:.2f}")


class SubseaCrossingSleeperDialog(QDialog):
    """Tekla Structures Dialog for Subsea Pipeline Crossing Bridge Sleeper (Component 1073)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, params: Optional[SubseaCrossingSleeperParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or SubseaCrossingSleeperParameters()
        self.setWindowTitle("Subsea Pipeline Crossing Bridge Sleeper & Mattress (1073)")
        self.resize(880, 620)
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
            QLineEdit:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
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

        # Live Canvas
        self.preview_widget = SubseaCrossingSleeperPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Bridge Spanning & Structure
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Sleeper Material:"), 0, 0)
        self.combo_mat = QComboBox()
        self.combo_mat.addItems(["REINFORCED_CONCRETE", "FABRICATED_STEEL_BRIDGE"])
        self.combo_mat.setCurrentText(self.params.sleeper_material.value)
        self.combo_mat.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_mat, 0, 1)

        l1.addWidget(QLabel("Cushion Type:"), 0, 2)
        self.combo_cushion = QComboBox()
        self.combo_cushion.addItems(["POLYURETHANE_SADDLE", "NEOPRENE_ELASTOMERIC_PAD"])
        self.combo_cushion.setCurrentText(self.params.cushion_type.value)
        self.combo_cushion.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_cushion, 0, 3)

        l1.addWidget(QLabel("Clear Span Length (m):"), 1, 0)
        self.spin_span = QDoubleSpinBox()
        self.spin_span.setRange(2.0, 12.0)
        self.spin_span.setValue(self.params.clear_span_length_m)
        self.spin_span.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_span, 1, 1)

        l1.addWidget(QLabel("Total Length (m):"), 1, 2)
        self.spin_tot_len = QDoubleSpinBox()
        self.spin_tot_len.setRange(6.0, 30.0)
        self.spin_tot_len.setValue(self.params.bridge_total_length_m)
        self.spin_tot_len.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_tot_len, 1, 3)

        l1.addWidget(QLabel("Bridge Width (m):"), 2, 0)
        self.spin_wid = QDoubleSpinBox()
        self.spin_wid.setRange(2.0, 10.0)
        self.spin_wid.setValue(self.params.bridge_width_m)
        self.spin_wid.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_wid, 2, 1)

        l1.addWidget(QLabel("Bridge Height (m):"), 2, 2)
        self.spin_h = QDoubleSpinBox()
        self.spin_h.setRange(1.2, 5.0)
        self.spin_h.setValue(self.params.bridge_height_m)
        self.spin_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_h, 2, 3)

        self.tabs.addTab(tab1, "Bridge Structure & Spanning")

        # Tab 2: Pipelines & Clearance
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Lower Pipe OD (mm):"), 0, 0)
        self.spin_lower_dia = QDoubleSpinBox()
        self.spin_lower_dia.setRange(150.0, 1400.0)
        self.spin_lower_dia.setValue(self.params.existing_pipe_od_mm)
        self.spin_lower_dia.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_lower_dia, 0, 1)

        l2.addWidget(QLabel("Upper Pipe OD (mm):"), 0, 2)
        self.spin_upper_dia = QDoubleSpinBox()
        self.spin_upper_dia.setRange(100.0, 1200.0)
        self.spin_upper_dia.setValue(self.params.crossing_pipe_od_mm)
        self.spin_upper_dia.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_upper_dia, 0, 3)

        l2.addWidget(QLabel("Separation Gap (mm):"), 1, 0)
        self.spin_gap = QDoubleSpinBox()
        self.spin_gap.setRange(200.0, 1500.0)
        self.spin_gap.setValue(self.params.vertical_separation_clearance_mm)
        self.spin_gap.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_gap, 1, 1)

        l2.addWidget(QLabel("Pipe Downward Load (kN):"), 1, 2)
        self.spin_load = QDoubleSpinBox()
        self.spin_load.setRange(50.0, 2000.0)
        self.spin_load.setValue(self.params.crossing_pipe_vertical_load_kn)
        self.spin_load.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_load, 1, 3)

        self.tabs.addTab(tab2, "Pipelines & Clearance")

        # Tab 3: Seabed Geotechnical & Weights
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Soil Bearing Allow. (kPa):"), 0, 0)
        self.spin_bearing = QDoubleSpinBox()
        self.spin_bearing.setRange(20.0, 300.0)
        self.spin_bearing.setValue(self.params.seabed_allowable_bearing_kpa)
        self.spin_bearing.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_bearing, 0, 1)

        l3.addWidget(QLabel("Mud Skirt Depth (mm):"), 0, 2)
        self.spin_skirt = QDoubleSpinBox()
        self.spin_skirt.setRange(100.0, 1200.0)
        self.spin_skirt.setValue(self.params.mudmat_skirt_depth_mm)
        self.spin_skirt.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_skirt, 0, 3)

        l3.addWidget(QLabel("Soil Su (kPa):"), 1, 0)
        self.spin_su = QDoubleSpinBox()
        self.spin_su.setRange(5.0, 100.0)
        self.spin_su.setValue(self.params.seabed_undrained_shear_su_kpa)
        self.spin_su.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_su, 1, 1)

        l3.addWidget(QLabel("Dry Mass (t):"), 1, 2)
        self.spin_mass = QDoubleSpinBox()
        self.spin_mass.setRange(10.0, 300.0)
        self.spin_mass.setValue(self.params.dry_mass_tonnes)
        self.spin_mass.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_mass, 1, 3)

        self.tabs.addTab(tab3, "Seabed Geotechnical")

        # Bottom Buttons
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
        self.params.sleeper_material = SleeperMaterialType(self.combo_mat.currentText())
        self.params.cushion_type = SeparationCushionType(self.combo_cushion.currentText())
        self.params.clear_span_length_m = self.spin_span.value()
        self.params.bridge_total_length_m = self.spin_tot_len.value()
        self.params.bridge_width_m = self.spin_wid.value()
        self.params.bridge_height_m = self.spin_h.value()
        self.params.existing_pipe_od_mm = self.spin_lower_dia.value()
        self.params.crossing_pipe_od_mm = self.spin_upper_dia.value()
        self.params.vertical_separation_clearance_mm = self.spin_gap.value()
        self.params.crossing_pipe_vertical_load_kn = self.spin_load.value()
        self.params.seabed_allowable_bearing_kpa = self.spin_bearing.value()
        self.params.mudmat_skirt_depth_mm = self.spin_skirt.value()
        self.params.seabed_undrained_shear_su_kpa = self.spin_su.value()
        self.params.dry_mass_tonnes = self.spin_mass.value()
        self._recalculate()

    def _recalculate(self):
        report = SubseaCrossingSleeperEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.accept()
