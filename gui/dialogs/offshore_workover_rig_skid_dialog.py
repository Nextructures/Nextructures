"""
gui/dialogs/offshore_workover_rig_skid_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Offshore Deck Cantilever Workover Rig Skid Substructure & Claw Jaws
(Tekla Component S54).
Shortcut: Ctrl+Alt+8.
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

from core.offshore_workover_rig_skid_engine import (
    OffshoreWorkoverRigSkidParameters, OffshoreWorkoverRigSkidReport,
    OffshoreWorkoverRigSkidEngine, RigSkidDriveType
)


class OffshoreWorkoverRigSkidPreviewWidget(QFrame):
    """Live 2D CAD plan/elevation preview canvas for Offshore Workover Rig Skid S54."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(440, 270)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = OffshoreWorkoverRigSkidParameters()
        self.engine = OffshoreWorkoverRigSkidEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: OffshoreWorkoverRigSkidParameters, report: OffshoreWorkoverRigSkidReport):
        self.params = params
        self.report = report
        self.update()

    def update_data(self, params: OffshoreWorkoverRigSkidParameters, report: OffshoreWorkoverRigSkidReport):
        self.set_data(params, report)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Drill floor industrial background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.46
        cy = h * 0.50

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 18000.0, h / 11000.0)

        # 1. Primary Cantilever Twin Box Skid Girders (Plan View)
        cant_len_px = max(140.0, min(310.0, self.params.cantilever_outreach_mm * scale))
        girder_w_px = max(14.0, min(30.0, self.params.cantilever_width_mm * scale))
        spacing_px = max(50.0, min(120.0, self.params.skid_beam_centers_mm * scale))

        y_port = cy - spacing_px * 0.5 - girder_w_px * 0.5
        y_stbd = cy + spacing_px * 0.5 - girder_w_px * 0.5
        x_start = cx - cant_len_px * 0.45

        # Platform support capping beams (Gray base lines)
        painter.setPen(QPen(QColor("#475569"), 4))
        painter.drawLine(int(x_start - 30), int(y_port + girder_w_px * 0.5), int(x_start + cant_len_px * 0.6), int(y_port + girder_w_px * 0.5))
        painter.drawLine(int(x_start - 30), int(y_stbd + girder_w_px * 0.5), int(x_start + cant_len_px * 0.6), int(y_stbd + girder_w_px * 0.5))

        # Port Girder
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
        painter.drawRect(QRectF(x_start, y_port, cant_len_px, girder_w_px))

        # Starboard Girder
        painter.drawRect(QRectF(x_start, y_stbd, cant_len_px, girder_w_px))

        # 2. Transverse Rig Spreader Box Beams
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(56, 189, 248, 60)))
        for frac in [0.25, 0.55, 0.85]:
            bx = x_start + frac * cant_len_px
            painter.drawRect(QRectF(bx - 6, y_port + girder_w_px, 12, spacing_px - girder_w_px))

        # 3. Hydraulic Push-Pull Gripper Claws
        claw_x = x_start + cant_len_px * 0.35
        claw_sz = 14.0
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11, 90)))
        painter.drawRect(QRectF(claw_x - 7, y_port - 4, claw_sz, girder_w_px + 8))
        painter.drawRect(QRectF(claw_x - 7, y_stbd - 4, claw_sz, girder_w_px + 8))

        # 4. Hold-Down Hook Claw Clamps
        hook_x = x_start + cant_len_px * 0.15
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor(217, 119, 6, 90)))
        painter.drawRect(QRectF(hook_x - 6, y_port - 6, 12, girder_w_px + 12))
        painter.drawRect(QRectF(hook_x - 6, y_stbd - 6, 12, girder_w_px + 12))

        # 5. Vertical Reaction Roller Shoes (Center Support)
        roller_x = x_start + cant_len_px * 0.60
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.setBrush(QBrush(QColor(16, 185, 129, 90)))
        painter.drawEllipse(QPointF(roller_x, y_port + girder_w_px * 0.5), 8, 8)
        painter.drawEllipse(QPointF(roller_x, y_stbd + girder_w_px * 0.5), 8, 8)

        # 6. Mast Footing Pedestals (Forward Outboard Tip)
        mast_x = x_start + cant_len_px * 0.90
        painter.setPen(QPen(QColor("#c084fc"), 2))
        painter.setBrush(QBrush(QColor(192, 132, 252, 90)))
        painter.drawRoundedRect(QRectF(mast_x - 10, y_port - 2, 20, girder_w_px + 4), 3, 3)
        painter.drawRoundedRect(QRectF(mast_x - 10, y_stbd - 2, 20, girder_w_px + 4), 3, 3)

        # 7. Hook Load Downward Indicator & Overturning Moment Arrow
        painter.setPen(QPen(QColor("#ef4444"), 3))
        tip_x = x_start + cant_len_px
        painter.drawLine(QPointF(tip_x, cy - 25), QPointF(tip_x, cy + 25))
        painter.drawLine(QPointF(tip_x, cy + 25), QPointF(tip_x - 6, cy + 18))
        painter.drawLine(QPointF(tip_x, cy + 25), QPointF(tip_x + 6, cy + 18))
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        painter.setPen(QColor("#f87171"))
        painter.drawText(QPointF(tip_x + 6, cy + 5), f"{self.params.rated_hook_load_tonnes:.0f}t HOOK")

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "OFFSHORE WORKOVER RIG CANTILEVER SKID (S54)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Cantilever Reach {self.params.cantilever_outreach_mm/1000:.1f}m | Twin Box Girders {self.params.cantilever_width_mm:.0f}x{self.params.cantilever_depth_mm:.0f}mm | Centers {self.params.skid_beam_centers_mm/1000:.1f}m")
        painter.drawText(12, 54, f"Girder Flex Util: {self.report.cantilever_bending_utilization:.2f} | Gripper Util: {self.report.gripper_clamping_utilization:.2f} | Roller Util: {self.report.roller_contact_utilization:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class OffshoreWorkoverRigSkidDialog(QDialog):
    """Tekla Structures Dialog for Offshore Workover Rig Skid Substructure (Component S54)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    workover_skid_applied = Signal(object)
    rig_skid_applied = Signal(object)

    def __init__(self, params: Optional[OffshoreWorkoverRigSkidParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or OffshoreWorkoverRigSkidParameters()
        self.setWindowTitle("Offshore Workover Rig Cantilever Skid Substructure (S54) [Ctrl+Alt+8]")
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
        self.preview_widget = OffshoreWorkoverRigSkidPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Primary Box Skid Girders
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Cantilever Outreach (mm):"), 0, 0)
        self.spin_reach = QDoubleSpinBox()
        self.spin_reach.setRange(8000.0, 22000.0)
        self.spin_reach.setValue(self.params.cantilever_outreach_mm)
        self.spin_reach.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_reach, 0, 1)

        l1.addWidget(QLabel("Girder Width (mm):"), 0, 2)
        self.spin_g_w = QDoubleSpinBox()
        self.spin_g_w.setRange(800.0, 2500.0)
        self.spin_g_w.setValue(self.params.cantilever_width_mm)
        self.spin_g_w.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_g_w, 0, 3)

        l1.addWidget(QLabel("Girder Depth (mm):"), 1, 0)
        self.spin_g_d = QDoubleSpinBox()
        self.spin_g_d.setRange(1500.0, 3500.0)
        self.spin_g_d.setValue(self.params.cantilever_depth_mm)
        self.spin_g_d.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_g_d, 1, 1)

        l1.addWidget(QLabel("Girder Plate Thk (mm):"), 1, 2)
        self.spin_g_thk = QDoubleSpinBox()
        self.spin_g_thk.setRange(25.0, 90.0)
        self.spin_g_thk.setValue(self.params.cantilever_plate_thk_mm)
        self.spin_g_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_g_thk, 1, 3)

        l1.addWidget(QLabel("Girder Centers Spacing (mm):"), 2, 0)
        self.spin_centers = QDoubleSpinBox()
        self.spin_centers.setRange(4500.0, 12000.0)
        self.spin_centers.setValue(self.params.skid_beam_centers_mm)
        self.spin_centers.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_centers, 2, 1)

        self.tabs.addTab(tab1, "Cantilever Primary Box Girders")

        # Tab 2: Hydraulic Grippers & Claws
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Skid Drive Type:"), 0, 0)
        self.combo_drive = QComboBox()
        self.combo_drive.addItems([d.value for d in RigSkidDriveType])
        self.combo_drive.setCurrentText(self.params.skid_drive_type.value)
        self.combo_drive.currentTextChanged.connect(self._on_param_change)
        l2.addWidget(self.combo_drive, 0, 1)

        l2.addWidget(QLabel("Gripper Jacking Force (kN):"), 0, 2)
        self.spin_jack_force = QDoubleSpinBox()
        self.spin_jack_force.setRange(400.0, 3500.0)
        self.spin_jack_force.setValue(self.params.gripper_jacking_force_kn)
        self.spin_jack_force.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_jack_force, 0, 3)

        l2.addWidget(QLabel("Hold-Down Clamping Force (kN):"), 1, 0)
        self.spin_clamp_force = QDoubleSpinBox()
        self.spin_clamp_force.setRange(1000.0, 6000.0)
        self.spin_clamp_force.setValue(self.params.claw_clamp_down_force_kn)
        self.spin_clamp_force.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_clamp_force, 1, 1)

        l2.addWidget(QLabel("Rail Friction Coeff:"), 1, 2)
        self.spin_friction = QDoubleSpinBox()
        self.spin_friction.setRange(0.20, 0.70)
        self.spin_friction.setSingleStep(0.05)
        self.spin_friction.setValue(self.params.rail_friction_coeff)
        self.spin_friction.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_friction, 1, 3)

        l2.addWidget(QLabel("Claw Stud Bolt Dia (mm):"), 2, 0)
        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(36.0, 80.0)
        self.spin_bolt_dia.setValue(self.params.claw_bolt_dia_mm)
        self.spin_bolt_dia.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_bolt_dia, 2, 1)

        l2.addWidget(QLabel("Claw Bolts Count:"), 2, 2)
        self.spin_bolt_cnt = QSpinBox()
        self.spin_bolt_cnt.setRange(4, 16)
        self.spin_bolt_cnt.setValue(self.params.claw_bolt_count)
        self.spin_bolt_cnt.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_bolt_cnt, 2, 3)

        self.tabs.addTab(tab2, "Gripper Claws & Hold-Downs")

        # Tab 3: Rollers, Storm Pins & Loads
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Roller Wheel Dia (mm):"), 0, 0)
        self.spin_roller_dia = QDoubleSpinBox()
        self.spin_roller_dia.setRange(400.0, 1000.0)
        self.spin_roller_dia.setValue(self.params.roller_shoe_dia_mm)
        self.spin_roller_dia.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_roller_dia, 0, 1)

        l3.addWidget(QLabel("Storm Locking Pin Dia (mm):"), 0, 2)
        self.spin_pin_dia = QDoubleSpinBox()
        self.spin_pin_dia.setRange(120.0, 300.0)
        self.spin_pin_dia.setValue(self.params.storm_locking_pin_dia_mm)
        self.spin_pin_dia.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_pin_dia, 0, 3)

        l3.addWidget(QLabel("Rated Hook Load (t):"), 1, 0)
        self.spin_hook = QDoubleSpinBox()
        self.spin_hook.setRange(250.0, 1200.0)
        self.spin_hook.setValue(self.params.rated_hook_load_tonnes)
        self.spin_hook.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_hook, 1, 1)

        l3.addWidget(QLabel("Mast Deadweight (t):"), 1, 2)
        self.spin_mast = QDoubleSpinBox()
        self.spin_mast.setRange(80.0, 450.0)
        self.spin_mast.setValue(self.params.mast_deadweight_tonnes)
        self.spin_mast.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_mast, 1, 3)

        l3.addWidget(QLabel("Pipe Setback (t):"), 2, 0)
        self.spin_setback = QDoubleSpinBox()
        self.spin_setback.setRange(100.0, 750.0)
        self.spin_setback.setValue(self.params.setback_pipe_tonnes)
        self.spin_setback.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_setback, 2, 1)

        l3.addWidget(QLabel("Storm Overturning (kNm):"), 2, 2)
        self.spin_ot = QDoubleSpinBox()
        self.spin_ot.setRange(10000.0, 75000.0)
        self.spin_ot.setValue(self.params.hurricane_overturning_moment_knm)
        self.spin_ot.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_ot, 2, 3)

        self.tabs.addTab(tab3, "Rollers, Pins & Hook/Storm Loads")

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
        self.params.cantilever_outreach_mm = self.spin_reach.value()
        self.params.cantilever_width_mm = self.spin_g_w.value()
        self.params.cantilever_depth_mm = self.spin_g_d.value()
        self.params.cantilever_plate_thk_mm = self.spin_g_thk.value()
        self.params.skid_beam_centers_mm = self.spin_centers.value()
        self.params.skid_drive_type = RigSkidDriveType(self.combo_drive.currentText())
        self.params.gripper_jacking_force_kn = self.spin_jack_force.value()
        self.params.claw_clamp_down_force_kn = self.spin_clamp_force.value()
        self.params.rail_friction_coeff = self.spin_friction.value()
        self.params.claw_bolt_dia_mm = self.spin_bolt_dia.value()
        self.params.claw_bolt_count = self.spin_bolt_cnt.value()
        self.params.roller_shoe_dia_mm = self.spin_roller_dia.value()
        self.params.storm_locking_pin_dia_mm = self.spin_pin_dia.value()
        self.params.rated_hook_load_tonnes = self.spin_hook.value()
        self.params.mast_deadweight_tonnes = self.spin_mast.value()
        self.params.setback_pipe_tonnes = self.spin_setback.value()
        self.params.hurricane_overturning_moment_knm = self.spin_ot.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreWorkoverRigSkidEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.workover_skid_applied.emit(self.params)
        self.rig_skid_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.workover_skid_applied.emit(self.params)
        self.rig_skid_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
