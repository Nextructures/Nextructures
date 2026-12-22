"""
gui/dialogs/mooring_chain_fairlead_dialog.py

Tekla Structures Style Interactive CAD Dialog for Offshore Mooring Chain Fairlead
& Swivel Sheave Foundation (Component 1074).
Compliant with API RP 2SK / DNVGL-OS-E301 / ABS Mooring Rules.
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

from core.mooring_chain_fairlead_engine import (
    MooringChainFairleadParameters, MooringChainFairleadDesignReport,
    MooringChainFairleadEngine, FairleadWheelType, HullMountType
)


class MooringChainFairleadPreviewWidget(QWidget):
    """Interactive 2D CAD elevation preview for Mooring Chain Fairlead (1074)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(480, 280)
        self.setStyleSheet("background-color: #0d1117; border-radius: 4px;")
        self.params = MooringChainFairleadParameters()
        self.report = MooringChainFairleadEngine.calculate_design(self.params)

    def update_data(self, params: MooringChainFairleadParameters, report: MooringChainFairleadDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w * 0.32
        cy = h * 0.50

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 6.0, h / 4.2)

        # 1. Hull Shell Vertical Plating Line & Insert Doubler Plate
        hull_x = cx - 1.2 * scale
        painter.setPen(QPen(QColor("#64748b"), 4))
        painter.drawLine(int(hull_x), 15, int(hull_x), h - 15)

        ins_t = max(5.0, (self.params.hull_insert_plate_thk_mm / 1000.0) * scale)
        ins_h = (self.params.sponson_depth_m + 0.8) * scale
        painter.setPen(QPen(QColor("#c084fc"), 2))
        painter.setBrush(QBrush(QColor(192, 132, 252, 60)))
        painter.drawRect(QRectF(hull_x - ins_t, cy - ins_h / 2.0, ins_t, ins_h))

        # 2. Cantilever Sponson Foundation Box
        cant_l = self.params.sponson_cantilever_m * scale
        box_d = self.params.sponson_depth_m * scale
        sponson_rect = QRectF(hull_x, cy - box_d / 2.0, cant_l, box_d)
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        painter.drawRect(sponson_rect)

        # Internal Diaphragms
        painter.setPen(QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashLine))
        for frac in [0.33, 0.67]:
            dx_pos = hull_x + frac * cant_l
            painter.drawLine(int(dx_pos), int(cy - box_d / 2.0), int(dx_pos), int(cy + box_d / 2.0))

        # 3. Swivel Fork Yoke Housing (Outboard)
        yoke_x = hull_x + cant_l
        yoke_w = 0.9 * scale
        yoke_h = box_d * 0.9
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor(100, 116, 139, 90)))
        painter.drawRoundedRect(QRectF(yoke_x, cy - yoke_h / 2.0, yoke_w, yoke_h), 4, 4)

        # 4. Pocket Wildcat Wheel (Circle)
        wheel_r = ((self.params.wildcat_pitch_dia_mm / 1000.0) / 2.0) * scale
        pin_cx = yoke_x + yoke_w * 0.55
        pin_cy = cy
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(QBrush(QColor(234, 179, 8, 80)))
        painter.drawEllipse(QPointF(pin_cx, pin_cy), wheel_r, wheel_r)

        # 5. Swivel Trunnion Pin (Center Circle)
        pin_r = max(4.0, ((self.params.trunnion_pin_dia_mm / 1000.0) / 2.0) * scale)
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor(249, 115, 22, 180)))
        painter.drawEllipse(QPointF(pin_cx, pin_cy), pin_r, pin_r)

        # 6. Anti-Jam Chain Stripper Horn (Tooth)
        horn_path = QPainterPath()
        horn_path.moveTo(pin_cx + wheel_r * 0.7, pin_cy - wheel_r * 0.6)
        horn_path.lineTo(pin_cx + wheel_r * 1.2, pin_cy - wheel_r * 0.9)
        horn_path.lineTo(pin_cx + wheel_r * 1.0, pin_cy - wheel_r * 0.3)
        horn_path.closeSubpath()
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor(239, 68, 68, 140)))
        painter.drawPath(horn_path)

        # 7. Catenary Mooring Chain Vector Line (Exiting downwards at declination angle)
        decl_rad = math.radians(self.params.chain_declination_deg)
        chain_len = 1.6 * scale
        chain_dx = chain_len * math.cos(decl_rad)
        chain_dy = chain_len * math.sin(decl_rad)
        painter.setPen(QPen(QColor("#f59e0b"), 4))
        painter.drawLine(int(pin_cx), int(pin_cy), int(pin_cx + chain_dx), int(pin_cy + chain_dy))

        # Tension Arrow
        painter.setPen(QPen(QColor("#22c55e"), 2))
        painter.drawLine(int(pin_cx + chain_dx), int(pin_cy + chain_dy), int(pin_cx + chain_dx + 15), int(pin_cy + chain_dy + 15))

        # Text Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8")))
        painter.drawText(15, 22, "Tekla Component 1074: Mooring Chain Fairlead & Swivel Sheave")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(15, 40, f"Chain: \u00d8{int(self.params.chain_nominal_dia_mm)}mm R4 | MBL: {self.params.design_breaking_load_mbl_kn:.0f} kN | Angle: {self.params.chain_declination_deg:.0f}\u00b0")
        painter.drawText(15, 56, f"Pin: \u00d8{int(self.params.trunnion_pin_dia_mm)}mm (34CrNiMo6) | Sponson: {self.params.sponson_cantilever_m:.1f}m Cantilever")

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
        painter.drawText(w - 170, 50, f"Pin Shear Util: {self.report.trunnion_pin_shear_utilization:.2f}")
        painter.drawText(w - 170, 62, f"Cheek Brg Util: {self.report.cheek_bearing_utilization:.2f}")


class MooringChainFairleadDialog(QDialog):
    """Tekla Structures Dialog for Offshore Mooring Chain Fairlead (Component 1074)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, params: Optional[MooringChainFairleadParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or MooringChainFairleadParameters()
        self.setWindowTitle("Offshore Mooring Chain Fairlead & Swivel Sheave (1074)")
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
        self.preview_widget = MooringChainFairleadPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Mooring Chain & MBL
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Wheel Configuration:"), 0, 0)
        self.combo_wheel = QComboBox()
        self.combo_wheel.addItems(["POCKET_WILDCAT_CHAIN", "GROOVED_WIRE_SHEAVE"])
        self.combo_wheel.setCurrentText(self.params.wheel_type.value)
        self.combo_wheel.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_wheel, 0, 1)

        l1.addWidget(QLabel("Mounting Location:"), 0, 2)
        self.combo_mount = QComboBox()
        self.combo_mount.addItems(["PONTOON_CORNER_SPONSON", "COLUMN_SHELL_BRACKET"])
        self.combo_mount.setCurrentText(self.params.mount_type.value)
        self.combo_mount.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_mount, 0, 3)

        l1.addWidget(QLabel("Chain Dia (mm):"), 1, 0)
        self.spin_chain_d = QDoubleSpinBox()
        self.spin_chain_d.setRange(50.0, 220.0)
        self.spin_chain_d.setValue(self.params.chain_nominal_dia_mm)
        self.spin_chain_d.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_chain_d, 1, 1)

        l1.addWidget(QLabel("Breaking Tension MBL (kN):"), 1, 2)
        self.spin_mbl = QDoubleSpinBox()
        self.spin_mbl.setRange(2000.0, 35000.0)
        self.spin_mbl.setValue(self.params.design_breaking_load_mbl_kn)
        self.spin_mbl.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_mbl, 1, 3)

        l1.addWidget(QLabel("Declination Angle (deg):"), 2, 0)
        self.spin_decl = QDoubleSpinBox()
        self.spin_decl.setRange(15.0, 75.0)
        self.spin_decl.setValue(self.params.chain_declination_deg)
        self.spin_decl.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_decl, 2, 1)

        l1.addWidget(QLabel("Swivel Yaw Angle (deg):"), 2, 2)
        self.spin_yaw = QDoubleSpinBox()
        self.spin_yaw.setRange(0.0, 90.0)
        self.spin_yaw.setValue(self.params.horizontal_swivel_angle_deg)
        self.spin_yaw.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_yaw, 2, 3)

        self.tabs.addTab(tab1, "Chain Sizing & Tension")

        # Tab 2: Swivel Trunnion & Housing
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Trunnion Pin Dia (mm):"), 0, 0)
        self.spin_pin_d = QDoubleSpinBox()
        self.spin_pin_d.setRange(120.0, 450.0)
        self.spin_pin_d.setValue(self.params.trunnion_pin_dia_mm)
        self.spin_pin_d.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_pin_d, 0, 1)

        l2.addWidget(QLabel("Pin Yield Strength (MPa):"), 0, 2)
        self.spin_pin_fy = QDoubleSpinBox()
        self.spin_pin_fy.setRange(400.0, 1100.0)
        self.spin_pin_fy.setValue(self.params.trunnion_pin_yield_mpa)
        self.spin_pin_fy.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_pin_fy, 0, 3)

        l2.addWidget(QLabel("Cheek Plate Thk (mm):"), 1, 0)
        self.spin_cheek_t = QDoubleSpinBox()
        self.spin_cheek_t.setRange(40.0, 160.0)
        self.spin_cheek_t.setValue(self.params.housing_cheek_thk_mm)
        self.spin_cheek_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_cheek_t, 1, 1)

        l2.addWidget(QLabel("Wildcat Pitch Dia (mm):"), 1, 2)
        self.spin_wheel_d = QDoubleSpinBox()
        self.spin_wheel_d.setRange(600.0, 2400.0)
        self.spin_wheel_d.setValue(self.params.wildcat_pitch_dia_mm)
        self.spin_wheel_d.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_wheel_d, 1, 3)

        self.tabs.addTab(tab2, "Swivel Pin & Wildcat")

        # Tab 3: Sponson Box Foundation
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Cantilever Length (m):"), 0, 0)
        self.spin_cant_l = QDoubleSpinBox()
        self.spin_cant_l.setRange(1.2, 5.0)
        self.spin_cant_l.setValue(self.params.sponson_cantilever_m)
        self.spin_cant_l.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_cant_l, 0, 1)

        l3.addWidget(QLabel("Sponson Width (m):"), 0, 2)
        self.spin_box_w = QDoubleSpinBox()
        self.spin_box_w.setRange(1.5, 5.0)
        self.spin_box_w.setValue(self.params.sponson_width_m)
        self.spin_box_w.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_box_w, 0, 3)

        l3.addWidget(QLabel("Sponson Depth (m):"), 1, 0)
        self.spin_box_d = QDoubleSpinBox()
        self.spin_box_d.setRange(1.2, 4.0)
        self.spin_box_d.setValue(self.params.sponson_depth_m)
        self.spin_box_d.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_box_d, 1, 1)

        l3.addWidget(QLabel("Hull Insert Thk (mm):"), 1, 2)
        self.spin_ins_t = QDoubleSpinBox()
        self.spin_ins_t.setRange(25.0, 120.0)
        self.spin_ins_t.setValue(self.params.hull_insert_plate_thk_mm)
        self.spin_ins_t.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_ins_t, 1, 3)

        self.tabs.addTab(tab3, "Sponson Box & Hull")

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
        self.params.wheel_type = FairleadWheelType(self.combo_wheel.currentText())
        self.params.mount_type = HullMountType(self.combo_mount.currentText())
        self.params.chain_nominal_dia_mm = self.spin_chain_d.value()
        self.params.design_breaking_load_mbl_kn = self.spin_mbl.value()
        self.params.chain_declination_deg = self.spin_decl.value()
        self.params.horizontal_swivel_angle_deg = self.spin_yaw.value()
        self.params.trunnion_pin_dia_mm = self.spin_pin_d.value()
        self.params.trunnion_pin_yield_mpa = self.spin_pin_fy.value()
        self.params.housing_cheek_thk_mm = self.spin_cheek_t.value()
        self.params.wildcat_pitch_dia_mm = self.spin_wheel_d.value()
        self.params.sponson_cantilever_m = self.spin_cant_l.value()
        self.params.sponson_width_m = self.spin_box_w.value()
        self.params.sponson_depth_m = self.spin_box_d.value()
        self.params.hull_insert_plate_thk_mm = self.spin_ins_t.value()
        self._recalculate()

    def _recalculate(self):
        report = MooringChainFairleadEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.accept()
