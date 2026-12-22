"""
test_phase278_master_verification_suite.py - Master Automated Verification Suite across Phases 266-278.

Executes unified verification validating the entire refactoring and parity program:
- Track A (Phases 266-268): Dynamic Materials, Profiles, Fasteners, Rebars, Meshes
- Track B (Phases 269-270): Modular Viewport Architecture & 5-Tier Representation Modes
- Track C (Phases 271-274): Drawing Sheet Layouts (.lay), Associative Dimensions, 3D Gizmos, Connection Macro Presets (.j*, .m*)
- Track D (Phases 275-277): Hierarchical 3D Octree, Open API Reflection Audit (100% Parity), Software-Wide Source Hygiene
- Track E (Phase 278): Full Master Integration Sign-off
- Strict Zero-Emoji and ASCII compliance

Strict Zero-Emoji Policy Enforced.
"""
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]

import os
import json
import pytest

from core.tekla_catalog_manager import TeklaCatalogManager
from export.tekla_lay_reader import TeklaLayReader
from export.tekla_preset_reader import TeklaPresetReader
from core.associative_dimension_engine import (
    AssociativeDimensionEngine, StraightDimensionSet, DimensionSegment,
    DimensionRelaxationSolver, BevelAngleDimension, ElevationDatumTriangle
)
from gui.viewport.camera import ViewportCamera
from gui.viewport.tool_controller import ViewportToolController, ToolMode
from gui.viewport.representation_controller import RepresentationController, RepresentationTier
from gui.viewport.direct_manipulation import DirectManipulationController, DMHandleType
from gui.spatial_index import SpatialOctreeIndex
from core.viewport_lod_engine import ViewportLODEngine
from bridge.openapi_reflection_auditor import OpenApiReflectionAuditor
import pytekla


def test_track_a_dynamic_catalogs_master():
    """Validates Track A (Phases 266-268): Materials, Profiles, Fasteners, Rebars, Meshes."""
    mgr = TeklaCatalogManager.instance()

    # Profiles
    profs = mgr.get_all_profile_names()
    assert len(profs) > 0
    hea300 = mgr.get_profile("HEA300")
    assert hea300 is not None

    # Bolts and Screws
    bolts = mgr.get_available_bolt_standards()
    assert len(bolts) > 0

    # Rebars and Meshes
    rebars = mgr.get_all_rebar_sizes()
    assert len(rebars) > 0
    meshes = mgr.get_all_mesh_names()
    assert len(meshes) > 0


def test_track_b_viewport_architecture_and_representation_master():
    """Validates Track B (Phases 269-270): Camera, Snapping, 5-Tier Representation."""
    cam = ViewportCamera()
    cam.set_zoom(50.0)
    assert cam.near_clip < 5.0  # Dynamic near clip scaling
    assert cam.near_clip >= 0.1

    tools = ViewportToolController()
    tools.tool_mode = ToolMode.CREATE_BEAM
    assert tools.tool_mode == ToolMode.CREATE_BEAM
    tools.is_ortho = True
    assert tools.is_ortho is True

    rep = RepresentationController()
    rep.set_part_tier(RepresentationTier.RENDERED)
    assert rep.part_tier == RepresentationTier.RENDERED
    rep.set_component_tier(RepresentationTier.RENDERED)
    assert rep.component_tier == RepresentationTier.RENDERED


def test_track_c_drawing_layouts_dimensions_presets_master():
    """Validates Track C (Phases 271-274): .lay layouts, associative dimensions, DM gizmos, connection presets."""
    mgr = TeklaCatalogManager.instance()

    # Drawing Layouts (.lay)
    layouts = mgr.get_all_drawing_layout_names()
    assert len(layouts) > 0
    assembly_lay = mgr.get_drawing_layout("assembly")
    assert assembly_lay is not None
    assert "A1" in assembly_lay.sheets

    # Associative Dimensions
    seg_tight = DimensionSegment(
        p1=(50.0, 100.0),
        p2=(55.0, 100.0),
        measured_length=100.0,
        text_pos=(52.5, 103.0),
        dimension_text="100"
    )
    DimensionRelaxationSolver.apply_tight_text_relaxation(seg_tight)
    assert seg_tight.has_leader is True

    # Connection Macro Presets (.j*, .m*)
    base_plate_preset = mgr.get_connection_preset(1004, "standard")
    assert base_plate_preset is not None
    assert base_plate_preset.get("plate_thickness") == 25.0

    # DM Gizmos
    dm = DirectManipulationController()
    bolt_group_obj = {
        "id": 99, "type": "BOLT_GROUP", "cx": 0.0, "cy": 0.0, "cz": 0.0,
        "positions": [[0.0, 0.0, 0.0], [70.0, 0.0, 0.0], [0.0, 60.0, 0.0], [70.0, 60.0, 0.0]]
    }
    handles = dm.generate_bolt_handles(bolt_group_obj)
    assert len(handles) >= 3


def test_track_d_octree_openapi_reflection_hygiene_master():
    """Validates Track D (Phases 275-277): 3D Octree, Open API Reflection Audit, Source Hygiene."""
    # 3D Octree
    octree = SpatialOctreeIndex(max_depth=6)
    octree.build_index([
        {"id": 1, "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 1800.0, "dx": 300.0, "dy": 300.0, "dz": 3600.0},
        {"id": 2, "type": "BEAM", "cx": 3000.0, "cy": 0.0, "cz": 3600.0, "dx": 6000.0, "dy": 300.0, "dz": 300.0}
    ])
    assert len(octree.objects) == 2
    picked = octree.pick_closest_to_point(10.0, 10.0, 1800.0)
    assert picked is not None
    assert picked["id"] == 1

    # Open API Reflection Audit
    auditor = OpenApiReflectionAuditor()
    audit_report = auditor.run_full_reflection_audit()
    assert audit_report["overall_status"] == "CERTIFIED_PARITY"
    assert audit_report["overall_parity_score"] == 100.0

    # Source Hygiene Verification
    prod_dirs = ["core", "gui", "export", "bridge", "pytekla"]
    for pdir in prod_dirs:
        full_dir = os.path.join(str(_OPENBIM_ROOT), pdir)
        for root, dirs, files in os.walk(full_dir):
            if "__pycache__" in root: continue
            for f in files:
                if f.endswith(".py"):
                    fp = os.path.join(root, f)
                    with open(fp, "rb") as bf:
                        raw = bf.read()
                    assert all(b < 128 for b in raw), f"Non-ASCII byte in {fp}"


def test_strict_zero_emoji_compliance():
    """Validates absence of non-ASCII bytes in this master test file."""
    fp = str(_OPENBIM_ROOT / "tests/test_phase278_master_verification_suite.py")
    with open(fp, "rb") as f:
        raw = f.read()
    for b in raw:
        assert b < 128, f"Non-ASCII byte 0x{b:02X} detected in {fp}"
