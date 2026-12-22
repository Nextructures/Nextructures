import pytest
from core.components import CustomComponent, ApexHaunchConnection, COMPONENT_REGISTRY

def test_component_registry():
    assert "Apex Haunch Connection" in COMPONENT_REGISTRY
    cls = COMPONENT_REGISTRY["Apex Haunch Connection"]
    instance = cls()
    res = instance.evaluate()
    assert "parts" in res
    assert len(res["parts"]) == 1
    assert res["parts"][0]["name"] == "HAUNCH_PLATE"

def test_component_attributes():
    attrs = ApexHaunchConnection.get_attributes()
    attr_names = [a.name for a in attrs]
    assert "haunch_length" in attr_names
    assert "bolt_diameter" in attr_names
