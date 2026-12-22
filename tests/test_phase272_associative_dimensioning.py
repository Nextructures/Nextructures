"""
test_phase272_associative_dimensioning.py - Test Suite for Multi-View Associative Dimensioning Engine Parity.

Verifies Phase 272 capabilities:
- Tekla 2022 collision-avoidance relaxation solver (DimensionRelaxationSolver)
- Dimension line offset stepping (10mm, 18mm, 26mm stacking rules)
- Tight text leader dogleg relaxation when segment span < 12mm
- Combined Chain + Running cumulative dimensions (e.g. "120 (480)")
- Skewed member bevel angle (degrees) and slope triangle ratio (1:X)
- Elevation datum triangles with associative elevation marks (+3.600, +-0.000, -1.250)
- Associative dynamic update when upstream 3D elements move

Strict Zero-Emoji Policy Enforced.
"""

import sys
import os
import pytest
from core.associative_dimension_engine import (
    AssociativeDimensionEngine, StraightDimensionSet, DimensionSegment,
    DimensionRelaxationSolver, BevelAngleDimension, ElevationDatumTriangle
)


def test_dimension_line_stacking_relaxation():
    """Validates automatic offset stepping (10mm, 18mm, 26mm) based on chain span."""
    engine = AssociativeDimensionEngine()

    # Chain 1: Detailed tight hole pattern (span 300mm)
    ds1 = engine.create_dimension_set(set_id=1, dim_type="CHAIN", orientation="HORIZONTAL", scale=0.05)
    engine.add_anchor(set_id=1, object_id=101, feature_type="HOLE", pt_2d=(10.0, 100.0))
    engine.add_anchor(set_id=1, object_id=101, feature_type="HOLE", pt_2d=(16.0, 100.0))
    engine.add_anchor(set_id=1, object_id=101, feature_type="HOLE", pt_2d=(25.0, 100.0))

    # Chain 2: Overall beam length (span 6000mm)
    ds2 = engine.create_dimension_set(set_id=2, dim_type="CHAIN", orientation="HORIZONTAL", scale=0.05)
    engine.add_anchor(set_id=2, object_id=100, feature_type="START", pt_2d=(0.0, 100.0))
    engine.add_anchor(set_id=2, object_id=100, feature_type="END", pt_2d=(300.0, 100.0))

    # Solve relaxation
    engine.solve_relaxation()

    # Innermost chain (holes) should get 10mm base offset
    assert ds1.offset_distance == 10.0
    # Outermost overall dimension chain should step to 18mm (10 + 8)
    assert ds2.offset_distance == 18.0


def test_tight_text_leader_dogleg_relaxation():
    """Validates that tight dimension segments (< 12mm) relax text outside with leader lines."""
    seg_tight = DimensionSegment(
        p1=(50.0, 100.0),
        p2=(55.0, 100.0),  # 5mm span on sheet
        measured_length=100.0,
        text_pos=(52.5, 103.0),
        dimension_text="100"
    )

    DimensionRelaxationSolver.apply_tight_text_relaxation(seg_tight)
    assert seg_tight.has_leader is True
    assert seg_tight.leader_start == (52.5, 100.0)
    assert seg_tight.leader_end is not None
    # Text pos pushed outside
    assert seg_tight.text_pos[0] > 55.0


def test_combined_chain_and_running_dimensions():
    """Validates combined chain incremental and cumulative running annotations."""
    engine = AssociativeDimensionEngine()
    ds = engine.create_dimension_set(set_id=10, dim_type="COMBINED", orientation="HORIZONTAL", scale=0.05)

    # 3 holes at 0, 120, 360 mm
    engine.add_anchor(set_id=10, object_id=200, feature_type="HOLE", pt_2d=(0.0, 50.0))
    engine.add_anchor(set_id=10, object_id=200, feature_type="HOLE", pt_2d=(6.0, 50.0))   # 120mm
    engine.add_anchor(set_id=10, object_id=200, feature_type="HOLE", pt_2d=(18.0, 50.0))  # 240mm -> total 360mm

    assert len(ds.segments) == 2
    # First segment: 120 incremental, 120 running
    assert ds.segments[0].measured_length == 120.0
    assert ds.segments[0].cumulative_length == 120.0
    assert "120 (120)" in ds.segments[0].dimension_text

    # Second segment: 240 incremental, 360 running
    assert ds.segments[1].measured_length == 240.0
    assert ds.segments[1].cumulative_length == 360.0
    assert "240 (360)" in ds.segments[1].dimension_text


def test_bevel_angle_and_slope_triangle():
    """Validates calculation of rafter slope triangle and bevel degrees."""
    # 1:4 roof slope (rise 1500 on run 6000)
    res = BevelAngleDimension.calculate_bevel(run_dx=6000.0, rise_dy=1500.0)
    assert res["slope_str"] == "1:4"
    assert abs(res["angle_deg"] - 14.04) < 0.1

    # 45-degree brace
    res45 = BevelAngleDimension.calculate_bevel(run_dx=2000.0, rise_dy=2000.0)
    assert res45["slope_str"] == "1:1"
    assert abs(res45["angle_deg"] - 45.0) < 0.01


def test_elevation_datum_triangle():
    """Validates elevation mark formatting (+3.600, +-0.000, -1.250) and triangle vertices."""
    # Positive elevation
    assert ElevationDatumTriangle.format_elevation_mark(3600.0) == "+3.600"
    assert ElevationDatumTriangle.format_elevation_mark(12500.0) == "+12.500"

    # Datum level (0)
    assert ElevationDatumTriangle.format_elevation_mark(0.0) == "+-0.000"

    # Negative elevation
    assert ElevationDatumTriangle.format_elevation_mark(-1250.0) == "-1.250"

    # Triangle geometry
    tri_pts = ElevationDatumTriangle.generate_datum_triangle_points((100.0, 200.0), size_mm=6.0)
    assert len(tri_pts) == 3
    assert tri_pts[0] == (100.0, 200.0)


def test_associative_dynamic_model_update():
    """Validates that moving an object feature updates dimensions associatively."""
    engine = AssociativeDimensionEngine()
    ds = engine.create_dimension_set(set_id=20, dim_type="CHAIN", scale=0.05)
    engine.add_anchor(set_id=20, object_id="COL_1", feature_type="BASE", pt_2d=(0.0, 0.0))
    engine.add_anchor(set_id=20, object_id="COL_2", feature_type="BASE", pt_2d=(100.0, 0.0))  # 2000mm

    assert ds.segments[0].measured_length == 2000.0

    # Move COL_2 from X=100.0 to X=150.0 (3000mm)
    engine.update_object_position(object_id="COL_2", new_pt_2d=(150.0, 0.0), feature_type="BASE")
    assert ds.segments[0].measured_length == 3000.0


def test_strict_zero_emoji_compliance():
    """Enforces zero emojis in test source."""
    with open(__file__, "r", encoding="utf-8") as f:
        content = f.read()
    for char in content:
        code = ord(char)
        assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), f"Found emoji U+{code:X}"
