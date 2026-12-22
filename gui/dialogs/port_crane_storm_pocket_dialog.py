"""
gui/dialogs/port_crane_storm_pocket_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Port Marine Quayside Container Crane Rail Trench & Storm Tie-Down Pin Pocket
(Tekla Macro S59).
Shortcut: Alt+Shift+0.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.port_crane_storm_pocket_engine import (
    PortCraneStormPocketParameters, PortCraneStormPocketReport,
    PortCraneStormPocketEngine, CraneRailProfile
)


class PortCraneStormPocketPreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Port Crane Macro S59."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = PortCraneStormPocketParameters()
        self.engine = PortCraneStormPocketEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: PortCraneStormPocketParameters, report: PortCraneStormPocketReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Quayside Concrete Deck Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        deck_y = int(h * 0.28)
        painter.fillRect(0, deck_y, w, h - deck_y, QColor("#1e293b"))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, deck_y, w, deck_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, deck_y - 8, "Quayside Container Terminal Reinforced Concrete Deck Level (+0.00)")

        # Geometry Center and Scaling
        cx = w * 0.48
        scale = 0.16

        trench_w_px = max(90.0, min(160.0, self.params.trench_width_mm * scale))
        trench_d_px = max(45.0, min(80.0, self.params.trench_depth_mm * scale))
        trench_bottom_y = deck_y + trench_d_px

        # 1. Concrete Trench Recess
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.setBrush(QBrush(QColor("#0f172a")))
        trench_rect = QRectF(cx - trench_w_px * 0.5, deck_y, trench_w_px, trench_d_px)
        painter.drawRect(trench_rect)

        # 2. Continuous Steel Sole Plate & Elastomeric Pad
        sole_w_px = max(55.0, min(110.0, self.params.sole_plate_width_mm * scale))
        painter.setPen(QPen(QColor("#475569"), 1))
        painter.setBrush(QBrush(QColor("#64748b")))
        painter.drawRect(QRectF(cx - sole_w_px * 0.5, trench_bottom_y - 12.0, sole_w_px, 6.0))

        # Grooved rubber pad
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawRect(QRectF(cx - 30.0, trench_bottom_y - 15.0, 60.0, 3.0))

        # 3. Continuous A120 Crane Rail Profile
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        # Simplified I-beam crane rail shape
        rail_path = QPainterPath()
        rail_base_y = trench_bottom_y - 15.0
        rail_top_y = rail_base_y - 30.0
        # Rail flange, web, head
        rail_path.moveTo(cx - 26.0, rail_base_y)
        rail_path.lineTo(cx + 26.0, rail_base_y)
        rail_path.lineTo(cx + 6.0, rail_base_y - 10.0)
        rail_path.lineTo(cx + 6.0, rail_top_y + 10.0)
        rail_path.lineTo(cx + 18.0, rail_top_y + 8.0)
        rail_path.lineTo(cx + 18.0, rail_top_y)
        rail_path.lineTo(cx - 18.0, rail_top_y)
        rail_path.lineTo(cx - 18.0, rail_top_y + 8.0)
        rail_path.lineTo(cx - 6.0, rail_top_y + 10.0)
        rail_path.lineTo(cx - 6.0, rail_base_y - 10.0)
        rail_path.closeSubpath()
        painter.drawPath(rail_path)

        # 4. Gantrex Rail Clips (Left and Right)
        painter.setPen(QPen(QColor("#d97706"), 1))
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawRect(QRectF(cx - 38.0, rail_base_y - 6.0, 10.0, 6.0))
        painter.drawRect(QRectF(cx + 28.0, rail_base_y - 6.0, 10.0, 6.0))

        # 5. Embedded Storm Tie-Down Steel Box Pocket
        pocket_w_px = max(80.0, min(140.0, self.params.pocket_width_mm * scale))
        pocket_d_px = max(90.0, min(150.0, self.params.pocket_depth_mm * scale))
        pocket_top_y = trench_bottom_y
        pocket_rect = QRectF(cx - pocket_w_px * 0.5, pocket_top_y, pocket_w_px, pocket_d_px)
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 80)))
        painter.drawRect(pocket_rect)

        # 6. Twin Forged Cheek Lugs & Alloy Storm Pin
        lug_h_px = 45.0
        lug_top_y = pocket_top_y + 20.0
        painter.setPen(QPen(QColor("#ca8a04"), 2))
        painter.setBrush(QBrush(QColor("#eab308")))
        painter.drawRect(QRectF(cx - 24.0, lug_top_y, 14.0, lug_h_px))
        painter.drawRect(QRectF(cx + 10.0, lug_top_y, 14.0, lug_h_px))

        # Red Alloy Tie-Down Pin
        pin_d_px = max(14.0, min(24.0, self.params.storm_pin_dia_mm * scale))
        pin_center_y = lug_top_y + 22.0
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#dc2626")))
        painter.drawEllipse(QRectF(cx - pin_d_px * 0.5, pin_center_y - pin_d_px * 0.5, pin_d_px, pin_d_px))

        # Uplift Arrow (T_storm)
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawLine(int(cx), int(pin_center_y), int(cx), int(deck_y - 15))
        painter.drawLine(int(cx), int(deck_y - 15), int(cx - 6), int(deck_y - 8))
        painter.drawLine(int(cx), int(deck_y - 15), int(cx + 6), int(deck_y - 8))
        painter.drawText(int(cx) + 10, int(deck_y) + 10, f"T={self.params.storm_uplift_force_kn:.0f}kN")

        # 7. Cast-In Anchor Rods & Bottom Embed Plate
        anchor_len_px = 55.0
        anchor_bottom_y = pocket_top_y + pocket_d_px + anchor_len_px
        painter.setPen(QPen(QColor("#94a3b8"), 2, Qt.PenStyle.SolidLine))
        painter.drawLine(int(cx - pocket_w_px * 0.35), int(pocket_top_y + pocket_d_px), int(cx - pocket_w_px * 0.35), int(anchor_bottom_y))
        painter.drawLine(int(cx + pocket_w_px * 0.35), int(pocket_top_y + pocket_d_px), int(cx + pocket_w_px * 0.35), int(anchor_bottom_y))
        # Bottom embed plate
        painter.setBrush(QBrush(QColor("#475569")))
        painter.drawRect(QRectF(cx - pocket_w_px * 0.45, anchor_bottom_y, pocket_w_px * 0.9, 8.0))

        # Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, f"Port Crane Rail & Storm Pocket S59: {self.params.rail_profile.value} Heavy Rail")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#e2e8f0"))
        painter.drawText(15, 40, f"Storm Uplift: {self.params.storm_uplift_force_kn:.0f} kN | Pin \u00d8{self.params.storm_pin_dia_mm:.0f}mm Shear Util: {self.report.pin_shear_utilization:.2f} | Lug Bearing Util: {self.report.lug_bearing_utilization:.2f}")
        painter.drawText(15, 55, f"Anchor Rods: {self.params.anchor_bolt_count}x M{self.params.anchor_bolt_dia_mm:.0f} (Util: {self.report.anchor_tension_utilization:.2f}) | Concrete Breakout Util: {self.report.concrete_breakout_utilization:.2f}")
        painter.drawText(15, 70, f"Operating Wheel Load: {self.params.crane_wheel_load_kn:.0f} kN | Rail Hertz Stress: {self.report.wheel_hertz_contact_mpa:.1f} MPa (Util: {self.report.wheel_contact_utilization:.2f})")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.is_adequate else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        badge_rect = QRectF(w - 180, 10, 165, 30)
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        badge_txt = "ADEQUATE" if self.report.is_adequate else "OVERSTRESSED"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"Status: {badge_txt}")


class PortCraneStormPocketDialog(QDialog):
    """
    Port Quayside Container Crane Rail Trench & Storm Tie-Down Pin Pocket Dialog (Macro S59).
    Shortcut: Alt+Shift+0.
    """
    pocket_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[PortCraneStormPocketParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Port Crane Rail Trench & Storm Tie-Down Pocket (S59)")
        self.resize(780, 520)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; }
            QTabWidget::pane { border: 1px solid #334155; background-color: #1e293b; }
            QTabBar::tab { background: #0f172a; color: #94a3b8; padding: 6px 14px; border: 1px solid #334155; }
            QTabBar::tab:selected { background: #1e293b; color: #38bdf8; font-weight: bold; }
            QLabel { color: #f8fafc; font-size: 11px; }
            QDoubleSpinBox, QComboBox { background-color: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 4px; padding: 3px; }
            QPushButton { background-color: #0284c7; color: white; border-radius: 4px; padding: 6px 14px; font-weight: bold; }
            QPushButton:hover { background-color: #0369a1; }
        """)

        self.params = params or PortCraneStormPocketParameters()
        self.engine = PortCraneStormPocketEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Header
        header = QLabel("Port Quayside Container Crane Rail Trench & Storm Pin Pocket (Macro S59)\n"
                        "Compliant with BS 6349, FEM 1.001, PIANC, AISC DG7, & ACI 318-19 [Alt+Shift+0]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        # Content Layout
        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_rail_tab()
        self._create_pocket_tab()
        self._create_anchors_tab()
        content_layout.addWidget(self.tabs, stretch=3)

        self.preview_widget = PortCraneStormPocketPreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=4)
        main_layout.addLayout(content_layout)

        # Results Summary Banner
        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_modify = QPushButton("Modify")
        btn_apply = QPushButton("Apply")
        btn_create = QPushButton("Create 3D")
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setStyleSheet("background-color: #475569;")

        btn_modify.clicked.connect(self._update_calculation)
        btn_apply.clicked.connect(self._apply)
        btn_create.clicked.connect(self._create_3d)
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(btn_modify)
        btn_layout.addWidget(btn_apply)
        btn_layout.addWidget(btn_create)
        btn_layout.addWidget(btn_cancel)
        main_layout.addLayout(btn_layout)

    def _create_rail_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Crane Rail Profile:"), 0, 0)
        self.combo_rail = QComboBox()
        self.combo_rail.addItems([e.value for e in CraneRailProfile])
        self.combo_rail.setCurrentText(self.params.rail_profile.value)
        self.combo_rail.currentTextChanged.connect(self._update_params)
        grid.addWidget(self.combo_rail, 0, 1)

        grid.addWidget(QLabel("Trench Width (mm):"), 1, 0)
        self.spin_tr_w = QDoubleSpinBox()
        self.spin_tr_w.setRange(450.0, 1200.0)
        self.spin_tr_w.setValue(self.params.trench_width_mm)
        self.spin_tr_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tr_w, 1, 1)

        grid.addWidget(QLabel("Trench Depth (mm):"), 2, 0)
        self.spin_tr_d = QDoubleSpinBox()
        self.spin_tr_d.setRange(200.0, 700.0)
        self.spin_tr_d.setValue(self.params.trench_depth_mm)
        self.spin_tr_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_tr_d, 2, 1)

        grid.addWidget(QLabel("Wheel Load (kN):"), 3, 0)
        self.spin_wheel = QDoubleSpinBox()
        self.spin_wheel.setRange(150.0, 1500.0)
        self.spin_wheel.setValue(self.params.crane_wheel_load_kn)
        self.spin_wheel.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_wheel, 3, 1)

        grid.addWidget(QLabel("Wheel Diameter (mm):"), 4, 0)
        self.spin_wheel_dia = QDoubleSpinBox()
        self.spin_wheel_dia.setRange(500.0, 1400.0)
        self.spin_wheel_dia.setValue(self.params.wheel_diameter_mm)
        self.spin_wheel_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_wheel_dia, 4, 1)

        grid.setRowStretch(5, 1)
        self.tabs.addTab(tab, "Rail & Trench")

    def _create_pocket_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Storm Uplift Force (kN):"), 0, 0)
        self.spin_uplift = QDoubleSpinBox()
        self.spin_uplift.setRange(500.0, 10000.0)
        self.spin_uplift.setSingleStep(200.0)
        self.spin_uplift.setValue(self.params.storm_uplift_force_kn)
        self.spin_uplift.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_uplift, 0, 1)

        grid.addWidget(QLabel("Storm Pin Diameter (mm):"), 1, 0)
        self.spin_pin_dia = QDoubleSpinBox()
        self.spin_pin_dia.setRange(100.0, 300.0)
        self.spin_pin_dia.setValue(self.params.storm_pin_dia_mm)
        self.spin_pin_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pin_dia, 1, 1)

        grid.addWidget(QLabel("Lug Thickness (mm):"), 2, 0)
        self.spin_lug_thk = QDoubleSpinBox()
        self.spin_lug_thk.setRange(30.0, 120.0)
        self.spin_lug_thk.setValue(self.params.lug_thickness_mm)
        self.spin_lug_thk.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_lug_thk, 2, 1)

        grid.addWidget(QLabel("Pocket Breadth (mm):"), 3, 0)
        self.spin_pkt_w = QDoubleSpinBox()
        self.spin_pkt_w.setRange(400.0, 1200.0)
        self.spin_pkt_w.setValue(self.params.pocket_width_mm)
        self.spin_pkt_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pkt_w, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Storm Pin & Lugs")

    def _create_anchors_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Anchor Bolt Count:"), 0, 0)
        self.spin_bolt_cnt = QDoubleSpinBox()
        self.spin_bolt_cnt.setRange(4.0, 16.0)
        self.spin_bolt_cnt.setDecimals(0)
        self.spin_bolt_cnt.setValue(float(self.params.anchor_bolt_count))
        self.spin_bolt_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_bolt_cnt, 0, 1)

        grid.addWidget(QLabel("Anchor Bolt Dia (mm):"), 1, 0)
        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(30.0, 80.0)
        self.spin_bolt_dia.setValue(self.params.anchor_bolt_dia_mm)
        self.spin_bolt_dia.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_bolt_dia, 1, 1)

        grid.addWidget(QLabel("Embedment Depth (mm):"), 2, 0)
        self.spin_embed = QDoubleSpinBox()
        self.spin_embed.setRange(500.0, 2500.0)
        self.spin_embed.setValue(self.params.embedment_depth_mm)
        self.spin_embed.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_embed, 2, 1)

        grid.addWidget(QLabel("Concrete f'ck (MPa):"), 3, 0)
        self.spin_fck = QDoubleSpinBox()
        self.spin_fck.setRange(25.0, 80.0)
        self.spin_fck.setValue(self.params.concrete_fck_mpa)
        self.spin_fck.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_fck, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Concrete & Anchors")

    def _update_params(self):
        self.params.rail_profile = CraneRailProfile(self.combo_rail.currentText())
        self.params.trench_width_mm = self.spin_tr_w.value()
        self.params.trench_depth_mm = self.spin_tr_d.value()
        self.params.crane_wheel_load_kn = self.spin_wheel.value()
        self.params.wheel_diameter_mm = self.spin_wheel_dia.value()
        self.params.storm_uplift_force_kn = self.spin_uplift.value()
        self.params.storm_pin_dia_mm = self.spin_pin_dia.value()
        self.params.lug_thickness_mm = self.spin_lug_thk.value()
        self.params.pocket_width_mm = self.spin_pkt_w.value()
        self.params.anchor_bolt_count = int(self.spin_bolt_cnt.value())
        self.params.anchor_bolt_dia_mm = self.spin_bolt_dia.value()
        self.params.embedment_depth_mm = self.spin_embed.value()
        self.params.concrete_fck_mpa = self.spin_fck.value()
        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Storm Pin Shear: {self.report.pin_shear_stress_mpa:.1f} MPa / {self.report.allowable_pin_shear_mpa:.1f} MPa (Util: {self.report.pin_shear_utilization:.2f}) | Lug Bearing: {self.report.lug_bearing_stress_mpa:.1f} MPa (Util: {self.report.lug_bearing_utilization:.2f})<br>"
            f"* Anchor Rods Tension: {self.report.anchor_rods_tension_stress_mpa:.1f} MPa / {self.report.allowable_anchor_stress_mpa:.1f} MPa (Util: {self.report.anchor_tension_utilization:.2f})<br>"
            f"* Concrete Pullout Breakout Capacity: {self.report.concrete_cone_capacity_kn:.1f} kN (Util: {self.report.concrete_breakout_utilization:.2f}) | Rail Hertz Stress: {self.report.wheel_hertz_contact_mpa:.1f} MPa (Util: {self.report.wheel_contact_utilization:.2f})"
        )

    def _apply(self):
        self._update_calculation()
        self.pocket_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
