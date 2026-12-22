"""
gui/dialogs/offshore_semi_bracing_knode_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Marine Floating Production
Semi-Submersible Pontoon-to-Bracing Cast K-Node & Ring Stiffener (Tekla Component S48).
Keyboard Shortcut: Ctrl+Alt+Shift+7
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QGroupBox, QFormLayout, QLabel, QDoubleSpinBox, QSpinBox,
    QComboBox, QPushButton
)

from core.offshore_semi_bracing_knode_engine import (
    OffshoreSemiBracingKNodeParameters, OffshoreSemiBracingKNodeReport,
    OffshoreSemiBracingKNodeEngine, SemiKNodeCastStyle
)


class OffshoreSemiBracingKNodePreviewWidget(QWidget):
    """2D Live CAD preview canvas for Semi-Submersible Bracing K-Node (Component S48)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreSemiBracingKNodeParameters()
        self.engine = OffshoreSemiBracingKNodeEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: OffshoreSemiBracingKNodeParameters, report: OffshoreSemiBracingKNodeReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Deep Ocean Submersible CAD Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.50
        cy = h * 0.65

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 14000.0, h / 10000.0)

        # 1. Horizontal Pontoon Box Hull Profile
        pw = self.params.pontoon_width_mm * scale
        ph = self.params.pontoon_height_mm * scale * 0.4
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 120)))
        painter.drawRect(QRectF(cx - pw * 0.5, cy, pw, ph))

        # 2. Internal Ring Diaphragms in Pontoon
        painter.setPen(QPen(QColor("#38bdf8"), 1, Qt.PenStyle.DashLine))
        spacing = pw / 5.0
        for i in range(4):
            dx = cx - pw * 0.5 + spacing * (i + 1)
            painter.drawLine(QPointF(dx, cy), QPointF(dx, cy + ph))

        # 3. Cast Steel Central K-Node Body Transition
        cast_w = pw * 0.5
        cast_h = 90.0
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11, 160)))
        painter.drawRoundedRect(QRectF(cx - cast_w * 0.5, cy - cast_h, cast_w, cast_h), 8.0, 8.0)

        # 4. Diagonal Tubular Braces 1 & 2 Converging at K-Node
        brace_d = self.params.brace_od_mm * scale
        brace_len = 160.0
        theta = math.radians(self.params.brace_angle_deg)

        painter.setPen(QPen(QColor("#0ea5e9"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 140)))

        # Brace 1 (Inclined Right)
        b1_dx = brace_len * math.cos(theta)
        b1_dy = brace_len * math.sin(theta)
        painter.drawPolygon([
            QPointF(cx + 30.0, cy - cast_h * 0.8),
            QPointF(cx + 30.0 + b1_dx, cy - cast_h * 0.8 - b1_dy),
            QPointF(cx + 30.0 + b1_dx + brace_d, cy - cast_h * 0.8 - b1_dy),
            QPointF(cx + 30.0 + brace_d, cy - cast_h * 0.8),
        ])

        # Brace 2 (Inclined Left)
        painter.drawPolygon([
            QPointF(cx - 30.0, cy - cast_h * 0.8),
            QPointF(cx - 30.0 - b1_dx, cy - cast_h * 0.8 - b1_dy),
            QPointF(cx - 30.0 - b1_dx - brace_d, cy - cast_h * 0.8 - b1_dy),
            QPointF(cx - 30.0 - brace_d, cy - cast_h * 0.8),
        ])

        # 5. Crotch Radiused Fillet Saddle
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor(217, 119, 6, 220)))
        painter.drawPie(QRectF(cx - 45.0, cy - cast_h - 15.0, 90.0, 60.0), 0, 180 * 16)

        # 6. Watertight Manhole Collar in Bulkhead
        painter.setPen(QPen(QColor("#a855f7"), 2))
        painter.setBrush(QBrush(QColor(168, 85, 247, 180)))
        painter.drawEllipse(QPointF(cx, cy + ph * 0.5), 18.0, 14.0)

        # Engineering Dimensions & Status Overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(12, 20, f"Semi Bracing K-Node S48 -- Braces \u00d8{self.params.brace_od_mm:.0f}mm (t_cast={self.params.cast_node_wall_thk_mm:.0f}mm)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Cast VM Stress: {self.report.cast_node_von_mises_stress_mpa:.1f} MPa | Punching Shear: {self.report.brace_punching_shear_mpa:.1f} MPa")
        painter.drawText(12, 54, f"Ring Diaphragm: {self.report.ring_diaphragm_stress_mpa:.1f} MPa | Crotch Fatigue: {self.report.crotch_fillet_fatigue_stress_range_mpa:.1f} MPa")

        # Status badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 110, 10, 95, 26), 4.0, 4.0)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 110, 10, 95, 26), Qt.AlignmentFlag.AlignCenter, f"{self.report.status} ({self.report.overall_utilization*100:.0f}%)")


class OffshoreSemiBracingKNodeDialog(QDialog):
    """Tekla Structures interactive dialog for Semi-Submersible Bracing K-Node (Component S48)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    semi_knode_applied = Signal(object)
    knode_applied = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreSemiBracingKNodeParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Semi-Submersible Pontoon Bracing Cast K-Node (S48)")
        self.resize(760, 680)
        self.params = params or OffshoreSemiBracingKNodeParameters()
        self.engine = OffshoreSemiBracingKNodeEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        self.preview_widget = OffshoreSemiBracingKNodePreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget(self)

        # Tab 1: Node & Brace Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.cb_style = QComboBox()
        for st in SemiKNodeCastStyle:
            self.cb_style.addItem(st.value.replace("_", " ").title(), st)
        self.cb_style.currentIndexChanged.connect(self._on_input_changed)
        form_geom.addRow("K-Node Fabrication Style:", self.cb_style)

        self.sb_brace_od = QDoubleSpinBox()
        self.sb_brace_od.setRange(800.0, 4000.0)
        self.sb_brace_od.setSuffix(" mm")
        self.sb_brace_od.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Diagonal Brace Outer Diameter:", self.sb_brace_od)

        self.sb_brace_wt = QDoubleSpinBox()
        self.sb_brace_wt.setRange(15.0, 100.0)
        self.sb_brace_wt.setSuffix(" mm")
        self.sb_brace_wt.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Diagonal Brace Wall Thickness:", self.sb_brace_wt)

        self.sb_brace_angle = QDoubleSpinBox()
        self.sb_brace_angle.setRange(25.0, 75.0)
        self.sb_brace_angle.setSuffix(" \u00b0")
        self.sb_brace_angle.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Brace Incline Angle:", self.sb_brace_angle)

        self.sb_cast_thk = QDoubleSpinBox()
        self.sb_cast_thk.setRange(30.0, 180.0)
        self.sb_cast_thk.setSuffix(" mm")
        self.sb_cast_thk.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Cast Steel Shell Thickness:", self.sb_cast_thk)

        self.sb_crotch_r = QDoubleSpinBox()
        self.sb_crotch_r.setRange(300.0, 3000.0)
        self.sb_crotch_r.setSuffix(" mm")
        self.sb_crotch_r.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Cast Crotch Transition Radius:", self.sb_crotch_r)

        self.tabs.addTab(tab_geom, "Node & Braces")

        # Tab 2: Pontoon Hull & Internal Diaphragms
        tab_pont = QWidget()
        form_pont = QFormLayout(tab_pont)

        self.sb_pont_w = QDoubleSpinBox()
        self.sb_pont_w.setRange(4000.0, 18000.0)
        self.sb_pont_w.setSuffix(" mm")
        self.sb_pont_w.valueChanged.connect(self._on_input_changed)
        form_pont.addRow("Pontoon Hull Width:", self.sb_pont_w)

        self.sb_pont_h = QDoubleSpinBox()
        self.sb_pont_h.setRange(3000.0, 15000.0)
        self.sb_pont_h.setSuffix(" mm")
        self.sb_pont_h.valueChanged.connect(self._on_input_changed)
        form_pont.addRow("Pontoon Hull Height:", self.sb_pont_h)

        self.sb_pont_t = QDoubleSpinBox()
        self.sb_pont_t.setRange(15.0, 80.0)
        self.sb_pont_t.setSuffix(" mm")
        self.sb_pont_t.valueChanged.connect(self._on_input_changed)
        form_pont.addRow("Pontoon Shell Thickness:", self.sb_pont_t)

        self.sb_ring_w = QDoubleSpinBox()
        self.sb_ring_w.setRange(600.0, 2500.0)
        self.sb_ring_w.setSuffix(" mm")
        self.sb_ring_w.valueChanged.connect(self._on_input_changed)
        form_pont.addRow("Internal Ring Diaphragm Depth:", self.sb_ring_w)

        self.sb_ring_t = QDoubleSpinBox()
        self.sb_ring_t.setRange(15.0, 80.0)
        self.sb_ring_t.setSuffix(" mm")
        self.sb_ring_t.valueChanged.connect(self._on_input_changed)
        form_pont.addRow("Ring Diaphragm Web Thickness:", self.sb_ring_t)

        self.tabs.addTab(tab_pont, "Pontoon & Diaphragms")

        # Tab 3: Wave Storm Demands
        tab_load = QWidget()
        form_load = QFormLayout(tab_load)

        self.sb_storm_force = QDoubleSpinBox()
        self.sb_storm_force.setRange(1000.0, 80000.0)
        self.sb_storm_force.setSuffix(" kN")
        self.sb_storm_force.valueChanged.connect(self._on_input_changed)
        form_load.addRow("100-Year Wave Storm Axial Force:", self.sb_storm_force)

        self.sb_storm_moment = QDoubleSpinBox()
        self.sb_storm_moment.setRange(500.0, 30000.0)
        self.sb_storm_moment.setSuffix(" kNm")
        self.sb_storm_moment.valueChanged.connect(self._on_input_changed)
        form_load.addRow("In-Plane Wave Racking Moment:", self.sb_storm_moment)

        self.tabs.addTab(tab_load, "Storm Wave Demands")
        main_layout.addWidget(self.tabs)

        # Status & Capacity Display
        self.lbl_status = QLabel()
        self.lbl_status.setStyleSheet("font-weight: bold; padding: 6px; border-radius: 4px;")
        main_layout.addWidget(self.lbl_status)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_create_3d = QPushButton("Create 3D Elements")
        self.btn_create_3d.clicked.connect(self._on_create_clicked)
        btn_layout.addWidget(self.btn_create_3d)

        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+7)")
        self.btn_apply.setDefault(True)
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

    def _sync_inputs_from_params(self):
        p = self.params
        idx = self.cb_style.findData(p.cast_style)
        if idx >= 0:
            self.cb_style.setCurrentIndex(idx)
        self.sb_brace_od.setValue(p.brace_od_mm)
        self.sb_brace_wt.setValue(p.brace_wt_mm)
        self.sb_brace_angle.setValue(p.brace_angle_deg)
        self.sb_cast_thk.setValue(p.cast_node_wall_thk_mm)
        self.sb_crotch_r.setValue(p.cast_crotch_radius_mm)

        self.sb_pont_w.setValue(p.pontoon_width_mm)
        self.sb_pont_h.setValue(p.pontoon_height_mm)
        self.sb_pont_t.setValue(p.pontoon_shell_thk_mm)
        self.sb_ring_w.setValue(p.ring_diaphragm_width_mm)
        self.sb_ring_t.setValue(p.ring_diaphragm_thk_mm)

        self.sb_storm_force.setValue(p.brace_axial_storm_force_kn)
        self.sb_storm_moment.setValue(p.brace_in_plane_moment_knm)

    def _on_input_changed(self):
        p = self.params
        p.cast_style = self.cb_style.currentData()
        p.brace_od_mm = self.sb_brace_od.value()
        p.brace_wt_mm = self.sb_brace_wt.value()
        p.brace_angle_deg = self.sb_brace_angle.value()
        p.cast_node_wall_thk_mm = self.sb_cast_thk.value()
        p.cast_crotch_radius_mm = self.sb_crotch_r.value()

        p.pontoon_width_mm = self.sb_pont_w.value()
        p.pontoon_height_mm = self.sb_pont_h.value()
        p.pontoon_shell_thk_mm = self.sb_pont_t.value()
        p.ring_diaphragm_width_mm = self.sb_ring_w.value()
        p.ring_diaphragm_thk_mm = self.sb_ring_t.value()

        p.brace_axial_storm_force_kn = self.sb_storm_force.value()
        p.brace_in_plane_moment_knm = self.sb_storm_moment.value()

        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreSemiBracingKNodeEngine(self.params)
        self.report = self.engine.calculate()
        self.preview_widget.set_data(self.params, self.report)

        r = self.report
        status_txt = (
            f"Status: {r.status} (Max Utilization: {r.overall_utilization*100:.1f}% -- Governing: {r.governing_mode})\n"
            f"Cast Node VM Stress: {r.cast_node_von_mises_stress_mpa:.1f} MPa (Limit: {r.allowable_cast_stress_mpa:.1f} MPa) | "
            f"Brace Punching Shear: {r.brace_punching_shear_mpa:.1f} MPa\n"
            f"Ring Diaphragm Bending: {r.ring_diaphragm_stress_mpa:.1f} MPa | "
            f"Crotch Fillet Fatigue Hotspot: {r.crotch_fillet_fatigue_stress_range_mpa:.1f} MPa"
        )
        self.lbl_status.setText(status_txt)
        bg = "#064e3b" if r.status == "PASS" else "#7f1d1d"
        fg = "#6ee7b7" if r.status == "PASS" else "#fca5a5"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: {fg}; font-weight: bold; padding: 6px; border-radius: 4px;")

    def _on_apply_clicked(self):
        self._recalculate()
        self.applied.emit(self.report)
        self.semi_knode_applied.emit(self.report)
        self.knode_applied.emit(self.report)

    def _on_create_clicked(self):
        self._recalculate()
        self.create_elements_requested.emit(self.report)

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
