"""
drawing_ribbon.py

Tekla Structures 2022 Drawing Mode Ribbon Bar.
Implements the 5 canonical drawing ribbon tabs:
1. Views: Plan, Elevation, Section, Detail, 3D Isometric View, Arrange Views, View Properties (Ctrl+V).
2. Dimensions: Horizontal (F), Vertical (G), Parallel, Free, Angle, Radius, Elevation Level, Dimension Types.
3. Marks: Part Mark (M), Bolt Mark (Shift+B), Weld Mark (Shift+W), Detail Mark, Section Mark, Revision Mark, Text Note.
4. Drawing Objects: Line, Rectangle, Circle, Arc, Revision Cloud, Section Hatch, Symbol, 2D DWG Reference.
5. Manage: Drawing Properties, Revision Manager, Paper Size (A0-A5), Print PDF, Export DWG/DXF, Close Drawing.

Strict Zero-Emoji Policy Enforced.
"""

from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QTabWidget, QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
    QLabel, QComboBox, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QKeySequence, QShortcut, QFont


class RibbonSeparator(QFrame):
    """Vertical divider separating logical button groups in the ribbon."""
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFrameShape(QFrame.VLine)
        self.setFrameShadow(QFrame.Sunken)
        self.setStyleSheet("color: rgba(255, 255, 255, 0.15); margin: 4px 6px;")


class RibbonGroup(QWidget):
    """A logically grouped section of actions with a subtle bottom caption."""
    def __init__(self, title: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(2)

        self.btn_container = QWidget(self)
        self.btn_layout = QHBoxLayout(self.btn_container)
        self.btn_layout.setContentsMargins(0, 0, 0, 0)
        self.btn_layout.setSpacing(4)
        layout.addWidget(self.btn_container, 1)

        caption = QLabel(title.upper(), self)
        caption.setAlignment(Qt.AlignCenter)
        caption.setStyleSheet("font-size: 9px; color: #64748b; font-weight: 600; letter-spacing: 0.5px;")
        layout.addWidget(caption, 0)

    def add_widget(self, widget: QWidget) -> None:
        self.btn_layout.addWidget(widget)


class DrawingRibbonBar(QTabWidget):
    """
    Tekla Structures 2022 Drawing Mode Ribbon Bar.
    Provides complete action dispatching, tool shortcuts, and configuration dropdowns.
    """
    # Views Signals
    create_plan_view_requested = Signal()
    create_elevation_view_requested = Signal()
    create_section_view_requested = Signal()
    create_detail_view_requested = Signal()
    create_3d_view_requested = Signal()
    arrange_views_requested = Signal()
    open_view_properties_requested = Signal()

    # Dimensions Signals
    dim_horizontal_requested = Signal()
    dim_vertical_requested = Signal()
    dim_parallel_requested = Signal()
    dim_free_requested = Signal()
    dim_angle_requested = Signal()
    dim_radius_requested = Signal()
    dim_elevation_requested = Signal()
    dim_type_changed = Signal(str)

    # Marks Signals
    mark_part_requested = Signal()
    mark_bolt_requested = Signal()
    mark_weld_requested = Signal()
    mark_detail_requested = Signal()
    mark_section_requested = Signal()
    mark_revision_requested = Signal()
    mark_text_requested = Signal()

    # Drawing Objects Signals
    obj_line_requested = Signal()
    obj_rect_requested = Signal()
    obj_circle_requested = Signal()
    obj_arc_requested = Signal()
    obj_cloud_requested = Signal()
    obj_hatch_requested = Signal()
    obj_symbol_requested = Signal()
    obj_dwg_ref_requested = Signal()

    # Manage Signals
    manage_drawing_props_requested = Signal()
    manage_revisions_requested = Signal()
    paper_size_changed = Signal(str)
    print_pdf_requested = Signal()
    export_dwg_requested = Signal()
    close_drawing_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFixedHeight(105)
        self._apply_styling()
        self._build_tabs()
        self._setup_shortcuts()

    def _apply_styling(self) -> None:
        self.setStyleSheet("""
            QTabWidget::pane {
                border-top: 1px solid #334155;
                background-color: #0f172a;
            }
            QTabBar::tab {
                background-color: #090d16;
                color: #94a3b8;
                padding: 6px 16px;
                font-weight: 600;
                font-size: 11px;
                border: 1px solid transparent;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-right: 2px;
            }
            QTabBar::tab:hover {
                background-color: #1e293b;
                color: #f1f5f9;
            }
            QTabBar::tab:selected {
                background-color: #0f172a;
                color: #38bdf8;
                border: 1px solid #334155;
                border-bottom: 1px solid #0f172a;
            }
            QPushButton {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 5px 10px;
                font-size: 11px;
                font-weight: 500;
                min-height: 24px;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #38bdf8;
                color: #ffffff;
            }
            QPushButton:pressed {
                background-color: #0ea5e9;
                border-color: #0284c7;
                color: #ffffff;
            }
            QComboBox {
                background-color: #1e293b;
                color: #f1f5f9;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 3px 8px;
                font-size: 11px;
                min-height: 22px;
            }
            QComboBox:hover {
                border-color: #38bdf8;
            }
            QComboBox::drop-down {
                border: none;
                width: 18px;
            }
            QComboBox QAbstractItemView {
                background-color: #1e293b;
                color: #f1f5f9;
                selection-background-color: #0284c7;
                border: 1px solid #334155;
            }
        """)

    def _build_tabs(self) -> None:
        self._build_views_tab()
        self._build_dimensions_tab()
        self._build_marks_tab()
        self._build_drawing_objects_tab()
        self._build_manage_tab()

        # Attribute aliases for parity
        self.btn_export_pdf = getattr(self, "btn_print_pdf", None)
        self.btn_part_mark = getattr(self, "btn_mark_part", None)

    def _create_ribbon_button(self, text: str, tooltip: str, shortcut: Optional[str] = None) -> QPushButton:
        btn = QPushButton(text)
        if shortcut:
            btn.setToolTip(f"{tooltip} ({shortcut})")
        else:
            btn.setToolTip(tooltip)
        btn.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        return btn

    def _build_views_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)

        # View Creation Group
        grp_create = RibbonGroup("View Creation", tab)
        self.btn_plan_view = self._create_ribbon_button("Plan View", "Create 2D Horizontal Plan View")
        self.btn_plan_view.clicked.connect(self.create_plan_view_requested.emit)
        grp_create.add_widget(self.btn_plan_view)

        self.btn_elevation_view = self._create_ribbon_button("Elevation View", "Create 2D Orthogonal Elevation View")
        self.btn_elevation_view.clicked.connect(self.create_elevation_view_requested.emit)
        grp_create.add_widget(self.btn_elevation_view)

        self.btn_section_view = self._create_ribbon_button("Section View", "Create Section Cut View from Orthogonal View")
        self.btn_section_view.clicked.connect(self.create_section_view_requested.emit)
        grp_create.add_widget(self.btn_section_view)

        self.btn_detail_view = self._create_ribbon_button("Detail View", "Create Magnified Detail Callout View")
        self.btn_detail_view.clicked.connect(self.create_detail_view_requested.emit)
        grp_create.add_widget(self.btn_detail_view)

        self.btn_3d_view = self._create_ribbon_button("3D View", "Create 3D Isometric Viewport on Sheet")
        self.btn_3d_view.clicked.connect(self.create_3d_view_requested.emit)
        grp_create.add_widget(self.btn_3d_view)

        layout.addWidget(grp_create)
        layout.addWidget(RibbonSeparator(tab))

        # View Layout & Properties Group
        grp_prop = RibbonGroup("Arrangement & Settings", tab)
        self.btn_arrange = self._create_ribbon_button("Arrange Views", "Automatically distribute views without overlapping")
        self.btn_arrange.clicked.connect(self.arrange_views_requested.emit)
        grp_prop.add_widget(self.btn_arrange)

        self.btn_view_props = self._create_ribbon_button("View Properties", "Open Drawing View Properties Dialog", "Ctrl+V")
        self.btn_view_props.clicked.connect(self.open_view_properties_requested.emit)
        grp_prop.add_widget(self.btn_view_props)

        self.btn_zoom_fit = self._create_ribbon_button("Zoom to Fit", "Fit drawing sheet to viewport", "Home")
        grp_prop.add_widget(self.btn_zoom_fit)

        layout.addWidget(grp_prop)
        layout.addStretch()
        self.addTab(tab, "Views")

    def _build_dimensions_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)

        # Linear Dimensions
        grp_linear = RibbonGroup("Linear Dimensions", tab)
        self.btn_dim_horiz = self._create_ribbon_button("Horizontal", "Create Horizontal Dimension Chain", "F")
        self.btn_dim_horiz.clicked.connect(self.dim_horizontal_requested.emit)
        grp_linear.add_widget(self.btn_dim_horiz)

        self.btn_dim_vert = self._create_ribbon_button("Vertical", "Create Vertical Dimension Chain", "G")
        self.btn_dim_vert.clicked.connect(self.dim_vertical_requested.emit)
        grp_linear.add_widget(self.btn_dim_vert)

        self.btn_dim_parallel = self._create_ribbon_button("Parallel", "Create Parallel Dimension along reference line")
        self.btn_dim_parallel.clicked.connect(self.dim_parallel_requested.emit)
        grp_linear.add_widget(self.btn_dim_parallel)

        self.btn_dim_free = self._create_ribbon_button("Free", "Create Free 2-Point Dimension")
        self.btn_dim_free.clicked.connect(self.dim_free_requested.emit)
        grp_linear.add_widget(self.btn_dim_free)

        layout.addWidget(grp_linear)
        layout.addWidget(RibbonSeparator(tab))

        # Angular & Level
        grp_ang = RibbonGroup("Angular & Elevation", tab)
        self.btn_dim_angle = self._create_ribbon_button("Angle", "Create Angle Dimension between 2 lines")
        self.btn_dim_angle.clicked.connect(self.dim_angle_requested.emit)
        grp_ang.add_widget(self.btn_dim_angle)

        self.btn_dim_radius = self._create_ribbon_button("Radius", "Create Radius / Diameter Dimension")
        self.btn_dim_radius.clicked.connect(self.dim_radius_requested.emit)
        grp_ang.add_widget(self.btn_dim_radius)

        self.btn_dim_elev = self._create_ribbon_button("Elevation Level", "Place Level Marker (+/- datum)")
        self.btn_dim_elev.clicked.connect(self.dim_elevation_requested.emit)
        grp_ang.add_widget(self.btn_dim_elev)

        layout.addWidget(grp_ang)
        layout.addWidget(RibbonSeparator(tab))

        # Dimension Format Group
        grp_type = RibbonGroup("Dimension Type", tab)
        self.combo_dim_type = QComboBox()
        self.combo_dim_type.addItems([
            "Relative", "Absolute", "RelativeAndAbsolute",
            "USAbsolute", "Elevation", "USAbsolute2",
            "AbsoluteWithShortRelatives", "AbsoluteWithAllRelativesAbove"
        ])
        self.combo_dim_type.currentTextChanged.connect(self.dim_type_changed.emit)
        grp_type.add_widget(self.combo_dim_type)

        layout.addWidget(grp_type)
        layout.addStretch()
        self.addTab(tab, "Dimensions")

    def _build_marks_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)

        # Structural Marks
        grp_struct = RibbonGroup("Structural Marks", tab)
        self.btn_mark_part = self._create_ribbon_button("Part Mark", "Place Associative Part Mark", "M")
        self.btn_mark_part.clicked.connect(self.mark_part_requested.emit)
        grp_struct.add_widget(self.btn_mark_part)

        self.btn_mark_bolt = self._create_ribbon_button("Bolt Mark", "Place Associative Bolt Mark", "Shift+B")
        self.btn_mark_bolt.clicked.connect(self.mark_bolt_requested.emit)
        grp_struct.add_widget(self.btn_mark_bolt)

        self.btn_mark_weld = self._create_ribbon_button("Weld Mark", "Place AWS/ISO Weld Symbol Callout", "Shift+W")
        self.btn_mark_weld.clicked.connect(self.mark_weld_requested.emit)
        grp_struct.add_widget(self.btn_mark_weld)

        layout.addWidget(grp_struct)
        layout.addWidget(RibbonSeparator(tab))

        # Callouts & Annotations
        grp_call = RibbonGroup("Callouts & Annotation", tab)
        self.btn_mark_detail = self._create_ribbon_button("Detail Mark", "Place Detail Boundary and Callout")
        self.btn_mark_detail.clicked.connect(self.mark_detail_requested.emit)
        grp_call.add_widget(self.btn_mark_detail)

        self.btn_mark_section = self._create_ribbon_button("Section Mark", "Place Section Cutting Line and Mark")
        self.btn_mark_section.clicked.connect(self.mark_section_requested.emit)
        grp_call.add_widget(self.btn_mark_section)

        self.btn_mark_rev = self._create_ribbon_button("Revision Mark", "Place Revision Triangle with Rev Number")
        self.btn_mark_rev.clicked.connect(self.mark_revision_requested.emit)
        grp_call.add_widget(self.btn_mark_rev)

        self.btn_mark_text = self._create_ribbon_button("Text Note", "Place Standalone Text Note")
        self.btn_mark_text.clicked.connect(self.mark_text_requested.emit)
        grp_call.add_widget(self.btn_mark_text)

        layout.addWidget(grp_call)
        layout.addStretch()
        self.addTab(tab, "Marks")

    def _build_drawing_objects_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)

        # 2D Geometry Group
        grp_geom = RibbonGroup("2D Geometry", tab)
        self.btn_obj_line = self._create_ribbon_button("Line", "Draw 2D Line")
        self.btn_obj_line.clicked.connect(self.obj_line_requested.emit)
        grp_geom.add_widget(self.btn_obj_line)

        self.btn_obj_rect = self._create_ribbon_button("Rectangle", "Draw 2D Rectangle")
        self.btn_obj_rect.clicked.connect(self.obj_rect_requested.emit)
        grp_geom.add_widget(self.btn_obj_rect)

        self.btn_obj_circle = self._create_ribbon_button("Circle", "Draw 2D Circle")
        self.btn_obj_circle.clicked.connect(self.obj_circle_requested.emit)
        grp_geom.add_widget(self.btn_obj_circle)

        self.btn_obj_arc = self._create_ribbon_button("Arc", "Draw 2D Arc")
        self.btn_obj_arc.clicked.connect(self.obj_arc_requested.emit)
        grp_geom.add_widget(self.btn_obj_arc)

        layout.addWidget(grp_geom)
        layout.addWidget(RibbonSeparator(tab))

        # Drafting Elements
        grp_draft = RibbonGroup("Drafting Symbols & Reference", tab)
        self.btn_obj_cloud = self._create_ribbon_button("Revision Cloud", "Draw Revision Cloud Polycurve")
        self.btn_obj_cloud.clicked.connect(self.obj_cloud_requested.emit)
        grp_draft.add_widget(self.btn_obj_cloud)

        self.btn_obj_hatch = self._create_ribbon_button("Section Hatch", "Fill Closed Region with Crosshatch")
        self.btn_obj_hatch.clicked.connect(self.obj_hatch_requested.emit)
        grp_draft.add_widget(self.btn_obj_hatch)

        self.btn_obj_symbol = self._create_ribbon_button("Symbol", "Insert Structural Detailing Symbol")
        self.btn_obj_symbol.clicked.connect(self.obj_symbol_requested.emit)
        grp_draft.add_widget(self.btn_obj_symbol)

        self.btn_obj_dwg = self._create_ribbon_button("DWG Reference", "Attach 2D AutoCAD DWG/DXF Overlay")
        self.btn_obj_dwg.clicked.connect(self.obj_dwg_ref_requested.emit)
        grp_draft.add_widget(self.btn_obj_dwg)

        layout.addWidget(grp_draft)
        layout.addStretch()
        self.addTab(tab, "Drawing Objects")

    def _build_manage_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)

        # Drawing Config
        grp_cfg = RibbonGroup("Properties & Revisions", tab)
        self.btn_mng_props = self._create_ribbon_button("Drawing Properties", "Open Master Drawing Properties Dialog")
        self.btn_mng_props.clicked.connect(self.manage_drawing_props_requested.emit)
        grp_cfg.add_widget(self.btn_mng_props)

        self.btn_mng_rev = self._create_ribbon_button("Revision Manager", "Manage Drawing Revision History")
        self.btn_mng_rev.clicked.connect(self.manage_revisions_requested.emit)
        grp_cfg.add_widget(self.btn_mng_rev)

        layout.addWidget(grp_cfg)
        layout.addWidget(RibbonSeparator(tab))

        # Sheet & Output
        grp_out = RibbonGroup("Sheet & Publishing", tab)
        self.combo_paper_size = QComboBox()
        self.combo_paper_size.addItems(["Auto", "A0", "A1", "A2", "A3", "A4", "A5"])
        self.combo_paper_size.setCurrentText("A1")
        self.combo_paper_size.currentTextChanged.connect(self.paper_size_changed.emit)
        grp_out.add_widget(self.combo_paper_size)

        self.btn_print_pdf = self._create_ribbon_button("Print PDF", "Print High-Resolution Vector PDF (A0-A5)")
        self.btn_print_pdf.clicked.connect(self.print_pdf_requested.emit)
        grp_out.add_widget(self.btn_print_pdf)

        self.btn_export_dwg = self._create_ribbon_button("Export DWG/DXF", "Export Drawing Views to DWG/DXF")
        self.btn_export_dwg.clicked.connect(self.export_dwg_requested.emit)
        grp_out.add_widget(self.btn_export_dwg)

        layout.addWidget(grp_out)
        layout.addWidget(RibbonSeparator(tab))

        # Close
        grp_close = RibbonGroup("Session", tab)
        self.btn_close = self._create_ribbon_button("Close Drawing", "Save changes and return to 3D Model Workspace")
        self.btn_close.clicked.connect(self.close_drawing_requested.emit)
        grp_close.add_widget(self.btn_close)

        layout.addWidget(grp_close)
        layout.addStretch()
        self.addTab(tab, "Manage")

    def _setup_shortcuts(self) -> None:
        """Configures standard Tekla Structures 2022 keyboard shortcuts."""
        self.shortcut_view_props = QShortcut(QKeySequence("Ctrl+V"), self)
        self.shortcut_view_props.activated.connect(self.open_view_properties_requested.emit)

        self.shortcut_dim_h = QShortcut(QKeySequence("F"), self)
        self.shortcut_dim_h.activated.connect(self.dim_horizontal_requested.emit)

        self.shortcut_dim_v = QShortcut(QKeySequence("G"), self)
        self.shortcut_dim_v.activated.connect(self.dim_vertical_requested.emit)

        self.shortcut_mark_part = QShortcut(QKeySequence("M"), self)
        self.shortcut_mark_part.activated.connect(self.mark_part_requested.emit)

        self.shortcut_mark_bolt = QShortcut(QKeySequence("Shift+B"), self)
        self.shortcut_mark_bolt.activated.connect(self.mark_bolt_requested.emit)

        self.shortcut_mark_weld = QShortcut(QKeySequence("Shift+W"), self)
        self.shortcut_mark_weld.activated.connect(self.mark_weld_requested.emit)

    def set_paper_size(self, size: str) -> None:
        idx = self.combo_paper_size.findText(size)
        if idx >= 0:
            self.combo_paper_size.setCurrentIndex(idx)

    def get_current_paper_size(self) -> str:
        return self.combo_paper_size.currentText()

    def set_dimension_type(self, dtype: str) -> None:
        idx = self.combo_dim_type.findText(dtype)
        if idx >= 0:
            self.combo_dim_type.setCurrentIndex(idx)

    def get_current_dimension_type(self) -> str:
        return self.combo_dim_type.currentText()
