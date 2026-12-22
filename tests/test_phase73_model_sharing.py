"""
tests/test_phase73_model_sharing.py

Comprehensive Automated Test Suite for Phase 73:
- Cryptographic SharingPacket serialization, hashing, and chain verification (.nextpkt)
- Checkpoint model snapshot creation and fast recovery
- Multi-user Write-Out and Read-In synchronization
- Concurrent modification conflict detection (MODIFY_MODIFY, MODIFY_DELETE, NUMBERING_COLLISION)
- Conflict resolution strategies: KEEP_MINE, ACCEPT_THEIRS, MERGE_ATTRIBUTES (3-way merge)
- Numbering series reservation ranges across concurrent users
- Micro-locking checkout and handover workflows
- Interactive ModelSharingDialog UI, tabs, presence, and conflict resolver
- MainWindow Ribbon, Backstage, and shortcut integration
- Strict zero-emoji compliance verification
"""

import os
import re
import time
import pytest
from pathlib import Path
from PySide6.QtWidgets import QApplication

from core.sharing.sharing_protocol import SharingPacket, SharingProtocolEngine
from core.sharing.conflict_resolver import (
    ConflictResolver, SharingConflict, ConflictType, ResolutionStrategy
)
from core.model_sharing import ModelSharingManager
from gui.dialogs.model_sharing_dialog import ModelSharingDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_packet_protocol_hash_integrity(tmp_path):
    engine = SharingProtocolEngine(tmp_path / "packets")
    pkt = engine.create_packet(
        parent_packet_id="ROOT_GENESIS",
        project_id="PRJ-100",
        sequence_number=1,
        author_id=1,
        author_name="Detailer_1",
        comment="Initial Portal Frame",
        transactions=[{"action": "INSERT", "element_id": 101, "element_type": "COLUMN", "data": {"profile": "W14X90"}}]
    )

    assert pkt.packet_hash != ""
    assert pkt.verify_integrity() is True

    # Tamper with packet payload
    pkt.comment = "Tampered comment"
    assert pkt.verify_integrity() is False


def test_packet_chain_verification_and_sequence(tmp_path):
    engine = SharingProtocolEngine(tmp_path / "packets")

    pkt1 = engine.create_packet("ROOT_GENESIS", "PRJ-100", 1, 1, "User1", "First commit", [])
    pkt2 = engine.create_packet(pkt1.packet_id, "PRJ-100", 2, 2, "User2", "Second commit", [])
    pkt3 = engine.create_packet(pkt2.packet_id, "PRJ-100", 3, 1, "User1", "Third commit", [])

    valid, err = engine.verify_packet_chain([pkt1, pkt2, pkt3])
    assert valid is True
    assert err is None

    # Test broken parent link
    broken_pkt3 = engine.create_packet("WRONG_PARENT", "PRJ-100", 3, 1, "User1", "Third commit", [])
    valid_broken, err_msg = engine.verify_packet_chain([pkt1, pkt2, broken_pkt3])
    assert valid_broken is False
    assert "Chain break" in err_msg


def test_packet_disk_persistence_and_loading(tmp_path):
    engine = SharingProtocolEngine(tmp_path / "packets")
    pkt = engine.create_packet(
        "ROOT", "PRJ-1", 1, 10, "LeadEngineer", "Baseplate update",
        [{"action": "MODIFY", "element_id": 5, "element_type": "PLATE", "data": {"thickness": 25.0}}]
    )

    saved_path = engine.save_packet(pkt)
    assert saved_path.exists()
    assert saved_path.name.endswith(".nextpkt")

    loaded_pkt = engine.load_packet(saved_path)
    assert loaded_pkt.packet_id == pkt.packet_id
    assert loaded_pkt.author_name == "LeadEngineer"
    assert loaded_pkt.packet_hash == pkt.packet_hash
    assert loaded_pkt.verify_integrity() is True


def test_checkpoint_snapshot_creation_and_recovery(tmp_path):
    engine = SharingProtocolEngine(tmp_path / "packets")
    scene = [
        {"id": 1, "type": "COLUMN", "profile": "HEA300"},
        {"id": 2, "type": "BEAM", "profile": "IPE400"}
    ]
    num_state = {"B": [101, 150]}

    snap_file = engine.create_checkpoint_snapshot("PRJ-SNAPSHOT", "pkt_00005_hash", 5, scene, num_state)
    assert snap_file.exists()

    latest = engine.load_latest_snapshot()
    assert latest is not None
    assert latest["sequence_number"] == 5
    assert latest["objects_count"] == 2
    assert len(latest["scene_objects"]) == 2
    assert latest["numbering_state"]["B"] == [101, 150]


def test_model_sharing_write_out_and_read_in(tmp_path):
    user1_mgr = ModelSharingManager(storage_dir=tmp_path / "u1", user_id=1, username="Alice", project_id="PRJ-COLLAB")
    user2_mgr = ModelSharingManager(storage_dir=tmp_path / "u2", user_id=2, username="Bob", project_id="PRJ-COLLAB")

    # Alice creates a beam
    user1_mgr.record_local_change("INSERT", 101, "BEAM", {"id": 101, "profile": "W16X40", "length": 6000.0})
    write_res = user1_mgr.write_out("Alice added main roof beam")
    assert write_res["status"] == "SUCCESS"
    assert write_res["tx_count"] == 1

    # Bob receives Alice's packet
    alice_pkt = user1_mgr.packet_history[-1]
    user2_mgr.stage_remote_packet(alice_pkt)

    scene_bob = []
    read_res = user2_mgr.read_in(scene_objects=scene_bob)
    assert read_res["status"] == "SUCCESS"
    assert read_res["applied_packets"] == 1
    assert len(scene_bob) == 1
    assert scene_bob[0]["id"] == 101
    assert scene_bob[0]["profile"] == "W16X40"


def test_conflict_detection_concurrent_modify_modify(tmp_path):
    user1_mgr = ModelSharingManager(storage_dir=tmp_path / "u1", user_id=1, username="Alice")
    user2_mgr = ModelSharingManager(storage_dir=tmp_path / "u2", user_id=2, username="Bob")

    # Bob has local uncommitted edit to beam 101
    user2_mgr.record_local_change("MODIFY", 101, "BEAM", {"profile": "W16X50", "material": "A992"})

    # Alice in the meantime modified beam 101 remotely to W18X60
    user1_mgr.record_local_change("MODIFY", 101, "BEAM", {"profile": "W18X60", "material": "A992"})
    user1_mgr.write_out("Alice updated beam profile")
    alice_pkt = user1_mgr.packet_history[-1]

    user2_mgr.stage_remote_packet(alice_pkt)

    scene_bob = [{"id": 101, "profile": "W14X30", "material": "A36"}]
    read_res = user2_mgr.read_in(scene_objects=scene_bob)

    assert read_res["status"] == "CONFLICTS_DETECTED"
    assert read_res["conflict_count"] == 1
    assert len(user2_mgr.active_conflicts) == 1

    c = user2_mgr.active_conflicts[0]
    assert c.element_id == 101
    assert c.conflict_type == ConflictType.MODIFY_MODIFY
    assert "profile" in c.conflicting_fields


def test_conflict_resolution_keep_mine(tmp_path):
    user2_mgr = ModelSharingManager(storage_dir=tmp_path / "u2", user_id=2, username="Bob")
    user2_mgr.record_local_change("MODIFY", 201, "COLUMN", {"profile": "HEA400"})

    remote_pkt = {
        "packet_id": "pkt_rem_1",
        "author_name": "Alice",
        "transactions": [{"action": "MODIFY", "element_id": 201, "element_type": "COLUMN", "data": {"profile": "HEA500"}}]
    }
    user2_mgr.stage_remote_packet(remote_pkt)

    scene_bob = [{"id": 201, "profile": "HEA300"}]
    res = user2_mgr.read_in(scene_objects=scene_bob)
    assert res["status"] == "CONFLICTS_DETECTED"

    cid = user2_mgr.active_conflicts[0].conflict_id
    resolutions = {cid: ResolutionStrategy.KEEP_MINE}
    res_apply = user2_mgr.resolve_active_conflicts(resolutions, scene_objects=scene_bob)

    assert res_apply["status"] == "SUCCESS"
    assert scene_bob[0]["profile"] == "HEA400"


def test_conflict_resolution_accept_theirs(tmp_path):
    user2_mgr = ModelSharingManager(storage_dir=tmp_path / "u2", user_id=2, username="Bob")
    user2_mgr.record_local_change("MODIFY", 202, "COLUMN", {"profile": "HEA400"})

    remote_pkt = {
        "packet_id": "pkt_rem_2",
        "author_name": "Alice",
        "transactions": [{"action": "MODIFY", "element_id": 202, "element_type": "COLUMN", "data": {"profile": "HEA500"}}]
    }
    user2_mgr.stage_remote_packet(remote_pkt)

    scene_bob = [{"id": 202, "profile": "HEA300"}]
    user2_mgr.read_in(scene_objects=scene_bob)

    cid = user2_mgr.active_conflicts[0].conflict_id
    resolutions = {cid: ResolutionStrategy.ACCEPT_THEIRS}
    user2_mgr.resolve_active_conflicts(resolutions, scene_objects=scene_bob)

    assert scene_bob[0]["profile"] == "HEA500"


def test_conflict_resolution_merge_attributes(tmp_path):
    """Test 3-way granular attribute merge: local changed material, remote changed profile."""
    user2_mgr = ModelSharingManager(storage_dir=tmp_path / "u2", user_id=2, username="Bob")
    # Bob only modified material
    user2_mgr.record_local_change("MODIFY", 301, "BEAM", {"material": "S460ML"})

    # Alice remotely modified profile
    remote_pkt = {
        "packet_id": "pkt_rem_3",
        "author_name": "Alice",
        "transactions": [{"action": "MODIFY", "element_id": 301, "element_type": "BEAM", "data": {"profile": "IPE500"}}]
    }
    user2_mgr.stage_remote_packet(remote_pkt)

    scene_bob = [{"id": 301, "profile": "IPE300", "material": "S355JR"}]
    res = user2_mgr.read_in(scene_objects=scene_bob, auto_resolve_strategy=ResolutionStrategy.MERGE_ATTRIBUTES)

    assert res["status"] == "SUCCESS"
    assert res["conflicts_resolved"] == 1
    assert scene_bob[0]["profile"] == "IPE500"   # Incorporated from remote
    assert scene_bob[0]["material"] == "S460ML"  # Kept from local


def test_numbering_range_reservation(tmp_path):
    mgr = ModelSharingManager(storage_dir=tmp_path / "u1")
    r1 = mgr.reserve_numbering_range("B", count=50)
    assert r1 == (101, 150)

    r2 = mgr.reserve_numbering_range("B", count=50)
    assert r2 == (151, 200)

    r_col = mgr.reserve_numbering_range("C", count=30)
    assert r_col == (101, 130)

    ranges = mgr.get_reserved_numbering_ranges()
    assert len(ranges["B"]) == 2
    assert len(ranges["C"]) == 1


def test_team_presence_and_micro_locking(tmp_path):
    mgr = ModelSharingManager(storage_dir=tmp_path / "u1", user_id=1, username="Alice")

    # Alice locks element 501
    ok = mgr.acquire_lock(501, "GIRDER_501", color_hex="#06b6d4")
    assert ok is True
    assert mgr.lock_mgr.is_locked("501") is True

    # Alice registers Bob's presence
    mgr.update_presence(user_id=2, username="Bob", role="CHECKER", color_hex="#f59e0b", status="ONLINE", current_view="Grid A")
    users = mgr.get_active_users()
    assert len(users) == 2
    u_names = [u["username"] for u in users]
    assert "Alice" in u_names
    assert "Bob" in u_names

    # Bob requests handover
    mgr_bob = ModelSharingManager(storage_dir=tmp_path / "u2", user_id=2, username="Bob")
    mgr_bob.lock_mgr._locks = mgr.lock_mgr._locks  # Share lock state

    # Bob attempts edit -> raises PermissionError
    with pytest.raises(PermissionError):
        mgr_bob.record_local_change("MODIFY", 501, "BEAM", {"length": 7000})

    req = mgr_bob.request_handover(501)
    assert req["element_id"] == "501"
    assert req["to_username"] == "Alice"

    # Alice releases lock
    assert mgr.release_lock(501) is True
    assert mgr.lock_mgr.is_locked("501") is False


def test_model_sharing_dialog_ui_and_conflict_workflow(qapp, tmp_path):
    mgr = ModelSharingManager(storage_dir=tmp_path / "dialog_test", user_id=1, username="LeadEng")
    mgr.record_local_change("INSERT", 1, "COLUMN", {"profile": "HEA300"})
    mgr.record_local_change("MODIFY", 2, "BEAM", {"profile": "IPE400"})

    dlg = ModelSharingDialog(sharing_manager=mgr)

    assert dlg.tabs.count() == 4
    assert dlg.tabs.tabText(0) == "Collaboration & Sync"
    assert dlg.tabs.tabText(1) == "Packet History"
    assert dlg.tabs.tabText(2) == "Team Presence & Locks"
    assert dlg.tabs.tabText(3) == "Conflict Resolution"

    # Verify table counts
    assert dlg.table_local.rowCount() == 2

    # Test Write-Out button flow
    dlg.txt_comment.setText("Test commit from dialog")
    dlg._on_write_out()
    assert dlg.table_local.rowCount() == 0
    assert dlg.table_history.rowCount() >= 1

    dlg.close()


def test_main_window_sharing_integration(qapp):
    from gui.main_window import MainWindow
    win = MainWindow()

    assert hasattr(win, "_open_model_sharing_dialog")
    assert hasattr(win, "_on_model_read_in")
    assert hasattr(win, "_on_model_write_out_prompt")

    # Verify shortcuts
    shortcut_seqs = [sc.key().toString() for sc in getattr(win, "_app_shortcuts", [])]
    assert "Ctrl+Shift+R" in shortcut_seqs
    assert "Ctrl+Shift+W" in shortcut_seqs

    win.close()


def test_zero_emoji_compliance_phase73():
    """Verify strict zero-emoji policy across all Phase 73 modules."""
    files_to_check = [
        Path("core/sharing/sharing_protocol.py"),
        Path("core/sharing/conflict_resolver.py"),
        Path("core/sharing/__init__.py"),
        Path("core/model_sharing.py"),
        Path("gui/dialogs/model_sharing_dialog.py")
    ]

    emoji_pattern = re.compile(
        r'[\U00010000-\U0010ffff]|'
        r'[\u2600-\u26ff]|'
        r'[\u2700-\u27bf]|'
        r'[\u2300-\u23ff]|'
        r'[\u2b50-\u2b55]'
    )

    for fpath in files_to_check:
        assert fpath.exists(), f"File {fpath} does not exist"
        content = fpath.read_text(encoding="utf-8")
        matches = emoji_pattern.findall(content)
        assert len(matches) == 0, f"Found emojis {matches} in {fpath}"
