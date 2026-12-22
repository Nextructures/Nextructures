"""
gui/dialogs/cellular_beam_dialog.py

Tekla Structures Castellated & Cellular Beam Generator Dialog (Component S90).
Allows structural engineers and fabricators to parametrically configure expanded cellular beams:
- Parent standard I-beam profile selection (IPE, HEA, HEB, UB).
- Circular cellular and hexagonal castellated web apertures.
- Expansion ratio depth multiplier (1.25x to 1.60x).
- Infill plates / blanked cells in high shear support zones.
- Eurocode 3 / SCI P355 Vierendeel bending and web post buckling verification.
"""

from __future__ import annotations
import math
import os
from typing import Dict, Any, List, Optional, Tuple

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QDoubleSpinBox, QSpinBox, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QTabWidget, QWidget, QGroupBox, QTextEdit
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygonF

from core.cellular_beam import (
    CellularBeamEngine, CellularBeamSpec, CellularBeamResult,
    CellularOpeningType, PARENT_BEAM_CATALOG
)


class CellularBeamPreviewWidget(QWidget):
    """
    Live 2D beam elevation diagram showing parent cut line, expanded profile,
    circular or hexagonal apertures, and solid infill plates.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.result: Optional[CellularBeamResult] = None

    def set_result(self, result: CellularBeamResult) -> None:
        self.result = result
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        painter.fillRect(0, 0, w, h, QColor("#090d16"))

        if not self.result:
            painter.setPen(QColor("#64748b"))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(0, 0, w, h, Qt.AlignmentFlag.AlignCenter, "No Cellular Beam Configured")
            return

        spec = self.result.spec
        res = self.result

        margin = 40.0
        avail_w = w - 2 * margin
        avail_h = h - 2 * margin

        scale = min(avail_w / max(1.0, res.length_mm), avail_h / max(1.0, res.expanded_depth_mm * 1.8))
        bw = res.length_mm * scale
        bh = res.expanded_depth_mm * scale

        ox = margin + (avail_w - bw) / 2.0
        oy = (h / 2.0) - (bh / 2.0)

        # 1. Expanded Beam Body
        rect_beam = QRectF(ox, oy, bw, bh)
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(rect_beam)

        # Top and Bottom Flanges (Thicker line)
        painter.setPen(QPen(QColor("#0284c7"), 4))
        painter.drawLine(ox, oy, ox + bw, oy)
        painter.drawLine(ox, oy + bh, ox + bw, oy + bh)

        # Longitudinal Centerline Weld (where two cut halves are welded together)
        mid_y = oy + bh / 2.0
        painter.setPen(QPen(QColor("#475569"), 1, Qt.PenStyle.DashDotLine))
        painter.drawLine(ox, mid_y, ox + bw, mid_y)

        # 2. Draw Web Openings
        d0_px = spec.opening_diameter_d0 * scale

        for cell in res.openings:
            cx = ox + cell.center_x * scale
            cy = mid_y

            if cell.is_blanked:
                # Solid infill plate welded across hole
                painter.setPen(QPen(QColor("#f59e0b"), 1.5))
                painter.setBrush(QBrush(QColor(245, 158, 11, 40)))
                painter.drawRect(QRectF(cx - d0_px / 2.0, cy - d0_px / 2.0, d0_px, d0_px))
                painter.setPen(QColor("#f59e0b"))
                painter.setFont(QFont("Segoe UI", 7))
                painter.drawText(int(cx - 15), int(cy + 3), "INFILL")
            else:
                # Clear Aperture
                painter.setBrush(QBrush(QColor("#090d16")))
                ot_str = spec.opening_type.value if hasattr(spec.opening_type, "value") else str(spec.opening_type)
                if ot_str == CellularOpeningType.CIRCULAR_CELLULAR or ot_str == "CIRCULAR_CELLULAR":
                    painter.setPen(QPen(QColor("#0ea5e9"), 1.5))
                    painter.drawEllipse(QPointF(cx, cy), d0_px / 2.0, d0_px / 2.0)
                elif ot_str == CellularOpeningType.HEXAGONAL_CASTELLATED or ot_str == "HEXAGONAL_CASTELLATED":
                    painter.setPen(QPen(QColor("#10b981"), 1.5))
                    r = d0_px / 2.0
                    poly = QPolygonF()
                    for k in range(6):
                        angle = math.radians(60 * k)
                        poly.append(QPointF(cx + r * math.cos(angle), cy + r * math.sin(angle)))
                    painter.drawPolygon(poly)
                else:
                    # Elongated oval
                    painter.setPen(QPen(QColor("#a855f7"), 1.5))
                    painter.drawRoundedRect(QRectF(cx - d0_px * 0.7, cy - d0_px / 2.0, d0_px * 1.4, d0_px), 8, 8)

        # Dimension Annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(ox, oy - 10, f"Span L = {res.length_mm:.0f} mm  ({spec.parent_profile_name})")
        painter.drawText(ox - 30, oy + bh / 2 + 4, f"H={res.expanded_depth_mm:.0f}")

        # Capacity Increase Callout Badge
        painter.setPen(QColor("#10b981"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(ox + bw - 220, oy + bh + 24, f"\u2191 Moment Cap: +{res.capacity_increase_pct:.0f}% | Stiffness: +{res.stiffness_increase_pct:.0f}%")


class CellularBeamDialog(QDialog):
    """
    Tekla Structures System Component S90 Cellular & Castellated Beam Dialog.
    """
    beam_applied = Signal(CellularBeamResult)

    def __init__(
        self,
        spec: Optional[CellularBeamSpec] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.spec = spec or CellularBeamSpec()
        self.result: Optional[CellularBeamResult] = None
        self.setWindowTitle(f"Cellular & Castellated Beam (Component S90) -- {self.spec.mark}")
        self.resize(780, 680)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._init_ui()
        self._refresh_beam()

    def _init_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', -apple-system, sans-serif;
                font-size: 12px;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
                color: #38bdf8;
            }
            QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QTextEdit {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 6px;
                font-family: 'Consolas', monospace;
                font-size: 11.5px;
            }
            QPushButton {
                background-color: #334155;
                color: #ffffff;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #475569;
            }
            QPushButton#btn_primary {
                background-color: #0284c7;
                border: none;
            }
            QPushButton#btn_primary:hover {
                background-color: #0369a1;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(14, 14, 14, 14)

        lbl_title = QLabel("\U0001f529 CASTELLATED & CELLULAR BEAM GENERATOR (TEKLA COMPONENT S90)")
        lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(lbl_title)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Tab 1: Profile & Openings
        tab_geom = QWidget()
        vbox_geom = QVBoxLayout(tab_geom)

        grp_parent = QGroupBox("Parent Section & Aperture Geometry")
        g1 = QHBoxLayout(grp_parent)

        v_mark = QVBoxLayout()
        v_mark.addWidget(QLabel("Beam Mark:"))
        self.txt_mark = QLineEdit(self.spec.mark)
        v_mark.addWidget(self.txt_mark)
        g1.addLayout(v_mark)

        v_par = QVBoxLayout()
        v_par.addWidget(QLabel("Parent Profile:"))
        self.cmb_parent = QComboBox()
        for prof in PARENT_BEAM_CATALOG.keys():
            self.cmb_parent.addItem(prof)
        self.cmb_parent.setCurrentText(self.spec.parent_profile_name)
        v_par.addWidget(self.cmb_parent)
        g1.addLayout(v_par)

        v_type = QVBoxLayout()
        v_type.addWidget(QLabel("Aperture Type:"))
        self.cmb_type = QComboBox()
        for ot in CellularOpeningType:
            self.cmb_type.addItem(ot.value.replace("_", " "), ot)
        v_type.addWidget(self.cmb_type)
        g1.addLayout(v_type)

        v_exp = QVBoxLayout()
        v_exp.addWidget(QLabel("Expansion Ratio:"))
        self.spn_exp = QDoubleSpinBox()
        self.spn_exp.setRange(1.20, 1.75)
        self.spn_exp.setSingleStep(0.05)
        self.spn_exp.setValue(self.spec.expansion_ratio)
        v_exp.addWidget(self.spn_exp)
        g1.addLayout(v_exp)

        vbox_geom.addWidget(grp_parent)

        # Spacing and Openings row
        grp_holes = QGroupBox("Aperture Pitch & Web Post Sizing")
        g2 = QHBoxLayout(grp_holes)

        v_d0 = QVBoxLayout()
        v_d0.addWidget(QLabel("Diameter D0 (mm):"))
        self.spn_d0 = QDoubleSpinBox()
        self.spn_d0.setRange(100.0, 1000.0)
        self.spn_d0.setValue(self.spec.opening_diameter_d0)
        self.spn_d0.setSingleStep(25.0)
        v_d0.addWidget(self.spn_d0)
        g2.addLayout(v_d0)

        v_s = QVBoxLayout()
        v_s.addWidget(QLabel("Pitch S (mm):"))
        self.spn_pitch = QDoubleSpinBox()
        self.spn_pitch.setRange(150.0, 1500.0)
        self.spn_pitch.setValue(self.spec.pitch_s)
        self.spn_pitch.setSingleStep(25.0)
        v_s.addWidget(self.spn_pitch)
        g2.addLayout(v_s)

        v_s0 = QVBoxLayout()
        v_s0.addWidget(QLabel("End Post S0 (mm):"))
        self.spn_s0 = QDoubleSpinBox()
        self.spn_s0.setRange(200.0, 2000.0)
        self.spn_s0.setValue(self.spec.end_post_s0)
        self.spn_s0.setSingleStep(50.0)
        v_s0.addWidget(self.spn_s0)
        g2.addLayout(v_s0)

        v_blank = QVBoxLayout()
        v_blank.addWidget(QLabel("Blanked End Cells:"))
        self.spn_blank = QSpinBox()
        self.spn_blank.setRange(0, 5)
        self.spn_blank.setValue(self.spec.num_blanked_end_holes)
        v_blank.addWidget(self.spn_blank)
        g2.addLayout(v_blank)

        vbox_geom.addWidget(grp_holes)

        # Live Canvas Preview
        self.preview_widget = CellularBeamPreviewWidget()
        vbox_geom.addWidget(self.preview_widget)

        self.tabs.addTab(tab_geom, "Geometry & Apertures")

        # Tab 2: SCI P355 Structural Verification
        tab_sci = QWidget()
        vbox_sci = QVBoxLayout(tab_sci)

        grp_loads = QGroupBox("Design Ultimate Forces (Eurocode 3 / SCI P355)")
        g3 = QHBoxLayout(grp_loads)

        v_ved = QVBoxLayout()
        v_ved.addWidget(QLabel("Shear Force V_Ed (kN):"))
        self.spn_ved = QDoubleSpinBox()
        self.spn_ved.setRange(10.0, 2000.0)
        self.spn_ved.setValue(self.spec.applied_shear_ved_kn)
        v_ved.addWidget(self.spn_ved)
        g3.addLayout(v_ved)

        v_med = QVBoxLayout()
        v_med.addWidget(QLabel("Bending Moment M_Ed (kNm):"))
        self.spn_med = QDoubleSpinBox()
        self.spn_med.setRange(10.0, 5000.0)
        self.spn_med.setValue(self.spec.applied_moment_med_knm)
        v_med.addWidget(self.spn_med)
        g3.addLayout(v_med)

        vbox_sci.addWidget(grp_loads)

        self.txt_report = QTextEdit()
        self.txt_report.setReadOnly(True)
        vbox_sci.addWidget(self.txt_report)

        self.tabs.addTab(tab_sci, "SCI P355 Structural Check")

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        self.lbl_status = QLabel()
        self.lbl_status.setStyleSheet("color: #10b981; font-weight: bold;")
        btn_layout.addWidget(self.lbl_status)
        btn_layout.addStretch()

        self.btn_apply = QPushButton("Apply / Update")
        self.btn_apply.setObjectName("btn_primary")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_layout.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        layout.addLayout(btn_layout)

        # Events
        self.cmb_parent.currentIndexChanged.connect(self._refresh_beam)
        self.cmb_type.currentIndexChanged.connect(self._refresh_beam)
        self.spn_exp.valueChanged.connect(self._refresh_beam)
        self.spn_d0.valueChanged.connect(self._refresh_beam)
        self.spn_pitch.valueChanged.connect(self._refresh_beam)
        self.spn_s0.valueChanged.connect(self._refresh_beam)
        self.spn_blank.valueChanged.connect(self._refresh_beam)
        self.spn_ved.valueChanged.connect(self._refresh_beam)
        self.spn_med.valueChanged.connect(self._refresh_beam)

    def _on_apply(self) -> None:
        self._refresh_beam()
        if self.result:
            self.beam_applied.emit(self.result)

    def _refresh_beam(self) -> None:
        self.spec.mark = self.txt_mark.text().strip() or "CB-1"
        self.spec.parent_profile_name = self.cmb_parent.currentText()
        self.spec.opening_type = self.cmb_type.currentData() or CellularOpeningType.CIRCULAR_CELLULAR
        self.spec.expansion_ratio = self.spn_exp.value()
        self.spec.opening_diameter_d0 = self.spn_d0.value()
        self.spec.pitch_s = self.spn_pitch.value()
        self.spec.end_post_s0 = self.spn_s0.value()
        self.spec.num_blanked_end_holes = self.spn_blank.value()
        self.spec.applied_shear_ved_kn = self.spn_ved.value()
        self.spec.applied_moment_med_knm = self.spn_med.value()

        res = CellularBeamEngine.calculate_cellular_beam(self.spec)
        self.result = res
        self.preview_widget.set_result(res)

        self.lbl_status.setText(
            f"Expanded Depth: {res.expanded_depth_mm:.0f} mm (Ratio: {res.actual_expansion_ratio:.2f}) | "
            f"Moment: +{res.capacity_increase_pct:.0f}% | Stiffness: +{res.stiffness_increase_pct:.0f}%"
        )

        ot_lbl = res.spec.opening_type.value if hasattr(res.spec.opening_type, "value") else str(res.spec.opening_type)
        rep_lines = [
            "==================================================================",
            " EUROCODE 3 / SCI P355 CELLULAR BEAM DESIGN VERIFICATION REPORT   ",
            "==================================================================",
            f" Beam Mark:               {res.spec.mark}",
            f" Parent Profile:          {res.spec.parent_profile_name} (Depth: {res.parent_depth_mm:.0f} mm)",
            f" Expanded Beam Depth:     {res.expanded_depth_mm:.0f} mm (Expansion factor: {res.actual_expansion_ratio:.2f})",
            f" Span Length:             {res.length_mm:.0f} mm",
            f" Apertures:               {len(res.openings)} cells ({ot_lbl}, D0={res.spec.opening_diameter_d0:.0f} mm)",
            f" Web Post Width (e):      {res.web_post_width_e_mm:.0f} mm",
            "------------------------------------------------------------------",
            " STRUCTURAL PERFORMANCE ENHANCEMENTS:",
            f" Parent Moment of Inertia:   Ixx = {res.parent_ixx_mm4:.2e} mm4",
            f" Expanded Moment of Inertia: Ixx = {res.expanded_ixx_mm4:.2e} mm4 (+{res.stiffness_increase_pct:.1f}%)",
            f" Parent Bending Capacity:    Mc,Rd = {res.parent_mc_rd_knm:.1f} kNm",
            f" Expanded Bending Capacity:  Mc,Rd = {res.expanded_mc_rd_knm:.1f} kNm (+{res.capacity_increase_pct:.1f}%)",
            "------------------------------------------------------------------",
            " SCI P355 CAPACITY UTILIZATION CHECKS:",
            f" Vierendeel Bending Ratio:   M_v,Ed / M_v,Rd = {res.vierendeel_bending_ratio:.2f}  "
            f"[{'PASS' if res.vierendeel_bending_ratio <= 1.0 else 'EXCEEDED'}]",
            f" Web Post Shear Ratio:       V_wp,Ed / V_wp,Rd = {res.web_post_shear_ratio:.2f}  "
            f"[{'PASS' if res.web_post_shear_ratio <= 1.0 else 'EXCEEDED'}]",
            f" Overall Design Status:      {'PASS -- Eurocode 3 / SCI P355 Compliant' if res.is_compliant else 'EXCEEDED'}",
            "=================================================================="
        ]
        self.txt_report.setPlainText("\n".join(rep_lines))
