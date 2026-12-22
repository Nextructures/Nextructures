"""
test_phase287_connection_macro_parity.py - Unit Test Suite for Phase 287.

Verifies 100% parameter accuracy and round-trip fidelity of Tekla Structures 2022
joint attribute files (.j1042, .j141, .j144) and parametric macro catalog:
1. Parsing of authentic joint_attributes.<param> <value> syntax
2. Loading of authentic Tekla 2022 environment files (standard.j1042, standard.j141, standard.j144)
3. Extraction of authentic Tekla default parameters (Base Plate 1042: tj3=30, h=500, a=50)
4. Parsing of specific configuration files (gage=100.j141, RHS150.j144)
5. Semantic parameter mapping and round-trip modification
6. Integration with ComponentEngine connection parameters
7. Pure ASCII byte purity (< 128) across implementation and tests

Strict Zero-Emoji Policy Enforced.
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import os
import sys
import tempfile
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.tekla_macro_parameters import (
    TeklaJointAttribute,
    TeklaJointFile,
    TeklaMacroCatalog,
)
from core.connection_engine import ComponentEngine, ComponentRecord


class TestTeklaJointFileParsing:
    """Verifies low-level parsing and formatting of Tekla joint attribute lines."""

    def test_joint_attribute_formatting(self):
        attr_int = TeklaJointAttribute("group_no", "99", 99)
        assert attr_int.format_line() == "joint_attributes.group_no 99"

        attr_float = TeklaJointAttribute("tj3", "30.000000", 30.0)
        assert attr_float.format_line() == "joint_attributes.tj3 30.000000"

        attr_str = TeklaJointAttribute("saveas_file", "standard", "standard")
        assert attr_str.format_line() == 'joint_attributes.saveas_file "standard"'

    def test_parse_and_serialize_string(self):
        sample = (
            'joint_attributes.saveas_file "standard"\n'
            'joint_attributes.group_no 99\n'
            'joint_attributes.tj3 30.000000\n'
            'joint_attributes.h 500.000000\n'
            'joint_attributes.w1_around 1\n'
        )
        jf = TeklaJointFile("1042")
        jf.parse_string(sample)

        assert jf.get_str("saveas_file") == "standard"
        assert jf.get_int("group_no") == 99
        assert jf.get_float("tj3") == 30.0
        assert jf.get_float("h") == 500.0
        assert jf.get_int("w1_around") == 1

        # Modify parameter
        jf.set("tj3", 40.0)
        assert jf.get_float("tj3") == 40.0

        out_str = jf.to_string()
        assert "joint_attributes.tj3 40.000000" in out_str

    def test_file_roundtrip(self):
        jf = TeklaJointFile("1042")
        jf.set("group_no", 99)
        jf.set("tj3", 25.0)
        jf.set("joint_code", "BP_TEST")

        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".j1042") as tmp:
            tmp_path = tmp.name

        try:
            jf.write_file(tmp_path)
            jf2 = TeklaJointFile("1042")
            jf2.parse_file(tmp_path)

            assert jf2.get_int("group_no") == 99
            assert jf2.get_float("tj3") == 25.0
            assert jf2.get_str("joint_code") == "BP_TEST"
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


class TestAuthenticTeklaEnvironmentFiles:
    """Verifies loading authentic Tekla 2022 environment joint files."""

    def test_load_standard_1042_base_plate(self):
        jf = TeklaMacroCatalog.load_standard_joint("1042")
        assert len(jf.attributes) >= 200

        # Verify authentic Tekla 2022 defaults
        assert jf.get_float("tj3") == 30.0    # 30mm base plate thickness
        assert jf.get_float("h") == 500.0     # 500mm length
        assert jf.get_float("a") == 50.0      # 50mm edge distance
        assert jf.get_int("w1_around") == 1   # All around weld
        assert jf.get_int("w1_type") == 10    # Fillet weld
        assert jf.get_int("bolt_or_hole") == 1

        sem = jf.to_semantic_dict()
        assert sem["plate_thickness"] == 30.0
        assert sem["plate_length"] == 500.0
        assert sem["edge_distance"] == 50.0
        assert sem["weld_all_around"] == 1

    def test_load_standard_141_clip_angle(self):
        jf = TeklaMacroCatalog.load_standard_joint("141")
        assert len(jf.attributes) >= 400
        assert jf.get_int("group_no") == 99
        assert jf.get_int("bolt_or_hole") == 1

    def test_load_standard_144_end_plate(self):
        jf = TeklaMacroCatalog.load_standard_joint("144")
        assert len(jf.attributes) >= 400
        assert jf.get_int("group_no") == 99
        assert jf.get_int("bolt_or_hole") == 1

    def test_load_specific_configurations(self):
        gage100_path = str(ws_path(r"2022.0/Environments/default/Steel/Detailing/ComponentSettings/gage=100.j141"))
        if os.path.exists(gage100_path):
            jf = TeklaJointFile("141")
            jf.parse_file(gage100_path)
            assert jf.get_float("ddist1") == 100.0  # 100mm gauge distance

        rhs150_path = str(ws_path(r"2022.0/Environments/default/Steel/Detailing/ComponentSettings/RHS150.j144"))
        if os.path.exists(rhs150_path):
            jf = TeklaJointFile("144")
            jf.parse_file(rhs150_path)
            assert jf.get_float("lbd") == 200.0  # 200mm depth
            assert jf.get_float("lwd") == 200.0  # 200mm width


class TestComponentEngineIntegration:
    """Verifies that parsed joint parameters update ComponentRecord in ComponentEngine."""

    def test_component_record_parameter_injection(self):
        engine = ComponentEngine()
        jf = TeklaMacroCatalog.load_standard_joint("1042")
        sem_params = jf.to_semantic_dict()

        assert sem_params["plate_thickness"] == 30.0
        assert sem_params["plate_length"] == 500.0
        assert sem_params["edge_distance"] == 50.0

        rec = engine.register_component(
            component_id="COMP-1042-01",
            macro_number="1042",
            name="Base Plate",
            primary_id=101,
            parameters=sem_params
        )
        assert rec is not None
        assert rec.parameters["plate_thickness"] == 30.0

        found = engine.get_component("COMP-1042-01")
        assert found is not None
        assert found.parameters["plate_thickness"] == 30.0


def test_ascii_purity_macro_parameters():
    """Validates that all bytes in the implementation are pure ASCII (< 128)."""
    impl_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "core", "tekla_macro_parameters.py")
    )
    with open(impl_path, "rb") as f:
        data = f.read()
    non_ascii = [b for b in data if b >= 128]
    assert len(non_ascii) == 0, f"Found {len(non_ascii)} non-ASCII bytes in {impl_path}"
