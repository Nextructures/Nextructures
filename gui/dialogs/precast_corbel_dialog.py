"""gui/dialogs/precast_corbel_dialog.py
Tekla Structures 2022 Precast Concrete Corbel (Macro 14) Property Dialog.
Strictly adheres to Zero-Emoji Policy.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QComboBox, QCheckBox, QPushButton,
    QFormLayout, QGroupBox
)
from PySide6.QtCore import Qt
from typing import Dict, Any, Optional

from core.precast_connection_engine import ConcreteCorbelParams, precast_connection_engine

class PrecastCorbelDialog(QDialog):
    """Tekla Structures 2022 Concrete Corbel (14) Properties Dialog."""

    def __init__(self, parent=None, params: Optional[ConcreteCorbelParams] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures - Concrete Corbel (14)")
        self.resize(520, 480)
        self.params = params or ConcreteCorbelParams()
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        # Tab 1: Corbel Geometry
        geom_tab = QWidget()
        geom_layout = QFormLayout(geom_tab)
        
        self.edit_length = QLineEdit(str(self.params.cantilever_length))
        self.edit_width = QLineEdit(str(self.params.corbel_width))
        self.edit_depth_col = QLineEdit(str(self.params.depth_at_column))
        self.edit_depth_end = QLineEdit(str(self.params.depth_at_end))
        self.edit_chamfer = QLineEdit(str(self.params.chamfer_top))
        self.combo_grade = QComboBox()
        self.combo_grade.addItems(["C25/30", "C30/37", "C35/45", "C40/50", "C50/60"])
        self.combo_grade.setCurrentText(self.params.concrete_grade)

        geom_layout.addRow("Cantilever Length (L) [mm]:", self.edit_length)
        geom_layout.addRow("Corbel Width (b) [mm]:", self.edit_width)
        geom_layout.addRow("Depth at Column (h1) [mm]:", self.edit_depth_col)
        geom_layout.addRow("Depth at End (h2) [mm]:", self.edit_depth_end)
        geom_layout.addRow("Top Chamfer [mm]:", self.edit_chamfer)
        geom_layout.addRow("Concrete Grade:", self.combo_grade)
        self.tab_widget.addTab(geom_tab, "Corbel Geometry")

        # Tab 2: Bearing Pad
        pad_tab = QWidget()
        pad_layout = QFormLayout(pad_tab)
        
        self.chk_pad = QCheckBox("Include Bearing Pad")
        self.chk_pad.setChecked(self.params.has_bearing_pad)
        self.edit_pad_len = QLineEdit(str(self.params.pad_length))
        self.edit_pad_wid = QLineEdit(str(self.params.pad_width))
        self.edit_pad_thk = QLineEdit(str(self.params.pad_thickness))
        self.edit_pad_edge = QLineEdit(str(self.params.pad_edge_distance))
        
        pad_layout.addRow(self.chk_pad)
        pad_layout.addRow("Pad Length [mm]:", self.edit_pad_len)
        pad_layout.addRow("Pad Width [mm]:", self.edit_pad_wid)
        pad_layout.addRow("Pad Thickness [mm]:", self.edit_pad_thk)
        pad_layout.addRow("Outer Edge Distance [mm]:", self.edit_pad_edge)
        self.tab_widget.addTab(pad_tab, "Bearing Pad")

        # Tab 3: Anchor Dowels
        dowel_tab = QWidget()
        dowel_layout = QFormLayout(dowel_tab)
        
        self.chk_dowels = QCheckBox("Include Anchor Dowels")
        self.chk_dowels.setChecked(self.params.has_anchor_dowels)
        self.edit_dowel_dia = QLineEdit(str(self.params.dowel_dia))
        self.edit_dowel_count = QLineEdit(str(self.params.dowel_count))
        self.edit_dowel_embed = QLineEdit(str(self.params.dowel_embed))
        
        dowel_layout.addRow(self.chk_dowels)
        dowel_layout.addRow("Dowel Diameter [mm]:", self.edit_dowel_dia)
        dowel_layout.addRow("Number of Dowels:", self.edit_dowel_count)
        dowel_layout.addRow("Embedment Depth [mm]:", self.edit_dowel_embed)
        self.tab_widget.addTab(dowel_tab, "Anchor Dowels")

        # Tab 4: Reinforcement
        rebar_tab = QWidget()
        rebar_layout = QFormLayout(rebar_tab)
        
        self.edit_main_rebar = QLineEdit(str(self.params.reinforcement_main_dia))
        self.edit_tie_rebar = QLineEdit(str(self.params.reinforcement_ties_dia))
        self.edit_tie_count = QLineEdit(str(self.params.tie_count))
        
        rebar_layout.addRow("Main Loop Tension Rebar Dia [mm]:", self.edit_main_rebar)
        rebar_layout.addRow("Horizontal Stirrup Rebar Dia [mm]:", self.edit_tie_rebar)
        rebar_layout.addRow("Number of Horizontal Stirrups:", self.edit_tie_count)
        self.tab_widget.addTab(rebar_tab, "Reinforcement")

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_modify = QPushButton("Modify")
        self.btn_apply = QPushButton("Apply")
        self.btn_ok = QPushButton("OK")
        self.btn_cancel = QPushButton("Cancel")
        
        self.btn_modify.clicked.connect(self._save_to_params)
        self.btn_apply.clicked.connect(self._save_to_params)
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        
        btn_layout.addWidget(self.btn_modify)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_layout)

    def _save_to_params(self) -> ConcreteCorbelParams:
        try:
            self.params.cantilever_length = float(self.edit_length.text())
            self.params.corbel_width = float(self.edit_width.text())
            self.params.depth_at_column = float(self.edit_depth_col.text())
            self.params.depth_at_end = float(self.edit_depth_end.text())
            self.params.chamfer_top = float(self.edit_chamfer.text())
            self.params.concrete_grade = self.combo_grade.currentText()
            
            self.params.has_bearing_pad = self.chk_pad.isChecked()
            self.params.pad_length = float(self.edit_pad_len.text())
            self.params.pad_width = float(self.edit_pad_wid.text())
            self.params.pad_thickness = float(self.edit_pad_thk.text())
            self.params.pad_edge_distance = float(self.edit_pad_edge.text())
            
            self.params.has_anchor_dowels = self.chk_dowels.isChecked()
            self.params.dowel_dia = float(self.edit_dowel_dia.text())
            self.params.dowel_count = int(self.edit_dowel_count.text())
            self.params.dowel_embed = float(self.edit_dowel_embed.text())
            
            self.params.reinforcement_main_dia = float(self.edit_main_rebar.text())
            self.params.reinforcement_ties_dia = float(self.edit_tie_rebar.text())
            self.params.tie_count = int(self.edit_tie_count.text())
        except ValueError:
            pass
        return self.params

    def accept(self):
        self._save_to_params()
        super().accept()
