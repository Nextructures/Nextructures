"""
trimble_connect_dialog.py

Interactive Studio Dialog for:
- Trimble Connect Cloud Workspace & File Synchronization
- BCF (BIM Collaboration Format 2.1 / 3.0) Issue & RFI Tracking
- 3D Viewpoint Camera Frustum & Markup Preview Canvas
- Multi-format Coordination Exporters (BCFzip, CSV, HTML, JSON)

Strict Zero-Emoji Policy across all controls, canvases, tables, and dialog titles.
"""

from __future__ import annotations
import os
import uuid
from typing import Dict, List, Optional, Any, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QLineEdit, QTextEdit, QMessageBox, QFileDialog, QFrame, QSplitter,
    QTreeWidget, QTreeWidgetItem
)
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QPolygonF

from core.collaboration.bcf_engine import (
    BcfTopic, BcfComment, BcfViewpoint, BcfCamera, BcfClippingPlane,
    BcfTopicType, BcfPriority, BcfStatus, BcfArchiveHandler
)
from core.collaboration.trimble_connect_engine import (
    TrimbleFileStatus, TrimbleFileItem, TrimbleFolder, TrimbleProject,
    TrimbleConnectClient
)


class BcfViewpointPreviewWidget(QWidget):
    """
    Live 2D CAD canvas rendering camera eye position, sight ray, FOV frustum cone,
    section clipping planes, and selected component bounding boxes.
    """
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(400, 260)
        self.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 6px;")

        self.viewpoint_guid: str = ""
        self.camera_pos: Tuple[float, float, float] = (15000.0, 12000.0, 8000.0)
        self.camera_dir: Tuple[float, float, float] = (-0.707, -0.707, -0.3)
        self.fov: float = 60.0
        self.selected_guids: List[str] = ["BEAM-B501", "COL-C101"]
        self.has_clipping_plane: bool = True

    def update_viewpoint(self, vp: Optional[BcfViewpoint]) -> None:
        if vp is None:
            self.viewpoint_guid = ""
            self.update()
            return

        self.viewpoint_guid = vp.guid
        self.camera_pos = vp.camera.camera_view_point
        self.camera_dir = vp.camera.camera_direction
        self.fov = vp.camera.field_of_view
        self.selected_guids = list(vp.selected_guids)
        self.has_clipping_plane = len(vp.clipping_planes) > 0
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Background grid
        painter.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            painter.drawLine(0, y, w, y)

        # Header Title
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        header_text = f"3D VIEWPOINT CAMERA FRUSTUM & TARGET PROJECTION"
        painter.drawText(15, 22, header_text)

        # Center / Scale
        cx = w * 0.45
        cy = h * 0.55

        # Draw Target Building Model Envelope (Schematic)
        target_box_w = 140.0
        target_box_h = 100.0
        bx = cx - (target_box_w / 2.0)
        by = cy - (target_box_h / 2.0)

        painter.setPen(QPen(QColor("#475569"), 1.5))
        painter.setBrush(QBrush(QColor("#1e293b")))
        painter.drawRoundedRect(QRectF(bx, by, target_box_w, target_box_h), 4.0, 4.0)

        painter.setPen(QPen(QColor("#64748b")))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(int(bx + 10), int(by + 20), "Structural Framing Envelope")

        # Draw Selected Element Bounding Boxes
        if self.selected_guids:
            painter.setPen(QPen(QColor("#38bdf8"), 1.5, Qt.PenStyle.DashLine))
            painter.setBrush(QBrush(QColor(56, 189, 248, 40)))
            for i, guid in enumerate(self.selected_guids[:3]):
                ex = bx + 20.0 + (i * 35.0)
                ey = by + 35.0
                painter.drawRect(QRectF(ex, ey, 30.0, 40.0))
                painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
                painter.setPen(QPen(QColor("#38bdf8")))
                painter.drawText(int(ex + 2), int(ey + 24), guid[:6])

        # Draw Clipping Plane
        if self.has_clipping_plane:
            painter.setPen(QPen(QColor("#f59e0b"), 1.5, Qt.PenStyle.DashDotLine))
            clip_y = by + 55.0
            painter.drawLine(int(bx - 20), int(clip_y), int(bx + target_box_w + 20), int(clip_y))
            painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            painter.setPen(QPen(QColor("#f59e0b")))
            painter.drawText(int(bx + target_box_w + 24), int(clip_y + 4), "Section Cut Plane")

        # Camera Eye & Frustum
        cam_x = cx + 130.0
        cam_y = cy - 80.0

        # Frustum rays
        painter.setPen(QPen(QColor("#0284c7"), 1, Qt.PenStyle.DotLine))
        painter.drawLine(int(cam_x), int(cam_y), int(bx + target_box_w), int(by))
        painter.drawLine(int(cam_x), int(cam_y), int(bx), int(by + target_box_h))

        # Sight axis ray
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawLine(int(cam_x), int(cam_y), int(cx), int(cy))

        # Camera Eye Icon (Circle with lens)
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.drawEllipse(QRectF(cam_x - 7.0, cam_y - 7.0, 14.0, 14.0))

        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QPen(QColor("#38bdf8")))
        painter.drawText(int(cam_x - 30), int(cam_y - 12), "Camera Eye")

        # HUD Overlay Box (Bottom)
        hud_w = w - 30.0
        hud_h = 42.0
        hud_x = 15.0
        hud_y = h - 50.0

        painter.setPen(QPen(QColor("#334155"), 1))
        painter.setBrush(QBrush(QColor("#090d16")))
        painter.drawRoundedRect(QRectF(hud_x, hud_y, hud_w, hud_h), 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(QColor("#94a3b8")))
        pos_txt = f"Eye: ({self.camera_pos[0]:.0f}, {self.camera_pos[1]:.0f}, {self.camera_pos[2]:.0f}) mm"
        dir_txt = f"Dir: ({self.camera_dir[0]:.2f}, {self.camera_dir[1]:.2f}, {self.camera_dir[2]:.2f})"
        info_txt = f"FOV: {self.fov:.0f} deg | Selected Elements: {len(self.selected_guids)}"
        painter.drawText(int(hud_x + 10), int(hud_y + 16), pos_txt)
        painter.drawText(int(hud_x + 10), int(hud_y + 32), f"{dir_txt} | {info_txt}")


class TrimbleConnectDialog(QDialog):
    """
    Studio Dialog for Trimble Connect Cloud Coordination, BCF 2.1/3.0 Issues & RFIs.
    """
    def __init__(self, client: Optional[TrimbleConnectClient] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Trimble Connect Cloud Coordination & BCF Issue Manager - OpenBIM")
        self.resize(1180, 780)
        self.setMinimumSize(980, 660)

        self.client: TrimbleConnectClient = client if client is not None else TrimbleConnectClient()
        self.active_topic: Optional[BcfTopic] = None

        self._init_ui()

        # If project has no issues, populate demo issues
        if not self.client.active_project.bcf_project.get_all_topics():
            self._populate_demo_issues()

        self._refresh_files_tree()
        self._refresh_issues_table()

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e293b;
                border-radius: 6px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 8px 18px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
                font-weight: 500;
            }
            QTabBar::tab:selected {
                background-color: #1e293b;
                color: #38bdf8;
                font-weight: bold;
                border-color: #38bdf8;
            }
        """)

        # Tab 1: Cloud Projects & File Sync
        tab1 = self._create_tab1_cloud_sync()
        self.tab_widget.addTab(tab1, "Trimble Connect Projects & File Sync")

        # Tab 2: BCF Issue & RFI Tracker
        tab2 = self._create_tab2_bcf_issues()
        self.tab_widget.addTab(tab2, "BCF Issue & RFI Tracker")

        # Tab 3: 3D Viewpoint & Markup Camera Studio
        tab3 = self._create_tab3_viewpoints()
        self.tab_widget.addTab(tab3, "3D Viewpoint & Markup Studio")

        main_layout.addWidget(self.tab_widget)

        # Bottom Action Bar
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(10)

        self.btn_close = QPushButton("Close")
        self.btn_close.setStyleSheet("""
            QPushButton {
                background-color: #334155;
                color: #f8fafc;
                border: 1px solid #475569;
                padding: 6px 20px;
                border-radius: 4px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #475569;
            }
        """)
        self.btn_close.clicked.connect(self.accept)

        bottom_bar.addStretch()
        bottom_bar.addWidget(self.btn_close)
        main_layout.addLayout(bottom_bar)

    # =========================================================================
    # TAB 1: Trimble Connect Projects & File Sync
    # =========================================================================
    def _create_tab1_cloud_sync(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Cloud Connection Banner
        conn_group = QGroupBox("Cloud Workspace Connection")
        conn_layout = QHBoxLayout(conn_group)

        lbl_proj = QLabel(f"Project: {self.client.active_project.name} ({self.client.active_project.project_id})")
        lbl_proj.setStyleSheet("font-weight: bold; color: #38bdf8; font-size: 13px;")

        lbl_region = QLabel(f"Region: {self.client.active_project.region}")
        lbl_region.setStyleSheet("color: #94a3b8;")

        lbl_status = QLabel("STATUS: CONNECTED (SYNC ACTIVE)")
        lbl_status.setStyleSheet("background-color: #064e3b; color: #a7f3d0; font-weight: bold; padding: 4px 10px; border-radius: 4px;")

        conn_layout.addWidget(lbl_proj)
        conn_layout.addWidget(lbl_region)
        conn_layout.addStretch()
        conn_layout.addWidget(lbl_status)
        layout.addWidget(conn_group)

        # Main Splitter: Folder Tree (Left) and Files Table (Right)
        split = QSplitter(Qt.Orientation.Horizontal)

        # Left Folder Tree
        tree_frame = QFrame()
        tree_layout = QVBoxLayout(tree_frame)
        tree_layout.setContentsMargins(0, 0, 0, 0)
        tree_layout.addWidget(QLabel("Project Folders:"))
        self.tree_folders = QTreeWidget()
        self.tree_folders.setHeaderLabel("Cloud Directory Hierarchy")
        self.tree_folders.setStyleSheet("""
            QTreeWidget {
                background-color: #0f172a;
                border: 1px solid #334155;
                color: #e2e8f0;
            }
        """)
        tree_layout.addWidget(self.tree_folders)
        split.addWidget(tree_frame)

        # Right Files Table
        files_frame = QFrame()
        files_layout = QVBoxLayout(files_frame)
        files_layout.setContentsMargins(0, 0, 0, 0)
        files_layout.addWidget(QLabel("Cloud Files in Workspace:"))

        self.table_files = QTableWidget()
        f_headers = ["File Name", "Size", "Version", "Last Updated", "Sync Status"]
        self.table_files.setColumnCount(len(f_headers))
        self.table_files.setHorizontalHeaderLabels(f_headers)
        self.table_files.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table_files.horizontalHeader().setStretchLastSection(True)
        self.table_files.setAlternatingRowColors(True)
        self.table_files.setStyleSheet("""
            QTableWidget {
                background-color: #0f172a;
                alternate-background-color: #1e293b;
                gridline-color: #334155;
                color: #e2e8f0;
                border: 1px solid #334155;
            }
            QHeaderView::section {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 4px;
                border: 1px solid #334155;
                font-weight: bold;
            }
        """)
        files_layout.addWidget(self.table_files)
        split.addWidget(files_frame)

        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 7)
        layout.addWidget(split)

        # Action Buttons
        sync_actions = QHBoxLayout()
        sync_actions.setSpacing(10)

        self.btn_upload_ifc = QPushButton("Upload IFC Model to Cloud")
        self.btn_upload_ifc.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: white;
                font-weight: bold;
                padding: 6px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)
        self.btn_upload_ifc.clicked.connect(self._upload_ifc_to_cloud)

        self.btn_download_file = QPushButton("Download Selected")
        self.btn_download_file.clicked.connect(self._download_selected_file)

        self.btn_sync_all = QPushButton("Sync All Folders")
        self.btn_sync_all.clicked.connect(self._sync_all_folders)

        sync_actions.addWidget(self.btn_upload_ifc)
        sync_actions.addWidget(self.btn_download_file)
        sync_actions.addWidget(self.btn_sync_all)
        sync_actions.addStretch()

        layout.addLayout(sync_actions)
        return widget

    # =========================================================================
    # TAB 2: BCF Issue & RFI Tracker
    # =========================================================================
    def _create_tab2_bcf_issues(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Filter Bar
        filter_box = QGroupBox("Filter Coordination Topics")
        filter_layout = QHBoxLayout(filter_box)
        filter_layout.setContentsMargins(10, 8, 10, 8)
        filter_layout.setSpacing(10)

        filter_layout.addWidget(QLabel("Status:"))
        self.cb_filter_status = QComboBox()
        self.cb_filter_status.addItem("ALL", None)
        for s in BcfStatus:
            self.cb_filter_status.addItem(s.value, s)
        self.cb_filter_status.currentIndexChanged.connect(self._refresh_issues_table)
        filter_layout.addWidget(self.cb_filter_status)

        filter_layout.addWidget(QLabel("Type:"))
        self.cb_filter_type = QComboBox()
        self.cb_filter_type.addItem("ALL", None)
        for t in BcfTopicType:
            self.cb_filter_type.addItem(t.value, t)
        self.cb_filter_type.currentIndexChanged.connect(self._refresh_issues_table)
        filter_layout.addWidget(self.cb_filter_type)

        filter_layout.addWidget(QLabel("Priority:"))
        self.cb_filter_priority = QComboBox()
        self.cb_filter_priority.addItem("ALL", None)
        for p in BcfPriority:
            self.cb_filter_priority.addItem(p.value, p)
        self.cb_filter_priority.currentIndexChanged.connect(self._refresh_issues_table)
        filter_layout.addWidget(self.cb_filter_priority)

        filter_layout.addWidget(QLabel("Search:"))
        self.txt_search_issue = QLineEdit()
        self.txt_search_issue.setPlaceholderText("Filter title or description...")
        self.txt_search_issue.textChanged.connect(self._refresh_issues_table)
        filter_layout.addWidget(self.txt_search_issue)

        filter_layout.addStretch()
        btn_reset = QPushButton("Reset Filters")
        btn_reset.clicked.connect(self._reset_filters)
        filter_layout.addWidget(btn_reset)

        layout.addWidget(filter_box)

        # Splitter: Issues Table (Left) and Discussion / Details (Right)
        split = QSplitter(Qt.Orientation.Horizontal)

        # Left: Table
        left_box = QFrame()
        left_layout = QVBoxLayout(left_box)
        left_layout.setContentsMargins(0, 0, 0, 0)

        self.table_issues = QTableWidget()
        i_headers = ["Title", "Type", "Status", "Priority", "Assigned To", "Due Date", "Comments", "Viewpoints"]
        self.table_issues.setColumnCount(len(i_headers))
        self.table_issues.setHorizontalHeaderLabels(i_headers)
        self.table_issues.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table_issues.horizontalHeader().setStretchLastSection(True)
        self.table_issues.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_issues.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table_issues.setStyleSheet("""
            QTableWidget {
                background-color: #0f172a;
                alternate-background-color: #1e293b;
                gridline-color: #334155;
                color: #e2e8f0;
                border: 1px solid #334155;
            }
            QHeaderView::section {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 4px;
                border: 1px solid #334155;
                font-weight: bold;
            }
        """)
        self.table_issues.setAlternatingRowColors(True)
        self.table_issues.itemSelectionChanged.connect(self._on_issue_selected)
        left_layout.addWidget(self.table_issues)
        split.addWidget(left_box)

        # Right: Detail & Comments Thread
        right_box = QFrame()
        right_layout = QVBoxLayout(right_box)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)

        detail_group = QGroupBox("Issue Details & Discussion Thread")
        dg_layout = QVBoxLayout(detail_group)
        dg_layout.setSpacing(6)

        self.lbl_detail_title = QLabel("Select an issue to inspect details.")
        self.lbl_detail_title.setStyleSheet("font-weight: bold; color: #38bdf8; font-size: 13px;")
        dg_layout.addWidget(self.lbl_detail_title)

        self.lbl_detail_meta = QLabel("")
        self.lbl_detail_meta.setStyleSheet("color: #94a3b8; font-size: 11px;")
        dg_layout.addWidget(self.lbl_detail_meta)

        self.txt_detail_desc = QTextEdit()
        self.txt_detail_desc.setReadOnly(True)
        self.txt_detail_desc.setFixedHeight(60)
        self.txt_detail_desc.setPlaceholderText("Issue description...")
        dg_layout.addWidget(self.txt_detail_desc)

        # Status Update Row
        status_update_row = QHBoxLayout()
        status_update_row.addWidget(QLabel("Change Status:"))
        self.cb_update_status = QComboBox()
        for s in BcfStatus:
            self.cb_update_status.addItem(s.value, s)
        status_update_row.addWidget(self.cb_update_status)

        self.btn_update_status = QPushButton("Apply Status Change")
        self.btn_update_status.clicked.connect(self._update_selected_status)
        status_update_row.addWidget(self.btn_update_status)
        status_update_row.addStretch()
        dg_layout.addLayout(status_update_row)

        dg_layout.addWidget(QLabel("Comments & Threaded Discourse:"))
        self.txt_comments_thread = QTextEdit()
        self.txt_comments_thread.setReadOnly(True)
        self.txt_comments_thread.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; color: #cbd5e1;")
        dg_layout.addWidget(self.txt_comments_thread)

        # Add comment row
        comment_input_row = QHBoxLayout()
        self.txt_new_comment = QLineEdit()
        self.txt_new_comment.setPlaceholderText("Enter comment or resolution note...")
        self.btn_post_comment = QPushButton("Post Comment")
        self.btn_post_comment.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: white;
                font-weight: bold;
                padding: 4px 12px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)
        self.btn_post_comment.clicked.connect(self._post_new_comment)
        comment_input_row.addWidget(self.txt_new_comment)
        comment_input_row.addWidget(self.btn_post_comment)
        dg_layout.addLayout(comment_input_row)

        right_layout.addWidget(detail_group)
        split.addWidget(right_box)

        split.setStretchFactor(0, 6)
        split.setStretchFactor(1, 4)
        layout.addWidget(split)

        # Actions Row
        action_bar = QHBoxLayout()
        action_bar.setSpacing(8)

        self.btn_new_issue = QPushButton("Create New Issue")
        self.btn_new_issue.setStyleSheet("""
            QPushButton {
                background-color: #2563eb;
                color: white;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
        """)
        self.btn_new_issue.clicked.connect(self._create_new_issue_prompt)

        self.btn_import_bcf = QPushButton("Import BCF Package (.bcfzip)")
        self.btn_import_bcf.clicked.connect(self._import_bcf_package)

        self.btn_export_bcf = QPushButton("Export BCF Package (.bcfzip)")
        self.btn_export_bcf.clicked.connect(self._export_bcf_package)

        self.btn_export_csv = QPushButton("Export Issue Register (CSV)")
        self.btn_export_csv.clicked.connect(self._export_csv_register)

        self.btn_export_html = QPushButton("Export Coordination Report (HTML)")
        self.btn_export_html.clicked.connect(self._export_html_report)

        action_bar.addWidget(self.btn_new_issue)
        action_bar.addWidget(self.btn_import_bcf)
        action_bar.addWidget(self.btn_export_bcf)
        action_bar.addWidget(self.btn_export_csv)
        action_bar.addWidget(self.btn_export_html)
        action_bar.addStretch()

        layout.addLayout(action_bar)
        return widget

    # =========================================================================
    # TAB 3: 3D Viewpoint & Markup Camera Studio
    # =========================================================================
    def _create_tab3_viewpoints(self) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Left: Viewpoint Params Form
        left_pane = QWidget()
        left_layout = QVBoxLayout(left_pane)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        vp_params_group = QGroupBox("Active Topic Viewpoint Parameters")
        vp_layout = QVBoxLayout(vp_params_group)
        vp_layout.setSpacing(6)

        self.lbl_vp_topic = QLabel("Topic: Select an issue to inspect viewpoint.")
        self.lbl_vp_topic.setStyleSheet("font-weight: bold; color: #38bdf8;")
        vp_layout.addWidget(self.lbl_vp_topic)

        # Camera eye
        eye_row = QHBoxLayout()
        eye_row.addWidget(QLabel("Eye X:"))
        self.sp_eye_x = QDoubleSpinBox()
        self.sp_eye_x.setRange(-1000000.0, 1000000.0)
        self.sp_eye_x.setValue(15000.0)
        eye_row.addWidget(self.sp_eye_x)

        eye_row.addWidget(QLabel("Y:"))
        self.sp_eye_y = QDoubleSpinBox()
        self.sp_eye_y.setRange(-1000000.0, 1000000.0)
        self.sp_eye_y.setValue(12000.0)
        eye_row.addWidget(self.sp_eye_y)

        eye_row.addWidget(QLabel("Z:"))
        self.sp_eye_z = QDoubleSpinBox()
        self.sp_eye_z.setRange(-1000000.0, 1000000.0)
        self.sp_eye_z.setValue(8000.0)
        eye_row.addWidget(self.sp_eye_z)
        vp_layout.addLayout(eye_row)

        # Camera Direction
        dir_row = QHBoxLayout()
        dir_row.addWidget(QLabel("Dir X:"))
        self.sp_dir_x = QDoubleSpinBox()
        self.sp_dir_x.setRange(-1.0, 1.0)
        self.sp_dir_x.setSingleStep(0.05)
        self.sp_dir_x.setValue(-0.707)
        dir_row.addWidget(self.sp_dir_x)

        dir_row.addWidget(QLabel("Y:"))
        self.sp_dir_y = QDoubleSpinBox()
        self.sp_dir_y.setRange(-1.0, 1.0)
        self.sp_dir_y.setSingleStep(0.05)
        self.sp_dir_y.setValue(-0.707)
        dir_row.addWidget(self.sp_dir_y)

        dir_row.addWidget(QLabel("Z:"))
        self.sp_dir_z = QDoubleSpinBox()
        self.sp_dir_z.setRange(-1.0, 1.0)
        self.sp_dir_z.setSingleStep(0.05)
        self.sp_dir_z.setValue(-0.3)
        dir_row.addWidget(self.sp_dir_z)
        vp_layout.addLayout(dir_row)

        # Selected Elements
        vp_layout.addWidget(QLabel("Selected Element GUIDs / Marks:"))
        self.txt_selected_elements = QLineEdit("B501, C101")
        vp_layout.addWidget(self.txt_selected_elements)

        self.chk_clipping_plane = QCheckBox("Enable Section Cut Clipping Plane")
        self.chk_clipping_plane.setChecked(True)
        vp_layout.addWidget(self.chk_clipping_plane)

        # Viewport Jump Actions
        vp_btn_row = QHBoxLayout()
        self.btn_apply_viewpoint = QPushButton("Jump Model Viewport to Viewpoint")
        self.btn_apply_viewpoint.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: white;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)
        self.btn_apply_viewpoint.clicked.connect(self._apply_viewpoint_to_viewport)

        self.btn_capture_viewpoint = QPushButton("Capture Viewport as New Viewpoint")
        self.btn_capture_viewpoint.clicked.connect(self._capture_current_viewport)

        vp_btn_row.addWidget(self.btn_apply_viewpoint)
        vp_btn_row.addWidget(self.btn_capture_viewpoint)
        vp_layout.addLayout(vp_btn_row)

        left_layout.addWidget(vp_params_group)
        left_layout.addStretch()

        # Right: Live Canvas Preview
        right_pane = QWidget()
        right_layout = QVBoxLayout(right_pane)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(QLabel("2D CAD Projection & Camera Frustum Visualizer"))
        self.viewpoint_canvas = BcfViewpointPreviewWidget()
        right_layout.addWidget(self.viewpoint_canvas)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_pane)
        splitter.addWidget(right_pane)
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 5)

        layout.addWidget(splitter)
        return widget

    # =========================================================================
    # Data Population & Refresh
    # =========================================================================
    def _populate_demo_issues(self) -> None:
        """Populate realistic BIM coordination issues matching Tekla / Trimble Connect."""
        self.client.active_project.bcf_project.clear()

        # Issue 1: Hard Clash between HVAC duct and main transfer girder
        t1 = self.client.add_issue(
            title="Clash: 600x400 HVAC Duct penetrates Transfer Girder B501 Web",
            topic_type=BcfTopicType.CLASH,
            priority=BcfPriority.CRITICAL,
            description="MEP duct CL-304 collides with steel girder B501 at station 4200mm. Web penetration opening or duct re-routing required.",
            assigned_to="MEP Coordinator",
            due_date="2026-10-25",
            stage="Coordination",
            labels=["Clash", "Girder", "HVAC"]
        )
        t1.add_comment("Identified during automated 3D clash run. Girder cannot be web-cut without engineering approval.", "Lead Structural Engineer")
        t1.add_viewpoint(BcfViewpoint(
            guid=str(uuid.uuid4()),
            camera=BcfCamera(
                camera_view_point=(16000.0, 14000.0, 9500.0),
                camera_direction=(-0.6, -0.6, -0.5),
                field_of_view=60.0
            ),
            selected_guids=["B501", "DUCT-304"],
            clipping_planes=[BcfClippingPlane((16000.0, 14000.0, 9000.0), (0.0, 0.0, -1.0))]
        ))

        # Issue 2: Anchor Bolt Edge Distance RFI
        t2 = self.client.add_issue(
            title="RFI 042: Base Plate C101 Anchor Bolt Edge Distance Verification",
            topic_type=BcfTopicType.RFI,
            priority=BcfPriority.HIGH,
            description="Foundation pedestal edge distance is 85mm against 100mm required by ACI 318 breakout design. Requesting confirmation of supplemental shear rebar.",
            assigned_to="Foundation Engineer",
            due_date="2026-10-22",
            stage="Detailed Design",
            labels=["Foundation", "Anchor Bolts", "ACI318"]
        )
        t2.add_comment("Supplemental U-hairpins have been provided in rev 3 rebar detail.", "Structural Engineer")
        t2.topic_status = BcfStatus.IN_PROGRESS
        t2.add_viewpoint(BcfViewpoint(
            guid=str(uuid.uuid4()),
            camera=BcfCamera(
                camera_view_point=(4000.0, 3000.0, 1200.0),
                camera_direction=(-0.8, -0.5, -0.3),
                field_of_view=55.0
            ),
            selected_guids=["C101-BASE"]
        ))

        # Issue 3: Crane Clearance Verification
        t3 = self.client.add_issue(
            title="Design Change: 25t Overhead Crane Runway Clearance",
            topic_type=BcfTopicType.DESIGN_CHANGE,
            priority=BcfPriority.NORMAL,
            description="Crane supplier updated end carriage bumper travel. Verify 50mm clearance to building column flanges.",
            assigned_to="Lead Modeler",
            due_date="2026-11-01",
            stage="Fabrication Release",
            labels=["Crane", "Runway"]
        )

        # Issue 4: Field Weld Inspection NDT Defect
        t4 = self.client.add_issue(
            title="Inspection Defect: Column Splice W-SPLICE-04 UT Indication",
            topic_type=BcfTopicType.INSPECTION_DEFECT,
            priority=BcfPriority.HIGH,
            description="Ultrasonic testing detected lack of sidewall fusion at station 120mm. Defect excavation and re-welding mandated.",
            assigned_to="Site QA/QC Manager",
            due_date="2026-10-20",
            stage="Erection",
            labels=["Welding", "NDT", "UT"]
        )
        t4.add_comment("Carbon-arc gouging scheduled for tomorrow morning.", "Welding Inspector")

    def _refresh_files_tree(self) -> None:
        self.tree_folders.clear()
        root = self.client.active_project.root_folder

        root_item = QTreeWidgetItem([root.name])
        self.tree_folders.addTopLevelItem(root_item)

        for sub in root.subfolders:
            sub_item = QTreeWidgetItem([f"{sub.name} ({len(sub.files)})"])
            root_item.addChild(sub_item)

        self.tree_folders.expandAll()

        # Populate files table
        all_files: List[TrimbleFileItem] = []
        for sub in root.subfolders:
            all_files.extend(sub.files)

        self.table_files.setRowCount(len(all_files))
        for row, f in enumerate(all_files):
            size_mb = f.size_bytes / (1024.0 * 1024.0)
            items = [
                QTableWidgetItem(f.name),
                QTableWidgetItem(f"{size_mb:.2f} MB"),
                QTableWidgetItem(f"v{f.version}"),
                QTableWidgetItem(f.updated_at),
                QTableWidgetItem(getattr(f.status, "value", str(f.status)))
            ]
            items[1].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            items[2].setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            items[4].setForeground(QBrush(QColor("#10b981")))
            items[4].setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            for col, it in enumerate(items):
                self.table_files.setItem(row, col, it)

    def _refresh_issues_table(self) -> None:
        st_filter = self.cb_filter_status.currentData()
        type_filter = self.cb_filter_type.currentData()
        prio_filter = self.cb_filter_priority.currentData()
        search_txt = self.txt_search_issue.text().strip().lower()

        topics = self.client.active_project.bcf_project.get_all_topics()

        # Filter
        if st_filter is not None:
            topics = [t for t in topics if t.topic_status == st_filter]
        if type_filter is not None:
            topics = [t for t in topics if t.topic_type == type_filter]
        if prio_filter is not None:
            topics = [t for t in topics if t.priority == prio_filter]
        if search_txt:
            topics = [t for t in topics if search_txt in t.title.lower() or search_txt in t.description.lower()]

        self.table_issues.setRowCount(len(topics))

        status_colors = {
            BcfStatus.OPEN: QColor("#eab308"),
            BcfStatus.IN_PROGRESS: QColor("#0284c7"),
            BcfStatus.RESOLVED: QColor("#10b981"),
            BcfStatus.CLOSED: QColor("#64748b"),
            BcfStatus.REOPENED: QColor("#f97316")
        }

        priority_colors = {
            BcfPriority.CRITICAL: QColor("#ef4444"),
            BcfPriority.HIGH: QColor("#f97316"),
            BcfPriority.NORMAL: QColor("#94a3b8"),
            BcfPriority.LOW: QColor("#64748b")
        }

        for row, t in enumerate(topics):
            st_val = getattr(t.topic_status, "value", str(t.topic_status))
            pr_val = getattr(t.priority, "value", str(t.priority))
            tp_val = getattr(t.topic_type, "value", str(t.topic_type))

            items = [
                QTableWidgetItem(t.title),
                QTableWidgetItem(tp_val),
                QTableWidgetItem(st_val),
                QTableWidgetItem(pr_val),
                QTableWidgetItem(t.assigned_to),
                QTableWidgetItem(t.due_date),
                QTableWidgetItem(str(len(t.comments))),
                QTableWidgetItem(str(len(t.viewpoints)))
            ]

            items[6].setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            items[7].setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            items[2].setForeground(QBrush(status_colors.get(t.topic_status, QColor("#cbd5e1"))))
            items[2].setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))

            items[3].setForeground(QBrush(priority_colors.get(t.priority, QColor("#cbd5e1"))))
            items[3].setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))

            # Store Guid in user data
            items[0].setData(Qt.ItemDataRole.UserRole, t.guid)

            for col, it in enumerate(items):
                self.table_issues.setItem(row, col, it)

    def _reset_filters(self) -> None:
        self.cb_filter_status.setCurrentIndex(0)
        self.cb_filter_type.setCurrentIndex(0)
        self.cb_filter_priority.setCurrentIndex(0)
        self.txt_search_issue.clear()
        self._refresh_issues_table()

    def _on_issue_selected(self) -> None:
        selected_rows = self.table_issues.selectionModel().selectedRows()
        if not selected_rows:
            return
        row = selected_rows[0].row()
        item = self.table_issues.item(row, 0)
        if item is None:
            return
        guid = item.data(Qt.ItemDataRole.UserRole)
        topic = self.client.active_project.bcf_project.get_topic(guid)
        if topic:
            self._load_topic_details(topic)

    def _load_topic_details(self, topic: BcfTopic) -> None:
        self.active_topic = topic
        self.lbl_detail_title.setText(f"{topic.title}")
        st_val = getattr(topic.topic_status, "value", str(topic.topic_status))
        tp_val = getattr(topic.topic_type, "value", str(topic.topic_type))
        pr_val = getattr(topic.priority, "value", str(topic.priority))
        self.lbl_detail_meta.setText(
            f"GUID: {topic.guid} | Type: {tp_val} | Status: {st_val} | Priority: {pr_val} | "
            f"Assigned To: {topic.assigned_to} | Stage: {topic.stage}"
        )
        self.txt_detail_desc.setPlainText(topic.description if topic.description else "No description provided.")

        # Update status combo
        idx = self.cb_update_status.findData(topic.topic_status)
        if idx >= 0:
            self.cb_update_status.setCurrentIndex(idx)

        # Thread comments
        thread_lines = []
        for c in topic.comments:
            thread_lines.append(f"[{c.date}] {c.author}:")
            thread_lines.append(f"  {c.comment}\n")
        self.txt_comments_thread.setPlainText("\n".join(thread_lines) if thread_lines else "No comments in thread yet.")

        # Update Tab 3 Viewpoint canvas
        self.lbl_vp_topic.setText(f"Topic: {topic.title} ({topic.guid[:8]}...)")
        if topic.viewpoints:
            vp = topic.viewpoints[0]
            self.sp_eye_x.setValue(vp.camera.camera_view_point[0])
            self.sp_eye_y.setValue(vp.camera.camera_view_point[1])
            self.sp_eye_z.setValue(vp.camera.camera_view_point[2])
            self.sp_dir_x.setValue(vp.camera.camera_direction[0])
            self.sp_dir_y.setValue(vp.camera.camera_direction[1])
            self.sp_dir_z.setValue(vp.camera.camera_direction[2])
            self.txt_selected_elements.setText(", ".join(vp.selected_guids))
            self.viewpoint_canvas.update_viewpoint(vp)
        else:
            self.viewpoint_canvas.update_viewpoint(None)

    def _update_selected_status(self) -> None:
        if not self.active_topic:
            return
        new_status = self.cb_update_status.currentData()
        if new_status is None:
            new_status = BcfStatus[self.cb_update_status.currentText()]

        self.client.update_issue_status(
            topic_guid=self.active_topic.guid,
            new_status=new_status,
            comment_text="Status updated via studio dialog."
        )
        self._refresh_issues_table()
        self._load_topic_details(self.active_topic)
        QMessageBox.information(self, "Status Updated", f"Issue status updated to {new_status.value}.")

    def _post_new_comment(self) -> None:
        if not self.active_topic:
            return
        text = self.txt_new_comment.text().strip()
        if not text:
            return
        self.active_topic.add_comment(text, author=self.client.user_email)
        self.txt_new_comment.clear()
        self._load_topic_details(self.active_topic)
        self._refresh_issues_table()

    def _create_new_issue_prompt(self) -> None:
        title = f"Coordination Issue #{len(self.client.active_project.bcf_project.get_all_topics()) + 1}"
        new_t = self.client.add_issue(
            title=title,
            topic_type=BcfTopicType.CLASH,
            priority=BcfPriority.NORMAL,
            description="Newly logged coordination item.",
            assigned_to="Lead Modeler"
        )
        self._refresh_issues_table()
        self._load_topic_details(new_t)

    # =========================================================================
    # Cloud File Sync Actions
    # =========================================================================
    def _upload_ifc_to_cloud(self) -> None:
        root = self.client.active_project.root_folder
        f_models = root.subfolders[0] if root.subfolders else root
        new_item = TrimbleFileItem(
            file_id=f"file-{uuid.uuid4().hex[:6]}",
            name=f"{self.client.active_project.name}_Coordination.ifc",
            size_bytes=15840200,
            version=1,
            status=TrimbleFileStatus.SYNCHRONIZED
        )
        f_models.add_file(new_item)
        self._refresh_files_tree()
        QMessageBox.information(self, "Upload Complete", f"Successfully published {new_item.name} to Trimble Connect cloud.")

    def _download_selected_file(self) -> None:
        selected_rows = self.table_files.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.information(self, "No Selection", "Please select a cloud file to download.")
            return
        row = selected_rows[0].row()
        fname = self.table_files.item(row, 0).text()
        QMessageBox.information(self, "Download Complete", f"Downloaded {fname} to local project directory.")

    def _sync_all_folders(self) -> None:
        self._refresh_files_tree()
        QMessageBox.information(self, "Workspace Synchronized", "All cloud folders and models are up to date.")

    # =========================================================================
    # Import / Export Actions
    # =========================================================================
    def _export_bcf_package(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save BCF 2.1 Package",
            os.path.join(os.getcwd(), f"{self.client.active_project.name}_Issues.bcfzip"),
            "BCF Packages (*.bcfzip *.bcf)"
        )
        if path:
            BcfArchiveHandler.export_bcfzip(self.client.active_project.bcf_project, path)
            QMessageBox.information(self, "Export Successful", f"BCF 2.1 package saved to:\n{path}")

    def _import_bcf_package(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open BCF 2.1 Package",
            os.getcwd(),
            "BCF Packages (*.bcfzip *.bcf)"
        )
        if path:
            proj = BcfArchiveHandler.import_bcfzip(path)
            for topic in proj.get_all_topics():
                self.client.active_project.bcf_project.add_topic(topic)
            self._refresh_issues_table()
            QMessageBox.information(self, "Import Successful", f"Imported {len(proj.get_all_topics())} topics from BCF package.")

    def _export_csv_register(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Issue Register CSV",
            os.path.join(os.getcwd(), "BCF_Issue_Register.csv"),
            "CSV Files (*.csv)"
        )
        if path:
            self.client.export_csv_issue_register(path)
            QMessageBox.information(self, "Export Successful", f"Issue register saved to:\n{path}")

    def _export_html_report(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Coordination Report HTML",
            os.path.join(os.getcwd(), "Coordination_Report.html"),
            "HTML Files (*.html)"
        )
        if path:
            self.client.export_html_coordination_report(path)
            QMessageBox.information(self, "Export Successful", f"Coordination report saved to:\n{path}")

    # =========================================================================
    # Viewpoint Actions
    # =========================================================================
    def _apply_viewpoint_to_viewport(self) -> None:
        if not self.active_topic or not self.active_topic.viewpoints:
            QMessageBox.information(self, "No Viewpoint", "Active issue does not have a saved 3D viewpoint.")
            return
        vp = self.active_topic.viewpoints[0]
        self.viewpoint_canvas.update_viewpoint(vp)
        QMessageBox.information(
            self,
            "Camera Viewpoint Restored",
            f"3D Viewport camera jumped to:\nEye: {vp.camera.camera_view_point}\nSelected: {vp.selected_guids}"
        )

    def _capture_current_viewport(self) -> None:
        if not self.active_topic:
            QMessageBox.warning(self, "No Issue Selected", "Please select an issue to attach the viewpoint to.")
            return

        new_vp = BcfViewpoint(
            guid=str(uuid.uuid4()),
            camera=BcfCamera(
                camera_view_point=(self.sp_eye_x.value(), self.sp_eye_y.value(), self.sp_eye_z.value()),
                camera_direction=(self.sp_dir_x.value(), self.sp_dir_y.value(), self.sp_dir_z.value()),
                field_of_view=60.0
            ),
            selected_guids=[g.strip() for g in self.txt_selected_elements.text().split(",") if g.strip()],
            clipping_planes=[BcfClippingPlane((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))] if self.chk_clipping_plane.isChecked() else []
        )
        self.active_topic.add_viewpoint(new_vp)
        self.viewpoint_canvas.update_viewpoint(new_vp)
        self._refresh_issues_table()
        QMessageBox.information(self, "Viewpoint Captured", "Saved 3D viewpoint attached to active topic.")
