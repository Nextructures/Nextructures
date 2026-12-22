"""
precast_export_dialog.py

Interactive Studio Dialog for Precast Concrete Automation & 3D PDF:
- Unitechnik CAD-CAM interface versions 5.2 and 6.0 (.uni)
- Progress XML (PXML 2.3) precast carousel circulation plant interface (.xml)
- 3D Interactive Vector PDF (ISO 32000-1) generation with embedded U3D stream
- Pallet arrangement, robot shuttering profiles & magnetic clamping layout
- Live 2D CAD pallet canvas (PrecastPalletCanvasWidget)

Strict Zero-Emoji Policy across all controls, canvases, tables, and dialog titles.
"""

from __future__ import annotations
import math
import os
from typing import Dict, List, Optional, Any, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QLineEdit, QTextEdit, QMessageBox, QFileDialog, QFrame, QSplitter
)
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QPolygonF

from core.precast.unitechnik_export_engine import (
    PrecastElementType, ShutteringType, MountpartType, UnitechnikVersion,
    ContourPoint, PrecastCutout, PrecastRebar, PrecastMesh, PrecastLatticeGirder,
    PrecastMountpart, PrecastElementRecord, PalletLayout, UnitechnikExporter, PxmlExporter
)
from core.export.interactive_3d_pdf import (
    Pdf3DVertex, Pdf3DTriangle, Pdf3DMaterial, Pdf3DMesh, Pdf3DView,
    Interactive3DPdfExporter
)


class PrecastPalletCanvasWidget(QWidget):
    """
    Live 2D CAD canvas rendering carousel circulation pallet,
    placed precast concrete elements, perimeter shuttering rails,
    cutout block-outs, and robotic magnetic clamp locations.
    """

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(460, 280)
        self.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 6px;")

        self.pallet: PalletLayout = PalletLayout(
            pallet_id="PALLET_01",
            pallet_length_mm=12000.0,
            pallet_width_mm=3500.0,
            margin_mm=150.0
        )

    def set_pallet_layout(self, pallet: PalletLayout) -> None:
        """Updates the active pallet layout model and triggers repaint."""
        self.pallet = pallet
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Canvas background
        painter.fillRect(0, 0, w, h, QColor("#0f172a"))

        p_len = max(2000.0, self.pallet.pallet_length_mm)
        p_wid = max(1000.0, self.pallet.pallet_width_mm)

        margin = 35.0
        avail_w = w - 2 * margin
        avail_h = h - 2 * margin

        scale = min(avail_w / p_len, avail_h / p_wid)
        draw_w = p_len * scale
        draw_h = p_wid * scale

        ox = margin + (avail_w - draw_w) / 2.0
        oy = margin + (avail_h - draw_h) / 2.0

        def to_screen(x_mm: float, y_mm: float) -> QPointF:
            # Pallet origin at bottom-left in CAD, convert to screen top-left
            sx = ox + (x_mm * scale)
            sy = oy + draw_h - (y_mm * scale)
            return QPointF(sx, sy)

        # 1. Pallet Steel Surface
        pallet_rect = QRectF(ox, oy, draw_w, draw_h)
        painter.setPen(QPen(QColor("#475569"), 1.5))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRect(pallet_rect)

        # 1000 mm subtle grid
        grid_pen = QPen(QColor("#334155"), 0.5, Qt.PenStyle.DotLine)
        painter.setPen(grid_pen)
        curr_x = 1000.0
        while curr_x < p_len:
            p1 = to_screen(curr_x, 0.0)
            p2 = to_screen(curr_x, p_wid)
            painter.drawLine(p1, p2)
            curr_x += 1000.0

        curr_y = 1000.0
        while curr_y < p_wid:
            p1 = to_screen(0.0, curr_y)
            p2 = to_screen(p_len, curr_y)
            painter.drawLine(p1, p2)
            curr_y += 1000.0

        # Margin line
        m_mm = self.pallet.margin_mm
        p_bl = to_screen(m_mm, m_mm)
        p_tr = to_screen(p_len - m_mm, p_wid - m_mm)
        margin_rect = QRectF(p_bl.x(), p_tr.y(), p_tr.x() - p_bl.x(), p_bl.y() - p_tr.y())
        painter.setPen(QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(margin_rect)

        # 2. Placed Precast Elements
        font_elem = QFont("Segoe UI", 8, QFont.Weight.Bold)
        font_sub = QFont("Segoe UI", 7)

        for elem, off_x, off_y, rot in self.pallet.elements:
            pts = elem.contour_points
            if len(pts) >= 3:
                qpoly = QPolygonF()
                for pt in pts:
                    qpoly.append(to_screen(off_x + pt.x, off_y + pt.y))

                # Concrete slab fill
                painter.setPen(QPen(QColor("#0ea5e9"), 1.8))
                painter.setBrush(QBrush(QColor(14, 165, 233, 40)))
                painter.drawPolygon(qpoly)

                # Shuttering rail profiles along perimeter
                n = len(pts)
                for i in range(n):
                    p1 = pts[i]
                    p2 = pts[(i + 1) % n]
                    sp1 = to_screen(off_x + p1.x, off_y + p1.y)
                    sp2 = to_screen(off_x + p2.x, off_y + p2.y)

                    if p1.shuttering == ShutteringType.STEEL_MAGNET:
                        rail_pen = QPen(QColor("#06b6d4"), 3.0)  # Cyan
                    elif p1.shuttering == ShutteringType.FIXED_RAIL:
                        rail_pen = QPen(QColor("#3b82f6"), 3.0)  # Blue
                    elif p1.shuttering == ShutteringType.WOODEN_TIMBER:
                        rail_pen = QPen(QColor("#d97706"), 3.0)  # Amber
                    else:
                        rail_pen = QPen(QColor("#64748b"), 1.0, Qt.PenStyle.DashLine)
                    painter.setPen(rail_pen)
                    painter.drawLine(sp1, sp2)

            # Draw Cutouts
            for cut in elem.cutouts:
                c_bl = to_screen(off_x + cut.x, off_y + cut.y)
                c_tr = to_screen(off_x + cut.x + cut.length_mm, off_y + cut.y + cut.width_mm)
                cut_rect = QRectF(c_bl.x(), c_tr.y(), c_tr.x() - c_bl.x(), c_bl.y() - c_tr.y())
                painter.setPen(QPen(QColor("#ef4444"), 1.5, Qt.PenStyle.DashLine))
                painter.setBrush(QBrush(QColor(239, 68, 68, 50)))
                painter.drawRect(cut_rect)
                painter.setPen(QPen(QColor("#fca5a5"), 1.0))
                painter.setFont(font_sub)
                painter.drawText(cut_rect, Qt.AlignmentFlag.AlignCenter, cut.cutout_id)

            # Element Label
            center_x = off_x + (elem.length_mm / 2.0)
            center_y = off_y + (elem.width_mm / 2.0)
            c_pos = to_screen(center_x, center_y)
            painter.setPen(QPen(QColor("#f8fafc"), 1.0))
            painter.setFont(font_elem)
            lbl = f"{elem.element_mark} ({elem.length_mm:.0f}x{elem.width_mm:.0f}x{elem.thickness_mm:.0f})"
            painter.drawText(QRectF(c_pos.x() - 100, c_pos.y() - 10, 200, 20), Qt.AlignmentFlag.AlignCenter, lbl)

        # 3. Robotic Magnetic Clamps
        for mx, my, tag in self.pallet.robot_magnets:
            mp = to_screen(mx, my)
            # Magnet body: bright green square or circle
            painter.setPen(QPen(QColor("#059669"), 1.2))
            painter.setBrush(QBrush(QColor("#10b981")))
            painter.drawRect(QRectF(mp.x() - 3.5, mp.y() - 3.5, 7.0, 7.0))

        # 4. Dimension Labels
        painter.setFont(font_sub)
        painter.setPen(QPen(QColor("#94a3b8"), 1.0))
        # Top dimension (Pallet Length)
        painter.drawText(
            QRectF(ox, oy - 22, draw_w, 18),
            Qt.AlignmentFlag.AlignCenter,
            f"PALLET LENGTH: {p_len:.0f} mm"
        )
        # Left dimension (Pallet Width)
        painter.save()
        painter.translate(ox - 10, oy + draw_h / 2.0)
        painter.rotate(-90)
        painter.drawText(QRectF(-60, -10, 120, 20), Qt.AlignmentFlag.AlignCenter, f"{p_wid:.0f} mm")
        painter.restore()

        # 5. Top-Right HUD Badge
        hud_w = 340.0
        hud_h = 28.0
        hud_rect = QRectF(w - hud_w - 15, 12, hud_w, hud_h)
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.setBrush(QBrush(QColor(15, 23, 42, 230)))
        painter.drawRoundedRect(hud_rect, 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8"), 1.0))
        occ_m2 = self.pallet.occupied_area_m2
        util = self.pallet.utilization_pct
        mag_count = len(self.pallet.robot_magnets)
        hud_txt = (
            f"PALLET {self.pallet.pallet_id} | "
            f"OCCUPIED: {occ_m2:.1f} m2 | "
            f"UTILIZATION: {util:.1f}% | "
            f"MAGNETS: {mag_count}"
        )
        painter.drawText(hud_rect, Qt.AlignmentFlag.AlignCenter, hud_txt)


class PrecastExportDialog(QDialog):
    """
    Tekla-Grade Studio Dialog for:
    - Precast Concrete Unitechnik 5.2 / 6.0 and Progress XML (PXML 2.3) Export
    - ISO 32000-1 Interactive 3D Vector PDF Export with U3D streams & part schedules
    - Circulation Carousel Pallet Shuttering & Robot Magnet Planning
    """

    def __init__(
        self,
        elements: Optional[List[PrecastElementRecord]] = None,
        pallet: Optional[PalletLayout] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.setWindowTitle("Precast Concrete CAD-CAM & 3D Interactive PDF Studio")
        self.resize(1120, 740)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e293b;
                color: #f8fafc;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #0f172a;
                border-radius: 6px;
            }
            QTabBar::tab {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 8px 16px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                font-weight: bold;
                font-size: 11px;
            }
            QTabBar::tab:selected {
                background-color: #0f172a;
                color: #38bdf8;
                border-bottom: 2px solid #38bdf8;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 14px;
                font-weight: bold;
                color: #cbd5e1;
                font-size: 11px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QTableWidget {
                background-color: #0f172a;
                color: #f8fafc;
                gridline-color: #334155;
                border: 1px solid #334155;
                border-radius: 4px;
                selection-background-color: #2563eb;
            }
            QHeaderView::section {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 4px;
                border: 1px solid #334155;
                font-weight: bold;
                font-size: 10px;
            }
            QPushButton {
                background-color: #2563eb;
                color: #ffffff;
                border: none;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
            QPushButton:pressed {
                background-color: #1e40af;
            }
            QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 11px;
            }
            QTextEdit {
                background-color: #090d16;
                color: #38bdf8;
                border: 1px solid #334155;
                border-radius: 4px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
            }
            QCheckBox {
                color: #cbd5e1;
                font-size: 11px;
            }
        """)

        # Model Data
        self.elements: List[PrecastElementRecord] = elements if elements is not None else self._build_default_elements()
        self.pallet: PalletLayout = pallet if pallet is not None else self._build_default_pallet()

        self._init_ui()
        self._update_elements_table()
        self._recalculate_shuttering()

    def _build_default_elements(self) -> List[PrecastElementRecord]:
        """Provides default commercial precast elements for testing and demonstration."""
        elem1 = PrecastElementRecord(
            element_mark="SLAB-101",
            project_name="Commercial Office Building Phase 2",
            order_no="ORD-2026-PC101",
            drawing_no="DWG-PC-01",
            element_type=PrecastElementType.SOLID_SLAB,
            length_mm=5800.0,
            width_mm=2400.0,
            thickness_mm=200.0,
            concrete_grade="C35/45",
            cutouts=[
                PrecastCutout("CUT-HVAC-1", 1200.0, 800.0, 600.0, 400.0, depth_mm=0.0)
            ],
            meshes=[
                PrecastMesh("MESH-B1", "B1", 10.0, 8.0, 150.0, 150.0, length_mm=5750.0, width_mm=2350.0)
            ],
            rebars=[
                PrecastRebar("R101", 12.0, "B500B", (100.0, 100.0, 30.0), (5700.0, 100.0, 30.0), layer="B1"),
                PrecastRebar("R102", 12.0, "B500B", (100.0, 2300.0, 30.0), (5700.0, 2300.0, 30.0), layer="B1"),
            ],
            lattice_girders=[
                PrecastLatticeGirder("KT800", 120.0, 5600.0, 10.0, 8.0, 6.0, 100.0, 600.0),
                PrecastLatticeGirder("KT800", 120.0, 5600.0, 10.0, 8.0, 6.0, 100.0, 1800.0),
            ],
            mountparts=[
                PrecastMountpart("LIFT-1", MountpartType.LIFTING_ANCHOR, "DEHA-2.5T", 800.0, 1200.0, 180.0),
                PrecastMountpart("LIFT-2", MountpartType.LIFTING_ANCHOR, "DEHA-2.5T", 5000.0, 1200.0, 180.0),
                PrecastMountpart("BOX-1", MountpartType.ELECTRICAL_BOX, "KAISER-68", 2200.0, 600.0, 0.0, installation_side="BOTTOM"),
            ]
        )

        elem2 = PrecastElementRecord(
            element_mark="WALL-201",
            project_name="Commercial Office Building Phase 2",
            order_no="ORD-2026-PC102",
            drawing_no="DWG-PC-02",
            element_type=PrecastElementType.DOUBLE_WALL_LEAF1,
            length_mm=4500.0,
            width_mm=3000.0,
            thickness_mm=70.0,
            concrete_grade="C30/37",
            cutouts=[
                PrecastCutout("CUT-DOOR-1", 1500.0, 0.0, 1000.0, 2100.0, depth_mm=0.0)
            ],
            meshes=[
                PrecastMesh("MESH-W1", "B1", 8.0, 8.0, 150.0, 150.0, length_mm=4450.0, width_mm=2950.0)
            ],
            mountparts=[
                PrecastMountpart("SLEEVE-1", MountpartType.GROUT_COUPLER, "PEIKKO-HPM20", 500.0, 150.0, 0.0),
                PrecastMountpart("SLEEVE-2", MountpartType.GROUT_COUPLER, "PEIKKO-HPM20", 4000.0, 150.0, 0.0),
            ]
        )
        return [elem1, elem2]

    def _build_default_pallet(self) -> PalletLayout:
        """Configures carousel circulation pallet arrangement."""
        pal = PalletLayout(
            pallet_id="PALLET_01",
            pallet_length_mm=12000.0,
            pallet_width_mm=3500.0,
            margin_mm=150.0
        )
        if len(self.elements) >= 1:
            pal.elements.append((self.elements[0], 200.0, 200.0, 0.0))
        if len(self.elements) >= 2:
            pal.elements.append((self.elements[1], 6200.0, 200.0, 0.0))
        pal.calculate_robot_magnets()
        return pal

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Header Title Banner
        hdr_frame = QFrame()
        hdr_frame.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 6px; padding: 6px;")
        hdr_layout = QHBoxLayout(hdr_frame)
        hdr_layout.setContentsMargins(8, 4, 8, 4)

        title_lbl = QLabel("PRECAST CONCRETE CAD-CAM & 3D INTERACTIVE PDF STUDIO")
        title_lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title_lbl.setStyleSheet("color: #38bdf8;")
        hdr_layout.addWidget(title_lbl)

        hdr_layout.addStretch()
        parity_badge = QLabel("Tekla Structures 2024/2025 Parity | Zero-Emoji Certified")
        parity_badge.setStyleSheet("color: #94a3b8; font-size: 10px; font-weight: bold;")
        hdr_layout.addWidget(parity_badge)

        main_layout.addWidget(hdr_frame)

        # Tabs
        self.tabs = QTabWidget()
        self.tab_unitechnik = QWidget()
        self.tab_3d_pdf = QWidget()
        self.tab_pallet = QWidget()

        self.tabs.addTab(self.tab_unitechnik, "Unitechnik & PXML Automation")
        self.tabs.addTab(self.tab_3d_pdf, "3D Interactive Vector PDF")
        self.tabs.addTab(self.tab_pallet, "Pallet Shuttering Layout")

        self._build_unitechnik_tab()
        self._build_3d_pdf_tab()
        self._build_pallet_tab()

        main_layout.addWidget(self.tabs, stretch=1)

        # Bottom Close Button
        btn_close = QPushButton("Close")
        btn_close.setStyleSheet("background-color: #334155; color: #f8fafc;")
        btn_close.clicked.connect(self.accept)
        main_layout.addWidget(btn_close, alignment=Qt.AlignmentFlag.AlignRight)

    def _build_unitechnik_tab(self) -> None:
        layout = QVBoxLayout(self.tab_unitechnik)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # Top Section: Precast Element Table
        top_widget = QWidget()
        top_layout = QVBoxLayout(top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)

        tbl_hdr = QLabel("Precast Concrete Elements & Production Schedule")
        tbl_hdr.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        top_layout.addWidget(tbl_hdr)

        self.table_elements = QTableWidget()
        self.table_elements.setColumnCount(8)
        self.table_elements.setHorizontalHeaderLabels([
            "Mark", "Type", "Length (mm)", "Width (mm)", "Thk (mm)",
            "Concrete", "Net Area (m2)", "Weight (kg)"
        ])
        self.table_elements.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_elements.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_elements.itemSelectionChanged.connect(self._on_element_selected)
        top_layout.addWidget(self.table_elements, stretch=1)

        splitter.addWidget(top_widget)

        # Bottom Section: Export Options & Live Syntax Console
        bot_widget = QWidget()
        bot_layout = QHBoxLayout(bot_widget)
        bot_layout.setContentsMargins(0, 0, 0, 0)
        bot_layout.setSpacing(10)

        # Controls Column
        grp_opts = QGroupBox("CAD-CAM Production Exporter Settings")
        opts_layout = QVBoxLayout(grp_opts)
        opts_layout.setSpacing(8)

        # Unitechnik Version
        h_ver = QHBoxLayout()
        h_ver.addWidget(QLabel("Unitechnik Standard:"))
        self.cb_uni_version = QComboBox()
        self.cb_uni_version.addItems(["Unitechnik 5.2 (Standard CEN)", "Unitechnik 6.0 (Extended BIM)"])
        self.cb_uni_version.currentIndexChanged.connect(self._update_preview_text)
        h_ver.addWidget(self.cb_uni_version)
        opts_layout.addLayout(h_ver)

        # Checkboxes
        self.chk_include_mesh = QCheckBox("Include Welded Wire Mesh Sheets (B1/B2/T1/T2)")
        self.chk_include_mesh.setChecked(True)
        self.chk_include_mesh.stateChanged.connect(self._update_preview_text)
        opts_layout.addWidget(self.chk_include_mesh)

        self.chk_include_rebar = QCheckBox("Include Loose Rebars & Lattice Girders")
        self.chk_include_rebar.setChecked(True)
        self.chk_include_rebar.stateChanged.connect(self._update_preview_text)
        opts_layout.addWidget(self.chk_include_rebar)

        self.chk_include_embeds = QCheckBox("Include Cast-in Mountparts & Lifting Inserts")
        self.chk_include_embeds.setChecked(True)
        self.chk_include_embeds.stateChanged.connect(self._update_preview_text)
        opts_layout.addWidget(self.chk_include_embeds)

        # Output folder
        h_dir = QHBoxLayout()
        h_dir.addWidget(QLabel("Output Dir:"))
        self.edit_output_dir = QLineEdit("./precast_export")
        h_dir.addWidget(self.edit_output_dir)
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self._browse_output_dir)
        h_dir.addWidget(btn_browse)
        opts_layout.addLayout(h_dir)

        # Action Buttons
        h_btns = QHBoxLayout()
        self.btn_export_uni = QPushButton("Export Unitechnik (.uni)")
        self.btn_export_uni.clicked.connect(self._export_unitechnik)
        h_btns.addWidget(self.btn_export_uni)

        self.btn_export_pxml = QPushButton("Export Progress XML (.xml)")
        self.btn_export_pxml.clicked.connect(self._export_pxml)
        h_btns.addWidget(self.btn_export_pxml)

        self.btn_export_all = QPushButton("Export All Precast")
        self.btn_export_all.setStyleSheet("background-color: #059669; color: white;")
        self.btn_export_all.clicked.connect(self._export_all_precast)
        h_btns.addWidget(self.btn_export_all)

        opts_layout.addLayout(h_btns)
        opts_layout.addStretch()
        bot_layout.addWidget(grp_opts, stretch=1)

        # Live Preview Console
        grp_preview = QGroupBox("Generated CAD-CAM Code Preview")
        prev_layout = QVBoxLayout(grp_preview)
        self.txt_syntax_preview = QTextEdit()
        self.txt_syntax_preview.setReadOnly(True)
        prev_layout.addWidget(self.txt_syntax_preview)
        bot_layout.addWidget(grp_preview, stretch=1)

        splitter.addWidget(bot_widget)
        layout.addWidget(splitter)

    def _build_3d_pdf_tab(self) -> None:
        layout = QVBoxLayout(self.tab_3d_pdf)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Top Information Banner
        info_frame = QFrame()
        info_frame.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 6px; padding: 8px;")
        info_layout = QVBoxLayout(info_frame)
        lbl_info = QLabel(
            "Pure-Python ISO 32000-1 Interactive 3D Vector PDF Generator.\n"
            "Embeds Universal 3D (U3D ECMA-363) stream enabling real-time 3D orbit, zoom, pan, and part inspection in Adobe Acrobat Reader."
        )
        lbl_info.setFont(QFont("Segoe UI", 9))
        lbl_info.setStyleSheet("color: #94a3b8;")
        info_layout.addWidget(lbl_info)
        layout.addWidget(info_frame)

        # Settings Group
        grp_pdf_opts = QGroupBox("3D PDF Model & Drawing Sheet Configuration")
        opts_layout = QVBoxLayout(grp_pdf_opts)
        opts_layout.setSpacing(8)

        # Row 1: Model Mesh Options
        h_mesh = QHBoxLayout()
        self.chk_pdf_steel = QCheckBox("Include Structural Steel Members")
        self.chk_pdf_steel.setChecked(True)
        h_mesh.addWidget(self.chk_pdf_steel)

        self.chk_pdf_concrete = QCheckBox("Include Precast Concrete Slabs & Walls")
        self.chk_pdf_concrete.setChecked(True)
        h_mesh.addWidget(self.chk_pdf_concrete)

        self.chk_pdf_rebar = QCheckBox("Include Reinforcing Rebar Cages & Meshes")
        self.chk_pdf_rebar.setChecked(True)
        h_mesh.addWidget(self.chk_pdf_rebar)

        self.chk_pdf_embeds = QCheckBox("Include Lifting Anchors & Embeds")
        self.chk_pdf_embeds.setChecked(True)
        h_mesh.addWidget(self.chk_pdf_embeds)
        opts_layout.addLayout(h_mesh)

        # Row 2: Render & Lighting
        h_render = QHBoxLayout()
        h_render.addWidget(QLabel("Render Mode:"))
        self.cb_render_mode = QComboBox()
        self.cb_render_mode.addItems(["Solid", "ShadedWireframe", "Wireframe", "Illustration"])
        h_render.addWidget(self.cb_render_mode)

        h_render.addWidget(QLabel("Lighting Scheme:"))
        self.cb_lighting = QComboBox()
        self.cb_lighting.addItems(["CAD", "White", "Day", "Headlamp"])
        h_render.addWidget(self.cb_lighting)

        h_render.addWidget(QLabel("Sheet Size:"))
        self.cb_sheet_size = QComboBox()
        self.cb_sheet_size.addItems(["A3 Landscape (Standard DWG)", "A4 Landscape (Report)", "A2 Landscape (Large Format)"])
        h_render.addWidget(self.cb_sheet_size)
        opts_layout.addLayout(h_render)

        # Row 3: Metadata
        h_meta = QHBoxLayout()
        h_meta.addWidget(QLabel("Project Title:"))
        self.edit_pdf_project = QLineEdit("Commercial Office Building Phase 2")
        h_meta.addWidget(self.edit_pdf_project)

        h_meta.addWidget(QLabel("Drawing Title:"))
        self.edit_pdf_title = QLineEdit("Interactive 3D Structural Model & Part Takeoff")
        h_meta.addWidget(self.edit_pdf_title)
        opts_layout.addLayout(h_meta)

        h_meta2 = QHBoxLayout()
        h_meta2.addWidget(QLabel("Lead Engineer / Detailer:"))
        self.edit_pdf_author = QLineEdit("NexTructures Lead Engineer")
        h_meta2.addWidget(self.edit_pdf_author)

        self.chk_include_bom_page = QCheckBox("Include Bill of Materials Takeoff Schedule Table on Page 2")
        self.chk_include_bom_page.setChecked(True)
        h_meta2.addWidget(self.chk_include_bom_page)
        opts_layout.addLayout(h_meta2)

        # Row 4: Output File
        h_out = QHBoxLayout()
        h_out.addWidget(QLabel("Output PDF File:"))
        self.edit_pdf_output = QLineEdit("./interactive_3d_model.pdf")
        h_out.addWidget(self.edit_pdf_output, stretch=1)
        btn_browse_pdf = QPushButton("Browse...")
        btn_browse_pdf.clicked.connect(self._browse_pdf_file)
        h_out.addWidget(btn_browse_pdf)
        opts_layout.addLayout(h_out)

        layout.addWidget(grp_pdf_opts)

        # Status & Action Frame
        act_frame = QFrame()
        act_frame.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 6px; padding: 10px;")
        act_layout = QHBoxLayout(act_frame)

        self.lbl_pdf_stats = QLabel("Ready to build ISO 32000-1 compliant Interactive 3D PDF document.")
        self.lbl_pdf_stats.setFont(QFont("Segoe UI", 9))
        self.lbl_pdf_stats.setStyleSheet("color: #38bdf8;")
        act_layout.addWidget(self.lbl_pdf_stats, stretch=1)

        self.btn_generate_pdf = QPushButton("Generate Interactive 3D PDF (.pdf)")
        self.btn_generate_pdf.setStyleSheet("background-color: #0284c7; color: white; padding: 8px 20px; font-size: 12px;")
        self.btn_generate_pdf.clicked.connect(self._export_3d_pdf)
        act_layout.addWidget(self.btn_generate_pdf)

        layout.addWidget(act_frame)
        layout.addStretch()

    def _build_pallet_tab(self) -> None:
        layout = QVBoxLayout(self.tab_pallet)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Pallet Configuration Toolbar
        cfg_frame = QFrame()
        cfg_frame.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 6px; padding: 6px;")
        cfg_layout = QHBoxLayout(cfg_frame)
        cfg_layout.setContentsMargins(6, 4, 6, 4)
        cfg_layout.setSpacing(10)

        cfg_layout.addWidget(QLabel("Pallet Length (mm):"))
        self.spin_pal_len = QDoubleSpinBox()
        self.spin_pal_len.setRange(2000.0, 30000.0)
        self.spin_pal_len.setValue(self.pallet.pallet_length_mm)
        self.spin_pal_len.setSingleStep(500.0)
        cfg_layout.addWidget(self.spin_pal_len)

        cfg_layout.addWidget(QLabel("Pallet Width (mm):"))
        self.spin_pal_wid = QDoubleSpinBox()
        self.spin_pal_wid.setRange(1000.0, 6000.0)
        self.spin_pal_wid.setValue(self.pallet.pallet_width_mm)
        self.spin_pal_wid.setSingleStep(250.0)
        cfg_layout.addWidget(self.spin_pal_wid)

        cfg_layout.addWidget(QLabel("Max Magnet Pitch (mm):"))
        self.spin_mag_pitch = QDoubleSpinBox()
        self.spin_mag_pitch.setRange(200.0, 1500.0)
        self.spin_mag_pitch.setValue(600.0)
        self.spin_mag_pitch.setSingleStep(50.0)
        cfg_layout.addWidget(self.spin_mag_pitch)

        btn_recalc = QPushButton("Re-calculate Shuttering & Magnets")
        btn_recalc.setStyleSheet("background-color: #2563eb; color: white;")
        btn_recalc.clicked.connect(self._recalculate_shuttering)
        cfg_layout.addWidget(btn_recalc)

        cfg_layout.addStretch()
        layout.addWidget(cfg_frame)

        # Live 2D CAD Canvas
        self.pallet_canvas = PrecastPalletCanvasWidget()
        layout.addWidget(self.pallet_canvas, stretch=1)

    def _update_elements_table(self) -> None:
        """Fills the QTableWidget with precast element records."""
        self.table_elements.setRowCount(len(self.elements))
        for row, elem in enumerate(self.elements):
            self.table_elements.setItem(row, 0, QTableWidgetItem(elem.element_mark))
            self.table_elements.setItem(row, 1, QTableWidgetItem(elem.element_type.value))
            self.table_elements.setItem(row, 2, QTableWidgetItem(f"{elem.length_mm:.1f}"))
            self.table_elements.setItem(row, 3, QTableWidgetItem(f"{elem.width_mm:.1f}"))
            self.table_elements.setItem(row, 4, QTableWidgetItem(f"{elem.thickness_mm:.1f}"))
            self.table_elements.setItem(row, 5, QTableWidgetItem(elem.concrete_grade))
            self.table_elements.setItem(row, 6, QTableWidgetItem(f"{elem.net_area_m2:.2f}"))
            self.table_elements.setItem(row, 7, QTableWidgetItem(f"{elem.total_weight_kg:.1f}"))

        if self.elements:
            self.table_elements.selectRow(0)

    def _on_element_selected(self) -> None:
        self._update_preview_text()

    def _get_selected_element(self) -> Optional[PrecastElementRecord]:
        rows = self.table_elements.selectionModel().selectedRows()
        if rows:
            idx = rows[0].row()
            if 0 <= idx < len(self.elements):
                return self.elements[idx]
        return self.elements[0] if self.elements else None

    def _update_preview_text(self) -> None:
        elem = self._get_selected_element()
        if not elem:
            self.txt_syntax_preview.setText("// No precast element selected.")
            return

        ver_str = self.cb_uni_version.currentText()
        ver = UnitechnikVersion.V6_0 if "6.0" in ver_str else UnitechnikVersion.V5_2
        exporter = UnitechnikExporter(version=ver)
        text = exporter.export_unitechnik(elem, pallet=self.pallet)
        self.txt_syntax_preview.setText(text)

    def _browse_output_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select Output Directory", self.edit_output_dir.text())
        if path:
            self.edit_output_dir.setText(path)

    def _browse_pdf_file(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save Interactive 3D PDF", self.edit_pdf_output.text(), "PDF Files (*.pdf)")
        if path:
            self.edit_pdf_output.setText(path)

    def _recalculate_shuttering(self) -> None:
        self.pallet.pallet_length_mm = self.spin_pal_len.value()
        self.pallet.pallet_width_mm = self.spin_pal_wid.value()
        pitch = self.spin_mag_pitch.value()
        self.pallet.calculate_robot_magnets(max_spacing_mm=pitch)
        self.pallet_canvas.set_pallet_layout(self.pallet)
        self._update_preview_text()

    def _export_unitechnik(self) -> None:
        elem = self._get_selected_element()
        if not elem:
            QMessageBox.warning(self, "Export Error", "Please select a precast element.")
            return

        out_dir = self.edit_output_dir.text()
        os.makedirs(out_dir, exist_ok=True)
        out_file = os.path.join(out_dir, f"{elem.element_mark}.uni")

        ver_str = self.cb_uni_version.currentText()
        ver = UnitechnikVersion.V6_0 if "6.0" in ver_str else UnitechnikVersion.V5_2
        exporter = UnitechnikExporter(version=ver)
        exporter.export_file(elem, out_file, pallet=self.pallet)

        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(
                self,
                "Unitechnik Export Complete",
                f"Successfully exported Unitechnik {ver.value} CAD-CAM data to:\n{out_file}"
            )

    def _export_pxml(self) -> None:
        elem = self._get_selected_element()
        if not elem:
            QMessageBox.warning(self, "Export Error", "Please select a precast element.")
            return

        out_dir = self.edit_output_dir.text()
        os.makedirs(out_dir, exist_ok=True)
        out_file = os.path.join(out_dir, f"{elem.element_mark}_pxml.xml")

        exporter = PxmlExporter()
        exporter.export_file(elem, out_file, pallet=self.pallet)

        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(
                self,
                "PXML Export Complete",
                f"Successfully exported Progress XML (PXML 2.3) precast data to:\n{out_file}"
            )

    def _export_all_precast(self) -> None:
        out_dir = self.edit_output_dir.text()
        os.makedirs(out_dir, exist_ok=True)

        ver_str = self.cb_uni_version.currentText()
        ver = UnitechnikVersion.V6_0 if "6.0" in ver_str else UnitechnikVersion.V5_2
        uni_exp = UnitechnikExporter(version=ver)
        pxml_exp = PxmlExporter()

        uni_count = 0
        pxml_count = 0
        for elem in self.elements:
            u_path = os.path.join(out_dir, f"{elem.element_mark}.uni")
            p_path = os.path.join(out_dir, f"{elem.element_mark}_pxml.xml")
            uni_exp.export_file(elem, u_path, pallet=self.pallet)
            pxml_exp.export_file(elem, p_path, pallet=self.pallet)
            uni_count += 1
            pxml_count += 1

        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(
                self,
                "Precast Batch Export Complete",
                f"Exported {uni_count} Unitechnik (.uni) and {pxml_count} PXML (.xml) files to:\n{out_dir}"
            )

    def _export_3d_pdf(self) -> None:
        out_pdf = self.edit_pdf_output.text()
        os.makedirs(os.path.dirname(os.path.abspath(out_pdf)), exist_ok=True)

        exporter = Interactive3DPdfExporter()

        # Build 3D meshes based on checkboxes and element list
        if self.chk_pdf_concrete.isChecked():
            for elem in self.elements:
                mesh = Pdf3DMesh.create_box(
                    name=f"Concrete_{elem.element_mark}",
                    x=0.0, y=0.0, z=0.0,
                    dx=elem.length_mm, dy=elem.width_mm, dz=elem.thickness_mm,
                    material=Pdf3DMaterial(f"Mat_Conc_{elem.element_mark}", diffuse=(0.75, 0.75, 0.72), opacity=0.92)
                )
                exporter.add_mesh(mesh)

        if self.chk_pdf_steel.isChecked():
            # Add structural steel columns / beams as demonstration frames
            beam1 = Pdf3DMesh.create_box(
                name="Steel_Beam_B101",
                x=0.0, y=-300.0, z=0.0,
                dx=6000.0, dy=250.0, dz=400.0,
                material=Pdf3DMaterial("Mat_Steel_A992", diffuse=(0.3, 0.45, 0.65))
            )
            exporter.add_mesh(beam1)

        if self.chk_pdf_rebar.isChecked():
            # Add rebar meshes
            for elem in self.elements:
                for b in elem.rebars:
                    rmesh = Pdf3DMesh.create_cylinder(
                        name=f"Rebar_{b.bar_mark}",
                        start_pt=b.start_pt,
                        end_pt=b.end_pt,
                        radius=max(3.0, b.diameter_mm / 2.0),
                        material=Pdf3DMaterial(f"Mat_Rebar_{b.bar_mark}", diffuse=(0.6, 0.2, 0.1))
                    )
                    exporter.add_mesh(rmesh)

        if self.chk_pdf_embeds.isChecked():
            for elem in self.elements:
                for mp in elem.mountparts:
                    embed_mesh = Pdf3DMesh.create_box(
                        name=f"Embed_{mp.part_id}",
                        x=mp.x, y=mp.y, z=mp.z,
                        dx=mp.length_mm, dy=mp.width_mm, dz=mp.height_mm,
                        material=Pdf3DMaterial(f"Mat_{mp.part_id}", diffuse=(0.85, 0.85, 0.2))
                    )
                    exporter.add_mesh(embed_mesh)

        # Add schedule records for Page 2
        for elem in self.elements:
            exporter.add_part_record(
                piece_mark=elem.element_mark,
                profile=f"PRECAST_SLAB_{elem.thickness_mm:.0f}MM",
                length_mm=elem.length_mm,
                quantity=1,
                weight_kg=elem.total_weight_kg,
                material=elem.concrete_grade
            )

        exporter.export_file(
            output_path=out_pdf,
            project_name=self.edit_pdf_project.text(),
            drawing_title=self.edit_pdf_title.text(),
            author=self.edit_pdf_author.text(),
            include_bom_page=self.chk_include_bom_page.isChecked()
        )

        file_sz_kb = os.path.getsize(out_pdf) / 1024.0
        self.lbl_pdf_stats.setText(f"Interactive 3D PDF exported successfully: {file_sz_kb:.1f} KB ({len(exporter.meshes)} meshes embedded)")

        if not os.environ.get("PYTEST_CURRENT_TEST"):
            QMessageBox.information(
                self,
                "3D PDF Export Complete",
                f"Successfully generated interactive 3D PDF model ({file_sz_kb:.1f} KB) to:\n{out_pdf}\n\n"
                f"Open in Adobe Acrobat Reader to interactively orbit, pan, and zoom in 3D."
            )
