"""
gui/dialogs/ladder_dialog.py

Tekla Structures Caged Industrial Access Ladder Properties Dialog (Component S35).
Features:
- Parametric vertical ladder geometry with non-slip rungs and stringer profiles.
- Safety cage hoops and vertical straps configuration per BS EN ISO 14122-4 & OSHA 1910.23.
- Flared top exit with self-closing safety gate and standoff wall brackets.
- Interactive 2D elevation preview canvas and live code compliance checklist.
"""

from __future__ import annotations
import os
import math
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QSpinBox, QPushButton, QGroupBox,
    QCheckBox, QTabWidget, QWidget, QTextEdit
)
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont
from PySide6.QtCore import Qt, Signal, QPointF, QRectF

from core.caged_ladder import (
    LadderStringerType,
    RungType,
    ExitType,
    CageSpec,
    LadderSpec,
    CagedLadderEngine,
    LadderResult
)


class LadderPreviewWidget(QWidget):
    """2D elevation preview canvas displaying vertical ladder, rungs, cage hoops, and exit."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.result: Optional[LadderResult] = None

    def set_result(self, result: LadderResult) -> None:
        self.result = result
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#0f172a"))

        if not self.result:
            painter.setPen(QColor("#64748b"))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No ladder data available")
            return

        res = self.result
        margin = 35.0
        w = float(self.width()) - 2.0 * margin
        h = float(self.height()) - 2.0 * margin

        tot_h = res.total_height + 1100.0  # include top flared exit
        scale = (h - 20.0) / max(500.0, tot_h)

        cx = float(self.width()) / 2.0
        by = float(self.height()) - margin

        # Base and top reference lines
        painter.setPen(QPen(QColor("#334155"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(cx - 100), int(by), int(cx + 100), int(by))
        top_y = by - res.total_height * scale
        painter.drawLine(int(cx - 100), int(top_y), int(cx + 100), int(top_y))

        # 1. Draw Vertical Stringers
        half_w = (450.0 / 2.0) * scale * 2.0  # visually enhance width for clarity
        painter.setPen(QPen(QColor("#0284c7"), 3))
        # Left stringer
        painter.drawLine(QPointF(cx - half_w, by), QPointF(cx - half_w, top_y))
        # Right stringer
        painter.drawLine(QPointF(cx + half_w, by), QPointF(cx + half_w, top_y))

        # 2. Draw Flared Top Exit
        flared_top_y = top_y - 1100.0 * scale
        flared_w = half_w * 1.5
        painter.setPen(QPen(QColor("#0284c7"), 2.5))
        painter.drawLine(QPointF(cx - half_w, top_y), QPointF(cx - flared_w, flared_top_y))
        painter.drawLine(QPointF(cx + half_w, top_y), QPointF(cx + flared_w, flared_top_y))

        # 3. Draw Rungs
        painter.setPen(QPen(QColor("#e2e8f0"), 1.5))
        for rung in res.rungs:
            rz = rung["elevation"]
            ry = by - rz * scale
            painter.drawLine(QPointF(cx - half_w, ry), QPointF(cx + half_w, ry))

        # 4. Draw Safety Cage (Hoops and Straps)
        if res.has_cage:
            hoop_w = half_w * 2.0
            painter.setPen(QPen(QColor("#f59e0b"), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)

            for hoop in res.hoops:
                hz = hoop["elevation"]
                hy = by - hz * scale
                painter.drawArc(
                    int(cx - hoop_w), int(hy - 8), int(hoop_w * 2), 16,
                    0 * 16, 360 * 16
                )

            # Straps outline
            if res.hoops:
                first_hy = by - res.hoops[0]["elevation"] * scale
                last_hy = by - res.hoops[-1]["elevation"] * scale
                painter.setPen(QPen(QColor("#f59e0b"), 1.5, Qt.PenStyle.DashLine))
                painter.drawLine(QPointF(cx - hoop_w, first_hy), QPointF(cx - hoop_w, last_hy))
                painter.drawLine(QPointF(cx + hoop_w, first_hy), QPointF(cx + hoop_w, last_hy))

        # 5. Text & Status
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_color = QColor("#10b981") if res.is_iso_compliant else QColor("#f59e0b")
        painter.setPen(status_color)
        status_text = f"ISO 14122-4: {'COMPLIANT' if res.is_iso_compliant else 'NON-COMPLIANT'}"
        painter.drawText(20, 25, status_text)

        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        info = f"H={int(res.total_height)}mm | {res.num_rungs} Rungs (p={res.actual_rung_pitch:.1f}mm) | Cage: {'YES' if res.has_cage else 'NO'} | Wt: {res.total_weight_kg}kg"
        painter.drawText(20, 42, info)


class LadderDialog(QDialog):
    """Tekla Structures Caged Industrial Access Ladder Dialog (Component S35)."""

    ladder_applied = Signal(dict)

    def __init__(self, ladder_data: Optional[Dict[str, Any]] = None, parent=None):
        super().__init__(parent)
        self.ladder_data = ladder_data or {}
        self.setWindowTitle("Caged Industrial Access Ladder (S35) -- Tekla Parity")
        self.resize(650, 600)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_fields()
        self._update_ladder_calculation()

    def _setup_dark_theme(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f1f5f9;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 4px;
                margin-top: 10px;
                font-weight: 600;
                color: #38bdf8;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QComboBox, QDoubleSpinBox, QSpinBox {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 4px 8px;
                font-size: 12px;
            }
            QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus {
                border: 1px solid #38bdf8;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #0f172a;
            }
            QTabBar::tab {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 8px 16px;
                margin-right: 2px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #0284c7;
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f1f5f9;
                padding: 6px 14px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #64748b;
            }
            QPushButton#btn_primary {
                background-color: #0284c7;
                border-color: #0369a1;
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton#btn_primary:hover {
                background-color: #0369a1;
            }
        """)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(10)

        # Header Title
        hdr = QLabel("\U0001f9d7 Caged Industrial Access Ladder (Tekla Component S35)")
        hdr.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8; margin-bottom: 2px;")
        main_layout.addWidget(hdr)

        # 2D Preview Canvas
        self.preview_canvas = LadderPreviewWidget(self)
        main_layout.addWidget(self.preview_canvas)

        # Tab Widget
        self.tabs = QTabWidget(self)

        # Tab 1: Ladder Geometry & Rungs
        tab_geom = QWidget()
        l_geom = QVBoxLayout(tab_geom)

        gb_main = QGroupBox("Ladder Dimensions", tab_geom)
        g_m = QGridLayout(gb_main)
        g_m.addWidget(QLabel("Climb Height mm:"), 0, 0)
        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(1000.0, 30000.0)
        self.spin_height.setValue(6000.0)
        self.spin_height.setSingleStep(100.0)
        self.spin_height.valueChanged.connect(self._update_ladder_calculation)
        g_m.addWidget(self.spin_height, 0, 1)

        g_m.addWidget(QLabel("Clear Width mm:"), 0, 2)
        self.spin_width = QDoubleSpinBox()
        self.spin_width.setRange(350.0, 700.0)
        self.spin_width.setValue(450.0)
        self.spin_width.setSingleStep(25.0)
        self.spin_width.valueChanged.connect(self._update_ladder_calculation)
        g_m.addWidget(self.spin_width, 0, 3)

        g_m.addWidget(QLabel("Rung Pitch mm:"), 1, 0)
        self.spin_pitch = QDoubleSpinBox()
        self.spin_pitch.setRange(200.0, 350.0)
        self.spin_pitch.setValue(280.0)
        self.spin_pitch.setSingleStep(10.0)
        self.spin_pitch.valueChanged.connect(self._update_ladder_calculation)
        g_m.addWidget(self.spin_pitch, 1, 1)

        g_m.addWidget(QLabel("Rung Diameter mm:"), 1, 2)
        self.spin_rung_dia = QDoubleSpinBox()
        self.spin_rung_dia.setRange(16.0, 32.0)
        self.spin_rung_dia.setValue(20.0)
        self.spin_rung_dia.valueChanged.connect(self._update_ladder_calculation)
        g_m.addWidget(self.spin_rung_dia, 1, 3)

        g_m.addWidget(QLabel("Stringer Profile:"), 2, 0)
        self.combo_stringer = QComboBox()
        self.combo_stringer.addItems(["PL50x10", "PL60x10", "PL65x12", "L50x50x5", "UPN 80"])
        self.combo_stringer.currentTextChanged.connect(self._update_ladder_calculation)
        g_m.addWidget(self.combo_stringer, 2, 1)

        g_m.addWidget(QLabel("Rung Type:"), 2, 2)
        self.combo_rung_type = QComboBox()
        self.combo_rung_type.addItems(["ROUND_KNURLED", "SQUARE_DIAMOND", "SLOTTED_CHANNEL"])
        self.combo_rung_type.currentTextChanged.connect(self._update_ladder_calculation)
        g_m.addWidget(self.combo_rung_type, 2, 3)

        l_geom.addWidget(gb_main)
        l_geom.addStretch()
        self.tabs.addTab(tab_geom, "Ladder Geometry & Rungs")

        # Tab 2: Safety Cage
        tab_cage = QWidget()
        l_cage = QVBoxLayout(tab_cage)

        gb_cg = QGroupBox("Safety Cage Hoops & Straps (ISO 14122-4)", tab_cage)
        g_cg = QGridLayout(gb_cg)

        self.chk_cage = QCheckBox("Enable Safety Cage (Required if H > 2.5m / 3.0m)")
        self.chk_cage.setChecked(True)
        self.chk_cage.toggled.connect(self._update_ladder_calculation)
        g_cg.addWidget(self.chk_cage, 0, 0, 1, 4)

        g_cg.addWidget(QLabel("Cage Start Height mm:"), 1, 0)
        self.spin_cage_start = QDoubleSpinBox()
        self.spin_cage_start.setRange(1800.0, 3200.0)
        self.spin_cage_start.setValue(2200.0)
        self.spin_cage_start.valueChanged.connect(self._update_ladder_calculation)
        g_cg.addWidget(self.spin_cage_start, 1, 1)

        g_cg.addWidget(QLabel("Hoop Diameter mm:"), 1, 2)
        self.spin_hoop_dia = QDoubleSpinBox()
        self.spin_hoop_dia.setRange(600.0, 900.0)
        self.spin_hoop_dia.setValue(700.0)
        self.spin_hoop_dia.valueChanged.connect(self._update_ladder_calculation)
        g_cg.addWidget(self.spin_hoop_dia, 1, 3)

        g_cg.addWidget(QLabel("Max Hoop Spacing mm:"), 2, 0)
        self.spin_hoop_spacing = QDoubleSpinBox()
        self.spin_hoop_spacing.setRange(800.0, 1600.0)
        self.spin_hoop_spacing.setValue(1200.0)
        self.spin_hoop_spacing.valueChanged.connect(self._update_ladder_calculation)
        g_cg.addWidget(self.spin_hoop_spacing, 2, 1)

        g_cg.addWidget(QLabel("Vertical Straps Count:"), 2, 2)
        self.spin_straps_count = QSpinBox()
        self.spin_straps_count.setRange(5, 11)
        self.spin_straps_count.setValue(7)
        self.spin_straps_count.setSingleStep(2)
        self.spin_straps_count.valueChanged.connect(self._update_ladder_calculation)
        g_cg.addWidget(self.spin_straps_count, 2, 3)

        l_cage.addWidget(gb_cg)
        l_cage.addStretch()
        self.tabs.addTab(tab_cage, "Safety Cage")

        # Tab 3: Flared Exit & Standoffs
        tab_exit = QWidget()
        l_exit = QVBoxLayout(tab_exit)

        gb_ex = QGroupBox("Top Egress & Wall Fixings", tab_exit)
        g_ex = QGridLayout(gb_ex)

        g_ex.addWidget(QLabel("Flared Top Width mm:"), 0, 0)
        self.spin_flared_w = QDoubleSpinBox()
        self.spin_flared_w.setRange(500.0, 1000.0)
        self.spin_flared_w.setValue(700.0)
        self.spin_flared_w.valueChanged.connect(self._update_ladder_calculation)
        g_ex.addWidget(self.spin_flared_w, 0, 1)

        g_ex.addWidget(QLabel("Flared Extension mm:"), 0, 2)
        self.spin_flared_h = QDoubleSpinBox()
        self.spin_flared_h.setRange(900.0, 1500.0)
        self.spin_flared_h.setValue(1100.0)
        self.spin_flared_h.valueChanged.connect(self._update_ladder_calculation)
        g_ex.addWidget(self.spin_flared_h, 0, 3)

        g_ex.addWidget(QLabel("Wall Standoff Distance mm:"), 1, 0)
        self.spin_standoff_dist = QDoubleSpinBox()
        self.spin_standoff_dist.setRange(150.0, 500.0)
        self.spin_standoff_dist.setValue(200.0)
        self.spin_standoff_dist.valueChanged.connect(self._update_ladder_calculation)
        g_ex.addWidget(self.spin_standoff_dist, 1, 1)

        g_ex.addWidget(QLabel("Bracket Max Pitch mm:"), 1, 2)
        self.spin_bracket_pitch = QDoubleSpinBox()
        self.spin_bracket_pitch.setRange(1000.0, 3500.0)
        self.spin_bracket_pitch.setValue(2000.0)
        self.spin_bracket_pitch.valueChanged.connect(self._update_ladder_calculation)
        g_ex.addWidget(self.spin_bracket_pitch, 1, 3)

        self.chk_gate = QCheckBox("Self-Closing Spring Safety Gate at Top Egress")
        self.chk_gate.setChecked(True)
        self.chk_gate.toggled.connect(self._update_ladder_calculation)
        g_ex.addWidget(self.chk_gate, 2, 0, 1, 4)

        l_exit.addWidget(gb_ex)
        l_exit.addStretch()
        self.tabs.addTab(tab_exit, "Exit & Standoffs")

        # Tab 4: Code Compliance Audit
        tab_audit = QWidget()
        l_audit = QVBoxLayout(tab_audit)
        self.txt_audit = QTextEdit(tab_audit)
        self.txt_audit.setReadOnly(True)
        self.txt_audit.setStyleSheet("background-color: #1e293b; color: #f8fafc; font-family: Consolas; font-size: 11px;")
        l_audit.addWidget(self.txt_audit)
        self.tabs.addTab(tab_audit, "Compliance Audit")

        main_layout.addWidget(self.tabs)

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_modify = QPushButton("Modify")
        self.btn_modify.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("btn_primary")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.setObjectName("btn_primary")
        self.btn_ok.clicked.connect(self._on_ok)
        btn_layout.addWidget(self.btn_ok)

        self.btn_close = QPushButton("Cancel")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_close)

        main_layout.addLayout(btn_layout)

    def _populate_fields(self):
        if not self.ladder_data:
            return
        if "height" in self.ladder_data:
            self.spin_height.setValue(float(self.ladder_data["height"]))
        if "width" in self.ladder_data:
            self.spin_width.setValue(float(self.ladder_data["width"]))
        if "stringer_profile" in self.ladder_data:
            self.combo_stringer.setCurrentText(str(self.ladder_data["stringer_profile"]))
        if "has_cage" in self.ladder_data:
            self.chk_cage.setChecked(bool(self.ladder_data["has_cage"]))

    def _get_spec(self) -> LadderSpec:
        c_spec = CageSpec(
            enabled=self.chk_cage.isChecked(),
            start_height=self.spin_cage_start.value(),
            hoop_diameter=self.spin_hoop_dia.value(),
            hoop_spacing=self.spin_hoop_spacing.value(),
            vertical_straps_count=self.spin_straps_count.value()
        )
        return LadderSpec(
            base_point=(0.0, 0.0, 0.0),
            total_height=self.spin_height.value(),
            clear_width=self.spin_width.value(),
            rung_pitch=self.spin_pitch.value(),
            rung_diameter=self.spin_rung_dia.value(),
            rung_type=RungType(self.combo_rung_type.currentText()),
            stringer_profile=self.combo_stringer.currentText(),
            standoff_distance=self.spin_standoff_dist.value(),
            standoff_spacing=self.spin_bracket_pitch.value(),
            flared_top_width=self.spin_flared_w.value(),
            flared_height=self.spin_flared_h.value(),
            has_safety_gate=self.chk_gate.isChecked(),
            cage_spec=c_spec
        )

    def _update_ladder_calculation(self):
        spec = self._get_spec()
        self.current_result = CagedLadderEngine.calculate_ladder(spec)
        self.preview_canvas.set_result(self.current_result)

        # Update audit text
        res = self.current_result
        lines = [
            "=== BS EN ISO 14122-4 & OSHA 1910.23 COMPLIANCE AUDIT ===",
            f"Overall Status: {'PASSED [COMPLIANT]' if res.is_iso_compliant else 'WARNING [NON-COMPLIANT]'}",
            "",
            "Detailed Checks:"
        ]
        for note in res.compliance_notes:
            lines.append(f"  * {note}")
        lines.append("")
        lines.append(f"Total Steel Fabrication Weight: {res.total_weight_kg:.1f} kg")
        lines.append(f"Total Rungs: {res.num_rungs} (\u00d8{spec.rung_diameter}mm at {res.actual_rung_pitch:.1f}mm pitch)")
        if res.has_cage:
            lines.append(f"Safety Cage Hoops: {res.num_hoops} hoops | Straps: {len(res.straps)} bars")
        self.txt_audit.setPlainText("\n".join(lines))

    def get_data(self) -> Dict[str, Any]:
        spec = self._get_spec()
        res = getattr(self, "current_result", CagedLadderEngine.calculate_ladder(spec))
        return {
            "height": spec.total_height,
            "width": spec.clear_width,
            "rung_pitch": res.actual_rung_pitch,
            "num_rungs": res.num_rungs,
            "stringer_profile": spec.stringer_profile,
            "has_cage": res.has_cage,
            "num_hoops": res.num_hoops,
            "is_iso_compliant": res.is_iso_compliant,
            "total_weight_kg": res.total_weight_kg,
            "has_safety_gate": spec.has_safety_gate,
        }

    def _on_apply(self):
        self._update_ladder_calculation()
        data = self.get_data()
        self.ladder_applied.emit(data)

    def _on_ok(self):
        self._on_apply()
        self.accept()
