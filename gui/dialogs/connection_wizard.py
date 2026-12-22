import sys
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QComboBox, QSpinBox, 
    QLabel, QDoubleSpinBox, QGroupBox, QFormLayout, 
    QDialogButtonBox
)
from PySide6.QtCore import Qt

class ConnectionWizardDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Connection Wizard")
        self.resize(400, 500)
        
        layout = QVBoxLayout(self)
        
        # Connection Type
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Connection Type:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["Baseplate", "Moment Endplate", "Shear Tab", "Clip Angle", "Gusset Plate"])
        type_layout.addWidget(self.type_combo)
        layout.addLayout(type_layout)
        
        # Inputs Group
        inputs_group = QGroupBox("Parameters")
        inputs_layout = QFormLayout(inputs_group)
        
        self.plate_thickness = QSpinBox()
        self.plate_thickness.setRange(8, 50)
        self.plate_thickness.setSuffix(" mm")
        inputs_layout.addRow("Plate Thickness:", self.plate_thickness)
        
        self.bolt_diameter = QComboBox()
        self.bolt_diameter.addItems(["M16", "M20", "M24", "M30"])
        inputs_layout.addRow("Bolt Diameter:", self.bolt_diameter)
        
        self.bolt_count = QSpinBox()
        self.bolt_count.setRange(2, 20)
        inputs_layout.addRow("Bolt Count:", self.bolt_count)
        
        self.bolt_spacing = QDoubleSpinBox()
        self.bolt_spacing.setRange(30.0, 200.0)
        self.bolt_spacing.setSuffix(" mm")
        inputs_layout.addRow("Bolt Spacing:", self.bolt_spacing)
        
        self.weld_size = QDoubleSpinBox()
        self.weld_size.setRange(3.0, 25.0)
        self.weld_size.setSuffix(" mm")
        inputs_layout.addRow("Weld Size:", self.weld_size)
        
        layout.addWidget(inputs_group)
        
        # Live Preview Readout
        preview_group = QGroupBox("AISC Capacity Live Preview")
        preview_layout = QFormLayout(preview_group)
        
        self.lbl_bearing = QLabel("0.0 kN")
        self.lbl_moment = QLabel("0.0 kNm")
        self.lbl_block_shear = QLabel("0.0 kN")
        
        preview_layout.addRow("Bearing Capacity:", self.lbl_bearing)
        preview_layout.addRow("Moment Capacity:", self.lbl_moment)
        preview_layout.addRow("Block Shear:", self.lbl_block_shear)
        
        layout.addWidget(preview_group)
        
        # Buttons
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)
        
        # Connect signals for live preview
        self.plate_thickness.valueChanged.connect(self._update_preview)
        self.bolt_diameter.currentTextChanged.connect(self._update_preview)
        self.bolt_count.valueChanged.connect(self._update_preview)
        self.bolt_spacing.valueChanged.connect(self._update_preview)
        self.type_combo.currentTextChanged.connect(self._update_preview)
        
        self._update_preview()
        
    def _update_preview(self):
        # Mock calculations for AISC Capacity
        t = self.plate_thickness.value()
        count = self.bolt_count.value()
        dia_str = self.bolt_diameter.currentText()
        dia = int(dia_str[1:]) if dia_str.startswith("M") else 20
        spacing = self.bolt_spacing.value()
        
        bearing = t * dia * count * 0.4
        moment = (count / 2) * spacing * t * 0.05
        block_shear = (t * spacing * 0.6 + t * dia * 0.3) * count * 0.5
        
        self.lbl_bearing.setText(f"{bearing:.1f} kN")
        self.lbl_moment.setText(f"{moment:.1f} kNm")
        self.lbl_block_shear.setText(f"{block_shear:.1f} kN")

    def get_connection_data(self):
        return {
            "type": self.type_combo.currentText(),
            "plate_thickness_mm": self.plate_thickness.value(),
            "bolt_diameter": self.bolt_diameter.currentText(),
            "bolt_count": self.bolt_count.value(),
            "bolt_spacing_mm": self.bolt_spacing.value(),
            "weld_size_mm": self.weld_size.value(),
            "capacity": {
                "bearing_kN": float(self.lbl_bearing.text().split()[0]),
                "moment_kNm": float(self.lbl_moment.text().split()[0]),
                "block_shear_kN": float(self.lbl_block_shear.text().split()[0])
            }
        }
