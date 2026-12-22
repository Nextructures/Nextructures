"""
Unit and integration tests for Phase 95:
Tekla Profile (.lis) and Screw (screwdb.lis, std_gauges.txt) Catalog Readers,
TeklaCatalogManager singleton, and ProfileCatalog integration.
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
import re
import pytest
from export.tekla_profile_lis_reader import TeklaProfileLisReader
from export.tekla_screw_lis_reader import TeklaScrewLisReader
from core.tekla_catalog_manager import TeklaCatalogManager
from core.profiles import ProfileCatalog, IBeamProfile, HollowRectProfile


TEKLA_2022_ROOT = str(ws_path(r"2022.0"))
HL_LIS_PATH = os.path.join(TEKLA_2022_ROOT, "Environments", "default", "General", "Shared", "Profil", "HL.lis")
SCREWDB_PATH = os.path.join(TEKLA_2022_ROOT, "Environments", "default", "General", "Shared", "Profil", "screwdb.lis")
STD_GAUGES_PATH = os.path.join(TEKLA_2022_ROOT, "Environments", "common", "system", "std_gauges.txt")


def test_parse_hl_lis_file():
    """Verify parsing of authentic Tekla HL.lis profile database."""
    if not os.path.exists(HL_LIS_PATH):
        pytest.skip(f"HL.lis not found at {HL_LIS_PATH}")

    profiles = TeklaProfileLisReader.parse_lis_file(HL_LIS_PATH)
    assert len(profiles) == 24, f"Expected 24 heavy shapes in HL.lis, got {len(profiles)}"

    hl920 = profiles.get("HL920*342")
    assert hl920 is not None, "HL920*342 profile missing from parsed HL.lis"
    assert hl920["height"] == 912.0
    assert hl920["width"] == 418.0
    assert hl920["web_thickness"] == 19.3
    assert hl920["flange_thickness"] == 32.0
    assert hl920["cross_section_area"] == 43610.0
    assert hl920["weight_per_unit_length"] == 342.0
    assert hl920["category"] == "I_BEAM"


def test_parse_screwdb_file():
    """Verify parsing of authentic Tekla screwdb.lis database."""
    if not os.path.exists(SCREWDB_PATH):
        pytest.skip(f"screwdb.lis not found at {SCREWDB_PATH}")

    bolts = TeklaScrewLisReader.parse_screwdb_file(SCREWDB_PATH)
    assert len(bolts) >= 1680, f"Expected at least 1680 bolts in screwdb.lis, got {len(bolts)}"

    diameters = {b.diameter for b in bolts}
    assert 12.0 in diameters
    assert 16.0 in diameters
    assert 20.0 in diameters
    assert 24.0 in diameters
    assert 30.0 in diameters

    din_standards = {b.din_standard for b in bolts}
    assert "6914" in din_standards or "7990" in din_standards


def test_parse_std_gauges_file():
    """Verify parsing of authentic Tekla std_gauges.txt database."""
    if not os.path.exists(STD_GAUGES_PATH):
        pytest.skip(f"std_gauges.txt not found at {STD_GAUGES_PATH}")

    gauges = TeklaScrewLisReader.parse_std_gauges_file(STD_GAUGES_PATH)
    assert len(gauges) >= 10

    # 100mm leg
    g100 = gauges.get(100.0)
    assert g100 is not None
    assert g100.s1 == 55.0
    assert g100.b1 == 24.0

    # 50mm leg
    g50 = gauges.get(50.0)
    assert g50 is not None
    assert g50.s1 == 28.0


def test_hole_clearance_calculation():
    """Verify standard hole clearance per EN 1090-2 and AISC."""
    # d <= 12 -> +1mm
    assert TeklaScrewLisReader.calculate_hole_diameter(12.0) == 13.0
    assert TeklaScrewLisReader.calculate_hole_diameter(10.0) == 11.0

    # 14 <= d <= 24 -> +2mm
    assert TeklaScrewLisReader.calculate_hole_diameter(16.0) == 18.0
    assert TeklaScrewLisReader.calculate_hole_diameter(20.0) == 22.0
    assert TeklaScrewLisReader.calculate_hole_diameter(24.0) == 26.0

    # d >= 27 -> +3mm
    assert TeklaScrewLisReader.calculate_hole_diameter(27.0) == 30.0
    assert TeklaScrewLisReader.calculate_hole_diameter(30.0) == 33.0

    # Oversized tolerance
    assert TeklaScrewLisReader.calculate_hole_diameter(20.0, "OVERSIZED") == 24.0

    # Slotted tolerance
    hole_w, hole_l = TeklaScrewLisReader.calculate_slotted_hole_dimensions(20.0, slot_length_extra=8.0)
    assert hole_w == 22.0
    assert hole_l == 30.0


def test_tekla_catalog_manager_singleton():
    """Verify TeklaCatalogManager auto-loading and query APIs."""
    mgr = TeklaCatalogManager.instance()
    assert mgr is not None

    all_names = mgr.get_all_profile_names()
    assert len(all_names) > 0

    # Search functionality
    search_results = mgr.search_profiles("HL920")
    assert any("HL920*342" in p["profile_name"] for p in search_results)

    # Standard gauges lookup
    s1, s2, s3, b1, b2 = mgr.get_standard_gauge_for_leg(100.0)
    assert s1 == 55.0
    assert b1 == 24.0

    # Available bolt diameters
    dias = mgr.get_available_bolt_diameters()
    assert 20.0 in dias
    assert 24.0 in dias


def test_profile_catalog_integration():
    """Verify ProfileCatalog bridges seamlessly with TeklaCatalogManager."""
    catalog = ProfileCatalog()

    # Query Tekla profile HL920*342
    p = catalog.get_profile("HL920*342")
    assert p is not None
    assert isinstance(p, IBeamProfile)
    assert p.dimensions.d == 912.0
    assert p.dimensions.bf == 418.0
    assert p.dimensions.tf == 32.0
    assert p.dimensions.tw == 19.3
    assert p.dimensions.weight_per_meter == 342.0

    # Query Tekla hollow section KKR40*40*3
    p_kkr = catalog.get_profile("KKR40*40*3")
    if p_kkr:
        assert isinstance(p_kkr, HollowRectProfile)
        assert p_kkr.h == 40.0
        assert p_kkr.b == 40.0
        assert p_kkr.t == 3.0


def test_no_emojis_in_phase95_files():
    """Verify strict zero-emoji policy across all touched files."""
    files_to_check = [
        str(ws_path(r"OpenBIM/export/tekla_profile_lis_reader.py")),
        str(ws_path(r"OpenBIM/export/tekla_screw_lis_reader.py")),
        str(ws_path(r"OpenBIM/core/tekla_catalog_manager.py")),
        str(ws_path(r"OpenBIM/gui/dialogs/profile_picker.py")),
        __file__
    ]

    emoji_pattern = re.compile(
        r"[\U0001F600-\U0001F64F"  # emoticons
        r"\U0001F300-\U0001F5FF"  # symbols & pictographs
        r"\U0001F680-\U0001F6FF"  # transport & map
        r"\U0001F1E0-\U0001F1FF"  # flags (iOS)
        r"\U00002702-\U000027B0"
        r"\U000024C2-\U0001F251"
        r"]+",
        flags=re.UNICODE
    )

    for filepath in files_to_check:
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
                matches = emoji_pattern.findall(content)
                assert len(matches) == 0, f"Found emoji(s) {matches} in {filepath}"
