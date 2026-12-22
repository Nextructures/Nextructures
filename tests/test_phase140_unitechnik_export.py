import os
import tempfile
import pytest

from core.precast.unitechnik_export_engine import (
    UnitechnikExportEngine,
    PrecastElementData,
    PrecastElementType,
    ContourPoint,
    PrecastCutout,
    PrecastReinforcement,
    Mountpart,
    MountpartType,
    ShutteringType,
    UnitechnikVersion,
    PalletLayout
)

def test_unitechnik_precast_slab_export_v52():
    """Verify Unitechnik v5.2 CAD-CAM export for precast floor slab."""
    exporter = UnitechnikExportEngine(version=UnitechnikVersion.V5_2)
    
    # Precast Solid Slab: 6.0m x 2.4m x 0.20m
    contour = [
        ContourPoint(0.0, 0.0, ShutteringType.FIXED_RAIL),
        ContourPoint(6000.0, 0.0, ShutteringType.STEEL_MAGNET),
        ContourPoint(6000.0, 2400.0, ShutteringType.FIXED_RAIL),
        ContourPoint(0.0, 2400.0, ShutteringType.STEEL_MAGNET),
        ContourPoint(0.0, 0.0, ShutteringType.FIXED_RAIL)
    ]
    
    # MEP pipe shaft cutout: 400x400 mm
    cutouts = [
        PrecastCutout(cutout_id="MEP_1", x=1500.0, y=1000.0, length_mm=400.0, width_mm=400.0)
    ]
    
    # Lifting anchors
    mountparts = [
        Mountpart(part_id="LA_1", part_type=MountpartType.LIFTING_ANCHOR, article_code="LIFT-25", x=1000.0, y=1200.0, z=200.0),
        Mountpart(part_id="LA_2", part_type=MountpartType.LIFTING_ANCHOR, article_code="LIFT-25", x=5000.0, y=1200.0, z=200.0)
    ]
    
    elem = PrecastElementData(
        element_mark="PRECAST_SLAB_01",
        element_type=PrecastElementType.SOLID_SLAB,
        project_name="RESIDENTIAL_TOWER",
        length_mm=6000.0,
        width_mm=2400.0,
        thickness_mm=200.0,
        concrete_grade="C35/45",
        contour_points=contour,
        cutouts=cutouts,
        mountparts=mountparts
    )
    
    uni_content = exporter.export_unitechnik(elem)
    assert "HEADER" in uni_content
    assert "SLABDATE" in uni_content
    assert "CONTOUR" in uni_content
    assert "CUTOUT" in uni_content
    assert "MOUNTPART" in uni_content
    assert "C35/45" in uni_content
    assert "PRECAST_SLAB_01" in uni_content
    
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = os.path.join(tmpdir, "slab_01.uni")
        exporter.export_file(elem, out_path)
        assert os.path.exists(out_path)
        assert os.path.getsize(out_path) > 200

def test_unitechnik_v60_and_pallet_magnets():
    """Verify Unitechnik v6.0 export and automated carousel pallet magnet allocation."""
    exporter_v6 = UnitechnikExportEngine(version=UnitechnikVersion.V6_0)
    
    wall = PrecastElementData(
        element_mark="WALL_PANEL_W1",
        element_type=PrecastElementType.DOUBLE_WALL_LEAF1,
        project_name="LOGISTICS_HUB",
        length_mm=5000.0,
        width_mm=2800.0,
        thickness_mm=100.0,
        concrete_grade="C30/37"
    )
    
    uni_v6 = exporter_v6.export_unitechnik(wall)
    assert "HEADER" in uni_v6
    assert "6.0" in uni_v6 or "60" in uni_v6
    
    # Pallet arrangement on standard 12.0m x 3.5m carousel table
    wall.contour_points = [
        ContourPoint(0.0, 0.0, ShutteringType.STEEL_MAGNET),
        ContourPoint(5000.0, 0.0, ShutteringType.STEEL_MAGNET),
        ContourPoint(5000.0, 2800.0, ShutteringType.STEEL_MAGNET),
        ContourPoint(0.0, 2800.0, ShutteringType.STEEL_MAGNET),
    ]
    pallet = PalletLayout(pallet_id="P_04", pallet_length_mm=12000.0, pallet_width_mm=3500.0)
    pallet.elements.append((wall, 500.0, 300.0, 0.0))
    assert pallet.utilization_pct > 30.0
    
    # Check automated shuttering robot magnetic clamping points
    magnets = pallet.calculate_robot_magnets()
    assert len(magnets) >= 4  # Perimeter magnetic formwork clamp positions

def test_zero_emojis_in_phase140_sources():
    """Enforce strict zero emoji policy across Unitechnik precast modules."""
    files = [
        os.path.join(os.path.dirname(__file__), "..", "core", "precast", "unitechnik_export_engine.py"),
        __file__
    ]
    for fpath in files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        for ch in content:
            code = ord(ch)
            is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
            assert not is_emoji, f"Forbidden emoji U+{code:04X} found in {fpath}"
