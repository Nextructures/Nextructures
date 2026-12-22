"""
tests/test_phase187_192_akit_macro_suite.py

Verification suite for Milestone L (Phases 187 - 192):
Tekla Structures 2022 Akit Macro Scripting & Automation Engine.
Covers Akit command serialization, recording, sandbox script execution,
macro directory discovery, event hooks, and headless UI dialog.
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
import tempfile
from PySide6.QtWidgets import QApplication

from core.akit_macro_engine import (
    AkitCommand,
    AkitRecorder,
    AkitPlayer,
    MacroRecord,
    MacroScope,
    MacroState,
    MacroDirectory,
    MacroManager,
)
from gui.dialogs.macro_manager_dialog import MacroManagerDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_phase187_akit_command_serialization():
    """Phase 187: Verifies Akit command formatting and script line generation."""
    cmd = AkitCommand(
        command_name="CreateBeam",
        arguments={"profile": "HEA300", "length": 6000.0, "material": "S355JR"}
    )
    line = cmd.to_script_line()
    assert "akit.execute('CreateBeam'" in line
    assert "profile='HEA300'" in line
    assert "length=6000.0" in line


def test_phase188_akit_recorder_and_script_generation():
    """Phase 188: Verifies command recording and complete python script generation."""
    recorder = AkitRecorder()
    recorder.start()
    assert recorder.is_recording is True

    recorder.record_command("SelectObject", id=101)
    recorder.record_command("RotatePart", angle=90.0)
    recorder.record_command("ApplyProperties")

    script = recorder.stop()
    assert recorder.is_recording is False
    assert "def run_macro(akit):" in script
    assert "akit.execute('SelectObject', id=101)" in script
    assert "akit.execute('RotatePart', angle=90.0)" in script


def test_phase189_akit_player_sandbox_execution():
    """Phase 189: Verifies secure sandbox execution of generated macro scripts."""
    executed_cmds = []

    def mock_dispatcher(name, args):
        executed_cmds.append((name, args))
        return True

    player = AkitPlayer(command_dispatcher=mock_dispatcher)

    sample_script = """
def run_macro(akit):
    akit.execute_command('CreateColumn', profile='HEB200', height=3500.0)
    akit.execute_command('NumberModel')
"""
    ok = player.run_script_sandbox(sample_script)
    assert ok is True
    assert len(executed_cmds) == 2
    assert executed_cmds[0][0] == "CreateColumn"
    assert executed_cmds[0][1]["profile"] == "HEB200"
    assert executed_cmds[1][0] == "NumberModel"


def test_phase190_macro_event_hooks():
    """Phase 190: Verifies pre-command and post-command hook listeners."""
    player = AkitPlayer()

    events = []
    player.pre_command_hooks.append(lambda name, args: events.append(f"PRE:{name}"))
    player.post_command_hooks.append(lambda name, args, res: events.append(f"POST:{name}"))

    player.execute_command("DrawDetail", scale=20)
    assert events == ["PRE:DrawDetail", "POST:DrawDetail"]


def test_phase191_macro_directory_scan_and_scopes(tmp_path):
    """Phase 191: Verifies directory scanning and automatic scope classification."""
    macro_dir = tmp_path / "macros"
    macro_dir.mkdir()

    # Create dummy macro files
    (macro_dir / "modeling_grid.py").write_text("def run_macro(akit): pass", encoding="utf-8")
    (macro_dir / "drawing_export.py").write_text("def run_macro(akit): pass", encoding="utf-8")
    (macro_dir / "general_clean.py").write_text("def run_macro(akit): pass", encoding="utf-8")

    md = MacroDirectory([str(macro_dir)])
    macros = md.scan_macros()

    assert len(macros) == 3
    m_draw = md.get_macro("drawing_export")
    assert m_draw is not None
    assert m_draw.scope == MacroScope.DRAWINGS

    m_gen = md.get_macro("general_clean")
    assert m_gen is not None
    assert m_gen.scope == MacroScope.GENERAL


def test_phase192_macro_manager_dialog_headless(qapp, tmp_path):
    """Phase 192: Verifies headless MacroManagerDialog listing, code preview, and execution."""
    macro_dir = tmp_path / "macros"
    macro_dir.mkdir()
    code = "def run_macro(akit):\n    akit.execute_command('Echo', msg='OK')"
    (macro_dir / "test_macro.py").write_text(code, encoding="utf-8")

    manager = MacroManager([str(macro_dir)])
    dlg = MacroManagerDialog(manager=manager)

    assert dlg.lst_macros.count() >= 1
    assert "test_macro" in dlg.lst_macros.item(0).text()
    assert "Echo" in dlg.txt_code.toPlainText()

    # Run macro via dialog button
    executed = []
    dlg.macro_executed.connect(lambda name: executed.append(name))
    dlg.btn_run.click()
    assert len(executed) == 1
    assert executed[0] == "test_macro"


def test_zero_emojis_in_source():
    """Enforces zero emojis in Milestone L source files."""
    files_to_check = [
        os.path.join(os.path.dirname(__file__), "..", "core", "akit_macro_engine.py"),
        os.path.join(os.path.dirname(__file__), "..", "gui", "dialogs", "macro_manager_dialog.py"),
        os.path.abspath(__file__),
    ]
    for file_path in files_to_check:
        with open(file_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {os.path.basename(file_path)} line {line_no}: {ch!r} (U+{code:04X})"
                    )
