"""
tests/test_phase2_autoconnect_and_clearance.py

Automated Test Suite for Phase 2: Frame-Wide Auto-Connection Engine & Wrench Clearance Validator.
Verifies:
1. AISC 15th Edition Table 7-15 & EN 1090-2 Wrench Socket Clearance Validator (core/wrench_clearance.py)
   - Impact wrench socket clearance C1 and manual wrench clearance C2
   - Bolt-to-bolt pitch (2.67*d) and socket-to-socket clashes
   - Edge distance requirements (AISC Table J3.4)
   - Constructibility reports and recommendation engine
2. Parametric Component 142: Two-Sided Moment Endplate (core/connections.py & connection_solver.py)
   - Extended moment endplate geometry & DG4 flexural capacity
   - Automated column web continuity stiffener generation
   - Integrated wrench clearance check
3. Parametric Component 77: Beam & Column Splice (core/connections.py & connection_solver.py)
   - Flange splice plates & double web splice plates
   - Unequal section depth transition with automatic filler plates
   - Erection gap spacing
4. Rule-Based AutoConnectManager (core/auto_connect.py)
   - Prioritized rule matching across frame joints
   - Multi-tier, multi-member 3D steel portal frame automated connection
   - Secondary member cutbacks and scene object mutations
"""

import math
import pytest

from core.connections import (
    MomentEndplate,
    SpliceConnection,
    BoltGrade,
)
from core.connection_solver import (
    TeklaConnectionSolver,
    TeklaComponentType,
    IntersectionType,
    MemberInfo,
)
from core.wrench_clearance import (
    WrenchClearanceValidator,
    WrenchClearanceReport,
    ClearanceIssueType,
    ClearanceIssueSeverity,
    get_fastener_spec,
)
from core.auto_connect import (
    AutoConnectManager,
    AutoConnectRule,
    AutoConnectResult,
)


# ==============================================================================
# 1. AISC Table 7-15 Wrench Socket Clearance Validator Tests
# ==============================================================================

def test_wrench_clearance_nominal_specs():
    """Verify fastener clearance dimensions match AISC Table 7-15."""
    m20 = get_fastener_spec(20.0)
    assert m20.nominal_diameter == 20.0
    assert m20.clearance_c1_impact == 32.0   # 1-1/4" standard impact socket clearance
    assert m20.socket_outer_dia == 42.0     # ~1.65" socket OD
    assert m20.min_edge_distance_sheared == 32.0

    m24 = get_fastener_spec("1\"")
    assert m24.nominal_diameter == 24.0
    assert m24.clearance_c1_impact == 41.0   # 1-5/8" impact socket clearance


def test_wrench_clearance_pass():
    """Verify a properly detailed bolt pattern passes without clearance errors."""
    # 2 rows, 2 columns of M20 bolts on a 250x300 plate with 75mm pitch & 120mm gauge
    bolt_positions = [
        (-60.0, 75.0), (60.0, 75.0),
        (-60.0, 0.0),  (60.0, 0.0),
    ]
    # Obstacle is beam flange far away (150mm)
    obstacles = [{"name": "Top Flange", "y": 150.0}]
    plate_bounds = (-125.0, -50.0, 125.0, 125.0)

    report = WrenchClearanceValidator.validate_bolt_pattern(
        bolt_positions=bolt_positions,
        bolt_diameter=20.0,
        plate_bounds=plate_bounds,
        obstacles=obstacles
    )

    assert report.is_constructible is True
    assert report.error_count == 0
    assert report.warning_count == 0


def test_wrench_clearance_socket_interference():
    """Verify socket interference error is flagged when a bolt is too close to a flange face."""
    # Bolt positioned only 15mm below the flange face (M20 requires 32mm)
    bolt_positions = [(0.0, 135.0)]
    obstacles = [{"name": "Beam Top Flange", "y": 150.0, "type": "HORIZONTAL_PLANE"}]

    report = WrenchClearanceValidator.validate_bolt_pattern(
        bolt_positions=bolt_positions,
        bolt_diameter=20.0,
        obstacles=obstacles
    )

    assert report.is_constructible is False
    assert report.error_count >= 1
    issue = report.issues[0]
    assert issue.issue_type == ClearanceIssueType.SOCKET_INTERFERENCE
    assert issue.severity == ClearanceIssueSeverity.ERROR
    assert issue.available_clearance_mm == pytest.approx(15.0, abs=0.1)
    assert issue.deficit_mm == pytest.approx(17.0, abs=0.1)
    assert len(report.recommendations) > 0


def test_wrench_clearance_pitch_and_edge_deficits():
    """Verify minimum pitch and edge distance violations are caught."""
    # Two bolts placed at only 30mm pitch (M20 requires min 54mm pitch)
    # and placed 10mm from left edge (requires min 26mm)
    bolt_positions = [(10.0, 50.0), (10.0, 80.0)]
    plate_bounds = (0.0, 0.0, 200.0, 200.0)

    report = WrenchClearanceValidator.validate_bolt_pattern(
        bolt_positions=bolt_positions,
        bolt_diameter=20.0,
        plate_bounds=plate_bounds
    )

    assert report.is_constructible is False
    issue_types = [i.issue_type for i in report.issues]
    assert ClearanceIssueType.BOLT_TO_BOLT_PITCH in issue_types or ClearanceIssueType.SOCKET_TO_SOCKET_CLASH in issue_types
    assert ClearanceIssueType.EDGE_DISTANCE_DEFICIT in issue_types


# ==============================================================================
# 2. Parametric Component 142 (Moment Endplate) Tests
# ==============================================================================

def test_component_142_moment_endplate_generation():
    """Verify Component 142 generates extended endplate and column continuity stiffeners."""
    solver = TeklaConnectionSolver()

    col = MemberInfo(
        id=1, guid="col-1", name="Column C1", element_type="COLUMN",
        profile="W14X90", material="A992",
        start_point=(0.0, 0.0, 0.0), end_point=(0.0, 0.0, 4000.0), center_point=(0.0, 0.0, 2000.0),
        length=4000.0, depth=356.0, flange_width=368.0, flange_thick=18.0, web_thick=11.2
    )
    beam = MemberInfo(
        id=2, guid="beam-1", name="Moment Beam B1", element_type="BEAM",
        profile="W18X50", material="A992",
        start_point=(0.0, 0.0, 3000.0), end_point=(6000.0, 0.0, 3000.0), center_point=(3000.0, 0.0, 3000.0),
        length=6000.0, depth=457.0, flange_width=190.0, flange_thick=14.5, web_thick=9.0
    )

    conn = solver.generate_moment_endplate_142(
        primary_column=col,
        secondary_beam=beam,
        connection_point=(0.0, 0.0, 3000.0),
        plate_thickness=25.0,
        extension_length=65.0,
        bolt_diameter=24.0,
        has_continuity_plates=True
    )

    assert conn.component_number == TeklaComponentType.MOMENT_ENDPLATE_142
    assert conn.component_name == "Two-Sided Moment Endplate (142)"
    assert conn.primary_member_id == 1
    assert conn.secondary_member_id == 2

    # 1 Moment Endplate + 4 Continuity Stiffener Plates = 5 plates
    assert len(conn.plates) == 5
    endplate = conn.plates[0]
    assert endplate["type"] == "PLATE"
    assert "PL25" in endplate["profile"]
    # Total plate height = 457 + 2*65 = 587 mm
    assert endplate["dz"] == pytest.approx(587.0, abs=1.0)

    # Check continuity stiffeners (4 plates inside column web)
    stiffeners = [p for p in conn.plates if "Continuity Stiffener" in p["name"]]
    assert len(stiffeners) == 4

    # Check engineering flexural capacity
    checks = conn.engineering_checks
    assert checks["moment_capacity_knm"] > 100.0
    assert checks["has_continuity_plates"] is True
    assert checks["continuity_plate_count"] == 4


# ==============================================================================
# 3. Parametric Component 77 (Beam & Column Splice) Tests
# ==============================================================================

def test_component_77_column_splice_equal_sections():
    """Verify Component 77 generates flange & web splice plates for equal columns."""
    solver = TeklaConnectionSolver()

    col1 = MemberInfo(
        id=1, guid="col-1", name="Lower Column", element_type="COLUMN",
        profile="W14X90", material="A992",
        start_point=(0.0, 0.0, 0.0), end_point=(0.0, 0.0, 3000.0), center_point=(0.0, 0.0, 1500.0),
        length=3000.0, depth=356.0, flange_width=368.0, flange_thick=18.0, web_thick=11.2
    )
    col2 = MemberInfo(
        id=2, guid="col-2", name="Upper Column", element_type="COLUMN",
        profile="W14X90", material="A992",
        start_point=(0.0, 0.0, 3000.0), end_point=(0.0, 0.0, 6000.0), center_point=(0.0, 0.0, 4500.0),
        length=3000.0, depth=356.0, flange_width=368.0, flange_thick=18.0, web_thick=11.2
    )

    conn = solver.generate_splice_77(
        primary_member=col1,
        secondary_member=col2,
        location_point=(0.0, 0.0, 3000.0),
        splice_type="COLUMN_SPLICE"
    )

    assert conn.component_number == TeklaComponentType.SPLICE_77
    assert "Splice" in conn.component_name
    # 2 Flange Splice Plates + 2 Web Splice Plates = 4 plates (no fillers needed for equal sections)
    assert len(conn.plates) == 4
    assert conn.engineering_checks["has_filler_plates"] is False
    assert conn.engineering_checks["moment_capacity_knm"] > 0.0
    assert conn.engineering_checks["shear_capacity_kn"] > 0.0


def test_component_77_column_splice_unequal_sections_with_fillers():
    """Verify Component 77 automatically synthesizes filler plates for depth transitions."""
    solver = TeklaConnectionSolver()

    col_heavy = MemberInfo(
        id=1, guid="col-1", name="Heavy Lower Column", element_type="COLUMN",
        profile="W14X120", material="A992",
        start_point=(0.0, 0.0, 0.0), end_point=(0.0, 0.0, 3000.0), center_point=(0.0, 0.0, 1500.0),
        length=3000.0, depth=373.0, flange_width=373.0, flange_thick=24.0, web_thick=15.0
    )
    col_light = MemberInfo(
        id=2, guid="col-2", name="Light Upper Column", element_type="COLUMN",
        profile="W14X90", material="A992",
        start_point=(0.0, 0.0, 3000.0), end_point=(0.0, 0.0, 6000.0), center_point=(0.0, 0.0, 4500.0),
        length=3000.0, depth=356.0, flange_width=368.0, flange_thick=18.0, web_thick=11.2
    )

    conn = solver.generate_splice_77(
        primary_member=col_heavy,
        secondary_member=col_light,
        location_point=(0.0, 0.0, 3000.0),
        splice_type="COLUMN_SPLICE"
    )

    assert conn.component_number == TeklaComponentType.SPLICE_77
    # 2 Flange plates + 2 Web plates + 2 Filler plates = 6 plates
    assert len(conn.plates) == 6
    fillers = [p for p in conn.plates if "Filler Plate" in p["name"]]
    assert len(fillers) == 2
    assert conn.engineering_checks["has_filler_plates"] is True
    # Depth difference = 373 - 356 = 17mm -> 8.5mm filler per flange
    assert conn.engineering_checks["filler_plate_thickness_mm"] == pytest.approx(8.5, abs=0.5)


# ==============================================================================
# 4. Rule-Based AutoConnectManager Tests
# ==============================================================================

def test_autoconnect_rule_matching():
    """Verify rule prioritization and condition matching."""
    manager = AutoConnectManager()

    col = MemberInfo(
        id=1, guid="col-1", name="Column", element_type="COLUMN",
        profile="W14X90", material="A992",
        start_point=(0, 0, 0), end_point=(0, 0, 4000), center_point=(0, 0, 2000),
        length=4000, depth=356, flange_width=368, flange_thick=18, web_thick=11.2
    )
    beam_moment = MemberInfo(
        id=2, guid="bm-1", name="Moment Girder", element_type="BEAM",
        profile="W18X50", material="A992",
        start_point=(0, 0, 3000), end_point=(6000, 0, 3000), center_point=(3000, 0, 3000),
        length=6000, depth=457, flange_width=190, flange_thick=14.5, web_thick=9.0
    )

    # 1. Baseplate rule
    rule_base = manager.find_matching_rule(IntersectionType.COLUMN_BASE, col)
    assert rule_base is not None
    assert rule_base.component_type in (TeklaComponentType.BASEPLATE_1004, TeklaComponentType.STIFFENED_BASEPLATE_1042)

    # 2. Moment Connection rule
    rule_moment = manager.find_matching_rule(
        IntersectionType.BEAM_TO_COLUMN_FLANGE, col, beam_moment, joint_data={"is_moment": True}
    )
    assert rule_moment is not None
    assert rule_moment.component_type == TeklaComponentType.MOMENT_ENDPLATE_142

    # 3. Standard Shear Connection rule
    rule_shear = manager.find_matching_rule(
        IntersectionType.BEAM_TO_COLUMN_WEB, col, beam_moment, joint_data={"is_moment": False}
    )
    assert rule_shear is not None
    assert rule_shear.component_type == TeklaComponentType.SHEAR_TAB_146


def test_autoconnect_full_portal_frame():
    """
    Simulates a multi-tier steel portal frame:
    - 2 Column Bases at Z=0 -> Baseplates
    - 2 Colinear Columns meeting at Z=3000 -> Column Splice (77)
    - 1 Moment Beam framing into Column Flange -> Moment Endplate (142)
    - 1 Infill Beam framing into Girder -> Shear Tab with Cope (146)
    """
    manager = AutoConnectManager()

    scene_objects = [
        # Lower Column 1
        {
            "id": 1, "name": "Lower Column C1", "type": "COLUMN", "profile": "W14X90", "material": "A992",
            "start_point": (0.0, 0.0, 0.0), "end_point": (0.0, 0.0, 3000.0),
            "cx": 0.0, "cy": 0.0, "cz": 1500.0, "dx": 368.0, "dy": 356.0, "dz": 3000.0
        },
        # Upper Column 1 (colinear with Lower Column 1)
        {
            "id": 2, "name": "Upper Column C1", "type": "COLUMN", "profile": "W14X90", "material": "A992",
            "start_point": (0.0, 0.0, 3000.0), "end_point": (0.0, 0.0, 6000.0),
            "cx": 0.0, "cy": 0.0, "cz": 4500.0, "dx": 368.0, "dy": 356.0, "dz": 3000.0
        },
        # Column 2
        {
            "id": 3, "name": "Column C2", "type": "COLUMN", "profile": "W14X90", "material": "A992",
            "start_point": (6000.0, 0.0, 0.0), "end_point": (6000.0, 0.0, 6000.0),
            "cx": 6000.0, "cy": 0.0, "cz": 3000.0, "dx": 368.0, "dy": 356.0, "dz": 6000.0
        },
        # Main Moment Beam (frames from Col 1 to Col 2 at Z=3000)
        {
            "id": 4, "name": "Moment Girder B1", "type": "BEAM", "profile": "W18X50", "material": "A992",
            "start_point": (0.0, 0.0, 3000.0), "end_point": (6000.0, 0.0, 3000.0),
            "cx": 3000.0, "cy": 0.0, "cz": 3000.0, "dx": 6000.0, "dy": 190.0, "dz": 457.0,
            "is_moment": True
        },
        # Infill Secondary Beam (frames into Main Girder at X=3000)
        {
            "id": 5, "name": "Infill Beam B2", "type": "BEAM", "profile": "W12X26", "material": "A992",
            "start_point": (3000.0, 0.0, 3000.0), "end_point": (3000.0, 5000.0, 3000.0),
            "cx": 3000.0, "cy": 2500.0, "cz": 3000.0, "dx": 165.0, "dy": 5000.0, "dz": 310.0
        }
    ]

    initial_count = len(scene_objects)
    result = manager.auto_connect_frame(scene_objects)

    # Verify multiple connections were generated across the frame
    assert result.total_connections >= 4

    comp_types = [c.component_number for c in result.connections]
    # Check that Baseplates, Splices, and Shear Tabs were assigned
    assert TeklaComponentType.BASEPLATE_1004 in comp_types or TeklaComponentType.STIFFENED_BASEPLATE_1042 in comp_types
    assert TeklaComponentType.SPLICE_77 in comp_types
    assert TeklaComponentType.SHEAR_TAB_146 in comp_types or TeklaComponentType.MOMENT_ENDPLATE_142 in comp_types

    # Verify plates were generated and appended to scene_objects
    assert result.total_plates_created > 0
    assert len(scene_objects) > initial_count
    assert any(obj.get("type") == "PLATE" for obj in scene_objects)

    # Verify summary text
    summary_text = result.summary()
    assert "NEXTRUCTURES AUTOCONNECT SUMMARY" in summary_text
    assert "Total Connections Solved" in summary_text
