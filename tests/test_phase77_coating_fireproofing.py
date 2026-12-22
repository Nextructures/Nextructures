"""
test_phase77_coating_fireproofing.py

Comprehensive Test Suite for Phase 77:
- Surface Treatment Specification & Coating Engine (ISO 12944 / SSPC)
- Passive Fire Protection (PFP) Section Factor (Ap/V) & Thickness Calculations (UL 263 / BS 476 / EN 13381)
- 3D Fireproofing Envelope / Jacket Geometry, Connection Block-Outs & Weld Cutbacks
- Interactive Surface Treatment & Fireproofing Schedule Studio Dialog
- Strict Zero-Emoji Policy Verification
"""

import os
import tempfile
import pytest
from PySide6.QtWidgets import QApplication

from core.coating.coating_engine import (
    CorrosivityCategory, SurfacePrepGrade, SspcStandard, PfpType,
    ExposureType, PaintCoat, CoatingSystemSpec, SectionFactorCalculator,
    SectionFactorResult, PfpCalculationResult, CoatingCalculationResult, CoatingEngine
)
from core.coating.fireproofing_engine import (
    FireproofingJacketType, BlockoutInterval, FireproofingJacket,
    FireproofingScheduleManager
)
from gui.dialogs.coating_schedule_dialog import (
    CoatingScheduleDialog, PfpCrossSectionPreviewWidget
)


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


# -----------------------------------------------------------------------------
# TASK 1: Surface Treatment & Coating Engine Tests
# -----------------------------------------------------------------------------
def test_corrosivity_categories_and_surface_prep_mapping():
    assert CorrosivityCategory.C1 == "C1"
    assert CorrosivityCategory.C5 == "C5"
    assert CorrosivityCategory.CX == "CX"

    # Cross-standard mapping between ISO 8501-1 and SSPC
    assert CoatingEngine.get_sspc_equivalent(SurfacePrepGrade.SA_2_5) == SspcStandard.SP_10.value
    assert CoatingEngine.get_sspc_equivalent(SurfacePrepGrade.SA_3) == SspcStandard.SP_5.value
    assert CoatingEngine.get_sspc_equivalent(SurfacePrepGrade.SA_2) == SspcStandard.SP_6.value
    assert CoatingEngine.get_sspc_equivalent(SurfacePrepGrade.SA_1) == SspcStandard.SP_7.value


def test_paint_coat_coverage_and_liters_calculation():
    # 60 um DFT, 68% volume solids, 25% loss
    coat = PaintCoat(
        coat_type="PRIMER", product_name="Zinc Primer", generic_type="Zinc-Rich Epoxy",
        dft_um=60.0, volume_solids_pct=68.0, loss_factor_pct=25.0
    )
    # Theoretical coverage: (68 * 10) / 60 = 11.33 m2/L
    assert pytest.approx(coat.theoretical_coverage_m2_l, rel=1e-2) == 11.33
    # Practical coverage: 11.33 * 0.75 = 8.50 m2/L
    assert pytest.approx(coat.practical_coverage_m2_l, rel=1e-2) == 8.50

    # 100 m2 net area -> 100 / 8.50 ~ 11.8 Liters
    liters = coat.calculate_liters_required(100.0)
    assert pytest.approx(liters, rel=1e-2) == 11.8


def test_iso_12944_preset_systems_and_work_order():
    res = CoatingEngine.calculate_assembly_coating(
        assembly_mark="B101",
        gross_area_m2=50.0,
        faying_surface_deduction_m2=5.0,
        corrosivity=CorrosivityCategory.C4
    )
    assert res.assembly_mark == "B101"
    assert res.gross_area_m2 == 50.0
    assert res.faying_deduction_m2 == 5.0
    assert res.net_area_m2 == 45.0
    assert res.total_dft_um >= 250.0
    assert len(res.coat_details) == 3  # Primer, Intermediate, Topcoat
    assert res.total_paint_liters > 0.0
    assert "NEXTRUCTURES STEEL PROTECTIVE COATING WORK ORDER" in res.work_order_text
    assert "B101" in res.work_order_text


# -----------------------------------------------------------------------------
# TASK 2: Passive Fire Protection (PFP) Mechanics Tests
# -----------------------------------------------------------------------------
def test_section_factor_calculator_i_section_4_sided():
    # W14X90: depth=356mm, flange_width=370mm, flange_thk=18.0mm, web_thk=11.2mm
    res = SectionFactorCalculator.compute_i_section(
        depth_mm=356.0, flange_width_mm=370.0, flange_thk_mm=18.0, web_thk_mm=11.2,
        exposure=ExposureType.FOUR_SIDED
    )
    # Area ~ 2 * 0.370 * 0.018 + (0.356 - 0.036) * 0.0112 = 0.01332 + 0.003584 = 0.0169 m2
    assert res.area_m2 > 0.015
    # Perimeter 4-sided: 4*0.370 + 2*0.356 - 2*0.0112 = 1.48 + 0.712 - 0.0224 = 2.1696 m
    assert pytest.approx(res.perimeter_m, rel=1e-2) == 2.17
    # Section factor Ap/V ~ 2.17 / 0.0169 ~ 128 m^-1
    assert 110.0 <= res.section_factor_m_inv <= 150.0
    assert res.w_over_d_imperial > 0.0


def test_section_factor_calculator_i_section_3_sided():
    res_4 = SectionFactorCalculator.compute_i_section(356.0, 370.0, 18.0, 11.2, ExposureType.FOUR_SIDED)
    res_3 = SectionFactorCalculator.compute_i_section(356.0, 370.0, 18.0, 11.2, ExposureType.THREE_SIDED)

    # 3-sided exposure has smaller perimeter and therefore smaller Ap/V section factor
    assert res_3.perimeter_m < res_4.perimeter_m
    assert res_3.section_factor_m_inv < res_4.section_factor_m_inv


def test_section_factor_calculator_rhs_box_section():
    # RHS 200x200x12.7mm
    res = SectionFactorCalculator.compute_rhs_section(200.0, 200.0, 12.7, ExposureType.FOUR_SIDED)
    assert res.perimeter_m == 0.80  # 4 * 0.200
    assert res.section_factor_m_inv > 50.0


def test_pfp_intumescent_dft_and_rating_curve():
    # As fire rating increases (30 -> 60 -> 90 -> 120 min), required DFT must strictly increase
    pfp_30 = CoatingEngine.calculate_pfp(section_factor_m_inv=130.0, fire_rating_min=30, pfp_type=PfpType.INTUMESCENT_THIN_FILM)
    pfp_60 = CoatingEngine.calculate_pfp(section_factor_m_inv=130.0, fire_rating_min=60, pfp_type=PfpType.INTUMESCENT_THIN_FILM)
    pfp_90 = CoatingEngine.calculate_pfp(section_factor_m_inv=130.0, fire_rating_min=90, pfp_type=PfpType.INTUMESCENT_THIN_FILM)
    pfp_120 = CoatingEngine.calculate_pfp(section_factor_m_inv=130.0, fire_rating_min=120, pfp_type=PfpType.INTUMESCENT_THIN_FILM)

    assert pfp_30.required_dft_um < pfp_60.required_dft_um < pfp_90.required_dft_um < pfp_120.required_dft_um
    assert pfp_30.required_thickness_mm < pfp_60.required_thickness_mm < pfp_90.required_thickness_mm < pfp_120.required_thickness_mm


def test_pfp_temperature_factor():
    # Lower critical steel design temperature requires thicker fireproofing
    pfp_hot = CoatingEngine.calculate_pfp(section_factor_m_inv=130.0, fire_rating_min=60, critical_temp_c=620.0)
    pfp_cold = CoatingEngine.calculate_pfp(section_factor_m_inv=130.0, fire_rating_min=60, critical_temp_c=480.0)

    assert pfp_cold.required_dft_um > pfp_hot.required_dft_um


def test_pfp_cementitious_spray_and_dead_load():
    pfp = CoatingEngine.calculate_pfp(
        section_factor_m_inv=150.0,
        fire_rating_min=90,
        pfp_type=PfpType.CEMENTITIOUS_SPRAY,
        member_length_m=8.0,
        exposed_perimeter_m=2.0
    )
    assert pfp.pfp_type == PfpType.CEMENTITIOUS_SPRAY
    assert pfp.required_thickness_mm >= 15.0
    assert pfp.added_dead_load_kg_m > 0.0
    assert pfp.total_material_volume_m3 > 0.0


# -----------------------------------------------------------------------------
# TASK 3: Fireproofing 3D Jacket, Block-Outs & Schedules Tests
# -----------------------------------------------------------------------------
def test_fireproofing_jacket_contour_geometry():
    jacket = FireproofingJacket(
        element_id=1, mark="C101", profile="W14X90", member_type="COLUMN",
        length_mm=4000.0, depth_mm=356.0, flange_width_mm=370.0,
        flange_thk_mm=18.0, web_thk_mm=11.2, jacket_type=FireproofingJacketType.CONTOUR,
        thickness_mm=20.0, fire_rating_min=60
    )
    assert jacket.exposed_perimeter_m > 2.0
    assert jacket.cross_section_pfp_area_m2 > 0.0
    assert jacket.net_jacket_volume_m3 > 0.0
    assert jacket.added_dead_weight_kg > 0.0

    # Test 2D polygon generation
    steel_poly, pfp_poly = jacket.get_contour_2d_points()
    assert len(steel_poly) == 12  # I-section polygon points
    assert len(pfp_poly) == 12    # Contour offset polygon points


def test_fireproofing_jacket_boxed_geometry():
    jacket = FireproofingJacket(
        element_id=2, mark="B501", profile="W24X68", member_type="BEAM",
        length_mm=9000.0, depth_mm=603.0, flange_width_mm=227.0,
        flange_thk_mm=14.9, web_thk_mm=10.5, jacket_type=FireproofingJacketType.BOXED_SOLID,
        thickness_mm=25.0
    )
    steel_poly, outer_poly = jacket.get_contour_2d_points()
    assert len(steel_poly) == 12
    assert len(outer_poly) == 4   # Rectangular box polygon points


def test_connection_blockout_bolted_splice_clearance():
    jacket = FireproofingJacket(
        element_id=3, mark="C102", profile="W14X132", member_type="COLUMN",
        length_mm=6000.0, depth_mm=371.0, flange_width_mm=373.0,
        flange_thk_mm=26.2, web_thk_mm=16.4
    )
    assert jacket.net_fireproofed_length_mm == 6000.0

    # Add bolted splice blockout centered at 3000mm (splice length 300mm + 100mm clearance each side = 500mm blockout)
    jacket.add_bolted_splice_blockout(center_x_mm=3000.0, splice_length_mm=300.0, clearance_mm=100.0)
    assert len(jacket.blockouts) == 1
    assert jacket.blockouts[0].length_mm == 500.0
    assert jacket.net_fireproofed_length_mm == 5500.0


def test_field_weld_cutback_clear_zone():
    jacket = FireproofingJacket(
        element_id=4, mark="B502", profile="W16X31", member_type="BEAM",
        length_mm=6000.0, depth_mm=403.0, flange_width_mm=140.0,
        flange_thk_mm=11.2, web_thk_mm=7.0
    )
    # Add field weld cutback at 6000mm (50mm bare steel cutback)
    jacket.add_field_weld_cutback(weld_x_mm=6000.0, cutback_mm=50.0)
    assert len(jacket.blockouts) == 1
    assert jacket.blockouts[0].reason == "FIELD_WELD"
    assert jacket.net_fireproofed_length_mm == 5950.0


def test_fireproofing_schedule_manager_exports():
    mgr = FireproofingScheduleManager()
    j1 = FireproofingJacket(1, "C101", "W14X90", "COLUMN", 4000.0, 356.0, 370.0, 18.0, 11.2, thickness_mm=20.0, fire_rating_min=90)
    j2 = FireproofingJacket(2, "B501", "W24X68", "BEAM", 9000.0, 603.0, 227.0, 14.9, 10.5, thickness_mm=15.0, fire_rating_min=60)
    mgr.add_jacket(j1)
    mgr.add_jacket(j2)

    assert mgr.get_total_pfp_volume_m3() > 0.0
    assert mgr.get_total_dead_weight_tonnes() > 0.0
    summary = mgr.get_summary()
    assert summary["total_fireproofed_members"] == 2

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "pfp_schedule.csv")
        json_path = os.path.join(tmpdir, "pfp_schedule.json")

        mgr.export_schedule_csv(csv_path)
        assert os.path.exists(csv_path)
        with open(csv_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "Element_ID,Mark,Profile" in content
            assert "C101" in content

        mgr.export_schedule_json(json_path)
        assert os.path.exists(json_path)
        with open(json_path, "r", encoding="utf-8") as f:
            j_content = f.read()
            assert "summary" in j_content
            assert "C101" in j_content


# -----------------------------------------------------------------------------
# TASK 4: Studio Dialog UI & Zero-Emoji Policy Tests
# -----------------------------------------------------------------------------
def test_coating_schedule_dialog_instantiation_and_zero_emojis(qapp):
    mock_scene = [
        {"id": 1, "name": "COL 1", "type": "COLUMN", "profile": "W14X90", "dx": 370, "dy": 356, "dz": 4000},
        {"id": 2, "name": "BEAM 1", "type": "BEAM", "profile": "W24X68", "dx": 9000, "dy": 227, "dz": 603}
    ]
    dlg = CoatingScheduleDialog(scene_objects=mock_scene)
    assert dlg.tabs.count() == 3
    assert dlg.tabs.tabText(0) == "Protective Coatings and Surface Preparation"
    assert dlg.tabs.tabText(1) == "Passive Fire Protection (PFP)"
    assert dlg.tabs.tabText(2) == "Jacket Geometry and Block-Outs"

    # Tab 1: Coats table
    assert dlg.table_coats.columnCount() == 8
    assert dlg.table_coats.rowCount() >= 2

    # Tab 2: PFP widgets
    assert dlg.cmb_pfp_type.count() == 3
    assert dlg.cmb_fire_rating.count() == 5

    # Tab 3: Canvas and Schedule table
    assert isinstance(dlg.preview_canvas, PfpCrossSectionPreviewWidget)
    assert dlg.table_schedule.columnCount() == 8
    assert dlg.table_schedule.rowCount() >= 2

    # Zero-Emoji policy verification across dialog texts
    all_texts = [
        dlg.windowTitle(),
        dlg.tabs.tabText(0),
        dlg.tabs.tabText(1),
        dlg.tabs.tabText(2),
        dlg.status_lbl.text(),
        dlg.lbl_sspc.text(),
        dlg.btn_export_csv.text(),
        dlg.btn_export_json.text()
    ]
    for text in all_texts:
        for ch in text:
            assert ord(ch) < 0x1F300 or ord(ch) > 0x1FAFF, f"Emoji detected in UI string: {text}"

    dlg.close()
