from typing import Dict, Any, Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QPushButton, QComboBox, QFormLayout, QSpinBox, QDoubleSpinBox
)
from PySide6.QtCore import Qt

class TransformDialog(QDialog):
    def __init__(self, parent=None, undo_redo_manager=None, selected_object: Optional[Dict[str, Any]] = None):
        super().__init__(parent)
        self.undo_redo_manager = undo_redo_manager
        self.selected_object = selected_object
        
        self.setWindowTitle("Transform Object")
        self.setMinimumWidth(300)
        
        self.layout = QVBoxLayout(self)
        
        self.form_layout = QFormLayout()
        
        self.transform_type = QComboBox()
        self.transform_type.addItems(["Move", "Copy", "Linear Array", "Rotate", "Mirror"])
        self.transform_type.currentTextChanged.connect(self._on_type_changed)
        self.form_layout.addRow("Operation:", self.transform_type)
        
        self.offset_x = QDoubleSpinBox()
        self.offset_x.setRange(-100000, 100000)
        self.offset_x.setDecimals(1)
        self.offset_x.setSuffix(" mm")
        self.form_layout.addRow("Offset X:", self.offset_x)
        
        self.offset_y = QDoubleSpinBox()
        self.offset_y.setRange(-100000, 100000)
        self.offset_y.setDecimals(1)
        self.offset_y.setSuffix(" mm")
        self.form_layout.addRow("Offset Y:", self.offset_y)
        
        self.offset_z = QDoubleSpinBox()
        self.offset_z.setRange(-100000, 100000)
        self.offset_z.setDecimals(1)
        self.offset_z.setSuffix(" mm")
        self.form_layout.addRow("Offset Z:", self.offset_z)
        
        self.num_copies = QSpinBox()
        self.num_copies.setRange(1, 100)
        self.num_copies.setValue(1)
        self.form_layout.addRow("Copies:", self.num_copies)
        
        self.rotation_angle = QDoubleSpinBox()
        self.rotation_angle.setRange(-360, 360)
        self.rotation_angle.setSuffix(" deg")
        self.form_layout.addRow("Angle:", self.rotation_angle)
        
        self.layout.addLayout(self.form_layout)
        
        self.button_box = QHBoxLayout()
        self.apply_btn = QPushButton("Apply")
        self.apply_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        
        self.button_box.addWidget(self.apply_btn)
        self.button_box.addWidget(self.cancel_btn)
        self.layout.addLayout(self.button_box)
        
        self._on_type_changed(self.transform_type.currentText())
        
    def _on_type_changed(self, text: str):
        if text in ["Move", "Copy"]:
            self.num_copies.hide()
            self.form_layout.labelForField(self.num_copies).hide()
            self.rotation_angle.hide()
            self.form_layout.labelForField(self.rotation_angle).hide()
            self.offset_x.show()
            self.form_layout.labelForField(self.offset_x).show()
            self.offset_y.show()
            self.form_layout.labelForField(self.offset_y).show()
            self.offset_z.show()
            self.form_layout.labelForField(self.offset_z).show()
        elif text == "Linear Array":
            self.num_copies.show()
            self.form_layout.labelForField(self.num_copies).show()
            self.rotation_angle.hide()
            self.form_layout.labelForField(self.rotation_angle).hide()
            self.offset_x.show()
            self.form_layout.labelForField(self.offset_x).show()
            self.offset_y.show()
            self.form_layout.labelForField(self.offset_y).show()
            self.offset_z.show()
            self.form_layout.labelForField(self.offset_z).show()
        elif text == "Rotate":
            self.num_copies.hide()
            self.form_layout.labelForField(self.num_copies).hide()
            self.rotation_angle.show()
            self.form_layout.labelForField(self.rotation_angle).show()
            self.offset_x.hide()
            self.form_layout.labelForField(self.offset_x).hide()
            self.offset_y.hide()
            self.form_layout.labelForField(self.offset_y).hide()
            self.offset_z.hide()
            self.form_layout.labelForField(self.offset_z).hide()
        elif text == "Mirror":
            self.num_copies.hide()
            self.form_layout.labelForField(self.num_copies).hide()
            self.rotation_angle.hide()
            self.form_layout.labelForField(self.rotation_angle).hide()
            self.offset_x.hide()
            self.form_layout.labelForField(self.offset_x).hide()
            self.offset_y.hide()
            self.form_layout.labelForField(self.offset_y).hide()
            self.offset_z.hide()
            self.form_layout.labelForField(self.offset_z).hide()

    def get_transform_data(self) -> Dict[str, Any]:
        return {
            "type": self.transform_type.currentText(),
            "offset_x": self.offset_x.value(),
            "offset_y": self.offset_y.value(),
            "offset_z": self.offset_z.value(),
            "copies": self.num_copies.value(),
            "angle": self.rotation_angle.value()
        }
