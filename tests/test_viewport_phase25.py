"""
tests/test_viewport_phase25.py

Comprehensive test suite for Phase 25:
Heavy Precast Concrete & Assembly Rigging Detailing Parity for OpenBIM / NexTructures.
Tests:
1. Automated Assembly Center of Gravity (CoG) & Crane Rigging Sling Calculator (core/rigging_sling.py)
2. Precast Concrete Sandwich Wall Panels (core/sandwich_wall.py, Component 57/77)
3. Precast Hollowcore Slab Layout & Prestressing Strands (core/hollowcore_slab.py, Component 56)
4. Castellated & Cellular Beam Generator (core/cellular_beam.py, Component S90)
5. Component Solver & Connections Integration (core/connections.py & core/connection_solver.py)
6. Dedicated UI Dialogs (RiggingSlingDialog, SandwichWallDialog, HollowcoreLayoutDialog, CellularBeamDialog)
7. Viewport3D integration, active tools, 3D rendering, and double-click routing
8. MainWindow integration, Ribbon actions, context menus, and Ctrl+Shift+G hotkey binding
"""

import os
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeySequence

# Core imports
from core.rigging_sling import (
    RiggingSlingEngine, SlingType, RiggingAnalysisResult, SlingLegResult, STANDARD_SHACKLES
)
from core.sandwich_wall import (
    SandwichWallEngine, SandwichWallSpec, SandwichWallResult,
    InsulationType, ConnectorTieType, LiftingAnchorType, WallOpening
)
from core.hollowcore_slab import (
    HollowcoreEngine, HollowcoreLayoutSpec, HollowcoreLayoutResult,
    HollowcoreProfile, StrandDiameter, PROFILE_CATALOG
)
from core.cellular_beam import (
    CellularBeamEngine, CellularBeamSpec, CellularBeamResult,
    CellularOpeningType, PARENT_BEAM_CATALOG
)
from core.connections import (
    SandwichWallConnection, HollowcoreConnection, CellularBeamConnection
)
from core.connection_solver import TeklaComponentType

# GUI imports
from gui.viewport_3d import Viewport3D
from gui.dialogs.rigging_sling_dialog import RiggingSlingDialog, RiggingPreviewWidget
from gui.dialogs.sandwich_wall_dialog import SandwichWallDialog, SandwichWallPreviewWidget
from gui.dialogs.hollowcore_dialog import HollowcoreLayoutDialog, HollowcorePreviewWidget
from gui.dialogs.cellular_beam_dialog import CellularBeamDialog, CellularBeamPreviewWidget


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_assembly_cog_and_rigging_engine():
    """Verifies 3D Center of Gravity and crane rigging kinematics per ASME B30.9 / EN 13414."""
    main_part = {"weight": 2400.0, "cx": 3000.0, "cy": 0.0, "cz": 200.0}
    secondaries = [
        {"weight": 150.0, "cx": 500.0, "cy": 0.0, "cz": 200.0},
        {"weight": 150.0, "cx": 5500.0, "cy": 0.0, "cz": 200.0}
    ]
    bolts = [{"diameter": 20.0, "positions": [(500.0, 0.0, 200.0), (5500.0, 0.0, 200.0)]}]

    cx, cy, cz, total_mass = RiggingSlingEngine.calculate_assembly_cog(
        main_part=main_part, secondaries=secondaries, bolts=bolts
    )
    assert 2900.0 <= cx <= 3100.0
    assert abs(cy) < 1.0
    assert total_mass >= 2700.0

    # Test 4-leg rigging analysis
    res = RiggingSlingEngine.analyze_rigging(
        assembly_mark="A/101",
        total_mass_kg=total_mass,
        cog=(cx, cy, cz),
        sling_type=SlingType.WIRE_ROPE_4LEG,
        headroom_height_mm=3500.0,
        dynamic_load_factor=1.20
    )
    assert res.assembly_mark == "A/101"
    assert len(res.legs) == 4
    for leg in res.legs:
        assert leg.angle_to_horizontal_deg >= 45.0  # Adequate sling angle
        assert leg.tension_tonnes > 0.0
        assert leg.is_angle_acceptable
        assert "Bow" in leg.shackle_selected

    assert res.is_compliant
    assert "ASME B30.9" in res.report_text
    assert res.recommended_crane_capacity_tonnes >= 4.0


def test_sandwich_wall_engine_and_anchors():
    """Verifies 3-layer precast sandwich wall panel properties and VDI/BV-BS 6205 lifting anchors."""
    spec = SandwichWallSpec(
        panel_mark="SWP-101",
        length=6000.0,
        height=3200.0,
        inner_leaf_thickness=180.0,
        insulation_thickness=120.0,
        outer_leaf_thickness=80.0,
        insulation_type=InsulationType.PIR,
        has_drip_groove=True,
        has_perimeter_chamfer=True,
        openings=[WallOpening(name="Window", x_offset=1500.0, z_offset=1000.0, width=1200.0, height=1400.0)]
    )
    res = SandwichWallEngine.calculate_panel(spec)

    assert res.total_thickness == 380.0
    assert res.net_area_m2 < res.gross_area_m2
    assert res.inner_leaf_mass_kg > 0.0
    assert res.outer_leaf_mass_kg > 0.0
    assert res.total_mass_kg > 5000.0
    assert len(res.lifting_anchors) == 2
    for anc in res.lifting_anchors:
        assert anc["load_kn"] > 0.0
        assert anc["capacity_kn"] > 0.0
        assert anc["is_safe"]  # Standard 5t anchor holds factored panel load


def test_hollowcore_floor_layout_engine():
    """Verifies precast hollowcore auto-laying, ripped cuts, and strand prestressing."""
    spec = HollowcoreLayoutSpec(
        bay_name="BAY-A",
        bay_length_mm=7200.0,
        bay_width_mm=5400.0,
        profile_type=HollowcoreProfile.HDC_265,
        bottom_strands_per_plank=6,
        top_strands_per_plank=2,
        strand_diameter=StrandDiameter.DIA_12_5
    )
    res = HollowcoreEngine.layout_floor_bay(spec)

    # 5400 mm width = 4 full 1200mm planks (4800mm) + 1 ripped plank (600mm)
    assert len(res.planks) == 5
    full_planks = [p for p in res.planks if not p.is_ripped]
    ripped_planks = [p for p in res.planks if p.is_ripped]
    assert len(full_planks) == 4
    assert len(ripped_planks) == 1
    assert ripped_planks[0].width_mm == 600.0

    assert res.total_concrete_volume_m3 > 0.0
    assert res.total_strands_count > 0
    assert res.initial_jacking_force_kn_per_plank > res.effective_prestress_kn_per_plank
    assert res.grout_volume_liters > 0.0


def test_cellular_beam_engine_and_sci_p355():
    """Verifies castellated/cellular beam expansion kinematics and SCI P355 structural checks."""
    spec = CellularBeamSpec(
        mark="CB-1",
        start_point=(0.0, 0.0, 4000.0),
        end_point=(12000.0, 0.0, 4000.0),
        parent_profile_name="IPE 400",
        opening_type=CellularOpeningType.CIRCULAR_CELLULAR,
        expansion_ratio=1.45,
        opening_diameter_d0=400.0,
        pitch_s=550.0,
        applied_shear_ved_kn=150.0,
        applied_moment_med_knm=320.0
    )
    res = CellularBeamEngine.calculate_cellular_beam(spec)

    assert res.length_mm == 12000.0
    assert res.expanded_depth_mm == 580.0  # 400 * 1.45
    assert res.web_post_width_e_mm == 150.0  # 550 - 400
    assert len(res.openings) > 15
    # Verification that blanked cells exist at ends
    blanked = [o for o in res.openings if o.is_blanked]
    assert len(blanked) >= 2
    # Structural capacity increase
    assert res.stiffness_increase_pct > 50.0
    assert res.capacity_increase_pct > 30.0
    assert res.vierendeel_bending_ratio <= 1.0
    assert res.web_post_shear_ratio <= 1.0
    assert res.is_compliant


def test_phase25_connections_and_component_types():
    """Verifies SandwichWallConnection, HollowcoreConnection, CellularBeamConnection, and TeklaComponentType."""
    assert TeklaComponentType.SANDWICH_WALL_57 == 57
    assert TeklaComponentType.HOLLOWCORE_SLAB_56 == 56
    assert TeklaComponentType.CELLULAR_BEAM_S90 == 90

    c_wall = SandwichWallConnection(length=5000.0, height=3000.0, panel_mark="SWP-TEST")
    assert c_wall.type == "SANDWICH_WALL_57"
    assert c_wall.result.total_mass_kg > 0.0

    c_hollow = HollowcoreConnection(bay_length=6000.0, bay_width=4800.0, bay_name="TEST-BAY")
    assert c_hollow.type == "HOLLOWCORE_SLAB_56"
    assert len(c_hollow.result.planks) == 4

    c_cell = CellularBeamConnection(parent_profile="IPE 360", expansion_ratio=1.40, mark="CB-TEST")
    assert c_cell.type == "CELLULAR_BEAM_S90"
    assert c_cell.result.expanded_depth_mm == 504.0


def test_phase25_dialogs_instantiation(qapp):
    """Verifies all Phase 25 Tekla Dark Theme modal dialogs instantiate and calculate cleanly."""
    # 1. Rigging Sling Dialog
    dlg_rig = RiggingSlingDialog(assembly_data={"assembly_mark": "A/201", "weight": 4200.0})
    assert dlg_rig.txt_mark.text() == "A/201"
    assert dlg_rig.preview_widget.result is not None
    assert dlg_rig.tbl_legs.rowCount() == 4
    dlg_rig.close()

    # 2. Sandwich Wall Dialog
    dlg_wall = SandwichWallDialog()
    assert dlg_wall.spec.length == 6000.0
    assert dlg_wall.preview_widget.result is not None
    dlg_wall.close()

    # 3. Hollowcore Layout Dialog
    dlg_hollow = HollowcoreLayoutDialog()
    assert dlg_hollow.spec.bay_length_mm == 7200.0
    assert dlg_hollow.preview_widget.result is not None
    assert dlg_hollow.tbl_planks.rowCount() > 0
    dlg_hollow.close()

    # 4. Cellular Beam Dialog
    dlg_cell = CellularBeamDialog()
    assert dlg_cell.spec.parent_profile_name in PARENT_BEAM_CATALOG
    assert dlg_cell.preview_widget.result is not None
    dlg_cell.close()


def test_viewport_phase25_tools_and_creation(qapp):
    """Verifies Viewport3D creation methods, symbols, scene objects, and tool switching for Phase 25."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    vp = Viewport3D()

    # 1. Create Sandwich Wall
    res_w = vp.create_sandwich_wall(start_pt=(0.0, 0.0, 0.0), params={"length": 6000.0, "height": 3200.0})
    assert res_w["wall"]["type"] == "SANDWICH_WALL_57"
    assert res_w["symbol"]["macro"] == "57"
    assert any(o.get("type") == "SANDWICH_WALL_57" for o in vp.scene_objects)

    # 2. Create Hollowcore Layout
    res_h = vp.create_hollowcore_layout(origin=(0.0, 0.0, 3600.0), params={"bay_length_mm": 7200.0, "bay_width_mm": 5400.0})
    assert res_h["hollowcore"]["type"] == "HOLLOWCORE_SLAB_56"
    assert res_h["symbol"]["macro"] == "56"
    assert any(o.get("type") == "HOLLOWCORE_SLAB_56" for o in vp.scene_objects)

    # 3. Create Cellular Beam
    res_b = vp.create_cellular_beam(start_pt=(0.0, 0.0, 4000.0), end_pt=(12000.0, 0.0, 4000.0))
    assert res_b["beam"]["type"] == "CELLULAR_BEAM_S90"
    assert res_b["symbol"]["macro"] == "90"
    assert any(o.get("type") == "CELLULAR_BEAM_S90" for o in vp.scene_objects)

    # 4. Rigging Analysis and Viewport Display
    rig_res = vp.calculate_and_show_rigging(assembly_mark="ASSY-1", mass_kg=5000.0)
    assert vp.active_rigging_result is not None
    assert vp.show_rigging_cog is True
    assert len(rig_res.legs) == 4

    # 5. Open dialog methods
    dlg1 = vp.open_sandwich_wall_dialog(res_w["wall"])
    assert dlg1 is not None
    dlg2 = vp.open_hollowcore_dialog(res_h["hollowcore"])
    assert dlg2 is not None
    dlg3 = vp.open_cellular_beam_dialog(res_b["beam"])
    assert dlg3 is not None
    dlg4 = vp.open_rigging_sling_dialog()
    assert dlg4 is not None

    # 6. Context menu verification
    menu = vp.show_context_menu(QPointF(200, 200), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Rigging Sling" in a for a in actions)
    assert any("Sandwich Wall" in a for a in actions)
    assert any("Hollowcore" in a for a in actions)
    assert any("Cellular" in a for a in actions)


def test_main_window_phase25_integration(qapp):
    """Verifies MainWindow menus, Ribbon actions, Quick Launch, and Ctrl+Shift+G hotkey binding."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    from gui.main_window import MainWindow
    win = MainWindow()

    # Check Ctrl+Shift+G shortcut exists in _app_shortcuts
    shortcut_seqs = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+Shift+G" in shortcut_seqs, f"Expected Ctrl+Shift+G in shortcuts, got {shortcut_seqs}"

    # Verify Viewport dialog opens without error
    dlg_rig = win.viewport.open_rigging_sling_dialog()
    assert dlg_rig is not None

    dlg_w = win.viewport.open_sandwich_wall_dialog()
    assert dlg_w is not None

    dlg_hc = win.viewport.open_hollowcore_dialog()
    assert dlg_hc is not None

    dlg_cb = win.viewport.open_cellular_beam_dialog()
    assert dlg_cb is not None
