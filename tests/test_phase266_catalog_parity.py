"""
test_phase266_catalog_parity.py

Verification suite for Phase 266: Dynamic Material & Profile Catalog Ingestion.
Tests:
- matdb.bin native GZIP decompression and parsing
- profdb.bin native GZIP profile catalog parsing
- profitab.inp parametric profile rule parsing
- MaterialCatalog coverage exceeding 300+ international grades (METRIC-CATALOG-1)
- Category classification across Steel, Concrete, Rebar, Timber, Stainless, Aluminum, and Misc
- Alias resolution (e.g., Fe510B -> S355JR, St37-2 -> S235JR)
- Mechanical section and material property accuracy (E, Fy, Fu, rho, nu)
- TeklaCatalogManager unified profile & material query integration
- Seamless offline fallback robustness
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
import unittest
from pathlib import Path

# Setup OpenBIM import path
OPENBIM_ROOT = Path(__file__).resolve().parent.parent
if str(OPENBIM_ROOT) not in sys.path:
    sys.path.insert(0, str(OPENBIM_ROOT))

from core.materials import MaterialCatalog, MaterialProperties, catalog
from core.tekla_catalog_manager import TeklaCatalogManager
from export.tekla_matdb_reader import TeklaMatdbReader
from export.tekla_profdb_reader import TeklaProfdbBinaryReader, TeklaProfitabReader


class TestPhase266CatalogParity(unittest.TestCase):
    """
    Test suite for Phase 266 dynamic catalog parity.
    """

    def setUp(self):
        self.catalog = catalog
        self.mgr = TeklaCatalogManager.instance()
        self.tekla_env_dir = Path(str(ws_path(r"2022.0/Environments/default/General/Shared/Profil")))

    def test_matdb_bin_decompression_and_reading(self):
        """Test native Tekla matdb.bin parser."""
        matdb_path = self.tekla_env_dir / "matdb.bin"
        if not matdb_path.exists():
            self.skipTest("Tekla 2022 environment directory not mounted.")

        mats = TeklaMatdbReader.parse_matdb_bin(str(matdb_path))
        self.assertGreater(len(mats), 50, "Should load over 50 base records from matdb.bin")

        # Verify S355JR properties from matdb.bin
        self.assertIn("S355JR", mats)
        s355 = mats["S355JR"]
        self.assertEqual(s355["material_type"], "STEEL")
        self.assertEqual(s355["yield_strength"], 355.0)
        self.assertEqual(s355["tensile_strength"], 510.0)
        self.assertEqual(s355["density"], 7850.0)
        self.assertIn("Fe510B", s355["aliases"])

    def test_profdb_bin_decompression_and_reading(self):
        """Test native Tekla profdb.bin parser."""
        profdb_path = self.tekla_env_dir / "profdb.bin"
        if not profdb_path.exists():
            self.skipTest("Tekla 2022 environment directory not mounted.")

        profs = TeklaProfdbBinaryReader.parse_profdb_bin(str(profdb_path))
        self.assertGreater(len(profs), 2000, "Should extract over 2,000 profiles from profdb.bin")

        # Verify CFRHS400X200X8.8 profile
        self.assertIn("CFRHS400X200X8.8", profs)
        p = profs["CFRHS400X200X8.8"]
        self.assertEqual(p["height"], 400.0)
        self.assertEqual(p["width"], 200.0)
        self.assertEqual(p["web_thickness"], 8.8)
        self.assertEqual(p["category"], "RECT_HOLLOW")

    def test_profitab_inp_parsing(self):
        """Test profitab.inp parametric rule parsing."""
        inp_path = self.tekla_env_dir / "profitab.inp"
        if not inp_path.exists():
            self.skipTest("Tekla 2022 environment directory not mounted.")

        rules = TeklaProfitabReader.parse_profitab_inp(str(inp_path))
        self.assertGreater(len(rules), 200, "Should parse over 200 prefix rules from profitab.inp")
        self.assertIn("HI", rules)
        self.assertIn("PHI", rules)
        self.assertIn("PL", rules)
        self.assertIn("L", rules)
        self.assertEqual(rules["HI"]["shape_type"], "I")
        self.assertEqual(rules["PL"]["shape_type"], "PL")

    def test_material_catalog_coverage_and_count(self):
        """METRIC-CATALOG-1: Material Database Coverage exceeding 300+ materials."""
        all_mats = self.catalog.get_all_materials()
        self.assertGreaterEqual(
            len(all_mats), 300,
            f"Catalog must contain at least 300 materials for full parity, found {len(all_mats)}"
        )

    def test_material_types_categorization(self):
        """Verify categorization across all standard structural material families."""
        steels = self.catalog.get_materials_by_type("STEEL")
        concretes = self.catalog.get_materials_by_type("CONCRETE")
        rebars = self.catalog.get_materials_by_type("REBAR")
        timbers = self.catalog.get_materials_by_type("TIMBER")
        stainless = self.catalog.get_materials_by_type("STAINLESS")
        aluminum = self.catalog.get_materials_by_type("ALUMINUM")
        misc = self.catalog.get_materials_by_type("MISC")

        self.assertGreater(len(steels), 200, "Should have 200+ structural steel grades")
        self.assertGreater(len(concretes), 25, "Should have 25+ concrete grades")
        self.assertGreater(len(rebars), 20, "Should have 20+ rebar grades")
        self.assertGreater(len(timbers), 25, "Should have 25+ timber/glulam grades")
        self.assertGreater(len(stainless), 8, "Should have 8+ stainless grades")
        self.assertGreater(len(aluminum), 5, "Should have 5+ aluminum grades")
        self.assertGreater(len(misc), 10, "Should have 10+ misc building materials")

    def test_material_query_and_aliases(self):
        """Verify direct query, alias mapping, and case-insensitive resolution."""
        # Direct lookup
        s355 = self.catalog.get_material("S355JR")
        self.assertIsNotNone(s355)
        self.assertEqual(s355.name, "S355JR")

        # Alias lookup: Fe510B -> S355JR
        alias_s355 = self.catalog.get_material("Fe510B")
        self.assertIsNotNone(alias_s355)
        self.assertEqual(alias_s355.name, "S355JR")

        # Alias lookup: St37-2 -> S235JR
        alias_s235 = self.catalog.get_material("St37-2")
        self.assertIsNotNone(alias_s235)
        self.assertEqual(alias_s235.name, "S235JR")

        # Normalized lookup with spaces and hyphens
        a572 = self.catalog.get_material("A 572-50")
        self.assertIsNotNone(a572)
        self.assertEqual(a572.name, "A572-50")

    def test_material_mechanical_properties(self):
        """Verify exact physical and mechanical engineering constants."""
        # Steel constants
        s355 = self.catalog.get_material("S355JR")
        self.assertEqual(s355.density, 7850.0)
        self.assertEqual(s355.elastic_modulus, 210000.0)
        self.assertEqual(s355.poisson_ratio, 0.3)
        self.assertEqual(s355.yield_strength, 355.0)

        # AISC A992
        a992 = self.catalog.get_material("A992")
        self.assertEqual(a992.yield_strength, 345.0)
        self.assertEqual(a992.elastic_modulus, 200000.0)

        # Concrete C30/37
        c30 = self.catalog.get_material("C30/37")
        self.assertEqual(c30.yield_strength, 30.0)
        self.assertEqual(c30.density, 2400.0)
        self.assertEqual(c30.elastic_modulus, 33000.0)

    def test_anchor_rod_materials(self):
        """Verify ASTM F1554 anchor rod steel specifications."""
        f36 = self.catalog.get_material("F1554-36")
        self.assertIsNotNone(f36)
        self.assertEqual(f36.yield_strength, 250.0)

        f55 = self.catalog.get_material("F1554-55")
        self.assertIsNotNone(f55)
        self.assertEqual(f55.yield_strength, 380.0)

        f105 = self.catalog.get_material("F1554-105")
        self.assertIsNotNone(f105)
        self.assertEqual(f105.yield_strength, 724.0)

    def test_tekla_catalog_manager_integration(self):
        """Verify TeklaCatalogManager profile and material unified query engine."""
        # Profiles total count
        self.assertGreater(len(self.mgr.profiles), 2500)

        # Search profiles
        matches = self.mgr.search_profiles("CFRHS", limit=10)
        self.assertGreaterEqual(len(matches), 5)

        # Parametric shape lookup using profitab.inp rules
        prof_param = self.mgr.get_profile("HI400*200*8*12")
        self.assertIsNotNone(prof_param)
        self.assertEqual(prof_param["height"], 400.0)
        self.assertEqual(prof_param["width"], 200.0)
        self.assertEqual(prof_param["web_thickness"], 8.0)
        self.assertEqual(prof_param["flange_thickness"], 12.0)

        # Material lookup through manager
        mat = self.mgr.get_material("B500B")
        self.assertIsNotNone(mat)
        self.assertEqual(mat.material_type, "REBAR")
        self.assertEqual(mat.yield_strength, 500.0)

    def test_offline_fallback_guarantee(self):
        """Verify graceful fallback when given invalid or missing paths."""
        reader = TeklaMatdbReader()
        empty_res = reader.parse_matdb_bin(r"D:\non_existent_dir\matdb.bin")
        self.assertEqual(empty_res, {})

        prof_reader = TeklaProfdbBinaryReader()
        empty_profs = prof_reader.parse_profdb_bin(r"D:\non_existent_dir\profdb.bin")
        self.assertEqual(empty_profs, {})


if __name__ == "__main__":
    unittest.main()
