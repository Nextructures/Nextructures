"""gui/dialogs/cast_unit_drawing_dialog.py
Tekla Structures 2022 Cast Unit Drawing (Type C) Properties Dialog.
Strictly adheres to Zero-Emoji Policy.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QComboBox, QCheckBox, QPushButton,
    QFormLayout
)
from typing import Optional

from core.cast_unit_drawing_engine import CastUnitDrawingSettings, cast_unit_drawing_engine

class CastUnitDrawingDialog(QDialog):
    """Tekla Structures 2022 Cast Unit Drawing Properties Dialog."""

    def __init__(self, parent=None, settings: Optional[CastUnitDrawingSettings] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures - Cast Unit Drawing Properties (C)")
        self.resize(500, 420)
        self.settings = settings or CastUnitDrawingSettings()
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        # Tab 1: Views
        views_tab = QWidget()
        views_layout = QFormLayout(views_tab)
        
        self.chk_front = QCheckBox("Front View (Elevation XZ)")
        self.chk_front.setChecked(self.settings.include_front_view)
        self.chk_top = QCheckBox("Top View (Plan XY)")
        self.chk_top.setChecked(self.settings.include_top_view)
        self.chk_bot = QCheckBox("Bottom View (Underside)")
        self.chk_bot.setChecked(self.settings.include_bottom_view)
        
        views_layout.addRow(self.chk_front)
        views_layout.addRow(self.chk_top)
        views_layout.addRow(self.chk_bot)
        self.tab_widget.addTab(views_tab, "Views & Projections")

        # Tab 2: Dimension Rules
        dim_tab = QWidget()
        dim_layout = QFormLayout(dim_tab)
        
        self.chk_outer = QCheckBox("Outer Overall Bounding Dimensions")
        self.chk_outer.setChecked(self.settings.dimension_outer_bounds)
        self.chk_recess = QCheckBox("Recesses & Edge Snips Dimensions")
        self.chk_recess.setChecked(self.settings.dimension_recesses)
        self.chk_embeds = QCheckBox("Embedded Plates & Shoe Hardware Dimensions")
        self.chk_embeds.setChecked(self.settings.dimension_embeds)
        self.chk_rebars = QCheckBox("Rebar Cage Clearance Dimensions")
        self.chk_rebars.setChecked(self.settings.dimension_rebars)
        
        dim_layout.addRow(self.chk_outer)
        dim_layout.addRow(self.chk_recess)
        dim_layout.addRow(self.chk_embeds)
        dim_layout.addRow(self.chk_rebars)
        self.tab_widget.addTab(dim_tab, "Dimension Rules")

        # Tab 3: Sheet & Scale
        sheet_tab = QWidget()
        sheet_layout = QFormLayout(sheet_tab)
        
        self.combo_sheet = QComboBox()
        self.combo_sheet.addItems(["A1", "A2", "A3", "A4"])
        self.combo_sheet.setCurrentText(self.settings.sheet_size)
        self.combo_scale = QComboBox()
        self.combo_scale.addItems(["1:10", "1:20", "1:25", "1:50", "1:100"])
        self.combo_scale.setCurrentText(self.settings.drawing_scale)
        
        sheet_layout.addRow("Drawing Sheet Size:", self.combo_sheet)
        sheet_layout.addRow("View Scale:", self.combo_scale)
        self.tab_widget.addTab(sheet_tab, "Sheet & Scale")

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_modify = QPushButton("Modify")
        self.btn_apply = QPushButton("Apply")
        self.btn_ok = QPushButton("OK")
        self.btn_cancel = QPushButton("Cancel")
        
        self.btn_modify.clicked.connect(self._save_to_settings)
        self.btn_apply.clicked.connect(self._save_to_settings)
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        
        btn_layout.addWidget(self.btn_modify)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_layout)

    def _save_to_settings(self) -> CastUnitDrawingSettings:
        self.settings.include_front_view = self.chk_front.isChecked()
        self.settings.include_top_view = self.chk_top.isChecked()
        self.settings.include_bottom_view = self.chk_bot.isChecked()
        self.settings.dimension_outer_bounds = self.chk_outer.isChecked()
        self.settings.dimension_recesses = self.chk_recess.isChecked()
        self.settings.dimension_embeds = self.chk_embeds.isChecked()
        self.settings.dimension_rebars = self.chk_rebars.isChecked()
        self.settings.sheet_size = self.combo_sheet.currentText()
        self.settings.drawing_scale = self.combo_scale.currentText()
        return self.settings

    def accept(self):
        self._save_to_settings()
        super().accept()
