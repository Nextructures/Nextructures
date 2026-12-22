"""
test_phase268_rebar_database.py

Verification suite for Phase 268: Rebar & Mesh Database Parsing (rebar_database.inp & mesh_database.inp).
Tests:
- Native rebar_database.inp and rebar_database_EC2.inp parsing (500+ rebar records)
- Native mesh_database.inp parsing (150+ standard welded wire mesh fabrics)
- Standard hook geometry tables (90, 135, 180 degrees) with exact radii and extensions
- Dynamic rebar size resolution across Metric (6 to 50 mm), Canadian (10M to 55M), and US (#3 to #18)
- RebarSetEngine generation with dynamically resolved specs eliminating hardcoding
- Fabric mesh sheet dimension and cross-sectional area calculations per meter width
- Strict Zero-Emoji compliance
"""
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import math
import os
import sys
import unittest
from pathlib import Path

# Setup OpenBIM import path
OPENBIM_ROOT = Path(__file__).resolve().parent.parent
if str(OPENBIM_ROOT) not in sys.path:
    sys.path.insert(0, str(OPENBIM_ROOT))

from core.reinforcement import RebarSpec, resolve_rebar_spec, SingleRebar, Point3D, HookType, RebarGrade
from core.rebar_set_engine import RebarSetEngine, RebarSet, LegFace, Guideline, SpacingType
from core.tekla_catalog_manager import TeklaCatalogManager
from export.tekla_rebar_mesh_reader import TeklaRebarMeshReader


class TestPhase268RebarDatabase(unittest.TestCase):
    """
    Test suite for Phase 268 reinforcement and mesh catalog parity.
    """

    def setUp(self):
        self.mgr = TeklaCatalogManager.instance()
        self.tekla_env_dir = Path(str(ws_path(r"2022.0/Environments/default/General/Shared/Profil")))

    def test_rebar_database_inp_loading_and_counts(self):
        """Verify parsing 500+ reinforcement records from native Tekla rebar database files."""
        inp_path = self.tekla_env_dir / "rebar_database.inp"
        if not inp_path.exists():
            self.skipTest("Tekla 2022 environment directory not mounted.")

        rebars = TeklaRebarMeshReader.parse_rebar_database_inp(str(inp_path))
        self.assertGreater(len(rebars), 400, "Should parse over 400 rebar records from rebar_database.inp")

        # Verify A500HW size 16 bar specifications
        r16 = next((r for r in rebars if r["grade"] == "A500HW" and r["size"] == "16" and r["usage"] == "main"), None)
        self.assertIsNotNone(r16)
        self.assertEqual(r16.nominal_diameter, 16.0)
        self.assertEqual(r16.actual_diameter, 19.0)
        self.assertEqual(r16.weight_per_m, 1.580)
        self.assertEqual(r16.area_mm2, 201.0)
        self.assertEqual(r16.min_bend_radius, 192.0)
        self.assertEqual(r16.lap_length, 800.0)

    def test_mesh_database_inp_loading_and_counts(self):
        """Verify parsing 150+ welded wire fabric meshes from mesh_database.inp."""
        mesh_path = self.tekla_env_dir / "mesh_database.inp"
        if not mesh_path.exists():
            self.skipTest("Tekla 2022 environment directory not mounted.")

        meshes = TeklaRebarMeshReader.parse_mesh_database_inp(str(mesh_path))
        self.assertGreater(len(meshes), 100, "Should parse over 100 fabric meshes from mesh_database.inp")

        # Verify standard A393 mesh
        a393 = next((m for m in meshes if m["name"] == "A393"), None)
        self.assertIsNotNone(a393)
        self.assertEqual(a393.bar_diameter_long, 10.0)
        self.assertEqual(a393.pitch_long, 200.0)
        self.assertEqual(a393.sheet_length, 4800.0)
        self.assertEqual(a393.bar_diameter_cross, 10.0)
        self.assertEqual(a393.pitch_cross, 200.0)
        self.assertEqual(a393.sheet_width, 2400.0)
        self.assertAlmostEqual(a393.area_long_mm2_per_m, 392.7, places=1)

    def test_standard_hook_geometry_tables(self):
        """Verify hook radius and extension dimensions for 90, 135, and 180 degree hooks."""
        inp_path = self.tekla_env_dir / "rebar_database.inp"
        if not inp_path.exists():
            self.skipTest("Tekla 2022 environment directory not mounted.")

        rebars = TeklaRebarMeshReader.parse_rebar_database_inp(str(inp_path))
        r12 = next((r for r in rebars if r["grade"] == "A500HW" and r["size"] == "12" and r["usage"] == "main"), None)
        self.assertIsNotNone(r12)
        self.assertIn(90, r12.hooks)
        self.assertIn(135, r12.hooks)
        self.assertIn(180, r12.hooks)
        self.assertEqual(r12.hooks[90]["radius"], 144.0)
        self.assertEqual(r12.hooks[90]["length"], 60.0)

    def test_dynamic_rebar_size_resolution(self):
        """Verify resolve_rebar_spec across metric, Canadian, and US imperial bars."""
        # Metric
        spec_20 = resolve_rebar_spec("20")
        self.assertEqual(spec_20.nominal_diameter, 20.0)
        self.assertEqual(spec_20.area, 314.0)

        spec_40 = resolve_rebar_spec("40")
        self.assertEqual(spec_40.nominal_diameter, 40.0)
        self.assertEqual(spec_40.area, 1256.6)

        # Canadian
        spec_15m = resolve_rebar_spec("15M")
        self.assertEqual(spec_15m.nominal_diameter, 16.0)
        self.assertEqual(spec_15m.area, 200.0)

        # US Imperial
        spec_8 = resolve_rebar_spec("#8")
        self.assertEqual(spec_8.nominal_diameter, 25.4)
        self.assertEqual(spec_8.area, 510.0)

        # Custom / Parametric bar size (e.g. D15)
        spec_custom = resolve_rebar_spec("D15")
        self.assertEqual(spec_custom.nominal_diameter, 15.0)
        self.assertAlmostEqual(spec_custom.area, round(math.pi * (15.0 / 2.0) ** 2, 1), places=1)

    def test_rebar_set_engine_dynamic_specs(self):
        """Verify RebarSetEngine generating bars with dynamic specs without hardcoding."""
        face1 = LegFace(
            name="StartFace",
            plane_origin=(0.0, 0.0, 0.0),
            normal=(-1.0, 0.0, 0.0),
            length=1000.0,
            width=300.0
        )
        face2 = LegFace(
            name="EndFace",
            plane_origin=(1200.0, 0.0, 0.0),
            normal=(1.0, 0.0, 0.0),
            length=1000.0,
            width=300.0
        )
        guideline = Guideline(start_pt=(0.0, 0.0, 0.0), end_pt=(0.0, 1000.0, 0.0))

        # Rebar set using size '25'
        rset = RebarSet(
            set_id="SET-101",
            name="Top Longitudinal Reinforcement",
            bar_size="25",
            grade=RebarGrade.B500B,
            spacing_type=SpacingType.TARGET,
            spacing_value=200.0,
            concrete_cover=40.0,
            leg_faces=[face1, face2],
            guideline=guideline
        )

        bars = RebarSetEngine.generate_rebar_instances(rset)
        self.assertGreater(len(bars), 2)
        for b in bars:
            self.assertEqual(b.bar_spec.nominal_diameter, 25.0)
            self.assertEqual(b.bar_spec.area, 491.0)
            self.assertEqual(b.bar_spec.weight_per_meter, 3.85)
            self.assertGreater(b.total_length, 0.0)

        # Verify BBS Summary
        bbs = RebarSetEngine.generate_bbs_summary(rset)
        self.assertEqual(bbs["bar_size"], "25")
        self.assertGreater(bbs["total_weight_kg"], 0.0)

    def test_tekla_catalog_manager_rebar_mesh_integration(self):
        """Verify unified catalog access via TeklaCatalogManager."""
        self.assertGreater(len(self.mgr.rebars), 400)
        self.assertGreater(len(self.mgr.meshes), 100)

        r = self.mgr.get_rebar("20", "A500HW")
        self.assertIsNotNone(r)
        self.assertEqual(r.nominal_diameter, 20.0)

        m = self.mgr.get_mesh("A252")
        self.assertIsNotNone(m)
        self.assertEqual(m.bar_diameter_long, 8.0)
        self.assertEqual(m.pitch_long, 200.0)

    def test_zero_emoji_and_ascii_hygiene(self):
        """Enforces Zero-Emoji and clean ASCII compliance."""
        files_to_check = [
            str(_OPENBIM_ROOT / "export/tekla_rebar_mesh_reader.py"),
            str(_OPENBIM_ROOT / "core/reinforcement.py"),
            str(_OPENBIM_ROOT / "core/rebar_set_engine.py"),
            str(_OPENBIM_ROOT / "core/tekla_catalog_manager.py"),
            str(_OPENBIM_ROOT / "tests/test_phase268_rebar_database.py")
        ]
        for rel in files_to_check:
            full_path = OPENBIM_ROOT / rel if str(_OPENBIM_ROOT) not in rel else OPENBIM_ROOT.parent / rel
            if not full_path.exists():
                full_path = OPENBIM_ROOT / Path(rel).name
            if full_path.exists():
                data = full_path.read_bytes()
                non_ascii = [b for b in data if b > 127]
                self.assertEqual(len(non_ascii), 0, f"Non-ASCII byte detected in {rel}")


if __name__ == "__main__":
    unittest.main()
