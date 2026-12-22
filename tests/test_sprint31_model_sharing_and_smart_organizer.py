"""
tests/test_sprint31_model_sharing_and_smart_organizer.py

Automated Verification Suite for:
1. Model Sharing Solution (WAL delta sync, Read-In/Write-Out, micro-locking, 3D visual diff).
2. Smart Model Organizer (dynamic multi-tier grouping, 3D heatmap presets, visual ghosting/isolation, batch property editing).
3. Strict Zero-Emoji UI compliance across all docks and toolbars with 100% vector CAD icons.
"""

import os
import re
import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from core.model_sharing import ModelSharingManager
from gui.smart_organizer_dock import SmartOrganizerDock
from gui.model_sharing_dock import ModelSharingDock
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow
from gui.ribbon_icons import RibbonIconPainter


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_zero_emoji_and_vector_icons(qapp):
    """Ensures SmartOrganizerDock and ModelSharingDock contain ZERO emojis and use vector CAD icons."""
    has_emoji = lambda s: bool(re.search(r'[\U00010000-\U0010ffff]|[\u2600-\u27bf]', s))

    # 1. SmartOrganizerDock
    organizer = SmartOrganizerDock(scene_objects=[])
    # Buttons
    for btn in [organizer.btn_color_class, organizer.btn_color_phase, organizer.btn_color_profile,
                organizer.btn_color_lock, organizer.btn_isolate, organizer.btn_apply_batch, organizer.btn_export]:
        assert not has_emoji(btn.text()), f"Emoji found in organizer button text: {btn.text()}"
        assert not btn.icon().isNull(), f"Organizer button missing vector CAD icon: {btn.text()}"

    # Grouping Combobox
    for i in range(organizer.grouping_combo.count()):
        assert not has_emoji(organizer.grouping_combo.itemText(i))

    # 2. ModelSharingDock
    sharing = ModelSharingDock()
    for btn in [sharing.btn_read_in, sharing.btn_write_out, sharing.btn_inspect_diff,
                sharing.btn_lock, sharing.btn_unlock, sharing.btn_handover]:
        assert not has_emoji(btn.text()), f"Emoji found in sharing button text: {btn.text()}"
        assert not btn.icon().isNull(), f"Sharing button missing vector CAD icon: {btn.text()}"

    # Tabs
    for i in range(sharing.tabs.count()):
        assert not has_emoji(sharing.tabs.tabText(i))


def test_model_sharing_engine_wal_and_locking(tmp_path):
    """Verifies WAL transaction recording, micro-locking, and write-out packet creation."""
    mgr = ModelSharingManager(storage_dir=str(tmp_path), user_id=101, username="AlexLead")

    # 1. Acquire Micro-Lock on Column C1
    locked = mgr.acquire_lock("10", "COLUMN C1")
    assert locked is True
    assert mgr.lock_mgr.is_locked("10") is True

    # 2. Record local modeling change by owner
    tx1 = mgr.record_local_change("INSERT", 10, "COLUMN", {"profile": "W14X90", "phase": "1"})
    assert tx1.element_id == 10
    assert len(mgr.uncommitted_tx) == 1

    # 3. Simulate another user attempting to modify locked element
    mgr_colleague = ModelSharingManager(storage_dir=str(tmp_path), user_id=102, username="SarahDetailer")
    mgr_colleague.lock_mgr = mgr.lock_mgr  # Share lock state
    with pytest.raises(PermissionError):
        mgr_colleague.record_local_change("MODIFY", 10, "COLUMN", {"profile": "W14X120"})

    # 4. Handover request
    req = mgr_colleague.request_handover("10")
    assert req["from_username"] == "SarahDetailer"
    assert req["element_id"] == "10"
    assert req["status"] == "PENDING"

    # 5. Write-Out
    out = mgr.write_out(comment="Initial framing", release_locks=True)
    assert out["status"] == "SUCCESS"
    assert out["tx_count"] == 1
    assert "10" in out["locks_released"]
    assert len(mgr.uncommitted_tx) == 0
    assert mgr.lock_mgr.is_locked("10") is False


def test_model_sharing_read_in_and_diff(tmp_path):
    """Verifies incoming packet staging, 3D visual diffing, and Read-In replay."""
    mgr = ModelSharingManager(storage_dir=str(tmp_path), user_id=200, username="Receiver")

    # Mock inbound packet from remote cloud/LAN teammate
    remote_packet = {
        "packet_id": "pkt_remote_001",
        "parent_packet_id": "ROOT_GENESIS",
        "project_id": "PRJ-DEFAULT",
        "author_id": 99,
        "author_name": "TeammateJohn",
        "timestamp": 1726000000.0,
        "comment": "Added Rafter Beam B10",
        "transactions": [
            {
                "tx_id": "tx_rem_1",
                "action": "INSERT",
                "element_id": 55,
                "element_type": "BEAM",
                "author": "TeammateJohn",
                "timestamp": 1726000000.0,
                "data": {"id": 55, "name": "BEAM B10", "profile": "W24X68", "phase": "2"}
            }
        ],
        "locks_released": ["elem_55"]
    }

    mgr.stage_remote_packet(remote_packet)
    assert len(mgr.pending_remote_packets) == 1

    # Inspect 3D Diff before accepting
    diff = mgr.get_incoming_diff()
    assert len(diff["added"]) == 1
    assert diff["added"][0]["element_id"] == 55
    assert len(diff["modified"]) == 0
    assert len(diff["deleted"]) == 0

    # Execute Read-In into scene objects
    scene = [{"id": 1, "name": "COL C1", "profile": "W14X82"}]
    res = mgr.read_in(scene_objects=scene)
    assert res["applied_packets"] == 1
    assert res["applied_transactions"] == 1
    assert len(scene) == 2
    assert scene[1]["id"] == 55
    assert scene[1]["profile"] == "W24X68"


def test_smart_organizer_grouping_and_batch_edit(qapp):
    """Verifies SmartOrganizerDock multi-tier grouping, filtering, and batch property editing."""
    scene = [
        {"id": 1, "name": "COL C1", "type": "COLUMN", "profile": "W14X90", "material": "A992", "phase": "1", "class": "1", "weight": 1200.0, "length": 4000.0, "cz": 2000.0},
        {"id": 2, "name": "COL C2", "type": "COLUMN", "profile": "W14X90", "material": "A992", "phase": "1", "class": "1", "weight": 1200.0, "length": 4000.0, "cz": 2000.0},
        {"id": 3, "name": "BEAM B1", "type": "BEAM", "profile": "W24X68", "material": "A992", "phase": "2", "class": "3", "weight": 1800.0, "length": 8000.0, "cz": 4000.0}
    ]

    organizer = SmartOrganizerDock(scene_objects=scene)

    # 1. Group By Phase
    organizer.grouping_combo.setCurrentText("By Phase")
    assert "1" in organizer.current_groups
    assert len(organizer.current_groups["1"]) == 2
    assert "2" in organizer.current_groups
    assert len(organizer.current_groups["2"]) == 1

    # 2. Group By Profile
    organizer.grouping_combo.setCurrentText("By Profile")
    assert "W14X90" in organizer.current_groups
    assert "W24X68" in organizer.current_groups

    # 3. Live Filter Search
    organizer.filter_input.setText("BEAM")
    assert len(organizer.current_groups["W24X68"]) == 1
    assert "W14X90" not in organizer.current_groups
    organizer.filter_input.clear()

    # 4. Batch Property Edit (reassign columns C1 & C2 to Phase 3)
    organizer.selected_group_ids = [1, 2]
    organizer.batch_phase_spin.setValue(3)
    organizer.batch_class_input.setText("7")
    organizer._apply_batch_properties()

    assert scene[0]["phase"] == "3"
    assert scene[0]["class"] == "7"
    assert scene[1]["phase"] == "3"
    assert scene[1]["class"] == "7"
    assert scene[2]["phase"] == "2"  # Untouched


def test_viewport_color_modes_and_ghost_isolation(qapp):
    """Verifies Viewport3D color modes (PHASE, PROFILE, LOCK_OWNER, DIFF) and ghosting."""
    vp = Viewport3D()
    vp.load_sample_scene()

    # 1. Color Mode Switch
    vp.set_color_mode("PHASE")
    assert vp.color_mode == "PHASE"

    vp.set_color_mode("PROFILE")
    assert vp.color_mode == "PROFILE"

    vp.set_color_mode("LOCK_OWNER")
    assert vp.color_mode == "LOCK_OWNER"

    # 2. Ghosting / Isolation
    vp.set_isolated_objects([1, 2])
    assert vp.isolated_object_ids == [1, 2]

    vp.set_isolated_objects([])
    assert vp.isolated_object_ids == []

    # 3. Diff Preview Mode
    diff = {"added": [{"element_id": 1}], "modified": [], "deleted": []}
    vp.set_incoming_diff_preview(diff)
    assert vp.color_mode == "DIFF"
    assert vp.incoming_diff_preview is not None


def test_main_window_sharing_and_organizer_integration(qapp):
    """Verifies MainWindow dock widgets, side strip toggles, and sync ribbon handlers."""
    win = MainWindow()
    win.show()

    # Verify new docks exist
    assert hasattr(win, "smart_organizer_dock")
    assert hasattr(win, "model_sharing_dock")
    assert win.smart_organizer_dock.objectName() == "SmartOrganizerDock"
    assert win.model_sharing_dock.objectName() == "ModelSharingDock"

    # Test toggles
    assert win.smart_organizer_dock.isHidden()
    win._toggle_smart_organizer()
    assert not win.smart_organizer_dock.isHidden()
    win._toggle_smart_organizer()
    assert win.smart_organizer_dock.isHidden()

    assert win.model_sharing_dock.isHidden()
    win._toggle_model_sharing()
    assert not win.model_sharing_dock.isHidden()
    win._toggle_model_sharing()
    assert win.model_sharing_dock.isHidden()

    # Test side strip trigger
    win._on_side_strip_clicked("SMART_ORGANIZER")
    assert not win.smart_organizer_dock.isHidden()
    win._on_side_strip_clicked("SMART_ORGANIZER")
    assert win.smart_organizer_dock.isHidden()

    win._on_side_strip_clicked("CONNECT")
    assert not win.model_sharing_dock.isHidden()
    win._on_side_strip_clicked("CONNECT")
    assert win.model_sharing_dock.isHidden()
