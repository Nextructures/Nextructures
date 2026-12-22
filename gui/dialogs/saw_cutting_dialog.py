"""
saw_cutting_dialog.py

Tekla Structures CNC DSTV Sawing & Bevel Cut Angle Engine Dialog.
Calculates compound miter (web rotation alpha) and bevel (flange tilt beta) cuts,
verifies machine envelope on CNC band saws (Kaltenbach, Voortman, Peddinghaus),
and generates standard DSTV NC1 'KA' blocks.
"""

import os
import math
from typing import Optional, List, Dict, Any, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QDoubleSpinBox, QGroupBox, QWidget, QFileDialog, QMessageBox, QTextEdit,
    QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPolygonF, QPainterPath
)

from core.saw_cutting import (
    SawMachineSpec, SawCutParameters, SawCutResult, SawCuttingEngine
)


class SawCutPreviewWidget(QWidget):
    """2D CAD canvas rendering the beam in elevation with miter and bevel cut lines."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 240)
        self.params: SawCutParameters = SawCutParameters()
        self.result: Optional[SawCutResult] = None

    def set_result(self, params: SawCutParameters, result: SawCutResult) -> None:
        self.params = params
        self.result = result
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#111827"))

        w = self.width()
        h = self.height()
        margin_x = 50.0
        margin_y = 40.0

        # Draw Title
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 22, f"ELEVATION CUT PROFILE -- {self.params.profile_name} (L={self.params.total_length:.0f} mm)")

        avail_w = w - 2 * margin_x
        avail_h = h - 2 * margin_y

        # Schematic beam aspect ratio (compressed length for visualization)
        beam_h_px = min(avail_h * 0.55, 90.0)
        beam_l_px = avail_w

        ox = margin_x
        oy = margin_y + (avail_h - beam_h_px) / 2.0

        # Compute miter offsets in pixels
        # Positive miter cuts inward from top or bottom
        a1_rad = math.radians(self.params.start_miter_deg)
        a2_rad = math.radians(self.params.end_miter_deg)

        dx1_px = (beam_h_px / 2.0) * math.tan(a1_rad)
        dx2_px = (beam_h_px / 2.0) * math.tan(a2_rad)

        # Draw nominal beam ghost (dashed gray)
        painter.setPen(QPen(QColor("#334155"), 1.0, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(ox, oy, beam_l_px, beam_h_px))

        # Build cut beam polygon
        # Start top, End top, End bottom, Start bottom
        p_start_top = QPointF(ox + dx1_px + 8.0, oy)
        p_end_top = QPointF(ox + beam_l_px - dx2_px - 8.0, oy)
        p_end_bot = QPointF(ox + beam_l_px + dx2_px - 8.0, oy + beam_h_px)
        p_start_bot = QPointF(ox - dx1_px + 8.0, oy + beam_h_px)

        poly_beam = QPolygonF([p_start_top, p_end_top, p_end_bot, p_start_bot])

        # Fill beam body
        grad_brush = QBrush(QColor("#1e293b"))
        painter.setBrush(grad_brush)
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        painter.drawPolygon(poly_beam)

        # Draw flanges & web centerlines
        painter.setPen(QPen(QColor("#0284c7"), 1.5, Qt.PenStyle.DashDotLine))
        cy = oy + beam_h_px / 2.0
        painter.drawLine(QPointF(ox, cy), QPointF(ox + beam_l_px, cy))

        # Highlight cut planes (Amber / Yellow)
        painter.setPen(QPen(QColor("#f59e0b"), 3.0))
        painter.drawLine(p_start_top, p_start_bot)
        painter.drawLine(p_end_top, p_end_bot)

        # Draw Cut Angle Annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#fbbf24"))

        # Start cut angle label
        painter.drawText(
            int(ox - 10),
            int(oy - 8),
            f"\u03b11={self.params.start_miter_deg:+.1f}\u00b0 (\u03b21={self.params.start_bevel_deg:+.1f}\u00b0)"
        )

        # End cut angle label
        painter.drawText(
            int(ox + beam_l_px - 140),
            int(oy - 8),
            f"\u03b12={self.params.end_miter_deg:+.1f}\u00b0 (\u03b22={self.params.end_bevel_deg:+.1f}\u00b0)"
        )

        # Effective Length Dimension
        painter.setPen(QPen(QColor("#94a3b8"), 1.0))
        dim_y = oy + beam_h_px + 20.0
        painter.drawLine(QPointF(ox, dim_y), QPointF(ox + beam_l_px, dim_y))
        painter.drawLine(QPointF(ox, dim_y - 4), QPointF(ox, dim_y + 4))
        painter.drawLine(QPointF(ox + beam_l_px, dim_y - 4), QPointF(ox + beam_l_px, dim_y + 4))

        eff_txt = f"Leff = {self.result.effective_length:.1f} mm" if self.result else f"L = {self.params.total_length:.0f} mm"
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(QRectF(ox, dim_y + 2, beam_l_px, 20), Qt.AlignmentFlag.AlignCenter, eff_txt)


class SawCuttingDialog(QDialog):
    """Tekla Structures Dialog for Automated DSTV Band Saw Cutting & Angle Verifier."""

    saw_cuts_applied = Signal(dict)

    def __init__(
        self,
        params: Optional[SawCutParameters] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("CNC DSTV Sawing & Bevel Cut Angle Engine")
        self.resize(780, 560)
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 14px;
                font-weight: bold;
                color: #38bdf8;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 11px;
            }
            QDoubleSpinBox, QComboBox, QTextEdit {
                background-color: #1e293b;
                color: #ffffff;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 4px;
                font-size: 11px;
            }
            QDoubleSpinBox:focus, QComboBox:focus, QTextEdit:focus {
                border: 1px solid #38bdf8;
            }
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #0f172a;
            }
            QTabBar::tab {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 6px 16px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #0284c7;
                color: #ffffff;
            }
        """)

        self.params: SawCutParameters = params or SawCutParameters()
        self.machine: SawMachineSpec = SawMachineSpec()
        self.result: Optional[SawCutResult] = None

        self._setup_ui()
        self._recalculate()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        # Live 2D CAD Preview Canvas
        self.preview_canvas = SawCutPreviewWidget(self)
        main_layout.addWidget(self.preview_canvas)

        # Tab widget for Settings, Machine Check, DSTV Code
        tabs = QTabWidget(self)

        # --- Tab 1: Cut Angles & Parameters ---
        tab_angles = QWidget()
        lay_angles = QHBoxLayout(tab_angles)

        # Member Geometry Group
        grp_geom = QGroupBox("Member Profile", self)
        lay_geom = QVBoxLayout(grp_geom)

        h_prof = QHBoxLayout()
        h_prof.addWidget(QLabel("Profile:"))
        self.combo_profile = QComboBox(self)
        self.combo_profile.addItems(["IPE300", "IPE400", "HEB240", "HEB300", "UB406x178x67", "RHS200x100x8"])
        self.combo_profile.setCurrentText(self.params.profile_name)
        self.combo_profile.currentTextChanged.connect(self._on_profile_changed)
        h_prof.addWidget(self.combo_profile)
        lay_geom.addLayout(h_prof)

        h_len = QHBoxLayout()
        h_len.addWidget(QLabel("Nominal Length (mm):"))
        self.spin_length = QDoubleSpinBox(self)
        self.spin_length.setRange(100.0, 30000.0)
        self.spin_length.setValue(self.params.total_length)
        self.spin_length.valueChanged.connect(self._recalculate)
        h_len.addWidget(self.spin_length)
        lay_geom.addLayout(h_len)

        h_dim = QHBoxLayout()
        h_dim.addWidget(QLabel("Depth h:"))
        self.spin_depth = QDoubleSpinBox(self)
        self.spin_depth.setRange(50.0, 2000.0)
        self.spin_depth.setValue(self.params.depth)
        self.spin_depth.valueChanged.connect(self._recalculate)
        h_dim.addWidget(self.spin_depth)
        h_dim.addWidget(QLabel("Width b:"))
        self.spin_width = QDoubleSpinBox(self)
        self.spin_width.setRange(20.0, 1000.0)
        self.spin_width.setValue(self.params.flange_width)
        self.spin_width.valueChanged.connect(self._recalculate)
        h_dim.addWidget(self.spin_width)
        lay_geom.addLayout(h_dim)
        lay_angles.addWidget(grp_geom)

        # Start Cut Group (X = 0)
        grp_start = QGroupBox("Start Cut (X = 0)", self)
        lay_start = QVBoxLayout(grp_start)

        h_a1 = QHBoxLayout()
        h_a1.addWidget(QLabel("Miter \u03b11 (\u00b0):"))
        self.spin_a1 = QDoubleSpinBox(self)
        self.spin_a1.setRange(-60.0, 60.0)
        self.spin_a1.setValue(self.params.start_miter_deg)
        self.spin_a1.valueChanged.connect(self._recalculate)
        h_a1.addWidget(self.spin_a1)
        lay_start.addLayout(h_a1)

        h_b1 = QHBoxLayout()
        h_b1.addWidget(QLabel("Bevel \u03b21 (\u00b0):"))
        self.spin_b1 = QDoubleSpinBox(self)
        self.spin_b1.setRange(-45.0, 45.0)
        self.spin_b1.setValue(self.params.start_bevel_deg)
        self.spin_b1.valueChanged.connect(self._recalculate)
        h_b1.addWidget(self.spin_b1)
        lay_start.addLayout(h_b1)

        h_c1 = QHBoxLayout()
        h_c1.addWidget(QLabel("Clearance (mm):"))
        self.spin_c1 = QDoubleSpinBox(self)
        self.spin_c1.setRange(0.0, 50.0)
        self.spin_c1.setValue(self.params.start_clearance)
        self.spin_c1.valueChanged.connect(self._recalculate)
        h_c1.addWidget(self.spin_c1)
        lay_start.addLayout(h_c1)
        lay_angles.addWidget(grp_start)

        # End Cut Group (X = L)
        grp_end = QGroupBox("End Cut (X = L)", self)
        lay_end = QVBoxLayout(grp_end)

        h_a2 = QHBoxLayout()
        h_a2.addWidget(QLabel("Miter \u03b12 (\u00b0):"))
        self.spin_a2 = QDoubleSpinBox(self)
        self.spin_a2.setRange(-60.0, 60.0)
        self.spin_a2.setValue(self.params.end_miter_deg)
        self.spin_a2.valueChanged.connect(self._recalculate)
        h_a2.addWidget(self.spin_a2)
        lay_end.addLayout(h_a2)

        h_b2 = QHBoxLayout()
        h_b2.addWidget(QLabel("Bevel \u03b22 (\u00b0):"))
        self.spin_b2 = QDoubleSpinBox(self)
        self.spin_b2.setRange(-45.0, 45.0)
        self.spin_b2.setValue(self.params.end_bevel_deg)
        self.spin_b2.valueChanged.connect(self._recalculate)
        h_b2.addWidget(self.spin_b2)
        lay_end.addLayout(h_b2)

        h_c2 = QHBoxLayout()
        h_c2.addWidget(QLabel("Clearance (mm):"))
        self.spin_c2 = QDoubleSpinBox(self)
        self.spin_c2.setRange(0.0, 50.0)
        self.spin_c2.setValue(self.params.end_clearance)
        self.spin_c2.valueChanged.connect(self._recalculate)
        h_c2.addWidget(self.spin_c2)
        lay_end.addLayout(h_c2)
        lay_angles.addWidget(grp_end)

        tabs.addTab(tab_angles, "Angles & Geometry")

        # --- Tab 2: CNC Machine & Envelope Verification ---
        tab_cnc = QWidget()
        lay_cnc = QVBoxLayout(tab_cnc)

        self.lbl_feasibility_badge = QLabel("STATUS: FEASIBLE", self)
        self.lbl_feasibility_badge.setStyleSheet("""
            background-color: #065f46;
            color: #34d399;
            font-weight: bold;
            font-size: 13px;
            padding: 8px;
            border-radius: 4px;
        """)
        lay_cnc.addWidget(self.lbl_feasibility_badge)

        self.txt_notes = QTextEdit(self)
        self.txt_notes.setReadOnly(True)
        lay_cnc.addWidget(self.txt_notes)

        tabs.addTab(tab_cnc, "CNC Feasibility Check")

        # --- Tab 3: DSTV NC1 Output ---
        tab_nc1 = QWidget()
        lay_nc1 = QVBoxLayout(tab_nc1)

        self.txt_nc1 = QTextEdit(self)
        self.txt_nc1.setFont(QFont("Consolas", 10))
        lay_nc1.addWidget(self.txt_nc1)

        btn_export = QPushButton("Export DSTV (.nc1)...", self)
        btn_export.clicked.connect(self._export_nc1)
        lay_nc1.addWidget(btn_export)

        tabs.addTab(tab_nc1, "DSTV NC1 (KA Block)")

        main_layout.addWidget(tabs)

        # Bottom Action Bar
        bar = QHBoxLayout()
        self.lbl_kpis = QLabel("Leff: 0 mm | Est Time: 0 min", self)
        self.lbl_kpis.setStyleSheet("color: #38bdf8; font-weight: bold;")
        bar.addWidget(self.lbl_kpis)
        bar.addStretch()

        btn_cancel = QPushButton("Close", self)
        btn_cancel.setStyleSheet("background-color: #475569;")
        btn_cancel.clicked.connect(self.reject)
        bar.addWidget(btn_cancel)

        btn_apply = QPushButton("Apply Saw Cuts", self)
        btn_apply.clicked.connect(self._on_apply)
        bar.addWidget(btn_apply)

        main_layout.addLayout(bar)

    def _on_profile_changed(self, prof: str) -> None:
        prof = prof.upper()
        if "IPE300" in prof:
            self.spin_depth.setValue(300.0)
            self.spin_width.setValue(150.0)
        elif "IPE400" in prof:
            self.spin_depth.setValue(400.0)
            self.spin_width.setValue(180.0)
        elif "HEB240" in prof:
            self.spin_depth.setValue(240.0)
            self.spin_width.setValue(240.0)
        elif "HEB300" in prof:
            self.spin_depth.setValue(300.0)
            self.spin_width.setValue(300.0)
        elif "UB406" in prof:
            self.spin_depth.setValue(406.0)
            self.spin_width.setValue(178.0)
        elif "RHS" in prof:
            self.spin_depth.setValue(200.0)
            self.spin_width.setValue(100.0)
        self._recalculate()

    def _recalculate(self) -> None:
        self.params.profile_name = self.combo_profile.currentText()
        self.params.total_length = self.spin_length.value()
        self.params.depth = self.spin_depth.value()
        self.params.flange_width = self.spin_width.value()
        self.params.start_miter_deg = self.spin_a1.value()
        self.params.start_bevel_deg = self.spin_b1.value()
        self.params.start_clearance = self.spin_c1.value()
        self.params.end_miter_deg = self.spin_a2.value()
        self.params.end_bevel_deg = self.spin_b2.value()
        self.params.end_clearance = self.spin_c2.value()

        self.result = SawCuttingEngine.calculate_saw_cut(self.params, self.machine)

        # Update preview canvas
        self.preview_canvas.set_result(self.params, self.result)

        # Update KPIs
        self.lbl_kpis.setText(
            f"Effective Length: {self.result.effective_length:.1f} mm | "
            f"Cutting Area: {self.result.cut_cross_section_area_mm2:.0f} mm\u00b2 | "
            f"Est Saw Time: {self.result.estimated_saw_time_min:.1f} min"
        )

        # Update Machine Feasibility
        if self.result.is_feasible:
            self.lbl_feasibility_badge.setText(f"STATUS: FEASIBLE -- WITHIN {self.machine.model_name.upper()} LIMITS")
            self.lbl_feasibility_badge.setStyleSheet("""
                background-color: #065f46;
                color: #34d399;
                font-weight: bold;
                font-size: 13px;
                padding: 8px;
                border-radius: 4px;
            """)
        else:
            self.lbl_feasibility_badge.setText("STATUS: MACHINE CAPACITY EXCEEDED")
            self.lbl_feasibility_badge.setStyleSheet("""
                background-color: #991b1b;
                color: #f87171;
                font-weight: bold;
                font-size: 13px;
                padding: 8px;
                border-radius: 4px;
            """)

        self.txt_notes.setPlainText("\n".join(self.result.feasibility_notes))
        self.txt_nc1.setPlainText(self.result.full_dstv_nc1)

    def _export_nc1(self) -> None:
        if not self.result:
            return
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            path, _ = QFileDialog.getSaveFileName(self, "Export DSTV NC1 File", f"{self.params.member_mark}.nc1", "DSTV NC1 (*.nc1);;All Files (*)")
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.result.full_dstv_nc1)
                QMessageBox.information(self, "DSTV NC1 Exported", f"Successfully exported NC1 file to:\n{path}")

    def _on_apply(self) -> None:
        if self.result:
            self.saw_cuts_applied.emit({
                "params": self.params,
                "result": self.result,
                "effective_length": self.result.effective_length,
                "start_miter": self.result.start_miter_deg,
                "start_bevel": self.result.start_bevel_deg,
                "end_miter": self.result.end_miter_deg,
                "end_bevel": self.result.end_bevel_deg,
            })
        self.accept()
