import sys
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QComboBox, QSpinBox, 
    QLabel, QDoubleSpinBox, QGroupBox, QFormLayout, 
    QDialogButtonBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QPushButton, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor

from core.reinforcement import (
    generate_column_rebar_cage,
    generate_beam_rebar_cage,
    generate_footing_rebar_mat,
    format_bbs_table
)

class RebarDialog(QDialog):
    """
    Tekla Structures 2022 Reinforced Concrete & Bar Bending Schedule (BBS) Generator.
    Supports parametric reinforcement cages for Columns, Beams, and Footings with
    live BS 8666 / ACI 315 cut lengths, bar marks, shape codes, and total weights.
    """
    def __init__(self, parent=None, viewport=None):
        super().__init__(parent)
        self.viewport = viewport
        self.setWindowTitle("Tekla Concrete Rebar & BBS Generator")
        self.resize(620, 680)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e293b;
                color: #f1f5f9;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 14px;
                font-weight: bold;
                color: #38bdf8;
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
            QComboBox, QSpinBox, QDoubleSpinBox {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f1f5f9;
                padding: 4px 8px;
                min-height: 24px;
                font-size: 12px;
            }
            QComboBox:focus, QSpinBox:focus {
                border: 1px solid #0284c7;
            }
            QTableWidget {
                background-color: #0f172a;
                border: 1px solid #334155;
                gridline-color: #1e293b;
                color: #f1f5f9;
                font-size: 11px;
            }
            QHeaderView::section {
                background-color: #1e293b;
                color: #94a3b8;
                padding: 5px;
                border: 1px solid #334155;
                font-weight: 600;
            }
            QPushButton {
                background-color: #0284c7;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 14px;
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
        
        self.current_cage_data = None
        self.total_weight_kg = 0.0
        
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # 1. Target Member & Geometry Group
        geom_group = QGroupBox("Target Concrete Member & Dimensions")
        geom_layout = QFormLayout(geom_group)
        geom_layout.setSpacing(8)
        
        self.member_type = QComboBox()
        self.member_type.addItems(["Concrete Column", "Concrete Beam", "Pad Footing"])
        geom_layout.addRow("Member Type:", self.member_type)
        
        dim_box = QHBoxLayout()
        self.dim_w_label = QLabel("Width:")
        self.dim_w = QSpinBox()
        self.dim_w.setRange(100, 10000)
        self.dim_w.setValue(400)
        self.dim_w.setSuffix(" mm")
        
        self.dim_d_label = QLabel("Depth:")
        self.dim_d = QSpinBox()
        self.dim_d.setRange(100, 10000)
        self.dim_d.setValue(400)
        self.dim_d.setSuffix(" mm")
        
        self.dim_h_label = QLabel("Height:")
        self.dim_h = QSpinBox()
        self.dim_h.setRange(100, 50000)
        self.dim_h.setValue(3000)
        self.dim_h.setSuffix(" mm")
        
        dim_box.addWidget(self.dim_w_label)
        dim_box.addWidget(self.dim_w)
        dim_box.addWidget(self.dim_d_label)
        dim_box.addWidget(self.dim_d)
        dim_box.addWidget(self.dim_h_label)
        dim_box.addWidget(self.dim_h)
        geom_layout.addRow("Dimensions:", dim_box)
        layout.addWidget(geom_group)
        
        # 2. Rebar Parameters Group
        inputs_group = QGroupBox("Rebar Detailing Parameters")
        inputs_layout = QFormLayout(inputs_group)
        inputs_layout.setSpacing(8)
        
        self.main_rebar_size = QComboBox()
        self.main_rebar_size.addItems(["16M", "20M", "25M", "32M", "12M", "#4", "#5", "#6", "#7", "#8"])
        inputs_layout.addRow("Main Rebar Size:", self.main_rebar_size)
        
        self.stirrup_size = QComboBox()
        self.stirrup_size.addItems(["10M", "12M", "#3", "#4"])
        inputs_layout.addRow("Stirrup / Mat Size:", self.stirrup_size)
        
        self.concrete_cover = QSpinBox()
        self.concrete_cover.setRange(10, 150)
        self.concrete_cover.setValue(40)
        self.concrete_cover.setSuffix(" mm")
        inputs_layout.addRow("Concrete Cover:", self.concrete_cover)
        
        self.stirrup_spacing = QSpinBox()
        self.stirrup_spacing.setRange(50, 500)
        self.stirrup_spacing.setValue(200)
        self.stirrup_spacing.setSuffix(" mm")
        inputs_layout.addRow("Stirrup / Mesh Pitch:", self.stirrup_spacing)
        
        self.hook_angle = QComboBox()
        self.hook_angle.addItems(["135\u00b0 (Seismic)", "90\u00b0 (Standard)", "180\u00b0 (Hook)"])
        inputs_layout.addRow("Stirrup Hook Angle:", self.hook_angle)
        
        self.lap_splice = QSpinBox()
        self.lap_splice.setRange(100, 3000)
        self.lap_splice.setValue(600)
        self.lap_splice.setSuffix(" mm")
        inputs_layout.addRow("Tension Lap Splice:", self.lap_splice)
        
        layout.addWidget(inputs_group)
        
        # 3. BBS Summary Group
        summary_group = QGroupBox("BS 8666 / ACI 315 Bar Bending Schedule (BBS)")
        summary_layout = QVBoxLayout(summary_group)
        summary_layout.setSpacing(6)
        
        self.bbs_table = QTableWidget(0, 6)
        self.bbs_table.setHorizontalHeaderLabels([
            "Bar Mark", "Type/Size", "No.", "Shape Code", "Length (mm)", "Weight (kg)"
        ])
        self.bbs_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        summary_layout.addWidget(self.bbs_table)
        
        self.summary_label = QLabel("Total Rebar Weight: 0.0 kg | Total Cut Length: 0.0 m")
        self.summary_label.setStyleSheet("color: #38bdf8; font-weight: bold; font-size: 12px; margin-top: 4px;")
        summary_layout.addWidget(self.summary_label)
        
        layout.addWidget(summary_group)
        
        # 4. Action Buttons
        btn_layout = QHBoxLayout()
        
        self.btn_apply = QPushButton("Apply to Selected Concrete Member")
        self.btn_apply.setStyleSheet("background-color: #ea580c; color: white;")
        self.btn_apply.clicked.connect(self._apply_to_selected_member)
        btn_layout.addWidget(self.btn_apply)
        
        btn_layout.addStretch()
        
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        btn_layout.addWidget(self.button_box)
        
        layout.addLayout(btn_layout)
        
        # Signals
        self.member_type.currentTextChanged.connect(self._on_member_type_changed)
        self.dim_w.valueChanged.connect(self._update_bbs)
        self.dim_d.valueChanged.connect(self._update_bbs)
        self.dim_h.valueChanged.connect(self._update_bbs)
        self.main_rebar_size.currentTextChanged.connect(self._update_bbs)
        self.stirrup_size.currentTextChanged.connect(self._update_bbs)
        self.concrete_cover.valueChanged.connect(self._update_bbs)
        self.stirrup_spacing.valueChanged.connect(self._update_bbs)
        self.hook_angle.currentTextChanged.connect(self._update_bbs)
        self.lap_splice.valueChanged.connect(self._update_bbs)
        
        self._update_bbs()

    def _on_member_type_changed(self, text: str):
        if "Column" in text:
            self.dim_w_label.setText("Width:")
            self.dim_d_label.setText("Depth:")
            self.dim_h_label.setText("Height:")
            self.dim_w.setValue(400)
            self.dim_d.setValue(400)
            self.dim_h.setValue(3000)
        elif "Beam" in text:
            self.dim_w_label.setText("Width:")
            self.dim_d_label.setText("Depth:")
            self.dim_h_label.setText("Length:")
            self.dim_w.setValue(300)
            self.dim_d.setValue(600)
            self.dim_h.setValue(6000)
        elif "Footing" in text:
            self.dim_w_label.setText("Length:")
            self.dim_d_label.setText("Width:")
            self.dim_h_label.setText("Depth:")
            self.dim_w.setValue(1500)
            self.dim_d.setValue(1500)
            self.dim_h.setValue(500)
        self._update_bbs()

    def _parse_diameter(self, text: str) -> float:
        cleaned = text.replace("M", "").replace("#", "").strip()
        try:
            val = float(cleaned)
            # If standard US imperial rebar size (#3 to #8), convert roughly to mm
            if "#" in text:
                return round(val * 3.175, 1)
            return val
        except ValueError:
            return 16.0

    def _update_bbs(self):
        m_type = self.member_type.currentText()
        w = float(self.dim_w.value())
        d = float(self.dim_d.value())
        h = float(self.dim_h.value())
        cover = float(self.concrete_cover.value())
        spacing = float(self.stirrup_spacing.value())
        
        main_dia = self._parse_diameter(self.main_rebar_size.currentText())
        stirrup_dia = self._parse_diameter(self.stirrup_size.currentText())
        
        if "Column" in m_type:
            cage = generate_column_rebar_cage(
                col_obj={'dx': w, 'dy': d, 'dz': h, 'cx': 0.0, 'cy': 0.0, 'cz': h / 2.0},
                main_bar_size=self.main_rebar_size.currentText(),
                stirrup_size=self.stirrup_size.currentText(),
                cover=cover,
                spacing=spacing
            )
        elif "Beam" in m_type:
            cage = generate_beam_rebar_cage(
                beam_obj={'dx': h, 'dy': w, 'dz': d, 'cx': 0.0, 'cy': 0.0, 'cz': 0.0},
                top_bar_size=self.main_rebar_size.currentText(),
                bot_bar_size=self.main_rebar_size.currentText(),
                stirrup_size=self.stirrup_size.currentText(),
                cover=cover,
                spacing=spacing
            )
        else:
            cage = generate_footing_rebar_mat(
                footing_obj={'dx': w, 'dy': d, 'dz': h, 'cx': 0.0, 'cy': 0.0, 'cz': 0.0},
                bar_size=self.main_rebar_size.currentText(),
                cover=cover,
                spacing=spacing
            )
            
        self.current_cage_data = cage
        self.total_weight_kg = cage.get("total_weight_kg", 0.0)
        
        bbs_rows = cage.get("bbs_table", [])
        self.bbs_table.setRowCount(len(bbs_rows))
        
        total_len_m = 0.0
        for r_idx, row in enumerate(bbs_rows):
            self.bbs_table.setItem(r_idx, 0, QTableWidgetItem(str(row.get("bar_mark", f"0{r_idx+1}"))))
            self.bbs_table.setItem(r_idx, 1, QTableWidgetItem(str(row.get("size", self.main_rebar_size.currentText()))))
            self.bbs_table.setItem(r_idx, 2, QTableWidgetItem(str(row.get("count", 1))))
            self.bbs_table.setItem(r_idx, 3, QTableWidgetItem(str(row.get("shape_code", "00"))))
            
            l_mm = row.get("length_mm", 0.0)
            self.bbs_table.setItem(r_idx, 4, QTableWidgetItem(str(int(l_mm))))
            
            w_kg = row.get("total_weight_kg", 0.0)
            self.bbs_table.setItem(r_idx, 5, QTableWidgetItem(f"{w_kg:.2f}"))
            
            total_len_m += (l_mm * row.get("count", 1)) / 1000.0

        self.summary_label.setText(
            f"Total Rebar Weight: {self.total_weight_kg:.1f} kg | "
            f"Total Cut Length: {total_len_m:.1f} m"
        )

    def _apply_to_selected_member(self, show_dialog: bool = True):
        import os
        is_test = bool(os.environ.get("PYTEST_CURRENT_TEST"))
        should_show = show_dialog and not is_test

        if not self.viewport:
            if should_show:
                QMessageBox.information(self, "Rebar", "No active 3D viewport attached.")
            return

        sel_id = getattr(self.viewport, "selected_object_id", None)
        target_obj = None
        if sel_id is not None:
            target_obj = next((o for o in self.viewport.scene_objects if o.get("id") == sel_id), None)
            
        if not target_obj:
            # Fallback: look for the last concrete element
            for o in reversed(self.viewport.scene_objects):
                if "CONCRETE" in o.get("type", "") or "FOOTING" in o.get("type", "") or "SLAB" in o.get("type", ""):
                    target_obj = o
                    break
                    
        if not target_obj:
            if should_show:
                QMessageBox.warning(self, "No Concrete Member", "Please select a concrete column, beam, or footing first.")
            return
            
        target_obj["rebar_cage"] = self.current_cage_data
        self.viewport.update()
        if should_show:
            QMessageBox.information(
                self, "Rebar Applied", 
                f"Parametric rebar cage attached to {target_obj.get('name', 'Concrete Element')} (#{target_obj.get('id')}).\n"
                f"Total Weight: {self.total_weight_kg:.1f} kg."
            )

    def get_rebar_data(self):
        return {
            "member_type": self.member_type.currentText(),
            "main_rebar_size": self.main_rebar_size.currentText(),
            "stirrup_size": self.stirrup_size.currentText(),
            "concrete_cover_mm": self.concrete_cover.value(),
            "hook_angle": self.hook_angle.currentText(),
            "lap_splice_mm": self.lap_splice.value(),
            "total_weight_kg": self.total_weight_kg,
            "cage_data": self.current_cage_data,
            "bbs_summary": [
                {
                    "mark": self.bbs_table.item(row, 0).text() if self.bbs_table.item(row, 0) else "",
                    "size": self.bbs_table.item(row, 1).text() if self.bbs_table.item(row, 1) else "",
                    "count": int(self.bbs_table.item(row, 2).text()) if self.bbs_table.item(row, 2) else 1,
                    "shape": self.bbs_table.item(row, 3).text() if self.bbs_table.item(row, 3) else "00",
                    "length": int(self.bbs_table.item(row, 4).text()) if self.bbs_table.item(row, 4) else 0,
                    "weight_kg": float(self.bbs_table.item(row, 5).text()) if self.bbs_table.item(row, 5) else 0.0
                }
                for row in range(self.bbs_table.rowCount())
            ]
        }
