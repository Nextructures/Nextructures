"""
gui/dialogs/subsea_hot_stab_manifold_panel_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea ROV Dual-Port Hot-Stab Hydraulic Interface Manifold Panel (Tekla 1031 / Ctrl+Alt+F11).
"""

from typing import Optional
import math
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPaintEvent
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QDoubleSpinBox, QSpinBox, QComboBox,
    QPushButton, QGroupBox, QFormLayout
)

from core.subsea_hot_stab_manifold_panel_engine import (
    SubseaHotStabManifoldPanelParameters, SubseaHotStabManifoldPanelEngine,
    SubseaHotStabManifoldPanelReport, HotStabReceptacleType
)


class SubseaHotStabManifoldPanelPreviewWidget(QWidget):
    """Real-time 2D CAD elevation canvas rendering the ROV hot-stab interface panel."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[SubseaHotStabManifoldPanelParameters] = None
        self.report: Optional[SubseaHotStabManifoldPanelReport] = None

    def update_data(self, params: SubseaHotStabManifoldPanelParameters, report: SubseaHotStabManifoldPanelReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Canvas background (dark modern CAD theme)
        painter.fillRect(0, 0, w, h, QColor("#0f172a"))

        # Grid lines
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
        cy = h * 0.48
        scale = min(w / (p.panel_width_mm * 1.55), h / (p.panel_height_mm * 1.55))

        pw = p.panel_width_mm * scale
        ph = p.panel_height_mm * scale

        # 1. 316L Stainless Steel Backing Plate
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 2.0))
        painter.drawRoundedRect(QRectF(cx - pw / 2.0, cy - ph / 2.0, pw, ph), 6.0, 6.0)

        # 2. High-Visibility Fluorescent Yellow Marine Marker Face
        border_inset = 12.0 * scale
        fw = pw - border_inset * 2.0
        fh = ph - border_inset * 2.0
        painter.setBrush(QBrush(QColor("#eab308")))  # Fluorescent yellow
        painter.setPen(QPen(QColor("#ca8a04"), 1.5))
        painter.drawRoundedRect(QRectF(cx - fw / 2.0, cy - fh / 2.0, fw, fh), 4.0, 4.0)

        # 3. API 17D Dual-Port Hot-Stab Female Receptacle & Guide Funnel
        rec_r = max(16.0, 65.0 * scale)
        funnel_r = rec_r * 1.45
        rec_cy = cy - fh * 0.12

        # Outer alignment conical guide funnel
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#475569"), 2.0))
        painter.drawEllipse(QPointF(cx, rec_cy), funnel_r, funnel_r)

        # Inner receptacle bore collar
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        painter.drawEllipse(QPointF(cx, rec_cy), rec_r, rec_r)

        # Dual Hydraulic Ports (A and B)
        port_r = max(4.0, (p.receptacle_bore_dia_mm / 4.0) * scale)
        painter.setBrush(QBrush(QColor("#38bdf8")))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(cx - rec_r * 0.38, rec_cy), port_r, port_r)
        painter.drawEllipse(QPointF(cx + rec_r * 0.38, rec_cy), port_r, port_r)

        # Receptacle Label
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        painter.setPen(QColor("#0f172a"))
        painter.drawText(QRectF(cx - 70, rec_cy + funnel_r + 2, 140, 16),
                         Qt.AlignmentFlag.AlignCenter, "API 17D TYPE 4")

        # 4. Dual Isolation Needle Valves with Orange T-Bar Handles
        v_offset = fw * 0.28
        v_y = cy + fh * 0.16
        for side in (-1.0, 1.0):
            vx = cx + side * v_offset
            # Valve body flange
            painter.setBrush(QBrush(QColor("#475569")))
            painter.setPen(QPen(QColor("#94a3b8"), 1.2))
            painter.drawEllipse(QPointF(vx, v_y), 14.0 * scale, 14.0 * scale)
            # Orange T-Bar handle
            painter.setBrush(QBrush(QColor("#f97316")))
            painter.setPen(QPen(QColor("#ea580c"), 1.5))
            painter.drawRoundedRect(QRectF(vx - 22.0 * scale, v_y - 4.0 * scale, 44.0 * scale, 8.0 * scale), 2.0, 2.0)
            painter.drawRect(QRectF(vx - 3.0 * scale, v_y - 12.0 * scale, 6.0 * scale, 12.0 * scale))

        # 5. ROV Tubular Grab Rail (Manipulator Docking Bar)
        grab_y = cy + fh / 2.0 + 24.0 * scale
        grab_w = pw * 0.82
        grab_thk = max(6.0, p.grab_bar_dia_mm * scale)

        # Grab bar standoff mounting brackets
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawRect(QRectF(cx - grab_w * 0.45, cy + fh / 2.0, 8.0, 24.0 * scale))
        painter.drawRect(QRectF(cx + grab_w * 0.45 - 8.0, cy + fh / 2.0, 8.0, 24.0 * scale))

        # Horizontal tubular bar
        painter.setBrush(QBrush(QColor("#cbd5e1")))
        painter.setPen(QPen(QColor("#ffffff"), 1.8))
        painter.drawRoundedRect(QRectF(cx - grab_w / 2.0, grab_y, grab_w, grab_thk), 3.0, 3.0)

        # Grab bar text
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(QRectF(cx - grab_w / 2.0, grab_y + grab_thk + 2, grab_w, 14),
                         Qt.AlignmentFlag.AlignCenter, f"ROV GRAB BAR DIA {p.grab_bar_dia_mm:.1f} mm")

        # 6. Sacrificial Zinc Anode Block
        anode_w = 40.0 * scale
        anode_h = 24.0 * scale
        painter.setBrush(QBrush(QColor("#94a3b8")))
        painter.setPen(QPen(QColor("#cbd5e1"), 1.2))
        painter.drawRect(QRectF(cx + pw / 2.0 - anode_w - 6.0, cy - ph / 2.0 + 6.0, anode_w, anode_h))

        # Technical Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 25, f"Subsea Hot-Stab Panel: {p.panel_width_mm:.0f} x {p.panel_height_mm:.0f} mm ({p.steel_grade})")
        painter.drawText(15, 42, f"Receptacle: {p.receptacle_type.value} | Rating: {p.design_pressure_mpa:.1f} MPa")
        painter.drawText(15, 59, f"ROV Push Force: {p.rov_push_force_kn:.1f} kN | Manipulator Torque: {p.rov_manipulator_torque_knm:.1f} kNm")

        # HUD Stress Box
        hud_rect = QRectF(15, h - 85, 340, 70)
        painter.setBrush(QBrush(QColor(15, 23, 42, 210)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(hud_rect, 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(22, int(h - 68), f"Receptacle Hoop Stress: {r.receptacle_hoop_stress_mpa:.1f} MPa (Util: {r.receptacle_stress_utilization:.3f})")
        painter.drawText(22, int(h - 52), f"Grab Bar Bending Stress: {r.grab_bar_bending_stress_mpa:.1f} MPa (Util: {r.grab_bar_utilization:.3f})")
        painter.drawText(22, int(h - 36), f"Backing Plate Bending: {r.panel_plate_bending_stress_mpa:.1f} MPa (Util: {r.panel_plate_utilization:.3f})")
        painter.drawText(22, int(h - 20), f"Governing Mode: {r.governing_mode}")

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


class SubseaHotStabManifoldPanelDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Subsea ROV Hot-Stab Panel (Tekla 1031 / Ctrl+Alt+F11)."""

    hotstab_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = SubseaHotStabManifoldPanelParameters()
        self._updating = False

        self.setWindowTitle("Subsea ROV Hot-Stab Hydraulic Interface Manifold Panel (Tekla 1031) - API 17D / ISO 13628-8")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Panel Dimensions & Plate
        tab_panel = QWidget()
        form_panel = QFormLayout(tab_panel)

        self.spin_panel_h = QDoubleSpinBox()
        self.spin_panel_h.setRange(400.0, 1600.0)
        self.spin_panel_h.setSuffix(" mm")
        self.spin_panel_h.valueChanged.connect(self._on_param_changed)
        form_panel.addRow("Panel Overall Height:", self.spin_panel_h)

        self.spin_panel_w = QDoubleSpinBox()
        self.spin_panel_w.setRange(400.0, 1400.0)
        self.spin_panel_w.setSuffix(" mm")
        self.spin_panel_w.valueChanged.connect(self._on_param_changed)
        form_panel.addRow("Panel Overall Width:", self.spin_panel_w)

        self.spin_plate_thk = QDoubleSpinBox()
        self.spin_plate_thk.setRange(6.0, 35.0)
        self.spin_plate_thk.setSuffix(" mm")
        self.spin_plate_thk.valueChanged.connect(self._on_param_changed)
        form_panel.addRow("Backing Plate Thickness:", self.spin_plate_thk)

        self.combo_grade = QComboBox()
        self.combo_grade.addItems(["316L Stainless Steel", "Super Duplex UNS S32750", "Inconel 625"])
        self.combo_grade.currentIndexChanged.connect(self._on_param_changed)
        form_panel.addRow("Plate Material Grade:", self.combo_grade)

        self.tabs.addTab(tab_panel, "Panel Structure & Plate")

        # Tab 2: Hydraulic Receptacle & Circuit
        tab_hyd = QWidget()
        form_hyd = QFormLayout(tab_hyd)

        self.combo_receptacle = QComboBox()
        for r_type in HotStabReceptacleType:
            self.combo_receptacle.addItem(r_type.value, r_type)
        self.combo_receptacle.currentIndexChanged.connect(self._on_param_changed)
        form_hyd.addRow("Hot-Stab Type:", self.combo_receptacle)

        self.spin_bore_dia = QDoubleSpinBox()
        self.spin_bore_dia.setRange(12.7, 76.2)
        self.spin_bore_dia.setSuffix(" mm")
        self.spin_bore_dia.valueChanged.connect(self._on_param_changed)
        form_hyd.addRow("Receptacle Bore Dia:", self.spin_bore_dia)

        self.spin_pressure = QDoubleSpinBox()
        self.spin_pressure.setRange(10.0, 69.0)
        self.spin_pressure.setSuffix(" MPa")
        self.spin_pressure.valueChanged.connect(self._on_param_changed)
        form_hyd.addRow("Circuit Working Pressure:", self.spin_pressure)

        self.spin_valves = QSpinBox()
        self.spin_valves.setRange(1, 6)
        self.spin_valves.valueChanged.connect(self._on_param_changed)
        form_hyd.addRow("Isolation Needle Valves:", self.spin_valves)

        self.tabs.addTab(tab_hyd, "Hot-Stab & Hydraulics")

        # Tab 3: ROV Interface & Grab Rail
        tab_rov = QWidget()
        form_rov = QFormLayout(tab_rov)

        self.spin_grab_dia = QDoubleSpinBox()
        self.spin_grab_dia.setRange(25.4, 60.3)
        self.spin_grab_dia.setSuffix(" mm")
        self.spin_grab_dia.valueChanged.connect(self._on_param_changed)
        form_rov.addRow("Grab Bar Diameter:", self.spin_grab_dia)

        self.spin_grab_standoff = QDoubleSpinBox()
        self.spin_grab_standoff.setRange(80.0, 300.0)
        self.spin_grab_standoff.setSuffix(" mm")
        self.spin_grab_standoff.valueChanged.connect(self._on_param_changed)
        form_rov.addRow("Grab Bar Standoff:", self.spin_grab_standoff)

        self.spin_rov_force = QDoubleSpinBox()
        self.spin_rov_force.setRange(1.0, 20.0)
        self.spin_rov_force.setSuffix(" kN")
        self.spin_rov_force.valueChanged.connect(self._on_param_changed)
        form_rov.addRow("ROV Docking Push Load:", self.spin_rov_force)

        self.spin_rov_torque = QDoubleSpinBox()
        self.spin_rov_torque.setRange(0.5, 10.0)
        self.spin_rov_torque.setSuffix(" kNm")
        self.spin_rov_torque.valueChanged.connect(self._on_param_changed)
        form_rov.addRow("Manipulator Torque:", self.spin_rov_torque)

        self.spin_anode = QDoubleSpinBox()
        self.spin_anode.setRange(2.0, 30.0)
        self.spin_anode.setSuffix(" kg")
        self.spin_anode.valueChanged.connect(self._on_param_changed)
        form_rov.addRow("Zinc Anode Mass:", self.spin_anode)

        self.tabs.addTab(tab_rov, "ROV Interaction & Anode")

        left_panel.addWidget(self.tabs)

        # Status & Results Group
        grp_results = QGroupBox("Engineering Code Compliance (API Spec 17D / ISO 13628-8)")
        res_layout = QVBoxLayout(grp_results)

        self.lbl_status = QLabel("STATUS: CALCULATING...")
        self.lbl_details = QLabel()
        self.lbl_details.setStyleSheet("font-family: Consolas, monospace; font-size: 11px;")
        res_layout.addWidget(self.lbl_status)
        res_layout.addWidget(self.lbl_details)
        left_panel.addWidget(grp_results)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply to Model")
        self.btn_apply.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 6px;")
        self.btn_apply.clicked.connect(self._on_apply_clicked)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)
        left_panel.addLayout(btn_layout)

        main_layout.addLayout(left_panel, 1)

        # Right Panel: 2D Live Preview Canvas
        self.preview = SubseaHotStabManifoldPanelPreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_panel_h.setValue(p.panel_height_mm)
        self.spin_panel_w.setValue(p.panel_width_mm)
        self.spin_plate_thk.setValue(p.panel_plate_thk_mm)
        idx_g = self.combo_grade.findText(p.steel_grade)
        if idx_g >= 0:
            self.combo_grade.setCurrentIndex(idx_g)
        idx_r = self.combo_receptacle.findData(p.receptacle_type)
        if idx_r >= 0:
            self.combo_receptacle.setCurrentIndex(idx_r)
        self.spin_bore_dia.setValue(p.receptacle_bore_dia_mm)
        self.spin_pressure.setValue(p.design_pressure_mpa)
        self.spin_valves.setValue(p.valve_count)
        self.spin_grab_dia.setValue(p.grab_bar_dia_mm)
        self.spin_grab_standoff.setValue(p.grab_bar_standoff_mm)
        self.spin_rov_force.setValue(p.rov_push_force_kn)
        self.spin_rov_torque.setValue(p.rov_manipulator_torque_knm)
        self.spin_anode.setValue(p.anode_mass_kg)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.panel_height_mm = self.spin_panel_h.value()
        p.panel_width_mm = self.spin_panel_w.value()
        p.panel_plate_thk_mm = self.spin_plate_thk.value()
        p.steel_grade = self.combo_grade.currentText()
        p.receptacle_type = self.combo_receptacle.currentData()
        p.receptacle_bore_dia_mm = self.spin_bore_dia.value()
        p.design_pressure_mpa = self.spin_pressure.value()
        p.valve_count = self.spin_valves.value()
        p.grab_bar_dia_mm = self.spin_grab_dia.value()
        p.grab_bar_standoff_mm = self.spin_grab_standoff.value()
        p.rov_push_force_kn = self.spin_rov_force.value()
        p.rov_manipulator_torque_knm = self.spin_rov_torque.value()
        p.anode_mass_kg = self.spin_anode.value()

        self._recalculate()

    def _recalculate(self):
        engine = SubseaHotStabManifoldPanelEngine(self.params)
        report = engine.calculate()

        # Update HUD
        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Receptacle Hoop Stress: {report.receptacle_hoop_stress_mpa:.1f} MPa (Util: {report.receptacle_stress_utilization:.3f})\n"
            f"ROV Grab Bar Bending: {report.grab_bar_bending_stress_mpa:.1f} MPa (Util: {report.grab_bar_utilization:.3f})\n"
            f"Backing Plate Flexure: {report.panel_plate_bending_stress_mpa:.1f} MPa (Util: {report.panel_plate_utilization:.3f})\n"
            f"Governing Failure Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.hotstab_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
