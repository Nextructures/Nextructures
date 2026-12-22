"""tests/test_phase167_172_model_sharing_suite.py
Comprehensive verification suite for Milestone H (Phases 167 - 172):
Model Sharing, Cloud Collaboration & BCF (Tekla.DataSharing Parity).
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
from PySide6.QtWidgets import QApplication

from core.model_sharing_engine import (
    ModelSharingEngine,
    SharingPacket,
    ObjectMutation,
    model_sharing_engine,
)
from core.sharing_conflict_engine import (
    SharingConflictEngine,
    ObjectLock,
    SharingConflict,
    sharing_conflict_engine,
)
from core.bcf_collaboration_engine import (
    BcfCollaborationEngine,
    BcfTopic,
    BcfViewpoint,
    bcf_collaboration_engine,
)
from core.point_cloud_reference_engine import (
    PointCloudReferenceEngine,
    ReferenceModel,
    PointCloudScan,
    point_cloud_reference_engine,
)
from core.trimble_connect_engine import (
    TrimbleConnectEngine,
    WorkflowPropertySet,
    trimble_connect_engine,
)
from core.model_diff_engine import (
    ModelDiffEngine,
    ObjectDiffRecord,
    model_diff_engine,
)
from gui.dialogs.model_sharing_dialog import ModelSharingDialog

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app

def test_phase167_model_sharing_packets_and_journal():
    """Verifies Phase 167: local transaction journal, baseline/incremental Write In, and Read Out merging."""
    engine = ModelSharingEngine(model_guid="proj-999", user_email="alice@openbim.org")
    
    # 1. Record mutations
    engine.record_change(101, "ADD", "Beam", {"mark": "[B1]", "profile": "HEA300"})
    engine.record_change(102, "ADD", "Column", {"mark": "[C1]", "profile": "HEB300"})
    assert len(engine.uncommitted_changes) == 2
    
    # 2. Write In (first packet is BASELINE)
    pkt1 = engine.write_in("Initial project baseline")
    assert pkt1 is not None
    assert pkt1.packet_id == 1
    assert pkt1.packet_type == "BASELINE"
    assert len(engine.uncommitted_changes) == 0
    assert 101 in engine.live_model_state
    
    # 3. Modify and write second packet (INCREMENTAL)
    engine.record_change(101, "MODIFY", "Beam", {"mark": "[B1]", "profile": "HEA320"})
    pkt2 = engine.write_in("Upsized beam profile")
    assert pkt2.packet_id == 2
    assert pkt2.packet_type == "INCREMENTAL"
    assert engine.live_model_state[101]["profile"] == "HEA320"
    
    # 4. Another user's engine reading out packets
    bob_engine = ModelSharingEngine(model_guid="proj-999", user_email="bob@openbim.org")
    applied = bob_engine.read_out([pkt1, pkt2])
    assert applied == 3
    assert bob_engine.live_model_state[101]["profile"] == "HEA320"

def test_phase168_object_locks_and_conflict_resolution():
    """Verifies Phase 168: acquiring locks, collision prevention, and conflict resolution."""
    engine = SharingConflictEngine()
    engine.locks.clear()
    
    # Alice locks object 101
    ok, msg = engine.acquire_lock(101, "alice@openbim.org")
    assert ok is True
    
    # Bob tries to lock object 101: rejected!
    ok_bob, msg_bob = engine.acquire_lock(101, "bob@openbim.org")
    assert ok_bob is False
    assert "already locked" in msg_bob
    
    # Alice releases lock, Bob can now acquire
    engine.release_lock(101, "alice@openbim.org")
    ok_bob2, _ = engine.acquire_lock(101, "bob@openbim.org")
    assert ok_bob2 is True

    # Detect concurrent modifications
    mut_alice = [ObjectMutation(object_id=201, mutation_type="MODIFY", object_type="Beam", payload={"profile": "HEA200"})]
    mut_bob = [ObjectMutation(object_id=201, mutation_type="MODIFY", object_type="Beam", payload={"profile": "HEA240"})]
    conflicts = engine.detect_conflicts(mut_alice, mut_bob, "alice@openbim.org", "bob@openbim.org")
    assert len(conflicts) == 1
    assert conflicts[0].conflict_type == "CONCURRENT_MODIFY"
    
    # Resolve
    engine.resolve_conflict(conflicts[0].conflict_id, "ACCEPT_REMOTE")
    assert conflicts[0].resolved_resolution == "ACCEPT_REMOTE"

def test_phase169_bcf_topics_viewpoints_and_comments():
    """Verifies Phase 169: BCF topic creation with 3D camera viewpoints and discussion comments."""
    bcf = BcfCollaborationEngine()
    
    topic = bcf.create_topic(
        title="Clash between Beam B101 and Column C201",
        description="Clearance issue at level +3.000",
        author="coordinator@openbim.org",
        priority="High",
        camera_pos=(5000.0, 5000.0, 3000.0),
        selected_guids=["guid-b101", "guid-c201"]
    )
    
    assert topic.title == "Clash between Beam B101 and Column C201"
    assert len(topic.viewpoints) == 1
    assert topic.viewpoints[0].camera_pos == (5000.0, 5000.0, 3000.0)
    
    comment = bcf.add_comment(topic.topic_guid, "detailer@openbim.org", "Will shift connection 50mm left.")
    assert comment is not None
    assert len(topic.comments) == 1
    
    json_export = bcf.export_bcf_json()
    assert "guid-b101" in json_export

def test_phase170_point_cloud_reference_and_deviation():
    """Verifies Phase 170: reference model attachment and point cloud as-built deviation."""
    engine = PointCloudReferenceEngine()
    
    rm = engine.attach_reference_model("models/mep_ducts.ifc", fmt="IFC", origin=(0, 0, 3000))
    assert rm.format == "IFC"
    assert rm.origin[2] == 3000.0
    
    scan = engine.attach_point_cloud(
        "scans/building_asbuilt.las",
        fmt="LAS",
        bounds=(0.0, 0.0, 0.0, 8000.0, 8000.0, 4000.0)
    )
    assert scan.point_count == 500000
    
    # Check point within scan bounds: 0mm deviation
    dev1 = engine.measure_as_built_deviation((4000.0, 4000.0, 2000.0), scan.scan_id)
    assert dev1["within_tolerance"] is True
    assert dev1["deviation_mm"] == 0.0

def test_phase171_trimble_connect_property_set_sync():
    """Verifies Phase 171: Trimble Connect workflow property sets and status colors."""
    tc = TrimbleConnectEngine()
    tc.connect()
    assert tc.is_connected is True
    
    tc.set_object_status(501, "FABRICATED", zone="ZONE_1", sequence=12)
    assert tc.get_object_color(501) == "#8b5cf6"  # Purple for fabricated
    
    tc.set_object_status(502, "ERECTED", zone="ZONE_1", sequence=1)
    assert tc.get_object_color(502) == "#22c55e"  # Green for erected

def test_phase172_model_diff_engine_dual_color():
    """Verifies Phase 172: Model compare identifying Added, Modified, and Deleted objects with diff colors."""
    diff = ModelDiffEngine()
    
    baseline = {
        1: {"profile": "HEA200", "length": 4000.0},
        2: {"profile": "HEB200", "length": 3000.0},
        3: {"profile": "IPE300", "length": 5000.0},
    }
    current = {
        1: {"profile": "HEA220", "length": 4000.0}, # MODIFIED
        2: {"profile": "HEB200", "length": 3000.0}, # UNCHANGED
        4: {"profile": "SHS100", "length": 2500.0}, # ADDED
        # 3 is DELETED
    }
    
    res = diff.compare_models(baseline, current)
    assert res["added_count"] == 1
    assert res["modified_count"] == 1
    assert res["deleted_count"] == 1
    assert res["unchanged_count"] == 1
    
    assert res["added"][0].diff_color == "#22c55e"
    assert res["modified"][0].diff_color == "#f97316"
    assert res["deleted"][0].diff_color == "#ef4444"
    assert res["modified"][0].property_diffs[0].property_name == "profile"

def test_model_sharing_dialog_headless(qapp):
    """Verifies ModelSharingDialog headless initialization, Write In, and table population."""
    engine = ModelSharingEngine()
    engine.record_change(1, "ADD", "Beam", {"mark": "[B1]"})
    dlg = ModelSharingDialog(engine=engine)
    assert dlg.windowTitle() == "Tekla Structures - Model Sharing"
    assert dlg.tab_widget.count() == 3
    
    dlg._on_write_in()
    assert dlg.table_packets.rowCount() == 1
    assert "BASELINE" in dlg.table_packets.item(0, 1).text()

def test_zero_emojis_in_source():
    """Enforces zero emojis in all Milestone H source and test files."""
    files = [
        "core/model_sharing_engine.py",
        "core/sharing_conflict_engine.py",
        "core/bcf_collaboration_engine.py",
        "core/point_cloud_reference_engine.py",
        "core/trimble_connect_engine.py",
        "core/model_diff_engine.py",
        "gui/dialogs/model_sharing_dialog.py",
        "tests/test_phase167_172_model_sharing_suite.py",
    ]
    for rel_path in files:
        full_path = os.path.join(os.path.dirname(__file__), "..", rel_path)
        with open(full_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {rel_path} line {line_no}: {ch!r} (U+{code:04X})"
                    )
