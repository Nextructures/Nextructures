"""
gui/dialogs/subsea_plr_barrel_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Subsea Pipeline Pig Launcher / Receiver (PLR) Barrel Skid (Tekla Component 1076).
Shortcut: Alt+Shift+4.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.subsea_plr_barrel_engine import (
    SubseaPlrBarrelParameters, SubseaPlrBarrelDesignReport,
    SubseaPlrBarrelEngine, PlrTrapType, ClosureDoorType
)


class SubseaPlrBarrelPreviewWidget(QFrame):
    """Live 2D CAD elevation & cross-section preview canvas for Subsea PLR Barrel Skid."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = SubseaPlrBarrelParameters()
        self.report = SubseaPlrBarrelEngine.calculate_design(self.params)

    def set_data(self, params: SubseaPlrBarrelParameters, report: SubseaPlrBarrelDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deepwater Seabed Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        seabed_y = int(h * 0.78)
        painter.fillRect(0, seabed_y, w, h - seabed_y, QColor("#334155"))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, seabed_y, w, seabed_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, seabed_y + 14, "Seabed Marine Sediment / Mudmat Bearing Plane")

        # Layout Centerline & Scale
        cx = w * 0.45
        skid_w_px = min(300.0, max(180.0, self.params.skid_length_m * 28.0))
        skid_h_px = min(75.0, max(45.0, self.params.skid_height_m * 20.0))
        skid_top_y = seabed_y - skid_h_px
        barrel_cl_y = skid_top_y + skid_h_px * 0.35

        # 1. Mudmat Base & Anti-Scour Skirt
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        mat_rect = QRectF(cx - skid_w_px / 2.0, seabed_y - 8.0, skid_w_px, 8.0)
        painter.drawRect(mat_rect)
        # Skirts
        painter.setPen(QPen(QColor("#0f172a"), 2))
        painter.drawLine(int(cx - skid_w_px / 2.0), seabed_y, int(cx - skid_w_px / 2.0), seabed_y + 18)
        painter.drawLine(int(cx + skid_w_px / 2.0), seabed_y, int(cx + skid_w_px / 2.0), seabed_y + 18)

        # 2. Structural Skid Girders
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 100)))
        painter.drawRect(QRectF(cx - skid_w_px / 2.0 + 10.0, skid_top_y, skid_w_px - 20.0, skid_h_px - 8.0))

        # 3. Sliding Saddles
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(QBrush(QColor(234, 179, 8, 140)))
        sad1_x = cx - skid_w_px / 4.0
        sad2_x = cx + skid_w_px / 4.0
        painter.drawRect(QRectF(sad1_x - 12.0, barrel_cl_y + 15.0, 24.0, (skid_top_y + skid_h_px - 8.0) - (barrel_cl_y + 15.0)))
        painter.drawRect(QRectF(sad2_x - 12.0, barrel_cl_y + 10.0, 24.0, (skid_top_y + skid_h_px - 8.0) - (barrel_cl_y + 10.0)))

        # 4. Major Barrel (Oversized Chamber)
        maj_r_px = min(28.0, max(14.0, self.params.major_barrel_od_mm / 30.0))
        maj_l_px = min(130.0, max(70.0, self.params.major_barrel_length_m * 22.0))
        maj_start_x = cx - skid_w_px / 2.0 + 35.0
        painter.setPen(QPen(QColor("#06b6d4"), 2))
        painter.setBrush(QBrush(QColor(6, 182, 212, 160)))
        painter.drawRect(QRectF(maj_start_x, barrel_cl_y - maj_r_px, maj_l_px, maj_r_px * 2.0))

        # 5. Quick-Opening Closure Door
        qoc_x = maj_start_x - 15.0
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor(249, 115, 22, 180)))
        painter.drawRoundedRect(QRectF(qoc_x, barrel_cl_y - maj_r_px - 4.0, 15.0, (maj_r_px + 4.0) * 2.0), 3, 3)

        # 6. Eccentric Cone Reducer
        min_r_px = min(22.0, max(10.0, self.params.minor_barrel_od_mm / 30.0))
        red_l_px = 30.0
        red_x = maj_start_x + maj_l_px
        red_path = QPainterPath()
        red_path.moveTo(red_x, barrel_cl_y - maj_r_px)
        red_path.lineTo(red_x + red_l_px, barrel_cl_y - min_r_px)
        red_path.lineTo(red_x + red_l_px, barrel_cl_y + maj_r_px) # Flat on bottom
        red_path.lineTo(red_x, barrel_cl_y + maj_r_px)
        red_path.closeSubpath()
        painter.setPen(QPen(QColor("#0891b2"), 2))
        painter.setBrush(QBrush(QColor(8, 145, 178, 150)))
        painter.drawPath(red_path)

        # 7. Minor Nominal Pipeline Barrel
        min_l_px = min(100.0, max(50.0, self.params.minor_barrel_length_m * 22.0))
        min_x = red_x + red_l_px
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor(239, 68, 68, 150)))
        painter.drawRect(QRectF(min_x, barrel_cl_y + maj_r_px - min_r_px * 2.0, min_l_px, min_r_px * 2.0))

        # 8. Kicker Line & Valve
        painter.setPen(QPen(QColor("#22c55e"), 2))
        painter.drawLine(int(maj_start_x + 30.0), int(barrel_cl_y - maj_r_px), int(maj_start_x + 30.0), int(barrel_cl_y - maj_r_px - 22.0))
        painter.drawLine(int(maj_start_x + 30.0), int(barrel_cl_y - maj_r_px - 22.0), int(maj_start_x + 90.0), int(barrel_cl_y - maj_r_px - 22.0))
        # Valve diamond
        v_cx = maj_start_x + 60.0
        v_cy = barrel_cl_y - maj_r_px - 22.0
        v_path = QPainterPath()
        v_path.moveTo(v_cx - 8.0, v_cy)
        v_path.lineTo(v_cx, v_cy - 7.0)
        v_path.lineTo(v_cx + 8.0, v_cy)
        v_path.lineTo(v_cx, v_cy + 7.0)
        v_path.closeSubpath()
        painter.setBrush(QBrush(QColor("#ea580c")))
        painter.drawPath(v_path)

        # Text Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8")))
        painter.drawText(15, 20, "Tekla Component 1076: Subsea Pipeline Pig Launcher / Receiver (PLR)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(15, 36, f"Trap: {self.params.trap_type.name} | Major: \u00d8{self.params.major_barrel_od_mm:.0f}mm ({self.params.major_barrel_wall_thk_mm:.0f}mm) | Minor: \u00d8{self.params.minor_barrel_od_mm:.0f}mm")
        painter.drawText(15, 52, f"Design Pressure: {self.params.design_pressure_mpa:.1f} MPa ({self.params.design_pressure_mpa * 10:.0f} bar) | Closure: {self.params.closure_type.name}")

        # Status Badge
        badge_col = QColor("#22c55e") if self.report.adequacy == "ADEQUATE" else QColor("#ef4444")
        painter.setBrush(QBrush(badge_col))
        painter.setPen(Qt.PenStyle.NoPen)
        badge_rect = QRectF(w - 110, 14, 96, 22)
        painter.drawRoundedRect(badge_rect, 4, 4)

        painter.setPen(QPen(QColor("#ffffff")))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"{self.report.adequacy}")

        # Metrics Footer
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#cbd5e1")))
        painter.drawText(15, h - 10, f"Hoop Stress: {self.report.major_barrel_hoop_stress_mpa:.1f} MPa (util {self.report.major_barrel_hoop_utilization:.2f}) | Closure Thrust: {self.report.closure_end_thrust_kn:.0f} kN | Mudmat: {self.report.soil_bearing_pressure_kpa:.1f} kPa")


class SubseaPlrBarrelDialog(QDialog):
    """Configuration Dialog for Subsea Pipeline Pig Launcher / Receiver (Component 1076)."""
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SubseaPlrBarrelParameters] = None):
        super().__init__(parent)
        self.params = params or SubseaPlrBarrelParameters()
        self.setWindowTitle("Subsea Pipeline Pig Launcher / Receiver (PLR) Barrel Skid (1076)")
        self.resize(780, 560)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; font-family: 'Segoe UI', sans-serif; }
            QTabWidget::pane { border: 1px solid #334155; background: #1e293b; border-radius: 4px; }
            QTabBar::tab { background: #0f172a; color: #94a3b8; padding: 7px 14px; border: 1px solid #334155; font-size: 11px; }
            QTabBar::tab:selected { background: #1e293b; color: #38bdf8; font-weight: bold; border-bottom: 2px solid #38bdf8; }
            QLabel { color: #cbd5e1; font-size: 11px; }
            QDoubleSpinBox, QComboBox, QLineEdit {
                background-color: #0f172a; border: 1px solid #334155; color: #f8fafc;
                border-radius: 3px; padding: 3px 6px; font-size: 11px;
            }
            QDoubleSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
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
        self.preview_widget = SubseaPlrBarrelPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Barrels & Reducer Sizing
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Trap Type:"), 0, 0)
        self.combo_trap = QComboBox()
        self.combo_trap.addItems(["PIG_LAUNCHER", "PIG_RECEIVER"])
        self.combo_trap.setCurrentText(self.params.trap_type.value)
        self.combo_trap.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_trap, 0, 1)

        l1.addWidget(QLabel("Closure Door Type:"), 0, 2)
        self.combo_closure = QComboBox()
        self.combo_closure.addItems(["CLAMP_RING_QUICK_OPENING", "THREADED_BREECH_LOCK"])
        self.combo_closure.setCurrentText(self.params.closure_type.value)
        self.combo_closure.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_closure, 0, 3)

        l1.addWidget(QLabel("Major Barrel OD (mm):"), 1, 0)
        self.spin_maj_od = QDoubleSpinBox()
        self.spin_maj_od.setRange(400.0, 1400.0)
        self.spin_maj_od.setValue(self.params.major_barrel_od_mm)
        self.spin_maj_od.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_maj_od, 1, 1)

        l1.addWidget(QLabel("Major Wall Thk (mm):"), 1, 2)
        self.spin_maj_thk = QDoubleSpinBox()
        self.spin_maj_thk.setRange(16.0, 70.0)
        self.spin_maj_thk.setValue(self.params.major_barrel_wall_thk_mm)
        self.spin_maj_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_maj_thk, 1, 3)

        l1.addWidget(QLabel("Minor Barrel OD (mm):"), 2, 0)
        self.spin_min_od = QDoubleSpinBox()
        self.spin_min_od.setRange(250.0, 1200.0)
        self.spin_min_od.setValue(self.params.minor_barrel_od_mm)
        self.spin_min_od.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_min_od, 2, 1)

        l1.addWidget(QLabel("Minor Wall Thk (mm):"), 2, 2)
        self.spin_min_thk = QDoubleSpinBox()
        self.spin_min_thk.setRange(12.0, 60.0)
        self.spin_min_thk.setValue(self.params.minor_barrel_wall_thk_mm)
        self.spin_min_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_min_thk, 2, 3)

        self.tabs.addTab(tab1, "Pressure Barrels & Reducer")

        # Tab 2: Pressure & Piping
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Design Pressure (MPa):"), 0, 0)
        self.spin_press = QDoubleSpinBox()
        self.spin_press.setRange(5.0, 60.0)
        self.spin_press.setValue(self.params.design_pressure_mpa)
        self.spin_press.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_press, 0, 1)

        l2.addWidget(QLabel("Design Factor F:"), 0, 2)
        self.spin_factor = QDoubleSpinBox()
        self.spin_factor.setRange(0.40, 0.80)
        self.spin_factor.setSingleStep(0.05)
        self.spin_factor.setValue(self.params.design_factor)
        self.spin_factor.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_factor, 0, 3)

        l2.addWidget(QLabel("Corrosion Allowance (mm):"), 1, 0)
        self.spin_ca = QDoubleSpinBox()
        self.spin_ca.setRange(0.0, 10.0)
        self.spin_ca.setValue(self.params.corrosion_allowance_mm)
        self.spin_ca.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_ca, 1, 1)

        l2.addWidget(QLabel("Kicker Line OD (mm):"), 1, 2)
        self.spin_kick_od = QDoubleSpinBox()
        self.spin_kick_od.setRange(80.0, 450.0)
        self.spin_kick_od.setValue(self.params.kicker_line_od_mm)
        self.spin_kick_od.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_kick_od, 1, 3)

        self.tabs.addTab(tab2, "Design Pressure & Process Piping")

        # Tab 3: Structural Skid & Mudmat
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Skid Length (m):"), 0, 0)
        self.spin_skid_l = QDoubleSpinBox()
        self.spin_skid_l.setRange(6.0, 20.0)
        self.spin_skid_l.setValue(self.params.skid_length_m)
        self.spin_skid_l.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_skid_l, 0, 1)

        l3.addWidget(QLabel("Skid Width (m):"), 0, 2)
        self.spin_skid_w = QDoubleSpinBox()
        self.spin_skid_w.setRange(2.5, 8.0)
        self.spin_skid_w.setValue(self.params.skid_width_m)
        self.spin_skid_w.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_skid_w, 0, 3)

        l3.addWidget(QLabel("Total Dry Mass (t):"), 1, 0)
        self.spin_mass = QDoubleSpinBox()
        self.spin_mass.setRange(10.0, 120.0)
        self.spin_mass.setValue(self.params.dry_mass_tonnes)
        self.spin_mass.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_mass, 1, 1)

        l3.addWidget(QLabel("Soil Bearing Allow (kPa):"), 1, 2)
        self.spin_soil = QDoubleSpinBox()
        self.spin_soil.setRange(20.0, 150.0)
        self.spin_soil.setValue(self.params.seabed_allowable_bearing_kpa)
        self.spin_soil.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_soil, 1, 3)

        self.tabs.addTab(tab3, "Structural Skid & Soil Bearing")

        # Dialog Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_apply = QPushButton("Apply (Alt+A)")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel", objectName="secondaryBtn")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        main_layout.addLayout(btn_layout)

    def _on_param_change(self):
        self.params.trap_type = PlrTrapType(self.combo_trap.currentText())
        self.params.closure_type = ClosureDoorType(self.combo_closure.currentText())
        self.params.major_barrel_od_mm = float(self.spin_maj_od.value())
        self.params.major_barrel_wall_thk_mm = float(self.spin_maj_thk.value())
        self.params.minor_barrel_od_mm = float(self.spin_min_od.value())
        self.params.minor_barrel_wall_thk_mm = float(self.spin_min_thk.value())
        self.params.design_pressure_mpa = float(self.spin_press.value())
        self.params.design_factor = float(self.spin_factor.value())
        self.params.corrosion_allowance_mm = float(self.spin_ca.value())
        self.params.kicker_line_od_mm = float(self.spin_kick_od.value())
        self.params.skid_length_m = float(self.spin_skid_l.value())
        self.params.skid_width_m = float(self.spin_skid_w.value())
        self.params.dry_mass_tonnes = float(self.spin_mass.value())
        self.params.seabed_allowable_bearing_kpa = float(self.spin_soil.value())

        self._recalculate()

    def _recalculate(self):
        report = SubseaPlrBarrelEngine.calculate_design(self.params)
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.create_elements_requested.emit(self.params)
