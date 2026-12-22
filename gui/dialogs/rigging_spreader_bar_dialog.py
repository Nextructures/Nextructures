"""
gui/dialogs/rigging_spreader_bar_dialog.py

Interactive Tekla-Themed Dialog for Offshore Heavy Lift Rigging Spreader Bar & Frame
(Tekla Structures Component 1081 / DNV-ST-N001 / ASME BTH-1 / API RP 2A Parity).
Features live 2D CAD elevation canvas, tubular spreader beam, interchangeable end cap assemblies,
upper/lower lift lugs, shackle pins, top delta slings, master hook ring, and lower vertical grommets.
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

from core.rigging_spreader_bar_engine import (
    RiggingSpreaderBarParameters, RiggingSpreaderBarDesignReport,
    RiggingSpreaderBarEngine, EndCapType
)


class RiggingSpreaderBarPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering Offshore Rigging Spreader Bar (Component 1081)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = RiggingSpreaderBarParameters()
        self.report: Optional[RiggingSpreaderBarDesignReport] = None
        self.setMinimumSize(540, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: RiggingSpreaderBarParameters, report: RiggingSpreaderBarDesignReport):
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

        if not self.report:
            return

        cx = w / 2.0
        cy = h / 2.0 + 30.0 # Shift down to accommodate top slings

        span_m = self.params.spreader_span_m
        theta_rad = math.radians(self.params.sling_angle_deg)
        apex_h_m = (span_m / 2.0) * math.tan(theta_rad)
        total_rigging_h_m = apex_h_m + self.params.bottom_sling_length_m + 2.0

        scale_x = (w - 120.0) / max(6.0, span_m)
        scale_y = (h - 90.0) / max(6.0, total_rigging_h_m)
        scale = min(scale_x, scale_y)

        draw_span = span_m * scale
        draw_dia = max(10.0, (self.params.tube_outer_dia_mm / 1000.0) * scale)

        # 1. Main Tubular Spreader Bar (Yellow / Gold)
        bar_x = cx - draw_span / 2.0
        bar_y = cy - draw_dia / 2.0
        painter.setPen(QPen(QColor("#ca8a04"), 2))
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.drawRoundedRect(QRectF(bar_x, bar_y, draw_span, draw_dia), 2, 2)

        # Centerline
        painter.setPen(QPen(QColor("#fef08a"), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(bar_x - 10), int(cy), int(bar_x + draw_span + 10), int(cy))

        # 2. End Caps & Lugs
        cap_w = 12.0
        lug_h = max(18.0, draw_dia * 1.5)
        for sign_x in [-1, 1]:
            end_x = cx + sign_x * (draw_span / 2.0)
            # End cap
            painter.setPen(QPen(QColor("#475569"), 1.5))
            painter.setBrush(QBrush(QColor("#334155")))
            cap_rect = QRectF(end_x - (cap_w if sign_x == 1 else 0), bar_y - 4, cap_w, draw_dia + 8)
            painter.drawRect(cap_rect)

            # Top inclined delta lug
            painter.setPen(QPen(QColor("#dc2626"), 1.5))
            painter.setBrush(QBrush(QColor("#ef4444")))
            lug_rect = QRectF(end_x - 12, bar_y - lug_h, 24, lug_h)
            painter.drawRect(lug_rect)

            # Pin hole
            painter.setPen(QPen(QColor("#0f172a"), 1))
            painter.setBrush(QBrush(QColor("#0f172a")))
            pin_y = bar_y - lug_h + 8
            painter.drawEllipse(QPointF(end_x, pin_y), 3.5, 3.5)

            # Lower load strop lug
            bot_lug_rect = QRectF(end_x - 10, bar_y + draw_dia, 20, lug_h * 0.7)
            painter.setBrush(QBrush(QColor("#dc2626")))
            painter.drawRect(bot_lug_rect)

        # 3. Top Inclined Slings & Master Crane Hook Ring
        apex_draw_h = (draw_span / 2.0) * math.tan(theta_rad)
        ring_x = cx
        ring_y = cy - draw_dia / 2.0 - lug_h - apex_draw_h + 20.0

        # Master Ring
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor(249, 115, 22, 100)))
        painter.drawEllipse(QPointF(ring_x, ring_y), 10, 10)

        # Slings
        painter.setPen(QPen(QColor("#38bdf8"), 2.5))
        for sign_x in [-1, 1]:
            lug_top_x = cx + sign_x * (draw_span / 2.0)
            lug_top_y = bar_y - lug_h + 8
            painter.drawLine(int(lug_top_x), int(lug_top_y), int(ring_x), int(ring_y))

        # 4. Bottom Vertical Suspended Slings
        bot_len = self.params.bottom_sling_length_m * scale
        painter.setPen(QPen(QColor("#0284c7"), 2.5))
        for sign_x in [-1, 1]:
            bot_start_x = cx + sign_x * (draw_span / 2.0)
            bot_start_y = bar_y + draw_dia + lug_h * 0.6
            painter.drawLine(int(bot_start_x), int(bot_start_y), int(bot_start_x), int(bot_start_y + bot_len))
            # Hanging hook
            painter.setPen(QPen(QColor("#e2e8f0"), 2))
            painter.drawArc(int(bot_start_x - 6), int(bot_start_y + bot_len - 3), 12, 12, 180 * 16, 180 * 16)
            painter.setPen(QPen(QColor("#0284c7"), 2.5))

        # Text & Metrics Overlays
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(14, 24, f"Spreader Bar (1081) | Span: {span_m:.1f} m | CHS {int(self.params.tube_outer_dia_mm)}x{self.params.tube_wall_thk_mm} mm")
        painter.drawText(14, 42, f"Gross Payload: {self.params.rated_lift_load_tonnes:.1f} t | Sling Angle: {self.params.sling_angle_deg:.1f}\u00b0")

        # Adequacy Badge
        is_ok = (self.report.adequacy == "ADEQUATE")
        badge_bg = QColor("#166534") if is_ok else QColor("#991b1b")
        badge_fg = QColor("#86efac") if is_ok else QColor("#fca5a5")
        badge_rect = QRectF(w - 150, 14, 136, 26)
        painter.setBrush(QBrush(badge_bg))
        painter.setPen(QPen(badge_fg, 1))
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"{self.report.adequacy}")

        # Metrics Footer
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#cbd5e1"))
        y_bot = h - 14
        painter.drawText(14, y_bot, (
            f"Comp: {self.report.spreader_axial_compression_kn:.1f} kN (Util {self.report.axial_compression_utilization:.2f}) | "
            f"Interaction: {self.report.combined_interaction_ratio:.2f} | "
            f"Pin Bearing: {self.report.pin_bearing_utilization:.2f} | "
            f"Sling SF: {self.report.sling_safety_factor:.2f}"
        ))


class RiggingSpreaderBarDialog(QDialog):
    """Tekla Structures Dialog for Offshore Heavy Lift Rigging Spreader Bar (Component 1081)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, params: Optional[RiggingSpreaderBarParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or RiggingSpreaderBarParameters()
        self.setWindowTitle("Offshore Heavy Lift Rigging Spreader Bar & Slings (1081)")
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
        self.preview_widget = RiggingSpreaderBarPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Spreader Geometry & Payload
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Rated Lift Payload (t):"), 0, 0)
        self.spin_load = QDoubleSpinBox()
        self.spin_load.setRange(10.0, 1500.0)
        self.spin_load.setValue(self.params.rated_lift_load_tonnes)
        self.spin_load.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_load, 0, 1)

        l1.addWidget(QLabel("Spreader Pin Span (m):"), 0, 2)
        self.spin_span = QDoubleSpinBox()
        self.spin_span.setRange(2.0, 40.0)
        self.spin_span.setValue(self.params.spreader_span_m)
        self.spin_span.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_span, 0, 3)

        l1.addWidget(QLabel("Tube Outer Dia (mm):"), 1, 0)
        self.spin_dia = QDoubleSpinBox()
        self.spin_dia.setRange(200.0, 1600.0)
        self.spin_dia.setValue(self.params.tube_outer_dia_mm)
        self.spin_dia.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_dia, 1, 1)

        l1.addWidget(QLabel("Tube Wall Thk (mm):"), 1, 2)
        self.spin_thk = QDoubleSpinBox()
        self.spin_thk.setRange(10.0, 80.0)
        self.spin_thk.setValue(self.params.tube_wall_thk_mm)
        self.spin_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_thk, 1, 3)

        l1.addWidget(QLabel("End Cap Assembly:"), 2, 0)
        self.combo_cap = QComboBox()
        self.combo_cap.addItems(["WELDED_FIXED", "BOLTED_MODULAR"])
        self.combo_cap.setCurrentText(self.params.end_cap_type.value)
        self.combo_cap.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_cap, 2, 1)

        self.tabs.addTab(tab1, "Spreader Geometry & Capacity")

        # Tab 2: Rigging Slings & Angles
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Top Sling Angle (deg):"), 0, 0)
        self.spin_angle = QDoubleSpinBox()
        self.spin_angle.setRange(30.0, 85.0)
        self.spin_angle.setValue(self.params.sling_angle_deg)
        self.spin_angle.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_angle, 0, 1)

        l2.addWidget(QLabel("Sling Wire Rope Dia (mm):"), 0, 2)
        self.spin_wire = QDoubleSpinBox()
        self.spin_wire.setRange(30.0, 200.0)
        self.spin_wire.setValue(self.params.sling_wire_diameter_mm)
        self.spin_wire.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_wire, 0, 3)

        l2.addWidget(QLabel("Bottom Sling Length (m):"), 1, 0)
        self.spin_bot_len = QDoubleSpinBox()
        self.spin_bot_len.setRange(1.0, 20.0)
        self.spin_bot_len.setValue(self.params.bottom_sling_length_m)
        self.spin_bot_len.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_bot_len, 1, 1)

        self.tabs.addTab(tab2, "Rigging Slings & Angles")

        # Tab 3: End Lugs & Design Factors
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Shackle Pin Hole (mm):"), 0, 0)
        self.spin_pin = QDoubleSpinBox()
        self.spin_pin.setRange(50.0, 300.0)
        self.spin_pin.setValue(self.params.pin_hole_dia_mm)
        self.spin_pin.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_pin, 0, 1)

        l3.addWidget(QLabel("Lug Plate Thk (mm):"), 0, 2)
        self.spin_lug_thk = QDoubleSpinBox()
        self.spin_lug_thk.setRange(20.0, 150.0)
        self.spin_lug_thk.setValue(self.params.lug_plate_thk_mm)
        self.spin_lug_thk.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_lug_thk, 0, 3)

        l3.addWidget(QLabel("Dynamic Amp Factor (DAF):"), 1, 0)
        self.spin_daf = QDoubleSpinBox()
        self.spin_daf.setRange(1.0, 2.5)
        self.spin_daf.setValue(self.params.daf)
        self.spin_daf.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_daf, 1, 1)

        l3.addWidget(QLabel("Consequence Factor (CoF):"), 1, 2)
        self.spin_cof = QDoubleSpinBox()
        self.spin_cof.setRange(1.0, 2.0)
        self.spin_cof.setValue(self.params.consequence_factor)
        self.spin_cof.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_cof, 1, 3)

        self.tabs.addTab(tab3, "Lugs & Design Factors")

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
        self.params.rated_lift_load_tonnes = self.spin_load.value()
        self.params.spreader_span_m = self.spin_span.value()
        self.params.tube_outer_dia_mm = self.spin_dia.value()
        self.params.tube_wall_thk_mm = self.spin_thk.value()
        self.params.end_cap_type = EndCapType(self.combo_cap.currentText())
        self.params.sling_angle_deg = self.spin_angle.value()
        self.params.sling_wire_diameter_mm = self.spin_wire.value()
        self.params.bottom_sling_length_m = self.spin_bot_len.value()
        self.params.pin_hole_dia_mm = self.spin_pin.value()
        self.params.lug_plate_thk_mm = self.spin_lug_thk.value()
        self.params.daf = self.spin_daf.value()
        self.params.consequence_factor = self.spin_cof.value()
        self._recalculate()

    def _recalculate(self):
        report = RiggingSpreaderBarEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.accept()
