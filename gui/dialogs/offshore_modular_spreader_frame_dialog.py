"""
gui/dialogs/offshore_modular_spreader_frame_dialog.py

Tekla Structures 2022 Parity Interactive Dialog for Offshore Heavy Lift Modular
Spreader Frame & Articulated Corner Rigging Shackle Box (Tekla Component 1057).
Keyboard Shortcut: Ctrl+Alt+Shift+6
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QGroupBox, QFormLayout, QLabel, QDoubleSpinBox, QSpinBox,
    QComboBox, QPushButton
)

from core.offshore_modular_spreader_frame_engine import (
    OffshoreModularSpreaderFrameParameters, OffshoreModularSpreaderFrameReport,
    OffshoreModularSpreaderFrameEngine, SpreaderFrameConfiguration
)


class OffshoreModularSpreaderFramePreviewWidget(QWidget):
    """2D Live CAD preview canvas for Offshore Modular Spreader Frame (Component 1057)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = OffshoreModularSpreaderFrameParameters()
        self.engine = OffshoreModularSpreaderFrameEngine(self.params)
        self.report = self.engine.calculate()
        self.setMinimumHeight(240)

    def set_data(self, params: OffshoreModularSpreaderFrameParameters, report: OffshoreModularSpreaderFrameReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Marine Rigging CAD Background
        painter.fillRect(0, 0, w, h, QColor("#081120"))
        cx = w * 0.50
        cy = h * 0.54

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        scale = min(w / 18000.0, h / 12000.0)

        fl = self.params.frame_length_mm * scale
        fw = self.params.frame_width_mm * scale

        # 1. Top Sling Bridle Rigging Lines (towards central crane hook)
        hook_y = cy - fw * 0.5 - (fl * 0.5 * math.tan(math.radians(self.params.top_sling_angle_deg)) * scale * 0.4)
        painter.setPen(QPen(QColor("#f59e0b"), 2, Qt.PenStyle.DashLine))
        # 4 sling bridle lines from corners to central hook
        painter.drawLine(QPointF(cx - fl * 0.5, cy - fw * 0.5), QPointF(cx, hook_y))
        painter.drawLine(QPointF(cx + fl * 0.5, cy - fw * 0.5), QPointF(cx, hook_y))
        painter.drawLine(QPointF(cx - fl * 0.5, cy + fw * 0.5), QPointF(cx, hook_y))
        painter.drawLine(QPointF(cx + fl * 0.5, cy + fw * 0.5), QPointF(cx, hook_y))

        # Crane Hook Node
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        painter.setBrush(QBrush(QColor("#fbbf24")))
        painter.drawEllipse(QPointF(cx, hook_y), 6.0, 6.0)

        # 2. Longitudinal Primary Heavy Tubular Beams (Port & Starboard)
        beam_t_l = self.params.longitudinal_beam_od_mm * scale
        painter.setPen(QPen(QColor("#0284c7"), 2))
        painter.setBrush(QBrush(QColor(2, 132, 199, 140)))
        # Port beam
        painter.drawRoundedRect(QRectF(cx - fl * 0.5, cy - fw * 0.5 - beam_t_l * 0.5, fl, beam_t_l), 3.0, 3.0)
        # Starboard beam
        painter.drawRoundedRect(QRectF(cx - fl * 0.5, cy + fw * 0.5 - beam_t_l * 0.5, fl, beam_t_l), 3.0, 3.0)

        # 3. Transverse Cross-Beams (Fwd & Aft)
        beam_t_w = self.params.transverse_beam_od_mm * scale
        painter.setPen(QPen(QColor("#0369a1"), 2))
        painter.setBrush(QBrush(QColor(3, 105, 161, 140)))
        # Forward beam
        painter.drawRoundedRect(QRectF(cx + fl * 0.5 - beam_t_w * 0.5, cy - fw * 0.5, beam_t_w, fw), 3.0, 3.0)
        # Aft beam
        painter.drawRoundedRect(QRectF(cx - fl * 0.5 - beam_t_w * 0.5, cy - fw * 0.5, beam_t_w, fw), 3.0, 3.0)

        # 4. Corner Articulating Shackle Clevis Boxes & Pad-Eyes
        box_sz = 35.0
        painter.setPen(QPen(QColor("#d97706"), 2))
        painter.setBrush(QBrush(QColor(217, 119, 6, 220)))
        corners = [
            (cx - fl * 0.5, cy - fw * 0.5),
            (cx + fl * 0.5, cy - fw * 0.5),
            (cx - fl * 0.5, cy + fw * 0.5),
            (cx + fl * 0.5, cy + fw * 0.5),
        ]
        for cor_x, cor_y in corners:
            painter.drawRoundedRect(QRectF(cor_x - box_sz * 0.5, cor_y - box_sz * 0.5, box_sz, box_sz), 4.0, 4.0)
            # Shackle Pin
            painter.setBrush(QBrush(QColor("#ffffff")))
            painter.drawEllipse(QPointF(cor_x, cor_y), 5.0, 5.0)

        # 5. Inspection Walkway & Grating Centerline
        ww = fl * 0.8
        wh = 12.0
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor(100, 116, 139, 60)))
        painter.drawRect(QRectF(cx - ww * 0.5, cy - wh * 0.5, ww, wh))

        # Engineering Dimensions & Status Overlay
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(12, 20, f"Spreader Frame 1057 -- {self.params.frame_length_mm/1000:.1f}mx{self.params.frame_width_mm/1000:.1f}m (WLL={self.params.wll_tonnes:.0f}t)")

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(12, 38, f"Beam Stress: {self.report.longitudinal_beam_stress_mpa:.1f} MPa | Padeye Bearing: {self.report.padeye_bearing_stress_mpa:.1f} MPa")
        painter.drawText(12, 54, f"Padeye Tearout: {self.report.padeye_tearout_stress_mpa:.1f} MPa | Splice Bolt: {self.report.corner_splice_bolt_stress_mpa:.1f} MPa")

        # Status badge
        badge_color = QColor("#10b981") if self.report.status == "PASS" else QColor("#ef4444")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(badge_color))
        painter.drawRoundedRect(QRectF(w - 110, 10, 95, 26), 4.0, 4.0)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 110, 10, 95, 26), Qt.AlignmentFlag.AlignCenter, f"{self.report.status} ({self.report.overall_utilization*100:.0f}%)")


class OffshoreModularSpreaderFrameDialog(QDialog):
    """Tekla Structures interactive dialog for Offshore Modular Spreader Frame (Component 1057)."""

    applied = Signal(object)
    create_elements_requested = Signal(object)
    spreader_applied = Signal(object)
    frame_applied = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None, params: Optional[OffshoreModularSpreaderFrameParameters] = None):
        super().__init__(parent)
        self.setWindowTitle("Offshore Heavy Lift Modular Spreader Frame (1057)")
        self.resize(760, 680)
        self.params = params or OffshoreModularSpreaderFrameParameters()
        self.engine = OffshoreModularSpreaderFrameEngine(self.params)
        self.report = self.engine.calculate()

        self._updating = True
        self._init_ui()
        self._sync_inputs_from_params()
        self._updating = False
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        self.preview_widget = OffshoreModularSpreaderFramePreviewWidget(self)
        main_layout.addWidget(self.preview_widget)

        self.tabs = QTabWidget(self)

        # Tab 1: Frame Geometry & WLL
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.cb_config = QComboBox()
        for cfg in SpreaderFrameConfiguration:
            self.cb_config.addItem(cfg.value.replace("_", " ").title(), cfg)
        self.cb_config.currentIndexChanged.connect(self._on_input_changed)
        form_geom.addRow("Frame Configuration:", self.cb_config)

        self.sb_wll = QDoubleSpinBox()
        self.sb_wll.setRange(100.0, 10000.0)
        self.sb_wll.setSuffix(" t")
        self.sb_wll.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Working Load Limit (WLL):", self.sb_wll)

        self.sb_length = QDoubleSpinBox()
        self.sb_length.setRange(4000.0, 40000.0)
        self.sb_length.setSuffix(" mm")
        self.sb_length.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Longitudinal Span:", self.sb_length)

        self.sb_width = QDoubleSpinBox()
        self.sb_width.setRange(2000.0, 30000.0)
        self.sb_width.setSuffix(" mm")
        self.sb_width.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Transverse Span:", self.sb_width)

        self.sb_long_od = QDoubleSpinBox()
        self.sb_long_od.setRange(400.0, 2500.0)
        self.sb_long_od.setSuffix(" mm")
        self.sb_long_od.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Longitudinal Beam OD:", self.sb_long_od)

        self.sb_long_wt = QDoubleSpinBox()
        self.sb_long_wt.setRange(10.0, 100.0)
        self.sb_long_wt.setSuffix(" mm")
        self.sb_long_wt.valueChanged.connect(self._on_input_changed)
        form_geom.addRow("Longitudinal Beam WT:", self.sb_long_wt)

        self.tabs.addTab(tab_geom, "Frame Geometry")

        # Tab 2: Rigging & Corner Padeyes
        tab_rig = QWidget()
        form_rig = QFormLayout(tab_rig)

        self.sb_top_sling_angle = QDoubleSpinBox()
        self.sb_top_sling_angle.setRange(30.0, 85.0)
        self.sb_top_sling_angle.setSuffix(" \u00b0")
        self.sb_top_sling_angle.valueChanged.connect(self._on_input_changed)
        form_rig.addRow("Top Bridle Sling Angle:", self.sb_top_sling_angle)

        self.sb_padeye_main_thk = QDoubleSpinBox()
        self.sb_padeye_main_thk.setRange(30.0, 250.0)
        self.sb_padeye_main_thk.setSuffix(" mm")
        self.sb_padeye_main_thk.valueChanged.connect(self._on_input_changed)
        form_rig.addRow("Padeye Main Plate Thickness:", self.sb_padeye_main_thk)

        self.sb_padeye_cheek_thk = QDoubleSpinBox()
        self.sb_padeye_cheek_thk.setRange(10.0, 100.0)
        self.sb_padeye_cheek_thk.setSuffix(" mm")
        self.sb_padeye_cheek_thk.valueChanged.connect(self._on_input_changed)
        form_rig.addRow("Cheek Doubler Plate Thk:", self.sb_padeye_cheek_thk)

        self.sb_pin_dia = QDoubleSpinBox()
        self.sb_pin_dia.setRange(80.0, 350.0)
        self.sb_pin_dia.setSuffix(" mm")
        self.sb_pin_dia.valueChanged.connect(self._on_input_changed)
        form_rig.addRow("Shackle Pin Diameter:", self.sb_pin_dia)

        self.sb_pin_hole = QDoubleSpinBox()
        self.sb_pin_hole.setRange(85.0, 360.0)
        self.sb_pin_hole.setSuffix(" mm")
        self.sb_pin_hole.valueChanged.connect(self._on_input_changed)
        form_rig.addRow("Padeye Pin Hole Diameter:", self.sb_pin_hole)

        self.tabs.addTab(tab_rig, "Rigging & Padeyes")

        # Tab 3: Design Factors & Splices
        tab_fac = QWidget()
        form_fac = QFormLayout(tab_fac)

        self.sb_gamma_c = QDoubleSpinBox()
        self.sb_gamma_c.setRange(1.0, 2.0)
        self.sb_gamma_c.setSingleStep(0.05)
        self.sb_gamma_c.valueChanged.connect(self._on_input_changed)
        form_fac.addRow("Consequence Factor (\u03b3c):", self.sb_gamma_c)

        self.sb_daf = QDoubleSpinBox()
        self.sb_daf.setRange(1.0, 2.0)
        self.sb_daf.setSingleStep(0.05)
        self.sb_daf.valueChanged.connect(self._on_input_changed)
        form_fac.addRow("Dynamic Amplification (DAF):", self.sb_daf)

        self.sb_splice_bolts = QSpinBox()
        self.sb_splice_bolts.setRange(8, 48)
        self.sb_splice_bolts.valueChanged.connect(self._on_input_changed)
        form_fac.addRow("Corner Splice Bolt Count:", self.sb_splice_bolts)

        self.sb_splice_bolt_dia = QDoubleSpinBox()
        self.sb_splice_bolt_dia.setRange(20.0, 64.0)
        self.sb_splice_bolt_dia.setSuffix(" mm")
        self.sb_splice_bolt_dia.valueChanged.connect(self._on_input_changed)
        form_fac.addRow("Corner Splice Bolt Diameter:", self.sb_splice_bolt_dia)

        self.tabs.addTab(tab_fac, "Design Factors & Splices")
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

        self.btn_apply = QPushButton("Apply (Ctrl+Alt+Shift+6)")
        self.btn_apply.setDefault(True)
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        btn_layout.addWidget(self.btn_apply)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

    def _sync_inputs_from_params(self):
        p = self.params
        idx = self.cb_config.findData(p.config)
        if idx >= 0:
            self.cb_config.setCurrentIndex(idx)
        self.sb_wll.setValue(p.wll_tonnes)
        self.sb_length.setValue(p.frame_length_mm)
        self.sb_width.setValue(p.frame_width_mm)
        self.sb_long_od.setValue(p.longitudinal_beam_od_mm)
        self.sb_long_wt.setValue(p.longitudinal_beam_wt_mm)

        self.sb_top_sling_angle.setValue(p.top_sling_angle_deg)
        self.sb_padeye_main_thk.setValue(p.corner_padeye_main_thk_mm)
        self.sb_padeye_cheek_thk.setValue(p.corner_padeye_cheek_thk_mm)
        self.sb_pin_dia.setValue(p.shackle_pin_dia_mm)
        self.sb_pin_hole.setValue(p.shackle_pin_hole_dia_mm)

        self.sb_gamma_c.setValue(p.consequence_factor)
        self.sb_daf.setValue(p.dynamic_amplification_factor)
        self.sb_splice_bolts.setValue(p.corner_splice_bolt_count)
        self.sb_splice_bolt_dia.setValue(p.corner_splice_bolt_dia_mm)

    def _on_input_changed(self):
        if getattr(self, "_updating", False):
            return
        p = self.params
        p.config = self.cb_config.currentData()
        p.wll_tonnes = self.sb_wll.value()
        p.frame_length_mm = self.sb_length.value()
        p.frame_width_mm = self.sb_width.value()
        p.longitudinal_beam_od_mm = self.sb_long_od.value()
        p.longitudinal_beam_wt_mm = self.sb_long_wt.value()

        p.top_sling_angle_deg = self.sb_top_sling_angle.value()
        p.corner_padeye_main_thk_mm = self.sb_padeye_main_thk.value()
        p.corner_padeye_cheek_thk_mm = self.sb_padeye_cheek_thk.value()
        p.shackle_pin_dia_mm = self.sb_pin_dia.value()
        p.shackle_pin_hole_dia_mm = self.sb_pin_hole.value()

        p.consequence_factor = self.sb_gamma_c.value()
        p.dynamic_amplification_factor = self.sb_daf.value()
        p.corner_splice_bolt_count = self.sb_splice_bolts.value()
        p.corner_splice_bolt_dia_mm = self.sb_splice_bolt_dia.value()

        self._recalculate()

    def _recalculate(self):
        self.engine = OffshoreModularSpreaderFrameEngine(self.params)
        self.report = self.engine.calculate()
        self.preview_widget.set_data(self.params, self.report)

        r = self.report
        status_txt = (
            f"Status: {r.status} (Max Utilization: {r.overall_utilization*100:.1f}% -- Governing: {r.governing_mode})\n"
            f"Factored Lift Load: {r.design_factored_load_kn:.0f} kN | Corner Vertical Load: {r.corner_vertical_load_kn:.0f} kN\n"
            f"Longitudinal Beam Stress: {r.longitudinal_beam_stress_mpa:.1f} MPa (Limit: {r.allowable_beam_stress_mpa:.1f} MPa) | "
            f"Padeye Pin Bearing: {r.padeye_bearing_stress_mpa:.1f} MPa\n"
            f"Padeye Pin Tearout: {r.padeye_tearout_stress_mpa:.1f} MPa | "
            f"Corner Splice Bolt Shear: {r.corner_splice_bolt_stress_mpa:.1f} MPa"
        )
        self.lbl_status.setText(status_txt)
        bg = "#064e3b" if r.status == "PASS" else "#7f1d1d"
        fg = "#6ee7b7" if r.status == "PASS" else "#fca5a5"
        self.lbl_status.setStyleSheet(f"background-color: {bg}; color: {fg}; font-weight: bold; padding: 6px; border-radius: 4px;")

    def _on_apply_clicked(self):
        self._recalculate()
        self.applied.emit(self.report)
        self.spreader_applied.emit(self.report)
        self.frame_applied.emit(self.report)

    def _on_create_clicked(self):
        self._recalculate()
        self.create_elements_requested.emit(self.report)

    _apply = _on_apply_clicked
    _create_3d = _on_create_clicked
