"""
gui/dialogs/stairs_dialog.py

Tekla Structures Industrial Stairs & Handrails Properties Dialog (Components S71 / S82).
Features:
- Parametric straight stair runs with channel/plate stringers, tread arrays, and handrails.
- Live 2D section/elevation preview canvas with step nosing, posts, and dimension callouts.
- Real-time Blondel formula (2R + G) and OSHA / ISO 14122 ergonomic compliance checks.
"""

from __future__ import annotations
import os
import math
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QSpinBox, QPushButton, QGroupBox,
    QCheckBox, QTabWidget, QWidget, QSplitter
)
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygonF
from PySide6.QtCore import Qt, Signal, QPointF, QRectF

from core.stairs_handrails import (
    StringerProfileType,
    TreadType,
    HandrailSpec,
    StairGeometrySpec,
    StairsHandrailsEngine,
    StairRunResult
)


class StairPreviewWidget(QWidget):
    """2D elevation preview canvas displaying stair stringers, treads, and handrails."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.result: Optional[StairRunResult] = None

    def set_result(self, result: StairRunResult) -> None:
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
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No stair data available")
            return

        res = self.result
        margin = 35.0
        w = float(self.width()) - 2.0 * margin
        h = float(self.height()) - 2.0 * margin

        # Coordinate bounding
        scale_x = w / max(100.0, res.total_run)
        scale_y = (h - 40.0) / max(100.0, res.total_rise + 1100.0)  # include handrail height
        scale = min(scale_x, scale_y) * 0.95

        ox = margin + 15.0
        oy = float(self.height()) - margin - 20.0

        # Draw Ground Base Line & Upper Level Line
        painter.setPen(QPen(QColor("#334155"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(ox - 20), int(oy), int(ox + res.total_run * scale + 40), int(oy))
        top_y = oy - res.total_rise * scale
        painter.drawLine(int(ox - 20), int(top_y), int(ox + res.total_run * scale + 40), int(top_y))

        # 1. Draw Inclined Stringer
        painter.setPen(QPen(QColor("#0284c7"), 4))
        painter.drawLine(
            QPointF(ox, oy),
            QPointF(ox + res.total_run * scale, top_y)
        )

        # 2. Draw Stepped Treads
        painter.setPen(QPen(QColor("#f8fafc"), 2))
        painter.setBrush(QBrush(QColor("#38bdf8")))

        for tread in res.treads:
            idx = tread["index"] - 1
            cur_run = (float(idx) / float(res.num_risers)) * res.total_run
            cur_rise = (float(idx) / float(res.num_risers)) * res.total_rise
            next_run = (float(idx + 1) / float(res.num_risers)) * res.total_run
            next_rise = (float(idx + 1) / float(res.num_risers)) * res.total_rise

            p_start = QPointF(ox + cur_run * scale, oy - cur_rise * scale)
            p_riser_top = QPointF(ox + cur_run * scale, oy - next_rise * scale)
            p_tread_end = QPointF(ox + next_run * scale, oy - next_rise * scale)

            # Riser line
            painter.setPen(QPen(QColor("#64748b"), 1))
            painter.drawLine(p_start, p_riser_top)

            # Tread horizontal line with nosing
            painter.setPen(QPen(QColor("#e2e8f0"), 2))
            painter.drawLine(
                QPointF(ox + (cur_run - (tread["nosing"] / 2.0)) * scale, oy - next_rise * scale),
                p_tread_end
            )

        # 3. Draw Handrail Stanchions & Top/Knee Rails
        painter.setPen(QPen(QColor("#f59e0b"), 2))
        prev_top_pt: Optional[QPointF] = None
        prev_knee_pt: Optional[QPointF] = None

        for s in res.stanchions:
            if s.get("side") == "LEFT":
                bx, _, bz = s["base"]
                tx, _, tz = s["top"]
                kx, _, kz = s["knee"]

                # Relative to start point
                r_run = (bx - s["base"][0])  # approximate projection
                frac = (bz - res.treads[0]["elevation"] + res.actual_rise) / max(1.0, res.total_rise)
                st_x = ox + frac * res.total_run * scale
                st_base_y = oy - frac * res.total_rise * scale
                st_top_y = st_base_y - (tz - bz) * scale
                st_knee_y = st_base_y - (kz - bz) * scale

                # Vertical post
                painter.setPen(QPen(QColor("#f59e0b"), 2))
                painter.drawLine(QPointF(st_x, st_base_y), QPointF(st_x, st_top_y))

                top_pt = QPointF(st_x, st_top_y)
                knee_pt = QPointF(st_x, st_knee_y)

                if prev_top_pt:
                    painter.setPen(QPen(QColor("#fbbf24"), 2.5))
                    painter.drawLine(prev_top_pt, top_pt)
                    painter.setPen(QPen(QColor("#fbbf24"), 1.5))
                    painter.drawLine(prev_knee_pt, knee_pt)

                prev_top_pt = top_pt
                prev_knee_pt = knee_pt

        # 4. Text Callout & Ergonomics Status
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        status_color = QColor("#10b981") if res.is_blondel_compliant else QColor("#f59e0b")
        painter.setPen(status_color)
        status_text = f"Blondel (2R+G): {res.blondel_value:.1f} mm [{'COMPLIANT' if res.is_blondel_compliant else 'NON-STANDARD'}]"
        painter.drawText(int(ox), int(margin + 5), status_text)

        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#94a3b8"))
        info = f"Rise: {int(res.total_rise)}mm | Run: {int(res.total_run)}mm | Slope: {res.slope_deg:.1f}\u00b0 | Risers: {res.num_risers} (R={res.actual_rise:.1f}mm, G={res.actual_run:.1f}mm)"
        painter.drawText(int(ox), int(margin + 20), info)


class StairsDialog(QDialog):
    """Tekla Structures Industrial Stairs & Handrails Dialog (Component S71 / S82)."""

    stairs_applied = Signal(dict)

    def __init__(self, stair_data: Optional[Dict[str, Any]] = None, parent=None):
        super().__init__(parent)
        self.stair_data = stair_data or {}
        self.setWindowTitle("Industrial Stairs & Handrails (S71 / S82) -- Tekla Parity")
        self.resize(680, 620)

        self._setup_dark_theme()
        self._init_ui()
        self._populate_fields()
        self._update_stair_calculation()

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
        hdr = QLabel("\U0001fa9c Industrial Staircase & Stanchion Handrails (Tekla Component S71 / S82)")
        hdr.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8; margin-bottom: 2px;")
        main_layout.addWidget(hdr)

        # 2D Preview Canvas
        self.preview_canvas = StairPreviewWidget(self)
        main_layout.addWidget(self.preview_canvas)

        # Tab Widget
        self.tabs = QTabWidget(self)

        # Tab 1: Stair Geometry & Stringers
        tab_geom = QWidget()
        l_geom = QVBoxLayout(tab_geom)

        gb_rise_run = QGroupBox("Stair Run Geometry", tab_geom)
        g_rr = QGridLayout(gb_rise_run)
        g_rr.addWidget(QLabel("Total Rise (Height) mm:"), 0, 0)
        self.spin_rise = QDoubleSpinBox()
        self.spin_rise.setRange(200.0, 20000.0)
        self.spin_rise.setValue(2600.0)
        self.spin_rise.setSingleStep(50.0)
        self.spin_rise.valueChanged.connect(self._update_stair_calculation)
        g_rr.addWidget(self.spin_rise, 0, 1)

        g_rr.addWidget(QLabel("Total Horizontal Run mm:"), 0, 2)
        self.spin_run = QDoubleSpinBox()
        self.spin_run.setRange(300.0, 30000.0)
        self.spin_run.setValue(4000.0)
        self.spin_run.setSingleStep(50.0)
        self.spin_run.valueChanged.connect(self._update_stair_calculation)
        g_rr.addWidget(self.spin_run, 0, 3)

        g_rr.addWidget(QLabel("Clear Stair Width mm:"), 1, 0)
        self.spin_width = QDoubleSpinBox()
        self.spin_width.setRange(400.0, 3000.0)
        self.spin_width.setValue(1000.0)
        self.spin_width.setSingleStep(50.0)
        self.spin_width.valueChanged.connect(self._update_stair_calculation)
        g_rr.addWidget(self.spin_width, 1, 1)

        g_rr.addWidget(QLabel("Target Riser Height mm:"), 1, 2)
        self.spin_target_rise = QDoubleSpinBox()
        self.spin_target_rise.setRange(120.0, 250.0)
        self.spin_target_rise.setValue(175.0)
        self.spin_target_rise.valueChanged.connect(self._update_stair_calculation)
        g_rr.addWidget(self.spin_target_rise, 1, 3)

        l_geom.addWidget(gb_rise_run)

        gb_stringers = QGroupBox("Stringer Beam Properties", tab_geom)
        g_st = QGridLayout(gb_stringers)
        g_st.addWidget(QLabel("Stringer Type:"), 0, 0)
        self.combo_stringer_type = QComboBox()
        self.combo_stringer_type.addItems(["CHANNEL_UPN", "CHANNEL_PFC", "FLAT_PLATE", "RECTANGULAR_TUBE"])
        self.combo_stringer_type.currentTextChanged.connect(self._update_stair_calculation)
        g_st.addWidget(self.combo_stringer_type, 0, 1)

        g_st.addWidget(QLabel("Stringer Profile:"), 0, 2)
        self.combo_stringer_profile = QComboBox()
        self.combo_stringer_profile.addItems(["UPN 200", "UPN 220", "UPN 240", "PFC 200x75", "PFC 230x75", "PL10x250", "PL12x300"])
        self.combo_stringer_profile.currentTextChanged.connect(self._update_stair_calculation)
        g_st.addWidget(self.combo_stringer_profile, 0, 3)

        l_geom.addWidget(gb_stringers)
        l_geom.addStretch()
        self.tabs.addTab(tab_geom, "Stair Run & Stringers")

        # Tab 2: Treads & Landings
        tab_treads = QWidget()
        l_treads = QVBoxLayout(tab_treads)

        gb_tread = QGroupBox("Tread Fabrication Specs", tab_treads)
        g_tr = QGridLayout(gb_tread)
        g_tr.addWidget(QLabel("Tread Type:"), 0, 0)
        self.combo_tread_type = QComboBox()
        self.combo_tread_type.addItems(["CHECKERED_PLATE", "STEEL_GRATING", "PAN_CONCRETE"])
        self.combo_tread_type.currentTextChanged.connect(self._update_stair_calculation)
        g_tr.addWidget(self.combo_tread_type, 0, 1)

        g_tr.addWidget(QLabel("Tread Thickness mm:"), 0, 2)
        self.spin_tread_thick = QDoubleSpinBox()
        self.spin_tread_thick.setRange(3.0, 50.0)
        self.spin_tread_thick.setValue(6.0)
        self.spin_tread_thick.valueChanged.connect(self._update_stair_calculation)
        g_tr.addWidget(self.spin_tread_thick, 0, 3)

        g_tr.addWidget(QLabel("Nosing Overlap mm:"), 1, 0)
        self.spin_nosing = QDoubleSpinBox()
        self.spin_nosing.setRange(0.0, 60.0)
        self.spin_nosing.setValue(30.0)
        self.spin_nosing.valueChanged.connect(self._update_stair_calculation)
        g_tr.addWidget(self.spin_nosing, 1, 1)

        l_treads.addWidget(gb_tread)
        l_treads.addStretch()
        self.tabs.addTab(tab_treads, "Treads & Landings")

        # Tab 3: Handrails & Guardrails
        tab_rails = QWidget()
        l_rails = QVBoxLayout(tab_rails)

        gb_rail = QGroupBox("Handrails & Stanchions (S82)", tab_rails)
        g_rl = QGridLayout(gb_rail)
        g_rl.addWidget(QLabel("Stanchion Post Profile:"), 0, 0)
        self.combo_post_profile = QComboBox()
        self.combo_post_profile.addItems(["CHS 42.4x3.2", "CHS 48.3x3.2", "SHS 40x40x3", "SHS 50x50x3"])
        g_rl.addWidget(self.combo_post_profile, 0, 1)

        g_rl.addWidget(QLabel("Top Rail Height mm:"), 0, 2)
        self.spin_top_rail_h = QDoubleSpinBox()
        self.spin_top_rail_h.setRange(900.0, 1300.0)
        self.spin_top_rail_h.setValue(1100.0)
        self.spin_top_rail_h.valueChanged.connect(self._update_stair_calculation)
        g_rl.addWidget(self.spin_top_rail_h, 0, 3)

        g_rl.addWidget(QLabel("Knee Rail Height mm:"), 1, 0)
        self.spin_knee_rail_h = QDoubleSpinBox()
        self.spin_knee_rail_h.setRange(300.0, 800.0)
        self.spin_knee_rail_h.setValue(550.0)
        self.spin_knee_rail_h.valueChanged.connect(self._update_stair_calculation)
        g_rl.addWidget(self.spin_knee_rail_h, 1, 1)

        g_rl.addWidget(QLabel("Max Post Spacing mm:"), 1, 2)
        self.spin_post_pitch = QDoubleSpinBox()
        self.spin_post_pitch.setRange(500.0, 2500.0)
        self.spin_post_pitch.setValue(1500.0)
        self.spin_post_pitch.valueChanged.connect(self._update_stair_calculation)
        g_rl.addWidget(self.spin_post_pitch, 1, 3)

        self.chk_kick_plate = QCheckBox("Include 100mm Kick / Toe Board Plate")
        self.chk_kick_plate.setChecked(True)
        self.chk_kick_plate.toggled.connect(self._update_stair_calculation)
        g_rl.addWidget(self.chk_kick_plate, 2, 0, 1, 2)

        self.chk_both_sides = QCheckBox("Handrails on Both Sides")
        self.chk_both_sides.setChecked(True)
        self.chk_both_sides.toggled.connect(self._update_stair_calculation)
        g_rl.addWidget(self.chk_both_sides, 2, 2, 1, 2)

        l_rails.addWidget(gb_rail)
        l_rails.addStretch()
        self.tabs.addTab(tab_rails, "Handrails & Guardrails")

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
        if not self.stair_data:
            return
        if "rise" in self.stair_data:
            self.spin_rise.setValue(float(self.stair_data["rise"]))
        if "run" in self.stair_data:
            self.spin_run.setValue(float(self.stair_data["run"]))
        if "width" in self.stair_data:
            self.spin_width.setValue(float(self.stair_data["width"]))
        if "stringer_profile" in self.stair_data:
            self.combo_stringer_profile.setCurrentText(str(self.stair_data["stringer_profile"]))
        if "tread_type" in self.stair_data:
            self.combo_tread_type.setCurrentText(str(self.stair_data["tread_type"]))

    def _get_spec(self) -> StairGeometrySpec:
        h_spec = HandrailSpec(
            post_profile=self.combo_post_profile.currentText(),
            top_rail_height=self.spin_top_rail_h.value(),
            knee_rail_height=self.spin_knee_rail_h.value(),
            has_kick_plate=self.chk_kick_plate.isChecked(),
            kick_plate_height=100.0,
            max_post_spacing=self.spin_post_pitch.value(),
            both_sides=self.chk_both_sides.isChecked()
        )
        rise = self.spin_rise.value()
        run = self.spin_run.value()
        return StairGeometrySpec(
            start_point=(0.0, 0.0, 0.0),
            end_point=(run, 0.0, rise),
            width=self.spin_width.value(),
            target_rise=self.spin_target_rise.value(),
            stringer_profile=self.combo_stringer_profile.currentText(),
            stringer_type=StringerProfileType(self.combo_stringer_type.currentText()),
            tread_type=TreadType(self.combo_tread_type.currentText()),
            tread_thickness=self.spin_tread_thick.value(),
            nosing=self.spin_nosing.value(),
            handrail_spec=h_spec
        )

    def _update_stair_calculation(self):
        spec = self._get_spec()
        self.current_result = StairsHandrailsEngine.calculate_stair_run(spec)
        self.preview_canvas.set_result(self.current_result)

    def get_data(self) -> Dict[str, Any]:
        spec = self._get_spec()
        res = getattr(self, "current_result", StairsHandrailsEngine.calculate_stair_run(spec))
        return {
            "rise": spec.end_point[2] - spec.start_point[2],
            "run": spec.end_point[0] - spec.start_point[0],
            "width": spec.width,
            "stringer_profile": spec.stringer_profile,
            "stringer_type": spec.stringer_type.value,
            "tread_type": spec.tread_type.value,
            "tread_thickness": spec.tread_thickness,
            "nosing": spec.nosing,
            "num_risers": res.num_risers,
            "actual_rise": res.actual_rise,
            "actual_run": res.actual_run,
            "blondel_value": res.blondel_value,
            "is_blondel_compliant": res.is_blondel_compliant,
            "total_weight_kg": res.total_weight_kg,
            "has_kick_plate": self.chk_kick_plate.isChecked(),
            "both_sides": self.chk_both_sides.isChecked(),
        }

    def _on_apply(self):
        self._update_stair_calculation()
        data = self.get_data()
        self.stairs_applied.emit(data)

    def _on_ok(self):
        self._on_apply()
        self.accept()
