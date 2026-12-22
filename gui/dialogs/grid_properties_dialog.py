"""
gui/dialogs/grid_properties_dialog.py

Tekla Structures 2022 Grid Properties Dialog.
Supports Rectilinear Grids and Radial / Polar Grids with Tekla multiplier syntax,
magnetic grid plane toggles, and live viewport synchronization.
"""

from __future__ import annotations
import sys
from typing import Optional, Dict, Any

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QGroupBox, QFormLayout, QLineEdit, QSpinBox, QDoubleSpinBox,
    QCheckBox, QPushButton, QLabel, QDialogButtonBox, QMessageBox
)
from PySide6.QtCore import Qt, Signal

from core.grid_system import (
    GridSystem,
    parse_tekla_coordinate_string,
    format_tekla_coordinate_string
)
from core.radial_grid import RadialGrid


class GridPropertiesDialog(QDialog):
    """
    Tekla Structures 2022 Grid Properties Dialog.
    Enables editing Rectilinear and Radial/Polar grid geometries,
    spacings with multipliers (e.g. '6000*3'), labels, extensions,
    and magnetic constraint propagation.
    """
    grid_modified = Signal(dict)
    grid_created = Signal(dict)

    def __init__(self, parent=None, viewport=None, initial_tab: str = "RECTILINEAR",
                 grid_system: Optional[GridSystem] = None, radial_grid: Optional[RadialGrid] = None, **kwargs):
        super().__init__(parent)
        self.viewport = viewport
        self.setWindowTitle("Tekla Grid Properties")
        self.resize(540, 620)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e293b;
                color: #f1f5f9;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #1e293b;
                top: -1px;
            }
            QTabBar::tab {
                background-color: #0f172a;
                color: #94a3b8;
                padding: 8px 16px;
                border: 1px solid #334155;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                font-weight: 600;
                font-size: 12px;
            }
            QTabBar::tab:selected {
                background-color: #1e293b;
                color: #38bdf8;
                border-bottom: 1px solid #1e293b;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 14px;
                font-weight: bold;
                color: #38bdf8;
                font-size: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 8px;
                padding: 0 4px;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QLineEdit, QSpinBox, QDoubleSpinBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f1f5f9;
                padding: 4px 8px;
                min-height: 24px;
                font-size: 12px;
            }
            QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
                border: 1px solid #0284c7;
            }
            QCheckBox {
                color: #f1f5f9;
                font-size: 12px;
            }
            QPushButton {
                background-color: #0284c7;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 16px;
                font-weight: 600;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
            QPushButton:pressed {
                background-color: #075985;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        self.tab_widget = QTabWidget()
        
        # Tab 1: Rectilinear Grid
        self.tab_rect = QWidget()
        self._setup_rectilinear_tab(self.tab_rect)
        self.tab_widget.addTab(self.tab_rect, "Rectilinear Grid")

        # Tab 2: Radial Grid
        self.tab_radial = QWidget()
        self._setup_radial_tab(self.tab_radial)
        self.tab_widget.addTab(self.tab_radial, "Radial Polar Grid")

        if initial_tab.upper() == "RADIAL":
            self.tab_widget.setCurrentIndex(1)
        else:
            self.tab_widget.setCurrentIndex(0)

        layout.addWidget(self.tab_widget)

        # Action Buttons matching Tekla: Modify, Apply, Create, Cancel
        btn_box = QHBoxLayout()
        self.btn_modify = QPushButton("Modify")
        self.btn_modify.clicked.connect(self._on_modify)
        btn_box.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_box.addWidget(self.btn_apply)

        self.btn_create = QPushButton("Create")
        self.btn_create.setStyleSheet("background-color: #10b981; color: white;")
        self.btn_create.clicked.connect(self._on_create)
        btn_box.addWidget(self.btn_create)

        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setStyleSheet("background-color: #475569; color: white;")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        layout.addLayout(btn_box)

        # Aliases for direct attribute access in tests & macros
        self.edit_rect_x = self.rect_coord_x
        self.edit_rect_lbl_x = self.rect_label_x
        self.chk_rect_magnetic = self.rect_magnetic

        # Populate from viewport if available
        if self.viewport:
            self._load_from_viewport()

        grid_sys = grid_system or kwargs.get("grid_system")
        if grid_sys is not None:
            self.load_from_grid_system(grid_sys)

        rad_grid = radial_grid or kwargs.get("radial_grid")
        if rad_grid is not None:
            self.load_from_radial_grid(rad_grid)

    def get_rectilinear_grid(self) -> GridSystem:
        return self.get_rectilinear_data()['grid_system']

    def get_radial_grid(self) -> RadialGrid:
        return self.get_radial_data()['radial_grid']

    def _setup_rectilinear_tab(self, tab: QWidget):
        layout = QVBoxLayout(tab)
        layout.setSpacing(8)

        # Group 1: Coordinates
        coords_grp = QGroupBox("Coordinates (mm)")
        coords_layout = QFormLayout(coords_grp)
        coords_layout.setSpacing(6)

        self.rect_coord_x = QLineEdit("0.00 6000.00*3 8000.00")
        self.rect_coord_y = QLineEdit("0.00 6000.00 8000.00")
        self.rect_coord_z = QLineEdit("0.00 3600.00 7200.00")
        coords_layout.addRow("X:", self.rect_coord_x)
        coords_layout.addRow("Y:", self.rect_coord_y)
        coords_layout.addRow("Z:", self.rect_coord_z)
        layout.addWidget(coords_grp)

        # Group 2: Labels
        labels_grp = QGroupBox("Labels")
        labels_layout = QFormLayout(labels_grp)
        labels_layout.setSpacing(6)

        self.rect_label_x = QLineEdit("1 2 3 4 5")
        self.rect_label_y = QLineEdit("A B C")
        self.rect_label_z = QLineEdit("+0.000 +3.600 +7.200")
        labels_layout.addRow("X:", self.rect_label_x)
        labels_layout.addRow("Y:", self.rect_label_y)
        labels_layout.addRow("Z:", self.rect_label_z)
        layout.addWidget(labels_grp)

        # Group 3: Line Extensions
        ext_grp = QGroupBox("Line Extensions (mm)")
        ext_layout = QFormLayout(ext_grp)
        ext_layout.setSpacing(6)

        self.rect_ext_above = QSpinBox()
        self.rect_ext_above.setRange(0, 50000)
        self.rect_ext_above.setValue(2000)
        self.rect_ext_above.setSuffix(" mm")

        self.rect_ext_below = QSpinBox()
        self.rect_ext_below.setRange(0, 50000)
        self.rect_ext_below.setValue(2000)
        self.rect_ext_below.setSuffix(" mm")

        ext_layout.addRow("Above / Right:", self.rect_ext_above)
        ext_layout.addRow("Below / Left:", self.rect_ext_below)
        layout.addWidget(ext_grp)

        # Group 4: Origin & Options
        opt_grp = QGroupBox("Origin & Magnetic Planes")
        opt_layout = QFormLayout(opt_grp)
        opt_layout.setSpacing(6)

        orig_box = QHBoxLayout()
        self.rect_orig_x = QDoubleSpinBox()
        self.rect_orig_x.setRange(-1000000, 1000000)
        self.rect_orig_x.setValue(0.0)
        self.rect_orig_y = QDoubleSpinBox()
        self.rect_orig_y.setRange(-1000000, 1000000)
        self.rect_orig_y.setValue(0.0)
        self.rect_orig_z = QDoubleSpinBox()
        self.rect_orig_z.setRange(-1000000, 1000000)
        self.rect_orig_z.setValue(0.0)

        orig_box.addWidget(QLabel("X:"))
        orig_box.addWidget(self.rect_orig_x)
        orig_box.addWidget(QLabel("Y:"))
        orig_box.addWidget(self.rect_orig_y)
        orig_box.addWidget(QLabel("Z:"))
        orig_box.addWidget(self.rect_orig_z)
        opt_layout.addRow("Origin (X, Y, Z):", orig_box)

        self.rect_magnetic = QCheckBox("Magnetic grid planes (move attached members)")
        self.rect_magnetic.setChecked(True)
        opt_layout.addRow("", self.rect_magnetic)
        layout.addWidget(opt_grp)

    def _setup_radial_tab(self, tab: QWidget):
        layout = QVBoxLayout(tab)
        layout.setSpacing(8)

        # Group 1: Coordinates
        rad_grp = QGroupBox("Radial Parameters")
        rad_layout = QFormLayout(rad_grp)
        rad_layout.setSpacing(6)

        self.rad_radii = QLineEdit("5000.00 5000.00*3")
        self.rad_angles = QLineEdit("0.00 15.00*6")
        self.rad_elevations = QLineEdit("0.00 3600.00 7200.00")
        rad_layout.addRow("Radii (mm):", self.rad_radii)
        rad_layout.addRow("Angles (deg):", self.rad_angles)
        rad_layout.addRow("Elevations (mm):", self.rad_elevations)
        layout.addWidget(rad_grp)

        # Group 2: Labels
        rad_lbl_grp = QGroupBox("Labels")
        rad_lbl_layout = QFormLayout(rad_lbl_grp)
        rad_lbl_layout.setSpacing(6)

        self.rad_ring_labels = QLineEdit("A B C D")
        self.rad_ray_labels = QLineEdit("1 2 3 4 5 6 7")
        self.rad_elev_labels = QLineEdit("+0.000 +3.600 +7.200")
        rad_lbl_layout.addRow("Ring Labels:", self.rad_ring_labels)
        rad_lbl_layout.addRow("Ray Labels:", self.rad_ray_labels)
        rad_lbl_layout.addRow("Elevations:", self.rad_elev_labels)
        layout.addWidget(rad_lbl_grp)

        # Group 3: Spoke Extension & Origin
        rad_ext_grp = QGroupBox("Spoke Extension & Center Origin")
        rad_ext_layout = QFormLayout(rad_ext_grp)
        rad_ext_layout.setSpacing(6)

        self.rad_extension = QSpinBox()
        self.rad_extension.setRange(0, 50000)
        self.rad_extension.setValue(2000)
        self.rad_extension.setSuffix(" mm")
        rad_ext_layout.addRow("Spoke Extension:", self.rad_extension)

        orig_box = QHBoxLayout()
        self.rad_orig_x = QDoubleSpinBox()
        self.rad_orig_x.setRange(-1000000, 1000000)
        self.rad_orig_x.setValue(0.0)
        self.rad_orig_y = QDoubleSpinBox()
        self.rad_orig_y.setRange(-1000000, 1000000)
        self.rad_orig_y.setValue(0.0)
        self.rad_orig_z = QDoubleSpinBox()
        self.rad_orig_z.setRange(-1000000, 1000000)
        self.rad_orig_z.setValue(0.0)

        orig_box.addWidget(QLabel("X:"))
        orig_box.addWidget(self.rad_orig_x)
        orig_box.addWidget(QLabel("Y:"))
        orig_box.addWidget(self.rad_orig_y)
        orig_box.addWidget(QLabel("Z:"))
        orig_box.addWidget(self.rad_orig_z)
        rad_ext_layout.addRow("Center (X, Y, Z):", orig_box)
        layout.addWidget(rad_ext_grp)

    def _load_from_viewport(self):
        """Populates dialog fields from the viewport's active grid system or radial grid."""
        if not self.viewport:
            return

        # Check for radial grid
        rad_grid = getattr(self.viewport, "_radial_grid", None)
        if rad_grid:
            self.load_from_radial_grid(rad_grid)

        # Check for rectangular grid
        grid_sys = getattr(self.viewport, "active_grid_system", None)
        if grid_sys:
            self.load_from_grid_system(grid_sys)

    def load_from_grid_system(self, grid_sys: GridSystem):
        """Loads data from a GridSystem instance."""
        x_coords = [gl.coordinate for gl in grid_sys.x_lines]
        y_coords = [gl.coordinate for gl in grid_sys.y_lines]
        z_coords = [el.elevation for el in grid_sys.elevations]

        if x_coords:
            self.rect_coord_x.setText(format_tekla_coordinate_string(x_coords))
            self.rect_label_x.setText(" ".join(gl.label for gl in grid_sys.x_lines))
        if y_coords:
            self.rect_coord_y.setText(format_tekla_coordinate_string(y_coords))
            self.rect_label_y.setText(" ".join(gl.label for gl in grid_sys.y_lines))
        if z_coords:
            self.rect_coord_z.setText(format_tekla_coordinate_string(z_coords))
            self.rect_label_z.setText(" ".join(el.label for el in grid_sys.elevations))

        self.rect_orig_x.setValue(grid_sys.origin_x)
        self.rect_orig_y.setValue(grid_sys.origin_y)
        self.rect_orig_z.setValue(grid_sys.origin_z)

        if grid_sys.x_lines:
            self.rect_ext_above.setValue(int(grid_sys.x_lines[0].extension_above))
            self.rect_ext_below.setValue(int(grid_sys.x_lines[0].extension_below))

    def load_from_radial_grid(self, rad_grid: RadialGrid):
        """Loads data from a RadialGrid instance."""
        self.rad_radii.setText(format_tekla_coordinate_string(rad_grid.radii))
        self.rad_angles.setText(format_tekla_coordinate_string(rad_grid.angles))
        if rad_grid.elevations:
            self.rad_elevations.setText(format_tekla_coordinate_string(rad_grid.elevations))

        self.rad_ring_labels.setText(" ".join(rad_grid.ring_labels))
        self.rad_ray_labels.setText(" ".join(rad_grid.ray_labels))
        self.rad_elev_labels.setText(" ".join(rad_grid.elevation_labels))

        self.rad_orig_x.setValue(rad_grid.origin_x)
        self.rad_orig_y.setValue(rad_grid.origin_y)
        self.rad_orig_z.setValue(rad_grid.origin_z)
        self.rad_extension.setValue(int(rad_grid.extension))

    def get_rectilinear_data(self) -> Dict[str, Any]:
        """Returns dictionary of rectilinear grid parameters."""
        origin = (self.rect_orig_x.value(), self.rect_orig_y.value(), self.rect_orig_z.value())
        grid = GridSystem.create_from_tekla_strings(
            x_coords_str=self.rect_coord_x.text(),
            y_coords_str=self.rect_coord_y.text(),
            z_coords_str=self.rect_coord_z.text(),
            x_labels_str=self.rect_label_x.text(),
            y_labels_str=self.rect_label_y.text(),
            z_labels_str=self.rect_label_z.text(),
            origin=origin,
            ext_above=float(self.rect_ext_above.value()),
            ext_below=float(self.rect_ext_below.value())
        )
        return {
            'type': 'RECTILINEAR',
            'grid_system': grid,
            'origin': origin,
            'magnetic': self.rect_magnetic.isChecked(),
            'raw': {
                'x_coords': self.rect_coord_x.text(),
                'y_coords': self.rect_coord_y.text(),
                'z_coords': self.rect_coord_z.text(),
                'x_labels': self.rect_label_x.text(),
                'y_labels': self.rect_label_y.text(),
                'z_labels': self.rect_label_z.text(),
            }
        }

    def get_radial_data(self) -> Dict[str, Any]:
        """Returns dictionary of radial grid parameters."""
        origin = (self.rad_orig_x.value(), self.rad_orig_y.value(), self.rad_orig_z.value())
        rad_grid = RadialGrid.create_from_tekla_strings(
            radii_str=self.rad_radii.text(),
            angles_str=self.rad_angles.text(),
            elevations_str=self.rad_elevations.text(),
            ring_labels_str=self.rad_ring_labels.text(),
            ray_labels_str=self.rad_ray_labels.text(),
            elevation_labels_str=self.rad_elev_labels.text(),
            origin=origin,
            extension=float(self.rad_extension.value())
        )
        return {
            'type': 'RADIAL',
            'radial_grid': rad_grid,
            'origin': origin,
            'raw': {
                'radii': self.rad_radii.text(),
                'angles': self.rad_angles.text(),
                'elevations': self.rad_elevations.text(),
                'ring_labels': self.rad_ring_labels.text(),
                'ray_labels': self.rad_ray_labels.text(),
            }
        }

    def get_active_grid_data(self) -> Dict[str, Any]:
        """Returns parameters for the currently active tab."""
        if self.tab_widget.currentIndex() == 0:
            return self.get_rectilinear_data()
        return self.get_radial_data()

    def _on_modify(self):
        data = self.get_active_grid_data()
        self.grid_modified.emit(data)
        if self.viewport:
            self._apply_data_to_viewport(data, is_new=False)
        self.accept()

    def _on_apply(self):
        data = self.get_active_grid_data()
        self.grid_modified.emit(data)
        if self.viewport:
            self._apply_data_to_viewport(data, is_new=False)

    def _on_create(self):
        data = self.get_active_grid_data()
        self.grid_created.emit(data)
        if self.viewport:
            self._apply_data_to_viewport(data, is_new=True)
        self.accept()

    def _apply_data_to_viewport(self, data: Dict[str, Any], is_new: bool = False):
        """Applies grid data to the viewport."""
        if not self.viewport:
            return

        g_type = data.get('type')
        if g_type == 'RECTILINEAR':
            grid_sys = data.get('grid_system')
            is_magnetic = data.get('magnetic', True)
            if hasattr(self.viewport, 'set_active_grid_system'):
                self.viewport.set_active_grid_system(grid_sys, magnetic=is_magnetic)
            else:
                self.viewport.active_grid_system = grid_sys
                # Convert grid lines to viewport _grid_system list for rendering
                self._sync_grid_system_to_viewport_lines(grid_sys)
                self.viewport.update()
        elif g_type == 'RADIAL':
            rad_grid = data.get('radial_grid')
            self.viewport._radial_grid = rad_grid
            self.viewport.update()

    def _sync_grid_system_to_viewport_lines(self, grid_sys: GridSystem):
        """Converts GridSystem into viewport _grid_system format for rendering."""
        lines = []
        # X-lines (constant X, span across Y)
        y_min = min((gl.coordinate for gl in grid_sys.y_lines), default=0.0)
        y_max = max((gl.coordinate for gl in grid_sys.y_lines), default=12000.0)
        x_min = min((gl.coordinate for gl in grid_sys.x_lines), default=0.0)
        x_max = max((gl.coordinate for gl in grid_sys.x_lines), default=24000.0)

        for xl in grid_sys.x_lines:
            lines.append({
                'label': xl.label,
                'start': (grid_sys.origin_x + xl.coordinate, grid_sys.origin_y + y_min, grid_sys.origin_z),
                'end': (grid_sys.origin_x + xl.coordinate, grid_sys.origin_y + y_max, grid_sys.origin_z),
                'direction': 'X'
            })

        for yl in grid_sys.y_lines:
            lines.append({
                'label': yl.label,
                'start': (grid_sys.origin_x + x_min, grid_sys.origin_y + yl.coordinate, grid_sys.origin_z),
                'end': (grid_sys.origin_x + x_max, grid_sys.origin_y + yl.coordinate, grid_sys.origin_z),
                'direction': 'Y'
            })

        self.viewport.grid_system = lines
