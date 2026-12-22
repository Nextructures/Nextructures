"""
gui/dialogs/subsea_pipeline_crossing_bridge_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Subsea Pipeline Free Span Crossing Bridge Support Skid (Tekla 1034 / Ctrl+Alt+F5).
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPaintEvent
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QTabWidget, QLabel, QDoubleSpinBox, QSpinBox, QComboBox,
    QPushButton, QGroupBox, QFormLayout
)

from core.subsea_pipeline_crossing_bridge_engine import (
    SubseaPipelineCrossingBridgeParameters, SubseaPipelineCrossingBridgeEngine,
    SubseaPipelineCrossingBridgeReport, WedgeJackMechanism
)


class SubseaPipelineCrossingBridgePreviewWidget(QWidget):
    """Real-time 2D CAD elevation canvas rendering the crossing bridge skid."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 400)
        self.params: Optional[SubseaPipelineCrossingBridgeParameters] = None
        self.report: Optional[SubseaPipelineCrossingBridgeReport] = None

    def update_data(self, params: SubseaPipelineCrossingBridgeParameters, report: SubseaPipelineCrossingBridgeReport):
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
        cy = h * 0.65
        scale = min(w / (p.base_length_mm * 1.3), h / (p.crossing_span_clearance_mm * 3.5))

        # 1. Seabed Mudline
        painter.setPen(QPen(QColor("#b45309"), 2.0, Qt.PenStyle.DashLine))
        painter.drawLine(20, int(cy), w - 20, int(cy))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#d97706"))
        painter.drawText(25, int(cy - 6), "Seabed Soft Clay Mudline")

        # 2. Perimeter Blade Skirts (Penetrated)
        sk_w = p.base_length_mm * scale
        sk_d = p.skirt_depth_mm * scale
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        # Left skirt blade
        painter.drawRect(QRectF(cx - sk_w / 2.0, cy, 6.0, sk_d))
        # Right skirt blade
        painter.drawRect(QRectF(cx + sk_w / 2.0 - 6.0, cy, 6.0, sk_d))

        # 3. Foundation Mudmat Baseplate
        bp_h = max(6.0, p.base_plate_thk_mm * scale * 2.0)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#64748b"), 1.8))
        painter.drawRoundedRect(QRectF(cx - sk_w / 2.0, cy - bp_h, sk_w, bp_h), 2.0, 2.0)

        # 4. Vertical Stanchion Box Columns
        col_w = max(18.0, 400.0 * scale)
        col_h = (p.crossing_span_clearance_mm - 150.0) * scale
        painter.setBrush(QBrush(QColor("#475569")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.5))
        # Left column
        col_lx = cx - sk_w * 0.28
        painter.drawRect(QRectF(col_lx - col_w / 2.0, cy - bp_h - col_h, col_w, col_h))
        # Right column
        col_rx = cx + sk_w * 0.28
        painter.drawRect(QRectF(col_rx - col_w / 2.0, cy - bp_h - col_h, col_w, col_h))

        # 5. Transverse Bridge Beam Girder (HE 360 B)
        bm_w = sk_w * 0.75
        bm_h = max(12.0, 360.0 * scale)
        bm_y = cy - bp_h - col_h - bm_h
        painter.setBrush(QBrush(QColor("#0369a1")))
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        painter.drawRect(QRectF(cx - bm_w / 2.0, bm_y, bm_w, bm_h))

        # 6. Twin ROV Elevation Wedge Jacks
        jack_w = 40.0 * scale
        jack_h = 24.0 * scale
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.setPen(QPen(QColor("#fbbf24"), 1.5))
        painter.drawRect(QRectF(cx - 50.0 * scale - jack_w / 2.0, bm_y - jack_h, jack_w, jack_h))
        painter.drawRect(QRectF(cx + 50.0 * scale - jack_w / 2.0, bm_y - jack_h, jack_w, jack_h))

        # 7. Polyurethane Cradle
        cradle_w = p.pipeline_od_mm * scale * 1.5
        cradle_h = 20.0 * scale
        crad_y = bm_y - jack_h - cradle_h
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.5))
        painter.drawRoundedRect(QRectF(cx - cradle_w / 2.0, crad_y, cradle_w, cradle_h), 4.0, 4.0)

        # 8. Supported Carrier Pipeline (Circle Section)
        pipe_r = (p.pipeline_od_mm * scale) / 2.0
        pipe_cy = crad_y - pipe_r + 4.0
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#e2e8f0"), 2.5))
        painter.drawEllipse(QPointF(cx, pipe_cy), pipe_r, pipe_r)

        # Pipe inner bore
        inner_r = max(6.0, pipe_r - (p.pipeline_wall_thk_mm * scale))
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawEllipse(QPointF(cx, pipe_cy), inner_r, inner_r)

        # Title & Engineering HUD overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(20, 28, "Subsea Pipeline Crossing Bridge Support Skid (Tekla 1034)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(20, 48, f"Pipe: \u00d8{p.pipeline_od_mm:.1f} mm | Clearance: {p.crossing_span_clearance_mm:.0f} mm | Base: {p.base_length_mm:.0f}x{p.base_width_mm:.0f} mm")
        painter.drawText(20, 64, f"Seabed Pressure: {r.seabed_bearing_pressure_kpa:.1f} kPa (Util: {r.bearing_utilization:.3f}) | Beam Stress: {r.bridge_beam_bending_stress_mpa:.1f} MPa (Util: {r.beam_bending_utilization:.3f})")
        painter.drawText(20, 80, f"Jack Contact: {r.jack_contact_stress_mpa:.1f} MPa (Util: {r.jack_utilization:.3f}) | Cradle: {r.cradle_contact_pressure_mpa:.2f} MPa (Util: {r.cradle_contact_utilization:.3f})")
        painter.drawText(20, 96, f"Mechanism: {p.wedge_jack_type.value} | Governed By: {r.governing_mode}")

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


class SubseaPipelineCrossingBridgeDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Subsea Pipeline Crossing Bridge 1034."""

    bridge_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = SubseaPipelineCrossingBridgeParameters()
        self._updating = False

        self.setWindowTitle("Subsea Pipeline Crossing Bridge Support Skid (Tekla 1034) - DNV-ST-F101 / ISO 13628-1")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Pipeline & Clearance
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_pipe_od = QDoubleSpinBox()
        self.spin_pipe_od.setRange(150.0, 1000.0)
        self.spin_pipe_od.setSuffix(" mm")
        self.spin_pipe_od.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Pipeline Outer Dia:", self.spin_pipe_od)

        self.spin_pipe_thk = QDoubleSpinBox()
        self.spin_pipe_thk.setRange(10.0, 60.0)
        self.spin_pipe_thk.setSuffix(" mm")
        self.spin_pipe_thk.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Pipe Wall Thickness:", self.spin_pipe_thk)

        self.spin_clearance = QDoubleSpinBox()
        self.spin_clearance.setRange(300.0, 2500.0)
        self.spin_clearance.setSuffix(" mm")
        self.spin_clearance.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Span Elevation Clearance:", self.spin_clearance)

        self.spin_stroke = QDoubleSpinBox()
        self.spin_stroke.setRange(50.0, 600.0)
        self.spin_stroke.setSuffix(" mm")
        self.spin_stroke.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Jack Trim Stroke:", self.spin_stroke)

        self.combo_jack = QComboBox()
        for m in WedgeJackMechanism:
            self.combo_jack.addItem(m.value, m)
        self.combo_jack.currentIndexChanged.connect(self._on_param_changed)
        form_geom.addRow("Jack Mechanism:", self.combo_jack)

        self.tabs.addTab(tab_geom, "Pipeline & Jack Elevation")

        # Tab 2: Mudmat Foundation & Geotechnics
        tab_mat = QWidget()
        form_mat = QFormLayout(tab_mat)

        self.spin_base_l = QDoubleSpinBox()
        self.spin_base_l.setRange(2000.0, 8000.0)
        self.spin_base_l.setSuffix(" mm")
        self.spin_base_l.valueChanged.connect(self._on_param_changed)
        form_mat.addRow("Mudmat Length:", self.spin_base_l)

        self.spin_base_w = QDoubleSpinBox()
        self.spin_base_w.setRange(1500.0, 6000.0)
        self.spin_base_w.setSuffix(" mm")
        self.spin_base_w.valueChanged.connect(self._on_param_changed)
        form_mat.addRow("Mudmat Width:", self.spin_base_w)

        self.spin_plate_thk = QDoubleSpinBox()
        self.spin_plate_thk.setRange(15.0, 60.0)
        self.spin_plate_thk.setSuffix(" mm")
        self.spin_plate_thk.valueChanged.connect(self._on_param_changed)
        form_mat.addRow("Baseplate Thickness:", self.spin_plate_thk)

        self.spin_skirt_d = QDoubleSpinBox()
        self.spin_skirt_d.setRange(300.0, 1500.0)
        self.spin_skirt_d.setSuffix(" mm")
        self.spin_skirt_d.valueChanged.connect(self._on_param_changed)
        form_mat.addRow("Skirt Depth:", self.spin_skirt_d)

        self.spin_su = QDoubleSpinBox()
        self.spin_su.setRange(10.0, 100.0)
        self.spin_su.setSuffix(" kPa")
        self.spin_su.valueChanged.connect(self._on_param_changed)
        form_mat.addRow("Seabed Clay su:", self.spin_su)

        self.spin_vert_load = QDoubleSpinBox()
        self.spin_vert_load.setRange(50.0, 800.0)
        self.spin_vert_load.setSuffix(" kN")
        self.spin_vert_load.valueChanged.connect(self._on_param_changed)
        form_mat.addRow("Pipeline Vertical Load:", self.spin_vert_load)

        self.tabs.addTab(tab_mat, "Mudmat & Seabed Soils")

        left_panel.addWidget(self.tabs)

        # Summary HUD Group
        grp_results = QGroupBox("DNV-ST-F101 / ISO 13628-1 Verification")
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
        self.preview = SubseaPipelineCrossingBridgePreviewWidget(self)
        main_layout.addWidget(self.preview, 2)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_pipe_od.setValue(p.pipeline_od_mm)
        self.spin_pipe_thk.setValue(p.pipeline_wall_thk_mm)
        self.spin_clearance.setValue(p.crossing_span_clearance_mm)
        self.spin_stroke.setValue(p.jack_stroke_adjustment_mm)
        idx = self.combo_jack.findData(p.wedge_jack_type)
        if idx >= 0:
            self.combo_jack.setCurrentIndex(idx)
        self.spin_base_l.setValue(p.base_length_mm)
        self.spin_base_w.setValue(p.base_width_mm)
        self.spin_plate_thk.setValue(p.base_plate_thk_mm)
        self.spin_skirt_d.setValue(p.skirt_depth_mm)
        self.spin_su.setValue(p.soil_undrained_shear_su_kpa)
        self.spin_vert_load.setValue(p.pipeline_vertical_load_kn)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.pipeline_od_mm = self.spin_pipe_od.value()
        p.pipeline_wall_thk_mm = self.spin_pipe_thk.value()
        p.crossing_span_clearance_mm = self.spin_clearance.value()
        p.jack_stroke_adjustment_mm = self.spin_stroke.value()
        p.wedge_jack_type = self.combo_jack.currentData()
        p.base_length_mm = self.spin_base_l.value()
        p.base_width_mm = self.spin_base_w.value()
        p.base_plate_thk_mm = self.spin_plate_thk.value()
        p.skirt_depth_mm = self.spin_skirt_d.value()
        p.soil_undrained_shear_su_kpa = self.spin_su.value()
        p.pipeline_vertical_load_kn = self.spin_vert_load.value()

        self._recalculate()

    def _recalculate(self):
        engine = SubseaPipelineCrossingBridgeEngine(self.params)
        report = engine.calculate()

        # Update HUD
        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Seabed Bearing Pressure: {report.seabed_bearing_pressure_kpa:.1f} kPa (Util: {report.bearing_utilization:.3f})\n"
            f"Bridge Beam Bending Stress: {report.bridge_beam_bending_stress_mpa:.1f} MPa (Util: {report.beam_bending_utilization:.3f})\n"
            f"ROV Wedge Jack Stress: {report.jack_contact_stress_mpa:.1f} MPa (Util: {report.jack_utilization:.3f})\n"
            f"Polyurethane Cradle Pressure: {report.cradle_contact_pressure_mpa:.2f} MPa (Util: {report.cradle_contact_utilization:.3f})\n"
            f"Governing Failure Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.bridge_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
