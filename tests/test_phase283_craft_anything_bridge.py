import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
# -*- coding: utf-8 -*-
import sys
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from export.craft_anything_bridge import CraftAnythingBridge

TEKLA_BIN = Path(str(ws_path(r"2022.0/bin")))
TARGET_DLL = TEKLA_BIN / "Tekla.Structures.Model.dll"


def test_craft_anything_bridge_availability():
    """Verify that CraftAnythingBridge locates the CLI and reports availability."""
    bridge = CraftAnythingBridge()
    assert bridge.is_available() is True, f"CLI binary not found at: {bridge.cli_path}"
    assert bridge.cli_path.exists()
    assert bridge.cli_path.is_file()


def test_craft_anything_bridge_doctor():
    """Verify that craft-anything-cli doctor passes and reports MCP server responsiveness."""
    bridge = CraftAnythingBridge()
    doc = bridge.doctor()
    assert isinstance(doc, dict)
    assert doc.get("healthy") is True
    checks = doc.get("checks", [])
    assert len(checks) >= 20

    mcp_check = next((c for c in checks if c.get("name") == "mcp:self-test"), None)
    assert mcp_check is not None
    assert mcp_check.get("status") == "ok"


def test_craft_anything_triage_tekla_binary():
    """Verify that deep triage on Tekla.Structures.Model.dll detects PE, .NET runtime, and evidence hash."""
    assert TARGET_DLL.exists(), f"Target DLL missing: {TARGET_DLL}"
    bridge = CraftAnythingBridge()
    res = bridge.triage(str(TARGET_DLL))

    assert isinstance(res, dict)
    assert res.get("format") == "pe"
    assert res.get("operating_system") == "Windows"
    assert res.get("dotnet_arch") == "anycpu"
    assert res.get("_evidence_id") is not None
    assert str(res.get("_evidence_id")).startswith("ev_")


def test_craft_anything_managed_assembly_show():
    """Verify managed_assembly_show extracts row counts and assembly identity."""
    bridge = CraftAnythingBridge()
    res = bridge.managed_assembly_show(str(TARGET_DLL))

    assert isinstance(res, dict)
    asm = res.get("assembly", {})
    assert asm.get("name") == "Tekla.Structures.Model"
    assert asm.get("version") == "2022.0.0.0"

    row_counts = res.get("row_counts", {})
    assert row_counts.get("TypeDef") == 754
    assert row_counts.get("MethodDef") == 7017
    assert row_counts.get("Field") == 4412


def test_craft_anything_managed_members_list():
    """Verify managed_members_list queries specific types and returns methods and fields."""
    bridge = CraftAnythingBridge()
    res = bridge.managed_members_list(str(TARGET_DLL), type_names=["Beam"])

    assert isinstance(res, dict)
    types = res.get("types", [])
    assert len(types) >= 1

    beam = next(t for t in types if t.get("name") == "Beam")
    assert beam["full_name"] == "Tekla.Structures.Model.Beam"

    methods = [m.get("name") for m in beam.get("methods", [])]
    assert "get_StartPoint" in methods or "get_EndPoint" in methods or ".ctor" in methods


def test_strict_zero_emoji_and_ascii_purity():
    """Verify zero emoji and pure ASCII bytes (< 128) across bridge and test files."""
    files_to_check = [
        PROJECT_ROOT / "export" / "craft_anything_bridge.py",
        Path(__file__)
    ]
    for p in files_to_check:
        with open(p, "rb") as f:
            raw = f.read()
        for idx, b in enumerate(raw):
            assert b < 128, f"Non-ASCII byte {b} at index {idx} in {p.name}"
