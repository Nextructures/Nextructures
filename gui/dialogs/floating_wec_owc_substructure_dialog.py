"""
gui/dialogs/floating_wec_owc_substructure_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Marine Floating Wave Energy Converter (WEC)
Oscillating Water Column (OWC) Substructure (Tekla Component 1059).
Keyboard Shortcut: Ctrl+Alt+Shift+3
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QGroupBox, QFormLayout, QLabel, QDoubleSpinBox, QSpinBox,
    QComboBox, QPushButton
)

from core.floating_wec_owc_substructure_engine import (
    FloatingWecOwcSubstructureParameters, FloatingWecOwcSubstructureReport,
    FloatingWecOwcSubstructureEngine, OwcChamberPattern
)


class FloatingWecOwcSubstructurePreviewWidget(QWidget):
    """2D Live CAD preview canvas for Floating WEC OWC Substructure (Component 1059)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = FloatingWecOwcSubstructureParameters()
        self.engine = FloatingWecOwcSubstructureEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: FloatingWecOwcSubstructureParameters, report: FloatingWecOwcSubstructureReport):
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
        cx = w * 0.50
        cy = h * 0.52

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 30000.0, h / 24000.0)

        # Still Water Line (Dashed Cyan)
        water_y = cy
        painter.setPen(QPen(QColor("#06b6d4"), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(QPointF(0, water_y), QPointF(w, water_y))
        painter.setFont(QFont("Segoe UI", 6))
        painter.setPen(QColor("#22d3ee"))
        painter.drawText(QPointF(12, water_y - 4), "STILL WATER LEVEL (SWL)")

        # 1. Central Concrete OWC Air Chamber
        cham_w_px = max(60.0, min(140.0, self.params.chamber_length_mm * scale))
        cham_h_px = max(80.0, min(170.0, self.params.chamber_height_mm * scale))
        cham_x = cx - cham_w_px * 0.5
        cham_y = water_y - cham_h_px * 0.45

        painter.setPen(QPen(QColor("#1e3a8a"), 2))
        painter.setBrush(QBrush(QColor(30, 58, 138, 140)))
        painter.drawRect(QRectF(cham_x, cham_y, cham_w_px, cham_h_px))

        # 2. Submerged Wave Intake Lip (Left/Front bottom)
        lip_d_px = max(20.0, min(55.0, self.params.submerged_lip_depth_mm * scale))
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 180)))
        painter.drawRect(QRectF(cham_x, cham_y + cham_h_px, 16, lip_d_px))

        painter.setFont(QFont("Segoe UI", 6, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(QPointF(cham_x - 35, cham_y + cham_h_px + lip_d_px * 0.5), "WAVE LIP")

        # 3. Tapered Aerodynamic Plenum Nozzle (Top of Chamber)
        noz_h_px = max(15.0, min(35.0, self.params.nozzle_height_mm * scale))
        noz_throat_w = max(18.0, min(35.0, self.params.duct_diameter_mm * scale))
        noz_top_y = cham_y - noz_h_px

        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor(56, 189, 248, 140)))
        painter.drawPolygon([
            QPointF(cham_x + 10, cham_y),
            QPointF(cham_x + cham_w_px - 10, cham_y),
            QPointF(cx + noz_throat_w * 0.5, noz_top_y),
            QPointF(cx - noz_throat_w * 0.5, noz_top_y)
        ])

        # 4. Wells Turbine Ring Flange & Generator Pod
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor(245, 158, 11, 200)))
        painter.drawRect(QRectF(cx - noz_throat_w * 0.5 - 4, noz_top_y - 12, noz_throat_w + 8, 12))

        painter.setFont(QFont("Segoe UI", 6, QFont.Weight.Bold))
        painter.setPen(QColor("#fde047"))
        painter.drawText(QPointF(cx - 30, noz_top_y - 16), f"WELLS TURBINE ({self.params.rated_pneumatic_power_kw:.0f}kW)")

        # 5. Lateral Outrigger Pontoons (Port & Starboard)
        pont_w_px = max(30.0, min(70.0, self.params.outrigger_width_mm * scale))
        pont_h_px = max(35.0, min(80.0, self.params.outrigger_height_mm * scale))
        spacing_px = max(70.0, min(160.0, self.params.pontoon_spacing_mm * scale))
        port_x = cx - spacing_px * 0.5 - pont_w_px * 0.5
        stbd_x = cx + spacing_px * 0.5 - pont_w_px * 0.5
        pont_y = water_y - pont_h_px * 0.35

        painter.setPen(QPen(QColor("#0ea5e9"), 2))
        painter.setBrush(QBrush(QColor(14, 165, 233, 130)))
        painter.drawRect(QRectF(port_x, pont_y, pont_w_px, pont_h_px))
        painter.drawRect(QRectF(stbd_x, pont_y, pont_w_px, pont_h_px))

        # Connecting Bridging Truss to Pontoons
        painter.setPen(QPen(QColor("#10b981"), 2))
        painter.drawLine(QPointF(port_x + pont_w_px, cham_y + 15), QPointF(cham_x, cham_y + 15))
        painter.drawLine(QPointF(cham_x + cham_w_px, cham_y + 15), QPointF(stbd_x, cham_y + 15))

        # 6. Catenary Mooring Hawse Lugs
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.setBrush(QBrush(QColor("#b91c1c")))
        painter.drawEllipse(QPointF(port_x + 5, pont_y + pont_h_px - 8), 4, 4)
        painter.drawEllipse(QPointF(stbd_x + pont_w_px - 5, pont_y + pont_h_px - 8), 4, 4)

        # Title & Engineering Overlay
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(12, 20, "FLOATING WEC OSCILLATING WATER COLUMN (1059)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"OWC Chamber {self.params.chamber_length_mm/1000:.0f}mx{self.params.chamber_width_mm/1000:.0f}m (Lip Depth {self.params.submerged_lip_depth_mm/1000:.1f}m) | Wells Turbine Throat \u00d8{self.params.duct_diameter_mm:.0f}mm | Outriggers {self.params.outrigger_length_mm/1000:.0f}m")
        painter.drawText(12, 54, f"Buoyancy FOS: {self.report.buoyancy_reserve_ratio:.2f} | Chamber Wall Util: {self.report.chamber_wall_utilization:.2f} | Duct Velocity: {self.report.duct_air_velocity_m_s:.1f} m/s (Util {self.report.duct_velocity_utilization:.2f})")

        # Status Badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(QPen(badge_color, 2))
        painter.setBrush(QBrush(QColor(badge_color.red(), badge_color.green(), badge_color.blue(), 50)))
        painter.drawRoundedRect(QRectF(w - 120, 10, 108, 28), 4, 4)
        painter.setPen(badge_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(w - 110, 28, f"{self.report.status} ({(self.report.overall_utilization*100):.0f}%)")


class FloatingWecOwcSubstructureDialog(QDialog):
    """Tekla Structures Dialog for Floating WEC OWC Substructure (Component 1059)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    wec_applied = Signal(object)
    owc_applied = Signal(object)

    def __init__(self, params: Optional[FloatingWecOwcSubstructureParameters] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = params or FloatingWecOwcSubstructureParameters()
        self.setWindowTitle("Marine Floating WEC Oscillating Water Column (1059) [Ctrl+Alt+Shift+3]")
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
        self.preview_widget = FloatingWecOwcSubstructurePreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=1)

        # Tab Widget
        self.tabs = QTabWidget(self)

        # Tab 1: OWC Air Chamber & Lip
        tab_cham = QWidget()
        lay_cham = QVBoxLayout(tab_cham)
        grp_c = QGroupBox("Concrete OWC Air Chamber & Submerged Lip")
        f_c = QFormLayout(grp_c)

        self.combo_pat = QComboBox()
        self.combo_pat.addItems([e.value for e in OwcChamberPattern])
        self.combo_pat.setCurrentText(self.params.chamber_type.value)
        self.combo_pat.currentTextChanged.connect(self._on_param_change)
        f_c.addRow("Chamber Geometry:", self.combo_pat)

        self.spin_c_len = QDoubleSpinBox()
        self.spin_c_len.setRange(6000.0, 24000.0)
        self.spin_c_len.setValue(self.params.chamber_length_mm)
        self.spin_c_len.setSuffix(" mm")
        self.spin_c_len.valueChanged.connect(self._on_param_change)
        f_c.addRow("Chamber Length:", self.spin_c_len)

        self.spin_c_w = QDoubleSpinBox()
        self.spin_c_w.setRange(5000.0, 20000.0)
        self.spin_c_w.setValue(self.params.chamber_width_mm)
        self.spin_c_w.setSuffix(" mm")
        self.spin_c_w.valueChanged.connect(self._on_param_change)
        f_c.addRow("Chamber Width:", self.spin_c_w)

        self.spin_c_h = QDoubleSpinBox()
        self.spin_c_h.setRange(8000.0, 30000.0)
        self.spin_c_h.setValue(self.params.chamber_height_mm)
        self.spin_c_h.setSuffix(" mm")
        self.spin_c_h.valueChanged.connect(self._on_param_change)
        f_c.addRow("Chamber Height:", self.spin_c_h)

        self.spin_lip_d = QDoubleSpinBox()
        self.spin_lip_d.setRange(2000.0, 10000.0)
        self.spin_lip_d.setValue(self.params.submerged_lip_depth_mm)
        self.spin_lip_d.setSuffix(" mm")
        self.spin_lip_d.valueChanged.connect(self._on_param_change)
        f_c.addRow("Submerged Lip Depth:", self.spin_lip_d)

        self.spin_lip_t = QDoubleSpinBox()
        self.spin_lip_t.setRange(300.0, 1500.0)
        self.spin_lip_t.setValue(self.params.lip_thickness_mm)
        self.spin_lip_t.setSuffix(" mm")
        self.spin_lip_t.valueChanged.connect(self._on_param_change)
        f_c.addRow("Intake Lip Thickness:", self.spin_lip_t)

        lay_cham.addWidget(grp_c)
        self.tabs.addTab(tab_cham, "Chamber & Lip")

        # Tab 2: Wells Turbine & Plenum
        tab_turb = QWidget()
        lay_turb = QVBoxLayout(tab_turb)
        grp_t = QGroupBox("Aerodynamic Plenum Nozzle & Wells Turbine")
        f_t = QFormLayout(grp_t)

        self.spin_duct_dia = QDoubleSpinBox()
        self.spin_duct_dia.setRange(800.0, 4000.0)
        self.spin_duct_dia.setValue(self.params.duct_diameter_mm)
        self.spin_duct_dia.setSuffix(" mm")
        self.spin_duct_dia.valueChanged.connect(self._on_param_change)
        f_t.addRow("Turbine Duct Throat Diameter:", self.spin_duct_dia)

        self.spin_noz_h = QDoubleSpinBox()
        self.spin_noz_h.setRange(1000.0, 6000.0)
        self.spin_noz_h.setValue(self.params.nozzle_height_mm)
        self.spin_noz_h.setSuffix(" mm")
        self.spin_noz_h.valueChanged.connect(self._on_param_change)
        f_t.addRow("Plenum Nozzle Height:", self.spin_noz_h)

        self.spin_power = QDoubleSpinBox()
        self.spin_power.setRange(100.0, 3000.0)
        self.spin_power.setValue(self.params.rated_pneumatic_power_kw)
        self.spin_power.setSuffix(" kW")
        self.spin_power.valueChanged.connect(self._on_param_change)
        f_t.addRow("Rated Turbine Power:", self.spin_power)

        self.spin_air_p = QDoubleSpinBox()
        self.spin_air_p.setRange(10.0, 250.0)
        self.spin_air_p.setValue(self.params.max_internal_air_pressure_kpa)
        self.spin_air_p.setSuffix(" kPa")
        self.spin_air_p.valueChanged.connect(self._on_param_change)
        f_t.addRow("Peak Internal Air Pressure:", self.spin_air_p)

        lay_turb.addWidget(grp_t)
        self.tabs.addTab(tab_turb, "Turbine & Plenum")

        # Tab 3: Outrigger Pontoons & Mooring
        tab_pon = QWidget()
        lay_pon = QVBoxLayout(tab_pon)
        grp_p = QGroupBox("Lateral Buoyancy Pontoons & Catenary Mooring")
        f_p = QFormLayout(grp_p)

        self.spin_out_l = QDoubleSpinBox()
        self.spin_out_l.setRange(10000.0, 45000.0)
        self.spin_out_l.setValue(self.params.outrigger_length_mm)
        self.spin_out_l.setSuffix(" mm")
        self.spin_out_l.valueChanged.connect(self._on_param_change)
        f_p.addRow("Outrigger Pontoon Length:", self.spin_out_l)

        self.spin_out_w = QDoubleSpinBox()
        self.spin_out_w.setRange(2500.0, 10000.0)
        self.spin_out_w.setValue(self.params.outrigger_width_mm)
        self.spin_out_w.setSuffix(" mm")
        self.spin_out_w.valueChanged.connect(self._on_param_change)
        f_p.addRow("Outrigger Pontoon Width:", self.spin_out_w)

        self.spin_spacing = QDoubleSpinBox()
        self.spin_spacing.setRange(8000.0, 35000.0)
        self.spin_spacing.setValue(self.params.pontoon_spacing_mm)
        self.spin_spacing.setSuffix(" mm")
        self.spin_spacing.valueChanged.connect(self._on_param_change)
        f_p.addRow("Twin Pontoon Spacing:", self.spin_spacing)

        self.spin_draft = QDoubleSpinBox()
        self.spin_draft.setRange(4000.0, 18000.0)
        self.spin_draft.setValue(self.params.operating_draft_mm)
        self.spin_draft.setSuffix(" mm")
        self.spin_draft.valueChanged.connect(self._on_param_change)
        f_p.addRow("Operational Draft:", self.spin_draft)

        self.spin_wave_hs = QDoubleSpinBox()
        self.spin_wave_hs.setRange(1.0, 10.0)
        self.spin_wave_hs.setValue(self.params.significant_wave_height_m)
        self.spin_wave_hs.setSuffix(" m")
        self.spin_wave_hs.valueChanged.connect(self._on_param_change)
        f_p.addRow("Significant Wave Height (Hs):", self.spin_wave_hs)

        self.spin_wave_tp = QDoubleSpinBox()
        self.spin_wave_tp.setRange(3.0, 16.0)
        self.spin_wave_tp.setValue(self.params.peak_wave_period_s)
        self.spin_wave_tp.setSuffix(" s")
        self.spin_wave_tp.valueChanged.connect(self._on_param_change)
        f_p.addRow("Peak Wave Period (Tp):", self.spin_wave_tp)

        self.spin_mbl = QDoubleSpinBox()
        self.spin_mbl.setRange(1000.0, 12000.0)
        self.spin_mbl.setValue(self.params.mooring_mbl_kn)
        self.spin_mbl.setSuffix(" kN")
        self.spin_mbl.valueChanged.connect(self._on_param_change)
        f_p.addRow("Mooring Chain MBL:", self.spin_mbl)

        lay_pon.addWidget(grp_p)
        self.tabs.addTab(tab_pon, "Pontoons & Metocean")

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
        self.params.chamber_type = OwcChamberPattern(self.combo_pat.currentText())
        self.params.chamber_length_mm = self.spin_c_len.value()
        self.params.chamber_width_mm = self.spin_c_w.value()
        self.params.chamber_height_mm = self.spin_c_h.value()
        self.params.submerged_lip_depth_mm = self.spin_lip_d.value()
        self.params.lip_thickness_mm = self.spin_lip_t.value()
        self.params.duct_diameter_mm = self.spin_duct_dia.value()
        self.params.nozzle_height_mm = self.spin_noz_h.value()
        self.params.rated_pneumatic_power_kw = self.spin_power.value()
        self.params.max_internal_air_pressure_kpa = self.spin_air_p.value()
        self.params.outrigger_length_mm = self.spin_out_l.value()
        self.params.outrigger_width_mm = self.spin_out_w.value()
        self.params.pontoon_spacing_mm = self.spin_spacing.value()
        self.params.operating_draft_mm = self.spin_draft.value()
        self.params.significant_wave_height_m = self.spin_wave_hs.value()
        self.params.peak_wave_period_s = self.spin_wave_tp.value()
        self.params.mooring_mbl_kn = self.spin_mbl.value()
        self._recalculate()

    def _recalculate(self):
        self.engine = FloatingWecOwcSubstructureEngine(self.params)
        report = self.engine.calculate()
        self.preview_widget.set_data(self.params, report)

    def _on_apply_clicked(self):
        self._on_param_change()
        self.applied.emit(self.params)
        self.wec_applied.emit(self.params)
        self.owc_applied.emit(self.params)

    def _on_create_clicked(self):
        self._on_param_change()
        self.create_elements_requested.emit(self.params)
        self.applied.emit(self.params)
        self.wec_applied.emit(self.params)
        self.owc_applied.emit(self.params)
        self.accept()

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
