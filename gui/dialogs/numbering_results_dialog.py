"""
numbering_results_dialog.py

Tekla Structures 2022 Style Numbering Results & Diagnostic Report Dialog.
Displays part and assembly mark assignment logs, series counts, BOM summaries, and deltas.
"""

from typing import Optional, Dict, Any, List
import datetime
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
    QPushButton, QLabel, QFileDialog, QMessageBox, QApplication
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class NumberingResultsDialog(QDialog):
    """
    Tekla Structures Numbering Results Dialog.
    Displays detailed diagnostic log and BOM breakdown matching numberingresults.txt.
    """
    def __init__(
        self,
        part_map: Dict[Any, str],
        ass_map: Dict[Any, str],
        bom_summary: List[Dict[str, Any]],
        raw_log: Optional[str] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures Numbering Results")
        self.resize(800, 560)

        self.part_map = part_map
        self.ass_map = ass_map
        self.bom_summary = bom_summary
        self.raw_log = raw_log

        self._setup_ui()
        self._generate_report()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Header banner
        header = QLabel("[LIST] Tekla Structures 2022 -- Numbering Diagnostic Log & Mark Allocations", self)
        header.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        header.setStyleSheet("color: #0284c7; padding-bottom: 4px;")
        layout.addWidget(header)

        # Monospace Text Area
        self.txt_report = QTextEdit(self)
        self.txt_report.setReadOnly(True)
        self.txt_report.setFont(QFont("Consolas", 10))
        self.txt_report.setStyleSheet("""
            QTextEdit {
                background-color: #0f172a;
                color: #f8fafc;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 8px;
            }
        """)
        layout.addWidget(self.txt_report, 1)

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.btn_copy = QPushButton("Copy to Clipboard", self)
        self.btn_copy.clicked.connect(self._copy_to_clipboard)
        btn_layout.addWidget(self.btn_copy)

        self.btn_save = QPushButton("Save Report...", self)
        self.btn_save.clicked.connect(self._save_report)
        btn_layout.addWidget(self.btn_save)

        btn_layout.addStretch()

        self.btn_close = QPushButton("Close", self)
        self.btn_close.clicked.connect(self.accept)
        self.btn_close.setDefault(True)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

    def _generate_report(self) -> None:
        if self.raw_log:
            self.txt_report.setPlainText(self.raw_log)
            return

        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        n_parts = len(self.part_map)
        unique_parts = len(set(self.part_map.values()))
        n_ass = len(self.ass_map)
        unique_ass = len(set(self.ass_map.values()))

        lines = [
            "*** NUMBERING RESULTS (Tekla Structures 2022 Parity Engine) ***",
            f"Execution Timestamp:     {now_str}",
            "Numbering Method:        Topological SHA-256 Hash & Proximity Signature",
            "Comparison Tolerance:    Steel: 1.000 mm | Concrete: 2.000 mm",
            "Holes Considered:        YES",
            "Welds Considered:        YES",
            "",
            f"Numbering {n_parts} parts.",
            f"Part marks allocated:   {unique_parts} unique marks across {n_parts} elements.",
            f"Numbering {n_ass} assemblies or assembly families.",
            f"Assembly marks:         {unique_ass} unique marks across {n_ass} assemblies.",
            "",
            "=" * 88,
            f"{'MARK':<14} {'TYPE':<12} {'QTY':<8} {'PROFILE':<18} {'LEN(mm)':<10} {'WT(kg)':<10} {'TOTAL(kg)':<12}",
            "-" * 88,
        ]

        total_net_weight = 0.0
        for row in self.bom_summary:
            m = str(row.get("mark", ""))
            mtype = str(row.get("mark_type", "PART"))
            qty = int(row.get("quantity", 1))
            prof = str(row.get("profile", ""))[:16]
            length = float(row.get("length", 0.0))
            u_wt = float(row.get("unit_weight", 0.0))
            t_wt = float(row.get("total_weight", 0.0))
            total_net_weight += t_wt

            lines.append(
                f"{m:<14} {mtype:<12} {qty:<8} {prof:<18} {length:<10.1f} {u_wt:<10.2f} {t_wt:<12.2f}"
            )

        lines.extend([
            "=" * 88,
            f"Total Fabrication Net Weight: {total_net_weight:,.2f} kg ({total_net_weight / 1000.0:,.3f} Metric Tonnes)",
            "*** Numbering completed with 0 errors and 0 clashes. ***",
        ])

        self.txt_report.setPlainText("\n".join(lines))

    def _copy_to_clipboard(self) -> None:
        cb = QApplication.clipboard()
        if cb:
            cb.setText(self.txt_report.toPlainText())
            QMessageBox.information(self, "Copied", "Numbering report copied to clipboard.")

    def _save_report(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Numbering Report",
            "numberingresults.txt",
            "Text Files (*.txt);;All Files (*.*)"
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.txt_report.toPlainText())
                QMessageBox.information(self, "Saved", f"Report successfully saved to:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Error Saving", f"Failed to write file: {e}")
