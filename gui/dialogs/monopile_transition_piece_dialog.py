"""
gui/dialogs/monopile_transition_piece_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Offshore Wind Monopile Transition Piece (TP) Connection (Tekla Macro S63).
Shortcut: Alt+Shift+5.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.monopile_transition_piece_engine import (
    MonopileTransitionPieceParameters, MonopileTransitionPieceDesignReport,
    MonopileTransitionPieceEngine, TpConnectionType, BoatLandingType
)


class MonopileTransitionPiecePreviewWidget(QFrame):
    """Live 2D CAD elevation preview canvas for Offshore Monopile Transition Piece."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = MonopileTransitionPieceParameters()
        self.report = MonopileTransitionPieceEngine.calculate_design(self.params)

    def set_data(self, params: MonopileTransitionPieceParameters, report: MonopileTransitionPieceDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Sky & Sea Surface Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        sea_y = int(h * 0.65)
        painter.fillRect(0, sea_y, w, h - sea_y, QColor(14, 116, 144, 50))
        painter.setPen(QPen(QColor("#06b6d4"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, sea_y, w, sea_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, sea_y - 4, "Mean Sea Level (LAT / MSL)")

        # Centerline & Elevation Scale
        cx = w * 0.45
        mp_w_px = min(75.0, max(40.0, self.params.monopile_outer_dia_m * 6.5))
        tp_w_px = mp_w_px * (self.params.tp_outer_dia_m / self.params.monopile_outer_dia_m)
        tp_h_px = min(170.0, max(110.0, self.params.tp_height_m * 5.2))
        ov_h_px = min(70.0, max(35.0, self.params.tp_overlap_length_m * 5.2))

        mud_y = h - 20.0
        mp_top_y = mud_y - 120.0
        tp_top_y = mp_top_y - (tp_h_px - ov_h_px)
        tp_bot_y = mp_top_y + ov_h_px

        # 1. XL Monopile Foundation (Steel Blue)
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 130)))
        painter.drawRect(QRectF(cx - mp_w_px / 2.0, mp_top_y, mp_w_px, mud_y - mp_top_y))

        # 2. Transition Piece Sleeve (Yellow Visibility Coating)
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(QBrush(QColor(234, 179, 8, 170)))
        painter.drawRect(QRectF(cx - tp_w_px / 2.0, tp_top_y, tp_w_px, tp_bot_y - tp_top_y))

        # 3. Connection Band (Grout or Bolted Flange)
        painter.setPen(QPen(QColor("#cbd5e1"), 2))
        painter.setBrush(QBrush(QColor("#ffffff")))
        if self.params.connection_type == TpConnectionType.GROUTED_CONNECTION_SHEAR_KEYS:
            painter.drawRect(QRectF(cx - tp_w_px / 2.0 - 2.0, mp_top_y, tp_w_px + 4.0, ov_h_px))
        else:
            painter.drawRect(QRectF(cx - tp_w_px / 2.0 - 6.0, mp_top_y + ov_h_px - 8.0, tp_w_px + 12.0, 14.0))

        # 4. External J-Tube Conduit
        j_x = cx + tp_w_px / 2.0 + 8.0
        painter.setPen(QPen(QColor("#06b6d4"), 2))
        painter.drawLine(int(j_x), int(tp_top_y + 15), int(j_x), int(mud_y - 10))
        # Lower curved J-bend
        j_bend = QPainterPath()
        j_bend.moveTo(j_x, mud_y - 10)
        j_bend.quadTo(j_x, mud_y + 5, j_x + 25.0, mud_y + 5)
        painter.drawPath(j_bend)

        # 5. Boat Landing & Fender Rub Rails
        if self.params.has_boat_landing:
            bl_x = cx - tp_w_px / 2.0 - 16.0
            painter.setPen(QPen(QColor("#ef4444"), 3))
            painter.drawLine(int(bl_x), int(sea_y - 35), int(bl_x), int(sea_y + 35))
            painter.drawLine(int(bl_x - 10), int(sea_y - 35), int(bl_x - 10), int(sea_y + 35))

        # 6. External Work Platform & Railing
        if self.params.has_external_platform:
            plat_y = tp_top_y + 15.0
            plat_w = tp_w_px * 1.5
            painter.setPen(QPen(QColor("#facc15"), 2))
            painter.drawRect(QRectF(cx - plat_w / 2.0, plat_y, plat_w, 4.0))
            # Handrail
            painter.setPen(QPen(QColor("#fb923c"), 1.5))
            painter.drawRect(QRectF(cx - plat_w / 2.0, plat_y - 14.0, plat_w, 14.0))

        # Text Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8")))
        painter.drawText(15, 20, "Tekla Macro S63: Offshore Wind Monopile Transition Piece (TP)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(15, 36, f"MP: \u00d8{self.params.monopile_outer_dia_m:.1f}m ({self.params.monopile_wall_thk_mm:.0f}mm) | TP: \u00d8{self.params.tp_outer_dia_m:.1f}m ({self.params.tp_wall_thk_mm:.0f}mm) | H: {self.params.tp_height_m:.1f}m")
        painter.drawText(15, 52, f"Connection: {self.params.connection_type.name} (Overlap {self.params.tp_overlap_length_m:.1f}m) | M_base: {self.params.extreme_overturning_moment_knm:.0f} kNm")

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
        painter.drawText(15, h - 8, f"TP Bending: {self.report.tp_shell_bending_stress_mpa:.1f} MPa (util {self.report.tp_shell_bending_utilization:.2f}) | Conn Shear: {self.report.connection_shear_stress_mpa:.2f} MPa | Ovalization: {self.report.ovalization_displacement_mm:.1f} mm")


class MonopileTransitionPieceDialog(QDialog):
    """Configuration Dialog for Offshore Monopile Transition Piece (Macro S63)."""
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[MonopileTransitionPieceParameters] = None):
        super().__init__(parent)
        self.params = params or MonopileTransitionPieceParameters()
        self.setWindowTitle("Offshore Wind Monopile Transition Piece (TP) Connection (S63)")
        self.resize(780, 560)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; color: #f8fafc; font-family: 'Segoe UI', sans-serif; }
            QTabWidget::pane { border: 1px solid #334155; background: #1e293b; border-radius: 4px; }
            QTabBar::tab { background: #0f172a; color: #94a3b8; padding: 7px 14px; border: 1px solid #334155; font-size: 11px; }
            QTabBar::tab:selected { background: #1e293b; color: #38bdf8; font-weight: bold; border-bottom: 2px solid #38bdf8; }
            QLabel { color: #cbd5e1; font-size: 11px; }
            QDoubleSpinBox, QSpinBox, QComboBox, QLineEdit {
                background-color: #0f172a; border: 1px solid #334155; color: #f8fafc;
                border-radius: 3px; padding: 3px 6px; font-size: 11px;
            }
            QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #38bdf8; }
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
        self.preview_widget = MonopileTransitionPiecePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Monopile & TP Sleeve Geometry
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Monopile Outer Dia (m):"), 0, 0)
        self.spin_mp_d = QDoubleSpinBox()
        self.spin_mp_d.setRange(6.0, 14.0)
        self.spin_mp_d.setValue(self.params.monopile_outer_dia_m)
        self.spin_mp_d.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_mp_d, 0, 1)

        l1.addWidget(QLabel("Monopile Wall Thk (mm):"), 0, 2)
        self.spin_mp_t = QDoubleSpinBox()
        self.spin_mp_t.setRange(40.0, 150.0)
        self.spin_mp_t.setValue(self.params.monopile_wall_thk_mm)
        self.spin_mp_t.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_mp_t, 0, 3)

        l1.addWidget(QLabel("TP Sleeve Outer Dia (m):"), 1, 0)
        self.spin_tp_d = QDoubleSpinBox()
        self.spin_tp_d.setRange(6.5, 15.0)
        self.spin_tp_d.setValue(self.params.tp_outer_dia_m)
        self.spin_tp_d.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_tp_d, 1, 1)

        l1.addWidget(QLabel("TP Sleeve Wall Thk (mm):"), 1, 2)
        self.spin_tp_t = QDoubleSpinBox()
        self.spin_tp_t.setRange(35.0, 140.0)
        self.spin_tp_t.setValue(self.params.tp_wall_thk_mm)
        self.spin_tp_t.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_tp_t, 1, 3)

        l1.addWidget(QLabel("TP Total Height (m):"), 2, 0)
        self.spin_tp_h = QDoubleSpinBox()
        self.spin_tp_h.setRange(15.0, 45.0)
        self.spin_tp_h.setValue(self.params.tp_height_m)
        self.spin_tp_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_tp_h, 2, 1)

        l1.addWidget(QLabel("Overlap Length (m):"), 2, 2)
        self.spin_overlap = QDoubleSpinBox()
        self.spin_overlap.setRange(5.0, 18.0)
        self.spin_overlap.setValue(self.params.tp_overlap_length_m)
        self.spin_overlap.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_overlap, 2, 3)

        self.tabs.addTab(tab1, "Monopile & TP Sleeve Sizing")

        # Tab 2: Connection & Secondary Steel
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Connection Type:"), 0, 0)
        self.combo_conn = QComboBox()
        self.combo_conn.addItems(["GROUTED_CONNECTION_SHEAR_KEYS", "BOLTED_L_FLANGE_RING"])
        self.combo_conn.setCurrentText(self.params.connection_type.value)
        self.combo_conn.currentTextChanged.connect(self._on_param_change)
        l2.addWidget(self.combo_conn, 0, 1)

        l2.addWidget(QLabel("Grout Gap Width (mm):"), 0, 2)
        self.spin_grout_w = QDoubleSpinBox()
        self.spin_grout_w.setRange(60.0, 250.0)
        self.spin_grout_w.setValue(self.params.annulus_grout_width_mm)
        self.spin_grout_w.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_grout_w, 0, 3)

        l2.addWidget(QLabel("Num Flange Bolts:"), 1, 0)
        self.spin_bolts = QSpinBox()
        self.spin_bolts.setRange(40, 200)
        self.spin_bolts.setValue(self.params.num_flange_bolts)
        self.spin_bolts.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_bolts, 1, 1)

        l2.addWidget(QLabel("J-Tube Outer Dia (mm):"), 1, 2)
        self.spin_jtube = QDoubleSpinBox()
        self.spin_jtube.setRange(250.0, 750.0)
        self.spin_jtube.setValue(self.params.j_tube_outer_dia_mm)
        self.spin_jtube.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_jtube, 1, 3)

        self.tabs.addTab(tab2, "Connection & Secondary Steel")

        # Tab 3: Dynamic Turbine Loads
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Overturning Moment (kNm):"), 0, 0)
        self.spin_moment = QDoubleSpinBox()
        self.spin_moment.setRange(40000.0, 600000.0)
        self.spin_moment.setValue(self.params.extreme_overturning_moment_knm)
        self.spin_moment.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_moment, 0, 1)

        l3.addWidget(QLabel("Base Shear Force (kN):"), 0, 2)
        self.spin_shear = QDoubleSpinBox()
        self.spin_shear.setRange(1000.0, 15000.0)
        self.spin_shear.setValue(self.params.extreme_base_shear_kn)
        self.spin_shear.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_shear, 0, 3)

        l3.addWidget(QLabel("Vertical Thrust (kN):"), 1, 0)
        self.spin_thrust = QDoubleSpinBox()
        self.spin_thrust.setRange(5000.0, 50000.0)
        self.spin_thrust.setValue(self.params.extreme_vertical_thrust_kn)
        self.spin_thrust.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_thrust, 1, 1)

        l3.addWidget(QLabel("Grout Strength fc (MPa):"), 1, 2)
        self.spin_fc = QDoubleSpinBox()
        self.spin_fc.setRange(60.0, 200.0)
        self.spin_fc.setValue(self.params.grout_compressive_strength_mpa)
        self.spin_fc.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_fc, 1, 3)

        self.tabs.addTab(tab3, "Turbine Dynamic Design Loads")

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
        self.params.connection_type = TpConnectionType(self.combo_conn.currentText())
        self.params.monopile_outer_dia_m = float(self.spin_mp_d.value())
        self.params.monopile_wall_thk_mm = float(self.spin_mp_t.value())
        self.params.tp_outer_dia_m = float(self.spin_tp_d.value())
        self.params.tp_wall_thk_mm = float(self.spin_tp_t.value())
        self.params.tp_height_m = float(self.spin_tp_h.value())
        self.params.tp_overlap_length_m = float(self.spin_overlap.value())
        self.params.annulus_grout_width_mm = float(self.spin_grout_w.value())
        self.params.num_flange_bolts = int(self.spin_bolts.value())
        self.params.j_tube_outer_dia_mm = float(self.spin_jtube.value())
        self.params.extreme_overturning_moment_knm = float(self.spin_moment.value())
        self.params.extreme_base_shear_kn = float(self.spin_shear.value())
        self.params.extreme_vertical_thrust_kn = float(self.spin_thrust.value())
        self.params.grout_compressive_strength_mpa = float(self.spin_fc.value())

        self._recalculate()

    def _recalculate(self):
        report = MonopileTransitionPieceEngine.calculate_design(self.params)
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.create_elements_requested.emit(self.params)
