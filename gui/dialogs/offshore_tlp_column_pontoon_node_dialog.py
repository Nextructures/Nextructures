"""
gui/dialogs/offshore_tlp_column_pontoon_node_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Offshore Tension Leg Platform (TLP)
Pontoon-to-Column Ring Diaphragm Joint & Tendon Porch Doubler (Tekla Component S53).
Keyboard Shortcut: Ctrl+Alt+Shift+2
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QGroupBox, QFormLayout, QLabel, QDoubleSpinBox, QSpinBox,
    QComboBox, QPushButton
)

from core.offshore_tlp_column_pontoon_node_engine import (
    OffshoreTlpColumnPontoonNodeParameters, OffshoreTlpColumnPontoonNodeReport,
    OffshoreTlpColumnPontoonNodeEngine, TlpJointGeometryType
)


class OffshoreTlpColumnPontoonNodePreviewWidget(QWidget):
    """2D Live CAD preview canvas for TLP Column-Pontoon Node (Component S53)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreTlpColumnPontoonNodeParameters()
        self.engine = OffshoreTlpColumnPontoonNodeEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: OffshoreTlpColumnPontoonNodeParameters, report: OffshoreTlpColumnPontoonNodeReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.45
        cy = h * 0.52

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 32000.0, h / 26000.0)

        # 1. Cylindrical Corner Column Shell (Elevation Profile)
        col_w_px = max(90.0, min(180.0, self.params.column_diameter_mm * scale))
        col_h_px = max(110.0, min(200.0, self.params.column_height_mm * scale))
        col_x = cx - col_w_px * 0.5
        col_y = cy - col_h_px * 0.5

        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 110)))
        painter.drawRect(QRectF(col_x, col_y, col_w_px, col_h_px))

        # 2. Rectangular Pontoon Transition Stub (Extending to Right)
        pon_w_px = max(50.0, min(120.0, self.params.pontoon_stub_length_mm * scale))
        pon_h_px = max(35.0, min(75.0, self.params.pontoon_height_mm * scale))
        pon_x = col_x + col_w_px
        pon_y = col_y + col_h_px - pon_h_px

        painter.setPen(QPen(QColor("#1e3a8a"), 2))
        painter.setBrush(QBrush(QColor(30, 58, 138, 140)))
        painter.drawRect(QRectF(pon_x, pon_y, pon_w_px, pon_h_px))

        # 3. Cast Radiused Transition Knuckle Corners
        rad_px = max(10.0, min(25.0, self.params.corner_knuckle_radius_mm * scale))
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor(217, 119, 6, 160)))
        painter.drawPie(QRectF(pon_x - rad_px, pon_y - rad_px, rad_px * 2, rad_px * 2), 0, 90 * 16)

        # 4. Internal Ring Diaphragms (Dashed Lines inside column)
        painter.setPen(QPen(QColor("#38bdf8"), 1, Qt.PenStyle.DashLine))
        num_diaph = 4
        diaph_step = pon_h_px / (num_diaph + 1)
        for i in range(1, num_diaph + 1):
            dy = pon_y + i * diaph_step
            painter.drawLine(QPointF(col_x + 6, dy), QPointF(col_x + col_w_px - 6, dy))

        # 5. Tendon Porch Backing Doubler & Lugs (Left of Column)
        doubler_w_px = 12.0
        doubler_h_px = max(25.0, min(60.0, self.params.tendon_doubler_height_mm * scale))
        doubler_x = col_x - doubler_w_px
        doubler_y = pon_y + (pon_h_px - doubler_h_px) * 0.5

        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11, 180)))
        painter.drawRect(QRectF(doubler_x, doubler_y, doubler_w_px, doubler_h_px))

        # External Tendon Porch Lugs
        lug_w_px = 24.0
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor(239, 68, 68, 180)))
        painter.drawRect(QRectF(doubler_x - lug_w_px, doubler_y + 10, lug_w_px, 20))
        painter.drawEllipse(QPointF(doubler_x - lug_w_px * 0.5, doubler_y + 20), 4, 4)

        painter.setFont(QFont("Segoe UI", 6, QFont.Weight.Bold))
        painter.setPen(QColor("#fca5a5"))
        painter.drawText(QPointF(doubler_x - lug_w_px - 30, doubler_y + 24), "TENDON PORCH")

        # 6. Watertight Bulkhead & Manway
        painter.setPen(QPen(QColor("#a855f7"), 2))
        painter.setBrush(QBrush(QColor(168, 85, 247, 120)))
        painter.drawEllipse(QPointF(pon_x + pon_w_px * 0.5, pon_y + pon_h_px * 0.5), 8, 8)
        painter.setFont(QFont("Segoe UI", 5))
        painter.drawText(QPointF(pon_x + pon_w_px * 0.5 - 15, pon_y + pon_h_px * 0.5 - 10), "MANWAY")

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "TLP COLUMN-TO-PONTOON NODE (S53)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Column \u00d8{self.params.column_diameter_mm/1000:.0f}m (t={self.params.column_shell_thk_mm:.0f}mm) | Pontoon {self.params.pontoon_width_mm/1000:.0f}mx{self.params.pontoon_height_mm/1000:.0f}m | Knuckle R={self.params.corner_knuckle_radius_mm:.0f}mm")
        painter.drawText(12, 54, f"Column Hoop Util: {self.report.column_hoop_utilization:.2f} | Pontoon Bending Util: {self.report.pontoon_bending_utilization:.2f} | Tendon Doubler Util: {self.report.tendon_doubler_utilization:.2f}")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class OffshoreTlpColumnPontoonNodeDialog(QDialog):
    """Tekla Structures Dialog for Offshore TLP Column-to-Pontoon Joint (Component S53)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    tlp_joint_applied = Signal(object)
    column_pontoon_applied = Signal(object)

    def __init__(self, params: Optional[OffshoreTlpColumnPontoonNodeParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or OffshoreTlpColumnPontoonNodeParameters()
        self.setWindowTitle("Offshore TLP Pontoon-to-Column Ring Diaphragm Joint (S53) [Ctrl+Alt+Shift+2]")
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
        self.preview_widget = OffshoreTlpColumnPontoonNodePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tab Widget
        self.tabs = QTabWidget(self)

        # Tab 1: Column Shell & Knuckles
        tab_col = QWidget()
        lay_col = QVBoxLayout(tab_col)
        grp_c = QGroupBox("Corner Column Shell & Cast Transition Knuckle")
        f_c = QFormLayout(grp_c)

        self.combo_geom = QComboBox()
        self.combo_geom.addItems([e.value for e in TlpJointGeometryType])
        self.combo_geom.setCurrentText(self.params.joint_geometry.value)
        self.combo_geom.currentTextChanged.connect(self._on_param_change)
        f_c.addRow("Joint Geometry:", self.combo_geom)

        self.spin_col_dia = QDoubleSpinBox()
        self.spin_col_dia.setRange(8000.0, 32000.0)
        self.spin_col_dia.setValue(self.params.column_diameter_mm)
        self.spin_col_dia.setSuffix(" mm")
        self.spin_col_dia.valueChanged.connect(self._on_param_change)
        f_c.addRow("Column Diameter:", self.spin_col_dia)

        self.spin_col_wt = QDoubleSpinBox()
        self.spin_col_wt.setRange(20.0, 100.0)
        self.spin_col_wt.setValue(self.params.column_shell_thk_mm)
        self.spin_col_wt.setSuffix(" mm")
        self.spin_col_wt.valueChanged.connect(self._on_param_change)
        f_c.addRow("Column Shell Thickness:", self.spin_col_wt)

        self.spin_col_h = QDoubleSpinBox()
        self.spin_col_h.setRange(10000.0, 45000.0)
        self.spin_col_h.setValue(self.params.column_height_mm)
        self.spin_col_h.setSuffix(" mm")
        self.spin_col_h.valueChanged.connect(self._on_param_change)
        f_c.addRow("Column Height:", self.spin_col_h)

        self.spin_knuckle_r = QDoubleSpinBox()
        self.spin_knuckle_r.setRange(500.0, 4000.0)
        self.spin_knuckle_r.setValue(self.params.corner_knuckle_radius_mm)
        self.spin_knuckle_r.setSuffix(" mm")
        self.spin_knuckle_r.valueChanged.connect(self._on_param_change)
        f_c.addRow("Cast Knuckle Radius:", self.spin_knuckle_r)

        self.spin_knuckle_t = QDoubleSpinBox()
        self.spin_knuckle_t.setRange(30.0, 150.0)
        self.spin_knuckle_t.setValue(self.params.knuckle_thk_mm)
        self.spin_knuckle_t.setSuffix(" mm")
        self.spin_knuckle_t.valueChanged.connect(self._on_param_change)
        f_c.addRow("Knuckle Thickness:", self.spin_knuckle_t)

        lay_col.addWidget(grp_c)
        self.tabs.addTab(tab_col, "Column Shell & Knuckles")

        # Tab 2: Pontoon Hull & Diaphragms
        tab_pon = QWidget()
        lay_pon = QVBoxLayout(tab_pon)
        grp_p = QGroupBox("Pontoon Box Hull, Internal Diaphragms & Bulkhead")
        f_p = QFormLayout(grp_p)

        self.spin_pon_w = QDoubleSpinBox()
        self.spin_pon_w.setRange(4000.0, 20000.0)
        self.spin_pon_w.setValue(self.params.pontoon_width_mm)
        self.spin_pon_w.setSuffix(" mm")
        self.spin_pon_w.valueChanged.connect(self._on_param_change)
        f_p.addRow("Pontoon Hull Width:", self.spin_pon_w)

        self.spin_pon_h = QDoubleSpinBox()
        self.spin_pon_h.setRange(4000.0, 16000.0)
        self.spin_pon_h.setValue(self.params.pontoon_height_mm)
        self.spin_pon_h.setSuffix(" mm")
        self.spin_pon_h.valueChanged.connect(self._on_param_change)
        f_p.addRow("Pontoon Hull Height:", self.spin_pon_h)

        self.spin_pon_t = QDoubleSpinBox()
        self.spin_pon_t.setRange(18.0, 80.0)
        self.spin_pon_t.setValue(self.params.pontoon_shell_thk_mm)
        self.spin_pon_t.setSuffix(" mm")
        self.spin_pon_t.valueChanged.connect(self._on_param_change)
        f_p.addRow("Pontoon Shell Thickness:", self.spin_pon_t)

        self.spin_diaph_w = QDoubleSpinBox()
        self.spin_diaph_w.setRange(800.0, 3500.0)
        self.spin_diaph_w.setValue(self.params.ring_diaphragm_width_mm)
        self.spin_diaph_w.setSuffix(" mm")
        self.spin_diaph_w.valueChanged.connect(self._on_param_change)
        f_p.addRow("Diaphragm Inward Width:", self.spin_diaph_w)

        self.spin_diaph_t = QDoubleSpinBox()
        self.spin_diaph_t.setRange(20.0, 90.0)
        self.spin_diaph_t.setValue(self.params.ring_diaphragm_thk_mm)
        self.spin_diaph_t.setSuffix(" mm")
        self.spin_diaph_t.valueChanged.connect(self._on_param_change)
        f_p.addRow("Diaphragm Web Thickness:", self.spin_diaph_t)

        self.spin_bulkhead_t = QDoubleSpinBox()
        self.spin_bulkhead_t.setRange(20.0, 90.0)
        self.spin_bulkhead_t.setValue(self.params.bulkhead_thk_mm)
        self.spin_bulkhead_t.setSuffix(" mm")
        self.spin_bulkhead_t.valueChanged.connect(self._on_param_change)
        f_p.addRow("Watertight Bulkhead Thickness:", self.spin_bulkhead_t)

        lay_pon.addWidget(grp_p)
        self.tabs.addTab(tab_pon, "Pontoon & Diaphragms")

        # Tab 3: Tendon Porch & Metocean Demands
        tab_ten = QWidget()
        lay_ten = QVBoxLayout(tab_ten)
        grp_t = QGroupBox("Tendon Porch Backing Doubler & Metocean Loads")
        f_t = QFormLayout(grp_t)

        self.spin_ten_cnt = QSpinBox()
        self.spin_ten_cnt.setRange(1, 8)
        self.spin_ten_cnt.setValue(self.params.tendon_count_per_corner)
        self.spin_ten_cnt.valueChanged.connect(self._on_param_change)
        f_t.addRow("Tendons Per Corner Column:", self.spin_ten_cnt)

        self.spin_doubler_t = QDoubleSpinBox()
        self.spin_doubler_t.setRange(30.0, 120.0)
        self.spin_doubler_t.setValue(self.params.tendon_doubler_thk_mm)
        self.spin_doubler_t.setSuffix(" mm")
        self.spin_doubler_t.valueChanged.connect(self._on_param_change)
        f_t.addRow("Tendon Doubler Plate Thk:", self.spin_doubler_t)

        self.spin_ten_tension = QDoubleSpinBox()
        self.spin_ten_tension.setRange(2000.0, 45000.0)
        self.spin_ten_tension.setValue(self.params.max_tendon_storm_tension_kn)
        self.spin_ten_tension.setSuffix(" kN")
        self.spin_ten_tension.valueChanged.connect(self._on_param_change)
        f_t.addRow("Peak Tendon Storm Tension:", self.spin_ten_tension)

        self.spin_head = QDoubleSpinBox()
        self.spin_head.setRange(10.0, 60.0)
        self.spin_head.setValue(self.params.wave_hydrostatic_head_m)
        self.spin_head.setSuffix(" m")
        self.spin_head.valueChanged.connect(self._on_param_change)
        f_t.addRow("Wave Hydrostatic Head:", self.spin_head)

        self.spin_moment = QDoubleSpinBox()
        self.spin_moment.setRange(20000.0, 500000.0)
        self.spin_moment.setValue(self.params.pontoon_in_plane_bending_knm)
        self.spin_moment.setSuffix(" kNm")
        self.spin_moment.valueChanged.connect(self._on_param_change)
        f_t.addRow("Pontoon In-Plane Wave Moment:", self.spin_moment)

        lay_ten.addWidget(grp_t)
        self.tabs.addTab(tab_ten, "Tendon Porch & Demands")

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
        self.params.joint_geometry = TlpJointGeometryType(self.combo_geom.currentText())
        self.params.column_diameter_mm = self.spin_col_dia.value()
        self.params.column_shell_thk_mm = self.spin_col_wt.value()
        self.params.column_height_mm = self.spin_col_h.value()
        self.params.corner_knuckle_radius_mm = self.spin_knuckle_r.value()
        self.params.knuckle_thk_mm = self.spin_knuckle_t.value()
        self.params.pontoon_width_mm = self.spin_pon_w.value()
        self.params.pontoon_height_mm = self.spin_pon_h.value()
        self.params.pontoon_shell_thk_mm = self.spin_pon_t.value()
        self.params.ring_diaphragm_width_mm = self.spin_diaph_w.value()
        self.params.ring_diaphragm_thk_mm = self.spin_diaph_t.value()
        self.params.bulkhead_thk_mm = self.spin_bulkhead_t.value()
        self.params.tendon_count_per_corner = self.spin_ten_cnt.value()
        self.params.tendon_doubler_thk_mm = self.spin_doubler_t.value()
        self.params.max_tendon_storm_tension_kn = self.spin_ten_tension.value()
        self.params.wave_hydrostatic_head_m = self.spin_head.value()
        self.params.pontoon_in_plane_bending_knm = self.spin_moment.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreTlpColumnPontoonNodeEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.tlp_joint_applied.emit(self.params)
        self.column_pontoon_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.tlp_joint_applied.emit(self.params)
        self.column_pontoon_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
