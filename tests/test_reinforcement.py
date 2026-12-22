import pytest
from core.reinforcement import SingleRebar, RebarGroup, Stirrup, HookType, Point3D, BendingSchedule

def test_single_rebar():
    bar = SingleRebar(bar_size="16M", start_hook=HookType.HOOK_90, end_hook=HookType.HOOK_90)
    bar.add_point(Point3D(0, 0, 0))
    bar.add_point(Point3D(0, 0, 3000))
    assert bar.total_length > 3000.0
    assert bar.total_weight > 0.0

def test_rebar_group():
    group = RebarGroup(bar_size="20M", count=4, spacing=150.0)
    group.generate_parallel_group(Point3D(0,0,0), Point3D(5000,0,0), (0, 1, 0))
    assert len(group.rebars) == 4
    assert group.total_weight > 0

def test_stirrup():
    stirrup = Stirrup(width=250.0, height=400.0, bar_size="10M")
    assert len(stirrup.points) == 5
    assert stirrup.total_length > 1300.0

def test_bending_schedule():
    bbs = BendingSchedule()
    group = RebarGroup(bar_size="16M", count=2)
    group.generate_parallel_group(Point3D(0,0,0), Point3D(4000,0,0), (0,1,0))
    bbs.add_group(group)
    report = bbs.generate_bbs_report()
    assert len(report) == 2
    assert report[0]['bar_mark'] == 'R1-1'
