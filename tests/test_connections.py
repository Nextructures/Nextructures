import pytest
from core.connections import Baseplate, Endplate, ShearTab, GussetPlate

def test_baseplate_capacity():
    bp = Baseplate(column_depth=310.0, column_bf=165.0, plate_length=450.0, plate_width=450.0, plate_thickness=25.0)
    assert bp.validate() is True
    bearing = bp.calculate_bearing_pressure(500.0) # 500 kN
    assert bearing > 0

def test_endplate_connection():
    ep = Endplate(beam_depth=310.0, beam_bf=165.0, plate_width=200.0, plate_thickness=20.0)
    res = ep.generate()
    assert 'plates' in res
    assert len(res['plates']) > 0

def test_sheartab_connection():
    st = ShearTab(beam_depth=310.0, plate_depth=230.0, plate_thickness=10.0)
    cap = st.shear_capacity()
    assert cap > 0
