"""
gui/dialogs/offshore_monopile_internal_ladder_rest_dialog.py

Interactive Parameter Configuration Dialog & 2D Live Preview Canvas for
Offshore Monopile Internal Suspended Ladder Track & Rest Flap (Tekla S24 / Ctrl+Alt+F12).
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

from core.offshore_monopile_internal_ladder_rest_engine import (
    OffshoreMonopileInternalLadderRestParameters, OffshoreMonopileInternalLadderRestEngine,
    OffshoreMonopileInternalLadderRestReport, FallArrestSystemType
)


class OffshoreMonopileInternalLadderRestPreviewWidget(QWidget):
    """Real-time 2D CAD elevation canvas rendering the internal suspended ladder track & rest flap."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 420)
        self.params: Optional[OffshoreMonopileInternalLadderRestParameters] = None
        self.report: Optional[OffshoreMonopileInternalLadderRestReport] = None

    def update_data(self, params: OffshoreMonopileInternalLadderRestParameters, report: OffshoreMonopileInternalLadderRestReport):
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

        cx = w * 0.45
        cy = h * 0.50
        scale = min(w / 1400.0, h / (p.ladder_length_mm * 1.15))

        lad_len_px = p.ladder_length_mm * scale
        lad_w_px = p.ladder_width_mm * scale
        lad_top_y = cy - lad_len_px / 2.0
        lad_bot_y = cy + lad_len_px / 2.0

        # 1. Monopile Curved Inner Wall (Vertical Plate representation)
        mono_x = cx + lad_w_px / 2.0 + 80.0 * scale
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.setPen(QPen(QColor("#334155"), 2.0))
        painter.drawRect(QRectF(mono_x, 15, 30.0, h - 30))
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(int(mono_x + 5), 35, "Monopile")
        painter.drawText(int(mono_x + 5), 48, f"ID {p.monopile_inner_dia_mm:.0f}")

        # 2. Standoff Wall Brackets
        num_brackets = max(2, int(p.ladder_length_mm / p.standoff_bracket_spacing_mm) + 1)
        b_spacing_px = lad_len_px / (num_brackets - 1)
        for i in range(num_brackets):
            by = lad_bot_y - i * b_spacing_px
            painter.setBrush(QBrush(QColor("#475569")))
            painter.setPen(QPen(QColor("#64748b"), 1.5))
            painter.drawRect(QRectF(cx - lad_w_px / 2.0 - 10.0, by - 6.0, (mono_x - cx) + lad_w_px / 2.0 + 10.0, 12.0))

        # 3. Left and Right Vertical Ladder Stringer Channels
        col_w = max(6.0, 45.0 * scale)
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.8))
        # Left stringer
        painter.drawRect(QRectF(cx - lad_w_px / 2.0 - col_w, lad_top_y, col_w, lad_len_px))
        # Right stringer
        painter.drawRect(QRectF(cx + lad_w_px / 2.0, lad_top_y, col_w, lad_len_px))

        # 4. Center Fall Arrest T-Rail Rigid Guide (EN 353-1)
        rail_w = max(4.0, 25.0 * scale)
        painter.setBrush(QBrush(QColor("#e2e8f0")))
        painter.setPen(QPen(QColor("#ffffff"), 1.2))
        painter.drawRect(QRectF(cx - rail_w / 2.0, lad_top_y, rail_w, lad_len_px))

        # 5. Ladder Rungs
        num_rungs = int(p.ladder_length_mm / p.rung_spacing_mm)
        rung_pitch_px = lad_len_px / max(1, num_rungs)
        painter.setPen(QPen(QColor("#cbd5e1"), max(1.5, p.rung_dia_mm * scale * 0.4)))
        for i in range(num_rungs + 1):
            ry = lad_bot_y - i * rung_pitch_px
            painter.drawLine(int(cx - lad_w_px / 2.0), int(ry), int(cx + lad_w_px / 2.0), int(ry))

        # 6. Folding Rest Platform Flap (Mid Height Level)
        flap_y = cy
        flap_w_px = p.rest_flap_width_mm * scale
        flap_d_px = p.rest_flap_depth_mm * scale

        # Hinged rest flap folded down
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.setPen(QPen(QColor("#38bdf8"), 1.8))
        painter.drawRoundedRect(QRectF(cx - flap_w_px / 2.0, flap_y, flap_w_px, 14.0), 2.0, 2.0)

        # Hinge pivot pin
        painter.setBrush(QBrush(QColor("#f8fafc")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.0))
        painter.drawEllipse(QPointF(cx - flap_w_px / 2.0 + 4.0, flap_y + 7.0), 3.0, 3.0)
        painter.drawEllipse(QPointF(cx + flap_w_px / 2.0 - 4.0, flap_y + 7.0), 3.0, 3.0)

        # Flap label
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(cx - flap_w_px / 2.0, flap_y, flap_w_px, 14.0),
                         Qt.AlignmentFlag.AlignCenter, f"REST FLAP {p.rest_flap_width_mm:.0f}x{p.rest_flap_depth_mm:.0f}")

        # 7. Safety Hoop Barrier Arc (EN ISO 14122-4)
        cage_r = max(18.0, 220.0 * scale)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#f59e0b"), 2.0))
        painter.drawArc(QRectF(cx - cage_r, flap_y - cage_r * 2.2, cage_r * 2, cage_r * 2), 0, 180 * 16)

        # Technical Annotations
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 25, f"Monopile Ladder Track: Section {p.ladder_length_mm:.0f} mm | Width {p.ladder_width_mm:.0f} mm")
        painter.drawText(15, 42, f"Fall Arrest: {p.fall_arrest_type.value} | Peak Load: {p.fall_arrest_dynamic_load_kn:.1f} kN")
        painter.drawText(15, 59, f"Rung Pitch: {p.rung_spacing_mm:.0f} mm | Climbers: {p.climber_count} x {p.design_climber_mass_kg:.0f} kg")

        # HUD Stress Box
        hud_rect = QRectF(15, h - 85, 340, 70)
        painter.setBrush(QBrush(QColor(15, 23, 42, 210)))
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.drawRoundedRect(hud_rect, 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(22, int(h - 68), f"Rung Center Bending: {r.rung_bending_stress_mpa:.1f} MPa (Util: {r.rung_bending_utilization:.3f})")
        painter.drawText(22, int(h - 52), f"Stringer Flexure: {r.stringer_bending_stress_mpa:.1f} MPa (Util: {r.stringer_stress_utilization:.3f})")
        painter.drawText(22, int(h - 36), f"Fall Arrest Impact: {r.fall_arrest_stress_mpa:.1f} MPa (Util: {r.fall_arrest_utilization:.3f})")
        painter.drawText(22, int(h - 20), f"Wall Bracket Weld: {r.standoff_weld_shear_stress_mpa:.1f} MPa (Util: {r.standoff_weld_utilization:.3f})")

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


class OffshoreMonopileInternalLadderRestDialog(QDialog):
    """Interactive Parameter Configuration Dialog for Offshore Monopile Ladder Rest (Tekla S24 / Ctrl+Alt+F12)."""

    ladder_applied = Signal(object)

    def __init__(self, parent=None, target_obj: Optional[dict] = None):
        super().__init__(parent)
        self.target_obj = target_obj
        self.params = OffshoreMonopileInternalLadderRestParameters()
        self._updating = False

        self.setWindowTitle("Offshore Monopile Internal Suspended Ladder Track & Rest Flap (Tekla S24) - EN ISO 14122-4")
        self.resize(1000, 620)

        self._setup_ui()
        self._sync_inputs_from_params()
        self._recalculate()

    def _setup_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QVBoxLayout()
        self.tabs = QTabWidget()

        # Tab 1: Ladder Geometry & Monopile Wall
        tab_geom = QWidget()
        form_geom = QFormLayout(tab_geom)

        self.spin_mono_dia = QDoubleSpinBox()
        self.spin_mono_dia.setRange(4000.0, 15000.0)
        self.spin_mono_dia.setSuffix(" mm")
        self.spin_mono_dia.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Monopile Inner Diameter:", self.spin_mono_dia)

        self.spin_ladder_len = QDoubleSpinBox()
        self.spin_ladder_len.setRange(3000.0, 12000.0)
        self.spin_ladder_len.setSuffix(" mm")
        self.spin_ladder_len.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Ladder Section Length:", self.spin_ladder_len)

        self.spin_ladder_w = QDoubleSpinBox()
        self.spin_ladder_w.setRange(350.0, 750.0)
        self.spin_ladder_w.setSuffix(" mm")
        self.spin_ladder_w.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Clear Ladder Width:", self.spin_ladder_w)

        self.spin_rung_pitch = QDoubleSpinBox()
        self.spin_rung_pitch.setRange(225.0, 300.0)
        self.spin_rung_pitch.setSuffix(" mm")
        self.spin_rung_pitch.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Rung Spacing Pitch:", self.spin_rung_pitch)

        self.spin_bracket_spacing = QDoubleSpinBox()
        self.spin_bracket_spacing.setRange(1000.0, 2500.0)
        self.spin_bracket_spacing.setSuffix(" mm")
        self.spin_bracket_spacing.valueChanged.connect(self._on_param_changed)
        form_geom.addRow("Wall Bracket Pitch:", self.spin_bracket_spacing)

        self.tabs.addTab(tab_geom, "Ladder Geometry & Wall")

        # Tab 2: Fall Arrest & Rest Flap
        tab_fall = QWidget()
        form_fall = QFormLayout(tab_fall)

        self.combo_fall_type = QComboBox()
        for ft in FallArrestSystemType:
            self.combo_fall_type.addItem(ft.value, ft)
        self.combo_fall_type.currentIndexChanged.connect(self._on_param_changed)
        form_fall.addRow("Fall Arrest System:", self.combo_fall_type)

        self.spin_dynamic_load = QDoubleSpinBox()
        self.spin_dynamic_load.setRange(3.0, 15.0)
        self.spin_dynamic_load.setSuffix(" kN")
        self.spin_dynamic_load.valueChanged.connect(self._on_param_changed)
        form_fall.addRow("Dynamic Peak Arrest Load:", self.spin_dynamic_load)

        self.spin_flap_w = QDoubleSpinBox()
        self.spin_flap_w.setRange(400.0, 900.0)
        self.spin_flap_w.setSuffix(" mm")
        self.spin_flap_w.valueChanged.connect(self._on_param_changed)
        form_fall.addRow("Rest Flap Width:", self.spin_flap_w)

        self.spin_flap_d = QDoubleSpinBox()
        self.spin_flap_d.setRange(350.0, 800.0)
        self.spin_flap_d.setSuffix(" mm")
        self.spin_flap_d.valueChanged.connect(self._on_param_changed)
        form_fall.addRow("Rest Flap Depth:", self.spin_flap_d)

        self.tabs.addTab(tab_fall, "Fall Arrest & Rest Flap")

        # Tab 3: Profiles & Loads
        tab_prof = QWidget()
        form_prof = QFormLayout(tab_prof)

        self.spin_climber_mass = QDoubleSpinBox()
        self.spin_climber_mass.setRange(80.0, 220.0)
        self.spin_climber_mass.setSuffix(" kg")
        self.spin_climber_mass.valueChanged.connect(self._on_param_changed)
        form_prof.addRow("Climber + Tool Mass:", self.spin_climber_mass)

        self.spin_climber_cnt = QSpinBox()
        self.spin_climber_cnt.setRange(1, 4)
        self.spin_climber_cnt.valueChanged.connect(self._on_param_changed)
        form_prof.addRow("Climbers per Section:", self.spin_climber_cnt)

        self.combo_stringer = QComboBox()
        self.combo_stringer.addItems(["U 80x45x6", "U 100x50x6", "Flat Bar 70x10", "Flat Bar 80x12"])
        self.combo_stringer.currentIndexChanged.connect(self._on_param_changed)
        form_prof.addRow("Stringer Profile:", self.combo_stringer)

        self.spin_rung_dia = QDoubleSpinBox()
        self.spin_rung_dia.setRange(20.0, 40.0)
        self.spin_rung_dia.setSuffix(" mm")
        self.spin_rung_dia.valueChanged.connect(self._on_param_changed)
        form_prof.addRow("Rung Solid Diameter:", self.spin_rung_dia)

        self.tabs.addTab(tab_prof, "Profiles & Climber Loads")

        left_panel.addWidget(self.tabs)

        # Status & Results Group
        grp_results = QGroupBox("Engineering Code Compliance (EN ISO 14122-4 / BS EN 353-1)")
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
        self.preview = OffshoreMonopileInternalLadderRestPreviewWidget()
        main_layout.addWidget(self.preview, 1)

    def _sync_inputs_from_params(self):
        self._updating = True
        p = self.params
        self.spin_mono_dia.setValue(p.monopile_inner_dia_mm)
        self.spin_ladder_len.setValue(p.ladder_length_mm)
        self.spin_ladder_w.setValue(p.ladder_width_mm)
        self.spin_rung_pitch.setValue(p.rung_spacing_mm)
        self.spin_bracket_spacing.setValue(p.standoff_bracket_spacing_mm)
        idx_fa = self.combo_fall_type.findData(p.fall_arrest_type)
        if idx_fa >= 0:
            self.combo_fall_type.setCurrentIndex(idx_fa)
        self.spin_dynamic_load.setValue(p.fall_arrest_dynamic_load_kn)
        self.spin_flap_w.setValue(p.rest_flap_width_mm)
        self.spin_flap_d.setValue(p.rest_flap_depth_mm)
        self.spin_climber_mass.setValue(p.design_climber_mass_kg)
        self.spin_climber_cnt.setValue(p.climber_count)
        idx_str = self.combo_stringer.findText(p.stringer_profile)
        if idx_str >= 0:
            self.combo_stringer.setCurrentIndex(idx_str)
        self.spin_rung_dia.setValue(p.rung_dia_mm)
        self._updating = False

    def _on_param_changed(self):
        if self._updating:
            return
        p = self.params
        p.monopile_inner_dia_mm = self.spin_mono_dia.value()
        p.ladder_length_mm = self.spin_ladder_len.value()
        p.ladder_width_mm = self.spin_ladder_w.value()
        p.rung_spacing_mm = self.spin_rung_pitch.value()
        p.standoff_bracket_spacing_mm = self.spin_bracket_spacing.value()
        p.fall_arrest_type = self.combo_fall_type.currentData()
        p.fall_arrest_dynamic_load_kn = self.spin_dynamic_load.value()
        p.rest_flap_width_mm = self.spin_flap_w.value()
        p.rest_flap_depth_mm = self.spin_flap_d.value()
        p.design_climber_mass_kg = self.spin_climber_mass.value()
        p.climber_count = self.spin_climber_cnt.value()
        p.stringer_profile = self.combo_stringer.currentText()
        p.rung_dia_mm = self.spin_rung_dia.value()

        self._recalculate()

    def _recalculate(self):
        engine = OffshoreMonopileInternalLadderRestEngine(self.params)
        report = engine.calculate()

        # Update HUD
        status_color = "#34d399" if report.status == "PASS" else "#f87171"
        self.lbl_status.setText(f"STATUS: {report.status} (Governing Util: {report.overall_utilization:.3f})")
        self.lbl_status.setStyleSheet(f"font-weight: bold; font-size: 13px; color: {status_color};")

        self.lbl_details.setText(
            f"Rung Center Bending: {report.rung_bending_stress_mpa:.1f} MPa (Util: {report.rung_bending_utilization:.3f})\n"
            f"Stringer Channel Flexure: {report.stringer_bending_stress_mpa:.1f} MPa (Util: {report.stringer_stress_utilization:.3f})\n"
            f"Fall Arrest Impact: {report.fall_arrest_stress_mpa:.1f} MPa (Util: {report.fall_arrest_utilization:.3f})\n"
            f"Wall Bracket Weld Shear: {report.standoff_weld_shear_stress_mpa:.1f} MPa (Util: {report.standoff_weld_utilization:.3f})\n"
            f"Folding Rest Flap Bearing: {report.rest_flap_bearing_stress_mpa:.1f} MPa (Util: {report.rest_flap_utilization:.3f})\n"
            f"Governing Mode: {report.governing_mode}"
        )

        self.preview.update_data(self.params, report)

    def _on_apply_clicked(self):
        self.ladder_applied.emit({"params": self.params, "target_obj": self.target_obj})
        self.accept()
