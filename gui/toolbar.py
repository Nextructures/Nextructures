"""
Main Toolbar for OpenBIM.
Provides quick access to modeling and export tools.
"""

from typing import Optional
from PySide6.QtWidgets import QToolBar, QWidget
from PySide6.QtGui import QAction, QIcon
from PySide6.QtCore import Qt, QSize

class MainToolbar(QToolBar):
    """
    Quick actions toolbar.
    """
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__("Main Toolbar", parent)
        self.setMovable(False)
        self.setIconSize(QSize(24, 24))
        
        self._setup_actions()
        self._apply_styles()

    def _setup_actions(self) -> None:
        # Note: In a real app, use QIcon("path/to/icon.png")
        
        self.addSeparator()
        
        act_col = QAction("Column", self)
        act_beam = QAction("Beam", self)
        act_plate = QAction("Plate", self)
        
        self.addAction(act_col)
        self.addAction(act_beam)
        self.addAction(act_plate)
        
        self.addSeparator()
        
        act_base = QAction("Baseplate", self)
        act_end = QAction("Endplate", self)
        
        self.addAction(act_base)
        self.addAction(act_end)
        
        self.addSeparator()
        
        act_num = QAction("Run Numbering", self)
        act_ifc = QAction("Export IFC", self)
        act_dstv = QAction("Export DSTV", self)
        
        self.addAction(act_num)
        self.addAction(act_ifc)
        self.addAction(act_dstv)

    def _apply_styles(self) -> None:
        self.setStyleSheet("""
            QToolBar {
                background-color: #252526;
                border-bottom: 1px solid #3e3e42;
                spacing: 5px;
            }
            QToolButton {
                color: #d4d4d4;
                background-color: transparent;
                border: 1px solid transparent;
                padding: 4px;
                border-radius: 2px;
            }
            QToolButton:hover {
                background-color: #3e3e42;
                border: 1px solid #555555;
            }
            QToolButton:pressed {
                background-color: #094771;
            }
        """)
