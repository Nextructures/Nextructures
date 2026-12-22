"""
tekla_mdi_workspace.py

Tekla Structures MDI Workspace and View Window Engine for OpenBIM / NexTructures.
Provides:
- Multiple Document Interface (QMdiArea) for concurrent 2D & 3D structural views.
- Independent TeklaViewWindow (QMdiSubWindow) with Minimize [_], Maximize/Fullscreen [\u25a1], and Close [[X]] controls.
- 100% clean canvas real estate (no wasted tab bars or static labels).
- Native Window operations: Tile Vertically, Tile Horizontally, Cascade, Cycle Next (Ctrl+Tab), Cycle Previous (Ctrl+Shift+Tab).
- Unified scene synchronization across all open viewports.
"""

from __future__ import annotations
import math
from typing import Optional, Dict, Any, List, Tuple
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QMdiArea, QMdiSubWindow, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QSize, QPointF, QEvent
from PySide6.QtGui import QIcon, QFont, QColor, QPalette

from gui.viewport_3d import Viewport3D


class TeklaViewTitleBar(QWidget):
    """
    Custom sleek title bar matching Tekla Structures view window styling.
    Displays:
    - View Name (e.g. 'View 1 - 3d', 'Plan at +0.000', 'Grid A (Elevation)')
    - Projection / Plane badge ('[3D ISO]' or '[Plane 2D (Ctrl+P)]')
    - Standard window buttons: Minimize [_], Maximize/Restore [\u25a1], and Close [[X]].
    """
    minimize_clicked = Signal()
    maximize_clicked = Signal()
    close_clicked = Signal()

    def __init__(self, title: str = "View 1 - 3d", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(26)
        self.setObjectName("TeklaViewTitleBar")

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(8, 0, 4, 0)
        self.layout.setSpacing(6)

        # Title Label
        self.lbl_title = QLabel(title)
        self.lbl_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.lbl_title.setStyleSheet("color: #38bdf8; background: transparent;")
        self.layout.addWidget(self.lbl_title)

        # Projection Badge
        self.lbl_badge = QLabel("[3D]")
        self.lbl_badge.setFont(QFont("Segoe UI", 8))
        self.lbl_badge.setStyleSheet(
            "color: #94a3b8; background-color: #1e293b; border: 1px solid #334155; "
            "border-radius: 3px; padding: 1px 6px;"
        )
        self.layout.addWidget(self.lbl_badge)

        self.layout.addStretch()

        # Window Control Buttons: Minimize, Maximize/Restore, Close
        btn_style = """
            QPushButton {
                background: transparent;
                color: #94a3b8;
                border: none;
                border-radius: 3px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 11px;
                font-weight: bold;
                width: 20px;
                height: 18px;
            }
            QPushButton:hover {
                background-color: #334155;
                color: #ffffff;
            }
            QPushButton#btn_close:hover {
                background-color: #ef4444;
                color: #ffffff;
            }
        """

        self.btn_min = QPushButton("\U0001f5d5")
        self.btn_min.setToolTip("Minimize View")
        self.btn_min.setStyleSheet(btn_style)
        self.btn_min.clicked.connect(self.minimize_clicked.emit)

        self.btn_max = QPushButton("\U0001f5d6")
        self.btn_max.setToolTip("Maximize / Fullscreen (Ctrl+F)")
        self.btn_max.setStyleSheet(btn_style)
        self.btn_max.clicked.connect(self.maximize_clicked.emit)

        self.btn_close = QPushButton("[X]")
        self.btn_close.setObjectName("btn_close")
        self.btn_close.setToolTip("Close View Window")
        self.btn_close.setStyleSheet(btn_style)
        self.btn_close.clicked.connect(self.close_clicked.emit)

        self.layout.addWidget(self.btn_min)
        self.layout.addWidget(self.btn_max)
        self.layout.addWidget(self.btn_close)

        self.setStyleSheet("""
            QWidget#TeklaViewTitleBar {
                background-color: #0f172a;
                border-bottom: 1px solid #334155;
            }
        """)

    def set_view_title(self, title: str) -> None:
        self.lbl_title.setText(title)

    def set_projection_badge(self, text: str, is_2d: bool = False) -> None:
        self.lbl_badge.setText(text)
        if is_2d:
            self.lbl_badge.setStyleSheet(
                "color: #facc15; background-color: #1e293b; border: 1px solid #eab308; "
                "border-radius: 3px; padding: 1px 6px; font-weight: bold;"
            )
        else:
            self.lbl_badge.setStyleSheet(
                "color: #38bdf8; background-color: #1e293b; border: 1px solid #0284c7; "
                "border-radius: 3px; padding: 1px 6px;"
            )

    def set_maximized_icon(self, is_maximized: bool) -> None:
        self.btn_max.setText("\U0001f5d7" if is_maximized else "\U0001f5d6")
        self.btn_max.setToolTip("Restore Down" if is_maximized else "Maximize View")

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximize_clicked.emit()
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            subwin = self.parent()
            while subwin and not isinstance(subwin, QMdiSubWindow):
                subwin = subwin.parent()
            if subwin:
                self._drag_start = event.globalPosition().toPoint()
                self._subwin_start_pos = subwin.pos()
            event.accept()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() == Qt.MouseButton.LeftButton and hasattr(self, '_drag_start'):
            subwin = self.parent()
            while subwin and not isinstance(subwin, QMdiSubWindow):
                subwin = subwin.parent()
            if subwin and not subwin.isMaximized():
                delta = event.globalPosition().toPoint() - self._drag_start
                subwin.move(self._subwin_start_pos + delta)
            event.accept()
        super().mouseMoveEvent(event)


class TeklaViewWindow(QMdiSubWindow):
    """
    Subwindow housing an interactive Viewport3D in the Tekla MDI Workspace.
    Provides native window management:
    - Minimize, Maximize / Fullscreen, Restore, Close.
    - Synchronized selection and object creation.
    """
    window_closed = Signal(object)  # Emits self

    def __init__(
        self,
        name: str = "View 1 - 3d",
        view_type: str = "3D",
        parent: Optional[QWidget] = None,
        shared_scene: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.SubWindow)
        self.view_name = name
        self.view_type = view_type  # "3D", "PLAN_XY", "ELEVATION_XZ", "ELEVATION_YZ"
        self.view_info: Dict[str, Any] = {"name": name, "type": view_type}

        # Container widget
        self.container = QWidget(self)
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(0)

        # Title bar
        self.custom_title_bar = TeklaViewTitleBar(title=name, parent=self.container)
        self.custom_title_bar.minimize_clicked.connect(self.showMinimized)
        self.custom_title_bar.maximize_clicked.connect(self._toggle_maximize)
        self.custom_title_bar.close_clicked.connect(self.close)
        self.container_layout.addWidget(self.custom_title_bar)

        # Viewport3D
        self.viewport = Viewport3D(self.container)
        self.viewport.show_preset_buttons = False  # Keep canvas 100% clean
        if shared_scene is not None:
            self.viewport.scene_objects = shared_scene

        self.container_layout.addWidget(self.viewport)
        self.setWidget(self.container)

        # Style QMdiSubWindow frame
        self.setStyleSheet("""
            QMdiSubWindow {
                border: 1px solid #334155;
                background-color: #0f172a;
            }
        """)

        # Listen to projection toggle in viewport
        self._update_badge()

    def changeEvent(self, event) -> None:
        if event.type() == QEvent.Type.WindowStateChange:
            if hasattr(self, 'custom_title_bar'):
                self.custom_title_bar.set_maximized_icon(self.isMaximized())
        super().changeEvent(event)

    def _toggle_maximize(self) -> None:
        if self.isMaximized():
            self.showNormal()
            self.custom_title_bar.set_maximized_icon(False)
        else:
            self.showMaximized()
            self.custom_title_bar.set_maximized_icon(True)

    def _update_badge(self) -> None:
        if getattr(self.viewport, "is_ortho", False) and self.viewport.camera_rot_x > 80.0:
            elev = getattr(self.viewport, "active_elevation", None)
            elev_str = f" @ Z={elev:.0f}" if elev is not None else ""
            self.custom_title_bar.set_projection_badge(f"Plane 2D (Top){elev_str}", is_2d=True)
        elif getattr(self.viewport, "is_ortho", False) and abs(self.viewport.camera_rot_x) < 5.0:
            self.custom_title_bar.set_projection_badge("Plane 2D (Elev)", is_2d=True)
        elif getattr(self.viewport, "is_ortho", False):
            self.custom_title_bar.set_projection_badge("3D Ortho (Ctrl+P)", is_2d=False)
        else:
            self.custom_title_bar.set_projection_badge("3D Perspective (Ctrl+P)", is_2d=False)

    def toggle_plane_2d_3d(self) -> None:
        """
        Tekla Structures exact Ctrl+P shortcut:
        Flips between 3D Iso view and 2D Plane view on the active work plane.
        """
        if self.viewport.camera_rot_x > 80.0:
            # Currently in 2D Top Plan: switch to 3D Iso
            self.viewport.camera_rot_x = 30.0
            self.viewport.camera_rot_y = 145.0
            self.viewport.is_ortho = True
            self.viewport.update()
        else:
            # In 3D Iso: switch to 2D Top Plan
            self.viewport.camera_rot_x = 90.0
            self.viewport.camera_rot_y = 0.0
            self.viewport.is_ortho = True
            self.viewport.update()
        self._update_badge()

    def set_view_definition(self, view_info: Dict[str, Any]) -> None:
        """Configures viewport camera, rotation, and elevation from view dictionary."""
        self.view_info = view_info
        name = view_info.get("name", "View")
        plane = view_info.get("plane", "XY")
        coord = float(view_info.get("coordinate", 0.0))

        self.view_name = name
        self.custom_title_bar.set_view_title(name)
        self.viewport.is_ortho = True

        if plane == "XY":
            self.viewport.set_view_preset("TOP")
            if hasattr(self.viewport, "set_active_elevation"):
                self.viewport.set_active_elevation(coord)
            self.custom_title_bar.set_projection_badge(f"Plane 2D (Top Z={coord:.0f}mm)", is_2d=True)
        elif plane == "XZ":
            self.viewport.set_view_preset("FRONT")
            self.custom_title_bar.set_projection_badge(f"Plane 2D (Elev Y={coord:.0f}mm)", is_2d=True)
        elif plane == "YZ":
            self.viewport.set_view_preset("END")
            self.custom_title_bar.set_projection_badge(f"Plane 2D (Elev X={coord:.0f}mm)", is_2d=True)
        else:
            self.viewport.set_view_preset("ISO")
            self.custom_title_bar.set_projection_badge("3D Iso", is_2d=False)

        self.viewport.update()

    def closeEvent(self, event) -> None:
        self.hide()
        super().closeEvent(event)
        self.window_closed.emit(self)


class TeklaWorkspaceEmptyState(QWidget):
    """
    Tekla Structures Empty Workspace Overlay.
    Appears when all view subwindows are closed, providing immediate 1-click
    actions to open default 3D/2D views, view list dialog, or auto grid views.
    """
    open_3d_requested = Signal()
    open_2d_requested = Signal()
    view_list_requested = Signal()
    fit_model_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setObjectName("TeklaWorkspaceEmptyState")

        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.setContentsMargins(16, 16, 16, 16)

        # Center card container
        self.card = QFrame(self)
        self.card.setObjectName("EmptyStateCard")
        self.card.setFixedWidth(460)
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(28, 24, 28, 24)
        card_layout.setSpacing(14)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Icon and Title
        title_box = QHBoxLayout()
        title_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_box.setSpacing(10)

        lbl_icon = QLabel("[WEB]", self.card)
        lbl_icon.setStyleSheet("font-size: 26px; background: transparent;")
        lbl_title = QLabel("No Model Views Open", self.card)
        lbl_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #f8fafc; background: transparent;")
        title_box.addWidget(lbl_icon)
        title_box.addWidget(lbl_title)
        card_layout.addLayout(title_box)

        # Descriptive subtitle
        lbl_desc = QLabel(
            "All model view windows have been closed.\n"
            "Open or restore a 3D perspective or 2D plan view to inspect and model the structure.",
            self.card
        )
        lbl_desc.setWordWrap(True)
        lbl_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_desc.setStyleSheet("color: #94a3b8; font-size: 12px; line-height: 1.4; background: transparent;")
        card_layout.addWidget(lbl_desc)

        # Separator line
        sep = QFrame(self.card)
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #334155; margin: 4px 0;")
        card_layout.addWidget(sep)

        # Action Buttons
        btn_box = QVBoxLayout()
        btn_box.setSpacing(8)

        self.btn_open_3d = QPushButton("[WEB]  Open Default 3D View (Ctrl+0)", self.card)
        self.btn_open_3d.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                font-size: 13px;
                font-weight: bold;
                border: 1px solid #38bdf8;
                border-radius: 6px;
                padding: 9px 16px;
            }
            QPushButton:hover {
                background-color: #0369a1;
                border-color: #7dd3fc;
            }
            QPushButton:pressed {
                background-color: #075985;
            }
        """)
        self.btn_open_3d.clicked.connect(self.open_3d_requested.emit)
        btn_box.addWidget(self.btn_open_3d)

        btn_row2 = QHBoxLayout()
        btn_row2.setSpacing(8)

        self.btn_open_2d = QPushButton("[MEASURE]  Plan at +0.000", self.card)
        self.btn_open_2d.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                font-size: 12px;
                font-weight: 600;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 7px 12px;
            }
            QPushButton:hover {
                background-color: #334155;
                color: #ffffff;
                border-color: #94a3b8;
            }
        """)
        self.btn_open_2d.clicked.connect(self.open_2d_requested.emit)
        btn_row2.addWidget(self.btn_open_2d)

        self.btn_views = QPushButton("\U0001f4d1  Auto Grid Views (Ctrl+Shift+L)", self.card)
        self.btn_views.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                font-size: 12px;
                font-weight: 600;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 7px 12px;
            }
            QPushButton:hover {
                background-color: #334155;
                color: #ffffff;
                border-color: #94a3b8;
            }
        """)
        self.btn_views.clicked.connect(self.view_list_requested.emit)
        btn_row2.addWidget(self.btn_views)

        btn_box.addLayout(btn_row2)
        card_layout.addLayout(btn_box)

        main_layout.addWidget(self.card)

        self.setStyleSheet("""
            QWidget#TeklaWorkspaceEmptyState {
                background-color: transparent;
            }
            QFrame#EmptyStateCard {
                background-color: rgba(15, 23, 42, 0.94);
                border: 1px solid #334155;
                border-radius: 10px;
            }
        """)


class TeklaMdiWorkspace(QMdiArea):
    """
    Tekla Structures Multi-Document Interface (MDI) Workspace.
    Hosts view windows, coordinates tiling, cycling, and view synchronization.
    """
    view_activated = Signal(object)      # Emits active TeklaViewWindow
    active_viewport_changed = Signal(object)  # Emits active Viewport3D
    view_count_changed = Signal(int)     # Emits number of open view windows

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("TeklaMdiWorkspace")
        self.setViewMode(QMdiArea.ViewMode.SubWindowView)
        self.setDocumentMode(False)
        self.setTabsClosable(True)
        self.setTabsMovable(True)

        # Styling matching Tekla Structures deep slate workspace
        self.setStyleSheet("""
            QMdiArea#TeklaMdiWorkspace {
                background-color: #0b1120;
                border: none;
            }
        """)

        # Shared scene model database across all open views
        self.shared_scene_objects: List[Dict[str, Any]] = []
        self._view_counter: int = 1

        # Empty State Overlay
        self.empty_state_widget = TeklaWorkspaceEmptyState(self)
        self.empty_state_widget.open_3d_requested.connect(self.reopen_default_3d_view)
        self.empty_state_widget.hide()

        self.subWindowActivated.connect(self._on_subwindow_activated)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_empty_state_geometry()

    def _update_empty_state_geometry(self) -> None:
        if hasattr(self, 'empty_state_widget') and self.empty_state_widget:
            self.empty_state_widget.setGeometry(0, 0, self.width(), self.height())

    def _update_empty_state_visibility(self, excluding: Optional[TeklaViewWindow] = None) -> None:
        open_wins = [w for w in self.get_open_view_windows() if w is not excluding]
        if len(open_wins) == 0:
            self._update_empty_state_geometry()
            self.empty_state_widget.show()
            self.empty_state_widget.raise_()
        else:
            self.empty_state_widget.hide()

    def reopen_default_3d_view(self) -> TeklaViewWindow:
        """Restores or creates the default 3D Iso view window."""
        for win in self.get_open_view_windows():
            if "3d" in win.view_name.lower():
                self.setActiveSubWindow(win)
                win.showMaximized()
                return win
        win = self.create_view(
            name="View 1 - 3d",
            view_type="3D",
            preset="ISO",
            maximized=True,
            shared_scene=self.shared_scene_objects
        )
        if win.viewport and self.shared_scene_objects:
            win.viewport.fit_work_area_to_entire_model()
        return win

    def ensure_default_view(self) -> TeklaViewWindow:
        """Ensures at least one view window is open and active."""
        windows = self.get_open_view_windows()
        if windows:
            self.setActiveSubWindow(windows[0])
            return windows[0]
        return self.reopen_default_3d_view()

    def create_view(
        self,
        name: Optional[str] = None,
        view_type: str = "3D",
        preset: str = "ISO",
        view_info: Optional[Dict[str, Any]] = None,
        maximized: bool = True,
        shared_scene: Optional[List[Dict[str, Any]]] = None
    ) -> TeklaViewWindow:
        """
        Creates and displays a new Tekla view subwindow in the workspace.
        """
        if not name:
            name = f"View {self._view_counter} - 3d"
            self._view_counter += 1

        # Check if view already exists and is open
        for win in self.get_open_view_windows():
            if win.view_name == name:
                self.setActiveSubWindow(win)
                if maximized and not win.isMaximized():
                    win.showMaximized()
                return win

        scene_ref = shared_scene if shared_scene is not None else self.shared_scene_objects
        view_win = TeklaViewWindow(
            name=name,
            view_type=view_type,
            parent=self,
            shared_scene=scene_ref
        )
        view_win.window_closed.connect(self._on_view_closed)

        # Configure view preset
        if view_info:
            view_win.set_view_definition(view_info)
        elif preset:
            view_win.viewport.set_view_preset(preset)

        # Wire cross-viewport sync
        self._wire_viewport_sync(view_win.viewport)

        self.addSubWindow(view_win)
        view_win.resize(900, 600)

        if maximized:
            view_win.showMaximized()
        else:
            view_win.show()

        self.view_count_changed.emit(len(self.get_open_view_windows()))
        self.view_activated.emit(view_win)
        self.active_viewport_changed.emit(view_win.viewport)
        self._update_empty_state_visibility()
        return view_win

    def get_open_view_windows(self) -> List[TeklaViewWindow]:
        """Returns all currently open TeklaViewWindow instances."""
        return [w for w in self.subWindowList() if isinstance(w, TeklaViewWindow) and not w.isHidden()]

    def get_active_view_window(self) -> Optional[TeklaViewWindow]:
        """Returns the currently focused TeklaViewWindow."""
        active = self.activeSubWindow()
        if isinstance(active, TeklaViewWindow):
            return active
        windows = self.get_open_view_windows()
        return windows[0] if windows else None

    def get_active_viewport(self) -> Optional[Viewport3D]:
        """Returns the active Viewport3D instance."""
        win = self.get_active_view_window()
        return win.viewport if win else None

    def tile_vertically(self) -> None:
        """Tiles all open view windows side-by-side vertically."""
        windows = self.get_open_view_windows()
        if not windows:
            return
        for w in windows:
            if w.isMaximized():
                w.showNormal()
        count = len(windows)
        w_width = self.width() // count
        w_height = self.height()
        for i, w in enumerate(windows):
            w.setGeometry(i * w_width, 0, w_width, w_height)

    def tile_horizontally(self) -> None:
        """Tiles all open view windows stacked horizontally."""
        windows = self.get_open_view_windows()
        if not windows:
            return
        for w in windows:
            if w.isMaximized():
                w.showNormal()
        count = len(windows)
        w_width = self.width()
        w_height = self.height() // count
        for i, w in enumerate(windows):
            w.setGeometry(0, i * w_height, w_width, w_height)

    def cycle_next_view(self) -> None:
        """Tekla Ctrl+Tab shortcut: cycles to the next view window."""
        self.activateNextSubWindow()

    def cycle_prev_view(self) -> None:
        """Tekla Ctrl+Shift+Tab shortcut: cycles to the previous view window."""
        self.activatePreviousSubWindow()

    def toggle_active_plane_2d_3d(self) -> None:
        """Tekla Ctrl+P shortcut: toggles 2D Plan / 3D Iso in the active view."""
        win = self.get_active_view_window()
        if win:
            win.toggle_plane_2d_3d()

    def _on_subwindow_activated(self, subwin: Optional[QMdiSubWindow]) -> None:
        if isinstance(subwin, TeklaViewWindow):
            self.view_activated.emit(subwin)
            self.active_viewport_changed.emit(subwin.viewport)

    def _on_view_closed(self, view_win: TeklaViewWindow) -> None:
        remaining = [w for w in self.get_open_view_windows() if w is not view_win]
        self.view_count_changed.emit(len(remaining))
        if remaining:
            self.setActiveSubWindow(remaining[-1])
            self.view_activated.emit(remaining[-1])
            self.active_viewport_changed.emit(remaining[-1].viewport)
        self._update_empty_state_visibility(excluding=view_win)

    def _wire_viewport_sync(self, vp: Viewport3D) -> None:
        """Syncs selection across all open viewports."""
        def on_selected(obj):
            for win in self.get_open_view_windows():
                if win.viewport is not vp:
                    win.viewport.selected_object_id = obj.get("id") if (obj and isinstance(obj, dict)) else None
                    win.viewport.update()

        vp.object_selected.connect(on_selected)
