"""
gui/dialogs/subsea_pig_receiver_skid_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Subsea Pipeline Pig Trap
Receiver Skid & Dual Y-Piece Manifold (Tekla Component 1061).
Keyboard Shortcut: Ctrl+Alt+Shift+1
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QGroupBox, QFormLayout, QLabel, QDoubleSpinBox, QSpinBox,
    QComboBox, QPushButton
)

from core.subsea_pig_receiver_skid_engine import (
    SubseaPigReceiverSkidParameters, SubseaPigReceiverSkidReport,
    SubseaPigReceiverSkidEngine, PigTrapReceiverPattern
)


class SubseaPigReceiverSkidPreviewWidget(QWidget):
    """2D Live CAD preview canvas for Subsea Pig Receiver Skid (Component 1061)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = SubseaPigReceiverSkidParameters()
        self.engine = SubseaPigReceiverSkidEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: SubseaPigReceiverSkidParameters, report: SubseaPigReceiverSkidReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Seabed Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.48
        cy = h * 0.54

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 12000.0, h / 8000.0)

        # 1. Mudmat Base Foundation Frame
        mat_len_px = max(140.0, min(300.0, self.params.skid_length_mm * scale))
        mat_h_px = 16.0
        mat_y = cy + 25.0
        half_len = mat_len_px * 0.5

        painter.setPen(QPen(QColor("#1e3a8a"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawRect(QRectF(cx - half_len, mat_y, mat_len_px, mat_h_px))

        # Seabed Penetration Skirts (Downwards)
        skirt_d_px = max(8.0, min(25.0, self.params.skirt_depth_mm * scale))
        painter.setPen(QPen(QColor("#334155"), 1))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(cx - half_len, mat_y + mat_h_px, mat_len_px, skirt_d_px))

        # 2. Crash Frame Protective Cage
        cage_h_px = max(60.0, min(140.0, self.params.skid_height_mm * scale))
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(cx - half_len, mat_y - cage_h_px, mat_len_px, cage_h_px))
        painter.setPen(QPen(QColor("#ca8a04"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(cx - half_len, mat_y - cage_h_px), QPointF(cx + half_len, mat_y))
        painter.drawLine(QPointF(cx - half_len, mat_y), QPointF(cx + half_len, mat_y - cage_h_px))

        # 3. Oversize Receiver Barrel Chamber
        barrel_w_px = max(70.0, min(150.0, self.params.barrel_length_mm * scale))
        barrel_h_px = max(18.0, min(36.0, self.params.barrel_od_mm * scale))
        barrel_x = cx - 10.0
        barrel_y = mat_y - 40.0 - barrel_h_px * 0.5

        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 140)))
        painter.drawRect(QRectF(barrel_x, barrel_y, barrel_w_px, barrel_h_px))

        # 4. Quick-Opening Pressure Door Closure (Right End)
        door_x = barrel_x + barrel_w_px
        door_h_px = barrel_h_px + 10.0
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11, 180)))
        painter.drawRoundedRect(QRectF(door_x, barrel_y - 5.0, 14, door_h_px), 3, 3)

        painter.setFont(QFont("Segoe UI", 6, QFont.Weight.Bold))
        painter.setPen(QColor("#fde047"))
        painter.drawText(QPointF(door_x - 15, barrel_y - 8), "BANDLOCK DOOR")

        # 5. Concentric Reducer Transition Cone (Left of Barrel)
        reducer_w_px = max(16.0, min(35.0, self.params.reducer_length_mm * scale))
        nom_h_px = max(14.0, min(28.0, self.params.nominal_pipe_od_mm * scale))
        red_x = barrel_x - reducer_w_px
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(56, 189, 248, 120)))
        painter.drawPolygon([
            QPointF(barrel_x, barrel_y),
            QPointF(barrel_x, barrel_y + barrel_h_px),
            QPointF(red_x, barrel_y + (barrel_h_px - nom_h_px) * 0.5 + nom_h_px),
            QPointF(red_x, barrel_y + (barrel_h_px - nom_h_px) * 0.5)
        ])

        # 6. Forged Symmetrical Dual Y-Piece Manifold
        y_x = red_x - 30.0
        y_center_y = barrel_y + barrel_h_px * 0.5
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor(217, 119, 6, 160)))
        painter.drawLine(QPointF(red_x, y_center_y), QPointF(y_x, y_center_y - 18.0))
        painter.drawLine(QPointF(red_x, y_center_y), QPointF(y_x, y_center_y + 18.0))
        painter.drawEllipse(QPointF(y_x, y_center_y - 18.0), 6, 6)
        painter.drawEllipse(QPointF(y_x, y_center_y + 18.0), 6, 6)

        painter.setPen(QColor("#fbbf24"))
        painter.drawText(QPointF(y_x - 45, y_center_y - 15), "Y-MANIFOLD")

        # 7. Kicker Bypass Line Loop (Above Barrel)
        kicker_y = barrel_y - 25.0
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.drawLine(QPointF(barrel_x + 20, barrel_y), QPointF(barrel_x + 20, kicker_y))
        painter.drawLine(QPointF(barrel_x + 20, kicker_y), QPointF(barrel_x + barrel_w_px - 20, kicker_y))
        painter.drawLine(QPointF(barrel_x + barrel_w_px - 20, kicker_y), QPointF(barrel_x + barrel_w_px - 20, barrel_y))
        painter.setBrush(QBrush(QColor("#34d399")))
        painter.drawRect(QRectF(barrel_x + barrel_w_px * 0.5 - 6, kicker_y - 5, 12, 10))

        # 8. Pig Signaller Flanged Sensors
        painter.setPen(QPen(QColor("#a855f7"), 2))
        painter.setBrush(QBrush(QColor(168, 85, 247, 180)))
        painter.drawRect(QRectF(barrel_x + 40, barrel_y - 12, 8, 12))
        painter.drawRect(QRectF(barrel_x + barrel_w_px - 40, barrel_y - 12, 8, 12))

        # 9. Galvanic Anodes
        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.setBrush(QBrush(QColor("#64748b")))
        for ax in [cx - half_len * 0.7, cx - half_len * 0.3, cx + half_len * 0.3, cx + half_len * 0.7]:
            painter.drawRect(QRectF(ax - 5, mat_y - 5, 10, 5))

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "SUBSEA PIG TRAP RECEIVER SKID (1061)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Receiver Barrel \u00d8{self.params.barrel_od_mm:.0f}x{self.params.barrel_wt_mm:.0f}mm (250 bar) | Y-Branch \u00d8{self.params.y_branch_od_mm:.0f}mm | Mudmat {self.params.skid_length_mm/1000:.1f}mx{self.params.skid_width_mm/1000:.1f}m")
        painter.drawText(12, 54, f"Barrel Hoop Util: {self.report.barrel_hoop_utilization:.2f} | Y-Piece Util: {self.report.y_piece_utilization:.2f} | Sliding Util: {self.report.sliding_utilization:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class SubseaPigReceiverSkidDialog(QDialog):
    """Tekla Structures Dialog for Subsea Pig Receiver Skid (Component 1061)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    receiver_applied = Signal(object)
    pig_receiver_applied = Signal(object)

    def __init__(self, params: Optional[SubseaPigReceiverSkidParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or SubseaPigReceiverSkidParameters()
        self.setWindowTitle("Subsea Pipeline Pig Trap Receiver Skid (1061) [Ctrl+Alt+Shift+1]")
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
        self.preview_widget = SubseaPigReceiverSkidPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tab Widget
        self.tabs = QTabWidget(self)

        # Tab 1: Receiver Barrel & Reducer
        tab_barrel = QWidget()
        lay_barrel = QVBoxLayout(tab_barrel)
        grp_b = QGroupBox("Oversize Receiver Barrel Chamber & Reducer")
        f_b = QFormLayout(grp_b)

        self.combo_pattern = QComboBox()
        self.combo_pattern.addItems([e.value for e in PigTrapReceiverPattern])
        self.combo_pattern.setCurrentText(self.params.receiver_pattern.value)
        self.combo_pattern.currentTextChanged.connect(self._on_param_change)
        f_b.addRow("Trap Pattern:", self.combo_pattern)

        self.spin_barrel_od = QDoubleSpinBox()
        self.spin_barrel_od.setRange(400.0, 1600.0)
        self.spin_barrel_od.setValue(self.params.barrel_od_mm)
        self.spin_barrel_od.setSuffix(" mm")
        self.spin_barrel_od.valueChanged.connect(self._on_param_change)
        f_b.addRow("Barrel Outer Diameter:", self.spin_barrel_od)

        self.spin_barrel_wt = QDoubleSpinBox()
        self.spin_barrel_wt.setRange(10.0, 60.0)
        self.spin_barrel_wt.setValue(self.params.barrel_wt_mm)
        self.spin_barrel_wt.setSuffix(" mm")
        self.spin_barrel_wt.valueChanged.connect(self._on_param_change)
        f_b.addRow("Barrel Wall Thickness:", self.spin_barrel_wt)

        self.spin_barrel_len = QDoubleSpinBox()
        self.spin_barrel_len.setRange(2000.0, 10000.0)
        self.spin_barrel_len.setValue(self.params.barrel_length_mm)
        self.spin_barrel_len.setSuffix(" mm")
        self.spin_barrel_len.valueChanged.connect(self._on_param_change)
        f_b.addRow("Barrel Length:", self.spin_barrel_len)

        self.spin_nom_od = QDoubleSpinBox()
        self.spin_nom_od.setRange(200.0, 1200.0)
        self.spin_nom_od.setValue(self.params.nominal_pipe_od_mm)
        self.spin_nom_od.setSuffix(" mm")
        self.spin_nom_od.valueChanged.connect(self._on_param_change)
        f_b.addRow("Mainline Nominal OD:", self.spin_nom_od)

        self.spin_nom_wt = QDoubleSpinBox()
        self.spin_nom_wt.setRange(8.0, 50.0)
        self.spin_nom_wt.setValue(self.params.nominal_pipe_wt_mm)
        self.spin_nom_wt.setSuffix(" mm")
        self.spin_nom_wt.valueChanged.connect(self._on_param_change)
        f_b.addRow("Mainline Wall Thickness:", self.spin_nom_wt)

        self.spin_press = QDoubleSpinBox()
        self.spin_press.setRange(5.0, 60.0)
        self.spin_press.setValue(self.params.design_pressure_mpa)
        self.spin_press.setSuffix(" MPa")
        self.spin_press.valueChanged.connect(self._on_param_change)
        f_b.addRow("Internal Design Pressure:", self.spin_press)

        lay_barrel.addWidget(grp_b)
        self.tabs.addTab(tab_barrel, "Receiver Barrel")

        # Tab 2: Y-Manifold & Kicker Line
        tab_y = QWidget()
        lay_y = QVBoxLayout(tab_y)
        grp_y = QGroupBox("Dual Y-Piece Flow Takeoff & Kicker Line")
        f_y = QFormLayout(grp_y)

        self.spin_y_od = QDoubleSpinBox()
        self.spin_y_od.setRange(150.0, 800.0)
        self.spin_y_od.setValue(self.params.y_branch_od_mm)
        self.spin_y_od.setSuffix(" mm")
        self.spin_y_od.valueChanged.connect(self._on_param_change)
        f_y.addRow("Y-Branch Outer Diameter:", self.spin_y_od)

        self.spin_y_wt = QDoubleSpinBox()
        self.spin_y_wt.setRange(8.0, 45.0)
        self.spin_y_wt.setValue(self.params.y_branch_wt_mm)
        self.spin_y_wt.setSuffix(" mm")
        self.spin_y_wt.valueChanged.connect(self._on_param_change)
        f_y.addRow("Y-Branch Wall Thickness:", self.spin_y_wt)

        self.spin_kicker_od = QDoubleSpinBox()
        self.spin_kicker_od.setRange(100.0, 400.0)
        self.spin_kicker_od.setValue(self.params.kicker_line_od_mm)
        self.spin_kicker_od.setSuffix(" mm")
        self.spin_kicker_od.valueChanged.connect(self._on_param_change)
        f_y.addRow("Kicker Line OD:", self.spin_kicker_od)

        self.spin_torque = QDoubleSpinBox()
        self.spin_torque.setRange(5.0, 100.0)
        self.spin_torque.setValue(self.params.valve_actuator_torque_knm)
        self.spin_torque.setSuffix(" kNm")
        self.spin_torque.valueChanged.connect(self._on_param_change)
        f_y.addRow("Valve Actuator Torque:", self.spin_torque)

        lay_y.addWidget(grp_y)
        self.tabs.addTab(tab_y, "Y-Manifold & Kicker")

        # Tab 3: Mudmat & Metocean Loads
        tab_mat = QWidget()
        lay_mat = QVBoxLayout(tab_mat)
        grp_m = QGroupBox("Mudmat Foundation, Skirts & Metocean Demands")
        f_m = QFormLayout(grp_m)

        self.spin_len = QDoubleSpinBox()
        self.spin_len.setRange(4000.0, 16000.0)
        self.spin_len.setValue(self.params.skid_length_mm)
        self.spin_len.setSuffix(" mm")
        self.spin_len.valueChanged.connect(self._on_param_change)
        f_m.addRow("Skid Foundation Length:", self.spin_len)

        self.spin_w = QDoubleSpinBox()
        self.spin_w.setRange(2500.0, 9000.0)
        self.spin_w.setValue(self.params.skid_width_mm)
        self.spin_w.setSuffix(" mm")
        self.spin_w.valueChanged.connect(self._on_param_change)
        f_m.addRow("Skid Foundation Width:", self.spin_w)

        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(200.0, 1500.0)
        self.spin_skirt_d.setValue(self.params.skirt_depth_mm)
        self.spin_skirt_d.setSuffix(" mm")
        self.spin_skirt_d.valueChanged.connect(self._on_param_change)
        f_m.addRow("Penetration Skirt Depth:", self.spin_skirt_d)

        self.spin_soil_su = QDoubleSpinBox()
        self.spin_soil_su.setRange(5.0, 120.0)
        self.spin_soil_su.setValue(self.params.soil_undrained_shear_kpa)
        self.spin_soil_su.setSuffix(" kPa")
        self.spin_soil_su.valueChanged.connect(self._on_param_change)
        f_m.addRow("Seabed Clay Shear Strength (su):", self.spin_soil_su)

        self.spin_thrust = QDoubleSpinBox()
        self.spin_thrust.setRange(50.0, 2000.0)
        self.spin_thrust.setValue(self.params.thermal_expansion_thrust_kn)
        self.spin_thrust.setSuffix(" kN")
        self.spin_thrust.valueChanged.connect(self._on_param_change)
        f_m.addRow("Thermal Pipe Expansion Thrust:", self.spin_thrust)

        self.spin_sub_wt = QDoubleSpinBox()
        self.spin_sub_wt.setRange(50.0, 1000.0)
        self.spin_sub_wt.setValue(self.params.submerged_weight_kn)
        self.spin_sub_wt.setSuffix(" kN")
        self.spin_sub_wt.valueChanged.connect(self._on_param_change)
        f_m.addRow("Submerged Deadweight:", self.spin_sub_wt)

        self.spin_anode_cnt = QSpinBox()
        self.spin_anode_cnt.setRange(4, 48)
        self.spin_anode_cnt.setValue(self.params.anode_count)
        self.spin_anode_cnt.valueChanged.connect(self._on_param_change)
        f_m.addRow("Cathodic Zinc Anodes Count:", self.spin_anode_cnt)

        lay_mat.addWidget(grp_m)
        self.tabs.addTab(tab_mat, "Mudmat & Loads")

        main_layout.addWidget(self.tabs)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply_clicked)

        self.btn_create_3d = QPushButton("Create 3D Component")
        self.btn_create_3d.clicked.connect(self._on_create_clicked)

        self.btn_close = QPushButton("Close")
        self.btn_close.setObjectName("secondaryBtn")
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_create_3d)
        btn_layout.addWidget(self.btn_close)
        main_layout.addLayout(btn_layout)

    def _on_param_change(self):
        self.params.receiver_pattern = PigTrapReceiverPattern(self.combo_pattern.currentText())
        self.params.barrel_od_mm = self.spin_barrel_od.value()
        self.params.barrel_wt_mm = self.spin_barrel_wt.value()
        self.params.barrel_length_mm = self.spin_barrel_len.value()
        self.params.nominal_pipe_od_mm = self.spin_nom_od.value()
        self.params.nominal_pipe_wt_mm = self.spin_nom_wt.value()
        self.params.design_pressure_mpa = self.spin_press.value()
        self.params.y_branch_od_mm = self.spin_y_od.value()
        self.params.y_branch_wt_mm = self.spin_y_wt.value()
        self.params.kicker_line_od_mm = self.spin_kicker_od.value()
        self.params.valve_actuator_torque_knm = self.spin_torque.value()
        self.params.skid_length_mm = self.spin_len.value()
        self.params.skid_width_mm = self.spin_w.value()
        self.params.skirt_depth_mm = self.spin_skirt_d.value()
        self.params.soil_undrained_shear_kpa = self.spin_soil_su.value()
        self.params.thermal_expansion_thrust_kn = self.spin_thrust.value()
        self.params.submerged_weight_kn = self.spin_sub_wt.value()
        self.params.anode_count = self.spin_anode_cnt.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = SubseaPigReceiverSkidEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.receiver_applied.emit(self.params)
        self.pig_receiver_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.receiver_applied.emit(self.params)
        self.pig_receiver_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
