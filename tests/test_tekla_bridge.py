import pytest
from bridge.json_schema import ModelExportData, StructuralObject, Point3D

def test_json_schema_deserialization():
    json_data = '''
    {
        "ConnectionStatus": "Connected",
        "StructuralObjects": [
            {
                "Id": 101,
                "Name": "BEAM",
                "Profile": "W12X26",
                "StartPoint": {"X": 0, "Y": 0, "Z": 0},
                "EndPoint": {"X": 6000, "Y": 0, "Z": 0}
            }
        ]
    }
    '''
    data = ModelExportData.from_json(json_data)
    assert data.ConnectionStatus == "Connected"
    assert len(data.StructuralObjects) == 1
    assert data.StructuralObjects[0].Profile == "W12X26"
    assert data.StructuralObjects[0].StartPoint.X == 0
