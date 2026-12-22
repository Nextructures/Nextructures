"""
gui/dialogs/sandwich_wall_dialog.py

Tekla Structures Precast Concrete Sandwich Wall Panel Dialog (Component 57/77).
Allows parametric configuration of 3-layer insulated precast panels:
- Structural inner leaf, rigid insulation core, architectural outer facade leaf
- Drip grooves, chamfers, and window/door openings
- Tie connectors (Peikko SPA truss / Thermomass GFRP)
- Lifting clutch anchors and concrete cone breakout safety check per VDI/BV-BS 6205.
"""

from __future__ import annotations
import math
import os
from typing import Dict, Any, List, Optional, Tuple

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QDoubleSpinBox, QSpinBox, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QTabWidget, QWidget, QCheckBox, QGroupBox
)
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont

from core.sandwich_wall import (
    SandwichWallEngine, SandwichWallSpec, SandwichWallResult,
    InsulationType, ConnectorTieType, LiftingAnchorType, WallOpening
)


class SandwichWallPreviewWidget(QWidget):
    """
    Live 2D multi-layer elevation and cross-section schematic for sandwich wall panels.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.result: Optional[SandwichWallResult] = None

    def set_result(self, result: SandwichWallResult) -> None:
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
            painter.drawText(0, 0, w, h, Qt.AlignmentFlag.AlignCenter, "No Sandwich Panel Specified")
            return

        spec = self.result.spec
        res = self.result

        # Split canvas into Left: Front Elevation, Right: Cross-Section
        w_elev = int(w * 0.65)
        w_sect = w - w_elev

        # 1. Front Elevation
        margin = 35.0
        avail_w = w_elev - 2 * margin
        avail_h = h - 2 * margin

        scale = min(avail_w / max(1.0, spec.length), avail_h / max(1.0, spec.height))
        pw = spec.length * scale
        ph = spec.height * scale
        ox = margin + (avail_w - pw) / 2.0
        oy = (h - margin) - (avail_h - ph) / 2.0

        # Elevation outline (Outer Leaf)
        rect_elev = QRectF(ox, oy - ph, pw, ph)
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(rect_elev)

        # Draw Openings
        for op in spec.openings:
            op_x = ox + op.x_offset * scale
            op_y = oy - (op.z_offset + op.height) * scale
            op_w = op.width * scale
            op_h = op.height * scale
            painter.setPen(QPen(QColor("#f59e0b"), 1.5, Qt.PenStyle.DashLine))
            painter.setBrush(QBrush(QColor("#0f172a")))
            painter.drawRect(QRectF(op_x, op_y, op_w, op_h))
            painter.setPen(QColor("#f59e0b"))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(int(op_x + 4), int(op_y + 14), op.name)

        # Draw Lifting Anchors at top edge
        for anc in res.lifting_anchors:
            pos = anc["pos"]
            ax = ox + pos[0] * scale
            ay = oy - ph
            painter.setPen(QPen(QColor("#ef4444"), 2))
            painter.setBrush(QBrush(QColor("#f87171")))
            painter.drawEllipse(QPointF(ax, ay), 5, 5)
            # Anchor loop
            painter.drawLine(ax, ay, ax, ay - 14)
            painter.drawArc(ax - 5, ay - 19, 10, 10, 0, 180 * 16)

        # CoG Crosshair
        cx, cy, cz = res.cog
        cog_x = ox + cx * scale
        cog_y = oy - cz * scale
        painter.setPen(QPen(QColor("#ec4899"), 2))
        painter.setBrush(QBrush(QColor(236, 72, 153, 60)))
        painter.drawEllipse(QPointF(cog_x, cog_y), 7, 7)
        painter.drawLine(cog_x - 10, cog_y, cog_x + 10, cog_y)
        painter.drawLine(cog_x, cog_y - 10, cog_x, cog_y + 10)
        painter.setPen(QColor("#ec4899"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(cog_x + 10, cog_y + 3, f"[BALANCE] CoG ({cx:.0f}, {cz:.0f})")

        # Elevation Labels
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(ox, oy + 20, f"L = {spec.length:.0f} mm")
        painter.drawText(ox - 24, oy - ph / 2, f"H={spec.height:.0f}")

        # 2. Right: Vertical Cross Section
        sx_base = w_elev + 20
        sect_avail_w = w_sect - 40
        tot_th = res.total_thickness
        th_scale = min(sect_avail_w / max(1.0, tot_th), avail_h / max(1.0, spec.height))
        sh = spec.height * th_scale

        w_inner = spec.inner_leaf_thickness * th_scale
        w_insul = spec.insulation_thickness * th_scale
        w_outer = spec.outer_leaf_thickness * th_scale

        sy_top = (h - sh) / 2.0

        # Layer 1: Inner Leaf (Structural Concrete)
        painter.setPen(QPen(QColor("#64748b"), 1))
        painter.setBrush(QBrush(QColor("#334155")))
        painter.drawRect(QRectF(sx_base, sy_top, w_inner, sh))

        # Layer 2: Insulation Core (Hatched / Amber)
        painter.setPen(QPen(QColor("#d97706"), 1))
        painter.setBrush(QBrush(QColor("#b45309")))
        painter.drawRect(QRectF(sx_base + w_inner, sy_top, w_insul, sh))

        # Layer 3: Outer Facade Leaf (Concrete)
        painter.setPen(QPen(QColor("#38bdf8"), 1))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(sx_base + w_inner + w_insul, sy_top, w_outer, sh))

        # Drip groove representation at base of outer leaf
        if spec.has_drip_groove:
            dg_w = min(w_outer * 0.5, 6.0)
            painter.setBrush(QBrush(QColor("#090d16")))
            painter.drawRect(QRectF(sx_base + w_inner + w_insul, sy_top + sh - 8.0, dg_w, 8.0))

        # Layer thickness annotations
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 8))
        it_lbl = spec.insulation_type.value if hasattr(spec.insulation_type, "value") else str(spec.insulation_type)
        painter.drawText(sx_base, sy_top + sh + 16, f"Inner: {spec.inner_leaf_thickness:.0f}mm")
        painter.drawText(sx_base, sy_top + sh + 28, f"Insul: {spec.insulation_thickness:.0f}mm ({it_lbl})")
        painter.drawText(sx_base, sy_top + sh + 40, f"Outer: {spec.outer_leaf_thickness:.0f}mm")


class SandwichWallDialog(QDialog):
    """
    Tekla Structures System Component 57/77 Precast Sandwich Wall Panel Dialog.
    """

    def __init__(
        self,
        spec: Optional[SandwichWallSpec] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.spec = spec or SandwichWallSpec()
        self.setWindowTitle(f"Sandwich Wall Panel (Comp 57/77) -- {self.spec.panel_mark}")
        self.resize(760, 640)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._init_ui()
        self._refresh_calculation()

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
            QTableWidget {
                background-color: #1e293b;
                color: #e2e8f0;
                gridline-color: #334155;
                border: 1px solid #334155;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #0f172a;
                color: #94a3b8;
                font-weight: bold;
                border: 1px solid #334155;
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

        # Title
        lbl_title = QLabel("\U0001f9f1 PRECAST CONCRETE SANDWICH WALL PANEL (TEKLA COMPONENT 57/77)")
        lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(lbl_title)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Tab 1: Dimensions & Multi-Layer Construction
        tab_dim = QWidget()
        vbox_dim = QVBoxLayout(tab_dim)

        grp_panel = QGroupBox("Overall Panel Geometry")
        g1 = QHBoxLayout(grp_panel)

        v_mark = QVBoxLayout()
        v_mark.addWidget(QLabel("Panel Mark:"))
        self.txt_mark = QLineEdit(self.spec.panel_mark)
        v_mark.addWidget(self.txt_mark)
        g1.addLayout(v_mark)

        v_len = QVBoxLayout()
        v_len.addWidget(QLabel("Length L (mm):"))
        self.spn_length = QDoubleSpinBox()
        self.spn_length.setRange(500.0, 15000.0)
        self.spn_length.setValue(self.spec.length)
        self.spn_length.setSingleStep(100.0)
        v_len.addWidget(self.spn_length)
        g1.addLayout(v_len)

        v_h = QVBoxLayout()
        v_h.addWidget(QLabel("Height H (mm):"))
        self.spn_height = QDoubleSpinBox()
        self.spn_height.setRange(500.0, 6000.0)
        self.spn_height.setValue(self.spec.height)
        self.spn_height.setSingleStep(100.0)
        v_h.addWidget(self.spn_height)
        g1.addLayout(v_h)

        vbox_dim.addWidget(grp_panel)

        # Layers Group
        grp_layers = QGroupBox("Composite 3-Layer Build-Up")
        g2 = QHBoxLayout(grp_layers)

        # Inner Leaf
        v_in = QVBoxLayout()
        v_in.addWidget(QLabel("Inner Leaf (mm):"))
        self.spn_inner_t = QDoubleSpinBox()
        self.spn_inner_t.setRange(100.0, 400.0)
        self.spn_inner_t.setValue(self.spec.inner_leaf_thickness)
        v_in.addWidget(self.spn_inner_t)
        g2.addLayout(v_in)

        # Insulation Core
        v_ins = QVBoxLayout()
        v_ins.addWidget(QLabel("Insulation Core (mm):"))
        self.spn_insul_t = QDoubleSpinBox()
        self.spn_insul_t.setRange(50.0, 300.0)
        self.spn_insul_t.setValue(self.spec.insulation_thickness)
        v_ins.addWidget(self.spn_insul_t)
        self.cmb_insul_type = QComboBox()
        for it in InsulationType:
            self.cmb_insul_type.addItem(it.value, it)
        v_ins.addWidget(self.cmb_insul_type)
        g2.addLayout(v_ins)

        # Outer Facade Leaf
        v_out = QVBoxLayout()
        v_out.addWidget(QLabel("Outer Leaf (mm):"))
        self.spn_outer_t = QDoubleSpinBox()
        self.spn_outer_t.setRange(50.0, 150.0)
        self.spn_outer_t.setValue(self.spec.outer_leaf_thickness)
        v_out.addWidget(self.spn_outer_t)
        g2.addLayout(v_out)

        vbox_dim.addWidget(grp_layers)

        # Live Canvas Preview
        self.preview_widget = SandwichWallPreviewWidget()
        vbox_dim.addWidget(self.preview_widget)

        self.tabs.addTab(tab_dim, "Dimensions & Layers")

        # Tab 2: Lifting Anchors & Detailing
        tab_anchors = QWidget()
        vbox_anc = QVBoxLayout(tab_anchors)

        grp_anc = QGroupBox("Precast Lifting Clutch Anchors & Breakout Audit (VDI/BV-BS 6205)")
        g3 = QHBoxLayout(grp_anc)

        v_at = QVBoxLayout()
        v_at.addWidget(QLabel("Anchor Standard:"))
        self.cmb_anchor_type = QComboBox()
        for at in LiftingAnchorType:
            self.cmb_anchor_type.addItem(at.value.replace("_", " "), at)
        v_at.addWidget(self.cmb_anchor_type)
        g3.addLayout(v_at)

        v_ed = QVBoxLayout()
        v_ed.addWidget(QLabel("Edge Distance (mm):"))
        self.spn_edge_dist = QDoubleSpinBox()
        self.spn_edge_dist.setRange(300.0, 3000.0)
        self.spn_edge_dist.setValue(self.spec.anchor_edge_distance)
        self.spn_edge_dist.setSingleStep(50.0)
        v_ed.addWidget(self.spn_edge_dist)
        g3.addLayout(v_ed)

        vbox_anc.addWidget(grp_anc)

        # Details Checkboxes
        grp_det = QGroupBox("Architectural Features & Ties")
        v_det = QVBoxLayout(grp_det)
        self.chk_drip = QCheckBox("Bottom Edge Drip Groove (15x15 mm)")
        self.chk_drip.setChecked(self.spec.has_drip_groove)
        v_det.addWidget(self.chk_drip)

        self.chk_chamfer = QCheckBox("Perimeter Edge Chamfer (15x15 mm)")
        self.chk_chamfer.setChecked(self.spec.has_perimeter_chamfer)
        v_det.addWidget(self.chk_chamfer)

        vbox_anc.addWidget(grp_det)

        # Engineering Summary Label
        self.lbl_anc_audit = QLabel()
        self.lbl_anc_audit.setWordWrap(True)
        self.lbl_anc_audit.setStyleSheet("font-family: Consolas; background: #1e293b; padding: 10px; border-radius: 4px;")
        vbox_anc.addWidget(self.lbl_anc_audit)
        vbox_anc.addStretch()

        self.tabs.addTab(tab_anchors, "Lifting Anchors & Details")

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        self.lbl_summary = QLabel()
        self.lbl_summary.setStyleSheet("color: #10b981; font-weight: bold;")
        btn_layout.addWidget(self.lbl_summary)
        btn_layout.addStretch()

        self.btn_apply = QPushButton("Apply / Update")
        self.btn_apply.setObjectName("btn_primary")
        self.btn_apply.clicked.connect(self._refresh_calculation)
        btn_layout.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        layout.addLayout(btn_layout)

        # Events
        self.spn_length.valueChanged.connect(self._refresh_calculation)
        self.spn_height.valueChanged.connect(self._refresh_calculation)
        self.spn_inner_t.valueChanged.connect(self._refresh_calculation)
        self.spn_insul_t.valueChanged.connect(self._refresh_calculation)
        self.spn_outer_t.valueChanged.connect(self._refresh_calculation)
        self.cmb_insul_type.currentIndexChanged.connect(self._refresh_calculation)
        self.cmb_anchor_type.currentIndexChanged.connect(self._refresh_calculation)
        self.spn_edge_dist.valueChanged.connect(self._refresh_calculation)
        self.chk_drip.toggled.connect(self._refresh_calculation)
        self.chk_chamfer.toggled.connect(self._refresh_calculation)

    def _refresh_calculation(self) -> None:
        self.spec.panel_mark = self.txt_mark.text().strip() or "SWP-101"
        self.spec.length = self.spn_length.value()
        self.spec.height = self.spn_height.value()
        self.spec.inner_leaf_thickness = self.spn_inner_t.value()
        self.spec.insulation_thickness = self.spn_insul_t.value()
        self.spec.outer_leaf_thickness = self.spn_outer_t.value()
        self.spec.insulation_type = self.cmb_insul_type.currentData() or InsulationType.PIR
        self.spec.lifting_anchor_type = self.cmb_anchor_type.currentData() or LiftingAnchorType.FRIMEDA_RAPID_5_0T
        self.spec.anchor_edge_distance = self.spn_edge_dist.value()
        self.spec.has_drip_groove = self.chk_drip.isChecked()
        self.spec.has_perimeter_chamfer = self.chk_chamfer.isChecked()

        res = SandwichWallEngine.calculate_panel(self.spec)
        self.preview_widget.set_result(res)

        self.lbl_summary.setText(f"Total Mass: {res.total_mass_kg:.0f} kg ({res.total_thickness:.0f}mm composite)")

        at_lbl = res.spec.lifting_anchor_type.value if hasattr(res.spec.lifting_anchor_type, "value") else str(res.spec.lifting_anchor_type)
        audit_text = (
            f"VDI/BV-BS 6205 LIFTING ANCHOR CAPACITY VERIFICATION:\n"
            f"----------------------------------------------------\n"
            f"Anchor Standard:           {at_lbl}\n"
            f"Total Rigging Design Load: {res.total_weight_kn * 1.30:.1f} kN (DLF = 1.30 tilt-up)\n"
            f"Factored Load / Anchor:    {res.lifting_load_per_anchor_kn:.1f} kN\n"
            f"Concrete Cone Capacity:    {res.anchor_breakout_capacity_kn:.1f} kN\n"
            f"Safety Check:              {'PASS (Safe for stripping/crane hoisting)' if res.is_anchor_safe else 'FAIL (Exceeds cone capacity)'}\n"
            f"Panel CoG Coordinates:     X: {res.cog[0]:.1f}, Y: {res.cog[1]:.1f}, Z: {res.cog[2]:.1f} mm"
        )
        self.lbl_anc_audit.setText(audit_text)
