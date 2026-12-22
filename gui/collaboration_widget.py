"""
collaboration_widget.py

Multi-User Engineer Collaboration, Voice Chat Settings, and Spot Edit Inspection Panel for NexTructures.
Features:
- Active 3D Engineer Avatars List & Camera Jump
- Engineer Detail Card showing the exact edit on the 3D spot he is standing on + Full Edit History
- Integrated Voice & Text Chat Controls (Mic Mute, Push-to-Talk, Channel Selector, Volume Controls)
"""

import sys
import time
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel, QTableWidget,
    QTableWidgetItem, QPushButton, QTextEdit, QLineEdit, QComboBox, QSlider,
    QGroupBox, QFormLayout, QHeaderView, QMessageBox, QFrame, QGridLayout,
    QScrollArea
)
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QBrush, QPen
from PySide6.QtCore import Qt, Signal, QSize

from core.engineer_avatar import EngineerAvatarManager, EngineerProfile, EngineerSpotEdit


class CollaborationWidget(QWidget):
    """
    NexTructures Multi-User Collaboration & Voice Chat Control Panel.
    """
    jump_camera_to_spot = Signal(float, float, float)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.avatar_mgr = EngineerAvatarManager()
        self._setup_styles()
        self._setup_ui()

    def _setup_styles(self) -> None:
        self.setStyleSheet("""
            QWidget {
                background-color: #0a0b0f;
                color: #e2e8f0;
                font-family: 'Inter', 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            
            /* Tabs */
            QTabWidget::pane {
                border: 1px solid rgba(255, 255, 255, 0.06);
                background-color: #12141a;
                border-radius: 8px;
            }
            QTabBar::tab {
                background-color: #0a0b0f;
                color: #64748b;
                padding: 10px 20px;
                font-weight: 600;
                font-size: 13px;
                border: 1px solid transparent;
                border-bottom: 2px solid transparent;
            }
            QTabBar::tab:selected {
                color: #8b5cf6;
                border-bottom: 2px solid #8b5cf6;
            }
            QTabBar::tab:hover:!selected {
                color: #e2e8f0;
            }

            /* Table */
            QTableWidget {
                background-color: #0a0b0f;
                alternate-background-color: #12141a;
                color: #e2e8f0;
                gridline-color: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(255, 255, 255, 0.06);
                border-radius: 8px;
            }
            QHeaderView::section {
                background-color: #12141a;
                color: #6366f1;
                padding: 6px;
                font-weight: bold;
                border: none;
                border-bottom: 1px solid rgba(255, 255, 255, 0.06);
            }
            
            /* Cards */
            .Card {
                background-color: #1a1d27;
                border-radius: 8px;
                border: 1px solid rgba(255, 255, 255, 0.06);
            }
            .CardHeader {
                color: #8b5cf6;
                font-weight: bold;
                font-size: 14px;
            }
            .InspectCard {
                background-color: #1a1d27;
                border-radius: 8px;
                border: 1px solid rgba(255, 255, 255, 0.06);
                border-left: 3px solid #6366f1;
            }

            /* Buttons */
            QPushButton#jumpBtn {
                background-color: #06b6d4;
                color: #ffffff;
                border: none;
                padding: 4px 12px;
                border-radius: 12px;
                font-weight: bold;
            }
            QPushButton#jumpBtn:hover {
                background-color: #0891b2;
            }

            QPushButton#sendBtn {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6366f1, stop:1 #8b5cf6);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
                font-weight: bold;
            }
            QPushButton#sendBtn:hover {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4f46e5, stop:1 #7c3aed);
            }
            
            /* Inputs */
            QLineEdit, QComboBox {
                background-color: #0a0b0f;
                color: #f8fafc;
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 6px;
                padding: 6px 10px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #6366f1;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: #12141a;
                selection-background-color: #1a1d27;
                border: 1px solid rgba(255, 255, 255, 0.06);
            }

            /* History TextEdit */
            QTextEdit#historyEdit {
                background-color: #0a0b0f;
                color: #06b6d4;
                font-family: 'Consolas', monospace;
                border: 1px solid rgba(255, 255, 255, 0.06);
                border-radius: 6px;
                padding: 8px;
            }
            QTextEdit#chatFeed {
                background-color: #0a0b0f;
                border: 1px solid rgba(255, 255, 255, 0.06);
                border-radius: 8px;
                padding: 8px;
            }

            /* Slider */
            QSlider::groove:horizontal {
                border-radius: 2px;
                height: 4px;
                background: #252a36;
            }
            QSlider::handle:horizontal {
                background: #8b5cf6;
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }
            QSlider::add-page:horizontal {
                background: #252a36;
            }
            QSlider::sub-page:horizontal {
                background: #6366f1;
                border-radius: 2px;
            }
        """)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        self.tabs = QTabWidget()
        
        # Tab 1: Engineer Avatars & Live Spot Edits
        self._setup_avatars_tab()
        
        # Tab 2: Voice & Text Chat Controls
        self._setup_chat_voice_tab()

        layout.addWidget(self.tabs)

    def _setup_avatars_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # 1. Header
        header = QLabel("Online Engineers & 3D Spot Locations")
        header.setStyleSheet("color: #6366f1; font-size: 16px; font-weight: bold;")
        layout.addWidget(header)

        # 2. Table
        self.eng_table = QTableWidget()
        self.eng_table.setColumnCount(4)
        self.eng_table.setHorizontalHeaderLabels(["Engineer", "Role", "3D Spot (X,Y,Z)", "Action"])
        self.eng_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.eng_table.setAlternatingRowColors(True)
        self.eng_table.setShowGrid(False)
        self.eng_table.verticalHeader().setVisible(False)
        self.eng_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.eng_table.itemSelectionChanged.connect(self._on_table_selection_changed)
        layout.addWidget(self.eng_table, 1)

        # 3. Inspect Card
        self.inspect_card = QFrame()
        self.inspect_card.setProperty("class", "InspectCard")
        inspect_layout = QVBoxLayout(self.inspect_card)
        inspect_layout.setContentsMargins(16, 16, 16, 16)
        inspect_layout.setSpacing(12)

        inspect_title = QLabel("Engineer & Spot Edit Inspection")
        inspect_title.setProperty("class", "CardHeader")
        inspect_layout.addWidget(inspect_title)

        # Bio section
        self.bio_frame = QFrame()
        bio_layout = QHBoxLayout(self.bio_frame)
        bio_layout.setContentsMargins(0, 0, 0, 0)
        
        self.lbl_eng_bio = QLabel("Select an Engineer Avatar to inspect.")
        self.lbl_eng_bio.setStyleSheet("color: #e2e8f0; font-size: 14px; font-weight: bold;")
        bio_layout.addWidget(self.lbl_eng_bio)
        bio_layout.addStretch()
        
        self.lbl_status = QLabel("")
        bio_layout.addWidget(self.lbl_status)
        
        inspect_layout.addWidget(self.bio_frame)

        # Mini grid for details
        self.details_grid = QFrame()
        self.details_grid.setStyleSheet("background-color: #12141a; border-radius: 6px; padding: 8px;")
        grid_layout = QGridLayout(self.details_grid)
        grid_layout.setContentsMargins(8, 8, 8, 8)
        
        self.lbl_spot_val = QLabel("-")
        self.lbl_elem_val = QLabel("-")
        self.lbl_action_val = QLabel("-")
        self.lbl_summary_val = QLabel("-")
        
        for lbl in (self.lbl_spot_val, self.lbl_elem_val, self.lbl_action_val, self.lbl_summary_val):
            lbl.setStyleSheet("color: #e2e8f0;")
            
        def mk_lbl(text):
            l = QLabel(text)
            l.setStyleSheet("color: #94a3b8; font-weight: bold;")
            return l

        grid_layout.addWidget(mk_lbl("Active Spot Location:"), 0, 0)
        grid_layout.addWidget(self.lbl_spot_val, 0, 1)
        grid_layout.addWidget(mk_lbl("Element Modified:"), 1, 0)
        grid_layout.addWidget(self.lbl_elem_val, 1, 1)
        grid_layout.addWidget(mk_lbl("Action Type:"), 2, 0)
        grid_layout.addWidget(self.lbl_action_val, 2, 1)
        grid_layout.addWidget(mk_lbl("Spot Edit Summary:"), 3, 0)
        grid_layout.addWidget(self.lbl_summary_val, 3, 1)
        
        inspect_layout.addWidget(self.details_grid)

        # History log
        hist_title = QLabel("Full Historical Edit Log")
        hist_title.setStyleSheet("color: #94a3b8; font-weight: bold;")
        inspect_layout.addWidget(hist_title)

        self.history_edit = QTextEdit()
        self.history_edit.setObjectName("historyEdit")
        self.history_edit.setReadOnly(True)
        self.history_edit.setMaximumHeight(100)
        inspect_layout.addWidget(self.history_edit)

        layout.addWidget(self.inspect_card)
        self.tabs.addTab(tab, "3D Engineers & Spot Edits")
        
        self.refresh_engineers_table()

    def _setup_chat_voice_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # 1. Voice Controls - Side by Side Cards
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(12)
        
        # Mic Card
        self.mic_card = QFrame()
        self.mic_card.setProperty("class", "Card")
        mic_layout = QVBoxLayout(self.mic_card)
        self.btn_mic = QPushButton("Mic: ON")
        self.btn_mic.setCheckable(True)
        self.btn_mic.setStyleSheet("""
            QPushButton {
                background-color: #10b981;
                color: #ffffff;
                border-radius: 8px;
                padding: 16px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:checked {
                background-color: #ef4444;
            }
        """)
        self.btn_mic.clicked.connect(self._toggle_mic)
        mic_layout.addWidget(self.btn_mic)
        controls_layout.addWidget(self.mic_card)
        
        # Channel Card
        channel_card = QFrame()
        channel_card.setProperty("class", "Card")
        chan_layout = QVBoxLayout(channel_card)
        lbl_chan = QLabel("Audio Channel")
        lbl_chan.setProperty("class", "CardHeader")
        chan_layout.addWidget(lbl_chan)
        self.channel_combo = QComboBox()
        self.channel_combo.addItems(["Channel 1: General Project", "Channel 2: Steel Detailing", "Channel 3: BIM Coordination"])
        chan_layout.addWidget(self.channel_combo)
        controls_layout.addWidget(channel_card)
        
        # Volume Card
        vol_card = QFrame()
        vol_card.setProperty("class", "Card")
        vol_layout = QVBoxLayout(vol_card)
        lbl_vol = QLabel("Voice Volume")
        lbl_vol.setProperty("class", "CardHeader")
        vol_layout.addWidget(lbl_vol)
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        vol_layout.addWidget(self.volume_slider)
        controls_layout.addWidget(vol_card)
        
        layout.addLayout(controls_layout)

        # 2. Text Chat Feed
        self.chat_feed = QTextEdit()
        self.chat_feed.setObjectName("chatFeed")
        self.chat_feed.setReadOnly(True)
        
        self.chat_feed.append(self._format_msg("System", "Multi-User Voice & Chat Session Initialized on Channel 1.", "#06b6d4"))
        self.chat_feed.append(self._format_msg("Alex Mercer", "Updated moment endplate connections on Grid B-2.", "#6366f1"))
        self.chat_feed.append(self._format_msg("Elena Rostova", "Checked column W14X82 clearance at Grid 4.", "#8b5cf6"))
        
        layout.addWidget(self.chat_feed, 1)

        # Chat Input Box
        input_layout = QHBoxLayout()
        input_layout.setSpacing(8)
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Type a message to the team...")
        self.chat_input.returnPressed.connect(self._send_chat)

        btn_send = QPushButton("Send")
        btn_send.setObjectName("sendBtn")
        btn_send.clicked.connect(self._send_chat)

        input_layout.addWidget(self.chat_input)
        input_layout.addWidget(btn_send)
        layout.addLayout(input_layout)

        self.tabs.addTab(tab, "Voice & Team Chat")

    def _format_msg(self, author: str, msg: str, color: str, right_align: bool = False) -> str:
        time_str = time.strftime("%H:%M")
        align = "right" if right_align else "left"
        return f"<div style='text-align: {align}; margin-bottom: 4px;'><span style='color: #64748b; font-size: 11px;'>{time_str}</span> <b style='color: {color};'>[{author}]:</b> <span style='color: #e2e8f0;'>{msg}</span></div>"

    def refresh_engineers_table(self) -> None:
        """Populates online engineers into table."""
        avatars = self.avatar_mgr.get_active_avatars_3d()
        self.eng_table.setRowCount(len(avatars))

        for row, av in enumerate(avatars):
            item_eng = QTableWidgetItem(av["name"])
            item_eng.setForeground(QColor(av["color_hex"]))
            font = QFont("Inter", 10, QFont.Weight.Bold)
            item_eng.setFont(font)

            item_role = QTableWidgetItem(av["role"])
            spot_str = f"({int(av['spot_x'])}, {int(av['spot_y'])}, {int(av['spot_z'])})"
            item_spot = QTableWidgetItem(spot_str)

            # Center vertical alignment
            for item in (item_eng, item_role, item_spot):
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)

            btn_jump = QPushButton("Jump to Spot")
            btn_jump.setObjectName("jumpBtn")
            btn_jump.setProperty("spot_x", av['spot_x'])
            btn_jump.setProperty("spot_y", av['spot_y'])
            btn_jump.setProperty("spot_z", av['spot_z'])
            btn_jump.clicked.connect(lambda _, a=av: self._jump_to_engineer(a))
            
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(4, 4, 4, 4)
            btn_layout.addWidget(btn_jump)
            btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            self.eng_table.setItem(row, 0, item_eng)
            self.eng_table.setItem(row, 1, item_role)
            self.eng_table.setItem(row, 2, item_spot)
            self.eng_table.setCellWidget(row, 3, btn_widget)

    def display_engineer_inspection(self, engineer_id: str) -> None:
        """Displays full engineer details, spot edit, and edit history log."""
        eng = self.avatar_mgr.engineers.get(engineer_id)
        if not eng:
            return

        spot = self.avatar_mgr.get_engineer_latest_spot(engineer_id)
        history = self.avatar_mgr.get_engineer_edit_history(engineer_id)

        # 1. Bio
        self.lbl_eng_bio.setText(f"{eng.name} ({eng.role}) -- {eng.company}")
        
        status_color = "#ef4444" if eng.mic_muted else "#10b981"
        status_text = "MUTED" if eng.mic_muted else "ONLINE"
        self.lbl_status.setText(f"<span style='color: {status_color};'>\u25cf</span> {status_text}")

        # 2. Latest Spot Edit
        if spot:
            self.lbl_spot_val.setText(f"({spot.location[0]}, {spot.location[1]}, {spot.location[2]}) mm")
            self.lbl_elem_val.setText(f"{spot.element_name} (ID #{spot.element_id})")
            self.lbl_action_val.setText(spot.action_type)
            self.lbl_summary_val.setText(f"<i>{spot.description}</i>")
        else:
            self.lbl_spot_val.setText("-")
            self.lbl_elem_val.setText("-")
            self.lbl_action_val.setText("-")
            self.lbl_summary_val.setText("No active spot edit logged.")

        # 3. Full Historical Log
        self.history_edit.clear()
        self.history_edit.append(f"--- Full Edit History Log for {eng.name} ({len(history)} entries) ---")
        for h in history:
            self.history_edit.append(f"[{h.edit_id}] {h.action_type} on {h.element_name}: {h.description}")

    def _on_table_selection_changed(self) -> None:
        selected_rows = self.eng_table.selectedItems()
        if selected_rows:
            row = selected_rows[0].row()
            avatars = self.avatar_mgr.get_active_avatars_3d()
            if row < len(avatars):
                self.display_engineer_inspection(avatars[row]["engineer_id"])

    def _jump_to_engineer(self, av: Dict[str, Any]) -> None:
        self.jump_camera_to_spot.emit(av["spot_x"], av["spot_y"], av["spot_z"])
        self.display_engineer_inspection(av["engineer_id"])

    def _toggle_mic(self) -> None:
        if self.btn_mic.isChecked():
            self.btn_mic.setText("Mic: MUTED")
            self.chat_feed.append(self._format_msg("Audio", "Microphone MUTED.", "#ef4444"))
        else:
            self.btn_mic.setText("Mic: ON")
            self.chat_feed.append(self._format_msg("Audio", "Microphone UNMUTED.", "#10b981"))

    def _send_chat(self) -> None:
        msg = self.chat_input.text().strip()
        if msg:
            self.chat_feed.append(self._format_msg("You", msg, "#f8fafc", right_align=True))
            self.chat_input.clear()
