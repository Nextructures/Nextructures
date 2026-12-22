import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
# -*- coding: utf-8 -*-
import json
import sys
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from export.tekla_binary_auditor import TeklaBinaryAuditor

TEKLA_BIN = Path(str(ws_path(r"2022.0/bin")))
AUDIT_JSON_PATH = PROJECT_ROOT / "export" / "tekla_2022_reflection_audit.json"


def test_tekla_binary_auditor_initialization():
    """Verify TeklaBinaryAuditor initializes with default Tekla 2022 bin directory."""
    auditor = TeklaBinaryAuditor()
    assert auditor.bin_dir.exists()
    assert (auditor.bin_dir / "Tekla.Structures.Model.dll").exists()


def test_audit_single_assembly():
    """Verify auditing a single assembly returns valid metadata, type count, and method count."""
    auditor = TeklaBinaryAuditor()
    data = auditor.audit_assembly("Tekla.Structures.Model.dll")

    assert data.get("status") == "audited"
    assert data.get("type_count") == 754
    assert data.get("method_count") == 7017
    assert data.get("evidence_id") is not None
    assert "mscorlib" in data.get("assembly_refs", [])


def test_audit_key_modeling_types():
    """Verify auditing key types extracts methods, properties, and field descriptors."""
    auditor = TeklaBinaryAuditor()
    res = auditor.audit_key_types("Tekla.Structures.Model.dll")

    assert "types" in res
    types = res["types"]
    assert "Tekla.Structures.Model.Beam" in types
    assert "Tekla.Structures.Model.BoltGroup" in types
    assert "Tekla.Structures.Model.Weld" in types
    assert "Tekla.Structures.Model.Assembly" in types
    assert "Tekla.Structures.Model.ModelHandler" in types

    mh = types["Tekla.Structures.Model.ModelHandler"]
    mh_method_names = [m["name"] for m in mh["methods"]]
    assert "CreateNewSingleUserModel" in mh_method_names
    assert "Open" in mh_method_names
    assert "Close" in mh_method_names
    assert "Save" in mh_method_names


def test_full_reflection_audit_json_artifact():
    """Verify that the generated reflection audit JSON file is valid, complete, and contains expected scale."""
    assert AUDIT_JSON_PATH.exists(), f"Audit JSON missing: {AUDIT_JSON_PATH}"

    with open(AUDIT_JSON_PATH, "r", encoding="ascii") as f:
        audit_data = json.load(f)

    summary = audit_data.get("summary", {})
    assert summary.get("assemblies_count") == 6
    assert summary.get("total_types") >= 2000
    assert summary.get("total_methods") >= 15000
    assert summary.get("key_types_count") >= 25

    assemblies = audit_data.get("assemblies", {})
    assert "Tekla.Structures.Model.dll" in assemblies
    assert "Tekla.Structures.Drawing.dll" in assemblies
    assert "Tekla.Common.Geometry.Primitives.dll" in assemblies

    key_types = audit_data.get("key_types", {}).get("types", {})
    assert "Tekla.Structures.Model.ContourPlate" in key_types
    assert "Render.RenderContainer" in key_types


def test_strict_zero_emoji_and_ascii_purity():
    """Verify zero emoji and pure ASCII bytes (< 128) across auditor and test files."""
    files_to_check = [
        PROJECT_ROOT / "export" / "tekla_binary_auditor.py",
        AUDIT_JSON_PATH,
        Path(__file__)
    ]
    for p in files_to_check:
        with open(p, "rb") as f:
            raw = f.read()
        for idx, b in enumerate(raw):
            assert b < 128, f"Non-ASCII byte {b} at index {idx} in {p.name}"
