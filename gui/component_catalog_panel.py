"""
component_catalog_panel.py

Applications & Components Catalog Side Panel (Ctrl+F) for OpenBIM / NexTructures.
Provides 100% Trimble Tekla Structures 2022 user experience:
- Search filter line edit with instant fuzzy searching
- Categorized hierarchical tree of system connection macros, detailing tools, and concrete elements
- Detail card showing macro number, title, category, description, and "Insert Component" action
- Emits component_activated(macro_number: str) signal to 3D Viewport to enter interactive pick sequence.

Strict zero-emoji compliance.
"""

from __future__ import annotations
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QTreeWidget, QTreeWidgetItem,
    QLabel, QPushButton, QFrame, QSplitter
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QColor, QFont


class ComponentCatalogPanel(QWidget):
    """
    Tekla Structures 2022 Applications & Components Side Dock Panel (Ctrl+F).
    """
    component_activated = Signal(str)  # Emits macro number (e.g. "1042", "146", "144")

    SYSTEM_COMPONENTS = [
        # (Macro, Name, Category, Description)
        ("1042", "Base plate (1042)", "Base Plate Connections", "Standard column base plate with anchor bolts and welds"),
        ("1004", "Heavy base plate (1004)", "Base Plate Connections", "Heavy structural column base plate with high-capacity anchor rods"),
        ("1047", "Anchor bolt layout (1047)", "Base Plate Connections", "Cast-in anchor bolt group and setting template"),
        ("146", "Shear plate simple (146)", "Beam to Column / Girder", "Single web shear tab / fin plate connection with high-strength bolts"),
        ("144", "End plate (144)", "Beam to Column / Girder", "Bolted shear end plate welded to secondary beam web"),
        ("141", "Clip angle (141)", "Beam to Column / Girder", "Double bolted/welded web angle cleats with standard AISC/CISC gauge lines"),
        ("40", "Haunch (40)", "Beam to Column / Girder", "Rigid beam-to-column moment connection with flange welds and web shear tab"),
        ("106", "Apex haunch (106)", "Portal Frames", "Rafter ridge apex haunch connection plate with moment bolts"),
        ("11", "Bracing gusset (11)", "Bracing Connections", "Diagonal bracing tube or angle gusset plate connection"),
        ("20", "Tube gusset (20)", "Bracing Connections", "Multi-brace chevron and K-bracing gusset connection"),
        ("77", "Column splice (77)", "Splices", "Bolted column or beam flange and web splice plates"),
        ("1003", "Stiffeners (1003)", "Detailing Tools", "Transverse web and flange continuity stiffener plates with corner snips"),
        ("1060", "Corner snip (1060)", "Detailing Tools", "Weld clearance corner chamfers and snips"),
        ("56", "Hollowcore slab layout (56)", "Concrete & Precast", "Precast hollowcore extruded floor slab layout"),
        ("57", "Sandwich wall (57)", "Concrete & Precast", "Precast concrete insulated sandwich wall panels"),
        ("80", "Lifting anchor (80)", "Concrete & Precast", "Cast-in lifting anchor studs and rigging clutch recess"),
        ("126", "Anchor channel (126)", "Concrete & Precast", "Cold-formed cast-in anchor channels (Halfen HTA/HZA)"),
    ]

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("ComponentCatalogPanel")
        self._selected_macro: Optional[str] = None

        self._setup_ui()
        self.populate_tree()
        self.set_theme_mode("dark")

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Header Title
        lbl_title = QLabel("Applications & Components", self)
        lbl_title.setObjectName("lbl_catalog_title")
        lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(lbl_title)

        # Search / Filter Bar
        self.search_edit = QLineEdit(self)
        self.search_edit.setPlaceholderText("Search components (Ctrl+F)...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._on_search_changed)
        layout.addWidget(self.search_edit)

        # Splitter for Tree and Description Card
        splitter = QSplitter(Qt.Orientation.Vertical, self)
        splitter.setChildrenCollapsible(False)

        # Tree Widget
        self.tree = QTreeWidget(splitter)
        self.tree.setHeaderHidden(True)
        self.tree.itemSelectionChanged.connect(self._on_item_selected)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        splitter.addWidget(self.tree)

        # Detail / Action Card
        self.card = QFrame(splitter)
        self.card.setObjectName("card_component_info")
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(8, 8, 8, 8)
        card_layout.setSpacing(4)

        self.lbl_card_title = QLabel("Select a component", self.card)
        self.lbl_card_title.setStyleSheet("font-weight: bold; font-size: 12px; color: #f8fafc;")
        self.lbl_card_desc = QLabel("Browse standard Tekla connection macros above.", self.card)
        self.lbl_card_desc.setWordWrap(True)
        self.lbl_card_desc.setStyleSheet("color: #94a3b8; font-size: 11px;")

        self.btn_insert = QPushButton("Insert Component", self.card)
        self.btn_insert.setEnabled(False)
        self.btn_insert.clicked.connect(self._on_insert_clicked)

        card_layout.addWidget(self.lbl_card_title)
        card_layout.addWidget(self.lbl_card_desc)
        card_layout.addStretch()
        card_layout.addWidget(self.btn_insert)

        splitter.addWidget(self.card)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)

        layout.addWidget(splitter)

    def populate_tree(self, filter_text: str = "") -> None:
        """Populates categorized component tree matching the search filter."""
        self.tree.clear()
        query = filter_text.strip().lower()

        categories: Dict[str, List[Tuple[str, str, str, str]]] = {}
        for item in self.SYSTEM_COMPONENTS:
            macro, name, cat, desc = item
            if query:
                if query not in macro.lower() and query not in name.lower() and query not in cat.lower() and query not in desc.lower():
                    continue
            categories.setdefault(cat, []).append(item)

        for cat_name, items in sorted(categories.items()):
            cat_item = QTreeWidgetItem([cat_name])
            cat_item.setFlags(cat_item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            cat_item.setFont(0, QFont("Segoe UI", 10, QFont.Weight.Bold))
            self.tree.addTopLevelItem(cat_item)

            for macro, name, _, desc in items:
                child = QTreeWidgetItem([name])
                child.setData(0, Qt.ItemDataRole.UserRole, macro)
                child.setData(0, Qt.ItemDataRole.UserRole + 1, desc)
                cat_item.addChild(child)

            cat_item.setExpanded(True)

    def _on_search_changed(self, text: str) -> None:
        self.populate_tree(text)

    def _on_item_selected(self) -> None:
        items = self.tree.selectedItems()
        if not items:
            self.btn_insert.setEnabled(False)
            self._selected_macro = None
            return

        item = items[0]
        macro = item.data(0, Qt.ItemDataRole.UserRole)
        desc = item.data(0, Qt.ItemDataRole.UserRole + 1)
        if macro:
            self._selected_macro = str(macro)
            self.lbl_card_title.setText(item.text(0))
            self.lbl_card_desc.setText(desc or "")
            self.btn_insert.setEnabled(True)
        else:
            self._selected_macro = None
            self.btn_insert.setEnabled(False)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        macro = item.data(0, Qt.ItemDataRole.UserRole)
        if macro:
            self._selected_macro = str(macro)
            self.component_activated.emit(str(macro))

    def _on_insert_clicked(self) -> None:
        if self._selected_macro:
            self.component_activated.emit(self._selected_macro)

    def set_theme_mode(self, mode: str = "dark") -> None:
        """Applies consistent styling for dark or light viewport theme."""
        is_light = (mode == "light")
        bg = "#ffffff" if is_light else "#0f172a"
        card_bg = "#f1f5f9" if is_light else "#1e293b"
        border = "#cbd5e1" if is_light else "#334155"
        text = "#0f172a" if is_light else "#f8fafc"
        accent = "#0284c7"

        self.setStyleSheet(f"""
            QWidget#ComponentCatalogPanel {{
                background-color: {bg};
                border-left: 1px solid {border};
            }}
            QLineEdit {{
                background-color: {card_bg};
                color: {text};
                border: 1px solid {border};
                border-radius: 5px;
                padding: 5px 8px;
                font-size: 11px;
            }}
            QLineEdit:focus {{
                border-color: {accent};
            }}
            QTreeWidget {{
                background-color: {bg};
                color: {text};
                border: 1px solid {border};
                border-radius: 5px;
            }}
            QTreeWidget::item:selected {{
                background-color: {accent};
                color: #ffffff;
            }}
            QFrame#card_component_info {{
                background-color: {card_bg};
                border: 1px solid {border};
                border-radius: 6px;
            }}
            QPushButton {{
                background-color: {accent};
                color: #ffffff;
                border: none;
                border-radius: 5px;
                padding: 6px 12px;
                font-weight: bold;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: #0369a1;
            }}
            QPushButton:disabled {{
                background-color: #64748b;
                color: #cbd5e1;
            }}
        """)
