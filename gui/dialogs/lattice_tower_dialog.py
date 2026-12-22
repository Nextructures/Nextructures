"""
gui/dialogs/lattice_tower_dialog.py

Tekla Structures Component S37 Steel Transmission Tower & Telecommunication Mast Dialog.
Provides real-time 2D face elevation & 3D isometric canvas preview, ASCE 10-15 / TIA-222-H
solidity ratio calculations, slenderness ratio verification, and angle member schedules.
"""

from __future__ import annotations
import os
import math
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QDoubleSpinBox, QSpinBox, QGroupBox, QWidget, QCheckBox, QMessageBox
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPolygonF
)

from core.lattice_tower import (
    TowerBracingType, TowerMemberRole, LatticeTowerParameters,
    LatticeTowerResult, LatticeTowerEngine
)


class LatticeTowerPreviewWidget(QWidget):
    """2D CAD canvas rendering the front elevation and 3D isometric view of the lattice tower."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(540, 320)
        self.result: Optional[LatticeTowerResult] = None

    def set_result(self, res: LatticeTowerResult) -> None:
        self.result = res
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#0f172a"))

        if not self.result or not self.result.members:
            painter.setPen(QColor("#64748b"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No Tower Geometry")
            return

        w = self.width()
        h = self.height()
        pad_x = 45.0
        pad_y = 40.0

        # View split: Left = Front Elevation (2D), Right = 3D Isometric View
        mid_x = w * 0.50

        # --- 1. Left View: Front Face 2D Elevation ---
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 20, f"FRONT ELEVATION: {self.result.bracing_type.value} (H = {self.result.total_height_mm/1000.0:.1f} m)")

        # Scale for 2D elevation
        avail_w_2d = mid_x - 2.0 * pad_x
        avail_h_2d = h - 2.0 * pad_y
        scale_2d = min(avail_w_2d / max(100.0, self.result.base_width_mm), avail_h_2d / max(100.0, self.result.total_height_mm))
        cx_2d = mid_x * 0.50
        base_y_2d = h - pad_y

        def to_2d(mx: float, mz: float) -> QPointF:
            sx = cx_2d + mx * scale_2d
            sy = base_y_2d - mz * scale_2d
            return QPointF(sx, sy)

        # Filter Face 0 members (Front face) and all legs
        face0_members = [m for m in self.result.members if m.face_idx == 0 or m.role == TowerMemberRole.CORNER_LEG]

        for m in face0_members:
            p1 = to_2d(m.start_pt[0], m.start_pt[2])
            p2 = to_2d(m.end_pt[0], m.end_pt[2])

            if m.role == TowerMemberRole.CORNER_LEG:
                painter.setPen(QPen(QColor("#0284c7"), 3.0))
            elif m.role == TowerMemberRole.HORIZONTAL_STRUT:
                painter.setPen(QPen(QColor("#38bdf8"), 2.0))
            else:
                painter.setPen(QPen(QColor("#c084fc"), 1.5))
            painter.drawLine(p1, p2)

        # Base and Top width dimension labels
        painter.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        p_bl = to_2d(-self.result.base_width_mm * 0.5, 0.0)
        p_br = to_2d(self.result.base_width_mm * 0.5, 0.0)
        painter.drawLine(QPointF(p_bl.x(), p_bl.y() + 15), QPointF(p_br.x(), p_br.y() + 15))
        painter.drawText(QRectF(p_bl.x(), p_bl.y() + 16, p_br.x() - p_bl.x(), 14), Qt.AlignmentFlag.AlignCenter, f"W_base = {self.result.base_width_mm:.0f} mm")

        # --- 2. Right View: 3D Isometric View ---
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(int(mid_x + 15), 20, "3D ISOMETRIC LATTICE FRAME")

        cx_3d = mid_x + (w - mid_x) * 0.50
        base_y_3d = h - pad_y

        # Isometric projection angles: 30 deg left, 30 deg right
        iso_scale = scale_2d * 0.95
        cos30 = math.cos(math.radians(30))
        sin30 = math.sin(math.radians(30))

        def to_iso(mx: float, my: float, mz: float) -> QPointF:
            sx = cx_3d + (mx * cos30 - my * cos30) * iso_scale
            sy = base_y_3d - (mz + (mx * sin30 + my * sin30) * 0.5) * iso_scale
            return QPointF(sx, sy)

        # Draw all tower members in 3D isometric
        for m in self.result.members:
            if m.role == TowerMemberRole.PLAN_DIAPHRAGM:
                continue  # skip internal diaphragms for visual clarity
            p1 = to_iso(m.start_pt[0], m.start_pt[1], m.start_pt[2])
            p2 = to_iso(m.end_pt[0], m.end_pt[1], m.end_pt[2])

            if m.role == TowerMemberRole.CORNER_LEG:
                painter.setPen(QPen(QColor("#0284c7"), 2.2))
            elif m.role == TowerMemberRole.HORIZONTAL_STRUT:
                painter.setPen(QPen(QColor("#38bdf8"), 1.2))
            else:
                painter.setPen(QPen(QColor(192, 132, 252, 140), 1.0))
            painter.drawLine(p1, p2)

        # Ground plane boundary
        g0 = to_iso(-self.result.base_width_mm * 0.5, -self.result.base_width_mm * 0.5, 0.0)
        g1 = to_iso(self.result.base_width_mm * 0.5, -self.result.base_width_mm * 0.5, 0.0)
        g2 = to_iso(self.result.base_width_mm * 0.5, self.result.base_width_mm * 0.5, 0.0)
        g3 = to_iso(-self.result.base_width_mm * 0.5, self.result.base_width_mm * 0.5, 0.0)
        painter.setPen(QPen(QColor("#334155"), 1.0, Qt.PenStyle.DashLine))
        painter.drawPolygon(QPolygonF([g0, g1, g2, g3]))


class LatticeTowerDialog(QDialog):
    """Tekla Structures Dialog for Component S37 Steel Transmission Tower & Mast."""

    tower_applied = Signal(object)

    def __init__(
        self,
        params: Optional[LatticeTowerParameters] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Steel Transmission Tower & Telecommunication Mast (Component S37)")
        self.resize(900, 680)
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 12px;
                font-weight: bold;
                color: #38bdf8;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 11px;
            }
            QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #1e293b;
                color: #ffffff;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 4px;
                font-size: 11px;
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
            QCheckBox {
                color: #cbd5e1;
                font-size: 11px;
            }
        """)

        self.params = params or LatticeTowerParameters()
        self.result: Optional[LatticeTowerResult] = None

        self._setup_ui()
        self._sync_from_params()
        self._recalculate()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        # 2D & 3D Preview Canvas
        self.preview_canvas = LatticeTowerPreviewWidget(self)
        self.preview_widget = self.preview_canvas
        main_layout.addWidget(self.preview_canvas)

        # Controls Layout
        ctrl_layout = QHBoxLayout()

        # --- Group 1: Tower Geometry ---
        grp_geom = QGroupBox("Tower Envelope & Panel Layout", self)
        lay_geom = QVBoxLayout(grp_geom)

        h_brc = QHBoxLayout()
        h_brc.addWidget(QLabel("Bracing Type:"))
        self.combo_bracing = QComboBox(self)
        self.combo_bracing.addItems([b.value for b in TowerBracingType])
        self.combo_bracing.setCurrentText(self.params.bracing_type.value)
        self.combo_bracing.currentIndexChanged.connect(self._recalculate)
        h_brc.addWidget(self.combo_bracing)
        lay_geom.addLayout(h_brc)

        h_h = QHBoxLayout()
        h_h.addWidget(QLabel("Total Height H (mm):"))
        self.spin_height = QDoubleSpinBox(self)
        self.spin_height.setRange(3000.0, 150000.0)
        self.spin_height.setValue(self.params.total_height_mm)
        self.spin_height.valueChanged.connect(self._recalculate)
        h_h.addWidget(self.spin_height)
        lay_geom.addLayout(h_h)

        h_wb = QHBoxLayout()
        h_wb.addWidget(QLabel("Base Width (mm):"))
        self.spin_wbase = QDoubleSpinBox(self)
        self.spin_wbase.setRange(500.0, 30000.0)
        self.spin_wbase.setValue(self.params.base_width_mm)
        self.spin_wbase.valueChanged.connect(self._recalculate)
        h_wb.addWidget(self.spin_wbase)
        lay_geom.addLayout(h_wb)

        h_wt = QHBoxLayout()
        h_wt.addWidget(QLabel("Top Width (mm):"))
        self.spin_wtop = QDoubleSpinBox(self)
        self.spin_wtop.setRange(300.0, 10000.0)
        self.spin_wtop.setValue(self.params.top_width_mm)
        self.spin_wtop.valueChanged.connect(self._recalculate)
        h_wt.addWidget(self.spin_wtop)
        lay_geom.addLayout(h_wt)

        h_bays = QHBoxLayout()
        h_bays.addWidget(QLabel("Number of Bays:"))
        self.spin_bays = QSpinBox(self)
        self.spin_bays.setRange(2, 25)
        self.spin_bays.setValue(self.params.num_bays)
        self.spin_bays.valueChanged.connect(self._recalculate)
        h_bays.addWidget(self.spin_bays)
        lay_geom.addLayout(h_bays)

        ctrl_layout.addWidget(grp_geom)

        # --- Group 2: Structural Angle Profiles ---
        grp_prof = QGroupBox("Angle Member Profiles", self)
        lay_prof = QVBoxLayout(grp_prof)

        angle_list = list(LatticeTowerEngine.ANGLE_CATALOG.keys())

        h_leg = QHBoxLayout()
        h_leg.addWidget(QLabel("Corner Leg:"))
        self.combo_leg = QComboBox(self)
        self.combo_leg.addItems(angle_list)
        self.combo_leg.setCurrentText(self.params.leg_profile)
        self.combo_leg.currentIndexChanged.connect(self._recalculate)
        h_leg.addWidget(self.combo_leg)
        lay_prof.addLayout(h_leg)

        h_horiz = QHBoxLayout()
        h_horiz.addWidget(QLabel("Horizontal Strut:"))
        self.combo_horiz = QComboBox(self)
        self.combo_horiz.addItems(angle_list)
        self.combo_horiz.setCurrentText(self.params.horizontal_profile)
        self.combo_horiz.currentIndexChanged.connect(self._recalculate)
        h_horiz.addWidget(self.combo_horiz)
        lay_prof.addLayout(h_horiz)

        h_diag = QHBoxLayout()
        h_diag.addWidget(QLabel("Bracing Diagonal:"))
        self.combo_diag = QComboBox(self)
        self.combo_diag.addItems(angle_list)
        self.combo_diag.setCurrentText(self.params.diagonal_profile)
        self.combo_diag.currentIndexChanged.connect(self._recalculate)
        h_diag.addWidget(self.combo_diag)
        lay_prof.addLayout(h_diag)

        self.chk_diaphragms = QCheckBox("Internal Plan Diaphragm Cross Ties", self)
        self.chk_diaphragms.setChecked(self.params.has_plan_diaphragms)
        self.chk_diaphragms.stateChanged.connect(self._recalculate)
        lay_prof.addWidget(self.chk_diaphragms)

        ctrl_layout.addWidget(grp_prof)
        main_layout.addLayout(ctrl_layout)

        # Engineering Status Banner
        self.lbl_status = QLabel(self)
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.lbl_status)

        # Bottom Bar
        bar = QHBoxLayout()
        self.lbl_caps = QLabel("Solidity: 0.0 | Cf: 0.0 | Leg Lam: 0 | Mass: 0 kg", self)
        self.lbl_caps.setStyleSheet("color: #38bdf8; font-weight: bold;")
        bar.addWidget(self.lbl_caps)
        bar.addStretch()

        btn_cancel = QPushButton("Close", self)
        btn_cancel.setStyleSheet("background-color: #475569;")
        btn_cancel.clicked.connect(self.reject)
        bar.addWidget(btn_cancel)

        btn_apply = QPushButton("Apply Lattice Tower", self)
        btn_apply.clicked.connect(self._on_apply)
        bar.addWidget(btn_apply)

        main_layout.addLayout(bar)

    def _sync_from_params(self) -> None:
        self.combo_bracing.setCurrentText(self.params.bracing_type.value)
        self.spin_height.setValue(self.params.total_height_mm)
        self.spin_wbase.setValue(self.params.base_width_mm)
        self.spin_wtop.setValue(self.params.top_width_mm)
        self.spin_bays.setValue(self.params.num_bays)
        self.combo_leg.setCurrentText(self.params.leg_profile)
        self.combo_horiz.setCurrentText(self.params.horizontal_profile)
        self.combo_diag.setCurrentText(self.params.diagonal_profile)
        self.chk_diaphragms.setChecked(self.params.has_plan_diaphragms)

    def _recalculate(self) -> None:
        brc_type = TowerBracingType(self.combo_bracing.currentText())

        self.params = LatticeTowerParameters(
            bracing_type=brc_type,
            base_width_mm=self.spin_wbase.value(),
            top_width_mm=self.spin_wtop.value(),
            total_height_mm=self.spin_height.value(),
            num_bays=self.spin_bays.value(),
            has_plan_diaphragms=self.chk_diaphragms.isChecked(),
            leg_profile=self.combo_leg.currentText(),
            horizontal_profile=self.combo_horiz.currentText(),
            diagonal_profile=self.combo_diag.currentText()
        )

        self.result = LatticeTowerEngine.generate(self.params)
        self.preview_canvas.set_result(self.result)

        self.lbl_caps.setText(
            f"Solidity \u03c6: {self.result.solidity_ratio:.3f} | "
            f"TIA-222-H Cf: {self.result.wind_force_coeff_cf:.2f} | "
            f"Max Leg \u03bb: {self.result.max_slenderness_leg:.1f} | "
            f"Total Mass: {self.result.total_weight_kg:.1f} kg"
        )

        if self.result.is_slenderness_compliant:
            self.lbl_status.setText(
                f"ASCE 10-15 / TIA-222-H STATUS: COMPLIANT (Leg \u03bb = {self.result.max_slenderness_leg:.1f} <= 150, Diag \u03bb = {self.result.max_slenderness_diagonal:.1f} <= 200)"
            )
            self.lbl_status.setStyleSheet("""
                background-color: #065f46;
                color: #34d399;
                font-weight: bold;
                font-size: 12px;
                padding: 8px;
                border-radius: 4px;
            """)
        else:
            self.lbl_status.setText(
                f"ASCE 10-15 STATUS: SLENDERNESS EXCEEDED (Leg \u03bb = {self.result.max_slenderness_leg:.1f} > 150 or Diag \u03bb = {self.result.max_slenderness_diagonal:.1f} > 200)"
            )
            self.lbl_status.setStyleSheet("""
                background-color: #991b1b;
                color: #f87171;
                font-weight: bold;
                font-size: 12px;
                padding: 8px;
                border-radius: 4px;
            """)

    def _on_apply(self) -> None:
        if self.result:
            self.tower_applied.emit(self.result)
        self.accept()
