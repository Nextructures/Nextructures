"""
gui/smart_organizer_dock.py

Dockable Smart Model Organizer and Real-Time BIM Property Auditor for OpenBIM / NexTructures.
Features:
- Multi-tier dynamic grouping: By Phase, By Type, By Profile, By Material, By Class, By Lock Owner, By Story.
- Instant 3D Viewport Heatmap Colorizer presets (Class, Phase, Profile, Lock Owner).
- Visual 3D Ghosting / Element Isolation mode.
- Interactive Batch Property Editor with Undo/Redo integration.
- Instant search filter and CSV BOM export.
- Strictly zero-emoji UI with 100% resolution-independent 3D vector CAD icons.
"""

from __future__ import annotations
import os
import csv
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QDockWidget, QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QLineEdit,
    QTreeWidget, QTreeWidgetItem, QPushButton, QLabel, QHeaderView, QGroupBox,
    QFormLayout, QFileDialog, QMessageBox, QFrame, QSpinBox
)
from PySide6.QtGui import QIcon, QFont, QColor
from PySide6.QtCore import Qt, Signal, QSize

from core.organizer import ModelOrganizer
from gui.ribbon_icons import RibbonIconPainter


class SmartOrganizerDock(QDockWidget):
    """
    Dockable Smart Model Organizer and Property Auditor.
    Provides real-time grouping, 3D viewport isolation, and batch editing.
    """
    objects_selected = Signal(list)       # Emits list of object IDs
    isolation_requested = Signal(list)    # Emits list of object IDs to isolate in 3D
    color_mode_changed = Signal(str)      # Emits color mode ("CLASS", "PHASE", "PROFILE", "LOCK_OWNER")
    batch_property_applied = Signal(dict) # Emits property updates applied to selected objects

    def __init__(self, scene_objects: Optional[List[Dict[str, Any]]] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__("Smart Model Organizer", parent)
        self.setObjectName("SmartOrganizerDock")
        self.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)

        self.scene_objects = scene_objects if scene_objects is not None else []
        self.organizer = ModelOrganizer()
        self.current_groups: Dict[str, List[Dict[str, Any]]] = {}
        self.selected_group_ids: List[int] = []
        self.is_isolated: bool = False
        self.lock_mgr = None

        self._setup_ui()
        self._setup_styles()
        self.refresh_data()

    def set_scene_objects(self, scene_objects: List[Dict[str, Any]]) -> None:
        self.scene_objects = scene_objects
        self.refresh_data()

    def set_lock_manager(self, lock_mgr) -> None:
        self.lock_mgr = lock_mgr
        self.refresh_data()

    def _setup_styles(self) -> None:
        self.setStyleSheet("""
            QDockWidget {
                font-family: 'Segoe UI', sans-serif;
                font-size: 11px;
                color: #e2e8f0;
            }
            QDockWidget::title {
                background-color: #0f172a;
                color: #38bdf8;
                font-weight: bold;
                padding: 6px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            }
            QWidget#organizerContent {
                background-color: #0b0f19;
                color: #e2e8f0;
            }
            QLineEdit, QComboBox, QSpinBox {
                background-color: #1e293b;
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 4px;
                color: #f8fafc;
                padding: 4px 8px;
                font-size: 11px;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
                border: 1px solid #06b6d4;
            }
            QTreeWidget {
                background-color: #0f172a;
                alternate-background-color: #162032;
                color: #e2e8f0;
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 6px;
            }
            QHeaderView::section {
                background-color: #1e293b;
                color: #38bdf8;
                font-weight: bold;
                padding: 4px;
                border: none;
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            }
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 4px;
                padding: 4px 10px;
                font-weight: 600;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: rgba(6, 182, 212, 0.18);
                border-color: #06b6d4;
                color: #38bdf8;
            }
            QPushButton#btnApplyBatch {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
            }
            QPushButton#btnApplyBatch:hover {
                background-color: #0369a1;
            }
            QGroupBox {
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 10px;
                font-weight: bold;
                color: #94a3b8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
        """)

    def _setup_ui(self) -> None:
        container = QWidget()
        container.setObjectName("organizerContent")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # 1. Top Controls Bar: Grouping Selector & Live Filter
        top_frame = QFrame()
        top_layout = QVBoxLayout(top_frame)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(4)

        combo_row = QHBoxLayout()
        lbl_group = QLabel("Group By:")
        lbl_group.setStyleSheet("font-weight: bold; color: #94a3b8;")
        self.grouping_combo = QComboBox()
        self.grouping_combo.addItems([
            "By Phase",
            "By Type",
            "By Profile",
            "By Material",
            "By Class",
            "By Lock Owner",
            "By Story / Elevation"
        ])
        self.grouping_combo.currentIndexChanged.connect(self._on_grouping_changed)
        combo_row.addWidget(lbl_group)
        combo_row.addWidget(self.grouping_combo, 1)
        top_layout.addLayout(combo_row)

        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("Filter elements (name, profile, phase)...")
        self.filter_input.textChanged.connect(self._on_filter_changed)
        top_layout.addWidget(self.filter_input)

        layout.addWidget(top_frame)

        # 2. 3D Viewport Heatmap Colorizer & Isolation Toolbar
        toolbar_row = QHBoxLayout()
        toolbar_row.setSpacing(4)

        self.btn_color_class = QPushButton("Class")
        self.btn_color_class.setIcon(RibbonIconPainter.get_icon("heatmap"))
        self.btn_color_class.setToolTip("Color 3D Viewport by Tekla Class")
        self.btn_color_class.clicked.connect(lambda: self.color_mode_changed.emit("CLASS"))
        toolbar_row.addWidget(self.btn_color_class)

        self.btn_color_phase = QPushButton("Phase")
        self.btn_color_phase.setIcon(RibbonIconPainter.get_icon("phase"))
        self.btn_color_phase.setToolTip("Color 3D Viewport by Construction Phase")
        self.btn_color_phase.clicked.connect(lambda: self.color_mode_changed.emit("PHASE"))
        toolbar_row.addWidget(self.btn_color_phase)

        self.btn_color_profile = QPushButton("Profile")
        self.btn_color_profile.setIcon(RibbonIconPainter.get_icon("beam"))
        self.btn_color_profile.setToolTip("Color 3D Viewport by Profile Geometry")
        self.btn_color_profile.clicked.connect(lambda: self.color_mode_changed.emit("PROFILE"))
        toolbar_row.addWidget(self.btn_color_profile)

        self.btn_color_lock = QPushButton("Lock")
        self.btn_color_lock.setIcon(RibbonIconPainter.get_icon("lock"))
        self.btn_color_lock.setToolTip("Color 3D Viewport by Model Checkout Lock")
        self.btn_color_lock.clicked.connect(lambda: self.color_mode_changed.emit("LOCK_OWNER"))
        toolbar_row.addWidget(self.btn_color_lock)

        self.btn_isolate = QPushButton("Isolate")
        self.btn_isolate.setIcon(RibbonIconPainter.get_icon("isolate"))
        self.btn_isolate.setToolTip("Toggle 3D Viewport Ghosting / Isolation for selected category")
        self.btn_isolate.clicked.connect(self._toggle_isolation)
        toolbar_row.addWidget(self.btn_isolate)

        layout.addLayout(toolbar_row)

        # 3. Categorization Tree
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Category / Group", "Count", "Weight (t)", "Length (m)"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self.tree, 1)

        # 4. Batch Property Editor Box
        self.batch_box = QGroupBox("Batch Property Editor")
        batch_layout = QFormLayout(self.batch_box)
        batch_layout.setContentsMargins(8, 8, 8, 8)
        batch_layout.setSpacing(6)

        self.batch_phase_spin = QSpinBox()
        self.batch_phase_spin.setRange(1, 999)
        self.batch_phase_spin.setValue(1)
        batch_layout.addRow("Set Phase:", self.batch_phase_spin)

        self.batch_class_input = QLineEdit()
        self.batch_class_input.setPlaceholderText("Class (e.g. 1, 2, 7)")
        batch_layout.addRow("Set Class:", self.batch_class_input)

        self.btn_apply_batch = QPushButton("Apply to Selected Group")
        self.btn_apply_batch.setObjectName("btnApplyBatch")
        self.btn_apply_batch.setIcon(RibbonIconPainter.get_icon("transform"))
        self.btn_apply_batch.clicked.connect(self._apply_batch_properties)
        batch_layout.addRow(self.btn_apply_batch)

        layout.addWidget(self.batch_box)

        # 5. Bottom Status Bar & Export Actions
        bot_row = QHBoxLayout()
        self.lbl_status = QLabel("Total: 0 Objects | 0.00 t")
        self.lbl_status.setStyleSheet("color: #94a3b8; font-weight: bold;")
        bot_row.addWidget(self.lbl_status, 1)

        self.btn_export = QPushButton("Export CSV")
        self.btn_export.setIcon(RibbonIconPainter.get_icon("bom"))
        self.btn_export.clicked.connect(self._export_csv)
        bot_row.addWidget(self.btn_export)

        layout.addLayout(bot_row)
        self.setWidget(container)

    def refresh_data(self) -> None:
        """Re-evaluates groupings from the active scene objects."""
        method = self.grouping_combo.currentText()
        filter_text = self.filter_input.text().lower().strip()

        # Filter objects if search query is provided
        if filter_text:
            filtered_objs = [
                o for o in self.scene_objects
                if filter_text in str(o.get("name", "")).lower()
                or filter_text in str(o.get("profile", "")).lower()
                or filter_text in str(o.get("material", "")).lower()
                or filter_text in str(o.get("phase", "")).lower()
                or filter_text in str(o.get("class", "")).lower()
                or filter_text in str(o.get("type", "")).lower()
            ]
        else:
            filtered_objs = self.scene_objects

        # Group according to chosen criterion
        if method == "By Phase":
            self.current_groups = self.organizer.group_by_phase(filtered_objs)
        elif method == "By Type":
            self.current_groups = self.organizer.group_by_type(filtered_objs)
        elif method == "By Profile":
            self.current_groups = self.organizer.group_by_profile(filtered_objs)
        elif method == "By Material":
            self.current_groups = self.organizer.group_by_material(filtered_objs)
        elif method == "By Class":
            self.current_groups = self.organizer.group_by_class(filtered_objs)
        elif method == "By Lock Owner":
            self.current_groups = self._group_by_lock(filtered_objs)
        elif method == "By Story / Elevation":
            self.current_groups = self._group_by_elevation(filtered_objs)
        else:
            self.current_groups = self.organizer.group_by_type(filtered_objs)

        self._populate_tree()

    def _group_by_lock(self, objects: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        groups: Dict[str, List[Dict[str, Any]]] = {
            "Unlocked": [],
            "Locked by Me": [],
            "Locked by Teammates": []
        }
        if not self.lock_mgr:
            groups["Unlocked"] = list(objects)
            return groups

        for obj in objects:
            oid = str(obj.get("id"))
            lock = self.lock_mgr.get_lock_info(oid)
            if not lock:
                groups["Unlocked"].append(obj)
            elif str(lock.locked_by_id) == "1":
                groups["Locked by Me"].append(obj)
            else:
                groups["Locked by Teammates"].append(obj)

        return {k: v for k, v in groups.items() if v}

    def _group_by_elevation(self, objects: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        groups: Dict[str, List[Dict[str, Any]]] = {}
        for obj in objects:
            cz = float(obj.get("cz", 0.0))
            level = int(round(cz / 3000.0)) * 3000
            lvl_name = f"Elevation +{level} mm" if level >= 0 else f"Elevation {level} mm"
            if lvl_name not in groups:
                groups[lvl_name] = []
            groups[lvl_name].append(obj)
        return groups

    def _populate_tree(self) -> None:
        self.tree.clear()
        total_weight_kg = 0.0
        total_objects = 0

        for group_name, objects in sorted(self.current_groups.items()):
            count = len(objects)
            total_objects += count
            group_weight_kg = sum(float(o.get("weight", 0.0)) for o in objects)
            total_weight_kg += group_weight_kg
            group_length_m = sum(float(o.get("length", 0.0)) for o in objects) / 1000.0

            item = QTreeWidgetItem(self.tree)
            item.setText(0, str(group_name))
            item.setText(1, str(count))
            item.setText(2, f"{group_weight_kg / 1000.0:.2f}")
            item.setText(3, f"{group_length_m:.1f}")

            obj_ids = [o.get("id") for o in objects if "id" in o]
            item.setData(0, Qt.ItemDataRole.UserRole, obj_ids)

        self.lbl_status.setText(f"Total: {total_objects} Objects | {total_weight_kg / 1000.0:.2f} t")

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        obj_ids = item.data(0, Qt.ItemDataRole.UserRole)
        if obj_ids:
            self.selected_group_ids = obj_ids
            self.objects_selected.emit(obj_ids)
            if self.is_isolated:
                self.isolation_requested.emit(obj_ids)

    def _toggle_isolation(self) -> None:
        self.is_isolated = not self.is_isolated
        if self.is_isolated:
            self.btn_isolate.setStyleSheet("background-color: #0284c7; color: #ffffff; border: 1px solid #38bdf8;")
            self.isolation_requested.emit(self.selected_group_ids)
        else:
            self.btn_isolate.setStyleSheet("")
            self.isolation_requested.emit([])

    def _on_grouping_changed(self, idx: int) -> None:
        self.refresh_data()

    def _on_filter_changed(self, text: str) -> None:
        self.refresh_data()

    def _apply_batch_properties(self) -> None:
        if not self.selected_group_ids:
            if "PYTEST_CURRENT_TEST" not in os.environ:
                QMessageBox.information(self, "Batch Property", "Please select a group in the Organizer tree first.")
            return

        new_phase = str(self.batch_phase_spin.value())
        new_class = self.batch_class_input.text().strip()

        updates: Dict[str, Any] = {"phase": new_phase}
        if new_class:
            updates["class"] = new_class

        # Update in-memory objects
        affected = 0
        for obj in self.scene_objects:
            if obj.get("id") in self.selected_group_ids:
                obj.update(updates)
                affected += 1

        self.batch_property_applied.emit({
            "element_ids": self.selected_group_ids,
            "properties": updates
        })
        self.refresh_data()
        if "PYTEST_CURRENT_TEST" not in os.environ:
            QMessageBox.information(self, "Batch Updated", f"Successfully updated {affected} elements to Phase {new_phase}.")

    def _export_csv(self) -> None:
        if not self.current_groups:
            QMessageBox.warning(self, "Export CSV", "No data available to export.")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Export Organizer Data", "organizer_summary.csv", "CSV Files (*.csv)")
        if not file_path:
            return

        try:
            with open(file_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Category", "Count", "Total Weight (t)", "Total Length (m)"])
                for cat, objs in self.current_groups.items():
                    w_t = sum(float(o.get("weight", 0.0)) for o in objs) / 1000.0
                    l_m = sum(float(o.get("length", 0.0)) for o in objs) / 1000.0
                    writer.writerow([cat, len(objs), f"{w_t:.2f}", f"{l_m:.2f}"])
            QMessageBox.information(self, "Export Complete", f"Exported organizer data to:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export CSV: {e}")
