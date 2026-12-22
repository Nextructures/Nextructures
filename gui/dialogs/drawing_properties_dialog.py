"""
drawing_properties_dialog.py

Tekla Structures 2022 Drawing Properties Dialogs:
- DrawingViewPropertiesDialog (Ctrl+V)
- DrawingPartPropertiesDialog
- DrawingBoltPropertiesDialog
- DrawingWeldPropertiesDialog

Implements official Tekla Structures 2022 SP14 drawing dialog configuration:
- Tekla.Structures.Drawing.View+ViewAttributes
- Tekla.Structures.Drawing.Part+PartAttributes
- Tekla.Structures.Drawing.Bolt+BoltAttributes
- Tekla.Structures.Drawing.Weld+WeldAttributes

Strict Zero-Emoji Policy Enforced.
"""

from typing import Dict, Any, Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QComboBox, QCheckBox, QDoubleSpinBox, QPushButton, QGroupBox, QTabWidget,
    QWidget, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor

from drawings.drawing_part_engine import DrawingPartRepresentation, SectionHatchType
from drawings.drawing_bolt_engine import DrawingBoltRepresentation
from drawings.drawing_weld_engine import DrawingWeldRepresentation, WeldSymbolStandard


class DrawingViewPropertiesDialog(QDialog):
    """
    Tekla Structures 2022 Drawing View Properties Dialog (Ctrl+V).
    Configures view title, scale, depth extents, shortening, and special projections.
    """
    settings_applied = Signal(dict)

    DEFAULT_SETTINGS: Dict[str, Any] = {
        "view_name": "FRONT VIEW",
        "scale": 20.0,
        "depth_up": 500.0,
        "depth_down": 500.0,
        "shortening_enabled": False,
        "shortening_min_length": 1500.0,
        "shortening_cut_length": 600.0,
        "reflected_view": False,
        "unfolded_view": False,
        "undeformed_view": False,
        "label_position": "Below",
        "label_alignment": "Center"
    }

    def __init__(self, parent: Optional[QWidget] = None, initial_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent)
        self.setWindowTitle("View Properties - Drawing View (Tekla 2022 Parity)")
        self.resize(520, 480)
        self.current_data = dict(self.DEFAULT_SETTINGS)
        if initial_data:
            self.current_data.update(initial_data)
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        tabs = QTabWidget(self)

        # Tab 1: Attributes (Name, Scale, Shortening)
        tab_attr = QWidget()
        l_attr = QVBoxLayout(tab_attr)

        grp_view = QGroupBox("View Definition")
        grid_v = QGridLayout(grp_view)

        grid_v.addWidget(QLabel("View Name:"), 0, 0)
        self.name_edit = QLineEdit(str(self.current_data["view_name"]))
        grid_v.addWidget(self.name_edit, 0, 1)

        grid_v.addWidget(QLabel("Scale (1:X):"), 1, 0)
        self.scale_combo = QComboBox()
        self.scale_combo.addItems(["5", "10", "15", "20", "25", "50", "100"])
        cur_scale_str = str(int(self.current_data["scale"]))
        if cur_scale_str in ["5", "10", "15", "20", "25", "50", "100"]:
            self.scale_combo.setCurrentText(cur_scale_str)
        grid_v.addWidget(self.scale_combo, 1, 1)

        grid_v.addWidget(QLabel("Depth Up (mm):"), 2, 0)
        self.depth_up_spin = QDoubleSpinBox()
        self.depth_up_spin.setRange(0.0, 50000.0)
        self.depth_up_spin.setValue(float(self.current_data["depth_up"]))
        grid_v.addWidget(self.depth_up_spin, 2, 1)

        grid_v.addWidget(QLabel("Depth Down (mm):"), 3, 0)
        self.depth_down_spin = QDoubleSpinBox()
        self.depth_down_spin.setRange(0.0, 50000.0)
        self.depth_down_spin.setValue(float(self.current_data["depth_down"]))
        grid_v.addWidget(self.depth_down_spin, 3, 1)

        l_attr.addWidget(grp_view)

        # Shortening GroupBox
        grp_short = QGroupBox("Part Shortening")
        grid_s = QGridLayout(grp_short)
        self.chk_shorten = QCheckBox("Cut long parts")
        self.chk_shorten.setChecked(bool(self.current_data["shortening_enabled"]))
        grid_s.addWidget(self.chk_shorten, 0, 0, 1, 2)

        grid_s.addWidget(QLabel("Min Length to Cut (mm):"), 1, 0)
        self.spin_min_len = QDoubleSpinBox()
        self.spin_min_len.setRange(500.0, 50000.0)
        self.spin_min_len.setValue(float(self.current_data["shortening_min_length"]))
        grid_s.addWidget(self.spin_min_len, 1, 1)

        grid_s.addWidget(QLabel("Cut Representation Length (mm):"), 2, 0)
        self.spin_cut_len = QDoubleSpinBox()
        self.spin_cut_len.setRange(200.0, 5000.0)
        self.spin_cut_len.setValue(float(self.current_data["shortening_cut_length"]))
        grid_s.addWidget(self.spin_cut_len, 2, 1)

        l_attr.addWidget(grp_short)
        l_attr.addStretch()
        tabs.addTab(tab_attr, "Attributes")

        # Tab 2: Special Projections
        tab_spec = QWidget()
        l_spec = QVBoxLayout(tab_spec)
        grp_proj = QGroupBox("Projection Options")
        l_p = QVBoxLayout(grp_proj)

        self.chk_reflected = QCheckBox("Reflected View (Ceiling / Bottom-Up)")
        self.chk_reflected.setChecked(bool(self.current_data["reflected_view"]))
        l_p.addWidget(self.chk_reflected)

        self.chk_unfolded = QCheckBox("Unfolded View (Polybeams & Plates)")
        self.chk_unfolded.setChecked(bool(self.current_data["unfolded_view"]))
        l_p.addWidget(self.chk_unfolded)

        self.chk_undeformed = QCheckBox("Undeformed View (Ignore Camber & Pre-Bend)")
        self.chk_undeformed.setChecked(bool(self.current_data["undeformed_view"]))
        l_p.addWidget(self.chk_undeformed)

        l_spec.addWidget(grp_proj)
        l_spec.addStretch()
        tabs.addTab(tab_spec, "Special Projections")

        layout.addWidget(tabs, 1)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_modify = QPushButton("Modify")
        btn_modify.setStyleSheet("font-weight: bold; padding: 5px 15px;")
        btn_modify.clicked.connect(self._on_modify)

        btn_ok = QPushButton("OK")
        btn_ok.setStyleSheet("padding: 5px 15px;")
        btn_ok.clicked.connect(self._on_ok)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setStyleSheet("padding: 5px 15px;")
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addWidget(btn_modify)
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

    def get_data(self) -> Dict[str, Any]:
        return {
            "view_name": self.name_edit.text().strip(),
            "scale": float(self.scale_combo.currentText()),
            "depth_up": self.depth_up_spin.value(),
            "depth_down": self.depth_down_spin.value(),
            "shortening_enabled": self.chk_shorten.isChecked(),
            "shortening_min_length": self.spin_min_len.value(),
            "shortening_cut_length": self.spin_cut_len.value(),
            "reflected_view": self.chk_reflected.isChecked(),
            "unfolded_view": self.chk_unfolded.isChecked(),
            "undeformed_view": self.chk_undeformed.isChecked()
        }

    def _on_modify(self) -> None:
        self.current_data = self.get_data()
        self.settings_applied.emit(self.current_data)

    def _on_ok(self) -> None:
        self._on_modify()
        self.accept()


class DrawingPartPropertiesDialog(QDialog):
    """Tekla Structures 2022 Drawing Part Properties Dialog."""
    def __init__(self, parent: Optional[QWidget] = None, initial_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent)
        self.setWindowTitle("Part Properties - Drawing (Tekla 2022 Parity)")
        self.resize(440, 380)
        self.current_data = initial_data or {}
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        grp = QGroupBox("Part Representation & Linework")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Representation:"), 0, 0)
        self.combo_repr = QComboBox()
        self.combo_repr.addItems(["Outline", "Exact", "Symbol", "WorkshopForm", "BoundingBox"])
        grid.addWidget(self.combo_repr, 0, 1)

        self.chk_hidden = QCheckBox("Draw Hidden Lines")
        self.chk_hidden.setChecked(True)
        grid.addWidget(self.chk_hidden, 1, 0, 1, 2)

        self.chk_center = QCheckBox("Draw Center Line")
        self.chk_center.setChecked(True)
        grid.addWidget(self.chk_center, 2, 0, 1, 2)

        self.chk_orient = QCheckBox("Draw Orientation Mark (North / Top)")
        self.chk_orient.setChecked(True)
        grid.addWidget(self.chk_orient, 3, 0, 1, 2)

        self.chk_connect = QCheckBox("Draw Connecting Side Marks")
        grid.addWidget(self.chk_connect, 4, 0, 1, 2)

        self.chk_pop = QCheckBox("Draw Pop Marks (CNC Center Punch)")
        grid.addWidget(self.chk_pop, 5, 0, 1, 2)

        grid.addWidget(QLabel("Section Cut Hatch:"), 6, 0)
        self.combo_hatch = QComboBox()
        self.combo_hatch.addItems(["Steel_Section (45-deg)", "Concrete_Fill", "None"])
        grid.addWidget(self.combo_hatch, 6, 1)

        layout.addWidget(grp)
        layout.addStretch()

        btns = QHBoxLayout()
        btns.addStretch()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(self.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        layout.addLayout(btns)


class DrawingBoltPropertiesDialog(QDialog):
    """Tekla Structures 2022 Drawing Bolt Properties Dialog."""
    def __init__(self, parent: Optional[QWidget] = None, initial_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent)
        self.setWindowTitle("Bolt Properties - Drawing (Tekla 2022 Parity)")
        self.resize(440, 320)
        layout = QVBoxLayout(self)

        grp = QGroupBox("Bolt Representation & Hole Options")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Representation:"), 0, 0)
        self.combo_repr = QComboBox()
        self.combo_repr.addItems(["Solid", "Symbol", "DINSymbol", "ExactSolid"])
        grid.addWidget(self.combo_repr, 0, 1)

        self.chk_hole = QCheckBox("Symbol Contains Hole Circle")
        self.chk_hole.setChecked(True)
        grid.addWidget(self.chk_hole, 1, 0, 1, 2)

        self.chk_axis = QCheckBox("Symbol Contains Axis Crosshair (+)")
        self.chk_axis.setChecked(True)
        grid.addWidget(self.chk_axis, 2, 0, 1, 2)

        layout.addWidget(grp)
        layout.addStretch()

        btns = QHBoxLayout()
        btns.addStretch()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(self.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        layout.addLayout(btns)


class DrawingWeldPropertiesDialog(QDialog):
    """Tekla Structures 2022 Drawing Weld Properties Dialog."""
    def __init__(self, parent: Optional[QWidget] = None, initial_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent)
        self.setWindowTitle("Weld Properties - Drawing (Tekla 2022 Parity)")
        self.resize(480, 380)
        layout = QVBoxLayout(self)

        grp = QGroupBox("Weld Representation & Standard")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Representation:"), 0, 0)
        self.combo_repr = QComboBox()
        self.combo_repr.addItems(["Outline", "Path"])
        grid.addWidget(self.combo_repr, 0, 1)

        grid.addWidget(QLabel("Symbol Standard:"), 1, 0)
        self.combo_std = QComboBox()
        self.combo_std.addItems(["ISO 2553", "AWS A2.4"])
        grid.addWidget(self.combo_std, 1, 1)

        self.chk_around = QCheckBox("All-Around Weld (Circle at Knee)")
        grid.addWidget(self.chk_around, 2, 0, 1, 2)

        self.chk_field = QCheckBox("Field / Site Weld (Black Flag)")
        grid.addWidget(self.chk_field, 3, 0, 1, 2)

        self.chk_scallop = QCheckBox("Caterpillar Scallops along Bead")
        self.chk_scallop.setChecked(True)
        grid.addWidget(self.chk_scallop, 4, 0, 1, 2)

        grid.addWidget(QLabel("Tail Note (WPS):"), 5, 0)
        self.edit_tail = QLineEdit("WPS-104")
        grid.addWidget(self.edit_tail, 5, 1)

        layout.addWidget(grp)
        layout.addStretch()

        btns = QHBoxLayout()
        btns.addStretch()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(self.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        layout.addLayout(btns)
