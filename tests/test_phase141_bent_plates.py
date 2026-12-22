import os
import tempfile
import pytest

from core.bent_plate_engine import (
    BentPlateEngine, FlatPattern, BendLine, BendDirection
)

def test_bend_allowance_calculation():
    """Verify standard neutral axis Bend Allowance (BA) formula."""
    # 90 deg bend, R = 10mm, t = 10mm, K = 0.33 -> BA = (pi/2) * (10 + 3.3) = 1.5708 * 13.3 = 20.89mm
    ba = BentPlateEngine.calculate_bend_allowance(
        angle_deg=90.0,
        inner_radius=10.0,
        thickness=10.0,
        k_factor=0.33
    )
    assert ba == pytest.approx(20.89, abs=0.1)

def test_unfold_l_bracket_and_holes():
    """Verify unfolding of single-bend L-bracket with bend lines and bolt cutouts."""
    pattern = BentPlateEngine.unfold_l_bracket(
        flange1_len=200.0,
        flange2_len=250.0,
        width=150.0,
        thickness=8.0,
        angle_deg=90.0,
        inner_radius=8.0,
        part_mark="BRACKET_01",
        holes=[(50.0, 75.0, 22.0)]
    )
    
    assert pattern.part_mark == "BRACKET_01"
    assert pattern.thickness == 8.0
    assert pattern.overall_width == 150.0
    assert pattern.overall_length > 400.0
    assert len(pattern.bend_lines) == 1
    assert len(pattern.inner_contours) == 1
    assert pattern.bend_lines[0].direction == BendDirection.UP
    assert "90 DEG" in pattern.bend_lines[0].label

def test_unfold_u_channel_and_dxf_export():
    """Verify dual-bend U-channel unfolding and DXF file generation."""
    pattern = BentPlateEngine.unfold_u_channel(
        web_len=300.0,
        flange1_len=150.0,
        flange2_len=150.0,
        width=500.0,
        thickness=12.0,
        inner_radius=15.0,
        part_mark="CHUTE_CHANNEL_1"
    )
    
    assert len(pattern.bend_lines) == 2
    assert pattern.overall_width == 500.0
    assert pattern.overall_length > 500.0
    
    # Export to DXF
    dxf_text = pattern.to_dxf_string()
    assert "SECTION" in dxf_text
    assert "ENTITIES" in dxf_text
    assert "CUTTING_LINE" in dxf_text
    assert "BEND_LINE" in dxf_text
    assert "EOF" in dxf_text
    
    with tempfile.TemporaryDirectory() as tmpdir:
        dxf_path = os.path.join(tmpdir, "channel.dxf")
        with open(dxf_path, "w", encoding="ascii") as f:
            f.write(dxf_text)
        assert os.path.exists(dxf_path)
        assert os.path.getsize(dxf_path) > 100

def test_cylindrical_panel_unfold():
    """Verify rolling development of curved cylindrical chute liner."""
    pattern = BentPlateEngine.unfold_cylindrical_panel(
        radius=500.0,
        arc_angle_deg=180.0,  # Half cylinder
        height=1200.0,
        thickness=15.0,
        part_mark="HALF_PIPE_1"
    )
    # Developed width = pi * (R + K*t) = pi * (500 + 0.33*15) = pi * 504.95 ~ 1586.3mm
    assert pattern.overall_length == pytest.approx(1586.3, abs=2.0)
    assert pattern.overall_width == 1200.0
    assert len(pattern.bend_lines) == 0

def test_zero_emojis_in_phase141_sources():
    """Enforce strict zero emoji policy across bent plate sources."""
    files = [
        os.path.join(os.path.dirname(__file__), "..", "core", "bent_plate_engine.py"),
        __file__
    ]
    for fpath in files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        for ch in content:
            code = ord(ch)
            is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
            assert not is_emoji, f"Forbidden emoji U+{code:04X} found in {fpath}"
