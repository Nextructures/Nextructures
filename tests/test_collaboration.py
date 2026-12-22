import pytest
from core.engineer_avatar import EngineerAvatarManager, EngineerProfile, EngineerSpotEdit

def test_engineer_avatar_manager():
    mgr = EngineerAvatarManager()
    assert len(mgr.engineers) == 3
    assert "eng_01" in mgr.engineers
    assert mgr.engineers["eng_01"].name == "Alex Mercer"

    avatars = mgr.get_active_avatars_3d()
    assert len(avatars) >= 3
    assert avatars[0]["spot_x"] != 0 or avatars[0]["spot_y"] != 0 or avatars[0]["spot_z"] != 0

def test_engineer_spot_edit_logging():
    mgr = EngineerAvatarManager()
    edit = mgr.record_spot_edit("eng_01", (1000, 2000, 4000), 50, "BEAM B5", "INSERT", "Inserted test beam")
    assert edit.engineer_id == "eng_01"
    assert edit.location == (1000, 2000, 4000)

    history = mgr.get_engineer_edit_history("eng_01")
    assert len(history) >= 2
    latest = mgr.get_engineer_latest_spot("eng_01")
    assert latest.description == "Inserted test beam"
