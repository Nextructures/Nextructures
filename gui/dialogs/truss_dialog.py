"""
gui/dialogs/truss_dialog.py

Tekla Structures Component S78 Parametric Steel Truss & Joist Dialog.
Provides real-time 2D CAD elevation preview, topology selection (Pratt, Howe, Warren, Fink, Bowstring),
axial force color-coding (tension vs compression), gusset layout, and DXF generation.
"""

from __future__ import annotations
import os
import math
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QDoubleSpinBox, QSpinBox, QGroupBox, QWidget, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPolygonF
)

from core.truss_engine import (
    TrussTopology, TrussMemberType, TrussParameters,
    TrussResult, TrussEngine
)


class TrussPreviewWidget(QWidget):
    """2D CAD canvas rendering the truss elevation, members, and gusset plates."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(620, 260)
        self.result: Optional[TrussResult] = None

    def set_result(self, res: TrussResult) -> None:
        self.result = res
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#0f172a"))

        if not self.result or not self.result.nodes:
            painter.setPen(QColor("#64748b"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No Truss Geometry")
            return

        w = self.width()
        h = self.height()

        # Margins & Scaling
        pad_x = 55.0
        pad_y = 50.0
        avail_w = w - 2.0 * pad_x
        avail_h = h - 2.0 * pad_y

        min_x = min(nd.x for nd in self.result.nodes)
        max_x = max(nd.x for nd in self.result.nodes)
        min_z = min(nd.z for nd in self.result.nodes)
        max_z = max(nd.z for nd in self.result.nodes)

        span_model = max(100.0, max_x - min_x)
        depth_model = max(100.0, max_z - min_z)

        scale_x = avail_w / span_model
        scale_z = avail_h / depth_model
        scale = min(scale_x, scale_z)

        def to_screen(mx: float, mz: float) -> QPointF:
            sx = pad_x + (mx - min_x) * scale
            # Invert Z so up is higher on screen
            sz = (h - pad_y) - (mz - min_z) * scale
            return QPointF(sx, sz)

        # 1. Header Information
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(15, 22, f"ELEVATION: {self.result.topology.value} TRUSS (L = {self.result.span_mm:.0f} mm, H = {self.result.depth_mm:.0f} mm, N = {self.result.num_panels})")

        # 2. Draw Gusset Plates
        painter.setBrush(QBrush(QColor(51, 65, 85, 180)))
        painter.setPen(QPen(QColor("#64748b"), 1.0))
        for g in self.result.gussets:
            pt = to_screen(g.cx, g.cz)
            gw_px = max(10.0, g.width_mm * scale * 0.3)
            gh_px = max(8.0, g.height_mm * scale * 0.3)
            painter.drawRoundedRect(QRectF(pt.x() - gw_px * 0.5, pt.y() - gh_px * 0.5, gw_px, gh_px), 3.0, 3.0)

        # 3. Draw Members
        for m in self.result.members:
            p1 = to_screen(m.start_x, m.start_z)
            p2 = to_screen(m.end_x, m.end_z)

            # Color by axial force: Blue = Compression, Red = Tension, Gray = Zero
            if m.is_compression:
                pen_col = QColor("#3b82f6")
                thickness = 3.5 if m.member_type in (TrussMemberType.TOP_CHORD, TrussMemberType.BOTTOM_CHORD) else 2.5
            else:
                pen_col = QColor("#ef4444")
                thickness = 3.5 if m.member_type in (TrussMemberType.TOP_CHORD, TrussMemberType.BOTTOM_CHORD) else 2.5

            painter.setPen(QPen(pen_col, thickness))
            painter.drawLine(p1, p2)

        # 4. Draw Nodes and Supports
        for nd in self.result.nodes:
            pt = to_screen(nd.x, nd.z)
            if nd.is_support:
                # Support Triangle
                painter.setBrush(QBrush(QColor("#f59e0b")))
                painter.setPen(QPen(QColor("#d97706"), 1.5))
                tri = QPolygonF([
                    QPointF(pt.x(), pt.y()),
                    QPointF(pt.x() - 10.0, pt.y() + 14.0),
                    QPointF(pt.x() + 10.0, pt.y() + 14.0),
                ])
                painter.drawPolygon(tri)
                # Pin vs Roller indicator
                if nd.support_type == "ROLLER":
                    painter.drawEllipse(QPointF(pt.x() - 5.0, pt.y() + 18.0), 2.5, 2.5)
                    painter.drawEllipse(QPointF(pt.x() + 5.0, pt.y() + 18.0), 2.5, 2.5)
            else:
                # Regular Node Pin
                painter.setBrush(QBrush(QColor("#f8fafc")))
                painter.setPen(QPen(QColor("#0f172a"), 1.0))
                painter.drawEllipse(pt, 3.5, 3.5)

        # 5. Span and Depth Dimension Lines
        dim_pen = QPen(QColor("#94a3b8"), 1.0, Qt.PenStyle.DashLine)
        painter.setPen(dim_pen)
        painter.setFont(QFont("Consolas", 8, QFont.Weight.Bold))

        # Bottom span dimension
        bot_left = to_screen(min_x, 0.0)
        bot_right = to_screen(max_x, 0.0)
        dim_y = bot_left.y() + 25.0
        painter.drawLine(QPointF(bot_left.x(), dim_y), QPointF(bot_right.x(), dim_y))
        painter.drawLine(QPointF(bot_left.x(), dim_y - 4.0), QPointF(bot_left.x(), dim_y + 4.0))
        painter.drawLine(QPointF(bot_right.x(), dim_y - 4.0), QPointF(bot_right.x(), dim_y + 4.0))
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(QRectF(bot_left.x(), dim_y + 2.0, bot_right.x() - bot_left.x(), 16.0), Qt.AlignmentFlag.AlignCenter, f"SPAN L = {self.result.span_mm:.0f} mm")

        # 6. Color Legend
        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QColor("#ef4444"))
        painter.drawText(w - 220, 20, "\u25a0 Tension (+)")
        painter.setPen(QColor("#3b82f6"))
        painter.drawText(w - 130, 20, "\u25a0 Compression (-)")


class TrussDialog(QDialog):
    """Tekla Structures Dialog for Component S78 Parametric Steel Truss."""

    truss_applied = Signal(object)

    def __init__(
        self,
        params: Optional[TrussParameters] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Parametric Steel Truss & Joist (Component S78)")
        self.resize(880, 640)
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

        self.params = params or TrussParameters()
        self.result: Optional[TrussResult] = None

        self._setup_ui()
        self._sync_from_params()
        self._recalculate()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        # 2D CAD Preview Canvas
        self.preview_canvas = TrussPreviewWidget(self)
        self.preview_widget = self.preview_canvas
        main_layout.addWidget(self.preview_canvas)

        # Controls Layout
        ctrl_layout = QHBoxLayout()

        # --- Group 1: Geometry & Topology ---
        grp_geom = QGroupBox("Truss Geometry & Topology", self)
        lay_geom = QVBoxLayout(grp_geom)

        h_topo = QHBoxLayout()
        h_topo.addWidget(QLabel("Topology:"))
        self.combo_topo = QComboBox(self)
        self.combo_topo.addItems([t.value for t in TrussTopology])
        self.combo_topo.setCurrentText(self.params.topology.value)
        self.combo_topo.currentIndexChanged.connect(self._recalculate)
        h_topo.addWidget(self.combo_topo)
        lay_geom.addLayout(h_topo)

        h_span = QHBoxLayout()
        h_span.addWidget(QLabel("Span L (mm):"))
        self.spin_span = QDoubleSpinBox(self)
        self.spin_span.setRange(2000.0, 60000.0)
        self.spin_span.setValue(self.params.span_mm)
        self.spin_span.valueChanged.connect(self._recalculate)
        h_span.addWidget(self.spin_span)
        lay_geom.addLayout(h_span)

        h_depth = QHBoxLayout()
        h_depth.addWidget(QLabel("Depth H (mm):"))
        self.spin_depth = QDoubleSpinBox(self)
        self.spin_depth.setRange(300.0, 10000.0)
        self.spin_depth.setValue(self.params.depth_mm)
        self.spin_depth.valueChanged.connect(self._recalculate)
        h_depth.addWidget(self.spin_depth)
        lay_geom.addLayout(h_depth)

        h_panel = QHBoxLayout()
        h_panel.addWidget(QLabel("Panel Count:"))
        self.spin_panels = QSpinBox(self)
        self.spin_panels.setRange(2, 30)
        self.spin_panels.setSingleStep(2)
        self.spin_panels.setValue(self.params.num_panels)
        self.spin_panels.valueChanged.connect(self._recalculate)
        h_panel.addWidget(self.spin_panels)
        lay_geom.addLayout(h_panel)

        h_cam = QHBoxLayout()
        h_cam.addWidget(QLabel("Camber (mm):"))
        self.spin_camber = QDoubleSpinBox(self)
        self.spin_camber.setRange(0.0, 500.0)
        self.spin_camber.setValue(self.params.camber_mm)
        self.spin_camber.valueChanged.connect(self._recalculate)
        h_cam.addWidget(self.spin_camber)
        lay_geom.addLayout(h_cam)

        ctrl_layout.addWidget(grp_geom)

        # --- Group 2: Member Profiles ---
        grp_prof = QGroupBox("Member Profiles", self)
        lay_prof = QVBoxLayout(grp_prof)

        profiles_list = list(TrussEngine.PROFILE_CATALOG.keys())

        h_tc = QHBoxLayout()
        h_tc.addWidget(QLabel("Top Chord:"))
        self.combo_tc = QComboBox(self)
        self.combo_tc.addItems(profiles_list)
        self.combo_tc.setCurrentText(self.params.top_chord_profile)
        self.combo_tc.currentIndexChanged.connect(self._recalculate)
        h_tc.addWidget(self.combo_tc)
        lay_prof.addLayout(h_tc)

        h_bc = QHBoxLayout()
        h_bc.addWidget(QLabel("Bottom Chord:"))
        self.combo_bc = QComboBox(self)
        self.combo_bc.addItems(profiles_list)
        self.combo_bc.setCurrentText(self.params.bottom_chord_profile)
        self.combo_bc.currentIndexChanged.connect(self._recalculate)
        h_bc.addWidget(self.combo_bc)
        lay_prof.addLayout(h_bc)

        h_diag = QHBoxLayout()
        h_diag.addWidget(QLabel("Web Diagonal:"))
        self.combo_diag = QComboBox(self)
        self.combo_diag.addItems(profiles_list)
        self.combo_diag.setCurrentText(self.params.web_diagonal_profile)
        self.combo_diag.currentIndexChanged.connect(self._recalculate)
        h_diag.addWidget(self.combo_diag)
        lay_prof.addLayout(h_diag)

        h_vert = QHBoxLayout()
        h_vert.addWidget(QLabel("Web Vertical:"))
        self.combo_vert = QComboBox(self)
        self.combo_vert.addItems(profiles_list)
        self.combo_vert.setCurrentText(self.params.web_vertical_profile)
        self.combo_vert.currentIndexChanged.connect(self._recalculate)
        h_vert.addWidget(self.combo_vert)
        lay_prof.addLayout(h_vert)

        ctrl_layout.addWidget(grp_prof)

        # --- Group 3: Design Loads & Gussets ---
        grp_load = QGroupBox("Loads & Gusset Fasteners", self)
        lay_load = QVBoxLayout(grp_load)

        h_w = QHBoxLayout()
        h_w.addWidget(QLabel("Gravity Load w (kN/m):"))
        self.spin_load = QDoubleSpinBox(self)
        self.spin_load.setRange(1.0, 100.0)
        self.spin_load.setValue(self.params.load_uniform_kn_m)
        self.spin_load.valueChanged.connect(self._recalculate)
        h_w.addWidget(self.spin_load)
        lay_load.addLayout(h_w)

        h_gth = QHBoxLayout()
        h_gth.addWidget(QLabel("Gusset Thick (mm):"))
        self.spin_gth = QDoubleSpinBox(self)
        self.spin_gth.setRange(6.0, 30.0)
        self.spin_gth.setValue(self.params.gusset_thickness_mm)
        self.spin_gth.valueChanged.connect(self._recalculate)
        h_gth.addWidget(self.spin_gth)
        lay_load.addLayout(h_gth)

        h_bolt = QHBoxLayout()
        h_bolt.addWidget(QLabel("Bolt Grade / Size:"))
        self.combo_bolt = QComboBox(self)
        self.combo_bolt.addItems(["M16", "M20", "M24", "M30"])
        self.combo_bolt.setCurrentText(self.params.bolt_size)
        self.combo_bolt.currentIndexChanged.connect(self._recalculate)
        h_bolt.addWidget(self.combo_bolt)
        lay_load.addLayout(h_bolt)

        ctrl_layout.addWidget(grp_load)
        main_layout.addLayout(ctrl_layout)

        # Engineering Status Banner
        self.lbl_status = QLabel(self)
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.lbl_status)

        # Bottom Bar
        bar = QHBoxLayout()
        self.lbl_caps = QLabel("Max Tension: 0 kN | Max Comp: 0 kN | Weight: 0 kg", self)
        self.lbl_caps.setStyleSheet("color: #38bdf8; font-weight: bold;")
        bar.addWidget(self.lbl_caps)
        bar.addStretch()

        btn_dxf = QPushButton("Export 2D DXF", self)
        btn_dxf.setStyleSheet("background-color: #334155;")
        btn_dxf.clicked.connect(self._on_export_dxf)
        bar.addWidget(btn_dxf)

        btn_cancel = QPushButton("Close", self)
        btn_cancel.setStyleSheet("background-color: #475569;")
        btn_cancel.clicked.connect(self.reject)
        bar.addWidget(btn_cancel)

        btn_apply = QPushButton("Apply Truss", self)
        btn_apply.clicked.connect(self._on_apply)
        bar.addWidget(btn_apply)

        main_layout.addLayout(bar)

    def _sync_from_params(self) -> None:
        self.combo_topo.setCurrentText(self.params.topology.value)
        self.spin_span.setValue(self.params.span_mm)
        self.spin_depth.setValue(self.params.depth_mm)
        self.spin_panels.setValue(self.params.num_panels)
        self.spin_camber.setValue(self.params.camber_mm)
        self.combo_tc.setCurrentText(self.params.top_chord_profile)
        self.combo_bc.setCurrentText(self.params.bottom_chord_profile)
        self.combo_diag.setCurrentText(self.params.web_diagonal_profile)
        self.combo_vert.setCurrentText(self.params.web_vertical_profile)
        self.spin_load.setValue(self.params.load_uniform_kn_m)
        self.spin_gth.setValue(self.params.gusset_thickness_mm)
        self.combo_bolt.setCurrentText(self.params.bolt_size)

    def _recalculate(self) -> None:
        topo_val = self.combo_topo.currentText()
        topology = TrussTopology(topo_val) if topo_val in [t.value for t in TrussTopology] else TrussTopology.PRATT

        self.params = TrussParameters(
            topology=topology,
            span_mm=self.spin_span.value(),
            depth_mm=self.spin_depth.value(),
            num_panels=self.spin_panels.value(),
            camber_mm=self.spin_camber.value(),
            top_chord_profile=self.combo_tc.currentText(),
            bottom_chord_profile=self.combo_bc.currentText(),
            web_diagonal_profile=self.combo_diag.currentText(),
            web_vertical_profile=self.combo_vert.currentText(),
            load_uniform_kn_m=self.spin_load.value(),
            gusset_thickness_mm=self.spin_gth.value(),
            bolt_size=self.combo_bolt.currentText()
        )

        self.result = TrussEngine.generate(self.params)
        self.preview_canvas.set_result(self.result)

        self.lbl_caps.setText(
            f"Max Tension: {self.result.max_tension_kn:.1f} kN | "
            f"Max Comp: {self.result.max_compression_kn:.1f} kN | "
            f"Total Mass: {self.result.total_weight_kg:.1f} kg"
        )

        if self.result.is_safe:
            self.lbl_status.setText(
                f"TEKLA S78 STATUS: SAFE (Max Utilization = {self.result.governing_utilization:.2f} <= 1.0)"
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
                f"TEKLA S78 STATUS: OVERSTRESSED (Max Utilization = {self.result.governing_utilization:.2f} > 1.0)"
            )
            self.lbl_status.setStyleSheet("""
                background-color: #991b1b;
                color: #f87171;
                font-weight: bold;
                font-size: 12px;
                padding: 8px;
                border-radius: 4px;
            """)

    def _on_export_dxf(self) -> None:
        if not self.result:
            return
        dxf_content = TrussEngine.export_dxf(self.result)
        path, _ = QFileDialog.getSaveFileName(self, "Export 2D Truss DXF", f"Truss_{self.result.topology.value}_{self.result.span_mm:.0f}mm.dxf", "DXF Files (*.dxf)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(dxf_content)
            QMessageBox.information(self, "DXF Export", f"Truss DXF saved successfully to:\n{path}")

    def _on_apply(self) -> None:
        if self.result:
            self.truss_applied.emit(self.result)
        self.accept()
