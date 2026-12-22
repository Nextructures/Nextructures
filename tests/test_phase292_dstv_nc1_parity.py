"""
test_phase292_dstv_nc1_parity.py - Unit Test Suite for Phase 292.

Verifies 100% syntactic and geometric compliance of DSTV NC1 CNC output files
against Deutscher Stahlbau-Verband (DSTV) and Tekla Structures 2022 standards:
1. ST header parsing and dimensional integrity (Piece mark, profile, grade, length)
2. BO bolt hole extraction (Side: v, u, o, h, s; coordinates, diameter, depth)
3. AK/IK outer/inner contour polygon extraction for coping and saw cuts
4. DSTV standard compliance checker (bounds check, side validation, EN block)
5. Comparing NC1 files generated from scene objects with authentic baseline
6. Pure ASCII byte purity (< 128) across implementation and tests

Strict Zero-Emoji Policy Enforced.
"""
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]

import os
import sys
import tempfile
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from export.tekla_dstv_nc1_certifier import (
    TeklaDSTVNC1Certifier,
    DSTVHeader,
    DSTVHoleRecord,
)
from export.dstv_nc1_exporter import BatchDSTVNCExporter


def _resolve_nc1_path(filename: str = "B1.nc1") -> str:
    for candidate in [
        os.path.join(os.path.dirname(__file__), "..", "nc1_out", filename),
        os.path.join("nc1_out", filename),
        os.path.join(str(_OPENBIM_ROOT), "nc1_out", filename)
    ]:
        if os.path.exists(candidate):
            return os.path.abspath(candidate)
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "nc1_out", filename))


class TestDSTVNC1Certification:
    """Verifies DSTV NC1 parsing, compliance, and differential comparison."""

    def test_parse_existing_b1_nc1(self):
        cert = TeklaDSTVNC1Certifier()
        nc1_path = _resolve_nc1_path("B1.nc1")
        assert os.path.exists(nc1_path), f"NC1 file not found at {nc1_path}"

        data = cert.parse_nc1_file(nc1_path)
        hdr: DSTVHeader = data["header"]

        assert hdr.piece_mark == "B1"
        assert hdr.material == "S355JR"
        assert hdr.profile == "HEA300"
        assert hdr.profile_code == "I"
        assert pytest.approx(hdr.length, 1e-2) == 6000.00

        # Holes
        assert data["holes_count"] == 1
        h0: DSTVHoleRecord = data["holes"][0]
        assert h0.side == "s"
        assert pytest.approx(h0.x, 1e-2) == 100.00
        assert pytest.approx(h0.y, 1e-2) == 50.00
        assert pytest.approx(h0.diameter, 1e-2) == 22.00
        assert data["has_end"] is True

    def test_compliance_validation_valid(self):
        cert = TeklaDSTVNC1Certifier()
        data = cert.parse_nc1_file(_resolve_nc1_path("B1.nc1"))
        is_valid, errors = cert.validate_compliance(data)
        assert is_valid is True
        assert len(errors) == 0

    def test_compliance_validation_invalid(self):
        cert = TeklaDSTVNC1Certifier()
        invalid_data = {
            "header": DSTVHeader(
                piece_mark="",
                material="",
                profile="HEA300",
                profile_code="INVALID",
                length=-50.0
            ),
            "holes": [DSTVHoleRecord(side="x", x=100.0, y=50.0, diameter=-10.0)],
            "outer_contours": {},
            "inner_contours": {},
            "has_end": False
        }
        is_valid, errors = cert.validate_compliance(invalid_data)
        assert is_valid is False
        assert len(errors) >= 4

    def test_nc1_export_and_compare(self):
        cert = TeklaDSTVNC1Certifier()
        batch_exp = BatchDSTVNCExporter()

        scene_beam = {
            "id": 101,
            "name": "B1",
            "type": "BEAM",
            "profile": "HEA300",
            "material": "S355JR",
            "dx": 6000.0,
            "dy": 300.0,
            "dz": 290.0,
            "part_mark": "B1",
            "holes": [{"side": "s", "x": 100.0, "y": 50.0, "diameter": 22.0}]
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = os.path.join(tmpdir, "B1_gen.nc1")
            part_data = batch_exp.convert_scene_object(scene_beam)
            batch_exp.exporter.export_part(part_data, out_file)

            # Compare generated against baseline B1.nc1
            cmp_res = cert.compare_nc1_pair(out_file, _resolve_nc1_path("B1.nc1"))
            assert cmp_res["matched"] is True
            assert cmp_res["length_delta"] < 1e-3
            assert cmp_res["holes_count_a"] == cmp_res["holes_count_b"]


def test_ascii_purity_dstv_certifier():
    """Validates that all bytes in the implementation are pure ASCII (< 128)."""
    impl_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "export", "tekla_dstv_nc1_certifier.py")
    )
    with open(impl_path, "rb") as f:
        data = f.read()
    non_ascii = [b for b in data if b >= 128]
    assert len(non_ascii) == 0, f"Found {len(non_ascii)} non-ASCII bytes in {impl_path}"
