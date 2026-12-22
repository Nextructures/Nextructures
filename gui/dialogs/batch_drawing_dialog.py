"""
gui/dialogs/batch_drawing_dialog.py

Tekla-Standard 1-Click Multi-Drawing Batch Creation Dialog.
Allows structural detailers to select model elements, auto-map drawing templates (.tpl),
and generate fabrication assembly and single-part drawings in a single batch operation.
"""

from typing import Dict, List, Any, Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QComboBox,
    QLineEdit,
    QCheckBox,
    QProgressBar,
    QMessageBox,
    QWidget,
)

from drawings.drawing_template import DrawingTemplateManager, DrawingTemplate
from drawings.assembly_drawing import AssemblyDrawingEngine
from drawings.single_part_drawing import SinglePartDrawingEngine


class BatchDrawingDialog(QDialog):
    """
    1-Click Multi-Drawing Batch Creation Dialog.
    Maps drawing templates (.tpl) to structural model elements and generates shop drawing packages.
    """

    drawings_generated = Signal(dict)

    def __init__(self, scene_objects: Optional[List[Dict[str, Any]]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Multi-Drawing Batch Creation Engine -- OpenBIM / Tekla Detailing")
        self.resize(1050, 680)

        self.scene_objects = scene_objects or []
        self.template_manager = DrawingTemplateManager()
        self.assembly_engine = AssemblyDrawingEngine()
        self.single_part_engine = SinglePartDrawingEngine()

        self.generated_drawings: Dict[str, Dict[str, Any]] = {}
        self.row_widgets: List[Dict[str, Any]] = []

        self._setup_ui()
        self._populate_elements_table()

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #18191e;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QComboBox, QLineEdit {
                background-color: #22252e;
                color: #f1f5f9;
                border: 1px solid #333846;
                padding: 5px 8px;
                border-radius: 4px;
                font-size: 11px;
            }
            QTableWidget {
                background-color: #0f1015;
                color: #e2e8f0;
                gridline-color: #2d3139;
                border: 1px solid #2d3139;
                font-size: 11px;
            }
            QHeaderView::section {
                background-color: #1e2128;
                color: #38bdf8;
                padding: 6px;
                font-weight: bold;
                border: 1px solid #2d3139;
            }
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: 1px solid #38bdf8;
                padding: 6px 14px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
            QCheckBox {
                color: #cbd5e1;
                font-size: 11px;
            }
            QProgressBar {
                background-color: #22252e;
                color: #ffffff;
                border: 1px solid #333846;
                border-radius: 4px;
                text-align: center;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background-color: #059669;
                border-radius: 3px;
            }
        """)

        layout = QVBoxLayout(self)

        # Header Title
        lbl_title = QLabel("Tekla Multi-Drawing Batch Creation & Template Assignment")
        lbl_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #38bdf8; margin-bottom: 4px;")
        layout.addWidget(lbl_title)

        # Top Filter & Rule Assignment Bar
        top_bar = QHBoxLayout()

        top_bar.addWidget(QLabel("Type Filter:"))
        self.combo_type_filter = QComboBox()
        self.combo_type_filter.addItems(["All Elements", "Columns", "Beams", "Plates", "Braces"])
        self.combo_type_filter.currentIndexChanged.connect(self._apply_table_filters)
        top_bar.addWidget(self.combo_type_filter)

        top_bar.addWidget(QLabel("Search:"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search by Mark, Name, Profile...")
        self.search_edit.textChanged.connect(self._apply_table_filters)
        top_bar.addWidget(self.search_edit)

        btn_select_all = QPushButton("Select All")
        btn_select_all.clicked.connect(lambda: self._set_all_selected(True))
        top_bar.addWidget(btn_select_all)

        btn_deselect = QPushButton("Deselect All")
        btn_deselect.clicked.connect(lambda: self._set_all_selected(False))
        top_bar.addWidget(btn_deselect)

        btn_auto_map = QPushButton("Auto-Map Templates")
        btn_auto_map.setStyleSheet("background-color: #4338ca; border-color: #6366f1;")
        btn_auto_map.clicked.connect(self.auto_map_templates)
        top_bar.addWidget(btn_auto_map)

        layout.addLayout(top_bar)

        # Main Candidate Elements Table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Select", "ID", "Name", "Type", "Profile", "Length", "Assembly Mark", "Assigned Template (.tpl)"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)

        # Batch Options Bar
        opt_layout = QHBoxLayout()
        self.chk_gen_assembly = QCheckBox("Generate Assembly Drawings (A)")
        self.chk_gen_assembly.setChecked(True)
        opt_layout.addWidget(self.chk_gen_assembly)

        self.chk_gen_single = QCheckBox("Generate Single-Part Drawings (W)")
        self.chk_gen_single.setChecked(True)
        opt_layout.addWidget(self.chk_gen_single)

        self.chk_auto_number = QCheckBox("Auto-Number Drawing Sheets")
        self.chk_auto_number.setChecked(True)
        opt_layout.addWidget(self.chk_auto_number)

        opt_layout.addStretch()

        btn_apply_template_all = QPushButton("Apply Template to Selected...")
        btn_apply_template_all.clicked.connect(self._apply_template_to_selected)
        opt_layout.addWidget(btn_apply_template_all)
        layout.addLayout(opt_layout)

        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(18)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # Footer Action Bar
        footer = QHBoxLayout()
        self.lbl_status = QLabel("Ready -- Select elements and click Create Drawings.")
        self.lbl_status.setStyleSheet("color: #4ade80; font-weight: bold;")
        footer.addWidget(self.lbl_status)
        footer.addStretch()

        self.btn_create = QPushButton("Create Drawings")
        self.btn_create.setStyleSheet("background-color: #059669; border-color: #34d399; font-size: 12px; padding: 7px 18px;")
        self.btn_create.clicked.connect(self.create_drawings)
        footer.addWidget(self.btn_create)

        btn_cancel = QPushButton("Close")
        btn_cancel.clicked.connect(self.accept)
        footer.addWidget(btn_cancel)

        layout.addLayout(footer)

    def _populate_elements_table(self) -> None:
        """Populates candidate elements from scene objects."""
        elements = self.scene_objects
        if not elements:
            # Default standard elements for testing/fallback
            elements = [
                {"id": 101, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "dz": 4200.0},
                {"id": 102, "name": "COLUMN C2", "type": "COLUMN", "profile": "W14X82", "material": "A992", "dz": 4200.0},
                {"id": 201, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "dx": 6000.0},
                {"id": 202, "name": "BEAM B2", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "dx": 6000.0},
                {"id": 301, "name": "BASEPLATE PL1", "type": "PLATE", "profile": "PL25*500*500", "material": "A36", "dx": 500.0, "dy": 500.0, "dz": 25.0},
                {"id": 302, "name": "ENDPLATE PL2", "type": "PLATE", "profile": "PL12*200*300", "material": "S275", "dx": 200.0, "dy": 300.0, "dz": 12.0},
            ]

        self.table.setRowCount(len(elements))
        self.row_widgets.clear()
        template_names = [t.name for t in self.template_manager.list_templates()]

        for row, el in enumerate(elements):
            eid = str(el.get("id", row + 1))
            name = str(el.get("name", f"MEMBER_{row+1}"))
            el_type = str(el.get("type", "BEAM")).upper()
            prof = str(el.get("profile", "HEA300"))
            length = float(el.get("dz") if el.get("dz", 0) > 100 else el.get("dx", 6000.0))
            a_mark = f"A-{name.split()[0]}"

            # 0. Checkbox
            chk = QCheckBox()
            chk.setChecked(True)
            chk_widget = QWidget()
            chk_layout = QHBoxLayout(chk_widget)
            chk_layout.addWidget(chk)
            chk_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chk_layout.setContentsMargins(0, 0, 0, 0)
            self.table.setCellWidget(row, 0, chk_widget)

            # 1-6. Metadata Items
            self.table.setItem(row, 1, QTableWidgetItem(eid))
            self.table.setItem(row, 2, QTableWidgetItem(name))
            self.table.setItem(row, 3, QTableWidgetItem(el_type))
            self.table.setItem(row, 4, QTableWidgetItem(prof))
            self.table.setItem(row, 5, QTableWidgetItem(f"{round(length)} mm"))
            self.table.setItem(row, 6, QTableWidgetItem(a_mark))

            # 7. Assigned Template Dropdown
            combo_tpl = QComboBox()
            for t in self.template_manager.list_templates():
                combo_tpl.addItem(f"[{t.template_id}] {t.name}", t.template_id)

            # Resolve default template
            best_tpl = self.template_manager.get_template_for_element(el)
            for idx in range(combo_tpl.count()):
                if combo_tpl.itemData(idx) == best_tpl.template_id:
                    combo_tpl.setCurrentIndex(idx)
                    break
            self.table.setCellWidget(row, 7, combo_tpl)

            self.row_widgets.append({
                "checkbox": chk,
                "combo_template": combo_tpl,
                "element": el,
            })

        self.table.setColumnWidth(0, 50)
        self.table.setColumnWidth(1, 55)
        self.table.setColumnWidth(3, 85)
        self.table.setColumnWidth(4, 110)
        self.table.setColumnWidth(5, 80)
        self.table.setColumnWidth(6, 110)
        self.lbl_status.setText(f"Ready -- {len(elements)} candidate structural members loaded.")

    def auto_map_templates(self) -> None:
        """Auto-detects and assigns optimal templates for all elements in the table."""
        for rw in self.row_widgets:
            el = rw["element"]
            best_tpl = self.template_manager.get_template_for_element(el)
            combo = rw["combo_template"]
            for idx in range(combo.count()):
                if combo.itemData(idx) == best_tpl.template_id:
                    combo.setCurrentIndex(idx)
                    break
        self.lbl_status.setText("Optimal templates auto-mapped based on member profile and category.")

    def _set_all_selected(self, select: bool) -> None:
        """Toggles selection checkbox for all rows."""
        for rw in self.row_widgets:
            rw["checkbox"].setChecked(select)

    def _apply_table_filters(self) -> None:
        """Filters candidate elements table by type and search query."""
        type_filter = self.combo_type_filter.currentText()
        query = self.search_edit.text().strip().lower()

        for row, rw in enumerate(self.row_widgets):
            el = rw["element"]
            el_type = str(el.get("type", "")).upper()
            name = str(el.get("name", "")).lower()
            prof = str(el.get("profile", "")).lower()

            match_type = True
            if type_filter == "Columns":
                match_type = ("COLUMN" in el_type)
            elif type_filter == "Beams":
                match_type = ("BEAM" in el_type or "GIRDER" in el_type)
            elif type_filter == "Plates":
                match_type = ("PLATE" in el_type or prof.startswith("pl"))
            elif type_filter == "Braces":
                match_type = ("BRACE" in el_type or "TRUSS" in el_type)

            match_query = True
            if query:
                match_query = (query in name or query in prof or query in str(el.get("id", "")))

            self.table.setRowHidden(row, not (match_type and match_query))

    def _apply_template_to_selected(self) -> None:
        """Assigns the first selected element's template to all other selected elements."""
        src_template_id = None
        for rw in self.row_widgets:
            if rw["checkbox"].isChecked():
                src_template_id = rw["combo_template"].currentData()
                break

        if not src_template_id:
            QMessageBox.warning(self, "No Selection", "Please select at least one row first.")
            return

        applied_cnt = 0
        for rw in self.row_widgets:
            if rw["checkbox"].isChecked():
                combo = rw["combo_template"]
                for idx in range(combo.count()):
                    if combo.itemData(idx) == src_template_id:
                        combo.setCurrentIndex(idx)
                        applied_cnt += 1
                        break

        self.lbl_status.setText(f"Applied template [{src_template_id}] to {applied_cnt} selected elements.")

    def create_drawings(self) -> Dict[str, Dict[str, Any]]:
        """
        Executes multi-drawing batch generation applying assigned templates.
        Returns a dictionary of generated drawings keyed by drawing number.
        """
        selected_rows = [rw for rw in self.row_widgets if rw["checkbox"].isChecked()]
        if not selected_rows:
            QMessageBox.warning(self, "No Elements Selected", "Please select at least one element to create drawings.")
            return {}

        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(selected_rows))
        self.progress_bar.setValue(0)

        gen_assembly = self.chk_gen_assembly.isChecked()
        gen_single = self.chk_gen_single.isChecked()

        self.generated_drawings.clear()
        ass_count, single_count = 0, 0

        for idx, rw in enumerate(selected_rows):
            el = rw["element"]
            name = str(el.get("name", f"PART_{idx+1}"))
            el_type = str(el.get("type", "BEAM")).upper()
            prof = str(el.get("profile", "HEA300"))
            mat = str(el.get("material", "S355"))
            length = float(el.get("dz") if el.get("dz", 0) > 100 else el.get("dx", 6000.0))

            tpl_id = rw["combo_template"].currentData()
            template = self.template_manager.get_template(tpl_id) or self.template_manager.get_template("Assembly_Beam")

            # 1. Assembly Drawing Generation
            if gen_assembly and el_type not in ("PLATE", "BASEPLATE"):
                a_mark = f"A-{name.split()[0]}"
                a_dwg = self.assembly_engine.generate_drawing(el, assembly_mark=a_mark)
                if template:
                    a_dwg = self.template_manager.apply_template_to_drawing(a_dwg, template)
                self.generated_drawings[a_mark] = a_dwg
                ass_count += 1

            # 2. Single-Part Detail Drawing Generation
            if gen_single:
                w_mark = f"W-{name.split()[0]}-1"
                el_data = dict(el)
                el_data["mark"] = w_mark.replace("W-", "")
                el_data["name"] = name
                el_data["profile"] = prof
                el_data["material"] = mat
                el_data["length"] = length

                single_tpl = self.template_manager.get_template_for_element(el_data, drawing_type="Single")
                s_dwg = self.single_part_engine.generate_drawing(el_data)
                if single_tpl:
                    s_dwg = self.template_manager.apply_template_to_drawing(s_dwg, single_tpl)
                self.generated_drawings[w_mark] = s_dwg
                single_count += 1

            self.progress_bar.setValue(idx + 1)

        total_gen = len(self.generated_drawings)
        status_msg = f"Completed: Generated {total_gen} shop drawings ({ass_count} Assembly, {single_count} Single-Part)."
        self.lbl_status.setText(status_msg)

        self.drawings_generated.emit(self.generated_drawings)
        return self.generated_drawings
