"""
gui/dialogs/offshore_substation_stabbing_cone_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Offshore Wind Substation Jacket Topsides Stabbing Cone & Grout Annulus Node
(Tekla Component S52).
Shortcut: Ctrl+Alt+0.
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

from core.offshore_substation_stabbing_cone_engine import (
    OffshoreSubstationStabbingConeParameters, OffshoreSubstationStabbingConeReport,
    OffshoreSubstationStabbingConeEngine, StabbingConeArrangement
)


class OffshoreSubstationStabbingConePreviewWidget(QFrame):
    """Live 2D CAD vertical cross-section preview canvas for Substation Stabbing Cone S52."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(440, 270)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = OffshoreSubstationStabbingConeParameters()
        self.engine = OffshoreSubstationStabbingConeEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: OffshoreSubstationStabbingConeParameters, report: OffshoreSubstationStabbingConeReport):
        self.params = params
        self.report = report
        self.update()

    def update_data(self, params: OffshoreSubstationStabbingConeParameters, report: OffshoreSubstationStabbingConeReport):
        self.set_data(params, report)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Offshore industrial background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.46
        cy = h * 0.52

        # Background drafting grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 7000.0, h / 7000.0)

        # 1. Jacket Leg Conical Transition Shell (Trapezoid from Bottom OD to Top OD)
        cone_h_px = max(60.0, min(140.0, self.params.cone_height_mm * scale))
        bot_w_px = max(80.0, min(180.0, self.params.cone_bottom_od_mm * scale))
        top_w_px = max(60.0, min(140.0, self.params.cone_top_od_mm * scale))

        y_bot = cy + cone_h_px * 0.5
        y_top = cy - cone_h_px * 0.5

        cone_path = QPainterPath()
        cone_path.moveTo(cx - bot_w_px * 0.5, y_bot)
        cone_path.lineTo(cx - top_w_px * 0.5, y_top)
        cone_path.lineTo(cx + top_w_px * 0.5, y_top)
        cone_path.lineTo(cx + bot_w_px * 0.5, y_bot)
        cone_path.closeSubpath()

        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        painter.drawPath(cone_path)

        # 2. Topsides Structural Stabbing Socket Barrel Cylinder (Extending upward)
        socket_w_px = max(65.0, min(150.0, self.params.socket_barrel_od_mm * scale))
        socket_h_px = cone_h_px * 0.9
        painter.setPen(QPen(QColor("#1e3a8a"), 2))
        painter.setBrush(QBrush(QColor(30, 58, 138, 50)))
        painter.drawRect(QRectF(cx - socket_w_px * 0.5, y_top - socket_h_px, socket_w_px, socket_h_px))

        # 3. High-Strength Grout Annulus Sleeve (Vertical bond zone)
        grout_w_px = max(50.0, min(120.0, (self.params.cone_top_od_mm - self.params.cone_wall_thk_mm) * scale))
        grout_h_px = min(cone_h_px + socket_h_px * 0.5, self.params.grout_length_mm * scale)
        grout_rect = QRectF(cx - grout_w_px * 0.5, y_top - socket_h_px * 0.4, grout_w_px, grout_h_px)
        painter.setPen(QPen(QColor("#cbd5e1"), 1))
        painter.setBrush(QBrush(QColor(203, 213, 225, 60)))
        painter.drawRect(grout_rect)

        # Annular Mechanical Shear Key Welds (Horizontal dashes)
        painter.setPen(QPen(QColor("#f59e0b"), 2, Qt.PenStyle.DotLine))
        for sy in range(int(grout_rect.top() + 10), int(grout_rect.bottom() - 10), 16):
            painter.drawLine(int(cx - grout_w_px * 0.5 + 4), sy, int(cx + grout_w_px * 0.5 - 4), sy)

        # 4. Forged Alloy Male Stabbing Guide Pin (Tapered tip)
        pin_w_px = max(24.0, min(55.0, self.params.stabbing_pin_dia_mm * scale))
        pin_h_px = max(50.0, min(110.0, self.params.stabbing_pin_length_mm * scale))
        pin_top_y = y_top - socket_h_px * 0.3
        pin_bot_y = pin_top_y + pin_h_px

        pin_path = QPainterPath()
        pin_path.moveTo(cx - pin_w_px * 0.5, pin_top_y)
        pin_path.lineTo(cx + pin_w_px * 0.5, pin_top_y)
        pin_path.lineTo(cx + pin_w_px * 0.5, pin_bot_y - 15)
        pin_path.lineTo(cx, pin_bot_y)  # Nose taper
        pin_path.lineTo(cx - pin_w_px * 0.5, pin_bot_y - 15)
        pin_path.closeSubpath()

        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(56, 189, 248, 120)))
        painter.drawPath(pin_path)

        # 5. Elastomeric Impact Landing Shock Ring
        ring_h_px = max(5.0, self.params.elastomeric_ring_thk_mm * scale)
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11, 200)))
        painter.drawRect(QRectF(cx - top_w_px * 0.48, y_top - ring_h_px * 0.5, top_w_px * 0.96, ring_h_px))

        # 6. Hydraulic Leveling Jack Corbel Brackets (Flanking Left & Right)
        corbel_w = 26.0
        corbel_h = 40.0
        corbel_y = y_top + 10.0
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor(217, 119, 6, 140)))
        # Left corbel
        painter.drawRect(QRectF(cx - top_w_px * 0.5 - corbel_w, corbel_y, corbel_w, corbel_h))
        # Right corbel
        painter.drawRect(QRectF(cx + top_w_px * 0.5, corbel_y, corbel_w, corbel_h))

        # 7. Vertical Load Indicator & Lateral Wave Shear Indicator
        painter.setPen(QPen(QColor("#ef4444"), 3))
        # Vertical topsides reaction arrow (pointing down)
        painter.drawLine(QPointF(cx, y_top - socket_h_px - 35), QPointF(cx, y_top - socket_h_px - 5))
        painter.drawLine(QPointF(cx, y_top - socket_h_px - 5), QPointF(cx - 5, y_top - socket_h_px - 14))
        painter.drawLine(QPointF(cx, y_top - socket_h_px - 5), QPointF(cx + 5, y_top - socket_h_px - 14))
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        painter.setPen(QColor("#f87171"))
        painter.drawText(QPointF(cx + 8, y_top - socket_h_px - 15), f"{self.params.factored_vertical_load_kn/1000:.1f}MN VERTICAL")

        # Horizontal shear arrow
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.drawLine(QPointF(cx - bot_w_px * 0.5 - 45, y_bot - 15), QPointF(cx - bot_w_px * 0.5 - 5, y_bot - 15))
        painter.drawLine(QPointF(cx - bot_w_px * 0.5 - 5, y_bot - 15), QPointF(cx - bot_w_px * 0.5 - 12, y_bot - 20))
        painter.drawLine(QPointF(cx - bot_w_px * 0.5 - 5, y_bot - 15), QPointF(cx - bot_w_px * 0.5 - 12, y_bot - 10))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "OFFSHORE SUBSTATION STABBING CONE & GROUT (S52)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Transition Cone \u00d8{self.params.cone_top_od_mm:.0f}/\u00d8{self.params.cone_bottom_od_mm:.0f}mm (t={self.params.cone_wall_thk_mm:.0f}mm) | Stabbing Pin \u00d8{self.params.stabbing_pin_dia_mm:.0f}mm")
        painter.drawText(12, 54, f"Grout Annulus (fck={self.params.grout_fck_mpa:.0f}MPa): Bond Util {self.report.grout_bond_utilization:.2f} | Cone VM Stress: {self.report.cone_von_mises_stress_mpa:.1f}MPa (Util {self.report.cone_stress_utilization:.2f})")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class OffshoreSubstationStabbingConeDialog(QDialog):
    """Tekla Structures Dialog for Offshore Substation Stabbing Cone (Component S52)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    stabbing_cone_applied = Signal(object)

    def __init__(self, params: Optional[OffshoreSubstationStabbingConeParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or OffshoreSubstationStabbingConeParameters()
        self.setWindowTitle("Offshore Substation Jacket Stabbing Cone & Grout Annulus (S52) [Ctrl+Alt+0]")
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
        self.preview_widget = OffshoreSubstationStabbingConePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Transition Cone Collar
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Cone Top OD (mm):"), 0, 0)
        self.spin_top_od = QDoubleSpinBox()
        self.spin_top_od.setRange(1500.0, 3500.0)
        self.spin_top_od.setValue(self.params.cone_top_od_mm)
        self.spin_top_od.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_top_od, 0, 1)

        l1.addWidget(QLabel("Cone Bottom OD (mm):"), 0, 2)
        self.spin_bot_od = QDoubleSpinBox()
        self.spin_bot_od.setRange(2000.0, 4500.0)
        self.spin_bot_od.setValue(self.params.cone_bottom_od_mm)
        self.spin_bot_od.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_bot_od, 0, 3)

        l1.addWidget(QLabel("Cone Height (mm):"), 1, 0)
        self.spin_cone_h = QDoubleSpinBox()
        self.spin_cone_h.setRange(1500.0, 4500.0)
        self.spin_cone_h.setValue(self.params.cone_height_mm)
        self.spin_cone_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_cone_h, 1, 1)

        l1.addWidget(QLabel("Cone Wall Thk (mm):"), 1, 2)
        self.spin_cone_t = QDoubleSpinBox()
        self.spin_cone_t.setRange(30.0, 120.0)
        self.spin_cone_t.setValue(self.params.cone_wall_thk_mm)
        self.spin_cone_t.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_cone_t, 1, 3)

        self.tabs.addTab(tab1, "Jacket Leg Transition Cone")

        # Tab 2: Stabbing Pin & Grout Annulus
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Stabbing Arrangement:"), 0, 0)
        self.combo_arr = QComboBox()
        self.combo_arr.addItems([a.value for a in StabbingConeArrangement])
        self.combo_arr.setCurrentText(self.params.arrangement.value)
        self.combo_arr.currentTextChanged.connect(self._on_param_change)
        l2.addWidget(self.combo_arr, 0, 1)

        l2.addWidget(QLabel("Stabbing Pin Dia (mm):"), 0, 2)
        self.spin_pin_dia = QDoubleSpinBox()
        self.spin_pin_dia.setRange(600.0, 1500.0)
        self.spin_pin_dia.setValue(self.params.stabbing_pin_dia_mm)
        self.spin_pin_dia.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_pin_dia, 0, 3)

        l2.addWidget(QLabel("Pin Length (mm):"), 1, 0)
        self.spin_pin_len = QDoubleSpinBox()
        self.spin_pin_len.setRange(1200.0, 3500.0)
        self.spin_pin_len.setValue(self.params.stabbing_pin_length_mm)
        self.spin_pin_len.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_pin_len, 1, 1)

        l2.addWidget(QLabel("Grout Annulus Thk (mm):"), 1, 2)
        self.spin_grout_t = QDoubleSpinBox()
        self.spin_grout_t.setRange(40.0, 120.0)
        self.spin_grout_t.setValue(self.params.grout_annulus_thk_mm)
        self.spin_grout_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_grout_t, 1, 3)

        l2.addWidget(QLabel("Grout Bond Length (mm):"), 2, 0)
        self.spin_grout_l = QDoubleSpinBox()
        self.spin_grout_l.setRange(2000.0, 5000.0)
        self.spin_grout_l.setValue(self.params.grout_length_mm)
        self.spin_grout_l.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_grout_l, 2, 1)

        l2.addWidget(QLabel("Shear Key Spacing (mm):"), 2, 2)
        self.spin_key_s = QDoubleSpinBox()
        self.spin_key_s.setRange(150.0, 400.0)
        self.spin_key_s.setValue(self.params.shear_key_spacing_mm)
        self.spin_key_s.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_key_s, 2, 3)

        self.tabs.addTab(tab2, "Stabbing Pin & Grout Annulus")

        # Tab 3: Socket, Jacking & Metocean
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Socket Barrel OD (mm):"), 0, 0)
        self.spin_sock_od = QDoubleSpinBox()
        self.spin_sock_od.setRange(1600.0, 3500.0)
        self.spin_sock_od.setValue(self.params.socket_barrel_od_mm)
        self.spin_sock_od.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_sock_od, 0, 1)

        l3.addWidget(QLabel("Socket Wall Thk (mm):"), 0, 2)
        self.spin_sock_t = QDoubleSpinBox()
        self.spin_sock_t.setRange(30.0, 90.0)
        self.spin_sock_t.setValue(self.params.socket_wall_thk_mm)
        self.spin_sock_t.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_sock_t, 0, 3)

        l3.addWidget(QLabel("Leveling Jack Cap (kN):"), 1, 0)
        self.spin_jack_cap = QDoubleSpinBox()
        self.spin_jack_cap.setRange(3000.0, 18000.0)
        self.spin_jack_cap.setValue(self.params.leveling_jack_capacity_kn)
        self.spin_jack_cap.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_jack_cap, 1, 1)

        l3.addWidget(QLabel("Factored Vertical (kN):"), 1, 2)
        self.spin_f_vert = QDoubleSpinBox()
        self.spin_f_vert.setRange(5000.0, 35000.0)
        self.spin_f_vert.setValue(self.params.factored_vertical_load_kn)
        self.spin_f_vert.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_f_vert, 1, 3)

        l3.addWidget(QLabel("Horizontal Shear (kN):"), 2, 0)
        self.spin_f_shear = QDoubleSpinBox()
        self.spin_f_shear.setRange(1000.0, 8000.0)
        self.spin_f_shear.setValue(self.params.horizontal_shear_load_kn)
        self.spin_f_shear.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_f_shear, 2, 1)

        l3.addWidget(QLabel("Landing Impact (kN):"), 2, 2)
        self.spin_impact = QDoubleSpinBox()
        self.spin_impact.setRange(500.0, 4500.0)
        self.spin_impact.setValue(self.params.landing_impact_force_kn)
        self.spin_impact.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_impact, 2, 3)

        self.tabs.addTab(tab3, "Socket, Jacking & Metocean")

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
        self.params.cone_top_od_mm = self.spin_top_od.value()
        self.params.cone_bottom_od_mm = self.spin_bot_od.value()
        self.params.cone_height_mm = self.spin_cone_h.value()
        self.params.cone_wall_thk_mm = self.spin_cone_t.value()
        self.params.arrangement = StabbingConeArrangement(self.combo_arr.currentText())
        self.params.stabbing_pin_dia_mm = self.spin_pin_dia.value()
        self.params.stabbing_pin_length_mm = self.spin_pin_len.value()
        self.params.grout_annulus_thk_mm = self.spin_grout_t.value()
        self.params.grout_length_mm = self.spin_grout_l.value()
        self.params.shear_key_spacing_mm = self.spin_key_s.value()
        self.params.socket_barrel_od_mm = self.spin_sock_od.value()
        self.params.socket_wall_thk_mm = self.spin_sock_t.value()
        self.params.leveling_jack_capacity_kn = self.spin_jack_cap.value()
        self.params.factored_vertical_load_kn = self.spin_f_vert.value()
        self.params.horizontal_shear_load_kn = self.spin_f_shear.value()
        self.params.landing_impact_force_kn = self.spin_impact.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreSubstationStabbingConeEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.stabbing_cone_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.stabbing_cone_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
