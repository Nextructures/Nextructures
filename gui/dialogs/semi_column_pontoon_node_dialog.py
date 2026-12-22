"""
gui/dialogs/semi_column_pontoon_node_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Semi-Submersible Column-to-Pontoon Node & Internal Bulkheads (Tekla Macro S65).
Shortcut: Alt+Shift+3.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.semi_column_pontoon_node_engine import (
    SemiColumnPontoonNodeParameters, SemiColumnPontoonNodeDesignReport,
    SemiColumnPontoonNodeEngine, ColumnCrossSectionType, BulkheadStiffenerType
)


class SemiColumnPontoonNodePreviewWidget(QFrame):
    """Live 2D CAD cross-section and elevation preview canvas for Semi-Sub Column-Pontoon Node."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = SemiColumnPontoonNodeParameters()
        self.report = SemiColumnPontoonNodeEngine.calculate_design(self.params)

    def set_data(self, params: SemiColumnPontoonNodeParameters, report: SemiColumnPontoonNodeDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Ocean Waterline Background & Depth Gradient
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        water_y = int(h * 0.28)
        painter.fillRect(0, water_y, w, h - water_y, QColor(14, 116, 144, 45))

        # Waterline dashed line
        pen_wl = QPen(QColor("#06b6d4"), 1, Qt.PenStyle.DashLine)
        painter.setPen(pen_wl)
        painter.drawLine(0, water_y, w, water_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, water_y - 4, f"Operating Waterline (Draft {self.params.operating_draft_m:.1f}m)")

        # Center reference coordinates
        cx = w * 0.38
        keel_y = h * 0.85
        
        # Scaling
        col_w_px = min(120.0, max(50.0, self.params.column_outer_dia_m * 6.0))
        pon_h_px = min(80.0, max(40.0, self.params.pontoon_depth_m * 6.0))
        pon_w_px = min(220.0, max(120.0, self.params.pontoon_stub_length_m * 12.0))
        deck_y = keel_y - pon_h_px
        col_top_y = deck_y - 100.0

        # 1. Pontoon Box Girder Body
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 130)))
        pon_rect = QRectF(cx - col_w_px / 2.0, deck_y, pon_w_px + col_w_px / 2.0, pon_h_px)
        painter.drawRect(pon_rect)

        # 2. Main Corner Column Shell
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(56, 189, 248, 140)))
        col_rect = QRectF(cx - col_w_px / 2.0, col_top_y, col_w_px, deck_y - col_top_y)
        painter.drawRect(col_rect)

        # 3. Corner Knuckle Transition Curvature (Insert Plate)
        r_knuckle_px = min(40.0, max(15.0, self.params.knuckle_radius_mm / 80.0))
        knuckle_path = QPainterPath()
        knuckle_path.moveTo(cx + col_w_px / 2.0, deck_y - r_knuckle_px)
        knuckle_path.quadTo(cx + col_w_px / 2.0, deck_y, cx + col_w_px / 2.0 + r_knuckle_px, deck_y)
        knuckle_path.lineTo(cx + col_w_px / 2.0, deck_y)
        knuckle_path.closeSubpath()
        painter.setPen(QPen(QColor("#06b6d4"), 2))
        painter.setBrush(QBrush(QColor("#06b6d4")))
        painter.drawPath(knuckle_path)

        # 4. Internal Watertight Bulkheads
        painter.setPen(QPen(QColor("#a855f7"), 2, Qt.PenStyle.DashLine))
        for i in range(min(4, self.params.num_watertight_bulkheads)):
            bx = cx + col_w_px / 2.0 + (i + 1) * (pon_w_px / (self.params.num_watertight_bulkheads + 1))
            painter.drawLine(int(bx), int(deck_y + 4), int(bx), int(keel_y - 4))
            
            # Access Manhole
            painter.setPen(QPen(QColor("#f97316"), 2))
            painter.drawEllipse(int(bx - 6), int(deck_y + pon_h_px / 2.0 - 6), 12, 12)
            painter.setPen(QPen(QColor("#a855f7"), 2, Qt.PenStyle.DashLine))

        # 5. Radial Diaphragms in Column Base
        painter.setPen(QPen(QColor("#eab308"), 1.5))
        painter.drawLine(int(cx), int(deck_y - 2), int(cx), int(keel_y - 4))
        painter.drawLine(int(cx - col_w_px / 4.0), int(deck_y + 10), int(cx + col_w_px / 4.0), int(deck_y + 10))

        # 6. Hydrostatic Pressure Inward Arrows at Keel
        painter.setPen(QPen(QColor("#ef4444"), 2))
        for ax in range(int(cx - col_w_px / 2.0 + 15), int(cx + pon_w_px), 30):
            painter.drawLine(ax, int(keel_y + 16), ax, int(keel_y + 3))

        # Header Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8")))
        painter.drawText(15, 20, "Tekla Macro S65: Semi-Sub Column-to-Pontoon Node & Bulkheads")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(15, 36, f"Column: \u00d8{self.params.column_outer_dia_m:.1f}m ({self.params.column_shell_thk_mm:.0f}mm) | Pontoon: {self.params.pontoon_width_m:.1f}x{self.params.pontoon_depth_m:.1f}m")
        painter.drawText(15, 52, f"Knuckle R: {self.params.knuckle_radius_mm:.0f}mm | Insert: {self.params.knuckle_insert_thk_mm:.0f}mm | Bulkheads: {self.params.num_watertight_bulkheads} WT")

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
        painter.drawText(15, h - 12, f"Wave Bending: {self.report.global_deck_bending_stress_mpa:.1f} MPa | Peak Hot-Spot: {self.report.hot_spot_peak_stress_mpa:.1f} MPa (SCF {self.report.stress_concentration_factor_scf:.2f}) | Hydro p: {self.report.hydrostatic_bottom_pressure_kpa:.1f} kPa")


class SemiColumnPontoonNodeDialog(QDialog):
    """Configuration Dialog for Semi-Submersible Column-Pontoon Node (Macro S65)."""
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[SemiColumnPontoonNodeParameters] = None):
        super().__init__(parent)
        self.params = params or SemiColumnPontoonNodeParameters()
        self.setWindowTitle("Semi-Submersible Column-to-Pontoon Node & Bulkheads (S65)")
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
        self.preview_widget = SemiColumnPontoonNodePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Column & Pontoon Geometry
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Column Cross-Section:"), 0, 0)
        self.combo_col_type = QComboBox()
        self.combo_col_type.addItems(["CIRCULAR_CYLINDER", "ROUNDED_RECTANGULAR"])
        self.combo_col_type.setCurrentText(self.params.column_type.value)
        self.combo_col_type.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_col_type, 0, 1)

        l1.addWidget(QLabel("Column Outer Dia (m):"), 0, 2)
        self.spin_col_d = QDoubleSpinBox()
        self.spin_col_d.setRange(8.0, 26.0)
        self.spin_col_d.setValue(self.params.column_outer_dia_m)
        self.spin_col_d.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_col_d, 0, 3)

        l1.addWidget(QLabel("Column Shell Thk (mm):"), 1, 0)
        self.spin_col_thk = QDoubleSpinBox()
        self.spin_col_thk.setRange(20.0, 90.0)
        self.spin_col_thk.setValue(self.params.column_shell_thk_mm)
        self.spin_col_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_col_thk, 1, 1)

        l1.addWidget(QLabel("Pontoon Width (m):"), 1, 2)
        self.spin_pon_w = QDoubleSpinBox()
        self.spin_pon_w.setRange(8.0, 30.0)
        self.spin_pon_w.setValue(self.params.pontoon_width_m)
        self.spin_pon_w.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_pon_w, 1, 3)

        l1.addWidget(QLabel("Pontoon Depth (m):"), 2, 0)
        self.spin_pon_h = QDoubleSpinBox()
        self.spin_pon_h.setRange(5.0, 16.0)
        self.spin_pon_h.setValue(self.params.pontoon_depth_m)
        self.spin_pon_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_pon_h, 2, 1)

        l1.addWidget(QLabel("Deck Plate Thk (mm):"), 2, 2)
        self.spin_deck_thk = QDoubleSpinBox()
        self.spin_deck_thk.setRange(18.0, 65.0)
        self.spin_deck_thk.setValue(self.params.pontoon_deck_thk_mm)
        self.spin_deck_thk.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_deck_thk, 2, 3)

        self.tabs.addTab(tab1, "Column & Pontoon Sizing")

        # Tab 2: Knuckle Transition & Internal Bulkheads
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Knuckle Radius (mm):"), 0, 0)
        self.spin_knuckle_r = QDoubleSpinBox()
        self.spin_knuckle_r.setRange(800.0, 6000.0)
        self.spin_knuckle_r.setValue(self.params.knuckle_radius_mm)
        self.spin_knuckle_r.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_knuckle_r, 0, 1)

        l2.addWidget(QLabel("Knuckle Insert Thk (mm):"), 0, 2)
        self.spin_knuckle_t = QDoubleSpinBox()
        self.spin_knuckle_t.setRange(25.0, 100.0)
        self.spin_knuckle_t.setValue(self.params.knuckle_insert_thk_mm)
        self.spin_knuckle_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_knuckle_t, 0, 3)

        l2.addWidget(QLabel("Num WT Bulkheads:"), 1, 0)
        self.spin_num_bulk = QSpinBox()
        self.spin_num_bulk.setRange(1, 6)
        self.spin_num_bulk.setValue(self.params.num_watertight_bulkheads)
        self.spin_num_bulk.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_num_bulk, 1, 1)

        l2.addWidget(QLabel("Bulkhead Thk (mm):"), 1, 2)
        self.spin_bulk_thk = QDoubleSpinBox()
        self.spin_bulk_thk.setRange(14.0, 45.0)
        self.spin_bulk_thk.setValue(self.params.bulkhead_plate_thk_mm)
        self.spin_bulk_thk.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_bulk_thk, 1, 3)

        l2.addWidget(QLabel("Column Radial Diaphragms:"), 2, 0)
        self.spin_radial_diag = QSpinBox()
        self.spin_radial_diag.setRange(4, 16)
        self.spin_radial_diag.setValue(self.params.num_column_radial_diaphragms)
        self.spin_radial_diag.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_radial_diag, 2, 1)

        l2.addWidget(QLabel("Manhole Coaming Dia (mm):"), 2, 2)
        self.spin_manhole = QDoubleSpinBox()
        self.spin_manhole.setRange(500.0, 1200.0)
        self.spin_manhole.setValue(self.params.manhole_dia_mm)
        self.spin_manhole.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_manhole, 2, 3)

        self.tabs.addTab(tab2, "Knuckle & Internal Bulkheads")

        # Tab 3: Loads & Hydrodynamics
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Operating Draft (m):"), 0, 0)
        self.spin_draft = QDoubleSpinBox()
        self.spin_draft.setRange(10.0, 40.0)
        self.spin_draft.setValue(self.params.operating_draft_m)
        self.spin_draft.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_draft, 0, 1)

        l3.addWidget(QLabel("Wave Prying Moment (kNm):"), 0, 2)
        self.spin_moment = QDoubleSpinBox()
        self.spin_moment.setRange(50000.0, 1200000.0)
        self.spin_moment.setValue(self.params.wave_prying_moment_knm)
        self.spin_moment.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_moment, 0, 3)

        l3.addWidget(QLabel("Wave Shear Force (kN):"), 1, 0)
        self.spin_shear = QDoubleSpinBox()
        self.spin_shear.setRange(5000.0, 80000.0)
        self.spin_shear.setValue(self.params.wave_shear_force_kn)
        self.spin_shear.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_shear, 1, 1)

        self.tabs.addTab(tab3, "Hydrodynamics & Wave Loads")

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
        self.params.column_type = ColumnCrossSectionType(self.combo_col_type.currentText())
        self.params.column_outer_dia_m = float(self.spin_col_d.value())
        self.params.column_shell_thk_mm = float(self.spin_col_thk.value())
        self.params.pontoon_width_m = float(self.spin_pon_w.value())
        self.params.pontoon_depth_m = float(self.spin_pon_h.value())
        self.params.pontoon_deck_thk_mm = float(self.spin_deck_thk.value())
        self.params.knuckle_radius_mm = float(self.spin_knuckle_r.value())
        self.params.knuckle_insert_thk_mm = float(self.spin_knuckle_t.value())
        self.params.num_watertight_bulkheads = int(self.spin_num_bulk.value())
        self.params.bulkhead_plate_thk_mm = float(self.spin_bulk_thk.value())
        self.params.num_column_radial_diaphragms = int(self.spin_radial_diag.value())
        self.params.manhole_dia_mm = float(self.spin_manhole.value())
        self.params.operating_draft_m = float(self.spin_draft.value())
        self.params.wave_prying_moment_knm = float(self.spin_moment.value())
        self.params.wave_shear_force_kn = float(self.spin_shear.value())

        self._recalculate()

    def _recalculate(self):
        report = SemiColumnPontoonNodeEngine.calculate_design(self.params)
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.create_elements_requested.emit(self.params)
