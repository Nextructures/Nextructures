import pytest
from core.profiles import ProfileCatalog

def test_profile_catalog():
    catalog = ProfileCatalog()
    profile = catalog.get_profile("W12X26")
    assert profile is not None
    assert profile.dimensions.d == 310.0
    assert profile.dimensions.bf == 165.0

def test_eurocode_profile():
    catalog = ProfileCatalog()
    hea = catalog.get_profile("HEA300")
    assert hea is not None
    assert hea.dimensions.d == 290
    assert hea.dimensions.bf == 300

def test_search_profiles():
    catalog = ProfileCatalog()
    results = catalog.search_profiles("W14")
    assert len(results) > 0
