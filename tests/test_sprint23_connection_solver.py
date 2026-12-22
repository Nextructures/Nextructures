"""
test_sprint23_connection_solver.py

Unit tests for Sprint 23:
- TeklaConnectionSolver in core/connection_solver.py:
  * Component 1004 / 1042 Baseplate (column base with anchor bolts and stiffener gussets)
  * Component 146 / 144 Shear Tab / Fin Plate (shear plates with bolt clusters)
  * Component 141 Clip Angle Connection (double angles with web bolts)
  * Component 1003 Stiffener (flange and web stiffeners)
  * 3D intersection auto-detection, auto_connect_model, C# Open API macro generation
- Enhanced TeklaUELMacroParser in core/uel_macro_parser.py:
  * Parsing all 19+ custom .uel macro files (ANCHOR, 2451_GratingTread, Stiffener, cope, AP01..AP05, CP, MP, etc.)
  * Automatic attachment of macros to matching scene members
  * Batch attach engine across model directories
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
import glob
import pytest
from pathlib import Path

from core.connection_solver import (
    TeklaConnectionSolver,
    TeklaComponentType,
    IntersectionType,
    GeneratedConnection
)
from core.uel_macro_parser import TeklaUELMacroParser
from core.structural_elements import (
    StructuralColumn,
    StructuralBeam,
    Point3D
)


@pytest.fixture
def solver():
    return TeklaConnectionSolver(tolerance=150.0)


@pytest.fixture
def uel_parser():
    return TeklaUELMacroParser()


# =============================================================================
# 1. Baseplate Component 1004 & 1042 Tests
# =============================================================================

def test_component_1004_standard_baseplate(solver):
    column_obj = {
        "id": 1,
        "name": "Column C1",
        "type": "COLUMN",
        "profile": "HEA300",
        "material": "S355JR",
        "cx": 0.0, "cy": 0.0, "cz": 2000.0,
        "dx": 300.0, "dy": 300.0, "dz": 4000.0
    }
    member = solver.normalize_member(column_obj)
    conn = solver.generate_baseplate_1004(member, plate_thickness=25.0, use_stiffeners=False)

    assert conn.component_number == TeklaComponentType.BASEPLATE_1004
    assert conn.component_name == "Base Plate (1004)"
    assert conn.primary_member_id == 1
    assert conn.secondary_member_id is None
    assert len(conn.plates) == 1
    assert conn.plates[0]["type"] == "PLATE"
    assert "PL25" in conn.plates[0]["profile"]
    assert conn.plates[0]["cz"] < 0  # Below column base

    # Check anchor bolts
    assert len(conn.bolts) == 1
    assert conn.bolts[0]["rows"] == 2
    assert conn.bolts[0]["columns"] == 2
    assert len(conn.bolts[0]["positions"]) == 4

    # Check engineering checks
    checks = conn.engineering_checks
    assert "bearing_pressure_mpa" in checks
    assert "required_thickness_mm" in checks
    assert checks["is_thickness_adequate"] is True


def test_component_1042_stiffened_baseplate(solver):
    column_obj = {
        "id": 2,
        "name": "Column C2",
        "type": "COLUMN",
        "profile": "HEB300",
        "material": "S355JR",
        "cx": 6000.0, "cy": 0.0, "cz": 2500.0,
        "dx": 300.0, "dy": 300.0, "dz": 5000.0
    }
    member = solver.normalize_member(column_obj)
    conn = solver.generate_baseplate_1004(member, plate_thickness=30.0, use_stiffeners=True)

    assert conn.component_number == TeklaComponentType.STIFFENED_BASEPLATE_1042
    assert conn.component_name == "Stiffened Base Plate (1042)"
    # Baseplate + 4 vertical stiffener gussets = 5 plates
    assert len(conn.plates) == 5
    assert conn.plates[0]["name"].startswith("Base Plate")
    assert any("Base Stiffener" in p["name"] for p in conn.plates[1:])


# =============================================================================
# 2. Shear Tab / Fin Plate Component 146 & 144 Tests
# =============================================================================

def test_component_146_shear_tab_beam_to_column(solver):
    col = solver.normalize_member({
        "id": 10, "type": "COLUMN", "profile": "HEA300",
        "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000
    })
    beam = solver.normalize_member({
        "id": 20, "type": "BEAM", "profile": "IPE300",
        "start_point": [150, 0, 4000], "end_point": [6000, 0, 4000]
    })

    conn = solver.generate_shear_tab_146(
        primary_member=col,
        secondary_beam=beam,
        connection_point=(150.0, 0.0, 4000.0),
        intersection_type=IntersectionType.BEAM_TO_COLUMN_FLANGE
    )

    assert conn.component_number == TeklaComponentType.SHEAR_TAB_146
    assert conn.primary_member_id == 10
    assert conn.secondary_member_id == 20
    assert len(conn.plates) == 1
    assert "PL10" in conn.plates[0]["profile"]

    # Verify bolt cluster
    assert len(conn.bolts) == 1
    assert conn.bolts[0]["rows"] >= 3
    assert len(conn.bolts[0]["positions"]) == conn.bolts[0]["rows"]

    # Verify AISC capacity checks
    checks = conn.engineering_checks
    assert checks["shear_yielding_capacity_kn"] > 0
    assert checks["block_shear_capacity_kn"] > 0
    assert checks["bolt_shear_capacity_kn"] > 0
    assert checks["design_shear_capacity_kn"] > 0


def test_component_146_shear_tab_beam_to_beam_with_copes(solver):
    primary_bm = solver.normalize_member({
        "id": 100, "type": "BEAM", "profile": "HEA400",
        "start_point": [0, 0, 4000], "end_point": [12000, 0, 4000]
    })
    sec_bm = solver.normalize_member({
        "id": 101, "type": "BEAM", "profile": "IPE240",
        "start_point": [6000, 0, 4000], "end_point": [6000, 6000, 4000]
    })

    conn = solver.generate_shear_tab_146(
        primary_member=primary_bm,
        secondary_beam=sec_bm,
        connection_point=(6000.0, 0.0, 4000.0),
        intersection_type=IntersectionType.BEAM_TO_BEAM
    )

    assert conn.component_number == TeklaComponentType.SHEAR_TAB_146
    assert conn.copes is not None
    assert conn.copes["top"] > 0.0
    assert conn.copes["length"] > 0.0


# =============================================================================
# 3. Clip Angle Component 141 Tests
# =============================================================================

def test_component_141_clip_angle(solver):
    col = solver.normalize_member({
        "id": 1, "type": "COLUMN", "profile": "W12X40",
        "start_point": [0, 0, 0], "end_point": [0, 0, 4000]
    })
    beam = solver.normalize_member({
        "id": 2, "type": "BEAM", "profile": "W14X30",
        "start_point": [0, 0, 4000], "end_point": [6000, 0, 4000]
    })

    conn = solver.generate_clip_angle_141(
        primary_member=col,
        secondary_beam=beam,
        connection_point=(0.0, 0.0, 4000.0),
        angle_profile="L100*100*10"
    )

    assert conn.component_number == TeklaComponentType.CLIP_ANGLE_141
    assert conn.component_name == "Clip Angle Connection (141)"
    # Two angle parts (left and right)
    assert len(conn.plates) == 2
    assert "Left" in conn.plates[0]["name"]
    assert "Right" in conn.plates[1]["name"]

    # Web bolts & support bolts
    assert len(conn.bolts) == 2
    assert conn.bolts[0]["type"] == "BEAM_WEB_BOLTS"
    assert conn.bolts[1]["type"] == "SUPPORT_FLANGE_BOLTS"
    assert conn.engineering_checks["web_bolt_double_shear_kn"] > 0


# =============================================================================
# 4. Stiffener Component 1003 Tests
# =============================================================================

def test_component_1003_stiffener(solver):
    col = solver.normalize_member({
        "id": 5, "type": "COLUMN", "profile": "HEA300",
        "start_point": [0, 0, 0], "end_point": [0, 0, 4000]
    })

    conn = solver.generate_stiffener_1003(
        column_or_beam=col,
        location_point=(0.0, 0.0, 3900.0),
        stiffener_thickness=12.0,
        is_full_depth=True,
        clip_size=25.0,
        both_sides=True
    )

    assert conn.component_number == TeklaComponentType.STIFFENER_1003
    assert conn.component_name == "Stiffener (1003)"
    assert len(conn.plates) == 2  # Both sides of web
    assert conn.plates[0]["corner_clip"] == 25.0
    assert conn.plates[1]["corner_clip"] == 25.0
    assert len(conn.welds) == 1
    assert conn.welds[0]["location"] == "THREE_SIDES"


# =============================================================================
# 5. Full 3D Frame Auto-Detection & Auto-Connect Tests
# =============================================================================

def test_connection_solver_3d_frame_auto_detection(solver):
    scene_objects = [
        # Columns
        {"id": 1, "name": "Column C1", "type": "COLUMN", "profile": "HEA300", "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000},
        {"id": 2, "name": "Column C2", "type": "COLUMN", "profile": "HEA300", "cx": 6000, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000},
        # Primary Beam connecting C1 and C2
        {"id": 3, "name": "Girder B1", "type": "BEAM", "profile": "HEA400", "start_point": [0, 0, 4000], "end_point": [6000, 0, 4000]},
        # Secondary Beam framing into center of Girder B1
        {"id": 4, "name": "Secondary Beam B2", "type": "BEAM", "profile": "IPE240", "start_point": [3000, 0, 4000], "end_point": [3000, 5000, 4000]}
    ]

    conns = solver.solve_connections(scene_objects, options={"include_stiffeners": True})

    assert len(conns) >= 4  # 2 baseplates + 2 beam-to-column + 1 beam-to-beam + stiffeners
    comp_numbers = [c.component_number for c in conns]

    # Must contain baseplates (1004) and shear tabs (146) and stiffeners (1003)
    assert TeklaComponentType.BASEPLATE_1004 in comp_numbers
    assert TeklaComponentType.SHEAR_TAB_146 in comp_numbers
    assert TeklaComponentType.STIFFENER_1003 in comp_numbers


def test_auto_connect_model_in_place(solver):
    scene_objects = [
        {"id": 1, "name": "Column C1", "type": "COLUMN", "profile": "HEA300", "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000},
        {"id": 2, "name": "Beam B1", "type": "BEAM", "profile": "HEA300", "start_point": [0, 0, 4000], "end_point": [6000, 0, 4000]}
    ]
    initial_count = len(scene_objects)
    new_plates = solver.auto_connect_model(scene_objects, connection_preference="SHEAR_TAB_146")

    assert len(new_plates) > 0
    assert len(scene_objects) == initial_count + len(new_plates)
    # Check that plates are appended with valid keys
    for p in new_plates:
        assert p["type"] == "PLATE"
        assert "profile" in p
        assert "parent_id" in p


def test_generate_csharp_macros(solver):
    col = solver.normalize_member({"id": 1, "type": "COLUMN", "profile": "HEA300", "start_point": [0,0,0], "end_point": [0,0,4000]})
    bm = solver.normalize_member({"id": 2, "type": "BEAM", "profile": "IPE300", "start_point": [0,0,4000], "end_point": [6000,0,4000]})

    bp = solver.generate_baseplate_1004(col)
    st = solver.generate_shear_tab_146(col, bm, (0.0, 0.0, 4000.0))

    cs_code = solver.generate_csharp_macros([bp, st])
    assert "namespace Tekla.Structures.UserMode" in cs_code
    assert "Detail det1 = new Detail();" in cs_code
    assert "det1.Number = 1004;" in cs_code
    assert "Connection conn2 = new Connection();" in cs_code
    assert "conn2.Number = 146;" in cs_code


# =============================================================================
# 6. Tekla .uel Macro Parsing & 19+ Real Files Tests
# =============================================================================

def test_uel_macro_parser_all_19_macro_files(uel_parser):
    """
    Finds and parses all distinct Tekla .uel macro files across repository.
    Verifies that all 19+ files parse without errors and extract valid metadata.
    """
    search_path = str(ws_path(r"ModelsFromEngineers"))
    uel_files = glob.glob(os.path.join(search_path, "**", "*.uel"), recursive=True)
    
    unique_files = {}
    for f in uel_files:
        name = Path(f).name
        if name not in unique_files:
            unique_files[name] = f

    assert len(unique_files) >= 19, f"Expected at least 19 distinct macro files, found {len(unique_files)}"

    for name, fpath in unique_files.items():
        res = uel_parser.parse_uel_file(fpath)
        assert res["component_name"] is not None
        assert len(res["component_name"]) > 0
        assert res["macro_type"] in [
            "BASEPLATE", "STIFFENER", "GRATING_TREAD", "BEAM_COPE",
            "GUSSET_PLATE", "BEAM_STUB", "SPLICE_SLEEVE", "BRACING_CONNECTION",
            "TRANSPORT_LUG", "SHIM_PLATE", "CUSTOM_MACRO"
        ]
        assert res["raw_text_length"] > 0


def test_uel_macro_specific_files(uel_parser):
    """Tests key representative .uel files specifically."""
    base_dir = str(ws_path(r"ModelsFromEngineers/2451047(19-6)/PRS116-03(890-PR-003)"))
    
    # 1. ANCHOR.uel
    anchor_file = os.path.join(base_dir, "ANCHOR.uel")
    if os.path.exists(anchor_file):
        res = uel_parser.parse_uel_file(anchor_file)
        assert res["component_name"] == "ANCHOR"
        assert res["macro_type"] == "BASEPLATE"

    # 2. 2451_GratingTread.uel
    grating_file = os.path.join(base_dir, "2451_GratingTread.uel")
    if os.path.exists(grating_file):
        res = uel_parser.parse_uel_file(grating_file)
        assert "Grating" in res["component_name"]
        assert res["macro_type"] == "GRATING_TREAD"
        assert res["parameters_count"] > 0

    # 3. Stiffener.uel
    stiff_file = os.path.join(base_dir, "Stiffener.uel")
    if os.path.exists(stiff_file):
        res = uel_parser.parse_uel_file(stiff_file)
        assert "Stiffener" in res["component_name"]
        assert res["macro_type"] == "STIFFENER"
        assert res["parameters_count"] >= 4

    # 4. cope.uel
    cope_file = os.path.join(base_dir, "cope.uel")
    if os.path.exists(cope_file):
        res = uel_parser.parse_uel_file(cope_file)
        assert res["macro_type"] == "BEAM_COPE"
        assert res["parameters_count"] >= 3

    # 5. AP01.uel .. AP05.uel
    for ap_num in range(1, 6):
        ap_file = os.path.join(base_dir, f"AP0{ap_num}.uel")
        if os.path.exists(ap_file):
            res = uel_parser.parse_uel_file(ap_file)
            assert res["macro_type"] == "BASEPLATE"


# =============================================================================
# 7. Macro Auto-Attachment to Scene Members Tests
# =============================================================================

def test_uel_macro_attachment_by_category(uel_parser):
    target_column = {"id": 1, "name": "Col 1", "type": "COLUMN", "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000}
    target_beam = {"id": 2, "name": "Beam 1", "type": "BEAM", "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000, "dy": 300, "dz": 300}

    # Baseplate attachment to Column
    bp_macro = {"component_name": "AP01", "macro_type": "BASEPLATE"}
    bp_subs = uel_parser.apply_macro_to_member(bp_macro, target_column)
    assert len(bp_subs) >= 1
    assert any(s["type"] == "PLATE" for s in bp_subs)
    assert any(s["type"] == "BOLT" for s in bp_subs)

    # Stiffener attachment to Beam
    stiff_macro = {"component_name": "Stiffener", "macro_type": "STIFFENER"}
    stiff_subs = uel_parser.apply_macro_to_member(stiff_macro, target_beam)
    assert len(stiff_subs) == 2  # Left and right stiffeners

    # Grating Tread attachment
    tread_macro = {"component_name": "2451_GratingTread", "macro_type": "GRATING_TREAD"}
    tread_subs = uel_parser.apply_macro_to_member(tread_macro, target_beam)
    assert len(tread_subs) >= 2  # Tread plate + side cleats

    # Cope attachment
    cope_macro = {"component_name": "cope", "macro_type": "BEAM_COPE"}
    cope_subs = uel_parser.apply_macro_to_member(cope_macro, target_beam)
    assert len(cope_subs) == 1
    assert cope_subs[0]["type"] == "CUT_PLANE"

    # Transport lug attachment
    trans_macro = {"component_name": "transport", "macro_type": "TRANSPORT_LUG"}
    trans_subs = uel_parser.apply_macro_to_member(trans_macro, target_column)
    assert len(trans_subs) == 1
    assert "Transport Lug" in trans_subs[0]["name"]


def test_batch_attach_uel_macros_to_scene(uel_parser):
    model_folder = str(ws_path(r"ModelsFromEngineers/2451047(19-6)/PRS116-03(890-PR-003)"))
    if not os.path.exists(model_folder):
        pytest.skip("Models folder not available")

    scene_objects = [
        {"id": 1, "name": "Column C1", "type": "COLUMN", "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000},
        {"id": 2, "name": "Beam B1", "type": "BEAM", "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000, "dy": 300, "dz": 300}
    ]

    res = uel_parser.batch_attach_uel_macros(model_folder, scene_objects)
    assert res["parsed_macros_count"] >= 15
    assert res["generated_elements_count"] > 0
    assert len(scene_objects) > 2
