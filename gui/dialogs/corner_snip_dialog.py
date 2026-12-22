"""
Tekla Structures Component 1060 Corner Chamfers & Weld Clearance Snips Dialog.
Applies straight bevels, circular radius cuts, and square notches to stiffeners,
gussets, and splice plates per AWS D1.1 / EN 1090-2 weld clearance specifications.
"""

import os
import math
from typing import Optional, List, Dict, Any, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QDoubleSpinBox, QCheckBox, QGroupBox, QWidget, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QPolygonF, QPainterPath
)


class CornerSnipPreviewWidget(QWidget):
    """2D CAD canvas rendering the plate with parametric corner chamfers and weld clearances."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(320, 280)
        self.plate_w: float = 250.0
        self.plate_l: float = 350.0
        self.cut_type: str = "LINE_CUT"  # "LINE_CUT", "ARC_CUT", "SQUARE_CUT"
        self.dx: float = 35.0
        self.dy: float = 35.0
        self.radius: float = 35.0
        self.corners: Dict[str, bool] = {
            "top_left": True,
            "top_right": False,
            "bottom_left": True,
            "bottom_right": False
        }

    def set_parameters(
        self,
        plate_w: float,
        plate_l: float,
        cut_type: str,
        dx: float,
        dy: float,
        radius: float,
        corners: Dict[str, bool]
    ):
        self.plate_w = plate_w
        self.plate_l = plate_l
        self.cut_type = cut_type
        self.dx = dx
        self.dy = dy
        self.radius = radius
        self.corners = dict(corners)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.fillRect(self.rect(), QColor("#1e1e1e"))

        margin = 40.0
        avail_w = self.width() - 2 * margin
        avail_h = self.height() - 2 * margin
        scale = min(avail_w / max(1.0, self.plate_w), avail_h / max(1.0, self.plate_l)) * 0.9

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        pw_px = self.plate_w * scale
        pl_px = self.plate_l * scale
        ox = cx - pw_px / 2.0
        oy = cy - pl_px / 2.0

        # Draw original plate ghost bounding rectangle (dashed grey)
        painter.setPen(QPen(QColor("#555555"), 1.0, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(ox, oy, pw_px, pl_px))

        # Build modified plate outline path
        path = QPainterPath()

        dx_px = self.dx * scale
        dy_px = self.dy * scale
        r_px = self.radius * scale

        # Start from top edge after top-left corner
        tl_cut = self.corners.get("top_left", False)
        tr_cut = self.corners.get("top_right", False)
        br_cut = self.corners.get("bottom_right", False)
        bl_cut = self.corners.get("bottom_left", False)

        start_x = ox + (dx_px if tl_cut else 0.0)
        start_y = oy
        path.moveTo(start_x, start_y)

        # Top edge to top-right
        end_tr_x = ox + pw_px - (dx_px if tr_cut else 0.0)
        path.lineTo(end_tr_x, oy)

        # Top-right corner cut
        if tr_cut:
            if self.cut_type == "LINE_CUT":
                path.lineTo(ox + pw_px, oy + dy_px)
            elif self.cut_type == "SQUARE_CUT":
                path.lineTo(end_tr_x, oy + dy_px)
                path.lineTo(ox + pw_px, oy + dy_px)
            elif self.cut_type == "ARC_CUT":
                path.quadTo(ox + pw_px - r_px, oy + r_px, ox + pw_px, oy + r_px)
        else:
            path.lineTo(ox + pw_px, oy)

        # Right edge to bottom-right
        end_br_y = oy + pl_px - (dy_px if br_cut else 0.0)
        path.lineTo(ox + pw_px, end_br_y)

        # Bottom-right corner cut
        if br_cut:
            if self.cut_type == "LINE_CUT":
                path.lineTo(ox + pw_px - dx_px, oy + pl_px)
            elif self.cut_type == "SQUARE_CUT":
                path.lineTo(ox + pw_px - dx_px, end_br_y)
                path.lineTo(ox + pw_px - dx_px, oy + pl_px)
            elif self.cut_type == "ARC_CUT":
                path.quadTo(ox + pw_px - r_px, oy + pl_px - r_px, ox + pw_px - r_px, oy + pl_px)
        else:
            path.lineTo(ox + pw_px, oy + pl_px)

        # Bottom edge to bottom-left
        end_bl_x = ox + (dx_px if bl_cut else 0.0)
        path.lineTo(end_bl_x, oy + pl_px)

        # Bottom-left corner cut
        if bl_cut:
            if self.cut_type == "LINE_CUT":
                path.lineTo(ox, oy + pl_px - dy_px)
            elif self.cut_type == "SQUARE_CUT":
                path.lineTo(end_bl_x, oy + pl_px - dy_px)
                path.lineTo(ox, oy + pl_px - dy_px)
            elif self.cut_type == "ARC_CUT":
                path.quadTo(ox + r_px, oy + pl_px - r_px, ox, oy + pl_px - r_px)
        else:
            path.lineTo(ox, oy + pl_px)

        # Left edge to top-left
        end_tl_y = oy + (dy_px if tl_cut else 0.0)
        path.lineTo(ox, end_tl_y)

        # Top-left corner cut
        if tl_cut:
            if self.cut_type == "LINE_CUT":
                path.lineTo(start_x, start_y)
            elif self.cut_type == "SQUARE_CUT":
                path.lineTo(start_x, end_tl_y)
                path.lineTo(start_x, start_y)
            elif self.cut_type == "ARC_CUT":
                path.quadTo(ox + r_px, oy + r_px, start_x, start_y)
        else:
            path.lineTo(ox, oy)

        path.closeSubpath()

        # Draw filled steel plate
        painter.setBrush(QBrush(QColor(70, 130, 180, 180)))
        painter.setPen(QPen(QColor("#4ec9b0"), 2.0))
        painter.drawPath(path)

        # Corner cut annotations
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#ffa500"))
        if tl_cut:
            cut_label = f"R{self.radius:.0f}" if self.cut_type == "ARC_CUT" else f"{self.dx:.0f}x{self.dy:.0f}"
            painter.drawText(int(ox - 10), int(oy - 5), f"Cut: {cut_label}")
        if bl_cut:
            cut_label = f"R{self.radius:.0f}" if self.cut_type == "ARC_CUT" else f"{self.dx:.0f}x{self.dy:.0f}"
            painter.drawText(int(ox - 10), int(oy + pl_px + 18), f"Cut: {cut_label}")

        # Plate dimensions text
        painter.setFont(QFont("Segoe UI", 9))
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(ox, oy + pl_px / 2.0 - 15, pw_px, 30), Qt.AlignmentFlag.AlignCenter, f"{self.plate_w:.0f} x {self.plate_l:.0f} mm")


class CornerSnip1060Dialog(QDialog):
    """
    Tekla Structures Component 1060 Corner Chamfers / Weld Clearance Snips Dialog.
    """

    snip_applied = Signal(dict)

    def __init__(self, plate_data: Optional[Dict[str, Any]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Corner Chamfers / Snips (Macro 1060) - Tekla Parity")
        self.resize(750, 520)
        self.setStyleSheet("""
            QDialog {
                background-color: #2d2d30;
                color: #f1f1f1;
            }
            QGroupBox {
                border: 1px solid #3e3e42;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
                color: #00bfff;
            }
            QPushButton {
                background-color: #3e3e42;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 3px;
                padding: 6px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #007acc;
                border-color: #0098ff;
            }
            QPushButton#primaryBtn {
                background-color: #007acc;
                border-color: #0098ff;
            }
            QPushButton#primaryBtn:hover {
                background-color: #0098ff;
            }
            QComboBox, QDoubleSpinBox {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #3e3e42;
                border-radius: 3px;
                padding: 4px;
            }
            QLabel {
                color: #e0e0e0;
            }
        """)

        self.plate_data = plate_data or {
            "id": "PL101",
            "name": "Web Stiffener",
            "width": 250.0,
            "length": 350.0,
            "thickness": 16.0,
            "parent_profile": "HEB 300"
        }

        self._setup_ui()
        self._sync_preview()

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(10)

        # Header info
        lbl_info = QLabel("Macro 1060: Corner Chamfers & Weld Clearance Cuts for Stiffeners & Gussets (AWS D1.1 / EN 1090-2)")
        lbl_info.setStyleSheet("color: #4ec9b0; font-weight: bold; font-size: 11px;")
        root_layout.addWidget(lbl_info)

        h_content = QHBoxLayout()

        # Left Controls
        left_box = QWidget()
        l_layout = QVBoxLayout(left_box)
        l_layout.setContentsMargins(0, 0, 8, 0)
        l_layout.setSpacing(8)

        # Chamfer Type Group
        grp_type = QGroupBox("Chamfer / Cut Type")
        gt_layout = QVBoxLayout(grp_type)

        self.cb_type = QComboBox()
        self.cb_type.addItem("Straight Bevel (Line Cut)", "LINE_CUT")
        self.cb_type.addItem("Concave Radius (Arc Cut)", "ARC_CUT")
        self.cb_type.addItem("Square Notch (Cope Cut)", "SQUARE_CUT")
        self.cb_type.currentIndexChanged.connect(self._on_type_changed)
        gt_layout.addWidget(self.cb_type)
        l_layout.addWidget(grp_type)

        # Cut Dimensions Group
        grp_dims = QGroupBox("Snip Dimensions")
        gd_layout = QVBoxLayout(grp_dims)

        h_dx = QHBoxLayout()
        h_dx.addWidget(QLabel("Dimension X (\u0394X):"))
        self.spin_dx = QDoubleSpinBox()
        self.spin_dx.setRange(5.0, 200.0)
        self.spin_dx.setValue(35.0)
        self.spin_dx.setSuffix(" mm")
        self.spin_dx.valueChanged.connect(self._sync_preview)
        h_dx.addWidget(self.spin_dx)
        gd_layout.addLayout(h_dx)

        h_dy = QHBoxLayout()
        h_dy.addWidget(QLabel("Dimension Y (\u0394Y):"))
        self.spin_dy = QDoubleSpinBox()
        self.spin_dy.setRange(5.0, 200.0)
        self.spin_dy.setValue(35.0)
        self.spin_dy.setSuffix(" mm")
        self.spin_dy.valueChanged.connect(self._sync_preview)
        h_dy.addWidget(self.spin_dy)
        gd_layout.addLayout(h_dy)

        h_r = QHBoxLayout()
        h_r.addWidget(QLabel("Radius (R):"))
        self.spin_r = QDoubleSpinBox()
        self.spin_r.setRange(5.0, 200.0)
        self.spin_r.setValue(35.0)
        self.spin_r.setSuffix(" mm")
        self.spin_r.setEnabled(False)
        self.spin_r.valueChanged.connect(self._sync_preview)
        h_r.addWidget(self.spin_r)
        gd_layout.addLayout(h_r)

        self.btn_auto_clearance = QPushButton("[ACCEL] Auto-Clearance from Parent Profile")
        self.btn_auto_clearance.clicked.connect(self._calc_weld_clearance)
        gd_layout.addWidget(self.btn_auto_clearance)

        l_layout.addWidget(grp_dims)

        # Target Corners Group
        grp_corners = QGroupBox("Target Plate Corners")
        gc_layout = QVBoxLayout(grp_corners)

        self.chk_tl = QCheckBox("Top-Left Corner (Flange Root Clearance)")
        self.chk_tl.setChecked(True)
        self.chk_tl.toggled.connect(self._sync_preview)
        gc_layout.addWidget(self.chk_tl)

        self.chk_bl = QCheckBox("Bottom-Left Corner (Flange Root Clearance)")
        self.chk_bl.setChecked(True)
        self.chk_bl.toggled.connect(self._sync_preview)
        gc_layout.addWidget(self.chk_bl)

        self.chk_tr = QCheckBox("Top-Right Corner")
        self.chk_tr.setChecked(False)
        self.chk_tr.toggled.connect(self._sync_preview)
        gc_layout.addWidget(self.chk_tr)

        self.chk_br = QCheckBox("Bottom-Right Corner")
        self.chk_br.setChecked(False)
        self.chk_br.toggled.connect(self._sync_preview)
        gc_layout.addWidget(self.chk_br)

        l_layout.addWidget(grp_corners)

        h_content.addWidget(left_box, stretch=4)

        # Right Preview Canvas
        right_box = QGroupBox("Plate Geometry Preview")
        r_layout = QVBoxLayout(right_box)
        self.preview_widget = CornerSnipPreviewWidget()
        r_layout.addWidget(self.preview_widget)
        h_content.addWidget(right_box, stretch=6)

        root_layout.addLayout(h_content, stretch=1)

        # Bottom Action Bar
        bottom_bar = QHBoxLayout()
        self.btn_apply = QPushButton("Apply Snips (Macro 1060)")
        self.btn_apply.setObjectName("primaryBtn")
        self.btn_apply.clicked.connect(self.apply_snips)
        bottom_bar.addWidget(self.btn_apply)

        self.btn_export_nc1 = QPushButton("Generate DSTV NC1 AK Cut")
        self.btn_export_nc1.clicked.connect(self.generate_nc1_ak)
        bottom_bar.addWidget(self.btn_export_nc1)

        bottom_bar.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(self.btn_close)

        root_layout.addLayout(bottom_bar)

    def _on_type_changed(self, idx: int):
        cut_type = self.cb_type.currentData()
        is_arc = (cut_type == "ARC_CUT")
        self.spin_r.setEnabled(is_arc)
        self.spin_dx.setEnabled(not is_arc)
        self.spin_dy.setEnabled(not is_arc)
        self._sync_preview()

    def _calc_weld_clearance(self):
        """Calculates standard AWS D1.1 fillet root weld clearance C = r_root + 10mm."""
        parent_prof = str(self.plate_data.get("parent_profile", "HEB 300")).upper()
        # Default rolling fillet radius based on common European/American profiles
        if "300" in parent_prof or "400" in parent_prof:
            r_root = 27.0
        elif "500" in parent_prof or "600" in parent_prof:
            r_root = 30.0
        else:
            r_root = 18.0

        recommended_c = r_root + 10.0
        self.spin_dx.setValue(recommended_c)
        self.spin_dy.setValue(recommended_c)
        self.spin_r.setValue(recommended_c)
        self._sync_preview()
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(
                self,
                "Weld Clearance Calculated",
                f"Parent Profile: {parent_prof}\nFillet Rolling Radius r: {r_root:.1f} mm\n"
                f"Required AWS D1.1 / EN 1090-2 Weld Clearance C = r + 10 mm = {recommended_c:.1f} mm."
            )


    def _sync_preview(self):
        pw = float(self.plate_data.get("width", 250.0))
        pl = float(self.plate_data.get("length", 350.0))
        cut_type = self.cb_type.currentData() or "LINE_CUT"
        dx = self.spin_dx.value()
        dy = self.spin_dy.value()
        r = self.spin_r.value()
        corners = {
            "top_left": self.chk_tl.isChecked(),
            "top_right": self.chk_tr.isChecked(),
            "bottom_left": self.chk_bl.isChecked(),
            "bottom_right": self.chk_br.isChecked(),
        }
        self.preview_widget.set_parameters(pw, pl, cut_type, dx, dy, r, corners)

    def get_snip_spec(self) -> Dict[str, Any]:
        """Returns the dictionary representation of the corner snip parameters."""
        return {
            "macro_number": 1060,
            "macro_name": "Corner Chamfers / Snips",
            "cut_type": self.cb_type.currentData(),
            "dx": self.spin_dx.value(),
            "dy": self.spin_dy.value(),
            "radius": self.spin_r.value(),
            "corners": {
                "top_left": self.chk_tl.isChecked(),
                "top_right": self.chk_tr.isChecked(),
                "bottom_left": self.chk_bl.isChecked(),
                "bottom_right": self.chk_br.isChecked(),
            },
            "plate_id": self.plate_data.get("id", "PL1"),
            "plate_width": self.plate_data.get("width", 250.0),
            "plate_length": self.plate_data.get("length", 350.0),
            "plate_thickness": self.plate_data.get("thickness", 16.0),
        }

    def apply_snips(self):
        spec = self.get_snip_spec()
        self.snip_applied.emit(spec)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(self, "Macro 1060 Applied", f"Successfully applied corner chamfers to plate {spec['plate_id']}.")
        self.accept()
        return spec

    def generate_nc1_ak(self) -> str:
        """Generates standard DSTV NC1 AK outer contour cut block with chamfer points."""
        spec = self.get_snip_spec()
        w = spec["plate_width"]
        l = spec["plate_length"]
        dx = spec["dx"]
        dy = spec["dy"]
        corners = spec["corners"]

        lines = [
            "AK",
            f"  v        0.00       0.00       0.00"
        ]

        # AK outer contour path
        # 1. Start from top-left after snip
        if corners["top_left"]:
            lines.append(f"  u     {dx:8.2f}       0.00       0.00")
        else:
            lines.append(f"  u        0.00       0.00       0.00")

        # 2. Top-right
        if corners["top_right"]:
            lines.append(f"  u     {w - dx:8.2f}       0.00       0.00")
            lines.append(f"  u     {w:8.2f}     {dy:8.2f}       0.00")
        else:
            lines.append(f"  u     {w:8.2f}       0.00       0.00")

        # 3. Bottom-right
        if corners["bottom_right"]:
            lines.append(f"  u     {w:8.2f}     {l - dy:8.2f}       0.00")
            lines.append(f"  u     {w - dx:8.2f}     {l:8.2f}       0.00")
        else:
            lines.append(f"  u     {w:8.2f}     {l:8.2f}       0.00")

        # 4. Bottom-left
        if corners["bottom_left"]:
            lines.append(f"  u     {dx:8.2f}     {l:8.2f}       0.00")
            lines.append(f"  u        0.00     {l - dy:8.2f}       0.00")
        else:
            lines.append(f"  u        0.00     {l:8.2f}       0.00")

        # 5. Back to top-left
        if corners["top_left"]:
            lines.append(f"  u        0.00     {dy:8.2f}       0.00")
            lines.append(f"  u     {dx:8.2f}       0.00       0.00")
        else:
            lines.append(f"  u        0.00       0.00       0.00")

        ak_block = "\n".join(lines)
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(self, "DSTV NC1 AK Block", f"DSTV AK Outer Contour generated:\n\n{ak_block}")
        return ak_block
