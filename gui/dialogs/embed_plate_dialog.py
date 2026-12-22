"""gui/dialogs/embed_plate_dialog.py
Tekla Structures 2022 Embedded Steel Plate (Macro 100) Property Dialog.
Strictly adheres to Zero-Emoji Policy.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QComboBox, QCheckBox, QPushButton,
    QFormLayout
)
from typing import Optional

from core.embed_engine import EmbedPlateParams, embed_plate_engine

class EmbedPlateDialog(QDialog):
    """Tekla Structures 2022 Embedded Steel Plate (100) Dialog."""

    def __init__(self, parent=None, params: Optional[EmbedPlateParams] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures - Embedded Plate (100)")
        self.resize(500, 440)
        self.params = params or EmbedPlateParams()
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        # Tab 1: Plate Dimensions
        plate_tab = QWidget()
        plate_layout = QFormLayout(plate_tab)
        
        self.edit_w = QLineEdit(str(self.params.plate_width))
        self.edit_l = QLineEdit(str(self.params.plate_length))
        self.edit_t = QLineEdit(str(self.params.plate_thickness))
        self.combo_grade = QComboBox()
        self.combo_grade.addItems(["S235JR", "S275JR", "S355JR", "A36", "Grade 50"])
        self.combo_grade.setCurrentText(self.params.steel_grade)
        self.combo_finish = QComboBox()
        self.combo_finish.addItems(["MILL_FINISH", "HOT_DIP_GALVANIZED", "PRIMER_PAINTED", "STAINLESS"])
        self.combo_finish.setCurrentText(self.params.finish)

        plate_layout.addRow("Plate Width (X) [mm]:", self.edit_w)
        plate_layout.addRow("Plate Length (Y) [mm]:", self.edit_l)
        plate_layout.addRow("Plate Thickness (Z) [mm]:", self.edit_t)
        plate_layout.addRow("Steel Grade:", self.combo_grade)
        plate_layout.addRow("Surface Finish:", self.combo_finish)
        self.tab_widget.addTab(plate_tab, "Plate Dimensions")

        # Tab 2: Anchor Studs / Rebars
        anchor_tab = QWidget()
        anchor_layout = QFormLayout(anchor_tab)
        
        self.combo_type = QComboBox()
        self.combo_type.addItems(["HEADED_STUDS", "REBAR_TAILS"])
        self.combo_type.setCurrentText(self.params.anchor_type)
        self.edit_dia = QLineEdit(str(self.params.stud_diameter))
        self.edit_len = QLineEdit(str(self.params.stud_length))
        self.edit_nx = QLineEdit(str(self.params.grid_count_x))
        self.edit_ny = QLineEdit(str(self.params.grid_count_y))
        self.edit_sx = QLineEdit(str(self.params.spacing_x))
        self.edit_sy = QLineEdit(str(self.params.spacing_y))

        anchor_layout.addRow("Anchor Type:", self.combo_type)
        anchor_layout.addRow("Stud / Rebar Diameter [mm]:", self.edit_dia)
        anchor_layout.addRow("Stud / Rebar Length [mm]:", self.edit_len)
        anchor_layout.addRow("Rows in X:", self.edit_nx)
        anchor_layout.addRow("Rows in Y:", self.edit_ny)
        anchor_layout.addRow("Spacing in X [mm]:", self.edit_sx)
        anchor_layout.addRow("Spacing in Y [mm]:", self.edit_sy)
        self.tab_widget.addTab(anchor_tab, "Anchor Grid")

        # Tab 3: Corner Detailing
        corner_tab = QWidget()
        corner_layout = QFormLayout(corner_tab)
        
        self.chk_snip = QCheckBox("Cut Corner Snips (45 deg)")
        self.chk_snip.setChecked(self.params.has_corner_snip)
        self.edit_snip = QLineEdit(str(self.params.corner_snip))

        corner_layout.addRow(self.chk_snip)
        corner_layout.addRow("Snip Size [mm]:", self.edit_snip)
        self.tab_widget.addTab(corner_tab, "Corner Detailing")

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

    def _save_to_params(self) -> EmbedPlateParams:
        try:
            self.params.plate_width = float(self.edit_w.text())
            self.params.plate_length = float(self.edit_l.text())
            self.params.plate_thickness = float(self.edit_t.text())
            self.params.steel_grade = self.combo_grade.currentText()
            self.params.finish = self.combo_finish.currentText()
            
            self.params.anchor_type = self.combo_type.currentText()
            self.params.stud_diameter = float(self.edit_dia.text())
            self.params.stud_length = float(self.edit_len.text())
            self.params.grid_count_x = int(self.edit_nx.text())
            self.params.grid_count_y = int(self.edit_ny.text())
            self.params.spacing_x = float(self.edit_sx.text())
            self.params.spacing_y = float(self.edit_sy.text())
            
            self.params.has_corner_snip = self.chk_snip.isChecked()
            self.params.corner_snip = float(self.edit_snip.text())
        except ValueError:
            pass
        return self.params

    def accept(self):
        self._save_to_params()
        super().accept()
