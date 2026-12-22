"""
gui/dialogs/rebar_coupler_dialog.py

Tekla Structures Component 79 Rebar Couplers, Mechanical Splices & End Anchor Heads Dialog.
Provides real-time 2D CAD longitudinal section preview, ISO 15835-1 / ACI 318-19 Type 1 & 2
capacity checks, slip verification, and BBS rebar threading data.
"""

from __future__ import annotations
import os
import math
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QDoubleSpinBox, QSpinBox, QGroupBox, QWidget, QMessageBox
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPolygonF
)

from core.rebar_coupler import (
    CouplerType, SeismicCategory, COUPLER_CATALOG,
    RebarCouplerParameters, RebarCouplerResult, RebarCouplerEngine
)


class RebarCouplerPreviewWidget(QWidget):
    """2D CAD canvas rendering the longitudinal cross-section of the rebar coupler."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(580, 240)
        self.result: Optional[RebarCouplerResult] = None

    def set_result(self, res: RebarCouplerResult) -> None:
        self.result = res
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#0f172a"))

        if not self.result:
            painter.setPen(QColor("#64748b"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No Coupler Selected")
            return

        w = self.width()
        h = self.height()
        cx = w * 0.5
        cy = h * 0.52

        # Scale factor: fit coupler length ~ 300px
        c_len = max(50.0, self.result.sleeve_length_mm)
        c_dia = max(20.0, self.result.outer_diameter_mm)
        scale = min(300.0 / c_len, 100.0 / c_dia)

        slv_w = c_len * scale
        slv_h = c_dia * scale
        spec = RebarCouplerEngine.get_spec(self.result.bar_size)
        bar_h = spec.bar_dia_mm * scale
        eng_w = self.result.engagement_length_mm * scale

        # Title
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, f"SECTION VIEW: {self.result.coupler_type.value} ({self.result.bar_size}) | Outer Dia = {self.result.outer_diameter_mm:.0f} mm, Len = {self.result.sleeve_length_mm:.0f} mm")

        # 1. Draw Rebars (Left and Right)
        rebar_len = 130.0
        painter.setBrush(QBrush(QColor("#334155")))
        painter.setPen(QPen(QColor("#94a3b8"), 1.5))

        # Left rebar
        painter.drawRect(QRectF(cx - eng_w - rebar_len, cy - bar_h * 0.5, rebar_len + eng_w, bar_h))
        # Right rebar
        painter.drawRect(QRectF(cx, cy - bar_h * 0.5, rebar_len + eng_w, bar_h))

        # Rebar ribbed surface markings
        painter.setPen(QPen(QColor("#475569"), 1.0))
        for rx in range(int(cx - eng_w - rebar_len), int(cx - eng_w), 12):
            painter.drawLine(rx, int(cy - bar_h * 0.5), rx + 4, int(cy + bar_h * 0.5))
        for rx in range(int(cx + eng_w), int(cx + eng_w + rebar_len), 12):
            painter.drawLine(rx, int(cy - bar_h * 0.5), rx + 4, int(cy + bar_h * 0.5))

        # 2. Draw Coupler Sleeve Body
        # Coupler outer shell (gold/amber)
        painter.setBrush(QBrush(QColor("#d97706")))
        painter.setPen(QPen(QColor("#fbbf24"), 2.0))
        painter.drawRoundedRect(QRectF(cx - slv_w * 0.5, cy - slv_h * 0.5, slv_w, slv_h), 4.0, 4.0)

        # Coupler interior bore (cross-hatched)
        painter.setBrush(QBrush(QColor(15, 23, 42, 200)))
        painter.setPen(QPen(QColor("#f59e0b"), 1.0, Qt.PenStyle.DashLine))
        painter.drawRect(QRectF(cx - slv_w * 0.5 + 4.0, cy - bar_h * 0.55, slv_w - 8.0, bar_h * 1.1))

        # Center Internal Stop / Partition
        painter.setBrush(QBrush(QColor("#f59e0b")))
        painter.drawRect(QRectF(cx - 3.0, cy - slv_h * 0.5, 6.0, slv_h))

        # 3. For End Anchor Head: draw large circular terminator plate on right
        if self.result.coupler_type == CouplerType.END_ANCHOR_HEAD:
            head_h = slv_h * 1.6
            head_w = max(15.0, slv_w * 0.35)
            painter.setBrush(QBrush(QColor("#b45309")))
            painter.setPen(QPen(QColor("#fde047"), 2.5))
            painter.drawRoundedRect(QRectF(cx + slv_w * 0.5, cy - head_h * 0.5, head_w, head_h), 4.0, 4.0)
            painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            painter.setPen(QColor("#ffffff"))
            painter.drawText(int(cx + slv_w * 0.5 + 4), int(cy + 3), "HEAD")

        # 4. Dimension Callouts
        painter.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))

        # Outer diameter dimension (vertical)
        dim_x = cx + slv_w * 0.5 + (35.0 if self.result.coupler_type != CouplerType.END_ANCHOR_HEAD else 55.0)
        painter.drawLine(QPointF(dim_x, cy - slv_h * 0.5), QPointF(dim_x, cy + slv_h * 0.5))
        painter.drawLine(QPointF(dim_x - 3, cy - slv_h * 0.5), QPointF(dim_x + 3, cy - slv_h * 0.5))
        painter.drawLine(QPointF(dim_x - 3, cy + slv_h * 0.5), QPointF(dim_x + 3, cy + slv_h * 0.5))
        painter.drawText(int(dim_x + 6), int(cy + 4), f"OD = {self.result.outer_diameter_mm:.0f} mm")

        # Length dimension (horizontal)
        dim_y = cy + slv_h * 0.5 + 24.0
        painter.drawLine(QPointF(cx - slv_w * 0.5, dim_y), QPointF(cx + slv_w * 0.5, dim_y))
        painter.drawLine(QPointF(cx - slv_w * 0.5, dim_y - 3), QPointF(cx - slv_w * 0.5, dim_y + 3))
        painter.drawLine(QPointF(cx + slv_w * 0.5, dim_y - 3), QPointF(cx + slv_w * 0.5, dim_y + 3))
        painter.drawText(QRectF(cx - slv_w * 0.5, dim_y + 2, slv_w, 14), Qt.AlignmentFlag.AlignCenter, f"L = {self.result.sleeve_length_mm:.0f} mm")

        # Thread engagement callout
        painter.setPen(QColor("#a855f7"))
        painter.drawText(15, h - 15, f"Thread Engagement: {self.result.engagement_length_mm:.0f} mm | Service Slip: {self.result.slip_under_service_load_mm:.3f} mm (Limit: 0.10 mm)")


class RebarCouplerDialog(QDialog):
    """Tekla Structures Dialog for Component 79 Rebar Couplers & Mechanical Splices."""

    coupler_applied = Signal(object)

    def __init__(
        self,
        params: Optional[RebarCouplerParameters] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Rebar Couplers & Mechanical Splices (Component 79)")
        self.resize(860, 600)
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
        """)

        self.params = params or RebarCouplerParameters()
        self.result: Optional[RebarCouplerResult] = None

        self._setup_ui()
        self._sync_from_params()
        self._recalculate()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        # 2D CAD Preview Canvas
        self.preview_canvas = RebarCouplerPreviewWidget(self)
        self.preview_widget = self.preview_canvas
        main_layout.addWidget(self.preview_canvas)

        # Controls Layout
        ctrl_layout = QHBoxLayout()

        # --- Group 1: Coupler Type & Rebar Size ---
        grp_spec = QGroupBox("Splice & Rebar Specification", self)
        lay_spec = QVBoxLayout(grp_spec)

        h_type = QHBoxLayout()
        h_type.addWidget(QLabel("Coupler Type:"))
        self.combo_type = QComboBox(self)
        self.combo_type.addItems([t.value for t in CouplerType])
        self.combo_type.setCurrentText(self.params.coupler_type.value)
        self.combo_type.currentIndexChanged.connect(self._recalculate)
        h_type.addWidget(self.combo_type)
        lay_spec.addLayout(h_type)

        h_bar = QHBoxLayout()
        h_bar.addWidget(QLabel("Primary Bar Size:"))
        self.combo_bar = QComboBox(self)
        self.combo_bar.addItems(list(COUPLER_CATALOG.keys()))
        self.combo_bar.setCurrentText(self.params.bar_size_primary)
        self.combo_bar.currentIndexChanged.connect(self._recalculate)
        h_bar.addWidget(self.combo_bar)
        lay_spec.addLayout(h_bar)

        h_seis = QHBoxLayout()
        h_seis.addWidget(QLabel("Seismic Category:"))
        self.combo_seis = QComboBox(self)
        self.combo_seis.addItems([s.value for s in SeismicCategory])
        self.combo_seis.setCurrentText(self.params.seismic_category.value)
        self.combo_seis.currentIndexChanged.connect(self._recalculate)
        h_seis.addWidget(self.combo_seis)
        lay_spec.addLayout(h_seis)

        h_grd = QHBoxLayout()
        h_grd.addWidget(QLabel("Rebar Grade:"))
        self.combo_grade = QComboBox(self)
        self.combo_grade.addItems(["B500B", "B500C", "Grade 60", "Grade 75"])
        self.combo_grade.setCurrentText(self.params.rebar_grade)
        self.combo_grade.currentIndexChanged.connect(self._recalculate)
        h_grd.addWidget(self.combo_grade)
        lay_spec.addLayout(h_grd)

        ctrl_layout.addWidget(grp_spec)

        # --- Group 2: Design Loads & Concrete ---
        grp_load = QGroupBox("Design Loads & Material", self)
        lay_load = QVBoxLayout(grp_load)

        h_ned = QHBoxLayout()
        h_ned.addWidget(QLabel("Design Tension N_Ed (kN):"))
        self.spin_ned = QDoubleSpinBox(self)
        self.spin_ned.setRange(10.0, 2000.0)
        self.spin_ned.setValue(self.params.design_tension_kn)
        self.spin_ned.valueChanged.connect(self._recalculate)
        h_ned.addWidget(self.spin_ned)
        lay_load.addLayout(h_ned)

        h_fck = QHBoxLayout()
        h_fck.addWidget(QLabel("Concrete f_ck (MPa):"))
        self.spin_fck = QDoubleSpinBox(self)
        self.spin_fck.setRange(20.0, 90.0)
        self.spin_fck.setValue(self.params.concrete_fck)
        self.spin_fck.valueChanged.connect(self._recalculate)
        h_fck.addWidget(self.spin_fck)
        lay_load.addLayout(h_fck)

        h_stagger = QHBoxLayout()
        h_stagger.addWidget(QLabel("Stagger Offset (mm):"))
        self.spin_stagger = QDoubleSpinBox(self)
        self.spin_stagger.setRange(300.0, 2000.0)
        self.spin_stagger.setValue(self.params.stagger_offset_mm)
        self.spin_stagger.valueChanged.connect(self._recalculate)
        h_stagger.addWidget(self.spin_stagger)
        lay_load.addLayout(h_stagger)

        ctrl_layout.addWidget(grp_load)

        # --- Group 3: Continuous Bar Splitting Utility ---
        grp_split = QGroupBox("Continuous Bar Stock Splitting", self)
        lay_split = QVBoxLayout(grp_split)

        h_blen = QHBoxLayout()
        h_blen.addWidget(QLabel("Total Run (mm):"))
        self.spin_run_len = QDoubleSpinBox(self)
        self.spin_run_len.setRange(2000.0, 100000.0)
        self.spin_run_len.setValue(24000.0)
        h_blen.addWidget(self.spin_run_len)
        lay_split.addLayout(h_blen)

        h_stock = QHBoxLayout()
        h_stock.addWidget(QLabel("Stock Mill Len (mm):"))
        self.spin_stock = QDoubleSpinBox(self)
        self.spin_stock.setRange(6000.0, 18000.0)
        self.spin_stock.setValue(12000.0)
        h_stock.addWidget(self.spin_stock)
        lay_split.addLayout(h_stock)

        btn_split = QPushButton("Calculate Coupler Stagger", self)
        btn_split.setStyleSheet("background-color: #334155;")
        btn_split.clicked.connect(self._on_calc_split)
        lay_split.addWidget(btn_split)

        ctrl_layout.addWidget(grp_split)
        main_layout.addLayout(ctrl_layout)

        # Engineering Status Banner
        self.lbl_status = QLabel(self)
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.lbl_status)

        # Bottom Bar
        bar = QHBoxLayout()
        self.lbl_caps = QLabel("Yield: 0 kN | Req Cap: 0 kN | Gov Cap: 0 kN", self)
        self.lbl_caps.setStyleSheet("color: #38bdf8; font-weight: bold;")
        bar.addWidget(self.lbl_caps)
        bar.addStretch()

        btn_cancel = QPushButton("Close", self)
        btn_cancel.setStyleSheet("background-color: #475569;")
        btn_cancel.clicked.connect(self.reject)
        bar.addWidget(btn_cancel)

        btn_apply = QPushButton("Apply Rebar Coupler", self)
        btn_apply.clicked.connect(self._on_apply)
        bar.addWidget(btn_apply)

        main_layout.addLayout(bar)

    def _sync_from_params(self) -> None:
        self.combo_type.setCurrentText(self.params.coupler_type.value)
        self.combo_bar.setCurrentText(self.params.bar_size_primary)
        self.combo_seis.setCurrentText(self.params.seismic_category.value)
        self.combo_grade.setCurrentText(self.params.rebar_grade)
        self.spin_ned.setValue(self.params.design_tension_kn)
        self.spin_fck.setValue(self.params.concrete_fck)
        self.spin_stagger.setValue(self.params.stagger_offset_mm)

    def _recalculate(self) -> None:
        c_type = CouplerType(self.combo_type.currentText())
        s_cat = SeismicCategory(self.combo_seis.currentText())
        fy = 500.0 if "500" in self.combo_grade.currentText() else (420.0 if "60" in self.combo_grade.currentText() else 520.0)

        self.params = RebarCouplerParameters(
            coupler_type=c_type,
            bar_size_primary=self.combo_bar.currentText(),
            rebar_grade=self.combo_grade.currentText(),
            yield_strength_mpa=fy,
            seismic_category=s_cat,
            design_tension_kn=self.spin_ned.value(),
            concrete_fck=self.spin_fck.value(),
            stagger_offset_mm=self.spin_stagger.value()
        )

        self.result = RebarCouplerEngine.calculate(self.params)
        self.preview_canvas.set_result(self.result)

        self.lbl_caps.setText(
            f"Bar Yield Fy: {self.result.yield_force_kn:.1f} kN | "
            f"Req Seismic: {self.result.required_capacity_kn:.1f} kN | "
            f"Gov Cap: {self.result.governing_capacity_kn:.1f} kN"
        )

        if self.result.is_safe:
            self.lbl_status.setText(
                f"ISO 15835 / ACI 318 {self.result.bbs_data['seismic_class']} QUALIFIED: SAFE (Utilization = {self.result.utilization:.2f} <= 1.0, Slip = {self.result.slip_under_service_load_mm:.3f} mm)"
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
                f"ISO 15835 / ACI 318 DEFICIENT: OVERUTILIZED (Utilization = {self.result.utilization:.2f} > 1.0)"
            )
            self.lbl_status.setStyleSheet("""
                background-color: #991b1b;
                color: #f87171;
                font-weight: bold;
                font-size: 12px;
                padding: 8px;
                border-radius: 4px;
            """)

    def _on_calc_split(self) -> None:
        total_len = self.spin_run_len.value()
        stock_len = self.spin_stock.value()
        stagger = self.spin_stagger.value()

        segs = RebarCouplerEngine.split_continuous_rebar(total_len, stock_len, stagger)
        n_couplers = sum(1 for s in segs if s["has_coupler"])
        lines = [f"Total continuous run: {total_len:.0f} mm", f"Stock delivery length: {stock_len:.0f} mm", f"Couplers required: {n_couplers}", ""]
        for s in segs:
            lines.append(f"Segment #{s['segment_index']}: {s['length_mm']:.0f} mm (Z: {s['z_start_mm']:.0f} to {s['z_end_mm']:.0f} mm)" + (" -> Coupler at top" if s["has_coupler"] else ""))
        QMessageBox.information(self, "Rebar Coupler Stagger Layout", "\n".join(lines))

    def _on_apply(self) -> None:
        if self.result:
            self.coupler_applied.emit(self.result)
        self.accept()
