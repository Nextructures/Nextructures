"""
clash_inspector_dock.py

Interactive 3D Clash Inspector Tree Dock Widget for OpenBIM / NexTructures.
Features:
- Runs full 3D solid penetration, clearance, and duplicate clash detection (Ctrl+Shift+C).
- Hierarchical interactive clash tree grouping Hard Clashes, Soft Clashes, and Duplicate Elements.
- 1-click camera zooming onto clash spot locations in the 3D viewport.
- Real-time red bounding volume highlight in the 3D viewport.
- Clash approval workflow & multi-format export (JSON, CSV, HTML).
"""

import json
import csv
from typing import List, Dict, Any, Optional, Tuple
from PySide6.QtWidgets import (
    QDockWidget, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QTreeWidget, QTreeWidgetItem, QComboBox, QLineEdit, QHeaderView,
    QMessageBox, QFileDialog, QFrame, QSplitter, QMenu
)
from PySide6.QtGui import QColor, QFont, QIcon, QKeySequence, QBrush
from PySide6.QtCore import Qt, Signal, QPoint, QSize
from gui.ribbon_icons import RibbonIconPainter

from core.clash_detection import (
    ClashDetector, ClashResult, ClashType, ClashSeverity, ElementData, AABB, Point3D, ClearanceChecker
)


class ClashInspectorDock(QDockWidget):
    """
    Interactive 3D Clash Inspector Dock Widget (PySide6 QDockWidget).
    Renders interactive clash tree and controls 1-click camera zooming & red volume highlight.
    """
    zoom_to_clash = Signal(float, float, float)     # Emits (x, y, z) coordinates
    clash_selected = Signal(object)                 # Emits ClashResult object
    clash_approved = Signal(str, bool)              # Emits (clash_id, is_approved)

    def __init__(self, main_window=None, parent: Optional[QWidget] = None) -> None:
        super().__init__("Interactive 3D Clash Inspector", parent or main_window)
        self.main_window = main_window
        self.clash_detector = ClashDetector(hard_clash_tolerance=1.0, soft_clash_clearance=50.0)
        self.clearance_checker = ClearanceChecker()
        self.active_clashes: List[ClashResult] = []

        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        self.setMinimumWidth(340)

        central_widget = QWidget(self)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Header Control Toolbar
        toolbar_layout = QHBoxLayout()
        toolbar_layout.setSpacing(4)

        self.btn_run = QPushButton("Run Clash Check (Ctrl+Shift+C)", self)
        self.btn_run.setIcon(RibbonIconPainter.get_icon("clash"))
        self.btn_run.setIconSize(QSize(16, 16))
        self.btn_run.setToolTip("Run automated 3D solid penetration & clearance clash analysis")
        self.btn_run.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                font-weight: bold;
                padding: 7px 14px;
                border-radius: 4px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
            QPushButton:pressed {
                background-color: #0c4a6e;
            }
        """)
        self.btn_run.clicked.connect(self.run_clash_detection)
        toolbar_layout.addWidget(self.btn_run)

        self.btn_clear = QPushButton("Clear", self)
        self.btn_clear.setIcon(RibbonIconPainter.get_icon("delete"))
        self.btn_clear.setIconSize(QSize(14, 14))
        self.btn_clear.setToolTip("Clear current clash inspection results")
        self.btn_clear.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #94a3b8;
                border: 1px solid #334155;
                border-radius: 4px;
                font-size: 11px;
                padding: 7px 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #334155;
                color: #ffffff;
            }
        """)
        self.btn_clear.clicked.connect(self.clear_clashes)
        toolbar_layout.addWidget(self.btn_clear)

        layout.addLayout(toolbar_layout)

        # Filters Bar
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(4)

        self.combo_filter = QComboBox(self)
        self.combo_filter.addItems([
            "All Clashes",
            "[ERROR] Hard Clashes Only",
            "[WARN] Soft Clashes Only",
            "[INFO] Duplicates Only",
            "Unapproved Only",
            "Critical Only"
        ])
        self.combo_filter.currentIndexChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.combo_filter)

        self.txt_search = QLineEdit(self)
        self.txt_search.setPlaceholderText("Search element or mark...")
        self.txt_search.textChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.txt_search)

        layout.addLayout(filter_layout)

        # Summary Stats Bar
        self.lbl_stats = QLabel("[OK] Ready. Click 'Run Clash Check' to inspect model.", self)
        self.lbl_stats.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: bold; padding: 2px 0;")
        layout.addWidget(self.lbl_stats)

        # Interactive Clash Tree Widget
        self.tree = QTreeWidget(self)
        self.tree.setHeaderLabels(["Clash Pair / Element", "Type", "Depth / Dist", "Status"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.itemClicked.connect(self._on_item_clicked)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)
        
        self.tree.setStyleSheet("""
            QTreeWidget {
                background-color: #0f1217;
                color: #e2e8f0;
                border: 1px solid #1e293b;
                border-radius: 4px;
                font-size: 11px;
            }
            QTreeWidget::item {
                padding: 3px 0;
            }
            QTreeWidget::item:selected {
                background-color: #0284c7;
                color: #ffffff;
            }
            QTreeWidget::item:hover:!selected {
                background-color: #1e293b;
            }
        """)
        layout.addWidget(self.tree)

        # Action Buttons Footer Bar
        action_layout = QHBoxLayout()
        action_layout.setSpacing(4)

        self.btn_zoom = QPushButton("Zoom", self)
        self.btn_zoom.setIcon(RibbonIconPainter.get_icon("eye"))
        self.btn_zoom.setIconSize(QSize(14, 14))
        self.btn_zoom.setToolTip("Zoom camera to selected clash location")
        self.btn_zoom.setStyleSheet("background-color: #1e293b; color: #38bdf8; border: 1px solid #0284c7; border-radius: 4px; font-size: 11px; padding: 5px 8px; font-weight: bold;")
        self.btn_zoom.clicked.connect(self._zoom_to_selected)
        action_layout.addWidget(self.btn_zoom)

        self.btn_approve = QPushButton("Approve", self)
        self.btn_approve.setIcon(RibbonIconPainter.get_icon("Design Check"))
        self.btn_approve.setIconSize(QSize(14, 14))
        self.btn_approve.setToolTip("Mark selected clash as approved")
        self.btn_approve.setStyleSheet("background-color: #1e293b; color: #4ade80; border: 1px solid #4ade80; border-radius: 4px; font-size: 11px; padding: 5px 8px; font-weight: bold;")
        self.btn_approve.clicked.connect(self._approve_selected_clash)
        action_layout.addWidget(self.btn_approve)

        self.btn_export = QPushButton("Export Report", self)
        self.btn_export.setIcon(RibbonIconPainter.get_icon("BOM Report"))
        self.btn_export.setIconSize(QSize(14, 14))
        self.btn_export.setToolTip("Export clash report to JSON or CSV")
        self.btn_export.setStyleSheet("background-color: #1e293b; color: #facc15; border: 1px solid #eab308; border-radius: 4px; font-size: 11px; padding: 5px 8px; font-weight: bold;")
        self.btn_export.clicked.connect(self._export_report)
        action_layout.addWidget(self.btn_export)

        layout.addLayout(action_layout)

        self.setWidget(central_widget)

    def _convert_scene_objects(self, scene_objects: List[Dict[str, Any]]) -> List[ElementData]:
        """Converts scene object dicts into ElementData for ClashDetector."""
        elements = []
        for obj in scene_objects:
            cx = float(obj.get("cx", 0.0))
            cy = float(obj.get("cy", 0.0))
            cz = float(obj.get("cz", 0.0))
            dx = float(obj.get("dx", 200.0))
            dy = float(obj.get("dy", 200.0))
            dz = float(obj.get("dz", 1000.0))

            aabb = AABB(
                min_x=cx - dx / 2.0,
                min_y=cy - dy / 2.0,
                min_z=cz - dz / 2.0,
                max_x=cx + dx / 2.0,
                max_y=cy + dy / 2.0,
                max_z=cz + dz / 2.0
            )

            el = ElementData(
                element_id=int(obj.get("id", 0)),
                element_type=str(obj.get("type", "BEAM")),
                name=str(obj.get("name", "")),
                profile=str(obj.get("profile", "")),
                material=str(obj.get("material", "")),
                aabb=aabb,
                part_mark=str(obj.get("part_mark", obj.get("mark", "")))
            )
            elements.append(el)
        return elements

    def run_clash_detection(self) -> List[ClashResult]:
        """Runs full 3D clash detection on active viewport elements."""
        scene_objects = []
        if self.main_window and hasattr(self.main_window, 'viewport'):
            scene_objects = list(self.main_window.viewport.scene_objects)
            if hasattr(self.main_window.viewport, 'ref_mgr') and self.main_window.viewport.ref_mgr:
                if hasattr(self.main_window.viewport.ref_mgr, 'get_active_reference_objects'):
                    for robj in self.main_window.viewport.ref_mgr.get_active_reference_objects():
                        if robj.get("include_in_clash", True):
                            scene_objects.append(robj)

        elements = self._convert_scene_objects(scene_objects)

        self.clash_detector = ClashDetector(hard_clash_tolerance=1.0, soft_clash_clearance=50.0)
        self.clash_detector.add_elements(elements)
        
        self.active_clashes = self.clash_detector.run_detection(check_clearance=True)

        self.populate_clash_tree()

        # Update stats label
        summary = self.clash_detector.get_summary()
        hard_count = summary["by_type"].get("HARD", 0)
        soft_count = summary["by_type"].get("SOFT", 0)
        dup_count = summary["by_type"].get("DUPLICATE", 0)
        total = summary["total_clashes"]

        self.lbl_stats.setText(f"Total: {total} | [ERROR] Hard: {hard_count} | [WARN] Soft: {soft_count} | [INFO] Dup: {dup_count}")

        if self.main_window and hasattr(self.main_window, 'log_console'):
            self.main_window.log_console.append(
                f">>> Spatial 3D Clash Inspector: Evaluated {len(elements)} elements -> {total} clashes found ({hard_count} Hard, {soft_count} Soft, {dup_count} Duplicate)."
            )

        return self.active_clashes

    def clear_clashes(self) -> None:
        """Clears all detected clashes and resets tree view."""
        self.active_clashes.clear()
        self.tree.clear()
        self.lbl_stats.setText("[OK] Clashes cleared.")
        if self.main_window and hasattr(self.main_window, 'viewport'):
            if hasattr(self.main_window.viewport, 'set_active_clash_highlight'):
                self.main_window.viewport.set_active_clash_highlight(None)

    def populate_clash_tree(self) -> None:
        """Populates the hierarchical interactive tree with categorized clash pairs."""
        self.tree.clear()

        hard_node = QTreeWidgetItem(["[ERROR] Hard Clashes (Solid Penetration)", "", "", ""])
        soft_node = QTreeWidgetItem(["[WARN] Soft Clashes (Clearance Violation)", "", "", ""])
        dup_node = QTreeWidgetItem(["[INFO] Duplicate Elements", "", "", ""])

        hard_count = 0
        soft_count = 0
        dup_count = 0

        search_txt = self.txt_search.text().lower()
        filter_idx = self.combo_filter.currentIndex()

        for idx, clash in enumerate(self.active_clashes, 1):
            c_type = clash.clash_type
            
            # Filter checks
            if filter_idx == 1 and c_type != ClashType.HARD:
                continue
            elif filter_idx == 2 and c_type != ClashType.SOFT:
                continue
            elif filter_idx == 3 and c_type != ClashType.DUPLICATE:
                continue
            elif filter_idx == 4 and clash.is_approved:  # Unapproved only
                continue
            elif filter_idx == 5 and clash.severity != ClashSeverity.CRITICAL:  # Critical only
                continue

            # Format label with part marks if available
            mark_a = f" ({clash.element_a.part_mark})" if clash.element_a.part_mark else ""
            mark_b = f" ({clash.element_b.part_mark})" if clash.element_b.part_mark else ""
            pair_label = f"#{idx} {clash.element_a.name}{mark_a} <-> {clash.element_b.name}{mark_b}"
            
            if search_txt:
                search_corpus = f"{pair_label} {clash.element_a.profile} {clash.element_b.profile} {clash.description}".lower()
                if search_txt not in search_corpus:
                    continue

            depth_str = f"{clash.penetration_depth:.1f} mm" if c_type == ClashType.HARD else f"{clash.clearance_distance:.1f} mm"
            status_str = "[OK] Approved" if clash.is_approved else "[ERROR] Open"

            item = QTreeWidgetItem([
                pair_label,
                c_type.name,
                depth_str,
                status_str
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, clash)
            item.setToolTip(0, f"Clash at ({int(clash.clash_point.x)}, {int(clash.clash_point.y)}, {int(clash.clash_point.z)}) mm")

            if c_type == ClashType.HARD:
                hard_node.addChild(item)
                hard_count += 1
            elif c_type == ClashType.SOFT:
                soft_node.addChild(item)
                soft_count += 1
            elif c_type == ClashType.DUPLICATE:
                dup_node.addChild(item)
                dup_count += 1

        hard_node.setText(0, f"[ERROR] Hard Clashes ({hard_count})")
        soft_node.setText(0, f"[WARN] Soft Clashes ({soft_count})")
        dup_node.setText(0, f"[INFO] Duplicate Elements ({dup_count})")

        self.tree.addTopLevelItem(hard_node)
        self.tree.addTopLevelItem(soft_node)
        self.tree.addTopLevelItem(dup_node)

        hard_node.setExpanded(True)
        soft_node.setExpanded(True)
        dup_node.setExpanded(True)

    def _apply_filters(self) -> None:
        self.populate_clash_tree()

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        clash: Optional[ClashResult] = item.data(0, Qt.ItemDataRole.UserRole)
        if clash is None:
            return

        spot = clash.clash_point
        self.zoom_to_clash.emit(spot.x, spot.y, spot.z)
        self.clash_selected.emit(clash)

        if self.main_window:
            # 1-click camera zooming onto clash spot
            if hasattr(self.main_window, '_jump_camera_to_spot'):
                self.main_window._jump_camera_to_spot(spot.x, spot.y, spot.z)
            
            # Red collision volume highlight in 3D viewport
            if hasattr(self.main_window, 'viewport') and hasattr(self.main_window.viewport, 'set_active_clash_highlight'):
                self.main_window.viewport.set_active_clash_highlight(clash)

            if hasattr(self.main_window, 'log_console'):
                self.main_window.log_console.append(
                    f">>> 3D Clash Inspector: Zoomed onto Clash [{clash.description}] at ({int(spot.x)}, {int(spot.y)}, {int(spot.z)}) mm."
                )

    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        self._on_item_clicked(item, column)

    def _zoom_to_selected(self) -> None:
        curr_item = self.tree.currentItem()
        if curr_item:
            self._on_item_clicked(curr_item, 0)

    def _approve_selected_clash(self) -> None:
        curr_item = self.tree.currentItem()
        if not curr_item:
            return

        clash: Optional[ClashResult] = curr_item.data(0, Qt.ItemDataRole.UserRole)
        if clash:
            new_state = not clash.is_approved
            clash.is_approved = new_state
            if new_state:
                self.clash_detector.approve_clash(clash.clash_id)
                curr_item.setText(3, "[OK] Approved")
            else:
                if clash.clash_id in self.clash_detector._approved_clashes:
                    self.clash_detector._approved_clashes.remove(clash.clash_id)
                curr_item.setText(3, "[ERROR] Open")

            self.clash_approved.emit(clash.clash_id, new_state)

            if self.main_window and hasattr(self.main_window, 'log_console'):
                status_word = "Approved" if new_state else "Reopened"
                self.main_window.log_console.append(f">>> {status_word} Clash Pair [{clash.clash_id}].")

    def _show_context_menu(self, pos: QPoint) -> None:
        item = self.tree.itemAt(pos)
        if not item or item.data(0, Qt.ItemDataRole.UserRole) is None:
            return

        menu = QMenu(self)
        act_zoom = menu.addAction("\U0001f3af Zoom to Clash Spot")
        act_approve = menu.addAction("[OK] Toggle Approved Status")
        menu.addSeparator()
        act_copy = menu.addAction("[LIST] Copy Clash Details")

        action = menu.exec(self.tree.viewport().mapToGlobal(pos))
        if action == act_zoom:
            self._on_item_clicked(item, 0)
        elif action == act_approve:
            self._approve_selected_clash()
        elif action == act_copy:
            clash: ClashResult = item.data(0, Qt.ItemDataRole.UserRole)
            from PySide6.QtWidgets import QApplication
            clipboard = QApplication.clipboard()
            clipboard.setText(f"Clash {clash.clash_id}: {clash.description} at ({clash.clash_point.x}, {clash.clash_point.y}, {clash.clash_point.z})")

    def _export_report(self) -> None:
        report = self.clash_detector.export_report()
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export Clash Inspection Report", "Clash_Report.json", "JSON Files (*.json);;CSV Files (*.csv)"
        )
        if not filepath:
            return

        if filepath.endswith(".csv"):
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Clash ID", "Type", "Severity", "Element A", "Element B", "Spot X", "Spot Y", "Spot Z", "Approved", "Description"])
                for r in report:
                    pt = r.get("clash_point", {})
                    writer.writerow([
                        r.get("clash_id"), r.get("type"), r.get("severity"),
                        r.get("element_a_name"), r.get("element_b_name"),
                        pt.get("x", 0), pt.get("y", 0), pt.get("z", 0),
                        r.get("is_approved"), r.get("description")
                    ])
        else:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=4)

        if self.main_window and hasattr(self.main_window, 'log_console'):
            self.main_window.log_console.append(f">>> Clash Inspection Report exported -> {filepath}")
