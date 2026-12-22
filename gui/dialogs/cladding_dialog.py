"""
gui/dialogs/cladding_dialog.py

Interactive Tekla-Themed Dialog for Corrugated Metal Roof & Wall Cladding / Sandwich Decking
(Tekla Structures System Component 57 / S91 Parity).
Features live 2D CAD sheet layout & cutout preview canvas, automated panel tiling,
translucent daylight skylights, fastener layout, and Bill of Materials takeoff.
"""

from __future__ import annotations
import math
from typing import Optional

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QPushButton, QGroupBox, QTabWidget, QWidget, QFrame, QSizePolicy
)
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath
)

from core.cladding_engine import (
    CladdingProfileType, CladdingApplication, FastenerFixingMethod,
    CladdingCutout, CladdingParameters, CladdingBOMReport, CladdingEngine
)


class CladdingPreviewWidget(QWidget):
    """Live 2D CAD canvas rendering panel layout, cutouts, skylights, and fasteners."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.params = CladdingParameters()
        self.report: Optional[CladdingBOMReport] = None
        self.setMinimumSize(540, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background-color: #0f1117; border-radius: 6px;")

    def update_data(self, params: CladdingParameters, report: CladdingBOMReport):
        self.params = params
        self.report = report
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Dark grid background
        painter.fillRect(0, 0, w, h, QColor("#0f1117"))
        painter.setPen(QPen(QColor(255, 255, 255, 12), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 30):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 30):
            painter.drawLine(0, y, w, y)

        if not self.report:
            painter.end()
            return

        # Plane Dimensions
        L_bldg = self.params.building_length_mm
        L_slope = self.params.slope_length_mm
        w_cover = self.params.sheet_cover_width_mm

        margin_x = 40.0
        margin_y = 50.0
        avail_w = w - 2 * margin_x
        avail_h = h - margin_y - 45.0

        scale = min(avail_w / max(1.0, L_bldg), avail_h / max(1.0, L_slope))

        draw_w = L_bldg * scale
        draw_h = L_slope * scale

        ox = margin_x + (avail_w - draw_w) / 2.0
        oy = margin_y + 15.0

        # Draw Sheeting Envelope Boundary
        painter.setPen(QPen(QColor("#a6b1e1"), 1.2))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(QRectF(ox, oy, draw_w, draw_h))

        # Draw Individual Panels & Seam Lines
        num_full = self.report.num_full_width_panels
        has_cut = self.report.has_cut_edge_panel
        total_p = self.report.total_panels_per_tier

        for i in range(total_p):
            px = ox + i * w_cover * scale
            pw = (self.report.cut_panel_width_mm if (i == total_p - 1 and has_cut) else w_cover) * scale

            # Alternate panel shading slightly
            shade = QColor("#283548") if i % 2 == 0 else QColor("#1e293b")
            if i == total_p - 1 and has_cut:
                shade = QColor("#475569")  # Highlight cut edge sheet

            painter.setBrush(QBrush(shade))
            painter.setPen(QPen(QColor("#475569"), 0.5))
            painter.drawRect(QRectF(px, oy, pw, draw_h))

            # Seam stitch line
            if i > 0:
                painter.setPen(QPen(QColor("#38bdf8"), 0.8, Qt.PenStyle.DashDotLine))
                painter.drawLine(int(px), int(oy), int(px), int(oy + draw_h))

        # Draw Cutouts & Translucent Daylight Skylights
        for c in self.params.cutouts:
            cx = ox + c.x_start_mm * scale
            cy = oy + c.y_start_mm * scale
            cw = c.width_mm * scale
            ch = c.length_mm * scale

            if c.is_skylight:
                # Translucent Cyan
                painter.setBrush(QBrush(QColor(0, 229, 255, 120)))
                painter.setPen(QPen(QColor("#00e5ff"), 1.5))
                painter.drawRect(QRectF(cx, cy, cw, ch))
                painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
                painter.setPen(QColor("#ffffff"))
                painter.drawText(QRectF(cx, cy, cw, ch), Qt.AlignmentFlag.AlignCenter, "SKYLIGHT")
            else:
                # Penetration Red
                painter.setBrush(QBrush(QColor(255, 46, 99, 100)))
                painter.setPen(QPen(QColor("#ff2e63"), 1.5, Qt.PenStyle.DashLine))
                painter.drawRect(QRectF(cx, cy, cw, ch))
                painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
                painter.setPen(QColor("#ffffff"))
                painter.drawText(QRectF(cx, cy, cw, ch), Qt.AlignmentFlag.AlignCenter, "OPENING")

        # Perimeter Flashings (Gold lines)
        painter.setPen(QPen(QColor("#eab308"), 3.0))
        # Eaves
        painter.drawLine(int(ox), int(oy), int(ox + draw_w), int(oy))
        # Ridge
        painter.drawLine(int(ox), int(oy + draw_h), int(ox + draw_w), int(oy + draw_h))
        # Rakes / Barge
        painter.drawLine(int(ox), int(oy), int(ox), int(oy + draw_h))
        painter.drawLine(int(ox + draw_w), int(oy), int(ox + draw_w), int(oy + draw_h))

        # Bottom Dimension Text
        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QPen(QColor("#a6b1e1"), 1.0))
        painter.drawText(int(ox), int(oy + draw_h + 18), f"Length: {L_bldg/1000:.1f} m  |  Slope: {L_slope/1000:.2f} m  |  {total_p} Sheets/Tier ({w_cover:.0f} mm cover)")

        # Top Status Banner
        painter.fillRect(QRectF(10, 10, w - 20, 28), QColor(23, 185, 120, 45))
        painter.setPen(QPen(QColor("#17b978"), 1.2))
        painter.drawRect(QRectF(10, 10, w - 20, 28))

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#17b978"))
        banner_txt = (
            f"GROSS: {self.report.gross_envelope_area_m2:.1f} m\u00b2  |  "
            f"NET STEEL: {self.report.net_steel_sheeting_area_m2:.1f} m\u00b2  |  "
            f"SKYLIGHT: {self.report.skylight_area_m2:.1f} m\u00b2 ({self.report.daylight_percentage}%)  |  "
            f"SCREWS: {self.report.total_fasteners_count} pcs  |  "
            f"FLASHINGS: {self.report.total_flashings_m:.1f} m  |  {self.report.status_summary}"
        )
        painter.drawText(QRectF(15, 10, w - 30, 28), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, banner_txt)

        painter.end()


class CladdingDialog(QDialog):
    """
    Parametric Roof & Wall Cladding / Sandwich Decking Dialog.
    Tekla Structures Component 57 / S91 Parity.
    """
    cladding_applied = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Roof & Wall Cladding / Sandwich Panelizer (57 / S91)")
        self.resize(920, 660)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e222d;
                color: #e6e6e6;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #363c4e;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
                color: #58a6ff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
            QLabel {
                color: #c9d1d9;
            }
            QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
                background-color: #0f1117;
                border: 1px solid #30363d;
                border-radius: 4px;
                padding: 4px 6px;
                color: #f0f6fc;
                selection-background-color: #1f6feb;
            }
            QTabWidget::pane {
                border: 1px solid #30363d;
                background-color: #161b22;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #0d1117;
                border: 1px solid #30363d;
                padding: 6px 14px;
                color: #8b949e;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #1f6feb;
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton {
                background-color: #21262d;
                border: 1px solid #363c4e;
                border-radius: 4px;
                padding: 6px 14px;
                color: #c9d1d9;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #30363d;
                border-color: #8b949e;
            }
            QPushButton#primary_btn {
                background-color: #238636;
                border-color: #2ea043;
                color: #ffffff;
            }
            QPushButton#primary_btn:hover {
                background-color: #2ea043;
            }
        """)

        self.params = CladdingParameters()
        self.report: Optional[CladdingBOMReport] = None

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # 1. Live Preview Canvas
        self.preview_widget = CladdingPreviewWidget(self)
        main_layout.addWidget(self.preview_widget, stretch=2)

        # 2. Parameter Tabs
        self.tabs = QTabWidget()

        # Tab 1: Profile & Geometry
        tab_geom = QWidget()
        l_geom = QGridLayout(tab_geom)

        l_geom.addWidget(QLabel("Profile Type:"), 0, 0)
        self.cb_profile_type = QComboBox()
        self.cb_profile_type.addItems([p.value for p in CladdingProfileType])
        l_geom.addWidget(self.cb_profile_type, 0, 1)

        l_geom.addWidget(QLabel("Application:"), 0, 2)
        self.cb_app = QComboBox()
        self.cb_app.addItems([a.value for a in CladdingApplication])
        l_geom.addWidget(self.cb_app, 0, 3)

        l_geom.addWidget(QLabel("Building Length (mm):"), 1, 0)
        self.sp_length = QDoubleSpinBox()
        self.sp_length.setRange(2000.0, 100000.0)
        self.sp_length.setValue(self.params.building_length_mm)
        self.sp_length.setSingleStep(1000.0)
        l_geom.addWidget(self.sp_length, 1, 1)

        l_geom.addWidget(QLabel("Slope / Wall Height (mm):"), 1, 2)
        self.sp_slope = QDoubleSpinBox()
        self.sp_slope.setRange(2000.0, 50000.0)
        self.sp_slope.setValue(self.params.slope_length_mm)
        self.sp_slope.setSingleStep(500.0)
        l_geom.addWidget(self.sp_slope, 1, 3)

        l_geom.addWidget(QLabel("Cover Width (mm):"), 2, 0)
        self.sp_cover = QDoubleSpinBox()
        self.sp_cover.setRange(500.0, 1200.0)
        self.sp_cover.setValue(self.params.sheet_cover_width_mm)
        l_geom.addWidget(self.sp_cover, 2, 1)

        l_geom.addWidget(QLabel("Rib Height (mm):"), 2, 2)
        self.sp_rib_h = QDoubleSpinBox()
        self.sp_rib_h.setRange(15.0, 100.0)
        self.sp_rib_h.setValue(self.params.rib_height_mm)
        l_geom.addWidget(self.sp_rib_h, 2, 3)

        self.tabs.addTab(tab_geom, "Profile & Dimensions")

        # Tab 2: Fasteners & Laps
        tab_fast = QWidget()
        l_fast = QGridLayout(tab_fast)

        l_fast.addWidget(QLabel("Fixing Method:"), 0, 0)
        self.cb_fixing = QComboBox()
        self.cb_fixing.addItems([f.value for f in FastenerFixingMethod])
        l_fast.addWidget(self.cb_fixing, 0, 1)

        l_fast.addWidget(QLabel("Max Transport Length (mm):"), 0, 2)
        self.sp_max_len = QDoubleSpinBox()
        self.sp_max_len.setRange(4000.0, 24000.0)
        self.sp_max_len.setValue(self.params.max_sheet_length_mm)
        l_fast.addWidget(self.sp_max_len, 0, 3)

        l_fast.addWidget(QLabel("End-Lap Overlap (mm):"), 1, 0)
        self.sp_end_lap = QDoubleSpinBox()
        self.sp_end_lap.setRange(100.0, 300.0)
        self.sp_end_lap.setValue(self.params.end_lap_mm)
        l_fast.addWidget(self.sp_end_lap, 1, 1)

        l_fast.addWidget(QLabel("Side Stitch Pitch (mm):"), 1, 2)
        self.sp_stitch = QDoubleSpinBox()
        self.sp_stitch.setRange(200.0, 800.0)
        self.sp_stitch.setValue(self.params.side_lap_stitch_spacing_mm)
        l_fast.addWidget(self.sp_stitch, 1, 3)

        l_fast.addWidget(QLabel("Purlin Spacing (mm):"), 2, 0)
        self.sp_purlin_s = QDoubleSpinBox()
        self.sp_purlin_s.setRange(600.0, 2500.0)
        self.sp_purlin_s.setValue(self.params.purlin_support_spacing_mm)
        l_fast.addWidget(self.sp_purlin_s, 2, 1)

        self.tabs.addTab(tab_fast, "Fasteners & Laps")

        # Tab 3: Takeoff & Bill of Materials
        tab_bom = QWidget()
        l_bom = QVBoxLayout(tab_bom)
        self.lbl_notes = QLabel()
        self.lbl_notes.setStyleSheet("font-family: Consolas; font-size: 11px; color: #58a6ff;")
        self.lbl_notes.setWordWrap(True)
        l_bom.addWidget(self.lbl_notes)
        self.tabs.addTab(tab_bom, "Bill of Materials & Takeoff")

        main_layout.addWidget(self.tabs, stretch=1)

        # 3. Action Buttons
        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply Cladding")
        self.btn_apply.setObjectName("primary_btn")
        self.btn_cancel = QPushButton("Close")

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_layout)

        # Wire Signals
        self.cb_profile_type.currentIndexChanged.connect(self._recalculate)
        self.cb_app.currentIndexChanged.connect(self._recalculate)
        self.sp_length.valueChanged.connect(self._recalculate)
        self.sp_slope.valueChanged.connect(self._recalculate)
        self.sp_cover.valueChanged.connect(self._recalculate)
        self.sp_rib_h.valueChanged.connect(self._recalculate)
        self.cb_fixing.currentIndexChanged.connect(self._recalculate)
        self.sp_max_len.valueChanged.connect(self._recalculate)
        self.sp_end_lap.valueChanged.connect(self._recalculate)
        self.sp_stitch.valueChanged.connect(self._recalculate)
        self.sp_purlin_s.valueChanged.connect(self._recalculate)

        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_cancel.clicked.connect(self.reject)

    def _sync_params(self):
        p_txt = self.cb_profile_type.currentText()
        for p in CladdingProfileType:
            if p.value == p_txt:
                self.params.profile_type = p
                break

        a_txt = self.cb_app.currentText()
        for a in CladdingApplication:
            if a.value == a_txt:
                self.params.application = a
                break

        f_txt = self.cb_fixing.currentText()
        for f in FastenerFixingMethod:
            if f.value == f_txt:
                self.params.fixing_method = f
                break

        self.params.building_length_mm = self.sp_length.value()
        self.params.slope_length_mm = self.sp_slope.value()
        self.params.sheet_cover_width_mm = self.sp_cover.value()
        self.params.rib_height_mm = self.sp_rib_h.value()
        self.params.max_sheet_length_mm = self.sp_max_len.value()
        self.params.end_lap_mm = self.sp_end_lap.value()
        self.params.side_lap_stitch_spacing_mm = self.sp_stitch.value()
        self.params.purlin_support_spacing_mm = self.sp_purlin_s.value()

    def _recalculate(self):
        self._sync_params()
        self.report = CladdingEngine.calculate_layout(self.params)
        self.preview_widget.update_data(self.params, self.report)
        self.lbl_notes.setText("\n".join(self.report.takeoff_notes))

    def _on_apply(self):
        self._sync_params()
        self.report = CladdingEngine.calculate_layout(self.params)
        scene_elements = CladdingEngine.generate_scene_elements(self.params)
        payload = {
            "component_type": 91,
            "component_name": "Roof & Wall Sheeting / Cladding (S91)",
            "parameters": self.params,
            "report": self.report,
            "scene_elements": scene_elements
        }
        self.cladding_applied.emit(payload)
        self.accept()
