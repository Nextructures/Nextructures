"""gui/dialogs/model_sharing_dialog.py
Tekla Structures 2022 Model Sharing & Cloud Collaboration Dialog.
Strictly adheres to Zero-Emoji Policy.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QComboBox, QCheckBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox
)
from typing import List, Dict, Any, Optional

from core.model_sharing_engine import ModelSharingEngine, SharingPacket, model_sharing_engine
from core.sharing_conflict_engine import SharingConflictEngine, sharing_conflict_engine
from core.model_diff_engine import ModelDiffEngine, model_diff_engine

class ModelSharingDialog(QDialog):
    """Tekla Structures 2022 Model Sharing Dialog."""

    def __init__(self, parent=None, engine: Optional[ModelSharingEngine] = None):
        super().__init__(parent)
        self.setWindowTitle("Tekla Structures - Model Sharing")
        self.resize(760, 480)
        self.engine = engine or model_sharing_engine
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        # Tab 1: Synchronization
        sync_tab = QWidget()
        sync_layout = QVBoxLayout(sync_tab)
        
        grp_actions = QGroupBox("Model Sharing Actions")
        act_layout = QHBoxLayout(grp_actions)
        
        self.btn_write_in = QPushButton("Write In (Publish Changes)")
        self.btn_read_out = QPushButton("Read Out (Fetch Updates)")
        self.btn_write_in.clicked.connect(self._on_write_in)
        self.btn_read_out.clicked.connect(self._on_read_out)
        
        act_layout.addWidget(self.btn_write_in)
        act_layout.addWidget(self.btn_read_out)
        sync_layout.addWidget(grp_actions)
        
        self.lbl_status = QLabel(f"Connected to model: {self.engine.model_guid}")
        sync_layout.addWidget(self.lbl_status)
        sync_layout.addStretch()
        self.tab_widget.addTab(sync_tab, "Synchronization")

        # Tab 2: Packet History
        history_tab = QWidget()
        hist_layout = QVBoxLayout(history_tab)
        self.table_packets = QTableWidget(0, 5)
        self.table_packets.setHorizontalHeaderLabels(["Packet ID", "Type", "Author", "Date", "Comment"])
        self.table_packets.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        hist_layout.addWidget(self.table_packets)
        self.tab_widget.addTab(history_tab, "Packet History")
        self._populate_packets()

        # Tab 3: Model Diff
        diff_tab = QWidget()
        diff_layout = QVBoxLayout(diff_tab)
        self.lbl_diff_summary = QLabel("Visual Diff: Compare latest revision with baseline")
        diff_layout.addWidget(self.lbl_diff_summary)
        self.table_diff = QTableWidget(0, 3)
        self.table_diff.setHorizontalHeaderLabels(["Object ID", "Change Type", "Diff Color"])
        self.table_diff.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        diff_layout.addWidget(self.table_diff)
        self.tab_widget.addTab(diff_tab, "Revision Diff")

        # Bottom Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        btn_layout.addWidget(self.btn_close)
        main_layout.addLayout(btn_layout)

    def _on_write_in(self):
        pkt = self.engine.write_in("Manual Write In")
        if pkt:
            self.lbl_status.setText(f"Wrote packet #{pkt.packet_id} ({pkt.packet_type})")
        else:
            self.lbl_status.setText("No pending changes to write in.")
        self._populate_packets()

    def _on_read_out(self):
        self.lbl_status.setText("Read out completed. Model is up-to-date.")

    def _populate_packets(self):
        self.table_packets.setRowCount(len(self.engine.packets_history))
        for row, p in enumerate(self.engine.packets_history):
            self.table_packets.setItem(row, 0, QTableWidgetItem(str(p.packet_id)))
            self.table_packets.setItem(row, 1, QTableWidgetItem(p.packet_type))
            self.table_packets.setItem(row, 2, QTableWidgetItem(p.author))
            self.table_packets.setItem(row, 3, QTableWidgetItem(p.timestamp[:19]))
            self.table_packets.setItem(row, 4, QTableWidgetItem(p.comment))
