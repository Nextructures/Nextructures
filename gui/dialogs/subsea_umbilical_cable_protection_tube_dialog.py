"""
gui/dialogs/subsea_umbilical_cable_protection_tube_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Umbilical Dynamic Cable Protection Tube (CPT) Hang-Off Collar (Tekla 1033 / Ctrl+Alt+F7).
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPaintEvent
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QDoubleSpinBox, QSpinBox, QComboBox,
    QPushButton, QGroupBox, QFormLayout
)

from core.subsea_umbilical_cable_protection_tube_engine import (
    SubseaUmbilicalCableProtectionTubeParameters, SubseaUmbilicalCableProtectionTubeEngine,
    SubseaUmbilicalCableProtectionTubeReport, HangOffCollarStyle
)


class SubseaUmbilicalCableProtectionTubePreviewWidget(QWidget):
    """Real-time 2D CAD cross-section canvas rendering CPT hang-off collar and wedges."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 400)
        self.params: Optional[SubseaUmbilicalCableProtectionTubeParameters] = None
        self.report: Optional[SubseaUmbilicalCableProtectionTubeReport] = None

    def update_data(self, params: SubseaUmbilicalCableProtectionTubeParameters, report: SubseaUmbilicalCableProtectionTubeReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#0f172a"))

        # CAD grid
        painter.setPen(QPen(QColor("#1e293b"), 1.0, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        if not self.params or not self.report:
            painter.setPen(QColor("#94a3b8"))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, "No Parameters Loaded")
            return

        p = self.params
        r = self.report

        cx = w / 2.0
        cy = h * 0.52
        scale = min(w / (p.hangoff_flange_od_mm * 1.6), h / (p.collar_axial_length_mm * 2.8))

        flg_w = p.hangoff_flange_od_mm * scale
        flg_h = max(10.0, p.hangoff_flange_thk_mm * scale)
        barrel_w = p.cpt_sleeve_od_mm * 1.15 * scale
        barrel_h = p.collar_axial_length_mm * scale
        cpt_w = p.cpt_sleeve_od_mm * scale
        umb_w = p.umbilical_od_mm * scale

        # 1. Cellar Deck Plate / Landing Rim
        deck_y = cy + flg_h / 2.0
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#64748b"), 2.0))
        painter.drawRect(QRectF(cx - flg_w * 0.65, deck_y, flg_w * 1.3, 16.0))

        # 2. CPT J-Tube Guide Sleeve Below Deck
        cpt_len = barrel_h * 0.9
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawRect(QRectF(cx - cpt_w / 2.0, deck_y + 16.0, cpt_w, cpt_len))

        # 3. Forged Hang-Off Collar Flange (Split Halves)
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        # Left flange half
        painter.drawRect(QRectF(cx - flg_w / 2.0, cy - flg_h / 2.0, flg_w / 2.0 - 2.0, flg_h))
        # Right flange half
        painter.drawRect(QRectF(cx + 2.0, cy - flg_h / 2.0, flg_w / 2.0 - 2.0, flg_h))

        # 4. Upper Conical Wedge Housing Barrel
        bar_y = cy - flg_h / 2.0 - barrel_h
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.8))
        painter.drawRect(QRectF(cx - barrel_w / 2.0, bar_y, barrel_w, barrel_h))

        # 5. Dual Conical Gripping Slip Wedges
        w_w = (barrel_w - umb_w) / 2.0 - 2.0
        w_h = barrel_h * 0.70
        w_y = bar_y + barrel_h * 0.15
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#fbbf24"), 1.5))
        # Left wedge
        painter.drawRect(QRectF(cx - umb_w / 2.0 - w_w, w_y, w_w, w_h))
        # Right wedge
        painter.drawRect(QRectF(cx + umb_w / 2.0, w_y, w_w, w_h))

        # 6. Clamping Stud Bolts and Nuts
        bolt_w = max(5.0, p.bolt_dia_mm * scale * 0.5)
        bolt_h = flg_h * 1.8
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.2))
        bx_offset = flg_w * 0.38
        painter.drawRect(QRectF(cx - bx_offset - bolt_w / 2.0, cy - bolt_h / 2.0, bolt_w, bolt_h))
        painter.drawRect(QRectF(cx + bx_offset - bolt_w / 2.0, cy - bolt_h / 2.0, bolt_w, bolt_h))

        # 7. Subsea Umbilical Cable Core (Red Core passing through center)
        painter.setBrush(QBrush(QColor("#ef4444")))
        painter.setPen(QPen(QColor("#fca5a5"), 2.0))
        painter.drawRect(QRectF(cx - umb_w / 2.0, 35.0, umb_w, h - 50.0))

        # Internal optical/hydraulic bundle conduits
        painter.setPen(QPen(QColor("#b91c1c"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(int(cx - umb_w * 0.25), 35, int(cx - umb_w * 0.25), int(h - 15))
        painter.drawLine(int(cx + umb_w * 0.25), 35, int(cx + umb_w * 0.25), int(h - 15))

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Subsea Umbilical Dynamic CPT Hang-Off Collar (Tekla 1033)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"Umbilical: \u00d8{p.umbilical_od_mm:.1f} mm | CPT: \u00d8{p.cpt_sleeve_od_mm:.1f} mm | Tension: {p.suspended_tension_kn:.1f} kN")
        painter.drawText(20, 64, f"Slip Resistance: {r.axial_slip_resistance_kn:.1f} kN (Util: {r.axial_slip_utilization:.3f}) | Radial Crush: {r.umbilical_radial_crush_pressure_mpa:.2f} MPa (Util: {r.crush_pressure_utilization:.3f})")
        painter.drawText(20, 80, f"Bolt Stress: {r.bolt_tensile_stress_mpa:.1f} MPa (Util: {r.bolt_tensile_utilization:.3f}) | Flange Stress: {r.collar_flange_bending_stress_mpa:.1f} MPa (Util: {r.flange_bending_utilization:.3f})")
        painter.drawText(20, 96, f"Style: {p.collar_style.value} | Governed By: {r.governing_mode}")

        # Status badge
        is_pass = (r.status == "PASS")
        badge_color = QColor("#16a34a") if is_pass else QColor("#dc2626")
        painter.setBrush(QBrush(badge_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(w - 110, 16, 90, 26), 4.0, 4.0)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_txt = f"{r.status} {r.overall_utilization:.2f}"
        painter.drawText(QRectF(w - 110, 16, 90, 26), Qt.AlignmentFlag.AlignCenter, status_txt)


class SubseaUmbilicalCableProtectionTubeDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Subsea Umbilical CPT Hang-Off 1033."""

    hangoff_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = SubseaUmbilicalCableProtectionTubeParameters()
        self._updating = False

        self.setWindowTitle("Subsea Umbilical Dynamic CPT Hang-Off Collar (Tekla 1033) - API 17E / ISO 13628-5")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Umbilical & CPT Geometry
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_umb_od = QDoubleSpinBox()
        self.spin_umb_od.setRange(50.0, 300.0)
        self.spin_umb_od.setSuffix(" mm")
        self.spin_umb_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Umbilical Cable OD:", self.spin_umb_od)

        self.spin_cpt_od = QDoubleSpinBox()
        self.spin_cpt_od.setRange(150.0, 500.0)
        self.spin_cpt_od.setSuffix(" mm")
        self.spin_cpt_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("CPT Casing Sleeve OD:", self.spin_cpt_od)

        self.spin_flg_od = QDoubleSpinBox()
        self.spin_flg_od.setRange(350.0, 900.0)
        self.spin_flg_od.setSuffix(" mm")
        self.spin_flg_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Hang-Off Flange OD:", self.spin_flg_od)

        self.spin_flg_thk = QDoubleSpinBox()
        self.spin_flg_thk.setRange(40.0, 160.0)
        self.spin_flg_thk.setSuffix(" mm")
        self.spin_flg_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Flange Thickness:", self.spin_flg_thk)

        self.spin_barrel_l = QDoubleSpinBox()
        self.spin_barrel_l.setRange(250.0, 800.0)
        self.spin_barrel_l.setSuffix(" mm")
        self.spin_barrel_l.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Grip Barrel Length:", self.spin_barrel_l)

        self.tabs.addTab(tab_geom, "Umbilical & CPT Flange")

        # Tab 2: Gripping Wedges & Loads
        tab_wedge = QWidget()
        form_wedge = QFormLayout(tab_wedge)

        self.spin_taper = QDoubleSpinBox()
        self.spin_taper.setRange(5.0, 25.0)
        self.spin_taper.setSuffix(" \u00b0")
        self.spin_taper.valueChanged.connect(self._on_param_changed)
        form_wedge.addRow("Wedge Taper Angle:", self.spin_taper)

        self.spin_tension = QDoubleSpinBox()
        self.spin_tension.setRange(50.0, 800.0)
        self.spin_tension.setSuffix(" kN")
        self.spin_tension.valueChanged.connect(self._on_param_changed)
        form_wedge.addRow("Suspended Tension Load:", self.spin_tension)

        self.spin_bolts = QSpinBox()
        self.spin_bolts.setRange(4, 16)
        self.spin_bolts.valueChanged.connect(self._on_param_changed)
        form_wedge.addRow("Clamping Stud Count:", self.spin_bolts)

        self.spin_bolt_dia = QDoubleSpinBox()
        self.spin_bolt_dia.setRange(20.0, 48.0)
        self.spin_bolt_dia.setSuffix(" mm")
        self.spin_bolt_dia.valueChanged.connect(self._on_param_changed)
        form_wedge.addRow("Stud Bolt Dia:", self.spin_bolt_dia)

        self.spin_preload = QDoubleSpinBox()
        self.spin_preload.setRange(50.0, 300.0)
        self.spin_preload.setSuffix(" kN")
        self.spin_preload.valueChanged.connect(self._on_param_changed)
        form_wedge.addRow("Stud Pre-Tension Load:", self.spin_preload)

        self.combo_style = QComboBox()
        for s in HangOffCollarStyle:
            self.combo_style.addItem(s.value, s)
        self.combo_style.currentIndexChanged.connect(self._on_param_changed)
        form_wedge.addRow("Collar Gripping Style:", self.combo_style)

        self.tabs.addTab(tab_wedge, "Wedges & Fasteners")

        left_panel.addWidget(self.tabs)

        # Summary HUD Group
        grp_results = QGroupBox("API Spec 17E / ISO 13628-5 Verification")
        vbox_res = QVBoxLayout(grp_results)

        self.lbl_status = QLabel("STATUS: CALCULATING...")
        self.lbl_status.setStyleSheet("font-weight: bold; font-size: 13px; color: #38bdf8;")
        vbox_res.addWidget(self.lbl_status)

        self.lbl_details = QLabel()
        self.lbl_details.setStyleSheet("font-size: 11px; color: #cbd5e1;")
        vbox_res.addWidget(self.lbl_details)

        left_panel.addWidget(grp_results)

        # Buttons
        h_btn = QHBoxLayout()
        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        h_btn.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        h_btn.addWidget(self.btn_close)

        left_panel.addLayout(h_btn)
        main_layout.addLayout(left_panel, 1)

        # Right 2D live preview canvas
        self.preview = SubseaUmbilicalCableProtectionTubePreviewWidget(self)
        main_layout.addWidget(self.preview, 2)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_umb_od.setValue(p.umbilical_od_mm)
        self.spin_cpt_od.setValue(p.cpt_sleeve_od_mm)
        self.spin_flg_od.setValue(p.hangoff_flange_od_mm)
        self.spin_flg_thk.setValue(p.hangoff_flange_thk_mm)
        self.spin_barrel_l.setValue(p.collar_axial_length_mm)
        self.spin_taper.setValue(p.wedge_taper_angle_deg)
        self.spin_tension.setValue(p.suspended_tension_kn)
        self.spin_bolts.setValue(p.bolt_count)
        self.spin_bolt_dia.setValue(p.bolt_dia_mm)
        self.spin_preload.setValue(p.bolt_pretension_kn)
        idx = self.combo_style.findData(p.collar_style)
        if idx >= 0:
            self.combo_style.setCurrentIndex(idx)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.umbilical_od_mm = self.spin_umb_od.value()
        p.cpt_sleeve_od_mm = self.spin_cpt_od.value()
        p.hangoff_flange_od_mm = self.spin_flg_od.value()
        p.hangoff_flange_thk_mm = self.spin_flg_thk.value()
        p.collar_axial_length_mm = self.spin_barrel_l.value()
        p.wedge_taper_angle_deg = self.spin_taper.value()
        p.suspended_tension_kn = self.spin_tension.value()
        p.bolt_count = self.spin_bolts.value()
        p.bolt_dia_mm = self.spin_bolt_dia.value()
        p.bolt_pretension_kn = self.spin_preload.value()
        p.collar_style = self.combo_style.currentData()

        self._recalculate()

    def _recalculate(self):
        engine = SubseaUmbilicalCableProtectionTubeEngine(self.params)
        report = engine.calculate()

        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Axial Slip Resistance: {report.axial_slip_resistance_kn:.1f} kN (Util: {report.axial_slip_utilization:.3f})\n"
            f"Umbilical Radial Crush: {report.umbilical_radial_crush_pressure_mpa:.2f} MPa (Util: {report.crush_pressure_utilization:.3f})\n"
            f"Clamping Stud Stress: {report.bolt_tensile_stress_mpa:.1f} MPa (Util: {report.bolt_tensile_utilization:.3f})\n"
            f"Collar Flange Stress: {report.collar_flange_bending_stress_mpa:.1f} MPa (Util: {report.flange_bending_utilization:.3f})\n"
            f"Governing Failure Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.hangoff_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
