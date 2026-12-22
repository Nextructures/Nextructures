"""
gui/dialogs/transfer_chute_dialog.py

Interactive Tekla-Themed Dialog for Heavy Bulk Material Transfer Chutes with Wear Liners
(Tekla Structures Component 1072 / AS 3990 / CEMA Transfer Chutes Parity).
Features live 2D CAD cross-section preview canvas, CEMA choke ratio verification,
kinetic lump impact energy, and replaceable Hardox/Ceramic wear life estimation.
"""

from __future__ import annotations
import math
from typing import Optional

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QPushButton, QGroupBox, QTabWidget, QWidget, QFrame, QSizePolicy
)
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath
)

from core.transfer_chute_engine import (
    TransferChuteParameters, TransferChuteDesignReport, TransferChuteEngine,
    LinerMaterialType, ChuteConfiguration
)


class TransferChutePreviewWidget(QWidget):
    """Live 2D CAD canvas rendering the transfer chute cross-section, rock shelf, and wear liners."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = TransferChuteParameters()
        self.report: Optional[TransferChuteDesignReport] = None
        self.setMinimumSize(520, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0d1117; border-radius: 6px;")

    def update_data(self, params: TransferChuteParameters, report: TransferChuteDesignReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#0d1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        cx = w * 0.48
        base_y = h - 35.0
        avail_h = h - 75.0

        h_drop_m = max(2.0, float(self.params.drop_height_m))
        w_hood_m = max(1.0, float(self.params.hood_width_mm) * 1e-3)

        scale = min(avail_h / h_drop_m, (w - 200.0) / (w_hood_m * 2.2))

        draw_h_drop = h_drop_m * scale
        draw_w_hood = w_hood_m * scale

        y_top = base_y - draw_h_drop
        y_skirt = base_y - 25.0

        # 1. Top Receiving Hood Outline
        hood_rect = QRectF(cx - draw_w_hood / 2.0, y_top, draw_w_hood, 45.0)
        painter.setBrush(QBrush(QColor(44, 62, 80, 200)))
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRect(hood_rect)

        # 2. Rock Box Impact Shelf (Dead-bed shelf)
        shelf_w = draw_w_hood * 0.45
        shelf_h = 24.0
        shelf_rect = QRectF(cx - draw_w_hood / 2.0, y_top + 45.0, shelf_w, shelf_h)
        painter.setBrush(QBrush(QColor(127, 140, 141, 220)))
        painter.setPen(QPen(QColor("#95a5a6"), 1.5))
        painter.drawRect(shelf_rect)
        # Dead ore pile in shelf
        painter.setBrush(QBrush(QColor(186, 74, 0, 160)))
        dead_path = QPainterPath()
        dead_path.moveTo(cx - draw_w_hood / 2.0, y_top + 45.0 + shelf_h)
        dead_path.lineTo(cx - draw_w_hood / 2.0 + shelf_w, y_top + 45.0 + shelf_h)
        dead_path.lineTo(cx - draw_w_hood / 2.0, y_top + 45.0)
        dead_path.closeSubpath()
        painter.drawPath(dead_path)

        # 3. Sloping Chute Funnel Contour
        funnel_path = QPainterPath()
        funnel_path.moveTo(cx - draw_w_hood / 2.0, y_top + 45.0 + shelf_h)
        funnel_path.lineTo(cx - draw_w_hood * 0.20, y_skirt)
        funnel_path.lineTo(cx + draw_w_hood * 0.40, y_skirt)
        funnel_path.lineTo(cx + draw_w_hood / 2.0, y_top + 45.0)
        funnel_path.closeSubpath()

        painter.setBrush(QBrush(QColor(52, 73, 94, 180)))
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.drawPath(funnel_path)

        # 4. Replaceable Wear Liner Tiles (Tiled lining pattern along sloping walls)
        painter.setBrush(QBrush(QColor(230, 126, 34, 200) if self.params.liner_type == LinerMaterialType.HARDOX_500_STEEL else QColor(236, 240, 241, 200)))
        painter.setPen(QPen(QColor("#d35400"), 1))
        for t in range(5):
            frac = t / 5.0
            tx = cx - draw_w_hood / 2.0 + frac * (draw_w_hood * 0.30)
            ty = y_top + 45.0 + shelf_h + frac * (y_skirt - (y_top + 45.0 + shelf_h))
            painter.drawRect(QRectF(tx, ty, 14.0, 10.0))

        # 5. Receiving Belt Skirtboard Boot
        painter.setBrush(QBrush(QColor(22, 160, 133, 200)))
        painter.setPen(QPen(QColor("#16a085"), 2))
        painter.drawRect(QRectF(cx - draw_w_hood * 0.30, y_skirt, draw_w_hood * 0.80, 25.0))

        # Receiving belt line
        painter.setPen(QPen(QColor("#2c3e50"), 3))
        painter.drawLine(int(cx - draw_w_hood * 0.70), int(base_y), int(cx + draw_w_hood * 0.90), int(base_y))

        # 6. Stream Material Trajectory Arrow (Cascading stream)
        painter.setPen(QPen(QColor("#e67e22"), 2.5, Qt.PenStyle.DashLine))
        stream_path = QPainterPath()
        stream_path.moveTo(cx + draw_w_hood * 0.25, y_top + 10.0)
        stream_path.cubicTo(cx - 10.0, y_top + 80.0, cx - draw_w_hood * 0.15, y_top + 140.0, cx + 15.0, y_skirt + 10.0)
        painter.drawPath(stream_path)

        # 7. Annotations
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(15, 20, f"Transfer Chute 1072: Drop H = {self.params.drop_height_m:.1f}m | Q = {self.params.conveyor_throughput_tph:.0f} t/h | Valley Slope = {self.params.chute_angle_deg:.0f}\u00b0")
        painter.drawText(15, 38, f"CEMA Flow Ratio: {self.report.choke_ratio:.2f} >= 2.50 (Non-Choking) | Velocity V_imp = {self.report.impact_velocity_m_s:.1f} m/s")
        painter.drawText(int(w - 230), 20, f"Liner: {self.params.liner_type.name}")
        painter.drawText(int(w - 230), 38, f"Impact Stress: {self.report.liner_dynamic_stress_mpa:.1f} MPa")
        painter.drawText(int(w - 230), 56, f"Est. Life: {self.report.estimated_wear_life_months:.1f} months")


class TransferChuteDialog(QDialog):
    """Tekla-Themed Dialog for Bulk Material Transfer Chute & Wear Liners (Component 1072)."""

    transfer_chute_applied = Signal(dict)

    def __init__(self, params: Optional[TransferChuteParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or TransferChuteParameters()
        self.report: Optional[TransferChuteDesignReport] = None

        self.setWindowTitle("Bulk Material Transfer Chute 1072 - AS 3990 / CEMA Transfer Chutes")
        self.setMinimumSize(880, 680)
        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #1e222b;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e222b;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 7px 16px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #1e222b;
                color: #38bdf8;
                font-weight: bold;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 12px;
                font-weight: bold;
                color: #38bdf8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
            QLabel {
                color: #cbd5e1;
            }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 3px;
                color: #f8fafc;
                padding: 4px 6px;
            }
            QPushButton {
                background-color: #334155;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 14px;
                min-width: 75px;
            }
            QPushButton:hover {
                background-color: #475569;
            }
            QPushButton#primary_btn {
                background-color: #0284c7;
                border: 1px solid #0369a1;
            }
            QPushButton#primary_btn:hover {
                background-color: #0369a1;
            }
        """)

        main_layout = QVBoxLayout(self)

        self.preview_widget = TransferChutePreviewWidget()
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget()

        # Tab 1: Chute Enclosure & Geometry
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Chute Mark:"), 0, 0)
        self.ed_name = QLineEdit(self.params.name)
        l_geom.addWidget(self.ed_name, 0, 1)

        l_geom.addWidget(QLabel("Configuration:"), 0, 2)
        self.cb_config = QComboBox()
        for cc in ChuteConfiguration:
            self.cb_config.addItem(cc.value, cc)
        l_geom.addWidget(self.cb_config, 0, 3)

        l_geom.addWidget(QLabel("Vertical Drop Height (m):"), 1, 0)
        self.sp_drop_h = QDoubleSpinBox()
        self.sp_drop_h.setRange(1.0, 20.0)
        self.sp_drop_h.setValue(self.params.drop_height_m)
        l_geom.addWidget(self.sp_drop_h, 1, 1)

        l_geom.addWidget(QLabel("Valley Slope Angle (deg):"), 1, 2)
        self.sp_angle = QDoubleSpinBox()
        self.sp_angle.setRange(45.0, 80.0)
        self.sp_angle.setValue(self.params.chute_angle_deg)
        l_geom.addWidget(self.sp_angle, 1, 3)

        l_geom.addWidget(QLabel("Hood Width (mm):"), 2, 0)
        self.sp_hood_w = QDoubleSpinBox()
        self.sp_hood_w.setRange(800.0, 4000.0)
        self.sp_hood_w.setValue(self.params.hood_width_mm)
        l_geom.addWidget(self.sp_hood_w, 2, 1)

        l_geom.addWidget(QLabel("Hood Depth (mm):"), 2, 2)
        self.sp_hood_d = QDoubleSpinBox()
        self.sp_hood_d.setRange(800.0, 4000.0)
        self.sp_hood_d.setValue(self.params.hood_depth_mm)
        l_geom.addWidget(self.sp_hood_d, 2, 3)

        l_geom.addWidget(QLabel("Shell Plate Thk (mm):"), 3, 0)
        self.sp_shell_thk = QDoubleSpinBox()
        self.sp_shell_thk.setRange(8.0, 30.0)
        self.sp_shell_thk.setValue(self.params.shell_plate_thk_mm)
        l_geom.addWidget(self.sp_shell_thk, 3, 1)

        l_geom.addWidget(QLabel("Skirtboard Length (m):"), 3, 2)
        self.sp_skirt_l = QDoubleSpinBox()
        self.sp_skirt_l.setRange(1.5, 12.0)
        self.sp_skirt_l.setValue(self.params.skirt_length_m)
        l_geom.addWidget(self.sp_skirt_l, 3, 3)

        tab_geom.setLayout(l_geom)
        self.tabs.addTab(tab_geom, "Chute Enclosure & Geometry")

        # Tab 2: Wear Liners & Tiles
        tab_liner = QWidget()
        l_liner = QGridLayout(tab_liner)

        l_liner.addWidget(QLabel("Liner Material:"), 0, 0)
        self.cb_liner_mat = QComboBox()
        for lm in LinerMaterialType:
            self.cb_liner_mat.addItem(lm.value, lm)
        l_liner.addWidget(self.cb_liner_mat, 0, 1)

        l_liner.addWidget(QLabel("Liner Thickness (mm):"), 0, 2)
        self.sp_liner_thk = QDoubleSpinBox()
        self.sp_liner_thk.setRange(10.0, 80.0)
        self.sp_liner_thk.setValue(self.params.liner_thickness_mm)
        l_liner.addWidget(self.sp_liner_thk, 0, 3)

        l_liner.addWidget(QLabel("Tile Size (mm):"), 1, 0)
        self.sp_tile_sz = QDoubleSpinBox()
        self.sp_tile_sz.setRange(150.0, 600.0)
        self.sp_tile_sz.setValue(self.params.liner_tile_size_mm)
        l_liner.addWidget(self.sp_tile_sz, 1, 1)

        l_liner.addWidget(QLabel("Plow Bolt Dia (mm):"), 1, 2)
        self.sp_bolt_dia = QDoubleSpinBox()
        self.sp_bolt_dia.setRange(12.0, 30.0)
        self.sp_bolt_dia.setValue(self.params.liner_bolt_dia_mm)
        l_liner.addWidget(self.sp_bolt_dia, 1, 3)

        self.chk_doors = QCheckBox("Quick-Release Inspection Access Doors")
        self.chk_doors.setChecked(self.params.has_inspection_doors)
        l_liner.addWidget(self.chk_doors, 2, 0)

        tab_liner.setLayout(l_liner)
        self.tabs.addTab(tab_liner, "Wear Liners & Protection")

        # Tab 3: Bulk Material & Flow Demands (CEMA)
        tab_flow = QWidget()
        l_flow = QGridLayout(tab_flow)

        l_flow.addWidget(QLabel("Throughput (t/h):"), 0, 0)
        self.sp_flow_tph = QDoubleSpinBox()
        self.sp_flow_tph.setRange(100.0, 25000.0)
        self.sp_flow_tph.setValue(self.params.conveyor_throughput_tph)
        l_flow.addWidget(self.sp_flow_tph, 0, 1)

        l_flow.addWidget(QLabel("Bulk Density (t/m3):"), 0, 2)
        self.sp_flow_rho = QDoubleSpinBox()
        self.sp_flow_rho.setRange(0.5, 3.5)
        self.sp_flow_rho.setValue(self.params.material_bulk_density_t_m3)
        l_flow.addWidget(self.sp_flow_rho, 0, 3)

        l_flow.addWidget(QLabel("Feed Speed (m/s):"), 1, 0)
        self.sp_flow_v0 = QDoubleSpinBox()
        self.sp_flow_v0.setRange(0.5, 8.0)
        self.sp_flow_v0.setValue(self.params.incoming_belt_speed_m_s)
        l_flow.addWidget(self.sp_flow_v0, 1, 1)

        l_flow.addWidget(QLabel("Max Lump Size (mm):"), 1, 2)
        self.sp_lump = QDoubleSpinBox()
        self.sp_lump.setRange(20.0, 600.0)
        self.sp_lump.setValue(self.params.max_lump_size_mm)
        l_flow.addWidget(self.sp_lump, 1, 3)

        tab_flow.setLayout(l_flow)
        self.tabs.addTab(tab_flow, "Bulk Flow & Trajectory")

        # Tab 4: Design Report
        tab_rep = QWidget()
        l_rep = QVBoxLayout(tab_rep)
        self.lbl_report_status = QLabel("STATUS: CALCULATING...")
        self.lbl_report_status.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px;")
        l_rep.addWidget(self.lbl_report_status)

        self.lbl_report_details = QLabel()
        self.lbl_report_details.setWordWrap(True)
        self.lbl_report_details.setStyleSheet("font-family: 'Consolas', monospace; font-size: 11px; background-color: #0f172a; padding: 8px; border-radius: 4px;")
        l_rep.addWidget(self.lbl_report_details)

        tab_rep.setLayout(l_rep)
        self.tabs.addTab(tab_rep, "CEMA / AS 3990 Report")

        main_layout.addWidget(self.tabs)

        # Bottom Action Buttons
        btn_bar = QHBoxLayout()
        self.btn_recalc = QPushButton("Verify CEMA Flow")
        self.btn_recalc.clicked.connect(self._recalculate)
        btn_bar.addWidget(self.btn_recalc)

        btn_bar.addStretch()

        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_bar.addWidget(self.btn_close)

        main_layout.addLayout(btn_bar)

        # Live update hooks
        self.sp_drop_h.valueChanged.connect(self._recalculate)
        self.sp_angle.valueChanged.connect(self._recalculate)
        self.sp_hood_w.valueChanged.connect(self._recalculate)
        self.sp_flow_tph.valueChanged.connect(self._recalculate)
        self.sp_flow_v0.valueChanged.connect(self._recalculate)
        self.sp_liner_thk.valueChanged.connect(self._recalculate)

    def _sync_params_from_ui(self):
        self.params.name = self.ed_name.text()
        self.params.chute_config = self.cb_config.currentData()
        self.params.drop_height_m = self.sp_drop_h.value()
        self.params.chute_angle_deg = self.sp_angle.value()
        self.params.hood_width_mm = self.sp_hood_w.value()
        self.params.hood_depth_mm = self.sp_hood_d.value()
        self.params.shell_plate_thk_mm = self.sp_shell_thk.value()
        self.params.skirt_length_m = self.sp_skirt_l.value()
        self.params.liner_type = self.cb_liner_mat.currentData()
        self.params.liner_thickness_mm = self.sp_liner_thk.value()
        self.params.liner_tile_size_mm = self.sp_tile_sz.value()
        self.params.liner_bolt_dia_mm = self.sp_bolt_dia.value()
        self.params.has_inspection_doors = self.chk_doors.isChecked()
        self.params.conveyor_throughput_tph = self.sp_flow_tph.value()
        self.params.material_bulk_density_t_m3 = self.sp_flow_rho.value()
        self.params.incoming_belt_speed_m_s = self.sp_flow_v0.value()
        self.params.max_lump_size_mm = self.sp_lump.value()

    def _recalculate(self):
        self._sync_params_from_ui()
        self.report = TransferChuteEngine.calculate_design(self.params)
        self.preview_widget.update_data(self.params, self.report)

        if self.report.is_overall_ok:
            self.lbl_report_status.setText("STATUS: ADEQUATE (PASS)")
            self.lbl_report_status.setStyleSheet("color: #22c55e; font-size: 14px; font-weight: bold; padding: 4px;")
        else:
            self.lbl_report_status.setText("STATUS: REVISE (FAIL)")
            self.lbl_report_status.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; padding: 4px;")

        details = (
            f"STREAM VOLUMETRIC FLOW:     {self.report.volumetric_flow_rate_m3_s:.3f} m3/s\n"
            f"CHUTE CROSS-SECTION:        {self.report.chute_cross_section_m2:.2f} m2 (Stream Area: {self.report.stream_cross_section_m2:.3f} m2)\n"
            f"CHUTE CHOKE RATIO:          {self.report.choke_ratio:.2f} >= 2.50 ({'PASS' if self.report.flow_choke_ok else 'FAIL'})\n"
            f"IMPACT STREAM VELOCITY:     {self.report.impact_velocity_m_s:.2f} m/s\n"
            f"LUMP KINETIC IMPACT ENERGY: {self.report.single_lump_impact_energy_j:.1f} Joules\n"
            f"LINER DYNAMIC STRESS:       {self.report.liner_dynamic_stress_mpa:.1f} MPa <= {self.report.liner_allowable_stress_mpa:.1f} MPa ({'PASS' if self.report.liner_impact_ok else 'FAIL'})\n"
            f"VALLEY TRAJECTORY ANGLE:    {self.report.chute_valley_angle_deg:.1f}\u00b0 >= {self.report.min_recommended_angle_deg:.1f}\u00b0 ({'PASS' if self.report.trajectory_angle_ok else 'FAIL'})\n"
            f"ESTIMATED WEAR LIFE:        {self.report.estimated_wear_life_months:.1f} months\n"
            f"TOTAL LINER WEIGHT:         {self.report.total_liner_weight_kg:.0f} kg\n"
            f"CASING STEEL WEIGHT:        {self.report.casing_steel_weight_kg:.0f} kg\n\n"
            f"DESIGN NOTES:\n" + "\n".join(f"  * {n}" for n in self.report.design_notes)
        )
        self.lbl_report_details.setText(details)

    def _on_apply(self):
        self._recalculate()
        self.transfer_chute_applied.emit({
            "name": self.params.name,
            "drop_height_m": self.params.drop_height_m,
            "throughput_tph": self.params.conveyor_throughput_tph,
            "liner_type": self.params.liner_type.value,
            "is_overall_ok": self.report.is_overall_ok if self.report else False,
        })
        self.accept()
