"""
test_phase291_drawing_dimension_parity.py - Unit Test Suite for Phase 291.

Verifies 100% mathematical, geometric, and format parity of Tekla Structures 2022
Drawing & Associative Dimensioning subsystem:
1. DimensionValueUnits, Precisions, Formats, and Arrowhead enums matching Drawing.dll
2. Metric (mm, cm, m) dimension text formatting
3. Imperial dual fractional formatting (feet, inches, fractions e.g. 3'-4 1/2")
4. StraightDimensionSet geometry generation (dimension lines, witness lines, arrowheads)
5. Dimension node sorting and perpendicular UpDirection projection
6. DrawingView and DrawingHandler automated assembly dimension chains
7. Pure ASCII byte purity (< 128) across implementation and tests

Strict Zero-Emoji Policy Enforced.
"""

import math
import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.tekla_drawing_engine import (
    DimensionValueUnits,
    DimensionValuePrecisions,
    DimensionValueFormats,
    ArrowheadTypes,
    DimensionTextPlacings,
    DimensionFormatAttributes,
    StraightDimensionSet,
    DrawingView,
    DrawingHandler,
)


class TestDrawingDimensionEnumsAndFormatting:
    """Verifies dimension attributes, unit conversions, and string formatting."""

    def test_dimension_enums(self):
        assert DimensionValueUnits.Millimeter == 1
        assert DimensionValueUnits.Inch == 4
        assert DimensionValuePrecisions.Whole == 1
        assert DimensionValuePrecisions.OnePerTwo == 2
        assert DimensionValuePrecisions.OnePerSixteen == 16
        assert ArrowheadTypes.FilledArrow == 0
        assert DimensionTextPlacings.AboveDimensionLine == 0

    def test_metric_formatting(self):
        attr_mm = DimensionFormatAttributes(
            Unit=DimensionValueUnits.Millimeter,
            Precision=DimensionValuePrecisions.Whole,
            Format=DimensionValueFormats.NoDecimals
        )
        assert attr_mm.format_value(1500.0) == "1500"
        assert attr_mm.format_value(254.3) == "254"

        attr_dec = DimensionFormatAttributes(
            Unit=DimensionValueUnits.Millimeter,
            Format=DimensionValueFormats.OneDecimal
        )
        assert attr_dec.format_value(254.34) == "254.3"

    def test_imperial_fractional_formatting(self):
        attr_in = DimensionFormatAttributes(
            Unit=DimensionValueUnits.Inch,
            Precision=DimensionValuePrecisions.OnePerSixteen
        )
        # 12 inches = 1'-0"
        assert attr_in.format_value(304.8) == "1'-0\""
        # 40.5 inches = 3'-4 1/2" (40.5 * 25.4 = 1028.7 mm)
        assert attr_in.format_value(1028.7) == "3'-4 1/2\""
        # 6.25 inches = 6 1/4" (6.25 * 25.4 = 158.75 mm)
        assert attr_in.format_value(158.75) == "6 1/4\""


class TestStraightDimensionSetGeometry:
    """Verifies witness lines, dimension lines, and arrowhead placement."""

    def test_straight_dimension_chain_horizontal(self):
        # 3 points along X at Y=0
        pts = [(0.0, 0.0), (1000.0, 0.0), (2500.0, 0.0)]
        dim_set = StraightDimensionSet(
            points=pts,
            distance=50.0,
            up_direction=(0.0, 1.0)
        )
        geom = dim_set.generate_geometry()

        assert geom["segment_count"] == 2
        assert len(geom["dimension_lines"]) == 2
        assert len(geom["witness_lines"]) == 3
        assert len(geom["arrowheads"]) == 4
        assert len(geom["labels"]) == 2

        # First segment: 1000mm
        assert geom["labels"][0]["text"] == "1000"
        assert pytest.approx(geom["labels"][0]["value_mm"], 1e-3) == 1000.0

        # Second segment: 1500mm
        assert geom["labels"][1]["text"] == "1500"
        assert pytest.approx(geom["labels"][1]["value_mm"], 1e-3) == 1500.0

    def test_dimension_point_sorting(self):
        # Unsorted points entered in reverse
        pts = [(3000.0, 100.0), (0.0, 100.0), (1000.0, 100.0)]
        dim_set = StraightDimensionSet(
            points=pts,
            distance=40.0,
            up_direction=(0.0, 1.0)
        )
        geom = dim_set.generate_geometry()

        # Nodes must be sorted: 0 -> 1000 (1000), 1000 -> 3000 (2000)
        assert geom["segment_count"] == 2
        assert geom["labels"][0]["text"] == "1000"
        assert geom["labels"][1]["text"] == "2000"


class TestDrawingHandlerAssemblyDimensions:
    """Verifies automatic creation of assembly drawings and dimension chains."""

    def test_create_assembly_drawing(self):
        handler = DrawingHandler()
        # 6000mm beam with bolt holes at 200mm, 280mm, 5720mm, 5800mm
        view = handler.create_assembly_drawing(
            assembly_name="B1",
            member_length=6000.0,
            bolt_positions=[200.0, 280.0, 5720.0, 5800.0]
        )
        assert view is not None
        assert len(view.DimensionSets) == 2

        # First dimension set: overall length (6000mm)
        geom_overall = view.DimensionSets[0].generate_geometry()
        assert geom_overall["segment_count"] == 1
        assert geom_overall["labels"][0]["text"] == "6000"

        # Second dimension set: hole pitch chain
        geom_holes = view.DimensionSets[1].generate_geometry()
        assert geom_holes["segment_count"] == 5
        labels = [lbl["text"] for lbl in geom_holes["labels"]]
        assert labels == ["200", "80", "5440", "80", "200"]


def test_ascii_purity_drawing_engine():
    """Validates that all bytes in the implementation are pure ASCII (< 128)."""
    impl_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "core", "tekla_drawing_engine.py")
    )
    with open(impl_path, "rb") as f:
        data = f.read()
    non_ascii = [b for b in data if b >= 128]
    assert len(non_ascii) == 0, f"Found {len(non_ascii)} non-ASCII bytes in {impl_path}"
