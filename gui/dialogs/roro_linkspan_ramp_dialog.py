"""
gui/dialogs/roro_linkspan_ramp_dialog.py

Interactive CAD configuration dialog and real-time 2D CAD canvas
for Marine Quayside Ro-Ro Ferry Linkspan Ramp & Hydraulic Kingpost Pivot Hinge
(Tekla Component 1071).
Shortcut: Ctrl+Shift+4.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QPainterPath
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QDoubleSpinBox, QComboBox, QPushButton, QTabWidget,
    QWidget, QFrame
)

from core.roro_linkspan_ramp_engine import (
    RoRoLinkspanRampParameters, RoRoLinkspanRampReport,
    RoRoLinkspanRampEngine, LinkspanSupportType
)


class RoRoLinkspanRampPreviewWidget(QFrame):
    """Live 2D CAD cross-section & elevation preview canvas for Ro-Ro Linkspan Ramp 1071."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.setStyleSheet("background-color: #0b132b; border: 1px solid #1c2541; border-radius: 6px;")
        self.params = RoRoLinkspanRampParameters()
        self.engine = RoRoLinkspanRampEngine(self.params)
        self.report = self.engine.calculate()

    def set_data(self, params: RoRoLinkspanRampParameters, report: RoRoLinkspanRampReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Quayside Harbor Water Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        deck_y = int(h * 0.45)

        # 1. Quayside Reinforced Concrete Abutment Bankseat (Left)
        abutment_w_px = 75.0
        painter.fillRect(0, deck_y, abutment_w_px, h - deck_y, QColor("#1e293b"))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(0, deck_y, abutment_w_px, deck_y)
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(8, deck_y - 6, "Quayside Abutment")

        # Harbor Water Surface (Right)
        water_y = int(h * 0.72)
        painter.fillRect(abutment_w_px, water_y, w - abutment_w_px, h - water_y, QColor("#0c4a6e"))
        painter.setPen(QPen(QColor("#0284c7"), 1, Qt.PenStyle.DotLine))
        painter.drawLine(abutment_w_px, water_y, w, water_y)
        painter.drawText(w - 120, water_y - 5, "Harbor Mean Sea Level")

        # 2. Quayside Sole Plate & Cast Steel Pedestal Bearing
        hinge_x = abutment_w_px - 15.0
        hinge_y = deck_y - 12.0
        painter.setPen(QPen(QColor("#475569"), 1))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(hinge_x - 18.0, deck_y - 6.0, 36.0, 6.0))

        # Pedestal Bearing Housing
        painter.setPen(QPen(QColor("#64748b"), 2))
        painter.setBrush(QBrush(QColor("#475569")))
        painter.drawRect(QRectF(hinge_x - 12.0, hinge_y - 8.0, 24.0, 14.0))

        # 3. Forged Alloy Shore Pivot Hinge Pin
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.drawEllipse(QRectF(hinge_x - 7.0, hinge_y - 7.0, 14.0, 14.0))

        # 4. Main Longitudinal Box Girder (Articulated Bridge Ramp)
        seaward_x = w - 60.0
        # Slope elevation according to articulation angle
        slope_drop_px = 25.0
        seaward_y = deck_y + slope_drop_px

        painter.setPen(QPen(QColor("#0284c7"), 4))
        painter.drawLine(int(hinge_x), int(hinge_y), int(seaward_x), int(seaward_y))

        # Box Girder Bottom Line
        girder_depth_px = 16.0
        painter.setPen(QPen(QColor("#0369a1"), 2))
        painter.drawLine(int(hinge_x), int(hinge_y + girder_depth_px), int(seaward_x), int(seaward_y + girder_depth_px))

        # Transverse Web Stiffeners along Ramp
        painter.setPen(QPen(QColor("#0284c7"), 1, Qt.PenStyle.DashLine))
        stiff_count = 6
        for i in range(1, stiff_count):
            frac = i / stiff_count
            sx = hinge_x + frac * (seaward_x - hinge_x)
            sy = hinge_y + frac * (seaward_y - hinge_y)
            painter.drawLine(int(sx), int(sy), int(sx), int(sy + girder_depth_px))

        # 5. Roadway Deck Plate & Crash Barrier Guardrail
        painter.setPen(QPen(QColor("#cbd5e1"), 2))
        painter.drawLine(int(hinge_x), int(hinge_y - 12.0), int(seaward_x), int(seaward_y - 12.0))

        # 6. Seaward Articulated Transition Toe Finger Flaps
        flap_end_x = seaward_x + 35.0
        flap_end_y = seaward_y + 10.0
        painter.setPen(QPen(QColor("#eab308"), 3))
        painter.drawLine(int(seaward_x), int(seaward_y), int(flap_end_x), int(flap_end_y))
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#facc15"))
        painter.drawText(int(flap_end_x - 30), int(flap_end_y + 14), "Toe Flaps")

        # 7. Hydraulic Hoist Kingpost Suspension Bracket & Cylinder Clevis
        lug_x = seaward_x - 30.0
        lug_y = seaward_y - 15.0
        painter.setPen(QPen(QColor("#f97316"), 2))
        painter.setBrush(QBrush(QColor("#f97316")))
        painter.drawEllipse(QRectF(lug_x - 5.0, lug_y - 5.0, 10.0, 10.0))

        # Hydraulic Cylinder Ram Representation
        painter.setPen(QPen(QColor("#f97316"), 2, Qt.PenStyle.DashDotLine))
        painter.drawLine(int(lug_x), int(lug_y), int(lug_x), int(lug_y - 50.0))

        # Text Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#fbbf24"))
        painter.drawText(15, 22, f"Linkspan Bridge Span: {self.params.ramp_span_length_m:.1f}m | Hinge Pin: \u00d8{self.params.hinge_pin_dia_mm:.0f}mm")
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 38, f"Hinge Shear Util: {self.report.hinge_pin_shear_utilization:.2f} | Girder Bending Util: {self.report.girder_bending_utilization:.2f}")
        painter.drawText(15, 54, f"Live Load Deflection: {self.report.live_load_deflection_mm:.1f}mm (L/500 cap: {self.report.allowable_deflection_mm:.1f}mm, Util: {self.report.deflection_utilization:.2f})")

        # Adequacy Badge
        badge_rect = QRectF(w - 130, 12, 115, 24)
        badge_bg = QColor("#10b981") if self.report.is_adequate else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_bg))
        painter.drawRoundedRect(badge_rect, 4, 4)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        badge_txt = "ADEQUATE" if self.report.is_adequate else "CHECK NEEDED"
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, f"Status: {badge_txt}")


class RoRoLinkspanRampDialog(QDialog):
    """
    Marine Quayside Ro-Ro Ferry Linkspan Ramp & Hydraulic Kingpost Pivot Hinge Dialog (Component 1071).
    Shortcut: Ctrl+Shift+4.
    """
    linkspan_applied = Signal(object)
    applied = Signal(object)
    create_elements_requested = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[RoRoLinkspanRampParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Marine Quayside Ro-Ro Linkspan Ramp (1071)")
        self.resize(800, 530)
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

        self.params = params or RoRoLinkspanRampParameters()
        self.engine = RoRoLinkspanRampEngine(self.params)
        self.report = self.engine.calculate()

        self._init_ui()
        self._update_calculation()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        header = QLabel("Marine Quayside Ro-Ro Ferry Linkspan Ramp & Kingpost Pivot Hinge (1071)\n"
                        "Compliant with BS 6349, PIANC MarCom WG 152, EN 1993-2, & EN 1992-1-1 [Ctrl+Shift+4]")
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8; margin-bottom: 4px;")
        main_layout.addWidget(header)

        content_layout = QHBoxLayout()

        self.tabs = QTabWidget()
        self._create_span_tab()
        self._create_hinge_tab()
        self._create_girders_tab()
        self._create_loading_tab()
        content_layout.addWidget(self.tabs, stretch=1)

        self.preview_widget = RoRoLinkspanRampPreviewWidget()
        content_layout.addWidget(self.preview_widget, stretch=1)
        main_layout.addLayout(content_layout)

        self.lbl_results = QLabel()
        self.lbl_results.setStyleSheet("background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 6px; font-size: 11px;")
        main_layout.addWidget(self.lbl_results)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_apply = QPushButton("Apply (Ctrl+Shift+4)")
        btn_apply.clicked.connect(self._apply)
        btn_layout.addWidget(btn_apply)

        btn_create = QPushButton("Create 3D Elements")
        btn_create.clicked.connect(self._create_3d)
        btn_layout.addWidget(btn_create)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(btn_close)

        main_layout.addLayout(btn_layout)

    def _create_span_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Support System:"), 0, 0)
        self.combo_support = QComboBox()
        for s in LinkspanSupportType:
            self.combo_support.addItem(s.value)
        self.combo_support.setCurrentText(self.params.support_type.value)
        self.combo_support.currentIndexChanged.connect(self._update_params)
        grid.addWidget(self.combo_support, 0, 1)

        grid.addWidget(QLabel("Ramp Span (m):"), 1, 0)
        self.spin_span = QDoubleSpinBox()
        self.spin_span.setRange(18.0, 60.0)
        self.spin_span.setValue(self.params.ramp_span_length_m)
        self.spin_span.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_span, 1, 1)

        grid.addWidget(QLabel("Carriageway Width (m):"), 2, 0)
        self.spin_road_w = QDoubleSpinBox()
        self.spin_road_w.setRange(4.5, 16.0)
        self.spin_road_w.setValue(self.params.carriageway_width_m)
        self.spin_road_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_road_w, 2, 1)

        grid.addWidget(QLabel("Tidal Articulation Angle (\u00b0):"), 3, 0)
        self.spin_angle = QDoubleSpinBox()
        self.spin_angle.setRange(2.0, 12.0)
        self.spin_angle.setValue(self.params.articulation_angle_deg)
        self.spin_angle.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_angle, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Span & Roadway")

    def _create_hinge_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Shore Hinge Pin OD (mm):"), 0, 0)
        self.spin_pin_od = QDoubleSpinBox()
        self.spin_pin_od.setRange(180.0, 450.0)
        self.spin_pin_od.setValue(self.params.hinge_pin_dia_mm)
        self.spin_pin_od.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_pin_od, 0, 1)

        grid.addWidget(QLabel("Pedestal Bearing Width (mm):"), 1, 0)
        self.spin_ped_w = QDoubleSpinBox()
        self.spin_ped_w.setRange(250.0, 800.0)
        self.spin_ped_w.setValue(self.params.pedestal_bearing_width_mm)
        self.spin_ped_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_ped_w, 1, 1)

        grid.addWidget(QLabel("Bankseat Concrete fck (MPa):"), 2, 0)
        self.spin_fck = QDoubleSpinBox()
        self.spin_fck.setRange(25.0, 70.0)
        self.spin_fck.setValue(self.params.concrete_fck_mpa)
        self.spin_fck.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_fck, 2, 1)

        grid.addWidget(QLabel("Factored Reaction (kN):"), 3, 0)
        self.spin_react = QDoubleSpinBox()
        self.spin_react.setRange(1500.0, 10000.0)
        self.spin_react.setValue(self.params.shore_reaction_uls_kn)
        self.spin_react.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_react, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Hinge & Abutment")

    def _create_girders_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Box Girder Depth (mm):"), 0, 0)
        self.spin_box_d = QDoubleSpinBox()
        self.spin_box_d.setRange(1400.0, 3500.0)
        self.spin_box_d.setValue(self.params.box_girder_depth_mm)
        self.spin_box_d.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_box_d, 0, 1)

        grid.addWidget(QLabel("Box Girder Width (mm):"), 1, 0)
        self.spin_box_w = QDoubleSpinBox()
        self.spin_box_w.setRange(600.0, 1800.0)
        self.spin_box_w.setValue(self.params.box_girder_width_mm)
        self.spin_box_w.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_box_w, 1, 1)

        grid.addWidget(QLabel("Box Flange Thk (mm):"), 2, 0)
        self.spin_flange_t = QDoubleSpinBox()
        self.spin_flange_t.setRange(20.0, 60.0)
        self.spin_flange_t.setValue(self.params.box_flange_thk_mm)
        self.spin_flange_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_flange_t, 2, 1)

        grid.addWidget(QLabel("Deck Plate Thk (mm):"), 3, 0)
        self.spin_deck_t = QDoubleSpinBox()
        self.spin_deck_t.setRange(12.0, 28.0)
        self.spin_deck_t.setValue(self.params.deck_plate_thk_mm)
        self.spin_deck_t.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_deck_t, 3, 1)

        grid.setRowStretch(4, 1)
        self.tabs.addTab(tab, "Box Girders")

    def _create_loading_tab(self):
        tab = QWidget()
        grid = QGridLayout(tab)

        grid.addWidget(QLabel("Freight Trailer Load (t):"), 0, 0)
        self.spin_truck = QDoubleSpinBox()
        self.spin_truck.setRange(30.0, 150.0)
        self.spin_truck.setValue(self.params.design_vehicle_weight_tonnes)
        self.spin_truck.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_truck, 0, 1)

        grid.addWidget(QLabel("Max Axle Load (kN):"), 1, 0)
        self.spin_axle = QDoubleSpinBox()
        self.spin_axle.setRange(80.0, 300.0)
        self.spin_axle.setValue(self.params.abnormal_axle_load_kn)
        self.spin_axle.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_axle, 1, 1)

        grid.addWidget(QLabel("Toe Flap Segments:"), 2, 0)
        self.spin_flap_cnt = QDoubleSpinBox()
        self.spin_flap_cnt.setRange(2.0, 12.0)
        self.spin_flap_cnt.setDecimals(0)
        self.spin_flap_cnt.setValue(float(self.params.toe_flap_count))
        self.spin_flap_cnt.valueChanged.connect(self._update_params)
        grid.addWidget(self.spin_flap_cnt, 2, 1)

        grid.setRowStretch(3, 1)
        self.tabs.addTab(tab, "Live Loading & Flaps")

    def _update_params(self):
        self.params.support_type = LinkspanSupportType(self.combo_support.currentText())
        self.params.ramp_span_length_m = self.spin_span.value()
        self.params.carriageway_width_m = self.spin_road_w.value()
        self.params.articulation_angle_deg = self.spin_angle.value()

        self.params.hinge_pin_dia_mm = self.spin_pin_od.value()
        self.params.pedestal_bearing_width_mm = self.spin_ped_w.value()
        self.params.concrete_fck_mpa = self.spin_fck.value()
        self.params.shore_reaction_uls_kn = self.spin_react.value()

        self.params.box_girder_depth_mm = self.spin_box_d.value()
        self.params.box_girder_width_mm = self.spin_box_w.value()
        self.params.box_flange_thk_mm = self.spin_flange_t.value()
        self.params.deck_plate_thk_mm = self.spin_deck_t.value()

        self.params.design_vehicle_weight_tonnes = self.spin_truck.value()
        self.params.abnormal_axle_load_kn = self.spin_axle.value()
        self.params.toe_flap_count = int(self.spin_flap_cnt.value())

        self._update_calculation()

    def _update_calculation(self):
        self.report = self.engine.calculate(self.params)
        self.preview_widget.set_data(self.params, self.report)

        status_color = "#10b981" if self.report.is_adequate else "#ef4444"
        self.lbl_results.setText(
            f"<b>Status:</b> <span style='color:{status_color};'>{self.report.status_summary}</span><br>"
            f"* Shore Hinge Pin Shear: {self.report.hinge_pin_shear_stress_mpa:.1f} MPa / {self.report.allowable_pin_shear_mpa:.1f} MPa (Util: {self.report.hinge_pin_shear_utilization:.2f}) | Pedestal Bearing: {self.report.pedestal_bearing_stress_mpa:.1f} MPa (Util: {self.report.pedestal_bearing_utilization:.2f})<br>"
            f"* Main Box Girder Bending: {self.report.box_girder_bending_stress_mpa:.1f} MPa (Util: {self.report.girder_bending_utilization:.2f}) | Concrete Bearing: {self.report.concrete_bearing_stress_mpa:.1f} MPa (Util: {self.report.concrete_bearing_utilization:.2f})<br>"
            f"* Live Load Deflection: {self.report.live_load_deflection_mm:.1f} mm / {self.report.allowable_deflection_mm:.1f} mm (Util: {self.report.deflection_utilization:.2f}) | Deck Plate Util: {self.report.deck_plate_utilization:.2f}"
        )

    def _apply(self):
        self._update_calculation()
        self.linkspan_applied.emit(self.params)
        self.applied.emit(self.params)

    def _create_3d(self):
        self._apply()
        self.create_elements_requested.emit(self.params)
        self.accept()
