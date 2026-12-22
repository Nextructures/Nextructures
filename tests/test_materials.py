import pytest
from core.materials import MaterialCatalog

def test_steel_materials():
    cat = MaterialCatalog()
    mat = cat.get_material("A992")
    assert mat is not None
    assert mat.yield_strength == 345
    assert mat.density == 7850

def test_concrete_materials():
    cat = MaterialCatalog()
    mat = cat.get_material("C30/37")
    assert mat is not None
    assert mat.yield_strength == 30
    assert mat.density == 2400
