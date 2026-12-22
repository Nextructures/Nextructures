import pytest
from core.clash_detection import ClashDetector, AABB, ElementData, Point3D, ClashType

def test_aabb_intersection():
    b1 = AABB(0, 0, 0, 100, 100, 100)
    b2 = AABB(50, 50, 50, 150, 150, 150)
    b3 = AABB(200, 200, 200, 300, 300, 300)
    
    assert b1.intersects(b2) is True
    assert b1.intersects(b3) is False

def test_clash_detector():
    detector = ClashDetector()
    elem1 = ElementData(element_id=1, aabb=AABB(0, 0, 0, 100, 100, 100))
    elem2 = ElementData(element_id=2, aabb=AABB(50, 50, 50, 150, 150, 150))
    
    detector.add_element(elem1)
    detector.add_element(elem2)
    
    clashes = detector.run_detection()
    assert len(clashes) > 0
    assert clashes[0].clash_type in (ClashType.HARD, ClashType.SOFT, ClashType.DUPLICATE)
