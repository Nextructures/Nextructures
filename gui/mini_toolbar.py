"""
gui/mini_toolbar.py

Tekla Structures 2022 Contextual Mini Toolbar (Floating HUD).
Appears dynamically upon selecting an element in 3D/2D viewports:
- Class Color Picker (Classes 1 through 14)
- Profile Quick Changer
- Material Quick Changer
- Rotate 90\u00b0
- Inquire Object / Assembly
- Delete element
"""

from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QPushButton, QComboBox, QLineEdit,
    QLabel, QMenu, QWidgetAction, QGridLayout
)
from PySide6.QtGui import QColor, QFont, QCursor
from PySide6.QtCore import Qt, Signal, QPoint


TEKLA_CLASS_COLORS = {
    1: "#cccccc",  # Silver / Gray
    2: "#ef4444",  # Red
    3: "#22c55e",  # Green
    4: "#3b82f6",  # Blue
    5: "#06b6d4",  # Cyan
    6: "#eab308",  # Yellow
    7: "#ec4899",  # Magenta
    8: "#b45309",  # Brown
    9: "#15803d",  # Dark Green
    10: "#1d4ed8", # Dark Blue
    11: "#f97316", # Orange
    12: "#a855f7", # Purple
    13: "#f43f5e", # Pink
    14: "#84cc16", # Lime
}


class MiniToolbar(QWidget):
    """
    Contextual floating HUD Mini Toolbar matching Tekla Structures 2022.
    """
    class_changed = Signal(int)
    profile_changed = Signal(str)
    material_changed = Signal(str)
    rotate_requested = Signal()
    inquire_requested = Signal()
    delete_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.active_object: Optional[Dict[str, Any]] = None
        self._setup_ui()
        self.hide()

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QWidget#MiniToolbar {
                background-color: rgba(24, 25, 30, 0.95);
                border: 1px solid #38bdf8;
                border-radius: 6px;
            }
            QPushButton {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #334155;
                padding: 3px 7px;
                border-radius: 3px;
                font-size: 11px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #0284c7;
                border-color: #38bdf8;
            }
            QLineEdit, QComboBox {
                background-color: #0f1015;
                color: #f8fafc;
                border: 1px solid #334155;
                padding: 2px 6px;
                border-radius: 3px;
                font-size: 11px;
            }
        """)
        self.setObjectName("MiniToolbar")
        self.setFixedHeight(34)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(5)

        # 1. Class Color Swatch Button
        self.btn_class = QPushButton("\u2b1b", self)
        self.btn_class.setToolTip("Change Class Color (Tekla Classes 1-14)")
        self.btn_class.setFixedWidth(28)
        self.btn_class.clicked.connect(self._show_class_palette)
        layout.addWidget(self.btn_class)

        # 2. Profile Editor
        self.txt_profile = QLineEdit(self)
        self.txt_profile.setPlaceholderText("Profile...")
        self.txt_profile.setFixedWidth(85)
        self.txt_profile.setToolTip("Profile (Press Enter to Apply)")
        self.txt_profile.returnPressed.connect(self._on_profile_entered)
        layout.addWidget(self.txt_profile)

        # 3. Material Quick Selector
        self.combo_mat = QComboBox(self)
        self.combo_mat.addItems(["S355JR", "S275JR", "A992", "A36", "C30/37", "C25/30"])
        self.combo_mat.setFixedWidth(78)
        self.combo_mat.setToolTip("Material")
        self.combo_mat.currentTextChanged.connect(self._on_material_selected)
        layout.addWidget(self.combo_mat)

        # 4. Rotate 90\u00b0
        self.btn_rotate = QPushButton("\u21bb 90\u00b0", self)
        self.btn_rotate.setToolTip("Rotate Element 90\u00b0 around Axis")
        self.btn_rotate.clicked.connect(self.rotate_requested.emit)
        layout.addWidget(self.btn_rotate)

        # 5. Inquire
        self.btn_inquire = QPushButton("\u2139", self)
        self.btn_inquire.setToolTip("Inquire Object / Assembly (Shift+I / Shift+A)")
        self.btn_inquire.setFixedWidth(24)
        self.btn_inquire.clicked.connect(self.inquire_requested.emit)
        layout.addWidget(self.btn_inquire)

        # 6. Delete
        self.btn_delete = QPushButton("[DELETE]", self)
        self.btn_delete.setToolTip("Delete Element (Del)")
        self.btn_delete.setFixedWidth(24)
        self.btn_delete.setStyleSheet("QPushButton:hover { background-color: #ef4444; }")
        self.btn_delete.clicked.connect(self.delete_requested.emit)
        layout.addWidget(self.btn_delete)

    def attach_to_element(self, obj: Dict[str, Any], global_pos: Optional[QPoint] = None) -> None:
        """Updates toolbar values and positions it above selected element."""
        self.active_object = obj
        if not obj:
            self.hide()
            return

        # Update Class Swatch
        try:
            cls_num = int(obj.get("class", 1))
        except (ValueError, TypeError):
            cls_num = 1
        c_hex = TEKLA_CLASS_COLORS.get(cls_num, "#cccccc")
        self.btn_class.setStyleSheet(f"background-color: {c_hex}; color: {c_hex}; border: 1px solid #ffffff;")

        # Update Profile
        prof = str(obj.get("profile", ""))
        self.txt_profile.setText(prof)

        # Update Material
        mat = str(obj.get("material", "S355JR"))
        idx = self.combo_mat.findText(mat)
        if idx >= 0:
            self.combo_mat.blockSignals(True)
            self.combo_mat.setCurrentIndex(idx)
            self.combo_mat.blockSignals(False)

        # Position toolbar
        if global_pos:
            self.move(global_pos.x() - self.width() // 2, max(20, global_pos.y() - 50))
        self.show()
        self.raise_()

    def _show_class_palette(self) -> None:
        """Pops up 14 Tekla class color squares."""
        menu = QMenu(self)
        menu.setStyleSheet("background-color: #18191e; border: 1px solid #334155; padding: 4px;")

        grid_widget = QWidget(menu)
        grid = QGridLayout(grid_widget)
        grid.setContentsMargins(4, 4, 4, 4)
        grid.setSpacing(4)

        for c_id, c_hex in TEKLA_CLASS_COLORS.items():
            b = QPushButton(str(c_id), grid_widget)
            b.setFixedSize(26, 26)
            b.setStyleSheet(f"""
                QPushButton {{
                    background-color: {c_hex};
                    color: {'#ffffff' if c_id not in (1, 6) else '#000000'};
                    font-weight: bold;
                    border: 1px solid #ffffff;
                    border-radius: 3px;
                }}
                QPushButton:hover {{
                    border: 2px solid #38bdf8;
                }}
            """)
            b.clicked.connect(lambda _, cid=c_id: self._select_class(cid, menu))
            row = (c_id - 1) // 7
            col = (c_id - 1) % 7
            grid.addWidget(b, row, col)

        action = QWidgetAction(menu)
        action.setDefaultWidget(grid_widget)
        menu.addAction(action)
        menu.exec(QCursor.pos())

    def _select_class(self, class_num: int, menu: QMenu) -> None:
        menu.close()
        c_hex = TEKLA_CLASS_COLORS.get(class_num, "#cccccc")
        self.btn_class.setStyleSheet(f"background-color: {c_hex}; color: {c_hex}; border: 1px solid #ffffff;")
        if self.active_object:
            self.active_object["class"] = str(class_num)
        self.class_changed.emit(class_num)

    def _on_profile_entered(self) -> None:
        new_prof = self.txt_profile.text().strip()
        if new_prof and self.active_object:
            self.active_object["profile"] = new_prof
            self.profile_changed.emit(new_prof)

    def _on_material_selected(self, mat: str) -> None:
        if mat and self.active_object:
            self.active_object["material"] = mat
            self.material_changed.emit(mat)
