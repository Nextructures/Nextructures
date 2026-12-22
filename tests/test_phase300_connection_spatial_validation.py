"""
Test Phase 300: Tekla Structures Connection Spatial Validation Parity
Validates that:
1. Beam framing connections only generate fasteners at true steel-to-steel joints.
2. Cantilever and free-space beam ends receive zero bolts (returns None).
3. joints.def authentic rules determine bolt count, pitch, and diameter from beam depth.
4. Grating saddle fixings only generate bolts where a supporting beam flange passes underneath.
5. Global spatial integrity validator rejects all free-space floating orphan bolts.
6. All files are 100% pure ASCII (< 128) and comply with strict zero-emoji policy.
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.tekla_connection_validator import TeklaConnectionValidator, JointRules


def test_phase300_joints_def_parsing():
    """Verifies parsing of authentic Tekla joints.def file."""
    joints_path = str(ws_path(r"ModelsFromEngineers/2451052-grating revision/2451052-(890-PR-008)-IFF/joints.def"))
    validator = TeklaConnectionValidator(joints_path if os.path.exists(joints_path) else None)

    # Test depth-based bolt counts
    dia200, count200, pitch200, edge200 = validator.rules.get_bolt_configuration_for_depth(200.0, "SHEARPLATE")
    assert count200 == 2
    assert dia200 == 20.0

    dia350, count350, _, _ = validator.rules.get_bolt_configuration_for_depth(350.0, "SHEARPLATE")
    assert count350 == 3

    dia480, count480, _, _ = validator.rules.get_bolt_configuration_for_depth(480.0, "SHEARPLATE")
    assert count480 == 4

    dia650, count650, _, _ = validator.rules.get_bolt_configuration_for_depth(650.0, "SHEARPLATE")
    assert count650 >= 5


def test_phase300_cantilever_beam_end_suppression():
    """Verifies that a cantilever beam end terminating in open air receives NO bolts."""
    validator = TeklaConnectionValidator()

    cantilever_beam = {
        "id": 101,
        "type": "BEAM",
        "profile": "UB457x191x67",
        "dz": 457.0,
        "start_point": (0.0, 0.0, 3000.0),
        "end_point": (5000.0, 0.0, 3000.0)
    }

    # Column only at start_point (0, 0, 3000)
    columns = [{
        "id": 1,
        "type": "COLUMN",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 2000.0,
        "dx": 300.0,
        "dy": 300.0,
        "dz": 4000.0
    }]
    beams = [cantilever_beam]

    # Start end connects to column
    conn_start = validator.validate_beam_end_connection(
        cantilever_beam,
        (50.0, 0.0, 3000.0),
        (1.0, 0.0, 0.0),
        columns,
        beams
    )
    assert conn_start is not None
    assert conn_start["supporting_id"] == 1
    assert conn_start["connection_type"] == "BEAM_TO_COLUMN"
    assert conn_start["bolt_count"] == 4  # UB457 -> 4 bolts

    # End point is cantilever in empty air -> MUST BE NONE
    conn_end = validator.validate_beam_end_connection(
        cantilever_beam,
        (4950.0, 0.0, 3000.0),
        (-1.0, 0.0, 0.0),
        columns,
        beams
    )
    assert conn_end is None, "Cantilever beam end must not synthesize connection fasteners!"


def test_phase300_beam_to_beam_framing_connection():
    """Verifies secondary beam framing into main girder web receives connection."""
    validator = TeklaConnectionValidator()

    girder = {
        "id": 201,
        "type": "BEAM",
        "profile": "UB610x229x140",
        "dz": 610.0,
        "start_point": (3000.0, -2000.0, 3000.0),
        "end_point": (3000.0, 2000.0, 3000.0)
    }

    secondary_beam = {
        "id": 202,
        "type": "BEAM",
        "profile": "UB305x165x40",
        "dz": 305.0,
        "start_point": (0.0, 0.0, 3000.0),
        "end_point": (3000.0, 0.0, 3000.0)
    }

    beams = [girder, secondary_beam]
    columns = []

    conn = validator.validate_beam_end_connection(
        secondary_beam,
        (2950.0, 0.0, 3000.0),
        (1.0, 0.0, 0.0),
        columns,
        beams
    )
    assert conn is not None
    assert conn["supporting_id"] == 201
    assert conn["connection_type"] == "BEAM_TO_BEAM"
    assert conn["bolt_count"] == 3  # UB305 -> 3 bolts


def test_phase300_grating_saddle_support_validation():
    """Verifies that saddle fixings are only placed where a supporting beam flange exists."""
    validator = TeklaConnectionValidator()

    plate = {
        "id": 301,
        "type": "PLATE",
        "cx": 1000.0, "cy": 1000.0, "cz": 3015.0,
        "dx": 1000.0, "dy": 1000.0, "dz": 30.0
    }

    # Case A: Beam exists beneath plate
    supporting_beam = {
        "id": 302,
        "type": "BEAM",
        "cx": 1000.0, "cy": 1000.0, "cz": 2850.0,
        "dz": 300.0,  # top = 2850 + 150 = 3000 -> plate bottom = 3015 - 15 = 3000
        "start_point": (500.0, 1000.0, 2850.0),
        "end_point": (1500.0, 1000.0, 2850.0)
    }

    fixings_with_beam = validator.validate_grating_saddle_support(plate, [supporting_beam])
    assert len(fixings_with_beam) > 0
    assert fixings_with_beam[0]["primary_id"] == 302
    assert fixings_with_beam[0]["secondary_id"] == 301
    assert len(fixings_with_beam[0]["positions"]) == 2

    # Case B: Plate spans over open bay / void (no beam beneath)
    fixings_no_beam = validator.validate_grating_saddle_support(plate, [])
    assert len(fixings_no_beam) == 0, "Plate spanning void must have 0 saddle fixings!"


def test_phase300_global_spatial_integrity_validator():
    """Verifies rejection of orphan fasteners located in free space."""
    beam = {
        "id": 401,
        "type": "BEAM",
        "cx": 0.0, "cy": 0.0, "cz": 0.0,
        "dx": 200.0, "dy": 200.0, "dz": 300.0
    }
    parts_by_id = {401: beam}

    # Grounded bolt group
    valid_bolt = {
        "id": 1,
        "primary_id": 401,
        "secondary_id": 401,
        "positions": [(50.0, 0.0, 0.0)]
    }
    assert TeklaConnectionValidator.validate_fastener_spatial_integrity(valid_bolt, parts_by_id) is True

    # Free-space orphan bolt group (5 meters away in thin air)
    floating_bolt = {
        "id": 2,
        "primary_id": 401,
        "secondary_id": 401,
        "positions": [(5000.0, 5000.0, 5000.0)]
    }
    assert TeklaConnectionValidator.validate_fastener_spatial_integrity(floating_bolt, parts_by_id) is False


def test_phase300_pure_ascii_and_zero_emojis():
    """Validates pure ASCII byte purity (< 128) on all Phase 300 files."""
    files_to_check = [
        os.path.abspath(__file__),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "core", "tekla_connection_validator.py")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "export", "tekla_screwdb_reader.py"))
    ]
    for fp in files_to_check:
        with open(fp, "rb") as f:
            data = f.read()
        non_ascii = [b for b in data if b >= 128]
        assert len(non_ascii) == 0, f"File {fp} contains {len(non_ascii)} non-ASCII bytes!"
