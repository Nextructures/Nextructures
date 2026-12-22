import pytest
from core.occt_kernel import OCCTGeometryKernel
from core.sync_server import ModelSyncEngine

def test_occt_geometry_kernel():
    kernel = OCCTGeometryKernel()
    box = kernel.create_box_solid(200.0, 300.0, 4000.0)
    assert box["type"] == "SOLID_BOX"
    assert box["volume_mm3"] == 200.0 * 300.0 * 4000.0
    assert box["surface_area_mm2"] > 0

    # Section properties math test
    rect_verts = [(0.0, 0.0), (200.0, 0.0), (200.0, 300.0), (0.0, 300.0)]
    props = kernel.compute_section_properties(rect_verts)
    assert props["area"] == 60000.0
    assert props["cx"] == 100.0
    assert props["cy"] == 150.0

def test_multi_user_sync_engine(tmp_path):
    sync = ModelSyncEngine(storage_dir=str(tmp_path / "sync_db"))
    tx = sync.record_transaction("INSERT", element_id=1, element_type="COLUMN", data={"profile": "W14X82"})
    assert tx.action == "INSERT"
    assert len(sync.transactions) == 1

    packet = sync.create_sync_packet()
    assert len(packet) == 1

    sync2 = ModelSyncEngine(storage_dir=str(tmp_path / "sync_db2"))
    res = sync2.apply_remote_packet(packet)
    assert res["applied_transactions"] == 1
