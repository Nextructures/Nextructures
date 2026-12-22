"""
gui/dialogs/marine_breakwater_caisson_node_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Marine Deepwater Breakwater Cellular Caisson Joint & Jarlan Wall
(Tekla Component S60).
Shortcut: Ctrl+Alt+4.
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

from core.marine_breakwater_caisson_node_engine import (
    MarineBreakwaterCaissonNodeParameters, MarineBreakwaterCaissonNodeReport,
    MarineBreakwaterCaissonNodeEngine, BreakwaterCaissonType
)


class MarineBreakwaterCaissonNodePreviewWidget(QFrame):
    """Live 2D CAD elevation/plan cross-section preview canvas for Marine Breakwater Caisson S60."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(440, 270)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = MarineBreakwaterCaissonNodeParameters()
        self.engine = MarineBreakwaterCaissonNodeEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: MarineBreakwaterCaissonNodeParameters, report: MarineBreakwaterCaissonNodeReport):
        self.params = params
        self.report = report
        self.update()

    def update_data(self, params: MarineBreakwaterCaissonNodeParameters, report: MarineBreakwaterCaissonNodeReport):
        self.set_data(params, report)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Marine Seawater Background
        painter.fillRect(0, 0, w, h, QColor("#081326"))
        cx = w * 0.46
        cy = h * 0.54

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 38000.0, h / 32000.0)

        # 1. Seabed Crushed Rock / Gravel Bedding Berm
        bed_w = (self.params.caisson_width_mm + 12000.0) * scale
        bed_h = 16.0
        bed_y = cy + (self.params.caisson_height_mm * 0.5) * scale
        painter.setPen(QPen(QColor("#78716c"), 1))
        painter.setBrush(QBrush(QColor("#44403c")))
        painter.drawRect(QRectF(cx - bed_w * 0.5, bed_y, bed_w, bed_h))

        # 2. Main Cellular Reinforced Concrete Caisson Body
        c_w_px = max(90.0, self.params.caisson_width_mm * scale)
        c_h_px = max(70.0, self.params.caisson_height_mm * scale)
        caisson_rect = QRectF(cx - c_w_px * 0.5, bed_y - c_h_px, c_w_px, c_h_px)

        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(caisson_rect)

        # Bottom Keel Slab
        slab_h_px = max(6.0, self.params.bottom_slab_thk_mm * scale)
        painter.setPen(QPen(QColor("#cbd5e1"), 1))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(cx - c_w_px * 0.5, bed_y - slab_h_px, c_w_px, slab_h_px))

        # 3. Internal Ballast Cells & Dividing Bulkheads
        cell_cols = min(6, max(2, self.params.cell_count_y))
        cell_w = c_w_px / cell_cols
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor(245, 158, 11, 30)))  # Sand ballast infill
        for col in range(cell_cols):
            x_left = cx - c_w_px * 0.5 + col * cell_w
            if col > 0:
                painter.drawLine(QPointF(x_left, bed_y - c_h_px), QPointF(x_left, bed_y - slab_h_px))
            # Ballast sand fill
            painter.drawRect(QRectF(x_left + 2, bed_y - c_h_px + 8, cell_w - 4, c_h_px - slab_h_px - 10))

        # 4. Jarlan Perforated Wave Dissipation Chamber (Seaward Front)
        jarlan_w_px = max(18.0, self.params.jarlan_chamber_width_mm * scale)
        jarlan_x = cx - c_w_px * 0.5
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 50)))
        painter.drawRect(QRectF(jarlan_x, bed_y - c_h_px, jarlan_w_px, c_h_px - slab_h_px))

        # Perforation Dissipation Slots (vertical dashes)
        painter.setPen(QPen(QColor("#0284c7"), 2, Qt.PenStyle.DotLine))
        for y_slot in range(int(bed_y - c_h_px + 10), int(bed_y - slab_h_px - 5), 14):
            painter.drawLine(QPointF(jarlan_x + 3, y_slot), QPointF(jarlan_x + jarlan_w_px - 3, y_slot))

        # 5. Bullnose Wave-Return Curved Parapet (Crown Wall)
        parapet_h_px = max(15.0, self.params.parapet_height_mm * scale)
        parapet_top_y = bed_y - c_h_px - parapet_h_px

        bullnose_path = QPainterPath()
        bullnose_path.moveTo(jarlan_x, bed_y - c_h_px)
        bullnose_path.lineTo(jarlan_x, parapet_top_y + 8)
        # Curve out for wave deflector
        bullnose_path.quadTo(jarlan_x - 12, parapet_top_y, jarlan_x + 10, parapet_top_y)
        bullnose_path.lineTo(jarlan_x + 30, parapet_top_y)
        bullnose_path.lineTo(jarlan_x + 30, bed_y - c_h_px)
        bullnose_path.closeSubpath()

        painter.setPen(QPen(QColor("#e2e8f0"), 2))
        painter.setBrush(QBrush(QColor("#475569")))
        painter.drawPath(bullnose_path)

        # 6. Incident Goda Breaking Wave Action Vector
        wave_y = bed_y - c_h_px * 0.65
        wave_start_x = jarlan_x - 65.0
        wave_end_x = jarlan_x - 4.0
        painter.setPen(QPen(QColor("#38bdf8"), 3))
        painter.drawLine(QPointF(wave_start_x, wave_y), QPointF(wave_end_x, wave_y))
        painter.drawLine(QPointF(wave_end_x, wave_y), QPointF(wave_end_x - 10, wave_y - 6))
        painter.drawLine(QPointF(wave_end_x, wave_y), QPointF(wave_end_x - 10, wave_y + 6))

        # Water level indicator
        painter.setPen(QPen(QColor("#06b6d4"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(20, wave_y - 12), QPointF(jarlan_x, wave_y - 12))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#22d3ee"))
        painter.drawText(QPointF(25, wave_y - 16), f"SWL (d={self.params.water_depth_at_toe_m:.1f}m, Hs={self.params.significant_wave_height_m:.1f}m)")

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "MARINE BREAKWATER CAISSON NODE (S60)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"{self.params.caisson_length_mm/1000:.0f}m x {self.params.caisson_width_mm/1000:.0f}m x {self.params.caisson_height_mm/1000:.0f}m Cellular Caisson | Jarlan Porosity {self.params.jarlan_porosity_percent:.0f}%")
        painter.drawText(12, 54, f"Wave Force: {self.report.total_wave_force_kn:.0f} kN | Slide Util: {self.report.sliding_utilization:.2f} | OT Ratio: {self.report.overturning_ratio:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class MarineBreakwaterCaissonNodeDialog(QDialog):
    """Tekla Structures Dialog for Marine Breakwater Caisson Node & Jarlan Wall (Component S60)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    breakwater_applied = Signal(object)

    def __init__(self, params: Optional[MarineBreakwaterCaissonNodeParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or MarineBreakwaterCaissonNodeParameters()
        self.setWindowTitle("Marine Breakwater Caisson Node & Jarlan Wall (S60) [Ctrl+Alt+4]")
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

        # Live Canvas
        self.preview_widget = MarineBreakwaterCaissonNodePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tabbed Configuration
        self.tabs = QTabWidget(self)
        main_layout.addWidget(self.tabs, stretch=1)

        # Tab 1: Caisson Cellular Geometry
        tab1 = QWidget()
        l1 = QGridLayout(tab1)
        l1.setContentsMargins(10, 10, 10, 10)
        l1.setSpacing(8)

        l1.addWidget(QLabel("Caisson Length (mm):"), 0, 0)
        self.spin_c_len = QDoubleSpinBox()
        self.spin_c_len.setRange(15000.0, 50000.0)
        self.spin_c_len.setValue(self.params.caisson_length_mm)
        self.spin_c_len.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_c_len, 0, 1)

        l1.addWidget(QLabel("Caisson Width (mm):"), 0, 2)
        self.spin_c_w = QDoubleSpinBox()
        self.spin_c_w.setRange(12000.0, 35000.0)
        self.spin_c_w.setValue(self.params.caisson_width_mm)
        self.spin_c_w.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_c_w, 0, 3)

        l1.addWidget(QLabel("Caisson Height (mm):"), 1, 0)
        self.spin_c_h = QDoubleSpinBox()
        self.spin_c_h.setRange(12000.0, 35000.0)
        self.spin_c_h.setValue(self.params.caisson_height_mm)
        self.spin_c_h.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_c_h, 1, 1)

        l1.addWidget(QLabel("Outer Wall Thk (mm):"), 1, 2)
        self.spin_wall_t = QDoubleSpinBox()
        self.spin_wall_t.setRange(400.0, 1500.0)
        self.spin_wall_t.setValue(self.params.outer_wall_thk_mm)
        self.spin_wall_t.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_wall_t, 1, 3)

        l1.addWidget(QLabel("Keel Bottom Slab Thk (mm):"), 2, 0)
        self.spin_slab_t = QDoubleSpinBox()
        self.spin_slab_t.setRange(600.0, 2500.0)
        self.spin_slab_t.setValue(self.params.bottom_slab_thk_mm)
        self.spin_slab_t.valueChanged.connect(self._on_param_change)
        l1.addWidget(self.spin_slab_t, 2, 1)

        self.tabs.addTab(tab1, "Caisson Dimensions & Keel")

        # Tab 2: Jarlan Chamber & Crown Parapet
        tab2 = QWidget()
        l2 = QGridLayout(tab2)
        l2.setContentsMargins(10, 10, 10, 10)
        l2.setSpacing(8)

        l2.addWidget(QLabel("Breakwater Caisson Type:"), 0, 0)
        self.combo_type = QComboBox()
        self.combo_type.addItems([t.value for t in BreakwaterCaissonType])
        self.combo_type.setCurrentText(self.params.breakwater_type.value)
        self.combo_type.currentTextChanged.connect(self._on_param_change)
        l2.addWidget(self.combo_type, 0, 1)

        l2.addWidget(QLabel("Jarlan Porosity (%):"), 0, 2)
        self.spin_porosity = QDoubleSpinBox()
        self.spin_porosity.setRange(10.0, 45.0)
        self.spin_porosity.setValue(self.params.jarlan_porosity_percent)
        self.spin_porosity.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_porosity, 0, 3)

        l2.addWidget(QLabel("Jarlan Chamber Width (mm):"), 1, 0)
        self.spin_jarlan_w = QDoubleSpinBox()
        self.spin_jarlan_w.setRange(2500.0, 10000.0)
        self.spin_jarlan_w.setValue(self.params.jarlan_chamber_width_mm)
        self.spin_jarlan_w.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_jarlan_w, 1, 1)

        l2.addWidget(QLabel("Dissipation Slot Width (mm):"), 1, 2)
        self.spin_slot_w = QDoubleSpinBox()
        self.spin_slot_w.setRange(200.0, 800.0)
        self.spin_slot_w.setValue(self.params.slot_width_mm)
        self.spin_slot_w.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_slot_w, 1, 3)

        l2.addWidget(QLabel("Parapet Height (mm):"), 2, 0)
        self.spin_parapet_h = QDoubleSpinBox()
        self.spin_parapet_h.setRange(2000.0, 7500.0)
        self.spin_parapet_h.setValue(self.params.parapet_height_mm)
        self.spin_parapet_h.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_parapet_h, 2, 1)

        l2.addWidget(QLabel("Bullnose Radius (mm):"), 2, 2)
        self.spin_bullnose_r = QDoubleSpinBox()
        self.spin_bullnose_r.setRange(600.0, 2500.0)
        self.spin_bullnose_r.setValue(self.params.parapet_bullnose_radius_mm)
        self.spin_bullnose_r.valueChanged.connect(self._on_param_change)
        l2.addWidget(self.spin_bullnose_r, 2, 3)

        self.tabs.addTab(tab2, "Jarlan Dissipation & Parapet")

        # Tab 3: Ballast Cells & Goda Metocean
        tab3 = QWidget()
        l3 = QGridLayout(tab3)
        l3.setContentsMargins(10, 10, 10, 10)
        l3.setSpacing(8)

        l3.addWidget(QLabel("Longitudinal Cells (X):"), 0, 0)
        self.spin_cells_x = QSpinBox()
        self.spin_cells_x.setRange(2, 8)
        self.spin_cells_x.setValue(self.params.cell_count_x)
        self.spin_cells_x.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_cells_x, 0, 1)

        l3.addWidget(QLabel("Transverse Cells (Y):"), 0, 2)
        self.spin_cells_y = QSpinBox()
        self.spin_cells_y.setRange(2, 6)
        self.spin_cells_y.setValue(self.params.cell_count_y)
        self.spin_cells_y.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_cells_y, 0, 3)

        l3.addWidget(QLabel("Bulkhead Thk (mm):"), 1, 0)
        self.spin_bulkhead_t = QDoubleSpinBox()
        self.spin_bulkhead_t.setRange(250.0, 900.0)
        self.spin_bulkhead_t.setValue(self.params.bulkhead_thk_mm)
        self.spin_bulkhead_t.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_bulkhead_t, 1, 1)

        l3.addWidget(QLabel("Submerged Weight (kN):"), 1, 2)
        self.spin_weight_sub = QDoubleSpinBox()
        self.spin_weight_sub.setRange(40000.0, 300000.0)
        self.spin_weight_sub.setValue(self.params.submerged_weight_kn)
        self.spin_weight_sub.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_weight_sub, 1, 3)

        l3.addWidget(QLabel("Toe Water Depth (m):"), 2, 0)
        self.spin_depth = QDoubleSpinBox()
        self.spin_depth.setRange(6.0, 35.0)
        self.spin_depth.setValue(self.params.water_depth_at_toe_m)
        self.spin_depth.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_depth, 2, 1)

        l3.addWidget(QLabel("Significant Wave Hs (m):"), 2, 2)
        self.spin_hs = QDoubleSpinBox()
        self.spin_hs.setRange(3.0, 18.0)
        self.spin_hs.setValue(self.params.significant_wave_height_m)
        self.spin_hs.valueChanged.connect(self._on_param_change)
        l3.addWidget(self.spin_hs, 2, 3)

        self.tabs.addTab(tab3, "Cells, Ballast & Goda Waves")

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
        self.params.breakwater_type = BreakwaterCaissonType(self.combo_type.currentText())
        self.params.caisson_length_mm = self.spin_c_len.value()
        self.params.caisson_width_mm = self.spin_c_w.value()
        self.params.caisson_height_mm = self.spin_c_h.value()
        self.params.outer_wall_thk_mm = self.spin_wall_t.value()
        self.params.bottom_slab_thk_mm = self.spin_slab_t.value()
        self.params.jarlan_porosity_percent = self.spin_porosity.value()
        self.params.jarlan_chamber_width_mm = self.spin_jarlan_w.value()
        self.params.slot_width_mm = self.spin_slot_w.value()
        self.params.parapet_height_mm = self.spin_parapet_h.value()
        self.params.parapet_bullnose_radius_mm = self.spin_bullnose_r.value()
        self.params.cell_count_x = self.spin_cells_x.value()
        self.params.cell_count_y = self.spin_cells_y.value()
        self.params.bulkhead_thk_mm = self.spin_bulkhead_t.value()
        self.params.submerged_weight_kn = self.spin_weight_sub.value()
        self.params.water_depth_at_toe_m = self.spin_depth.value()
        self.params.significant_wave_height_m = self.spin_hs.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = MarineBreakwaterCaissonNodeEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.breakwater_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.breakwater_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked

