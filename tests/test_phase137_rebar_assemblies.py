import os
import pytest

from core.rebar_assembly_engine import (
    RebarAssemblyEngine, RebarAssembly, RebarCoupler, LiftingEmbed
)
from core.reinforcement import SingleRebar, Point3D

def test_rebar_assembly_creation_and_marks():
    """Verify Tekla 2022 Rebar Assembly instantiation and Cage Mark generation."""
    engine = RebarAssemblyEngine(prefix="RC")
    
    mb1 = SingleRebar(bar_size="20M")
    mb1.points = [Point3D(0, 0, 0), Point3D(0, 0, 3000)]
    mb2 = SingleRebar(bar_size="20M")
    mb2.points = [Point3D(200, 0, 0), Point3D(200, 0, 3000)]
    main_bars = [mb1, mb2]

    t1 = SingleRebar(bar_size="10M")
    t1.points = [Point3D(0, 0, 500), Point3D(200, 0, 500)]
    t2 = SingleRebar(bar_size="10M")
    t2.points = [Point3D(0, 0, 1000), Point3D(200, 0, 1000)]
    secondary_bars = [t1, t2]
    couplers = [
        RebarCoupler(coupler_id="C1", bar_size="20M", position=(0, 0, 3000), weight_kg=1.2),
        RebarCoupler(coupler_id="C2", bar_size="20M", position=(200, 0, 3000), weight_kg=1.2),
    ]
    embeds = [
        LiftingEmbed(embed_id="L1", capacity_tonnes=2.5, position=(100, 0, 2500), weight_kg=1.5)
    ]
    
    cage = engine.create_rebar_assembly(
        main_bars=main_bars,
        secondary_bars=secondary_bars,
        couplers=couplers,
        lifting_embeds=embeds,
        name="BEAM_CAGE"
    )
    
    assert cage.cage_mark == "RC1"
    assert len(cage.main_rebars) == 2
    assert len(cage.secondary_rebars) == 2
    assert len(cage.couplers) == 2
    assert len(cage.lifting_embeds) == 1
    
    # Second cage gets next mark
    cage_2 = engine.create_rebar_assembly(main_bars=main_bars, name="BEAM_CAGE_2")
    assert cage_2.cage_mark == "RC2"

def test_column_cage_macro_and_physical_properties():
    """Verify 4-bar column cage generation with physical properties calculation."""
    engine = RebarAssemblyEngine(prefix="CA")
    cage = engine.create_column_cage(
        column_dx=400.0,
        column_dy=400.0,
        column_dz=3000.0,
        cover=40.0,
        main_bar_size="20M",
        main_bar_dia=20.0,
        stirrup_bar_size="10M",
        stirrup_bar_dia=10.0,
        stirrup_spacing=200.0,
        add_couplers=True
    )
    
    assert cage.cage_mark == "CA1"
    assert len(cage.main_rebars) == 4
    assert len(cage.secondary_rebars) >= 14
    assert len(cage.couplers) == 4
    assert len(cage.lifting_embeds) == 2
    
    # 1. Total Weight verification
    total_wt = cage.compute_total_weight()
    assert total_wt > 35.0  # Main bars + stirrups + couplers + lifting inserts
    
    # 2. Bounding Box verification
    min_pt, max_pt, dims = cage.compute_bounding_box()
    assert dims[0] <= 400.0
    assert dims[1] <= 400.0
    assert dims[2] <= 3000.0
    
    # 3. Center of Gravity (COG) balance
    cog = cage.compute_center_of_gravity()
    # Symmetry across X and Y should place COG near 0.0 in X and Y
    assert abs(cog[0]) < 25.0
    assert abs(cog[1]) < 25.0
    # Z COG should be approximately at middle of height
    assert 1000.0 < cog[2] < 2000.0
    
    # 4. Cage Schedule summary
    sched = cage.generate_cage_schedule()
    assert sched["main_bar_count"] == 4
    assert sched["coupler_count"] == 4
    assert sched["lifting_embed_count"] == 2
    assert sched["total_weight_kg"] == total_wt

def test_zero_emojis_in_phase137_sources():
    """Enforce strict zero emoji policy across rebar assembly files."""
    files = [
        os.path.join(os.path.dirname(__file__), "..", "core", "rebar_assembly_engine.py"),
        __file__
    ]
    for fpath in files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        for ch in content:
            code = ord(ch)
            is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
            assert not is_emoji, f"Forbidden emoji U+{code:04X} found in {fpath}"
