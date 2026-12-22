"""
gui/model_tree.py

Modern Dynamic Model Hierarchy Tree Browser for Nextructures 2026.
Features:
- Dynamically synchronized with Viewport3D scene objects.
- Categorized by structural member type (Columns, Beams, Plates, Slabs/Footings, Rebar, Components).
- Live element count badges and status summaries.
- Real-time search filter with recursive match.
- Per-element and per-category visibility toggle checkboxes.
- Two-way selection synchronization with 3D and 2D viewports.
- Light and Dark theme support.
"""

from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeView, QLineEdit,
    QLabel, QPushButton, QToolButton, QFrame, QSizePolicy
)
from PySide6.QtGui import QStandardItemModel, QStandardItem, QColor, QFont, QBrush, QIcon
from PySide6.QtCore import Qt, Signal, QSortFilterProxyModel, QModelIndex


class ModelTree(QWidget):
    """
    Hierarchical structural BIM model browser.
    """
    object_selected = Signal(int)                 # Emits object ID
    object_double_clicked = Signal(int)          # Emits object ID (for camera focus)
    visibility_toggled = Signal(int, bool)       # Emits (object_id, visible)
    category_visibility_toggled = Signal(str, bool) # Emits (category_type, visible)

    # Classification rules mapping object 'type' to display categories
    CATEGORY_MAP = {
        "COLUMN": ("Columns", "#0284c7"),
        "BEAM": ("Beams & Rafters", "#10b981"),
        "GIRDER": ("Beams & Rafters", "#10b981"),
        "PURLIN": ("Beams & Rafters", "#10b981"),
        "PLATE": ("Plates & Baseplates", "#f59e0b"),
        "BASEPLATE": ("Plates & Baseplates", "#f59e0b"),
        "ENDPLATE": ("Plates & Baseplates", "#f59e0b"),
        "STIFFENER": ("Plates & Baseplates", "#f59e0b"),
        "SLAB": ("Slabs & Footings", "#8b5cf6"),
        "FOUNDATION": ("Slabs & Footings", "#8b5cf6"),
        "FOOTING": ("Slabs & Footings", "#8b5cf6"),
        "REBAR": ("Rebar & Reinforcement", "#ec4899"),
        "REINFORCEMENT": ("Rebar & Reinforcement", "#ec4899"),
        "CONNECTION": ("Components & Joints", "#06b6d4"),
        "COMPONENT": ("Components & Joints", "#06b6d4"),
    }

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.scene_objects_cache: List[Dict[str, Any]] = []
        self.model_name_cache: str = "Active Structural Model"
        self.tree_display_mode: str = "ASSEMBLY"  # "ASSEMBLY" (Tekla default) or "CATEGORY"
        self._is_updating_selection: bool = False
        self._current_theme_mode: str = "light"

        self.layout_main = QVBoxLayout(self)
        self.layout_main.setContentsMargins(6, 6, 6, 6)
        self.layout_main.setSpacing(6)

        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self) -> None:
        # 1. Search Box with Clear Button
        search_container = QFrame()
        search_container.setObjectName("searchContainer")
        search_layout = QHBoxLayout(search_container)
        search_layout.setContentsMargins(6, 2, 6, 2)
        search_layout.setSpacing(4)

        lbl_icon = QLabel("Search:")
        lbl_icon.setStyleSheet("font-size: 10px; font-weight: bold; background: transparent; border: none; color: #64748b;")
        search_layout.addWidget(lbl_icon)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Filter by name, profile, material, mark...")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self.filter_tree)
        search_layout.addWidget(self.search_box, 1)

        self.layout_main.addWidget(search_container)

        # 2. Category Summary Bar (Count Pills)
        self.stats_label = QLabel("0 elements in scene")
        self.stats_label.setObjectName("statsLabel")
        self.stats_label.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.layout_main.addWidget(self.stats_label)

        # 3. Action Toolbar (Mode Switcher, Expand, Collapse, Toggle Visibility)
        tools_layout = QHBoxLayout()
        tools_layout.setContentsMargins(0, 0, 0, 0)
        tools_layout.setSpacing(4)

        self.btn_mode_assembly = QToolButton()
        self.btn_mode_assembly.setText("Assemblies")
        self.btn_mode_assembly.setCheckable(True)
        self.btn_mode_assembly.setChecked(True)
        self.btn_mode_assembly.setToolTip("View elements structured by Tekla Assembly hierarchy")
        self.btn_mode_assembly.clicked.connect(lambda: self.set_tree_display_mode("ASSEMBLY"))
        tools_layout.addWidget(self.btn_mode_assembly)

        self.btn_mode_category = QToolButton()
        self.btn_mode_category.setText("Categories")
        self.btn_mode_category.setCheckable(True)
        self.btn_mode_category.setChecked(False)
        self.btn_mode_category.setToolTip("View elements grouped by member categories")
        self.btn_mode_category.clicked.connect(lambda: self.set_tree_display_mode("CATEGORY"))
        tools_layout.addWidget(self.btn_mode_category)

        tools_layout.addSpacing(6)

        self.btn_expand = QToolButton()
        self.btn_expand.setText("+ Expand")
        self.btn_expand.setToolTip("Expand all model tree branches")
        self.btn_expand.clicked.connect(self.expand_all)
        tools_layout.addWidget(self.btn_expand)

        self.btn_collapse = QToolButton()
        self.btn_collapse.setText("- Collapse")
        self.btn_collapse.setToolTip("Collapse all model tree branches")
        self.btn_collapse.clicked.connect(self.collapse_all)
        tools_layout.addWidget(self.btn_collapse)

        self.btn_toggle_vis = QToolButton()
        self.btn_toggle_vis.setText("Show All")
        self.btn_toggle_vis.setToolTip("Show / Hide all elements")
        self.btn_toggle_vis.clicked.connect(self._toggle_all_visibility)
        tools_layout.addWidget(self.btn_toggle_vis)

        tools_layout.addStretch()
        self.layout_main.addLayout(tools_layout)

        # 4. Tree View
        self.tree_view = QTreeView()
        self.tree_view.setHeaderHidden(True)
        self.tree_view.setAlternatingRowColors(True)
        self.tree_view.setAnimated(True)
        self.tree_view.setUniformRowHeights(True)

        self.model = QStandardItemModel(self)
        self.model.itemChanged.connect(self._on_item_changed)

        self.proxy_model = QSortFilterProxyModel(self)
        self.proxy_model.setSourceModel(self.model)
        self.proxy_model.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.proxy_model.setRecursiveFilteringEnabled(True)

        self.tree_view.setModel(self.proxy_model)
        self.tree_view.clicked.connect(self._on_tree_clicked)
        self.tree_view.doubleClicked.connect(self._on_tree_double_clicked)

        self.layout_main.addWidget(self.tree_view, 1)

    def set_tree_display_mode(self, mode: str) -> None:
        """Switches tree hierarchy view between 'ASSEMBLY' and 'CATEGORY'."""
        self.tree_display_mode = mode.upper()
        if hasattr(self, "btn_mode_assembly"):
            self.btn_mode_assembly.setChecked(self.tree_display_mode == "ASSEMBLY")
        if hasattr(self, "btn_mode_category"):
            self.btn_mode_category.setChecked(self.tree_display_mode == "CATEGORY")
        self.populate_from_scene(self.scene_objects_cache, getattr(self, "model_name_cache", "Active Structural Model"))

    def populate_from_scene(self, scene_objects: List[Dict[str, Any]], model_name: str = "Active Structural Model") -> None:
        """
        Dynamically populates tree hierarchy from 3D viewport scene objects.
        Dispatches to Assembly Hierarchy or Category mode.
        """
        self.scene_objects_cache = scene_objects or []
        self.model_name_cache = model_name

        try:
            self.model.itemChanged.disconnect(self._on_item_changed)
        except Exception:
            pass

        self.model.clear()

        total_count = len(self.scene_objects_cache)
        self.stats_label.setText(f"{total_count} elements in model")

        if not self.scene_objects_cache:
            empty_item = QStandardItem("Empty Workspace (No elements)")
            empty_item.setEnabled(False)
            empty_item.setForeground(QBrush(QColor("#94a3b8")))
            self.model.appendRow(empty_item)
            try:
                self.model.itemChanged.connect(self._on_item_changed)
            except Exception:
                pass
            return

        if self.tree_display_mode == "ASSEMBLY":
            self._populate_assembly_hierarchy_tree(self.scene_objects_cache, model_name)
        else:
            self._populate_category_tree(self.scene_objects_cache, model_name)

        try:
            self.model.itemChanged.connect(self._on_item_changed)
        except Exception:
            pass

        # Expand root and first level by default
        self.tree_view.expand(self.proxy_model.index(0, 0))
        root_item = self.model.item(0)
        if root_item:
            for row in range(root_item.rowCount()):
                child_idx = self.model.index(row, 0, root_item.index())
                proxy_idx = self.proxy_model.mapFromSource(child_idx)
                self.tree_view.expand(proxy_idx)

    def _populate_assembly_hierarchy_tree(self, scene_objects: List[Dict[str, Any]], model_name: str) -> None:
        total_count = len(scene_objects)
        root_item = QStandardItem(f"Model: {model_name} ({total_count})")
        root_item.setCheckable(True)
        root_item.setCheckState(Qt.CheckState.Checked)
        root_item.setEditable(False)
        root_item.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        root_item.setData("ROOT", Qt.ItemDataRole.UserRole + 1)

        assemblies_map: Dict[str, Dict[str, Any]] = {}
        standalone_parts: List[Dict[str, Any]] = []

        main_parts_by_id = {}
        for obj in scene_objects:
            oid = obj.get("id")
            if obj.get("is_main_part", False) or (obj.get("main_part_id") == oid):
                main_parts_by_id[oid] = obj

        for obj in scene_objects:
            oid = obj.get("id")
            main_id = obj.get("main_part_id")
            ass_mark = obj.get("assembly_mark")

            key = None
            if main_id and main_id in main_parts_by_id:
                key = f"MAIN_{main_id}"
            elif obj.get("is_main_part"):
                key = f"MAIN_{oid}"
            elif ass_mark and "?" not in str(ass_mark):
                key = f"MARK_{ass_mark}"

            if key:
                if key not in assemblies_map:
                    assemblies_map[key] = {
                        "mark": ass_mark or (main_parts_by_id.get(main_id, {}).get("assembly_mark") if main_id else f"A/{oid}"),
                        "main": None,
                        "secondaries": [],
                        "welds": [],
                        "bolts": []
                    }
                entry = assemblies_map[key]
                if (obj.get("is_main_part") or (main_id == oid)) and entry["main"] is None:
                    entry["main"] = obj
                    if ass_mark:
                        entry["mark"] = ass_mark
                elif obj.get("type") == "WELD":
                    entry["welds"].append(obj)
                elif obj.get("type") in ("BOLT", "BOLT_GROUP"):
                    entry["bolts"].append(obj)
                else:
                    entry["secondaries"].append(obj)
            else:
                standalone_parts.append(obj)

        for key, entry in sorted(assemblies_map.items(), key=lambda x: str(x[1].get("mark", ""))):
            main_obj = entry["main"]
            if not main_obj and entry["secondaries"]:
                main_obj = entry["secondaries"].pop(0)

            main_id = main_obj.get("id") if main_obj else 0
            mark_text = entry["mark"] or (main_obj.get("assembly_mark") if main_obj else f"A/{main_id}")
            member_count = (1 if main_obj else 0) + len(entry["secondaries"]) + len(entry["welds"]) + len(entry["bolts"])

            ass_header = QStandardItem(f"Assembly [{mark_text}] ({member_count} items)")
            ass_header.setCheckable(True)
            ass_header.setCheckState(Qt.CheckState.Checked)
            ass_header.setEditable(False)
            ass_header.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            ass_header.setData(main_id, Qt.ItemDataRole.UserRole)
            ass_header.setData("ASSEMBLY", Qt.ItemDataRole.UserRole + 1)
            ass_header.setForeground(QBrush(QColor("#ea580c")))

            if main_obj:
                m_name = main_obj.get("name") or f"{main_obj.get('type', 'Part')} #{main_id}"
                m_prof = main_obj.get("profile", "")
                m_label = f"[MAIN] #{main_id} {m_name}"
                if m_prof:
                    m_label += f" [{m_prof}]"
                main_item = QStandardItem(m_label)
                main_item.setCheckable(True)
                main_item.setCheckState(Qt.CheckState.Checked if main_obj.get("visible", True) else Qt.CheckState.Unchecked)
                main_item.setEditable(False)
                main_item.setData(main_id, Qt.ItemDataRole.UserRole)
                main_item.setData("ELEMENT", Qt.ItemDataRole.UserRole + 1)
                main_item.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
                main_item.setForeground(QBrush(QColor("#ea580c")))
                main_item.setToolTip(f"ASSEMBLY MAIN PART\nID: {main_id}\nProfile: {m_prof}\nAssembly: {mark_text}")
                ass_header.appendRow(main_item)

            for sec_obj in entry["secondaries"]:
                s_id = sec_obj.get("id")
                s_name = sec_obj.get("name") or f"{sec_obj.get('type', 'Part')} #{s_id}"
                s_prof = sec_obj.get("profile", "")
                s_label = f"[SEC] #{s_id} {s_name}"
                if s_prof:
                    s_label += f" [{s_prof}]"
                sec_item = QStandardItem(s_label)
                sec_item.setCheckable(True)
                sec_item.setCheckState(Qt.CheckState.Checked if sec_obj.get("visible", True) else Qt.CheckState.Unchecked)
                sec_item.setEditable(False)
                sec_item.setData(s_id, Qt.ItemDataRole.UserRole)
                sec_item.setData("ELEMENT", Qt.ItemDataRole.UserRole + 1)
                sec_item.setForeground(QBrush(QColor("#ca8a04")))
                sec_item.setToolTip(f"SECONDARY PART\nID: {s_id}\nProfile: {s_prof}\nAssembly: {mark_text}")
                ass_header.appendRow(sec_item)

            for w_obj in entry["welds"]:
                w_id = w_obj.get("id")
                w_size = w_obj.get("size", 6.0)
                w_type = w_obj.get("weld_type", "FILLET")
                w_label = f"[WELD] #{w_id} {w_type} {w_size}mm"
                w_item = QStandardItem(w_label)
                w_item.setCheckable(True)
                w_item.setCheckState(Qt.CheckState.Checked if w_obj.get("visible", True) else Qt.CheckState.Unchecked)
                w_item.setEditable(False)
                w_item.setData(w_id, Qt.ItemDataRole.UserRole)
                w_item.setData("ELEMENT", Qt.ItemDataRole.UserRole + 1)
                w_item.setForeground(QBrush(QColor("#0891b2")))
                ass_header.appendRow(w_item)

            for b_obj in entry["bolts"]:
                b_id = b_obj.get("id")
                b_dia = b_obj.get("diameter", 20.0)
                b_label = f"[BOLT] #{b_id} M{int(b_dia) if b_dia == int(b_dia) else b_dia}"
                b_item = QStandardItem(b_label)
                b_item.setCheckable(True)
                b_item.setCheckState(Qt.CheckState.Checked if b_obj.get("visible", True) else Qt.CheckState.Unchecked)
                b_item.setEditable(False)
                b_item.setData(b_id, Qt.ItemDataRole.UserRole)
                b_item.setData("ELEMENT", Qt.ItemDataRole.UserRole + 1)
                b_item.setForeground(QBrush(QColor("#059669")))
                ass_header.appendRow(b_item)

            root_item.appendRow(ass_header)

        if standalone_parts:
            loose_header = QStandardItem(f"Standalone Parts ({len(standalone_parts)})")
            loose_header.setCheckable(True)
            loose_header.setCheckState(Qt.CheckState.Checked)
            loose_header.setEditable(False)
            loose_header.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
            loose_header.setData("STANDALONE", Qt.ItemDataRole.UserRole + 1)

            for l_obj in standalone_parts:
                lid = l_obj.get("id")
                lname = l_obj.get("name") or f"Part #{lid}"
                lprof = l_obj.get("profile", "")
                llabel = f"#{lid} {lname}"
                if lprof:
                    llabel += f" [{lprof}]"
                l_item = QStandardItem(llabel)
                l_item.setCheckable(True)
                l_item.setCheckState(Qt.CheckState.Checked if l_obj.get("visible", True) else Qt.CheckState.Unchecked)
                l_item.setEditable(False)
                l_item.setData(lid, Qt.ItemDataRole.UserRole)
                l_item.setData("ELEMENT", Qt.ItemDataRole.UserRole + 1)
                loose_header.appendRow(l_item)

            root_item.appendRow(loose_header)

        self.model.appendRow(root_item)

    def _populate_category_tree(self, scene_objects: List[Dict[str, Any]], model_name: str) -> None:
        total_count = len(scene_objects)
        root_item = QStandardItem(f"Model: {model_name} ({total_count})")
        root_item.setCheckable(True)
        root_item.setCheckState(Qt.CheckState.Checked)
        root_item.setEditable(False)
        root_font = QFont("Segoe UI", 10, QFont.Weight.Bold)
        root_item.setFont(root_font)
        root_item.setData("ROOT", Qt.ItemDataRole.UserRole + 1)

        categories: Dict[str, List[Dict[str, Any]]] = {}
        for obj in scene_objects:
            raw_type = str(obj.get("type", "OTHER")).upper()
            cat_info = self.CATEGORY_MAP.get(raw_type, ("Miscellaneous Parts", "#64748b"))
            cat_name = cat_info[0]
            if cat_name not in categories:
                categories[cat_name] = []
            categories[cat_name].append(obj)

        for cat_name, items in sorted(categories.items(), key=lambda c: len(c[1]), reverse=True):
            cat_item = QStandardItem(f"{cat_name} ({len(items)})")
            cat_item.setCheckable(True)
            cat_item.setCheckState(Qt.CheckState.Checked)
            cat_item.setEditable(False)
            cat_item.setData(cat_name, Qt.ItemDataRole.UserRole + 1)
            cat_font = QFont("Segoe UI", 9, QFont.Weight.DemiBold)
            cat_item.setFont(cat_font)

            for obj in items:
                obj_id = obj.get("id")
                name = obj.get("name") or f"Part #{obj_id}"
                profile = obj.get("profile", "")
                mat = obj.get("material", "")
                cls = obj.get("class", "")

                label_text = f"#{obj_id} {name}"
                if profile:
                    label_text += f" [{profile}]"
                if mat:
                    label_text += f" ({mat})"

                part_item = QStandardItem(label_text)
                part_item.setCheckable(True)
                is_visible = obj.get("visible", True)
                part_item.setCheckState(Qt.CheckState.Checked if is_visible else Qt.CheckState.Unchecked)
                part_item.setEditable(False)
                part_item.setData(obj_id, Qt.ItemDataRole.UserRole)
                part_item.setData("ELEMENT", Qt.ItemDataRole.UserRole + 1)

                part_item.setToolTip(
                    f"ID: {obj_id}\nName: {name}\nProfile: {profile}\nMaterial: {mat}\nClass: {cls}\n"
                    f"Position: ({obj.get('cx', 0):.0f}, {obj.get('cy', 0):.0f}, {obj.get('cz', 0):.0f}) mm"
                )

                cat_item.appendRow(part_item)

            root_item.appendRow(cat_item)

        self.model.appendRow(root_item)

    def select_object(self, obj_id: Optional[int]) -> None:
        """
        Highlights the corresponding item in the tree view when selected from 3D viewport.
        """
        if self._is_updating_selection:
            return

        self._is_updating_selection = True
        try:
            if obj_id is None:
                self.tree_view.clearSelection()
                return

            # Search source model for item with obj_id in UserRole
            found_index = self._find_item_by_id(self.model.invisibleRootItem(), obj_id)
            if found_index.isValid():
                proxy_index = self.proxy_model.mapFromSource(found_index)
                if proxy_index.isValid():
                    self.tree_view.setCurrentIndex(proxy_index)
                    self.tree_view.scrollTo(proxy_index)
        finally:
            self._is_updating_selection = False

    def _find_item_by_id(self, parent_item: QStandardItem, target_id: int) -> QModelIndex:
        for row in range(parent_item.rowCount()):
            child = parent_item.child(row)
            if child.data(Qt.ItemDataRole.UserRole) == target_id:
                return self.model.indexFromItem(child)
            if child.hasChildren():
                sub_res = self._find_item_by_id(child, target_id)
                if sub_res.isValid():
                    return sub_res
        return QModelIndex()

    def filter_tree(self, text: str) -> None:
        """Filters the tree view based on search text."""
        self.proxy_model.setFilterWildcard(f"*{text}*")
        if text.strip():
            self.tree_view.expandAll()

    def expand_all(self) -> None:
        self.tree_view.expandAll()

    def collapse_all(self) -> None:
        self.tree_view.collapseAll()

    def _toggle_all_visibility(self) -> None:
        root_item = self.model.item(0)
        if not root_item:
            return
        curr_state = root_item.checkState()
        new_state = Qt.CheckState.Unchecked if curr_state == Qt.CheckState.Checked else Qt.CheckState.Checked
        root_item.setCheckState(new_state)

    def _on_tree_clicked(self, proxy_index: QModelIndex) -> None:
        source_index = self.proxy_model.mapToSource(proxy_index)
        item = self.model.itemFromIndex(source_index)
        if not item:
            return

        obj_id = item.data(Qt.ItemDataRole.UserRole)
        if obj_id is not None:
            self._is_updating_selection = True
            try:
                self.object_selected.emit(int(obj_id))
            finally:
                self._is_updating_selection = False

    def _on_tree_double_clicked(self, proxy_index: QModelIndex) -> None:
        source_index = self.proxy_model.mapToSource(proxy_index)
        item = self.model.itemFromIndex(source_index)
        if not item:
            return

        obj_id = item.data(Qt.ItemDataRole.UserRole)
        if obj_id is not None:
            self.object_double_clicked.emit(int(obj_id))

    def _on_item_changed(self, item: QStandardItem) -> None:
        """Handles checkbox visibility toggling."""
        is_checked = (item.checkState() == Qt.CheckState.Checked)
        item_type = item.data(Qt.ItemDataRole.UserRole + 1)

        if item_type == "ELEMENT":
            obj_id = item.data(Qt.ItemDataRole.UserRole)
            if obj_id is not None:
                self.visibility_toggled.emit(int(obj_id), is_checked)
        else:
            def _propagate(parent_item: QStandardItem) -> None:
                for row in range(parent_item.rowCount()):
                    child = parent_item.child(row)
                    child.setCheckState(Qt.CheckState.Checked if is_checked else Qt.CheckState.Unchecked)
                    cid = child.data(Qt.ItemDataRole.UserRole)
                    if cid is not None:
                        self.visibility_toggled.emit(int(cid), is_checked)
                    if child.hasChildren():
                        _propagate(child)

            self.model.blockSignals(True)
            _propagate(item)
            self.model.blockSignals(False)

    def set_theme_mode(self, mode: str) -> None:
        self._current_theme_mode = mode.lower()
        self._apply_styles()

    def _apply_styles(self) -> None:
        is_light = (self._current_theme_mode == "light")
        bg_main = "#f8fafc" if is_light else "#0f172a"
        bg_tree = "#ffffff" if is_light else "#1e293b"
        fg_main = "#0f172a" if is_light else "#f1f5f9"
        border_col = "#cbd5e1" if is_light else "#334155"
        hover_bg = "#f1f5f9" if is_light else "#334155"
        sel_bg = "#e0f2fe" if is_light else "#0369a1"
        sel_fg = "#0369a1" if is_light else "#ffffff"

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {bg_main};
                color: {fg_main};
                font-family: 'Segoe UI', sans-serif;
                font-size: 11px;
            }}
            QFrame#searchContainer {{
                background-color: {bg_tree};
                border: 1px solid {border_col};
                border-radius: 6px;
            }}
            QLineEdit {{
                background-color: transparent;
                color: {fg_main};
                border: none;
                padding: 4px;
                font-size: 11px;
            }}
            QLabel#statsLabel {{
                color: #64748b;
                font-size: 10px;
                font-weight: 600;
                padding-left: 2px;
            }}
            QToolButton {{
                background-color: {bg_tree};
                color: {fg_main};
                border: 1px solid {border_col};
                border-radius: 4px;
                padding: 3px 8px;
                font-size: 10px;
                font-weight: 600;
            }}
            QToolButton:hover {{
                background-color: {hover_bg};
                border-color: #0284c7;
                color: #0284c7;
            }}
            QToolButton:checked {{
                background-color: #0284c7;
                color: #ffffff;
                border-color: #0284c7;
            }}
            QTreeView {{
                background-color: {bg_tree};
                color: {fg_main};
                border: 1px solid {border_col};
                border-radius: 6px;
                padding: 4px;
            }}
            QTreeView::item {{
                padding: 4px;
                border-radius: 4px;
                margin: 1px 0px;
            }}
            QTreeView::item:hover {{
                background-color: {hover_bg};
            }}
            QTreeView::item:selected {{
                background-color: {sel_bg};
                color: {sel_fg};
                font-weight: bold;
            }}
            QTreeView::branch {{
                background-color: transparent;
            }}
        """)
