import pytest
from core.numbering import NumberingEngine, PartGeometrySignature, PartType

def test_numbering_identical_parts():
    engine = NumberingEngine()
    sig1 = PartGeometrySignature(profile_string="W12X26", material_grade="A992", length=6000.0)
    sig2 = PartGeometrySignature(profile_string="W12X26", material_grade="A992", length=6000.0)
    
    mark1 = engine.register_part(1, PartType.BEAM, sig1)
    mark2 = engine.register_part(2, PartType.BEAM, sig2)
    
    assert mark1.mark == mark2.mark
    assert mark1.quantity == 2

def test_numbering_different_parts():
    engine = NumberingEngine()
    sig1 = PartGeometrySignature(profile_string="W12X26", material_grade="A992", length=6000.0)
    sig2 = PartGeometrySignature(profile_string="W14X30", material_grade="A992", length=6000.0)
    
    mark1 = engine.register_part(1, PartType.BEAM, sig1)
    mark2 = engine.register_part(2, PartType.BEAM, sig2)
    
    assert mark1.mark != mark2.mark
