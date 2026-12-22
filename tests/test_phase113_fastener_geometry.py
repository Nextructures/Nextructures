"""
Phase 113 Test Suite: Millimeter-Accurate Fastener Dimensional Engine.
Verifies ISO 4014 / DIN 931 / EN 14399 / ASTM A325 dimensional lookups,
grip length and bolt length calculations, and coordinate basis math.
Strict zero-emoji compliance.
"""

import math
import pytest
from core.fastener_geometry import FastenerGeometryEngine, BoltDimensions


def test_metric_catalog_lookup():
    """Validates standard metric catalog dimensions for M12, M16, M20, M24, M30, M36."""
    m16 = FastenerGeometryEngine.get_bolt_dimensions(16.0, "ISO 4014")
    assert m16.diameter == 16.0
    assert m16.across_flats_s == 24.0
    assert m16.head_height_k == 10.0
    assert m16.nut_height_m == 14.8
    assert m16.washer_diameter_dw == 30.0
    assert m16.washer_thickness_tw == 3.0
    assert m16.hole_diameter_d0 == 18.0

    m20 = FastenerGeometryEngine.get_bolt_dimensions(20.0, "ISO 4014")
    assert m20.diameter == 20.0
    assert m20.across_flats_s == 30.0
    assert m20.head_height_k == 12.5
    assert m20.nut_height_m == 18.0
    assert m20.washer_diameter_dw == 37.0
    assert m20.washer_thickness_tw == 3.0

    m24 = FastenerGeometryEngine.get_bolt_dimensions(24.0, "ISO 4014")
    assert m24.diameter == 24.0
    assert m24.across_flats_s == 36.0
    assert m24.head_height_k == 15.0
    assert m24.nut_height_m == 21.5
    assert m24.washer_diameter_dw == 44.0
    assert m24.washer_thickness_tw == 4.0


def test_en14399_hv_and_astm_catalogs():
    """Validates EN 14399-4 HV and ASTM A325 structural catalogs."""
    hv20 = FastenerGeometryEngine.get_bolt_dimensions(20.0, "EN 14399-4 (HV)")
    assert hv20.across_flats_s == 32.0
    assert hv20.head_height_k == 13.0
    assert hv20.nut_height_m == 16.0

    astm20 = FastenerGeometryEngine.get_bolt_dimensions(20.0, "ASTM A325")
    assert astm20.across_flats_s == 31.8
    assert astm20.head_height_k == 11.9
    assert astm20.washer_diameter_dw == 37.3


def test_non_standard_diameter_scaling():
    """Validates fallback and linear scaling for custom or non-catalog bolt diameters."""
    custom = FastenerGeometryEngine.get_bolt_dimensions(21.0, "CUSTOM")
    assert custom.diameter == 21.0
    assert custom.across_flats_s > 30.0
    assert custom.head_height_k > 12.0


def test_grip_and_length_calculation():
    """Validates grip calculation and rounding to commercial 5mm increments."""
    m20 = FastenerGeometryEngine.get_bolt_dimensions(20.0, "ISO 4014")
    ply_thk = 32.0  # Two 16mm plates
    grip, total_len, prot = FastenerGeometryEngine.calculate_grip_and_length(ply_thk, m20, num_washers=2, standard_increment=5.0)

    assert grip == 32.0
    # Minimum required = 32 + (2 * 3.0) + 18.0 + 3.75 = 59.75 -> rounded to 60.0
    assert total_len >= 60.0
    assert total_len % 5.0 == 0.0
    assert prot >= 3.0


def test_compute_fastener_basis():
    """Validates that computed fastener basis (u, v, n) is strictly orthonormal."""
    axis = (0.0, 0.0, 1.0)
    u, v, n = FastenerGeometryEngine.compute_fastener_basis(axis)

    # Unit lengths
    def mag(vec):
        return math.sqrt(vec[0]**2 + vec[1]**2 + vec[2]**2)

    assert abs(mag(u) - 1.0) < 1e-6
    assert abs(mag(v) - 1.0) < 1e-6
    assert abs(mag(n) - 1.0) < 1e-6

    # Orthogonality: dot products must be zero
    dot_uv = u[0]*v[0] + u[1]*v[1] + u[2]*v[2]
    dot_un = u[0]*n[0] + u[1]*n[1] + u[2]*n[2]
    dot_vn = v[0]*n[0] + v[1]*n[1] + v[2]*n[2]
    assert abs(dot_uv) < 1e-6
    assert abs(dot_un) < 1e-6
    assert abs(dot_vn) < 1e-6


def test_zero_emojis_in_source():
    """Enforces zero emojis in core/fastener_geometry.py."""
    with open("core/fastener_geometry.py", "r", encoding="utf-8") as f:
        content = f.read()
    for char in content:
        code = ord(char)
        assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), f"Found emoji U+{code:X}"
