"""
gui/dialogs/view_list_dialog.py

Tekla Structures View List Dialog (Ctrl+I Parity).
Lists all open and saved model views, allowing the engineer to:
- Switch active view / bring to front
- Tile views horizontally or vertically
- Cascade view windows
- Close unwanted views
- Open Views Wizard along grid lines
"""

from typing import Optional, List
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QPushButton, QHeaderView, QLabel, QMessageBox
)
from PySide6.QtCore import Qt


class ViewListDialog(QDialog):
    """
    Tekla Structures 'View List' (Ctrl+I) Dialog.
    Manages all open MDI viewports and perspective / 2D elevation windows.
    """

    def __init__(self, workspace, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.workspace = workspace
        self.setWindowTitle("Views (Ctrl+I)")
        self.resize(520, 360)
        self.setMinimumSize(460, 300)

        self._create_ui()
        self._apply_stylesheet()
        self._populate_views()

    def _create_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        lbl_header = QLabel("Model Views in Workspace:")
        lbl_header.setStyleSheet("color: #38bdf8; font-weight: bold; font-size: 12px;")
        layout.addWidget(lbl_header)

        # Table of views
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["View Name", "Type / Projection", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.doubleClicked.connect(self._activate_selected_view)
        layout.addWidget(self.table)

        # Buttons row 1: View actions
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.btn_activate = QPushButton("Open / Activate")
        self.btn_activate.clicked.connect(self._activate_selected_view)
        btn_layout.addWidget(self.btn_activate)

        self.btn_close_view = QPushButton("Close View")
        self.btn_close_view.clicked.connect(self._close_selected_view)
        btn_layout.addWidget(self.btn_close_view)

        self.btn_grid_views = QPushButton("Views Along Grids...")
        self.btn_grid_views.clicked.connect(self._open_grid_views)
        btn_layout.addWidget(self.btn_grid_views)

        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # Buttons row 2: Arrangement
        arr_layout = QHBoxLayout()
        arr_layout.setSpacing(8)

        self.btn_tile_h = QPushButton("Tile Horizontally")
        self.btn_tile_h.clicked.connect(self._tile_h)
        arr_layout.addWidget(self.btn_tile_h)

        self.btn_tile_v = QPushButton("Tile Vertically")
        self.btn_tile_v.clicked.connect(self._tile_v)
        arr_layout.addWidget(self.btn_tile_v)

        self.btn_cascade = QPushButton("Cascade")
        self.btn_cascade.clicked.connect(self._cascade)
        arr_layout.addWidget(self.btn_cascade)

        arr_layout.addStretch()

        self.btn_close_dlg = QPushButton("Close")
        self.btn_close_dlg.clicked.connect(self.accept)
        arr_layout.addWidget(self.btn_close_dlg)

        layout.addLayout(arr_layout)

    def _apply_stylesheet(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e2e;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QTableWidget {
                background-color: #242438;
                color: #f8fafc;
                border: 1px solid #3e3e52;
                border-radius: 6px;
                gridline-color: #3e3e52;
            }
            QTableWidget::item {
                padding: 6px;
            }
            QTableWidget::item:selected {
                background-color: #0284c7;
                color: #ffffff;
            }
            QHeaderView::section {
                background-color: #1e1e2e;
                color: #94a3b8;
                padding: 6px;
                font-weight: bold;
                border: 1px solid #3e3e52;
            }
            QPushButton {
                background-color: #2a2a3e;
                color: #e2e8f0;
                border: 1px solid #3e3e52;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: 600;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #0284c7;
                color: #ffffff;
            }
        """)

    def _populate_views(self) -> None:
        self.table.setRowCount(0)
        if not self.workspace:
            return

        windows = self.workspace.get_open_view_windows()
        active_win = self.workspace.get_active_view_window()

        self.table.setRowCount(len(windows))
        for row, win in enumerate(windows):
            name = getattr(win, "view_name", f"View {row+1}")
            vp = getattr(win, "viewport", None)
            is_2d = vp.is_plan_view() if vp and hasattr(vp, "is_plan_view") else False
            proj_str = "Plane 2D" if is_2d else "3D Perspective/Iso"
            is_active = (win == active_win)
            status_str = "ACTIVE" if is_active else "Open"

            item_name = QTableWidgetItem(name)
            item_proj = QTableWidgetItem(proj_str)
            item_status = QTableWidgetItem(status_str)

            if is_active:
                item_status.setForeground(Qt.GlobalColor.green)

            self.table.setItem(row, 0, item_name)
            self.table.setItem(row, 1, item_proj)
            self.table.setItem(row, 2, item_status)

        if windows:
            self.table.selectRow(0)

    def _get_selected_window(self):
        row = self.table.currentRow()
        if row < 0 or not self.workspace:
            return None
        windows = self.workspace.get_open_view_windows()
        if 0 <= row < len(windows):
            return windows[row]
        return None

    def _activate_selected_view(self) -> None:
        win = self._get_selected_window()
        if win and hasattr(self.workspace, "mdi_area"):
            self.workspace.mdi_area.setActiveSubWindow(win)
            win.raise_()
            self._populate_views()

    def _close_selected_view(self) -> None:
        win = self._get_selected_window()
        if win:
            win.close()
            self._populate_views()

    def _tile_h(self) -> None:
        if self.workspace and hasattr(self.workspace, "tile_horizontally"):
            self.workspace.tile_horizontally()

    def _tile_v(self) -> None:
        if self.workspace and hasattr(self.workspace, "tile_vertically"):
            self.workspace.tile_vertically()

    def _cascade(self) -> None:
        if self.workspace and hasattr(self.workspace, "mdi_area"):
            self.workspace.mdi_area.cascadeSubWindows()

    def _open_grid_views(self) -> None:
        try:
            from gui.dialogs.grid_views_dialog import GridViewsDialog
            dlg = GridViewsDialog(parent=self)
            dlg.exec()
        except Exception:
            pass
