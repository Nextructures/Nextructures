"""
gui/dialogs/floating_drydock_pontoon_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Marine Floating Drydock / Caisson Gate Pontoon Frame (Tekla Component 1077).
Shortcut: Alt+Shift+6.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.floating_drydock_pontoon_engine import (
    FloatingDrydockPontoonParameters, FloatingDrydockPontoonDesignReport,
    FloatingDrydockPontoonEngine, DrydockFramingType, KeelBlockArrangement
)


class FloatingDrydockPontoonPreviewWidget(QFrame):
    """Live 2D CAD cross-section preview canvas for Marine Floating Drydock Pontoon."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = FloatingDrydockPontoonParameters()
        self.report = FloatingDrydockPontoonEngine.calculate_design(self.params)

    def set_data(self, params: FloatingDrydockPontoonParameters, report: FloatingDrydockPontoonDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Seawater Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        sub_draft_px = min(120.0, max(60.0, self.params.maximum_submergence_draft_m * 6.5))
        keel_y = h * 0.85
        water_y = int(keel_y - sub_draft_px)
        painter.fillRect(0, water_y, w, int(keel_y - water_y), QColor(14, 116, 144, 45))
        painter.setPen(QPen(QColor("#06b6d4"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, water_y, w, water_y)
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, water_y - 4, f"Max Submergence Waterline ({self.params.maximum_submergence_draft_m:.1f}m Draft)")

        # Layout Centerline & Scale
        cx = w * 0.50
        b_clear_px = min(220.0, max(140.0, self.params.pontoon_clear_breadth_m * 5.0))
        w_wing_px = min(40.0, max(22.0, self.params.wing_wall_width_m * 5.0))
        h_pon_px = min(40.0, max(24.0, self.params.pontoon_depth_m * 5.5))
        h_wing_px = min(120.0, max(65.0, self.params.wing_wall_height_m * 5.5))

        deck_y = keel_y - h_pon_px
        wing_top_y = deck_y - h_wing_px
        total_w_px = b_clear_px + 2.0 * w_wing_px

        # 1. Main Pontoon Hull Box (Bottom Keel to Top Dock Deck)
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 130)))
        pon_rect = QRectF(cx - total_w_px / 2.0, deck_y, total_w_px, h_pon_px)
        painter.drawRect(pon_rect)

        # 2. Port & Starboard Wing Wall Towers
        painter.setPen(QPen(QColor("#06b6d4"), 2))
        painter.setBrush(QBrush(QColor(6, 182, 212, 140)))
        port_wing = QRectF(cx - total_w_px / 2.0, wing_top_y, w_wing_px, h_wing_px)
        stbd_wing = QRectF(cx + total_w_px / 2.0 - w_wing_px, wing_top_y, w_wing_px, h_wing_px)
        painter.drawRect(port_wing)
        painter.drawRect(stbd_wing)

        # 3. Centerline Keel Block
        painter.setPen(QPen(QColor("#eab308"), 2))
        painter.setBrush(QBrush(QColor(234, 179, 8, 200)))
        keel_block_rect = QRectF(cx - 10.0, deck_y - 12.0, 20.0, 12.0)
        painter.drawRect(keel_block_rect)

        # Bilge Blocks
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor(249, 115, 22, 180)))
        painter.drawRect(QRectF(cx - b_clear_px / 4.0 - 8.0, deck_y - 10.0, 16.0, 10.0))
        painter.drawRect(QRectF(cx + b_clear_px / 4.0 - 8.0, deck_y - 10.0, 16.0, 10.0))

        # 4. Docking Vessel Hull Phantom (Dotted outline in dock basin)
        painter.setPen(QPen(QColor("#94a3b8"), 1.5, Qt.PenStyle.DashLine))
        vessel_path = QPainterPath()
        vessel_path.moveTo(cx - b_clear_px * 0.38, deck_y - 50.0)
        vessel_path.lineTo(cx - b_clear_px * 0.20, deck_y - 12.0)
        vessel_path.lineTo(cx + b_clear_px * 0.20, deck_y - 12.0)
        vessel_path.lineTo(cx + b_clear_px * 0.38, deck_y - 50.0)
        painter.drawPath(vessel_path)

        # 5. Internal Ballast Bulkheads in Pontoon
        painter.setPen(QPen(QColor("#a855f7"), 1.5, Qt.PenStyle.DashDotLine))
        for i in range(1, 4):
            comp_x = cx - total_w_px / 2.0 + i * (total_w_px / 4.0)
            painter.drawLine(int(comp_x), int(deck_y + 2), int(comp_x), int(keel_y - 2))

        # 6. Hydrostatic Bottom Pressure Arrows
        painter.setPen(QPen(QColor("#ef4444"), 2))
        for px_arr in range(int(cx - total_w_px / 2.0 + 15), int(cx + total_w_px / 2.0), 30):
            painter.drawLine(px_arr, int(keel_y + 14), px_arr, int(keel_y + 2))

        # Text Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8")))
        painter.drawText(15, 20, "Tekla Component 1077: Marine Floating Drydock Pontoon & Wing Walls")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.drawText(15, 36, f"Clear Breadth: {self.params.pontoon_clear_breadth_m:.1f}m | Pontoon Depth: {self.params.pontoon_depth_m:.1f}m | Wing Wall: {self.params.wing_wall_width_m:.1f}x{self.params.wing_wall_height_m:.1f}m")
        painter.drawText(15, 52, f"Keel Load: {self.params.rated_vessel_keel_load_kn_m:.0f} kN/m | Section Length: {self.params.module_section_length_m:.1f}m | Submergence: {self.params.maximum_submergence_draft_m:.1f}m")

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
        painter.drawText(15, h - 8, f"Transverse Bending: {self.report.transverse_keel_bending_stress_mpa:.1f} MPa (util {self.report.transverse_bending_utilization:.2f}) | Keel p: {self.report.hydrostatic_bottom_pressure_kpa:.1f} kPa | Net Lift: {self.report.net_lifting_capacity_tonnes:.0f} t")


class FloatingDrydockPontoonDialog(QDialog):
    """Configuration Dialog for Marine Floating Drydock Pontoon (Component 1077)."""
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[FloatingDrydockPontoonParameters] = None):
        super().__init__(parent)
        self.params = params or FloatingDrydockPontoonParameters()
        self.setWindowTitle("Marine Floating Drydock Pontoon Truss Frame (1077)")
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
        self.preview_widget = FloatingDrydockPontoonPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Pontoon & Wing Wall Sizing
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Framing Architecture:"), 0, 0)
        self.combo_framing = QComboBox()
        self.combo_framing.addItems(["TRANSVERSE_WARREN_TRUSS", "LONGITUDINALLY_FRAMED_BOX"])
        self.combo_framing.setCurrentText(self.params.framing_type.value)
        self.combo_framing.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_framing, 0, 1)

        l1.addWidget(QLabel("Block Layout:"), 0, 2)
        self.combo_block = QComboBox()
        self.combo_block.addItems(["CENTERLINE_AND_BILGE_BLOCKS", "CONTINUOUS_CENTERLINE_CUSHION"])
        self.combo_block.setCurrentText(self.params.block_layout.value)
        self.combo_block.currentTextChanged.connect(self._on_param_change)
        l1.addWidget(self.combo_block, 0, 3)

        l1.addWidget(QLabel("Pontoon Clear Breadth (m):"), 1, 0)
        self.spin_breadth = QDoubleSpinBox()
        self.spin_breadth.setRange(20.0, 70.0)
        self.spin_breadth.setValue(self.params.pontoon_clear_breadth_m)
        self.spin_breadth.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_breadth, 1, 1)

        l1.addWidget(QLabel("Pontoon Depth (m):"), 1, 2)
        self.spin_pon_h = QDoubleSpinBox()
        self.spin_pon_h.setRange(3.0, 8.0)
        self.spin_pon_h.setValue(self.params.pontoon_depth_m)
        self.spin_pon_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_pon_h, 1, 3)

        l1.addWidget(QLabel("Wing Wall Width (m):"), 2, 0)
        self.spin_wing_w = QDoubleSpinBox()
        self.spin_wing_w.setRange(2.5, 7.0)
        self.spin_wing_w.setValue(self.params.wing_wall_width_m)
        self.spin_wing_w.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_wing_w, 2, 1)

        l1.addWidget(QLabel("Wing Wall Height (m):"), 2, 2)
        self.spin_wing_h = QDoubleSpinBox()
        self.spin_wing_h.setRange(8.0, 20.0)
        self.spin_wing_h.setValue(self.params.wing_wall_height_m)
        self.spin_wing_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_wing_h, 2, 3)

        self.tabs.addTab(tab1, "Pontoon & Wing Wall Sizing")

        # Tab 2: Plating & Compartments
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Dock Deck Plate (mm):"), 0, 0)
        self.spin_deck_t = QDoubleSpinBox()
        self.spin_deck_t.setRange(14.0, 45.0)
        self.spin_deck_t.setValue(self.params.dock_deck_plate_thk_mm)
        self.spin_deck_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_deck_t, 0, 1)

        l2.addWidget(QLabel("Bottom Keel Plate (mm):"), 0, 2)
        self.spin_keel_t = QDoubleSpinBox()
        self.spin_keel_t.setRange(14.0, 45.0)
        self.spin_keel_t.setValue(self.params.bottom_keel_plate_thk_mm)
        self.spin_keel_t.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_keel_t, 0, 3)

        l2.addWidget(QLabel("Section Length (m):"), 1, 0)
        self.spin_sec_len = QDoubleSpinBox()
        self.spin_sec_len.setRange(12.0, 60.0)
        self.spin_sec_len.setValue(self.params.module_section_length_m)
        self.spin_sec_len.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_sec_len, 1, 1)

        l2.addWidget(QLabel("Num WT Compartments:"), 1, 2)
        self.spin_num_comp = QSpinBox()
        self.spin_num_comp.setRange(2, 8)
        self.spin_num_comp.setValue(self.params.num_watertight_compartments)
        self.spin_num_comp.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_num_comp, 1, 3)

        self.tabs.addTab(tab2, "Hull Plating & Compartments")

        # Tab 3: Loads & Submergence
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Vessel Keel Load (kN/m):"), 0, 0)
        self.spin_keel_load = QDoubleSpinBox()
        self.spin_keel_load.setRange(500.0, 6000.0)
        self.spin_keel_load.setValue(self.params.rated_vessel_keel_load_kn_m)
        self.spin_keel_load.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_keel_load, 0, 1)

        l3.addWidget(QLabel("Max Submergence Draft (m):"), 0, 2)
        self.spin_sub_draft = QDoubleSpinBox()
        self.spin_sub_draft.setRange(8.0, 25.0)
        self.spin_sub_draft.setValue(self.params.maximum_submergence_draft_m)
        self.spin_sub_draft.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_sub_draft, 0, 3)

        self.tabs.addTab(tab3, "Docking Loads & Submergence")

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
        self.params.framing_type = DrydockFramingType(self.combo_framing.currentText())
        self.params.block_layout = KeelBlockArrangement(self.combo_block.currentText())
        self.params.pontoon_clear_breadth_m = float(self.spin_breadth.value())
        self.params.pontoon_depth_m = float(self.spin_pon_h.value())
        self.params.wing_wall_width_m = float(self.spin_wing_w.value())
        self.params.wing_wall_height_m = float(self.spin_wing_h.value())
        self.params.dock_deck_plate_thk_mm = float(self.spin_deck_t.value())
        self.params.bottom_keel_plate_thk_mm = float(self.spin_keel_t.value())
        self.params.module_section_length_m = float(self.spin_sec_len.value())
        self.params.num_watertight_compartments = int(self.spin_num_comp.value())
        self.params.rated_vessel_keel_load_kn_m = float(self.spin_keel_load.value())
        self.params.maximum_submergence_draft_m = float(self.spin_sub_draft.value())

        self._recalculate()

    def _recalculate(self):
        report = FloatingDrydockPontoonEngine.calculate_design(self.params)
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.create_elements_requested.emit(self.params)
