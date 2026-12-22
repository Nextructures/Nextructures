from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, 
    QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QTextEdit, QApplication
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush, QFont


class PhaseManagerDialog(QDialog):
    """
    Tekla Structures 2022 Phase Manager Dialog.
    Features:
    - Phase listing with number, name, current badge, and object count
    - Add Phase (custom number and name)
    - Set Current Phase
    - Assign Selected Objects to Phase
    - Objects by Phase (3D viewport selection highlighting)
    - Phase Report / Inquiry Breakdown (BOM count by phase)
    """

    def __init__(self, phase_manager=None, scene_objects=None, parent=None):
        super().__init__(parent)
        from core.phase_manager import PhaseManager
        if isinstance(phase_manager, list) and scene_objects is None:
            scene_objects = phase_manager
            phase_manager = None
        if phase_manager is None:
            phase_manager = PhaseManager()
        self.phase_manager = phase_manager
        self.scene_objects = scene_objects or []
        
        self.setWindowTitle("Phase Manager")
        self.resize(720, 440)
        self.setup_ui()
        self.apply_theme()
        self.refresh_table()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Number", "Name", "Current", "Objects Count"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)
        
        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)
        
        self.btn_add = QPushButton("Add Phase")
        self.btn_set_current = QPushButton("Set Current")
        self.btn_assign = QPushButton("Assign Objects")
        self.btn_objects_by_phase = QPushButton("Objects by Phase")
        self.btn_phase_report = QPushButton("Phase Report")
        
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_set_current)
        btn_layout.addWidget(self.btn_assign)
        btn_layout.addWidget(self.btn_objects_by_phase)
        btn_layout.addWidget(self.btn_phase_report)
        
        layout.addLayout(btn_layout)
        
        self.btn_add.clicked.connect(self.on_add_phase)
        self.btn_set_current.clicked.connect(self.on_set_current)
        self.btn_assign.clicked.connect(self.on_assign_objects)
        self.btn_objects_by_phase.clicked.connect(self.on_objects_by_phase)
        self.btn_phase_report.clicked.connect(self.on_phase_report)
        
    def apply_theme(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #12141a;
                color: white;
            }
            QTableWidget {
                background-color: #1a1c23;
                color: white;
                gridline-color: #2d3139;
                border: 1px solid #2d3139;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #23262f;
                color: #a0a5b5;
                padding: 5px;
                font-weight: bold;
                border: 1px solid #2d3139;
            }
            QPushButton {
                background-color: #4f46e5;
                color: white;
                border: none;
                padding: 7px 14px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #4338ca;
            }
            QPushButton:pressed {
                background-color: #3730a3;
            }
        """)
        
    def refresh_table(self):
        phases = self.phase_manager.get_phases()
        self.table.setRowCount(len(phases))
        
        for row, phase in enumerate(phases):
            # Number
            item_num = QTableWidgetItem(str(phase.number))
            item_num.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 0, item_num)
            
            # Name
            item_name = QTableWidgetItem(phase.name)
            self.table.setItem(row, 1, item_name)
            
            # Current badge
            current_text = "Current" if phase.is_current else ""
            item_current = QTableWidgetItem(current_text)
            item_current.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if phase.is_current:
                item_current.setForeground(QBrush(QColor("#38bdf8")))
            self.table.setItem(row, 2, item_current)
            
            # Objects Count
            objects = self.phase_manager.filter_objects_by_phase(self.scene_objects, phase.number)
            item_count = QTableWidgetItem(str(len(objects)))
            item_count.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 3, item_count)
            
    def get_selected_phase_number(self) -> Optional[int]:
        selected_items = self.table.selectedItems()
        if not selected_items:
            return None
        row = selected_items[0].row()
        return int(self.table.item(row, 0).text())
            
    def on_add_phase(self, phase_number: Optional[int] = None, name: Optional[str] = None) -> None:
        phases = self.phase_manager.get_phases()
        next_num = (max((p.number for p in phases), default=0) + 1) if phases else 1
        if phase_number is None or name is None:
            from PySide6.QtWidgets import QInputDialog
            num, ok = QInputDialog.getInt(self, "Add Phase", "Phase Number:", next_num, 1, 999999)
            if not ok:
                return
            phase_name, ok2 = QInputDialog.getText(self, "Add Phase", "Phase Name:", text=f"Phase {num}")
            if not ok2 or not phase_name.strip():
                phase_name = f"Phase {num}"
            phase_number = num
            name = phase_name
        self.phase_manager.add_phase(phase_number, name)
        self.refresh_table()
        
    def on_set_current(self) -> None:
        phase_number = self.get_selected_phase_number()
        if phase_number is not None:
            self.phase_manager.set_current_phase(phase_number)
            self.refresh_table()
            
    def on_assign_objects(self) -> None:
        phase_number = self.get_selected_phase_number()
        if phase_number is None:
            return
        # Find selected IDs from viewport or parent
        vp = getattr(self.parent(), "viewport", None) if self.parent() else None
        selected_ids = []
        if vp:
            selected_ids = list(getattr(vp, "selected_object_ids", []))
            if not selected_ids and getattr(vp, "selected_object_id", None) is not None:
                selected_ids = [vp.selected_object_id]
        if not selected_ids:
            selected_ids = [
                obj.get("id") for obj in self.scene_objects 
                if isinstance(obj, dict) and obj.get("selected")
            ]
        if selected_ids:
            self.phase_manager.assign_elements_to_phase(self.scene_objects, selected_ids, phase_number)
            if vp:
                vp.update()
        self.refresh_table()

    def on_objects_by_phase(self) -> List[Any]:
        """Selects and highlights all elements belonging to the active selected phase in the 3D viewport."""
        phase_number = self.get_selected_phase_number()
        if phase_number is None:
            return []
        matching = self.phase_manager.filter_objects_by_phase(self.scene_objects, phase_number)
        matching_ids = [obj.get("id") for obj in matching if isinstance(obj, dict) and "id" in obj]
        vp = getattr(self.parent(), "viewport", None) if self.parent() else None
        if vp:
            vp.selected_object_ids = list(matching_ids)
            vp.selected_object_id = matching_ids[0] if matching_ids else None
            vp.update()
        return matching_ids

    def generate_phase_report(self) -> str:
        """Generates a Tekla Structures monospace phase inquiry and BOM breakdown report."""
        lines = [
            "=" * 72,
            "TEKLA STRUCTURES PHASE INQUIRY & ELEMENT BREAKDOWN REPORT",
            "=" * 72,
            f"{'Phase':<8}{'Name':<32}{'Count':<8}{'Types Breakdown'}",
            "-" * 72
        ]
        total_count = 0
        phases = self.phase_manager.get_phases()
        for p in phases:
            objs = self.phase_manager.filter_objects_by_phase(self.scene_objects, p.number)
            count = len(objs)
            total_count += count
            type_counts = {}
            for o in objs:
                t = o.get("type", "PART") if isinstance(o, dict) else getattr(o, "type", "PART")
                type_counts[t] = type_counts.get(t, 0) + 1
            types_summary = ", ".join(f"{t} ({c})" for t, c in sorted(type_counts.items())) if type_counts else "Empty"
            curr_mark = " *" if p.is_current else "  "
            lines.append(f"{p.number:<4}{curr_mark:<4}{p.name[:30]:<32}{count:<8}{types_summary}")
        lines.append("-" * 72)
        lines.append(f"Total Structural Elements: {total_count} (* Current Phase)")
        lines.append("=" * 72)
        return "\n".join(lines)

    def on_phase_report(self) -> str:
        """Displays formatted phase inquiry report dialog with 1-click clipboard copying."""
        report_text = self.generate_phase_report()
        dlg = QDialog(self)
        dlg.setWindowTitle("Tekla Structures Phase Inquiry Report")
        dlg.resize(650, 420)
        l = QVBoxLayout(dlg)
        txt = QTextEdit(dlg)
        txt.setReadOnly(True)
        txt.setFont(QFont("Consolas", 10))
        txt.setText(report_text)
        txt.setStyleSheet("background-color: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 4px; padding: 8px;")
        l.addWidget(txt)
        btn_copy = QPushButton("Copy to Clipboard", dlg)
        btn_copy.clicked.connect(lambda: QApplication.clipboard().setText(report_text))
        l.addWidget(btn_copy)
        dlg.exec()
        return report_text
