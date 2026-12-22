from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget
)
from PySide6.QtCore import Qt

class Snapshot3DDialog(QDialog):
    def __init__(self, title: str, author: str = "Alex Mercer", parent=None):
        super().__init__(parent)
        self.setWindowTitle("3D Model Snapshot Inspection")
        self.resize(800, 600)
        
        self.title = title
        self.model_name = title
        self.author = author
        
        self._init_ui()
        
    def _init_ui(self):
        layout = QVBoxLayout(self)
        
        # Header info
        header_layout = QHBoxLayout()
        title_label = QLabel(f"<b>Title:</b> {self.title}")
        author_label = QLabel(f"<b>Author:</b> {self.author}")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(author_label)
        layout.addLayout(header_layout)
        
        # 3D Viewport placeholder
        self.viewport = QWidget()
        self.viewport.setStyleSheet("background-color: #2c2c2c; border: 1px solid #555;")
        self.viewport.setMinimumSize(600, 400)
        viewport_layout = QVBoxLayout(self.viewport)
        viewport_label = QLabel("Interactive 3D Mini-Viewport (Assembly/Connection)")
        viewport_label.setAlignment(Qt.AlignCenter)
        viewport_label.setStyleSheet("color: #aaaaaa;")
        viewport_layout.addWidget(viewport_label)
        layout.addWidget(self.viewport, stretch=1)
        
        # Controls
        controls_layout = QHBoxLayout()
        self.btn_orbit = QPushButton("Orbit")
        self.btn_zoom = QPushButton("Zoom")
        self.btn_inspect = QPushButton("Profile Inspection")
        controls_layout.addWidget(self.btn_orbit)
        controls_layout.addWidget(self.btn_zoom)
        controls_layout.addWidget(self.btn_inspect)
        controls_layout.addStretch()
        
        layout.addLayout(controls_layout)
