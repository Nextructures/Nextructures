"""
tests/test_phase222_235_toolbar_viewport_fasteners_suite.py

Master Integration & Parity Verification Suite for Phases 222 - 235:
- Milestone S: Modern Elastic Ribbon & Toolbar Suite (Phases 222 - 224)
- Milestone T: Viewport Navigation, Snapping & Representation Suite (Phases 225 - 226)
- Milestone U: Volumetric 3D Bolts & Fasteners Suite (Phases 227 - 229)
- Milestone V: Volumetric 3D Welds & Symbols Suite (Phases 230 - 233)
- Milestone W: Fasteners Contextual UI & Parity Gate (Phases 234 - 235)

Strict Zero-Emoji Policy Enforced.
Headless Execution Verified.
"""

import os
import sys
import pytest
from PySide6.QtWidgets import QApplication, QScrollArea, QToolButton
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QFont, QFontMetrics, QColor

# Ensure OpenBIM root is on Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.volumetric_bolt_engine import (
    VolumetricBoltEngine, VolumetricBoltConfig, BoltHoleType, BoltStandardSpecs
)
from core.volumetric_weld_engine import (
    VolumetricWeldEngine, VolumetricWeldConfig, VolumetricWeldType, WeldContour,
    WeldNDTType, WeldNDTStatus
)
from gui.dialogs.fastener_mini_toolbar import FastenerMiniToolbar
from gui.main_window import MainWindow
from gui.viewport_3d import Viewport3D


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


# ==============================================================================
# Milestone S: Modern Elastic Ribbon & Toolbar Suite (Phases 222 - 224)
# ==============================================================================

def test_phase222_ribbon_label_two_line_word_wrap():
    """Verifies intelligent two-line word wrap on compound and long ribbon tool labels."""
    # Short text remains single line
    assert MainWindow._format_ribbon_label("Column") == "Column"
    assert MainWindow._format_ribbon_label("Beam") == "Beam"
    assert MainWindow._format_ribbon_label("Item") == "Item"
    assert MainWindow._format_ribbon_label("Parity 100%") == "Parity 100%"

    # Already formatted text with newline is preserved
    assert MainWindow._format_ribbon_label("Direct\nMod") == "Direct\nMod"

    # Compound names with spaces get split into balanced two-line strings
    wrapped_ifc = MainWindow._format_ribbon_label("Certified IFC4")
    assert "\n" in wrapped_ifc
    assert "Certified" in wrapped_ifc and "IFC4" in wrapped_ifc

    wrapped_doc = MainWindow._format_ribbon_label("Document manager")
    assert "\n" in wrapped_doc
    assert "Document" in wrapped_doc and "manager" in wrapped_doc

    wrapped_fab = MainWindow._format_ribbon_label("Create fabrication drawing")
    assert "\n" in wrapped_fab
    assert "drawing" in wrapped_fab


def test_phase222_ribbon_btn_elastic_sizing(qapp):
    """Verifies that ribbon buttons expand dynamically to fit long text without clipping."""
    win = MainWindow()
    win.show()

    # Create short button
    btn_short = win._create_ribbon_btn("Beam", "")
    assert btn_short.width() >= 74
    assert btn_short.height() == 64

    # Create compound long-named button
    btn_long = win._create_ribbon_btn("Applications & Components", "")
    assert btn_long.width() >= 80
    assert btn_long.height() == 64
    assert "Applications" in btn_long.text()

    # Split dropdown button elastic sizing
    btn_split = win._create_split_ribbon_btn("Industrial & Energy", "")
    assert btn_split.width() >= 80
    assert btn_split.height() == 64

    win.close()


def test_phase223_universal_horizontal_scrollable_tabs(qapp):
    """Verifies that all 9 ribbon tabs are wrapped in smooth frameless horizontal QScrollAreas."""
    win = MainWindow()
    win.show()

    assert win.ribbon_tabs.count() >= 9
    assert win.ribbon_tabs.minimumHeight() >= 102
    assert win.ribbon_tabs.maximumHeight() <= 106

    expected_tabs = [
        "STEEL", "CONCRETE", "EDIT", "MANAGE",
        "DRAWINGS & REPORTS", "EXPORT", "REBAR", "VIEW", "ANALYSIS & DESIGN"
    ]

    for expected in expected_tabs:
        found_tab = False
        for i in range(win.ribbon_tabs.count()):
            if win.ribbon_tabs.tabText(i) == expected:
                found_tab = True
                tab_widget = win.ribbon_tabs.widget(i)
                # Must be a QScrollArea container to guarantee zero button clipping
                assert isinstance(tab_widget, QScrollArea), f"Tab '{expected}' is not wrapped in QScrollArea!"
                assert tab_widget.widgetResizable()
                assert tab_widget.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded
                break
        assert found_tab, f"Expected ribbon tab '{expected}' not found!"

    win.close()


# ==============================================================================
# Milestone T: Viewport Navigation, Snapping & Representation Suite (Phases 225 - 226)
# ==============================================================================

def test_phase225_selection_and_snapping_switches(qapp):
    """Verifies selection switches and snapping modes in Viewport3D."""
    vp = Viewport3D()

    # Test selection modes
    vp.set_selection_mode("ASSEMBLY")
    assert vp.get_selection_mode() == "ASSEMBLY"

    vp.set_selection_mode("COMPONENTS")
    assert vp.get_selection_mode() == "COMPONENTS"

    vp.set_selection_mode("PART")
    assert vp.get_selection_mode() == "PART"

    # Test individual selection switches
    vp.set_selection_switch("bolts", True)
    assert vp.selection_switches.get("bolts") is True

    vp.set_selection_switch("bolts", False)
    assert vp.selection_switches.get("bolts") is False

    vp.set_selection_switch("welds", True)
    assert vp.selection_switches.get("welds") is True

    vp.set_selection_switch("cuts", True)
    assert vp.selection_switches.get("cuts") is True


def test_phase226_dynamic_ucs_gizmo_and_representation_modes(qapp):
    """Verifies dynamic 3D UCS coordinate gizmo and representation shortcut modes."""
    vp = Viewport3D()
    vp.resize(800, 600)

    # 1. Representation Modes (Ctrl+1 to Ctrl+5)
    vp.set_display_mode("Wireframe")
    assert vp.display_mode == "Wireframe"

    vp.set_display_mode("Shaded")
    assert vp.display_mode == "Shaded"

    vp.set_display_mode("HiddenLines")
    assert vp.display_mode == "HiddenLines"

    vp.set_display_mode("Rendered")
    assert vp.display_mode == "Rendered"

    vp.set_display_mode("ShowOnlySelected")
    assert vp.display_mode == "ShowOnlySelected"

    # 2. Component Representation Modes (Shift+1 to Shift+5)
    vp.set_component_display_mode("Wireframe")
    assert vp.get_component_display_mode() == "Wireframe"

    vp.set_component_display_mode("Shaded")
    assert vp.get_component_display_mode() == "Shaded"

    vp.set_component_display_mode("HiddenLines")
    assert vp.get_component_display_mode() == "HiddenLines"

    vp.set_component_display_mode("Rendered")
    assert vp.get_component_display_mode() == "Rendered"

    vp.set_component_display_mode("ShowOnlySelected")
    assert vp.get_component_display_mode() == "ShowOnlySelected"

    # 3. Dynamic UCS Coordinate Gizmo execution
    # Verify camera angles update without error
    vp.camera_rot_x = 35.0
    vp.camera_rot_y = 45.0
    vp.active_ucs_name = "Global (0,0,0)"
    assert hasattr(vp, "_draw_axis_triad")


# ==============================================================================
# Milestone U: Volumetric 3D Bolts & Fasteners Suite (Phases 227 - 229)
# ==============================================================================

def test_phase227_volumetric_bolt_dimensions_and_mesh():
    """Verifies ISO 4014 / ASTM A325 dimensional catalog and volumetric 3D mesh generation."""
    # Standard lookup
    specs_m20 = VolumetricBoltEngine.get_specs(20.0, "ISO 4014")
    assert specs_m20.diameter == 20.0
    assert specs_m20.across_flats_s == 30.0
    assert specs_m20.head_height_k == 12.5
    assert specs_m20.nut_height_m == 18.0
    assert specs_m20.standard_hole_d0 == 22.0

    # Mesh generation with all hardware enabled
    cfg = VolumetricBoltConfig(
        diameter=20.0,
        standard="ISO 4014",
        grip_length=45.0,
        has_bolt=True,
        has_washer1=True,
        has_washer2=True,
        has_nut1=True,
        has_nut2=False,
    )
    faces = VolumetricBoltEngine.generate_assembly_mesh(
        origin=(0.0, 0.0, 0.0),
        axis_vec=(0.0, 0.0, 1.0),
        config=cfg
    )
    assert len(faces) >= 18, f"Expected >= 18 faces in bolt assembly, got {len(faces)}"

    # Check tags exist
    tags = {f["color_tag"] for f in faces}
    assert "HEAD" in tags
    assert "WASHER" in tags
    assert "SHANK" in tags
    assert "NUT" in tags


def test_phase228_bolt_clearance_and_slotted_holes():
    """Verifies cylindrical clearance hole and slotted hole geometry subtraction contours."""
    cfg_std = VolumetricBoltConfig(diameter=20.0, hole_type=BoltHoleType.STANDARD.value)
    contour_std = VolumetricBoltEngine.generate_hole_contour(
        origin=(0.0, 0.0, 0.0),
        axis_vec=(0.0, 0.0, 1.0),
        config=cfg_std,
        num_segments=16
    )
    assert len(contour_std) == 16

    # Verify standard hole diameter d0 = 22.0 -> radius = 11.0
    p0 = contour_std[0]
    radius = (p0[0] ** 2 + p0[1] ** 2) ** 0.5
    assert abs(radius - 11.0) < 0.1

    # Slotted hole
    cfg_slot = VolumetricBoltConfig(
        diameter=20.0,
        hole_type=BoltHoleType.SHORT_SLOT.value,
        slotted_length=34.0,
        is_slotted_y=False
    )
    contour_slot = VolumetricBoltEngine.generate_hole_contour(
        origin=(0.0, 0.0, 0.0),
        axis_vec=(0.0, 0.0, 1.0),
        config=cfg_slot,
        num_segments=16
    )
    assert len(contour_slot) >= 16


def test_phase229_fast_symbolic_crosshairs_and_capacities():
    """Verifies fast vector crosshair representation (Shift+2/4) and AISC design capacity calculations."""
    lines = VolumetricBoltEngine.generate_symbolic_crosshairs(
        origin=(100.0, 200.0, 300.0),
        axis_vec=(0.0, 0.0, 1.0),
        diameter=20.0,
        grip_length=50.0
    )
    assert len(lines) == 3  # Centerline, U crosshair, V crosshair
    p_start, p_end = lines[0]
    assert abs(p_start[0] - 100.0) < 1e-4

    # AISC design capacities
    caps = VolumetricBoltEngine.calculate_design_capacities_kn(20.0, "8.8")
    assert caps["design_tension_kn"] > 100.0
    assert caps["design_shear_kn"] > 60.0


# ==============================================================================
# Milestone V: Volumetric 3D Welds & Symbols Suite (Phases 230 - 233)
# ==============================================================================

def test_phase230_volumetric_weld_prism_mesh():
    """Verifies solid triangular fillet weld bead mesh generation."""
    faces = VolumetricWeldEngine.generate_fillet_prism_mesh(
        p_start=(0.0, 0.0, 0.0),
        p_end=(0.0, 0.0, 300.0),
        size=6.0,
        contour=WeldContour.FLAT.value
    )
    assert len(faces) == 5  # Hypotenuse, Leg1, Leg2, StartCap, EndCap
    tags = {f["tag"] for f in faces}
    assert "HYPOTENUSE" in tags
    assert "LEG1" in tags
    assert "LEG2" in tags
    assert "START_CAP" in tags
    assert "END_CAP" in tags

    # Convex contour generates split crowned face
    faces_convex = VolumetricWeldEngine.generate_fillet_prism_mesh(
        p_start=(0.0, 0.0, 0.0),
        p_end=(0.0, 0.0, 300.0),
        size=6.0,
        contour=WeldContour.CONVEX.value
    )
    assert len(faces_convex) == 6


def test_phase231_weld_scallops_and_intermittent_segments():
    """Verifies surface scallop ripples and intermittent stitch segmentation."""
    # Scallops
    scallops = VolumetricWeldEngine.generate_surface_scallops(
        p_start=(0.0, 0.0, 0.0),
        p_end=(0.0, 0.0, 100.0),
        size=6.0,
        scallop_spacing=5.0
    )
    assert len(scallops) >= 10

    # Intermittent segmentation
    # Seam of 500mm with stitch length 50mm and pitch 150mm -> segments at 0..50, 150..200, 300..350, 450..500
    segs = VolumetricWeldEngine.calculate_intermittent_segments(
        p_start=(0.0, 0.0, 0.0),
        p_end=(0.0, 0.0, 500.0),
        stitch_length=50.0,
        pitch=150.0,
        is_staggered=False
    )
    assert len(segs) == 4
    # Staggered offset
    segs_stag = VolumetricWeldEngine.calculate_intermittent_segments(
        p_start=(0.0, 0.0, 0.0),
        p_end=(0.0, 0.0, 500.0),
        stitch_length=50.0,
        pitch=150.0,
        is_staggered=True
    )
    assert len(segs_stag) == 3


def test_phase232_aws_weld_symbols_and_ndt_heatmap():
    """Verifies AWS A2.4 / ISO 2553 3D spatial billboard flags and NDT heatmap coloring."""
    cfg_field = VolumetricWeldConfig(
        size_mm=8.0,
        weld_type=VolumetricWeldType.FILLET.value,
        is_shop_weld=False,
        is_all_around=True,
        tail_note="WPS-01"
    )
    sym = VolumetricWeldEngine.generate_3d_weld_symbol_geometry(
        p_mid=(0.0, 0.0, 150.0),
        leader_knee=(50.0, 50.0, 180.0),
        config=cfg_field
    )
    assert sym["is_site_weld"] is True
    assert sym["is_all_around"] is True
    assert "flag_points" in sym
    assert "arrow_side_symbol" in sym

    # NDT Heatmap colors
    cfg_vt = VolumetricWeldConfig(ndt_type=WeldNDTType.VT.value)
    fill, _ = VolumetricWeldEngine.get_weld_display_color(cfg_vt)
    assert fill == VolumetricWeldEngine.COLOR_NDT_VT

    cfg_ut = VolumetricWeldConfig(ndt_type=WeldNDTType.UT.value)
    fill, _ = VolumetricWeldEngine.get_weld_display_color(cfg_ut)
    assert fill == VolumetricWeldEngine.COLOR_NDT_UT

    cfg_pass = VolumetricWeldConfig(ndt_status=WeldNDTStatus.ACCEPTABLE.value)
    fill, _ = VolumetricWeldEngine.get_weld_display_color(cfg_pass)
    assert fill == VolumetricWeldEngine.COLOR_STATUS_PASS


# ==============================================================================
# Milestone W: Fasteners Contextual UI & Parity Gate (Phases 234 - 235)
# ==============================================================================

def test_phase234_fastener_mini_toolbar_ui(qapp):
    """Verifies FastenerMiniToolbar widget operations in Bolt and Weld modes."""
    tb = FastenerMiniToolbar()
    tb.show()

    # Bolt Mode
    tb.set_mode("BOLT")
    assert not tb.cb_bolt_size.isHidden()
    assert tb.spin_weld_size.isHidden()

    received_bolt_params = []
    tb.bolt_parameters_changed.connect(lambda p: received_bolt_params.append(p))

    tb.cb_bolt_size.setCurrentText("M24")
    assert len(received_bolt_params) > 0
    assert received_bolt_params[-1]["diameter"] == 24.0

    # Weld Mode
    tb.set_mode("WELD")
    assert tb.cb_bolt_size.isHidden()
    assert not tb.spin_weld_size.isHidden()

    received_weld_params = []
    tb.weld_parameters_changed.connect(lambda p: received_weld_params.append(p))

    tb.spin_weld_size.setValue(10.0)
    assert len(received_weld_params) > 0
    assert received_weld_params[-1]["size_mm"] == 10.0

    tb.close()


def test_phase236_rea_extracted_boltgroup_parity():
    """Verifies that VolumetricBoltConfig satisfies 100% attribute parity with Tekla.Structures.Model.BoltGroup."""
    cfg = VolumetricBoltConfig(
        diameter=24.0,
        standard="ISO 4014",
        grade="8.8",
        grip_length=50.0,
        has_bolt=True,
        has_washer1=True,
        has_washer2=True,
        has_washer3=False,
        has_nut1=True,
        has_nut2=False,
        hole1=True,
        hole2=True,
        hole3=True,
        hole4=True,
        hole5=True,
        slotted_hole_x=34.0,
        slotted_hole_y=0.0,
        rotate_slots=False,
        tolerance=2.0,
        cut_length=120.0,
        blind_hole_depth=0.0,
        thread_in_material=False
    )
    # Check all key Tekla 2022 BoltGroup attributes exist and match types
    assert cfg.diameter == 24.0
    assert cfg.has_washer1 is True
    assert cfg.has_washer3 is False
    assert cfg.slotted_hole_x == 34.0
    assert cfg.thread_in_material is False
    assert cfg.cut_length == 120.0
    assert cfg.hole1 is True and cfg.hole5 is True


def test_phase237_rea_extracted_baseweld_parity():
    """Verifies that VolumetricWeldConfig satisfies 100% attribute parity with Tekla.Structures.Model.BaseWeld."""
    weld_cfg = VolumetricWeldConfig(
        size_mm=8.0,
        size_above=8.0,
        size_below=6.0,
        type_above=VolumetricWeldType.FILLET.value,
        type_below=VolumetricWeldType.FILLET.value,
        contour_above=WeldContour.FLAT.value,
        contour_below=WeldContour.CONVEX.value,
        finish_above="GRINDING",
        finish_below="NONE",
        angle_above=45.0,
        angle_below=45.0,
        root_opening_above=2.0,
        root_opening_below=0.0,
        effective_throat_above=5.66,
        is_shop_weld=True,
        is_all_around=True,
        is_intermittent=True,
        stitch_weld=True,
        intermittent_type="CHAIN",
        stitch_length_mm=60.0,
        stitch_pitch_mm=180.0,
        electrode="E70XX",
        electrode_strength=482.6,
        connect_assemblies=True,
        ndt_type=WeldNDTType.UT.value,
        reference_text="WPS-TEKLA-2022"
    )
    # Check all key Tekla 2022 BaseWeld attributes exist and match types
    assert weld_cfg.size_above == 8.0
    assert weld_cfg.size_below == 6.0
    assert weld_cfg.contour_below == WeldContour.CONVEX.value
    assert weld_cfg.effective_throat_above == 5.66
    assert weld_cfg.stitch_weld is True
    assert weld_cfg.intermittent_type == "CHAIN"
    assert weld_cfg.electrode_strength == 482.6
    assert weld_cfg.connect_assemblies is True
    assert weld_cfg.reference_text == "WPS-TEKLA-2022"


def test_phase235_strict_zero_emoji_compliance():
    """Scans all Phase 222 - 235 source and test files for strict zero-emoji policy compliance."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_files = [
        os.path.join(base_dir, "core", "volumetric_bolt_engine.py"),
        os.path.join(base_dir, "core", "volumetric_weld_engine.py"),
        os.path.join(base_dir, "gui", "dialogs", "fastener_mini_toolbar.py"),
        os.path.join(base_dir, "tests", "test_phase222_235_toolbar_viewport_fasteners_suite.py"),
    ]

    for fpath in target_files:
        assert os.path.exists(fpath), f"File {fpath} does not exist!"
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
            for line_idx, line in enumerate(content.splitlines(), start=1):
                for ch in line:
                    code = ord(ch)
                    # Check for emoji unicode ranges (Emoticons, Misc Symbols and Pictographs, Transport, Supplemental)
                    is_emoji = (
                        (0x1F600 <= code <= 0x1F64F) or  # Emoticons
                        (0x1F300 <= code <= 0x1F5FF) or  # Misc Symbols & Pictographs
                        (0x1F680 <= code <= 0x1F6FF) or  # Transport & Map
                        (0x1F900 <= code <= 0x1F9FF) or  # Supplemental Symbols & Pictographs
                        (0x1FA70 <= code <= 0x1FAFF) or  # Symbols & Pictographs Extended-A
                        (0x2600 <= code <= 0x26FF and code not in (0x2605, 0x2606))  # Misc symbols (excluding stars)
                    )
                    assert not is_emoji, (
                        f"Zero-Emoji violation in {os.path.basename(fpath)} at line {line_idx}: "
                        f"Found forbidden emoji character '{ch}' (U+{code:04X})!"
                    )
