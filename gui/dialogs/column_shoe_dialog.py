"""gui/dialogs/column_shoe_dialog.py
Tekla Structures 2022 Precast Column Shoe (Macro 82) Property Dialog.
Strictly adheres to Zero-Emoji Policy.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QComboBox, QCheckBox, QPushButton,
    QFormLayout
)
from typing import Optional

from core.column_shoe_engine import ColumnShoeParams, column_shoe_engine

class ColumnShoeDialog(QDialog):
    """Tekla Structures 2022 Precast Column Shoe (82) Dialog."""

    def __init__(self, parent=None, params: Optional[ColumnShoeParams] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures - Column Shoe Detail (82)")
        self.resize(500, 440)
        self.params = params or ColumnShoeParams()
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        # Tab 1: Shoe Model & Pockets
        shoe_tab = QWidget()
        shoe_layout = QFormLayout(shoe_tab)
        
        self.combo_model = QComboBox()
        self.combo_model.addItems(["HPK20", "HPK24", "HPK30", "HPK36", "HPK39"])
        self.combo_model.setCurrentText(self.params.shoe_model)
        
        self.edit_rec_w = QLineEdit(str(self.params.recess_width))
        self.edit_rec_d = QLineEdit(str(self.params.recess_depth))
        self.edit_rec_h = QLineEdit(str(self.params.recess_height))
        self.edit_plate_thk = QLineEdit(str(self.params.base_plate_thick))
        
        shoe_layout.addRow("Shoe Model:", self.combo_model)
        shoe_layout.addRow("Pocket Width [mm]:", self.edit_rec_w)
        shoe_layout.addRow("Pocket Depth [mm]:", self.edit_rec_d)
        shoe_layout.addRow("Pocket Height [mm]:", self.edit_rec_h)
        shoe_layout.addRow("Shoe Base Plate Thickness [mm]:", self.edit_plate_thk)
        self.tab_widget.addTab(shoe_tab, "Shoe Model")

        # Tab 2: Anchor Bolts
        bolt_tab = QWidget()
        bolt_layout = QFormLayout(bolt_tab)
        
        self.edit_bolt_dia = QLineEdit(str(self.params.bolt_diameter))
        self.edit_embed = QLineEdit(str(self.params.anchor_embedment))
        self.combo_grade = QComboBox()
        self.combo_grade.addItems(["4.6", "8.8", "10.9", "B500B"])
        self.combo_grade.setCurrentText(self.params.anchor_grade)
        
        bolt_layout.addRow("Anchor Bolt Diameter [mm]:", self.edit_bolt_dia)
        bolt_layout.addRow("Foundation Embedment Depth [mm]:", self.edit_embed)
        bolt_layout.addRow("Bolt Steel Grade:", self.combo_grade)
        self.tab_widget.addTab(bolt_tab, "Anchor Bolts")

        # Tab 3: Grout & Foundation
        grout_tab = QWidget()
        grout_layout = QFormLayout(grout_tab)
        
        self.edit_grout = QLineEdit(str(self.params.grout_thickness))
        self.chk_shear_key = QCheckBox("Include Central Shear Key")
        self.chk_shear_key.setChecked(self.params.has_shear_key)
        
        grout_layout.addRow("Grout Pad Thickness [mm]:", self.edit_grout)
        grout_layout.addRow(self.chk_shear_key)
        self.tab_widget.addTab(grout_tab, "Grout & Foundation")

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

    def _save_to_params(self) -> ColumnShoeParams:
        try:
            self.params.shoe_model = self.combo_model.currentText()
            self.params.recess_width = float(self.edit_rec_w.text())
            self.params.recess_depth = float(self.edit_rec_d.text())
            self.params.recess_height = float(self.edit_rec_h.text())
            self.params.base_plate_thick = float(self.edit_plate_thk.text())
            self.params.bolt_diameter = float(self.edit_bolt_dia.text())
            self.params.anchor_embedment = float(self.edit_embed.text())
            self.params.anchor_grade = self.combo_grade.currentText()
            self.params.grout_thickness = float(self.edit_grout.text())
            self.params.has_shear_key = self.chk_shear_key.isChecked()
        except ValueError:
            pass
        return self.params

    def accept(self):
        self._save_to_params()
        super().accept()
