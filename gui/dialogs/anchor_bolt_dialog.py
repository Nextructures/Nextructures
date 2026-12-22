"""
anchor_bolt_dialog.py

Tekla Structures Component 1047 Anchor Bolt Group & Template Layout Dialog.
Generates cast-in foundation anchor bolt cages (L-bolts, J-bolts, headed studs, threaded bars),
top positioning templates, leveling nuts, and grout clearance pads with EN 1992-4 / ACI 318
concrete breakout capacity checks.
"""

import os
import math
from typing import Optional, List, Dict, Any, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QDoubleSpinBox, QSpinBox, QCheckBox, QGroupBox, QWidget, QFileDialog,
    QMessageBox, QTabWidget, QSplitter
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPolygonF
)

from core.connections import AnchorBolt1047Connection


class AnchorBoltPreviewWidget(QWidget):
    """2D CAD canvas rendering the anchor bolt group in elevation and plan views."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(420, 260)
        self.bolt_type: str = "L_BOLT"
        self.bolt_diameter: float = 24.0
        self.num_x: int = 2
        self.num_y: int = 2
        self.spacing_x: float = 200.0
        self.spacing_y: float = 300.0
        self.embedment: float = 450.0
        self.hook_len: float = 100.0
        self.projection: float = 120.0
        self.grout_thk: float = 30.0
        self.has_template: bool = True
        self.template_thk: float = 8.0

    def set_parameters(
        self,
        bolt_type: str,
        diameter: float,
        nx: int,
        ny: int,
        sx: float,
        sy: float,
        embedment: float,
        hook_len: float,
        projection: float,
        grout: float,
        has_template: bool,
        template_thk: float
    ) -> None:
        self.bolt_type = bolt_type
        self.bolt_diameter = diameter
        self.num_x = max(1, nx)
        self.num_y = max(1, ny)
        self.spacing_x = sx
        self.spacing_y = sy
        self.embedment = embedment
        self.hook_len = hook_len
        self.projection = projection
        self.grout_thk = grout
        self.has_template = has_template
        self.template_thk = template_thk
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#0f172a"))

        w = self.width()
        h = self.height()

        # Split canvas: Left half Elevation, Right half Plan
        mid_x = w * 0.52

        # --- 1. Elevation View (Left) ---
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(15, 20, "ELEVATION (Z-X SECTION)")

        # Vertical coordinate mapping
        # Total vertical span: projection + grout + embedment
        total_vert = self.projection + self.grout_thk + self.embedment + 40.0
        scale_v = min(180.0 / max(1.0, total_vert), 0.35)

        base_y = 60.0 + self.projection * scale_v  # Grout top / base plate level
        conc_y = base_y + self.grout_thk * scale_v # Concrete top level
        bot_y = conc_y + self.embedment * scale_v  # Bottom of bolts

        elev_cx = mid_x * 0.5
        span_x_px = (self.num_x - 1) * self.spacing_x * scale_v

        # Draw concrete block boundary & hatching
        painter.setPen(QPen(QColor("#334155"), 1.0, Qt.PenStyle.DashLine))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(15, conc_y, mid_x - 30, bot_y - conc_y + 35.0))

        # Concrete top surface line
        painter.setPen(QPen(QColor("#64748b"), 1.5))
        painter.drawLine(QPointF(15, conc_y), QPointF(mid_x - 15, conc_y))
        painter.setFont(QFont("Segoe UI", 7))
        painter.drawText(20, int(conc_y - 3), "T.O.C. (Top of Concrete)")

        # Grout pad
        painter.setPen(QPen(QColor("#eab308"), 1.0))
        painter.setBrush(QBrush(QColor(234, 179, 8, 40)))
        painter.drawRect(QRectF(elev_cx - span_x_px / 2.0 - 25, base_y, span_x_px + 50, conc_y - base_y))

        # Top Positioning Template
        if self.has_template:
            painter.setPen(QPen(QColor("#38bdf8"), 1.5))
            painter.setBrush(QBrush(QColor("#0284c7")))
            thk_px = max(2.0, self.template_thk * scale_v)
            painter.drawRect(QRectF(elev_cx - span_x_px / 2.0 - 20, conc_y - thk_px, span_x_px + 40, thk_px))

        # Anchor Bolts in elevation
        painter.setPen(QPen(QColor("#f8fafc"), 2.0))
        bolt_start_x = elev_cx - span_x_px / 2.0
        for ix in range(self.num_x):
            bx = bolt_start_x + ix * self.spacing_x * scale_v
            # Vertical shaft
            top_pt = QPointF(bx, base_y - self.projection * scale_v)
            bot_pt = QPointF(bx, bot_y)
            painter.drawLine(top_pt, bot_pt)

            # Hook or Head
            if "L_BOLT" in self.bolt_type:
                hook_dir = 1.0 if ix >= self.num_x / 2.0 else -1.0
                hook_px = self.hook_len * scale_v * hook_dir
                painter.drawLine(bot_pt, QPointF(bx + hook_px, bot_y))
            elif "HEADED" in self.bolt_type or "THREADED" in self.bolt_type:
                # Bottom anchor washer plate
                painter.setPen(QPen(QColor("#fbbf24"), 3.0))
                painter.drawLine(QPointF(bx - 12, bot_y), QPointF(bx + 12, bot_y))
                painter.setPen(QPen(QColor("#f8fafc"), 2.0))

            # Leveling nut & top nuts
            painter.setPen(QPen(QColor("#e2e8f0"), 3.0))
            painter.drawPoint(QPointF(bx, (base_y + conc_y) / 2.0))
            painter.drawPoint(QPointF(bx, top_pt.y() + 6.0))
            painter.setPen(QPen(QColor("#f8fafc"), 2.0))

        # Elevation dimensions
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(int(mid_x - 75), int(conc_y + (bot_y - conc_y) / 2.0), f"hef={self.embedment:.0f}")
        painter.drawText(int(mid_x - 75), int(base_y - (self.projection * scale_v) / 2.0), f"p={self.projection:.0f}")

        # --- 2. Plan View (Right) ---
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(int(mid_x + 15), 20, f"PLAN TEMPLATE ({self.num_x}x{self.num_y} BOLTS)")

        plan_w = w - mid_x - 30.0
        plan_h = h - 60.0
        plan_cx = mid_x + plan_w / 2.0 + 15.0
        plan_cy = 30.0 + plan_h / 2.0

        scale_p = min(plan_w / max(1.0, (self.num_x - 1) * self.spacing_x + 160.0),
                      plan_h / max(1.0, (self.num_y - 1) * self.spacing_y + 160.0)) * 0.75

        tw_px = ((self.num_x - 1) * self.spacing_x + 120.0) * scale_p
        tl_px = ((self.num_y - 1) * self.spacing_y + 120.0) * scale_p

        # Template Plate Body
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        painter.setBrush(QBrush(QColor("#1e293b")))
        rect_template = QRectF(plan_cx - tw_px / 2.0, plan_cy - tl_px / 2.0, tw_px, tl_px)
        painter.drawRect(rect_template)

        # Centerlines
        painter.setPen(QPen(QColor("#334155"), 1.0, Qt.PenStyle.DashDotLine))
        painter.drawLine(QPointF(plan_cx, rect_template.top() - 10), QPointF(plan_cx, rect_template.bottom() + 10))
        painter.drawLine(QPointF(rect_template.left() - 10, plan_cy), QPointF(rect_template.right() + 10, plan_cy))

        # Bolt Holes in plan
        bolt_rad = max(3.0, (self.bolt_diameter / 2.0 + 2.0) * scale_p)
        start_px = plan_cx - (self.num_x - 1) * self.spacing_x * scale_p / 2.0
        start_py = plan_cy - (self.num_y - 1) * self.spacing_y * scale_p / 2.0

        for ix in range(self.num_x):
            bx = start_px + ix * self.spacing_x * scale_p
            for iy in range(self.num_y):
                by = start_py + iy * self.spacing_y * scale_p

                # Bolt hole
                painter.setPen(QPen(QColor("#f59e0b"), 1.5))
                painter.setBrush(QBrush(QColor("#0f172a")))
                painter.drawEllipse(QPointF(bx, by), bolt_rad, bolt_rad)

                # Center cross
                painter.setPen(QPen(QColor("#94a3b8"), 1.0))
                painter.drawLine(QPointF(bx - bolt_rad - 2, by), QPointF(bx + bolt_rad + 2, by))
                painter.drawLine(QPointF(bx, by - bolt_rad - 2), QPointF(bx, by + bolt_rad + 2))

        # Tie wire holes (4 corners)
        wire_rad = 2.0
        painter.setPen(QPen(QColor("#38bdf8"), 1.0))
        painter.setBrush(QBrush(QColor("#38bdf8")))
        for ox in (-tw_px / 2.0 + 10, tw_px / 2.0 - 10):
            for oy in (-tl_px / 2.0 + 10, tl_px / 2.0 - 10):
                painter.drawEllipse(QPointF(plan_cx + ox, plan_cy + oy), wire_rad, wire_rad)


class AnchorBoltCageDialog(QDialog):
    """Tekla Structures Dialog for Component 1047 Anchor Bolt Group."""

    anchor_applied = Signal(dict)

    def __init__(
        self,
        anchor_data: Optional[Dict[str, Any]] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Anchor Bolt Group (Component 1047)")
        self.resize(800, 600)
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

        self.anchor_data = anchor_data or {}
        self.connection: Optional[AnchorBolt1047Connection] = None

        self._setup_ui()
        self._recalculate()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        # 2D CAD Preview Canvas
        self.preview_canvas = AnchorBoltPreviewWidget(self)
        main_layout.addWidget(self.preview_canvas)

        # Controls Layout
        ctrl_layout = QHBoxLayout()

        # --- Group 1: Bolt Specification ---
        grp_bolt = QGroupBox("Anchor Bolt Spec", self)
        lay_bolt = QVBoxLayout(grp_bolt)

        h_type = QHBoxLayout()
        h_type.addWidget(QLabel("Type:"))
        self.combo_type = QComboBox(self)
        self.combo_type.addItems(["L_BOLT (Hooked)", "J_BOLT (Curved)", "HEADED_STUD", "THREADED_ROD (Double Nut)"])
        self.combo_type.currentIndexChanged.connect(self._recalculate)
        h_type.addWidget(self.combo_type)
        lay_bolt.addLayout(h_type)

        h_dia = QHBoxLayout()
        h_dia.addWidget(QLabel("Size:"))
        self.combo_size = QComboBox(self)
        self.combo_size.addItems(["M16", "M20", "M24", "M27", "M30", "M36", "M42"])
        self.combo_size.setCurrentText("M24")
        self.combo_size.currentIndexChanged.connect(self._recalculate)
        h_dia.addWidget(self.combo_size)

        h_dia.addWidget(QLabel("Grade:"))
        self.combo_grade = QComboBox(self)
        self.combo_grade.addItems(["8.8", "4.6", "A325", "A36"])
        self.combo_grade.currentIndexChanged.connect(self._recalculate)
        h_dia.addWidget(self.combo_grade)
        lay_bolt.addLayout(h_dia)

        h_grid = QHBoxLayout()
        h_grid.addWidget(QLabel("Count X:"))
        self.spin_nx = QSpinBox(self)
        self.spin_nx.setRange(1, 10)
        self.spin_nx.setValue(2)
        self.spin_nx.valueChanged.connect(self._recalculate)
        h_grid.addWidget(self.spin_nx)

        h_grid.addWidget(QLabel("Count Y:"))
        self.spin_ny = QSpinBox(self)
        self.spin_ny.setRange(1, 10)
        self.spin_ny.setValue(2)
        self.spin_ny.valueChanged.connect(self._recalculate)
        h_grid.addWidget(self.spin_ny)
        lay_bolt.addLayout(h_grid)

        h_sp = QHBoxLayout()
        h_sp.addWidget(QLabel("Spacing X:"))
        self.spin_sx = QDoubleSpinBox(self)
        self.spin_sx.setRange(50.0, 2000.0)
        self.spin_sx.setValue(200.0)
        self.spin_sx.valueChanged.connect(self._recalculate)
        h_sp.addWidget(self.spin_sx)

        h_sp.addWidget(QLabel("Spacing Y:"))
        self.spin_sy = QDoubleSpinBox(self)
        self.spin_sy.setRange(50.0, 2000.0)
        self.spin_sy.setValue(300.0)
        self.spin_sy.valueChanged.connect(self._recalculate)
        h_sp.addWidget(self.spin_sy)
        lay_bolt.addLayout(h_sp)

        ctrl_layout.addWidget(grp_bolt)

        # --- Group 2: Embedment & Geometry ---
        grp_embed = QGroupBox("Embedment & Pad", self)
        lay_embed = QVBoxLayout(grp_embed)

        h_hef = QHBoxLayout()
        h_hef.addWidget(QLabel("Embedment hef (mm):"))
        self.spin_hef = QDoubleSpinBox(self)
        self.spin_hef.setRange(100.0, 3000.0)
        self.spin_hef.setValue(450.0)
        self.spin_hef.valueChanged.connect(self._recalculate)
        h_hef.addWidget(self.spin_hef)
        lay_embed.addLayout(h_hef)

        h_hook = QHBoxLayout()
        h_hook.addWidget(QLabel("Hook Length lh (mm):"))
        self.spin_hook = QDoubleSpinBox(self)
        self.spin_hook.setRange(0.0, 500.0)
        self.spin_hook.setValue(100.0)
        self.spin_hook.valueChanged.connect(self._recalculate)
        h_hook.addWidget(self.spin_hook)
        lay_embed.addLayout(h_hook)

        h_proj = QHBoxLayout()
        h_proj.addWidget(QLabel("Projection p (mm):"))
        self.spin_proj = QDoubleSpinBox(self)
        self.spin_proj.setRange(50.0, 500.0)
        self.spin_proj.setValue(120.0)
        self.spin_proj.valueChanged.connect(self._recalculate)
        h_proj.addWidget(self.spin_proj)
        lay_embed.addLayout(h_proj)

        h_grout = QHBoxLayout()
        h_grout.addWidget(QLabel("Grout Pad tg (mm):"))
        self.spin_grout = QDoubleSpinBox(self)
        self.spin_grout.setRange(0.0, 150.0)
        self.spin_grout.setValue(30.0)
        self.spin_grout.valueChanged.connect(self._recalculate)
        h_grout.addWidget(self.spin_grout)
        lay_embed.addLayout(h_grout)

        ctrl_layout.addWidget(grp_embed)

        # --- Group 3: Positioning Template ---
        grp_tmpl = QGroupBox("Positioning Template", self)
        lay_tmpl = QVBoxLayout(grp_tmpl)

        self.chk_template = QCheckBox("Generate Top Template Plate", self)
        self.chk_template.setChecked(True)
        self.chk_template.stateChanged.connect(self._recalculate)
        lay_tmpl.addWidget(self.chk_template)

        h_mat = QHBoxLayout()
        h_mat.addWidget(QLabel("Material:"))
        self.combo_tmpl_mat = QComboBox(self)
        self.combo_tmpl_mat.addItems(["STEEL (S275JR)", "WOOD (18mm Plywood)"])
        self.combo_tmpl_mat.currentIndexChanged.connect(self._recalculate)
        h_mat.addWidget(self.combo_tmpl_mat)
        lay_tmpl.addLayout(h_mat)

        h_thk = QHBoxLayout()
        h_thk.addWidget(QLabel("Thickness (mm):"))
        self.spin_tmpl_thk = QDoubleSpinBox(self)
        self.spin_tmpl_thk.setRange(2.0, 30.0)
        self.spin_tmpl_thk.setValue(8.0)
        self.spin_tmpl_thk.valueChanged.connect(self._recalculate)
        h_thk.addWidget(self.spin_tmpl_thk)
        lay_tmpl.addLayout(h_thk)

        ctrl_layout.addWidget(grp_tmpl)

        main_layout.addLayout(ctrl_layout)

        # KPI Capacity Banner
        self.lbl_capacity = QLabel("Tension: 0 kN | Concrete Breakout: 0 kN | Weight: 0 kg", self)
        self.lbl_capacity.setStyleSheet("""
            background-color: #1e293b;
            color: #38bdf8;
            font-weight: bold;
            font-size: 12px;
            padding: 8px;
            border-radius: 4px;
        """)
        main_layout.addWidget(self.lbl_capacity)

        # Bottom Action Bar
        bar = QHBoxLayout()
        bar.addStretch()

        btn_cancel = QPushButton("Close", self)
        btn_cancel.setStyleSheet("background-color: #475569;")
        btn_cancel.clicked.connect(self.reject)
        bar.addWidget(btn_cancel)

        btn_apply = QPushButton("Apply Anchor Bolt Cage", self)
        btn_apply.clicked.connect(self._on_apply)
        bar.addWidget(btn_apply)

        main_layout.addLayout(bar)

    def _recalculate(self) -> None:
        dia_str = self.combo_size.currentText()
        dia = float(dia_str.replace("M", ""))
        btype = "L_BOLT" if "L_BOLT" in self.combo_type.currentText() else (
            "J_BOLT" if "J_BOLT" in self.combo_type.currentText() else (
                "HEADED_STUD" if "HEADED" in self.combo_type.currentText() else "THREADED_ROD"
            )
        )
        nx = self.spin_nx.value()
        ny = self.spin_ny.value()
        sx = self.spin_sx.value()
        sy = self.spin_sy.value()
        hef = self.spin_hef.value()
        hook = self.spin_hook.value()
        proj = self.spin_proj.value()
        grout = self.spin_grout.value()
        has_tmpl = self.chk_template.isChecked()
        tmpl_thk = self.spin_tmpl_thk.value()
        grade = self.combo_grade.currentText()

        self.connection = AnchorBolt1047Connection(
            bolt_type=btype,
            bolt_diameter=dia,
            bolt_grade=grade,
            num_bolts_x=nx,
            num_bolts_y=ny,
            spacing_x=sx,
            spacing_y=sy,
            embedment_depth=hef,
            hook_length=hook,
            projection=proj,
            grout_thickness=grout,
            has_template=has_tmpl,
            template_type="STEEL" if "STEEL" in self.combo_tmpl_mat.currentText() else "WOOD",
            template_thickness=tmpl_thk,
            fck_concrete=30.0
        )

        self.preview_canvas.set_parameters(
            bolt_type=btype,
            diameter=dia,
            nx=nx,
            ny=ny,
            sx=sx,
            sy=sy,
            embedment=hef,
            hook_len=hook,
            projection=proj,
            grout=grout,
            has_template=has_tmpl,
            template_thk=tmpl_thk
        )

        cap = self.connection.capacity_report
        self.lbl_capacity.setText(
            f"EN 1992-4 Tension Capacity: {cap['design_tension_kn']:.1f} kN "
            f"(Steel: {cap['steel_tension_kn']:.1f} kN | Cone Breakout: {cap['concrete_breakout_kn']:.1f} kN) | "
            f"Total Weight: {cap['total_weight_kg']:.1f} kg"
        )

    def _on_apply(self) -> None:
        if self.connection:
            self.anchor_applied.emit({
                "macro": 1047,
                "bolts": self.connection.bolts_data,
                "plates": self.connection.plates,
                "capacity": self.connection.capacity_report
            })
        self.accept()
