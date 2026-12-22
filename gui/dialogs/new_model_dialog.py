"""
gui/dialogs/new_model_dialog.py

Tekla Structures 2022/2023 Native Model Creation Dialog.
Prompts for model name, parent save directory, detailing template, and user mode.
Generates an authentic on-disk Tekla Structures model directory containing:
- <ModelName>.db1 (Native database with serialized schema)
- <ModelName>.ifc (Tekla-compatible IFC4 file)
- TeklaStructuresModel.xml
- options.ini
- save_history.log
- Subdirectories: attributes, drawings, Analysis, DataStorage
"""

from __future__ import annotations
from core.paths import ws_path
import os
from pathlib import Path
from typing import Optional, List, Dict, Any

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QFileDialog, QFrame, QMessageBox,
    QGroupBox, QGridLayout
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt

from export.tekla_model_writer import TeklaModelWriter


class NewModelDialog(QDialog):
    """
    Dialog for creating an authentic Tekla Structures model folder on disk.
    """

    DEFAULT_PARENT_DIRS = [
        str(ws_path(r"ModelsFromEngineers")),
        r"C:\TeklaStructuresModels",
        os.path.expanduser(r"~\Documents\TeklaStructuresModels")
    ]

    def __init__(self, parent: Optional[QDialog] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("New Model - Tekla Structures Parity")
        self.resize(520, 340)
        self.setMinimumSize(480, 300)
        self.created_model_path: Optional[str] = None

        self._setup_ui()
        self._apply_styles()

    def _get_default_save_dir(self) -> str:
        for p in self.DEFAULT_PARENT_DIRS:
            if os.path.exists(p):
                return p
        default_dir = self.DEFAULT_PARENT_DIRS[-1]
        try:
            os.makedirs(default_dir, exist_ok=True)
            return default_dir
        except Exception:
            return os.path.expanduser("~")

    def _get_next_model_name(self, base_dir: str) -> str:
        base_name = "New_Model"
        idx = 1
        while os.path.exists(os.path.join(base_dir, f"{base_name}_{idx}")):
            idx += 1
        return f"{base_name}_{idx}"

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        # Header Title
        title_label = QLabel("Create New Tekla Structures Model")
        title_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        layout.addWidget(title_label)

        sub_label = QLabel("Initializes a native Tekla model folder with .db1 database, XML metadata, and 3D grid.")
        sub_label.setStyleSheet("color: #64748b; font-size: 11px;")
        sub_label.setWordWrap(True)
        layout.addWidget(sub_label)

        # Form Container
        form_group = QGroupBox("Model Configuration")
        form_layout = QGridLayout(form_group)
        form_layout.setContentsMargins(12, 14, 12, 14)
        form_layout.setSpacing(10)

        # 1. Model Name
        lbl_name = QLabel("Model Name:")
        lbl_name.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        self.txt_model_name = QLineEdit()
        save_dir = self._get_default_save_dir()
        self.txt_model_name.setText(self._get_next_model_name(save_dir))
        form_layout.addWidget(lbl_name, 0, 0)
        form_layout.addWidget(self.txt_model_name, 0, 1, 1, 2)

        # 2. Save In Directory
        lbl_dir = QLabel("Save In:")
        lbl_dir.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        self.txt_save_dir = QLineEdit()
        self.txt_save_dir.setText(save_dir)
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self._browse_directory)
        form_layout.addWidget(lbl_dir, 1, 0)
        form_layout.addWidget(self.txt_save_dir, 1, 1)
        form_layout.addWidget(btn_browse, 1, 2)

        # 3. Template Selection
        lbl_template = QLabel("Template:")
        lbl_template.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        self.cmb_template = QComboBox()
        self.cmb_template.addItems([
            "Steel Detailing (Default 3D Grid)",
            "Precast Concrete Detailing",
            "Blank Model"
        ])
        form_layout.addWidget(lbl_template, 2, 0)
        form_layout.addWidget(self.cmb_template, 2, 1, 1, 2)

        # 4. Model Type
        lbl_type = QLabel("Model Type:")
        lbl_type.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        self.cmb_type = QComboBox()
        self.cmb_type.addItems(["Single-user", "Multi-user"])
        form_layout.addWidget(lbl_type, 3, 0)
        form_layout.addWidget(self.cmb_type, 3, 1, 1, 2)

        layout.addWidget(form_group)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_create = QPushButton("Create Model")
        self.btn_create.setDefault(True)
        self.btn_create.clicked.connect(self._create_model)
        btn_layout.addWidget(self.btn_create)

        layout.addLayout(btn_layout)

    def _browse_directory(self) -> None:
        curr_dir = self.txt_save_dir.text()
        chosen = QFileDialog.getExistingDirectory(self, "Select Parent Folder for Tekla Model", curr_dir)
        if chosen:
            self.txt_save_dir.setText(chosen)

    def _create_model(self) -> None:
        model_name = self.txt_model_name.text().strip()
        save_dir = self.txt_save_dir.text().strip()

        if not model_name:
            QMessageBox.warning(self, "Invalid Name", "Please enter a valid model name.")
            return

        if not save_dir or not os.path.exists(save_dir):
            try:
                os.makedirs(save_dir, exist_ok=True)
            except Exception as ex:
                QMessageBox.critical(self, "Directory Error", f"Could not create directory:\n{ex}")
                return

        target_model_dir = os.path.join(save_dir, model_name)
        if os.path.exists(target_model_dir):
            reply = QMessageBox.question(
                self,
                "Model Exists",
                f"A model folder named '{model_name}' already exists in:\n{save_dir}\n\nDo you want to overwrite it?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        template_choice = self.cmb_template.currentText()
        try:
            db1_path = self.create_tekla_model(
                model_name=model_name,
                parent_dir=save_dir,
                template=template_choice
            )
            self.created_model_path = db1_path
            self.accept()
        except Exception as ex:
            QMessageBox.critical(self, "Model Creation Error", f"Failed to create Tekla model:\n{ex}")

    @classmethod
    def create_tekla_model(
        cls,
        model_name: str,
        parent_dir: str,
        template: str = "Steel Detailing (Default 3D Grid)",
        designer: str = "NexTructures Engine",
        user_mode: str = "Single-user"
    ) -> str:
        """
        Static helper to create an on-disk Tekla Structures model directory and initial .db1 database.
        Returns the absolute path to the generated <ModelName>.db1 file.
        """
        model_dir = Path(parent_dir) / model_name
        model_dir.mkdir(parents=True, exist_ok=True)

        initial_objects: List[Dict[str, Any]] = []
        grids: List[Dict[str, Any]] = []

        if "Steel Detailing" in template or "Default 3D Grid" in template or "Precast" in template:
            # Generate standard Tekla 3D Grid lines (1-4, A-C, +0.000 to +7.200)
            x_coords = [0.0, 6000.0, 12000.0, 18000.0]
            x_labels = ["1", "2", "3", "4"]
            for idx, (xc, xl) in enumerate(zip(x_coords, x_labels)):
                grids.append({
                    "id": idx + 1,
                    "label": xl,
                    "direction": "X",
                    "coord": xc,
                    "ext_min": -2000.0,
                    "ext_max": 14000.0
                })

            y_coords = [0.0, 6000.0, 12000.0]
            y_labels = ["A", "B", "C"]
            for idx, (yc, yl) in enumerate(zip(y_coords, y_labels)):
                grids.append({
                    "id": len(grids) + 1,
                    "label": yl,
                    "direction": "Y",
                    "coord": yc,
                    "ext_min": -2000.0,
                    "ext_max": 20000.0
                })

            z_coords = [0.0, 3600.0, 7200.0]
            z_labels = ["+0.000", "+3.600", "+7.200"]
            for idx, (zc, zl) in enumerate(zip(z_coords, z_labels)):
                grids.append({
                    "id": len(grids) + 1,
                    "label": zl,
                    "direction": "Z",
                    "coord": zc,
                    "ext_min": -2000.0,
                    "ext_max": 20000.0
                })

        writer = TeklaModelWriter()
        writer.write_tekla_model_folder(
            str(model_dir),
            scene_objects=initial_objects,
            model_name=model_name,
            designer=designer,
            grid_system=grids
        )

        db1_path = model_dir / f"{model_name}.db1"
        return str(db1_path.resolve())

    def _apply_styles(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #f8fafc;
                color: #0f172a;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 14px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
                color: #0284c7;
            }
            QLineEdit, QComboBox {
                background-color: #ffffff;
                color: #0f172a;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                padding: 6px 8px;
                font-size: 11px;
            }
            QLineEdit:focus, QComboBox:focus {
                border-color: #0284c7;
            }
            QPushButton {
                background-color: #f1f5f9;
                color: #0f172a;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                padding: 6px 14px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #e2e8f0;
                border-color: #94a3b8;
            }
            QPushButton:default {
                background-color: #0284c7;
                color: #ffffff;
                border-color: #0284c7;
            }
            QPushButton:default:hover {
                background-color: #0369a1;
                border-color: #0369a1;
            }
        """)
