import os
import pytest

from core.pour_engine import PourEngine, PourBreak, PourObject, PourUnit

def test_pour_break_registration_and_slab_splitting():
    """Verify PourBreak planes splitting continuous monolithic slab into distinct PourObjects."""
    engine = PourEngine()
    
    # Register construction joint at mid-span X = 6000mm
    pb = engine.add_pour_break(
        plane_point=(6000.0, 0.0, 0.0),
        plane_normal=(1.0, 0.0, 0.0),
        break_type="CONSTRUCTION_JOINT",
        waterstop=True
    )
    assert pb.break_id == "PB_1"
    assert pb.waterstop is True
    
    # 12m long continuous concrete slab (12m x 6m x 0.3m = 21.6 m3)
    slab = {
        "id": "SLAB_A",
        "cx": 6000.0,
        "cy": 3000.0,
        "cz": 150.0,
        "dx": 12000.0,
        "dy": 6000.0,
        "dz": 300.0,
        "material": "C35/45"
    }
    
    pour_objects = engine.split_continuous_slab(slab)
    assert len(pour_objects) == 2
    
    po1 = pour_objects[0]
    po2 = pour_objects[1]
    
    # Each segment: 6m x 6m x 0.3m = 10.8 m3
    assert po1.pour_phase == 1
    assert po1.volume_m3 == pytest.approx(10.8, abs=0.1)
    assert po1.top_surface_m2 == pytest.approx(36.0, abs=0.1)
    assert po1.cold_joint_area_m2 == pytest.approx(1.8, abs=0.05)
    
    assert po2.pour_phase == 2
    assert po2.volume_m3 == pytest.approx(10.8, abs=0.1)
    assert po2.cold_joint_area_m2 == pytest.approx(1.8, abs=0.05)

def test_pour_unit_aggregation_and_rebar_density():
    """Verify PourUnit aggregation, volume summing, and rebar density ratio (kg/m3)."""
    engine = PourEngine()
    slab = {
        "id": "SLAB_GROUND",
        "cx": 5000.0,
        "cy": 2500.0,
        "cz": 100.0,
        "dx": 10000.0,
        "dy": 5000.0,
        "dz": 200.0,
        "material": "C30/37"
    }
    
    engine.add_pour_break(plane_point=(5000.0, 0.0, 0.0))
    pour_objs = engine.split_continuous_slab(slab)
    
    # Mock embedded rebar mats: 500 kg in Phase 1, 500 kg in Phase 2
    rebar_phase1 = [{"weight": 250.0}, {"weight": 250.0}]
    
    pu1 = engine.create_pour_unit(
        pour_phase=1,
        pour_objects=[pour_objs[0]],
        embedded_rebars=rebar_phase1,
        name="GROUND_SLAB_EAST_POUR"
    )
    
    assert pu1.unit_id == "PU_1"
    assert pu1.total_concrete_volume_m3 == pytest.approx(5.0, abs=0.1)  # 5m x 5m x 0.2m = 5.0 m3
    assert pu1.total_rebar_weight_kg == 500.0
    # 500 kg / 5.0 m3 = 100 kg/m3 reinforcement ratio
    assert pu1.rebar_density_kg_per_m3 == pytest.approx(100.0, abs=1.0)
    
    summary = pu1.generate_pour_summary()
    assert summary["pour_phase"] == 1
    assert summary["rebar_density_kg_m3"] == pytest.approx(100.0, abs=1.0)

def test_zero_emojis_in_phase139_sources():
    """Enforce strict zero emoji policy across pour management files."""
    files = [
        os.path.join(os.path.dirname(__file__), "..", "core", "pour_engine.py"),
        __file__
    ]
    for fpath in files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        for ch in content:
            code = ord(ch)
            is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
            assert not is_emoji, f"Forbidden emoji U+{code:04X} found in {fpath}"
