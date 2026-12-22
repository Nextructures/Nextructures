"""
gui/dialogs/report_generator_dialog.py

Tekla Structures 2022-grade Reports Dialog (Ctrl+B Parity).
Allows generating, previewing, and exporting standard monospace ASCII
fabrication reports, BOM part lists, bolt schedules, and material takeoffs.
"""

from __future__ import annotations
import os
from typing import List, Dict, Any, Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QTextEdit, QPushButton, QRadioButton, QButtonGroup, QLineEdit,
    QFileDialog, QMessageBox, QFrame, QSplitter
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QIcon, QColor, QPalette

from export.tekla_reports import TeklaReportEngine


class ReportGeneratorDialog(QDialog):
    """Tekla Structures 2022 Reports Dialog (Ctrl+B)."""

    report_generated = Signal(str, str)  # rep_name, file_path

    TEMPLATES = [
        ("part_list.rep", "Part List / Bill of Materials (BOM)", "Detailed single part schedule with profiles, weights, lengths."),
        ("assembly_list.rep", "Assembly List", "Complete assembly marks, main parts, secondary parts, surface area."),
        ("bolt_list.rep", "Bolt & Fastener Schedule", "Fasteners grouped by diameter, grade, shop vs field, and assembly."),
        ("material_takeoff.rep", "Material Takeoff Summary", "Steel tonnage grouped by material grade and cross-section profiles."),
        ("weld_list.rep", "Shop & Site Weld Schedule", "Fillet and butt weld sizes, lengths, and connected parts."),
        ("rebar_schedule.rep", "Bar Bending Schedule (BBS)", "Reinforcement bar marks, shape codes, cut lengths, and tonnage."),
        ("phase_summary.rep", "Erection Phase Summary", "Member counts and total structural weights per erection phase."),
    ]

    def __init__(self, scene_objects: Optional[List[Dict[str, Any]]] = None,
                 selected_object_ids: Optional[List[Any]] = None,
                 project_name: str = "Structural Model", parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Reports (Ctrl+B) -- Tekla Structures 2022 Parity")
        self.resize(1000, 680)

        self.scene_objects = scene_objects or []
        self.selected_object_ids = set(selected_object_ids or [])
        self.project_name = project_name
        self.current_report_text = ""
        self.current_csv_rows: List[List[Any]] = []

        self._setup_dark_theme()
        self._init_ui()
        self._populate_templates()
        self._generate_active_report()

    def _setup_dark_theme(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f1f5f9;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QListWidget {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f8fafc;
                font-size: 13px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 8px 10px;
                border-bottom: 1px solid #334155;
                border-radius: 3px;
            }
            QListWidget::item:selected {
                background-color: #0284c7;
                color: #ffffff;
                font-weight: bold;
            }
            QListWidget::item:hover:!selected {
                background-color: #334155;
            }
            QTextEdit {
                background-color: #020617;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #38bdf8;
                font-family: "Consolas", "Courier New", monospace;
                font-size: 12px;
                line-height: 1.4;
            }
            QLineEdit {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 10px;
                font-size: 12px;
            }
            QLineEdit:focus {
                border-color: #0284c7;
            }
            QRadioButton {
                color: #f1f5f9;
                font-size: 12px;
                spacing: 6px;
            }
            QRadioButton::indicator {
                width: 14px;
                height: 14px;
                border-radius: 7px;
                border: 2px solid #64748b;
                background-color: #1e293b;
            }
            QRadioButton::indicator:checked {
                border-color: #38bdf8;
                background-color: #0284c7;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 14px;
                font-weight: 500;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #0284c7;
            }
            QPushButton:pressed {
                background-color: #0284c7;
            }
            QPushButton#btnPrimary {
                background-color: #0284c7;
                border-color: #0369a1;
                font-weight: 600;
            }
            QPushButton#btnPrimary:hover {
                background-color: #0369a1;
            }
        """)

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Top Header
        header_row = QHBoxLayout()
        title_lbl = QLabel("Tekla Structures Report Generator")
        title_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #38bdf8;")
        header_row.addWidget(title_lbl)
        header_row.addStretch()

        self.lbl_model_info = QLabel(f"Project: {self.project_name} | Total Objects: {len(self.scene_objects)}")
        self.lbl_model_info.setStyleSheet("color: #94a3b8; font-size: 11px;")
        header_row.addWidget(self.lbl_model_info)
        main_layout.addLayout(header_row)

        # Splitter: Left (Templates & Options), Right (Preview)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left Panel
        left_widget = QFrame()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 8, 0)
        left_layout.setSpacing(10)

        left_layout.addWidget(QLabel("Select Report Template (.rep):"))
        self.template_list = QListWidget()
        self.template_list.currentRowChanged.connect(self._on_template_changed)
        left_layout.addWidget(self.template_list)

        # Scope Box
        left_layout.addWidget(QLabel("Options:"))
        self.rb_all = QRadioButton("Create from all objects")
        self.rb_all.setChecked(True)
        self.rb_selected = QRadioButton(f"Create from selected ({len(self.selected_object_ids)} selected)")
        if not self.selected_object_ids:
            self.rb_selected.setEnabled(False)

        self.scope_group = QButtonGroup(self)
        self.scope_group.addButton(self.rb_all)
        self.scope_group.addButton(self.rb_selected)
        self.scope_group.buttonClicked.connect(self._generate_active_report)

        left_layout.addWidget(self.rb_all)
        left_layout.addWidget(self.rb_selected)

        splitter.addWidget(left_widget)

        # Right Panel
        right_widget = QFrame()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(8, 0, 0, 0)
        right_layout.setSpacing(8)

        # Search / Filter Bar
        search_row = QHBoxLayout()
        search_row.addWidget(QLabel("Find in Report:"))
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Filter lines (e.g. W14, Grade, P1)...")
        self.txt_search.textChanged.connect(self._apply_search_filter)
        search_row.addWidget(self.txt_search)
        right_layout.addLayout(search_row)

        # Report Viewer
        self.txt_preview = QTextEdit()
        self.txt_preview.setReadOnly(True)
        self.txt_preview.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        right_layout.addWidget(self.txt_preview)

        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        main_layout.addWidget(splitter)

        # Bottom Buttons
        btn_row = QHBoxLayout()
        self.btn_create = QPushButton("Show Report")
        self.btn_create.setObjectName("btnPrimary")
        self.btn_create.clicked.connect(self._generate_active_report)
        btn_row.addWidget(self.btn_create)

        self.btn_copy = QPushButton("Copy to Clipboard")
        self.btn_copy.clicked.connect(self._copy_to_clipboard)
        btn_row.addWidget(self.btn_copy)

        self.btn_save = QPushButton("Save to File...")
        self.btn_save.clicked.connect(self._save_to_file)
        btn_row.addWidget(self.btn_save)

        btn_row.addStretch()

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_close)

        main_layout.addLayout(btn_row)

    def _populate_templates(self) -> None:
        self.template_list.clear()
        for rep_file, title, desc in self.TEMPLATES:
            item = QListWidgetItem(f"{title} ({rep_file})")
            item.setToolTip(desc)
            item.setData(Qt.ItemDataRole.UserRole, rep_file)
            self.template_list.addItem(item)
        self.template_list.setCurrentRow(0)

    def _on_template_changed(self, row: int) -> None:
        self._generate_active_report()

    def _get_target_objects(self) -> List[Dict[str, Any]]:
        if self.rb_selected.isChecked() and self.selected_object_ids:
            return [o for o in self.scene_objects if o.get("id") in self.selected_object_ids]
        return self.scene_objects

    def _generate_active_report(self) -> None:
        cur_item = self.template_list.currentItem()
        if not cur_item:
            return
        rep_file = cur_item.data(Qt.ItemDataRole.UserRole)
        target_objs = self._get_target_objects()

        if rep_file == "part_list.rep":
            text, csv_rows = TeklaReportEngine.generate_part_list(target_objs, self.project_name)
        elif rep_file == "assembly_list.rep":
            text, csv_rows = TeklaReportEngine.generate_assembly_list(target_objs, self.project_name)
        elif rep_file == "bolt_list.rep":
            text, csv_rows = TeklaReportEngine.generate_bolt_list(target_objs, self.project_name)
        elif rep_file == "material_takeoff.rep":
            text, csv_rows = TeklaReportEngine.generate_material_takeoff(target_objs, self.project_name)
        elif rep_file == "weld_list.rep":
            text, csv_rows = TeklaReportEngine.generate_weld_list(target_objs, self.project_name)
        elif rep_file == "rebar_schedule.rep":
            text, csv_rows = TeklaReportEngine.generate_rebar_schedule(target_objs, self.project_name)
        elif rep_file == "phase_summary.rep":
            text, csv_rows = TeklaReportEngine.generate_phase_summary(target_objs, self.project_name)
        else:
            text, csv_rows = TeklaReportEngine.generate_part_list(target_objs, self.project_name)

        self.current_report_text = text
        self.current_csv_rows = csv_rows
        self._apply_search_filter(self.txt_search.text())

    def _apply_search_filter(self, query: str) -> None:
        if not query.strip():
            self.txt_preview.setPlainText(self.current_report_text)
            return

        q = query.lower()
        filtered_lines = []
        for line in self.current_report_text.splitlines():
            # Keep headers, borders and matches
            if line.startswith("=") or line.startswith("-") or q in line.lower():
                filtered_lines.append(line)

        self.txt_preview.setPlainText("\n".join(filtered_lines))

    def _copy_to_clipboard(self) -> None:
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        if app:
            app.clipboard().setText(self.txt_preview.toPlainText())
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                QMessageBox.information(self, "Copied", "Report content copied to clipboard.")

    def _save_to_file(self) -> None:
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return

        cur_item = self.template_list.currentItem()
        rep_file = cur_item.data(Qt.ItemDataRole.UserRole) if cur_item else "report.txt"
        base_name = rep_file.replace(".rep", "")

        path, flt = QFileDialog.getSaveFileName(
            self, "Save Report", f"{base_name}.txt",
            "Text File (*.txt);;CSV Spreadsheet (*.csv);;HTML Document (*.html);;All Files (*)"
        )
        if not path:
            return

        if path.endswith(".csv"):
            content = TeklaReportEngine.export_csv_string(self.current_csv_rows)
        elif path.endswith(".html") or path.endswith(".htm"):
            content = TeklaReportEngine.export_html_string(base_name.replace("_", " ").title(), self.current_csv_rows)
        else:
            content = self.current_report_text

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self.report_generated.emit(rep_file, path)
            QMessageBox.information(self, "Report Saved", f"Successfully exported report to:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to save report:\n{e}")
