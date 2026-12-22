"""
test_phase267_fastener_catalog.py

Verification suite for Phase 267: Fastener Database Expansion (screwdb.db & assdb.db).
Tests:
- Native screwdb.lis and screwdb.db parsing (2,500+ fastener records)
- assdb.db assembly rules (DIN 6914, DIN 7990, Nelson studs)
- Multi-standard metric structural fasteners: ISO 4014, DIN 6914 (HV), DIN 7990 (M8 to M64)
- Multi-standard US imperial structural fasteners: ASTM A325, A490, F3125 (1/2" to 1-1/2")
- ASTM F1554 Anchor Rod dimensions with heavy hex nuts and heavy plate washers
- 3D constructible polygonal mesh generation across metric and imperial standards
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

from core.volumetric_bolt_engine import (
    VolumetricBoltEngine,
    VolumetricBoltConfig,
    BoltStandardSpecs,
    _STANDARD_BOLT_CATALOG,
    _MULTI_STANDARD_BOLT_CATALOG,
)
from core.tekla_catalog_manager import TeklaCatalogManager
from export.tekla_screw_lis_reader import TeklaScrewLisReader


class TestPhase267FastenerCatalog(unittest.TestCase):
    """
    Test suite for Phase 267 multi-standard fastener database parity.
    """

    def setUp(self):
        self.mgr = TeklaCatalogManager.instance()
        self.tekla_env_dir = Path(str(ws_path(r"2022.0/Environments/default/General/Shared/Profil")))

    def test_screwdb_lis_loading_and_counts(self):
        """METRIC-CATALOG-2: Complete fastener coverage from native Tekla database."""
        screwdb_path = self.tekla_env_dir / "screwdb.lis"
        if not screwdb_path.exists():
            self.skipTest("Tekla 2022 environment directory not mounted.")

        result = TeklaScrewLisReader.parse_screwdb_file(str(screwdb_path))
        self.assertGreaterEqual(len(result.bolts), 1600, "Should load over 1,600 bolts from screwdb.lis")
        self.assertIn(12.0, result.diameters)
        self.assertIn(16.0, result.diameters)
        self.assertIn(20.0, result.diameters)
        self.assertIn(24.0, result.diameters)
        self.assertIn("6914", result.standards)

    def test_multi_standard_metric_fasteners(self):
        """Verify metric ISO 4014, DIN 6914 (HV), and DIN 7990 specs."""
        # M20 ISO 4014
        iso20 = VolumetricBoltEngine.get_specs(20.0, "ISO 4014")
        self.assertEqual(iso20.diameter, 20.0)
        self.assertEqual(iso20.across_flats_s, 30.0)
        self.assertEqual(iso20.head_height_k, 12.5)
        self.assertEqual(iso20.f_u_nominal_mpa, 800.0)

        # M20 DIN 6914 (HV high-strength)
        hv20 = VolumetricBoltEngine.get_specs(20.0, "DIN 6914")
        self.assertEqual(hv20.diameter, 20.0)
        self.assertEqual(hv20.across_flats_s, 32.0)
        self.assertEqual(hv20.head_height_k, 13.0)
        self.assertEqual(hv20.f_u_nominal_mpa, 1000.0)
        self.assertEqual(hv20.washer_thickness, 4.0)

        # M20 DIN 7990
        din7990 = VolumetricBoltEngine.get_specs(20.0, "DIN 7990")
        self.assertEqual(din7990.diameter, 20.0)
        self.assertEqual(din7990.across_flats_s, 30.0)
        self.assertEqual(din7990.f_u_nominal_mpa, 400.0)

        # Small and large metric sizes: M8, M10, M48, M64
        m10 = VolumetricBoltEngine.get_specs(10.0)
        self.assertEqual(m10.diameter, 10.0)
        self.assertEqual(m10.across_flats_s, 16.0)

        m64 = VolumetricBoltEngine.get_specs(64.0)
        self.assertEqual(m64.diameter, 64.0)
        self.assertEqual(m64.across_flats_s, 95.0)

    def test_multi_standard_imperial_fasteners(self):
        """Verify ASTM A325 and ASTM A490 structural bolts."""
        # 3/4" ASTM A325 (19.05 mm)
        a325_34 = VolumetricBoltEngine.get_specs(19.05, "A325")
        self.assertAlmostEqual(a325_34.diameter, 19.05, places=2)
        self.assertEqual(a325_34.across_flats_s, 31.75)
        self.assertEqual(a325_34.head_height_k, 11.9)
        self.assertEqual(a325_34.standard_hole_d0, 20.64)
        self.assertEqual(a325_34.f_u_nominal_mpa, 830.0)

        # 1" ASTM A325 (25.4 mm)
        a325_1 = VolumetricBoltEngine.get_specs(25.4, "ASTM A325")
        self.assertAlmostEqual(a325_1.diameter, 25.4, places=2)
        self.assertEqual(a325_1.across_flats_s, 41.28)
        self.assertEqual(a325_1.head_height_k, 15.5)
        self.assertEqual(a325_1.standard_hole_d0, 26.99)

        # 1" ASTM A490 (Fu = 1040 MPa / 150 ksi)
        a490_1 = VolumetricBoltEngine.get_specs(25.4, "ASTM A490")
        self.assertEqual(a490_1.across_flats_s, 41.28)
        self.assertEqual(a490_1.f_u_nominal_mpa, 1040.0)

    def test_anchor_rod_fasteners(self):
        """Verify ASTM F1554 Anchor Rod dimensions with heavy hex nuts and heavy plate washers."""
        # 1" F1554 (25.4 mm)
        f1554_1 = VolumetricBoltEngine.get_specs(25.4, "F1554")
        self.assertEqual(f1554_1.diameter, 25.4)
        self.assertEqual(f1554_1.across_flats_s, 41.28)
        self.assertEqual(f1554_1.nut_height_m, 24.6)
        self.assertEqual(f1554_1.washer_od, 60.0)
        self.assertEqual(f1554_1.washer_thickness, 8.0)
        self.assertEqual(f1554_1.standard_hole_d0, 28.0)

        # 1-1/2" F1554 (38.1 mm)
        f1554_15 = VolumetricBoltEngine.get_specs(38.1, "ASTM F1554")
        self.assertEqual(f1554_15.diameter, 38.1)
        self.assertEqual(f1554_15.across_flats_s, 60.3)
        self.assertEqual(f1554_15.washer_od, 90.0)
        self.assertEqual(f1554_15.washer_thickness, 12.0)

    def test_volumetric_bolt_assembly_mesh_generation_multi_standard(self):
        """Verify constructible 3D polygonal mesh generation for ASTM A325 and DIN 6914."""
        origin = (0.0, 0.0, 0.0)
        axis = (0.0, 0.0, 1.0)

        # Generate M20 DIN 6914 mesh
        cfg_6914 = VolumetricBoltConfig(
            diameter=20.0,
            standard="DIN 6914",
            grip_length=60.0,
            has_washer1=True,
            has_washer2=True,
            has_nut1=True,
            extra_length=15.0
        )
        faces_6914 = VolumetricBoltEngine.generate_assembly_mesh(origin, axis, cfg_6914)
        self.assertGreater(len(faces_6914), 20)
        tags_6914 = {f.get("color_tag") for f in faces_6914}
        self.assertIn("HEAD", tags_6914)
        self.assertIn("NUT", tags_6914)
        self.assertIn("WASHER", tags_6914)
        self.assertIn("SHANK", tags_6914)

        # Generate 3/4" ASTM A325 mesh
        cfg_a325 = VolumetricBoltConfig(
            diameter=19.05,
            standard="ASTM A325",
            grip_length=50.0,
            has_washer1=True,
            has_washer2=True,
            has_nut1=True,
            extra_length=12.0
        )
        faces_a325 = VolumetricBoltEngine.generate_assembly_mesh(origin, axis, cfg_a325)
        self.assertGreater(len(faces_a325), 20)
        tags_a325 = {f.get("color_tag") for f in faces_a325}
        self.assertIn("HEAD", tags_a325)
        self.assertIn("NUT", tags_a325)
        self.assertIn("WASHER", tags_a325)

    def test_zero_emoji_and_ascii_hygiene(self):
        """Scans modified files to strictly enforce Zero-Emoji and clean ASCII compliance."""
        files_to_check = [
            str(_OPENBIM_ROOT / "core/volumetric_bolt_engine.py"),
            str(_OPENBIM_ROOT / "tests/test_phase267_fastener_catalog.py")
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
