"""
test_sprint4_fea_analysis.py

Unit tests for 3D FEA Frame Solver, Load Combinations, and AISC 360 Member Design Checker.
"""

import pytest
from core.fea_solver import FEASolver3D, Node3D, MemberFEA, Load3D
from core.load_cases import LoadCombinationManager, LoadCaseType
from core.member_design import AISC360DesignChecker

def test_load_combination_manager():
    mgr = LoadCombinationManager()
    combos = mgr.get_combinations()
    assert len(combos) >= 4
    
    # Check LRFD Combo 2 (1.2D + 1.6L)
    combo2 = combos[1]
    assert combo2.factors[LoadCaseType.DEAD] == 1.2
    assert combo2.factors[LoadCaseType.LIVE] == 1.6

def test_fea_solver():
    solver = FEASolver3D()
    scene = [
        {"id": 1, "name": "Column C1", "type": "COLUMN", "profile": "W14X82", "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000},
        {"id": 2, "name": "Beam B1", "type": "BEAM", "profile": "HEA300", "cx": 1500, "cy": 0, "cz": 4000, "dx": 3000, "dy": 290, "dz": 300}
    ]
    results = solver.solve_from_scene_objects(scene)
    assert len(results) >= 2
    assert 1 in results
    assert 2 in results
    assert "axial_kN" in results[1]
    assert "moment_kNm" in results[1]

def test_aisc360_design_checker():
    checker = AISC360DesignChecker()
    results = checker.check_member(
        member_id=1,
        profile_string="W14X82",
        pu_kN=450.0,
        mu_kNm=180.0,
        vu_kN=75.0,
        length_mm=4000.0
    )
    
    assert results["member_id"] == 1
    assert "unity_ratio" in results
    assert results["status"] in ("PASS", "FAIL")
    assert results["unity_ratio"] > 0.0
