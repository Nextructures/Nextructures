"""
tests/test_phase4_magnetic_grids_and_phasing.py

Automated Test Suite for Phase 4: Project Coordination & Magnetic Model Controls.
Verifies:
1. Magnetic Grids & Constraint Propagation Engine (core/magnetic_grid.py):
   - Automated handle binding (START, END, CENTER) within tolerance.
   - Dynamic grid line translation: moving grid line stretches beams and shifts columns.
   - Eccentric offset preservation during grid movement.
   - Bay spacing adjustment and downstream propagation.
2. 3D Construction Phasing & 4D Erection Tiers (core/erection_phasing.py):
   - Tier creation and erection status lifecycle (PLANNED -> ERECTED -> TORQUED_APPROVED).
   - 4D viewport color mapping by erection status and phase tier.
   - Material quantity takeoff (QTO) tonnage, piece count, and bolt counts.
   - Phase shipping transmittal generation and crane pick weight validation.
3. Multi-User Model Domains & Lock Manager (core/multiuser_lock_manager.py):
   - Domain checkout by Phase, Assembly Mark prefix, and Object ID.
   - Conflict detection preventing overlapping checkouts between detailers.
   - Mutation permission validation and edit violation alerts.
   - Central team coordination dashboard.
"""

import math
import pytest

from core.grid_system import GridSystem
from core.magnetic_grid import (
    MagneticGridManager,
    MagneticBinding,
    HandleType,
    GridAxis,
    GridMutationReport,
)
from core.erection_phasing import (
    ErectionPhasingManager,
    ErectionTier,
    ErectionStatus,
    PhaseQuantityTakeoff,
    STATUS_COLOR_PALETTE,
    PHASE_PALETTE,
)
from core.multiuser_lock_manager import (
    MultiUserLockManager,
    LockDomainType,
    DomainLockRecord,
    ConflictAlert,
)


# ==============================================================================
# 1. Magnetic Grids & Constraint Propagation Tests
# ==============================================================================

def test_magnetic_grid_auto_binding():
    """Verify automatic binding of beam and column handles to intersecting grid lines."""
    # Create 2x2 grid: Grid A at X=0, Grid B at X=6000; Axis 1 at Y=0, Axis 2 at Y=6000
    grid = GridSystem.create_rectangular_grid(
        x_count=2, x_spacing=6000.0,
        y_count=2, y_spacing=6000.0,
        x_labels=["A", "B"],
        y_labels=["1", "2"]
    )

    scene_objects = [
        # Column at (0, 0)
        {
            "id": "C1",
            "name": "C1",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 4000.0),
            "width": 300.0,
            "height": 300.0,
        },
        # Column at (6000, 0)
        {
            "id": "C2",
            "name": "C2",
            "start_point": (6000.0, 0.0, 0.0),
            "end_point": (6000.0, 0.0, 4000.0),
            "width": 300.0,
            "height": 300.0,
        },
        # Roof Beam from (0, 0, 4000) to (6000, 0, 4000)
        {
            "id": "B1",
            "name": "B1",
            "start_point": (0.0, 0.0, 4000.0),
            "end_point": (6000.0, 0.0, 4000.0),
            "dx": 6000.0,
            "width": 200.0,
            "height": 300.0,
        }
    ]

    mgr = MagneticGridManager(tolerance=50.0)
    bound_count = mgr.auto_bind_scene(scene_objects, grid)

    assert bound_count >= 6

    # Verify Beam B1 bindings:
    b1_bindings = mgr.get_object_bindings("B1")
    # Start of B1 should be bound to Grid A (X-axis)
    b1_start_x = [b for b in b1_bindings if b.handle == HandleType.START and b.axis == GridAxis.X]
    assert len(b1_start_x) == 1
    assert b1_start_x[0].grid_label == "A"
    assert math.isclose(b1_start_x[0].offset, 0.0, abs_tol=1e-3)

    # End of B1 should be bound to Grid B (X-axis)
    b1_end_x = [b for b in b1_bindings if b.handle == HandleType.END and b.axis == GridAxis.X]
    assert len(b1_end_x) == 1
    assert b1_end_x[0].grid_label == "B"
    assert math.isclose(b1_end_x[0].offset, 0.0, abs_tol=1e-3)


def test_magnetic_grid_line_translation_and_beam_stretch():
    """
    Verify that shifting Grid B by +500mm stretches connecting beam B1 and
    translates Column C2 while leaving Column C1 stationary.
    """
    grid = GridSystem.create_rectangular_grid(
        x_count=2, x_spacing=6000.0,
        y_count=2, y_spacing=6000.0,
        x_labels=["A", "B"],
        y_labels=["1", "2"]
    )

    col1 = {
        "id": "C1",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (0.0, 0.0, 4000.0),
        "dx": 4000.0,
    }
    col2 = {
        "id": "C2",
        "start_point": (6000.0, 0.0, 0.0),
        "end_point": (6000.0, 0.0, 4000.0),
        "dx": 4000.0,
    }
    beam1 = {
        "id": "B1",
        "start_point": (0.0, 0.0, 4000.0),
        "end_point": (6000.0, 0.0, 4000.0),
        "dx": 6000.0,
    }

    scene = [col1, col2, beam1]
    mgr = MagneticGridManager(tolerance=50.0)
    mgr.auto_bind_scene(scene, grid)

    # Move Grid B from X=6000 to X=6500 (+500mm)
    report = mgr.move_grid_line(grid, "B", 6500.0, scene)

    assert report.delta == 500.0
    assert report.grid_label == "B"
    assert report.axis == GridAxis.X
    assert "B1" in report.stretched_members
    assert "C2" in report.shifted_members

    # Check Beam B1 geometry
    assert math.isclose(beam1["start_point"][0], 0.0, abs_tol=1e-3)
    assert math.isclose(beam1["end_point"][0], 6500.0, abs_tol=1e-3)
    assert math.isclose(beam1["dx"], 6500.0, abs_tol=1e-3)

    # Check Column C2 geometry (shifted to X=6500)
    assert math.isclose(col2["start_point"][0], 6500.0, abs_tol=1e-3)
    assert math.isclose(col2["end_point"][0], 6500.0, abs_tol=1e-3)

    # Check Column C1 (unaffected, remains at X=0)
    assert math.isclose(col1["start_point"][0], 0.0, abs_tol=1e-3)


def test_magnetic_grid_eccentric_offset_preservation():
    """Verify that members positioned with an intentional offset from a grid retain their offset."""
    grid = GridSystem.create_rectangular_grid(
        x_count=2, x_spacing=6000.0,
        y_count=2, y_spacing=6000.0,
        x_labels=["A", "B"],
        y_labels=["1", "2"]
    )

    # Fascia beam positioned 100mm outside Grid B (at X=6100)
    fascia = {
        "id": "FASCIA",
        "start_point": (6100.0, 0.0, 4000.0),
        "end_point": (6100.0, 6000.0, 4000.0),
        "dx": 6000.0,
    }

    scene = [fascia]
    mgr = MagneticGridManager(tolerance=150.0)  # Tolerance large enough to catch 100mm offset
    mgr.auto_bind_scene(scene, grid)

    # Check binding offset
    b_list = mgr.get_object_bindings("FASCIA")
    b_x = [b for b in b_list if b.axis == GridAxis.X and b.grid_label == "B"]
    assert len(b_x) >= 1
    assert math.isclose(b_x[0].offset, 100.0, abs_tol=1e-3)

    # Move Grid B to X=7000
    mgr.move_grid_line(grid, "B", 7000.0, scene)

    # Fascia beam must now be at X = 7000 + 100 = 7100mm!
    assert math.isclose(fascia["start_point"][0], 7100.0, abs_tol=1e-3)
    assert math.isclose(fascia["end_point"][0], 7100.0, abs_tol=1e-3)


def test_magnetic_grid_adjust_bay_spacing():
    """Verify bay spacing adjustment helper."""
    grid = GridSystem.create_rectangular_grid(
        x_count=3, x_spacing=6000.0,
        y_count=2, y_spacing=6000.0,
        x_labels=["A", "B", "C"],
        y_labels=["1", "2"]
    )

    beam = {
        "id": "B1",
        "start_point": (0.0, 0.0, 3000.0),
        "end_point": (6000.0, 0.0, 3000.0),
        "dx": 6000.0,
    }
    scene = [beam]
    mgr = MagneticGridManager(tolerance=50.0)
    mgr.auto_bind_scene(scene, grid)

    # Adjust bay A-B to 7200mm
    report = mgr.adjust_bay_spacing(grid, "A", "B", 7200.0, scene)
    assert report.new_coordinate == 7200.0
    assert math.isclose(beam["dx"], 7200.0, abs_tol=1e-3)


# ==============================================================================
# 2. 3D Construction Phasing & 4D Erection Tiers Tests
# ==============================================================================

def test_erection_phasing_tiers_and_lifecycle():
    """Verify erection tier management and status lifecycle."""
    mgr = ErectionPhasingManager()

    # Check default tiers
    tiers = mgr.get_all_tiers()
    assert len(tiers) >= 4
    assert tiers[0].phase_number == 1
    assert "Substructure" in tiers[0].name

    # Create new tier
    t5 = mgr.create_tier(
        phase_number=5,
        name="Tier 5 - Canopy & Architectural Metalwork",
        status=ErectionStatus.PLANNED,
        target_date="2026-11-15",
        lot_number="LOT-05"
    )
    assert t5.phase_number == 5
    assert mgr.get_tier(5) is not None

    # Assign members and transition status
    scene = [
        {"id": "M1", "phase": 1},
        {"id": "M2", "phase": 1},
    ]

    mgr.assign_members_to_tier(scene, ["M1", "M2"], 5)
    assert scene[0]["phase"] == 5
    assert scene[1]["phase"] == 5

    mgr.set_member_status(scene, ["M1"], ErectionStatus.ERECTED)
    assert scene[0]["erection_status"] == ErectionStatus.ERECTED.value


def test_erection_phasing_4d_color_mapping():
    """Verify 4D viewport color assignment by erection status and phase tier."""
    mgr = ErectionPhasingManager()

    scene = [
        {"id": "C101", "phase": 1, "erection_status": ErectionStatus.ERECTED.value},
        {"id": "B101", "phase": 2, "erection_status": ErectionStatus.IN_FABRICATION.value},
        {"id": "B102", "phase": 2, "erection_status": ErectionStatus.PLANNED.value},
    ]

    # Status mode color map
    status_map = mgr.get_4d_color_map(scene, mode="STATUS")
    assert status_map["C101"] == STATUS_COLOR_PALETTE[ErectionStatus.ERECTED]
    assert status_map["B101"] == STATUS_COLOR_PALETTE[ErectionStatus.IN_FABRICATION]
    assert status_map["B102"] == STATUS_COLOR_PALETTE[ErectionStatus.PLANNED]

    # Phase mode color map
    phase_map = mgr.get_4d_color_map(scene, mode="PHASE")
    assert phase_map["C101"] == mgr.get_tier(1).color_hex
    assert phase_map["B101"] == mgr.get_tier(2).color_hex


def test_erection_phasing_qto_and_shipping_manifest():
    """Verify accurate tonnage calculation and shipping transmittal generation."""
    mgr = ErectionPhasingManager()

    scene = [
        {"id": "C1", "phase": 1, "profile": "HEA300", "length": 4000.0, "bolts": [{}, {}, {}, {}]},
        {"id": "C2", "phase": 1, "profile": "HEA300", "length": 4000.0, "bolts": [{}, {}, {}, {}]},
        {"id": "B1", "phase": 2, "profile": "IPE300", "length": 6000.0, "bolts": [{}, {}]},
    ]

    # Calculate Phase QTO
    qto_list = mgr.calculate_phase_qto(scene)
    qto_p1 = [q for q in qto_list if q.phase_number == 1][0]

    assert qto_p1.total_pieces == 2
    assert qto_p1.profile_breakdown["HEA300"] == 2
    assert qto_p1.bolt_count == 8
    assert qto_p1.total_tonnage > 0.0

    # Generate Shipping Manifest for Phase 1
    manifest = mgr.generate_shipping_manifest(scene, phase_number=1)
    assert manifest["phase_number"] == 1
    assert manifest["total_pieces"] == 2
    assert manifest["total_weight_kg"] > 100.0
    assert len(manifest["members"]) == 2
    assert not manifest["crane_lift_alert"]  # Under max lift capacity


# ==============================================================================
# 3. Multi-User Model Domains & Lock Manager Tests
# ==============================================================================

def test_multiuser_lock_manager_domain_acquisition_and_release():
    """Verify domain locking, checkout tracking, and release."""
    lock_mgr = MultiUserLockManager()

    # Detailer 1 acquires lock on Phase 1
    ok, rec, alert = lock_mgr.acquire_lock(
        user_id="DET_01",
        domain_type=LockDomainType.PHASE,
        target_keys=["1"],
        user_name="Alice (Lead Detailer)",
        comment="Modifying substructure column anchor bolts"
    )

    assert ok is True
    assert rec is not None
    assert alert is None
    assert rec.domain_type == LockDomainType.PHASE
    assert "1" in rec.target_keys

    # Check active locks
    user_locks = lock_mgr.get_user_locks("DET_01")
    assert len(user_locks) == 1

    # Release lock
    released = lock_mgr.release_lock(rec.lock_id, "DET_01")
    assert released is True
    assert len(lock_mgr.get_user_locks("DET_01")) == 0


def test_multiuser_lock_manager_conflict_detection():
    """Verify conflict detection prevents concurrent edits to the same model domain."""
    lock_mgr = MultiUserLockManager()

    # Alice locks Phase 2
    ok_alice, rec_alice, _ = lock_mgr.acquire_lock(
        user_id="ALICE",
        domain_type=LockDomainType.PHASE,
        target_keys=["2"],
        user_name="Alice"
    )
    assert ok_alice is True

    # Bob attempts to acquire lock on Phase 2 -> Must be rejected!
    ok_bob, rec_bob, alert_bob = lock_mgr.acquire_lock(
        user_id="BOB",
        domain_type=LockDomainType.PHASE,
        target_keys=["2", "3"],
        user_name="Bob"
    )
    assert ok_bob is False
    assert rec_bob is None
    assert alert_bob is not None
    assert alert_bob.locked_by_user == "ALICE"
    assert "already locked" in alert_bob.reason

    # Test mutation permissions on an object in Phase 2
    obj_phase2 = {"id": "B201", "phase": 2, "name": "B201"}

    # Bob tries to edit -> Denied!
    allowed_bob, edit_alert_bob = lock_mgr.validate_edit_permission("BOB", obj_phase2)
    assert allowed_bob is False
    assert edit_alert_bob is not None
    assert edit_alert_bob.locked_by_user == "ALICE"

    # Alice tries to edit -> Allowed!
    allowed_alice, edit_alert_alice = lock_mgr.validate_edit_permission("ALICE", obj_phase2)
    assert allowed_alice is True
    assert edit_alert_alice is None


def test_multiuser_lock_manager_assembly_range_and_dashboard():
    """Verify assembly prefix locking and team dashboard reporting."""
    lock_mgr = MultiUserLockManager()

    # Detailer reserves all columns ("C*")
    lock_mgr.acquire_lock(
        user_id="DET_COL",
        domain_type=LockDomainType.ASSEMBLY_RANGE,
        target_keys=["C*"],
        user_name="Charlie"
    )

    col_obj = {"id": "C101", "assembly_mark": "C101", "phase": 1}
    beam_obj = {"id": "B101", "assembly_mark": "B101", "phase": 1}

    # Other user trying to edit Column C101 -> Denied
    allowed, alert = lock_mgr.validate_edit_permission("OTHER_USER", col_obj)
    assert allowed is False
    assert "reserved by Charlie" in alert.reason

    # Other user trying to edit Beam B101 -> Allowed
    allowed_beam, _ = lock_mgr.validate_edit_permission("OTHER_USER", beam_obj)
    assert allowed_beam is True

    # Team dashboard summary
    dashboard = lock_mgr.get_team_dashboard()
    assert dashboard["total_active_locks"] == 1
    assert dashboard["active_detailers_count"] == 1
    assert "DET_COL" in dashboard["detailers"]
    assert dashboard["detailers"]["DET_COL"]["locked_assemblies"] == ["C*"]
