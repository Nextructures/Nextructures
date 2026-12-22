import csv
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QComboBox, 
    QTreeWidget, QTreeWidgetItem, QPushButton, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, Signal

from core.organizer import ModelOrganizer

class OrganizerDialog(QDialog):
    # Signal emitted when a group is selected, passing list of object IDs
    objects_selected = Signal(list)

    def __init__(self, scene_objects, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Model Organizer")
        self.resize(600, 400)
        
        self.scene_objects = scene_objects
        self.organizer = ModelOrganizer()
        self.current_groups = {}
        self.selected_element_ids = []
        
        self._setup_ui()
        self._update_tree()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Top bar with dropdown
        top_layout = QHBoxLayout()
        self.grouping_combo = QComboBox()
        self.grouping_combo.addItems([
            "By Type", 
            "By Profile", 
            "By Material", 
            "By Class", 
            "By Phase"
        ])
        self.grouping_combo.currentIndexChanged.connect(self._update_tree)
        top_layout.addWidget(self.grouping_combo)
        layout.addLayout(top_layout)

        # Tree widget
        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabels(["Category", "Count", "Total Length", "Total Weight"])
        self.tree_widget.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self.tree_widget)

        # Bottom buttons
        bottom_layout = QHBoxLayout()
        self.export_btn = QPushButton("Export to CSV")
        self.export_btn.clicked.connect(self._export_csv)
        bottom_layout.addWidget(self.export_btn)
        
        self.close_btn = QPushButton("Close")
        self.close_btn.clicked.connect(self.accept)
        bottom_layout.addWidget(self.close_btn)
        
        layout.addLayout(bottom_layout)

    def _update_tree(self):
        self.tree_widget.clear()
        grouping_method = self.grouping_combo.currentText()
        
        if grouping_method == "By Type":
            self.current_groups = self.organizer.group_by_type(self.scene_objects)
        elif grouping_method == "By Profile":
            self.current_groups = self.organizer.group_by_profile(self.scene_objects)
        elif grouping_method == "By Material":
            self.current_groups = self.organizer.group_by_material(self.scene_objects)
        elif grouping_method == "By Class":
            self.current_groups = self.organizer.group_by_class(self.scene_objects)
        elif grouping_method == "By Phase":
            self.current_groups = self.organizer.group_by_phase(self.scene_objects)

        for category, objects in self.current_groups.items():
            count = len(objects)
            total_length = sum(float(obj.get('length', 0.0)) for obj in objects)
            total_weight = sum(float(obj.get('weight', 0.0)) for obj in objects)
            
            item = QTreeWidgetItem(self.tree_widget)
            item.setText(0, category)
            item.setText(1, str(count))
            item.setText(2, f"{total_length:.2f}")
            item.setText(3, f"{total_weight:.2f}")
            
            obj_ids = [obj.get('id') for obj in objects if 'id' in obj]
            item.setData(0, Qt.UserRole, obj_ids)
            
        self.tree_widget.resizeColumnToContents(0)

    def _on_item_clicked(self, item, column):
        obj_ids = item.data(0, Qt.UserRole)
        if obj_ids:
            self.selected_element_ids = obj_ids
            self.objects_selected.emit(obj_ids)

    def _export_csv(self):
        if not self.current_groups:
            return
            
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Summary", "", "CSV Files (*.csv)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(["Category", "Count", "Total Length", "Total Weight"])
                    
                    for i in range(self.tree_widget.topLevelItemCount()):
                        item = self.tree_widget.topLevelItem(i)
                        writer.writerow([
                            item.text(0),
                            item.text(1),
                            item.text(2),
                            item.text(3)
                        ])
                QMessageBox.information(self, "Success", "Export completed successfully.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export CSV: {str(e)}")
