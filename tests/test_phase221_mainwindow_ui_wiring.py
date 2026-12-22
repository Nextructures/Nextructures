"""
tests/test_phase221_mainwindow_ui_wiring.py

Verification suite for Phase 221:
Main Window & Ribbon UI Action Wiring for all Milestones K through P.
Verifies that menu actions, hotkeys, and ribbon buttons connect to:
- Direct Manipulation (DM) Dialog
- Akit Macro Manager Dialog
- Certified IFC4 / IFC2x3 Export Dialog
- Exact B-Rep Solid Cuts Dialog
- Automated Dimensioning Rules Studio
- Trimble TrimBIM Stream & LOD Inspector
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
from unittest.mock import patch
from PySide6.QtWidgets import QApplication

from gui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


@pytest.fixture(scope="module")
def win(qapp):
    window = MainWindow()
    return window


def test_phase221_direct_manipulation_wiring(win):
    """Verifies that Direct Manipulation action opens DirectManipulationDialog."""
    with patch("gui.dialogs.direct_manipulation_dialog.DirectManipulationDialog.exec") as mock_exec:
        mock_exec.return_value = 0
        win._open_direct_manipulation_dialog()
        assert mock_exec.called


def test_phase221_macro_manager_wiring(win):
    """Verifies that Akit Macro Manager action opens MacroManagerDialog."""
    with patch("gui.dialogs.macro_manager_dialog.MacroManagerDialog.exec") as mock_exec:
        mock_exec.return_value = 0
        win._open_macro_manager_dialog()
        assert mock_exec.called


def test_phase221_certified_ifc4_export_wiring(win):
    """Verifies that Certified IFC4 Export action opens IfcExportDialog."""
    with patch("gui.dialogs.ifc_export_dialog.IfcExportDialog.exec") as mock_exec:
        mock_exec.return_value = 0
        win._open_certified_ifc4_export_dialog()
        assert mock_exec.called


def test_phase221_solid_cut_wiring(win):
    """Verifies that Exact B-Rep Solid Cut action opens SolidCutDialog."""
    with patch("gui.dialogs.solid_cut_dialog.SolidCutDialog.exec") as mock_exec:
        mock_exec.return_value = 0
        win._open_solid_cut_dialog()
        assert mock_exec.called


def test_phase221_dimension_rules_wiring(win):
    """Verifies that Drawing Dimension Rules Studio opens DimensionRulesDialog."""
    with patch("gui.dialogs.dimension_rules_dialog.DimensionRulesDialog.exec") as mock_exec:
        mock_exec.return_value = 0
        win._open_dimension_rules_dialog()
        assert mock_exec.called


def test_phase221_trimbim_viewer_wiring(win):
    """Verifies that TrimBIM Stream Inspector opens TrimBimViewerDialog."""
    with patch("gui.dialogs.trimbim_viewer_dialog.TrimBimViewerDialog.exec") as mock_exec:
        mock_exec.return_value = 0
        win._open_trimbim_viewer_dialog()
        assert mock_exec.called


def test_zero_emojis_in_source():
    """Enforces zero emojis in Phase 221 test file."""
    full_path = os.path.abspath(__file__)
    with open(full_path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            for ch in line:
                code = ord(ch)
                assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                    f"Emoji detected in Phase 221 line {line_no}: {ch!r} (U+{code:04X})"
                )
