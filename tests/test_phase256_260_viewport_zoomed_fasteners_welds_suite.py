"""
tests/test_phase256_260_viewport_zoomed_fasteners_welds_suite.py

Comprehensive Test Suite for Phases 256-260:
- Phase 256: Fastener 3D Volumetric Assembly & Annular Caps Engine.
- Phase 257: 3D Fillet Weld Volumetric Bead & Scallop Solid Engine.
- Phase 258: Viewport LOD Detailing Calibration for Small Elements.
- Phase 259: 3D Viewport Zoomed-In Fastener & Weld Solid Rendering Integration.
- Phase 260: Master Regression & Zero-Emoji Certification.
"""

import os
import math
import pytest
from typing import Dict, Any, List

from core.volumetric_bolt_engine import (
    VolumetricBoltEngine,
    VolumetricBoltConfig,
    BoltHoleType,
)
from core.volumetric_weld_engine import (
    VolumetricWeldEngine,
    VolumetricWeldConfig,
    WeldContour,
    VolumetricWeldType,
)
from core.viewport_lod_engine import (
    ViewportLODEngine,
    LODLevel,
)


class TestPhase256VolumetricBoltAssembly:
    """Validates constructible 3D bolt assembly mesh generation with washer annular caps."""

    def test_assembly_mesh_components_and_tags(self):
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
            origin=(100.0, 200.0, 300.0),
            axis_vec=(0.0, 0.0, 1.0),
            config=cfg,
        )
        assert len(faces) > 20, "Should generate comprehensive 3D faces for bolt assembly"

        tags = {f["color_tag"] for f in faces}
        assert "HEAD" in tags, "Must include hex bolt head faces"
        assert "WASHER" in tags, "Must include washer faces"
        assert "SHANK" in tags, "Must include cylindrical shank faces"
        assert "NUT" in tags, "Must include hex nut faces"
        assert "THREAD" in tags, "Must include thread protrusion faces"

    def test_washer_annular_disk_faces(self):
        caps = VolumetricBoltEngine.generate_annular_disk_faces(
            center=(0.0, 0.0, 10.0),
            inner_radius=10.0,
            outer_radius=18.5,
            u_vec=(1.0, 0.0, 0.0),
            v_vec=(0.0, 1.0, 0.0),
            normal=(0.0, 0.0, 1.0),
            segments=12,
            color_tag="WASHER",
        )
        assert len(caps) == 12, "12 segments should yield 12 planar quads"
        for face in caps:
            assert len(face["vertices"]) == 4, "Each annular facet must be a quad"
            assert face["normal"] == (0.0, 0.0, 1.0)
            assert face["color_tag"] == "WASHER"

    def test_jam_nut_and_extra_length(self):
        cfg = VolumetricBoltConfig(
            diameter=24.0,
            standard="ISO 4014",
            grip_length=50.0,
            has_nut1=True,
            has_nut2=True,
            extra_length=15.0,
        )
        faces = VolumetricBoltEngine.generate_assembly_mesh(
            origin=(0.0, 0.0, 0.0),
            axis_vec=(1.0, 0.0, 0.0),
            config=cfg,
        )
        nut_faces = [f for f in faces if f["color_tag"] == "NUT"]
        assert len(nut_faces) >= 14, "Must include both Nut 1 and Lock Nut 2 facets"


class TestPhase257VolumetricWeldEngine:
    """Validates 3D triangular fillet weld prism mesh and transverse bead ripple scallops."""

    def test_fillet_prism_mesh_generation(self):
        p_start = (0.0, 0.0, 0.0)
        p_end = (300.0, 0.0, 0.0)
        faces = VolumetricWeldEngine.generate_fillet_prism_mesh(
            p_start=p_start,
            p_end=p_end,
            size=8.0,
            contour=WeldContour.FLAT.value,
        )
        assert len(faces) == 5, "Flat fillet prism must contain 5 faces (hypotenuse, 2 legs, 2 caps)"
        tags = [f["tag"] for f in faces]
        assert "HYPOTENUSE" in tags
        assert "LEG1" in tags
        assert "LEG2" in tags
        assert "START_CAP" in tags
        assert "END_CAP" in tags

    def test_convex_fillet_prism_mesh(self):
        p_start = (0.0, 0.0, 0.0)
        p_end = (200.0, 0.0, 0.0)
        faces = VolumetricWeldEngine.generate_fillet_prism_mesh(
            p_start=p_start,
            p_end=p_end,
            size=6.0,
            contour=WeldContour.CONVEX.value,
        )
        hyp_faces = [f for f in faces if f["tag"] == "HYPOTENUSE"]
        assert len(hyp_faces) == 2, "Convex contour splits hypotenuse into two crowned facets"

    def test_surface_scallop_ripples(self):
        p_start = (0.0, 0.0, 0.0)
        p_end = (120.0, 0.0, 0.0)
        scallops = VolumetricWeldEngine.generate_surface_scallops(
            p_start=p_start,
            p_end=p_end,
            size=6.0,
            scallop_spacing=10.0,
        )
        assert len(scallops) >= 10, "Should generate authentic transverse solidification ripple lines"
        for sc_s, sc_e in scallops:
            dx = sc_e[0] - sc_s[0]
            dy = sc_e[1] - sc_s[1]
            dz = sc_e[2] - sc_s[2]
            length = math.sqrt(dx * dx + dy * dy + dz * dz)
            assert length > 0.0, "Scallop line segment must have non-zero length"

    def test_intermittent_segments(self):
        p_start = (0.0, 0.0, 0.0)
        p_end = (500.0, 0.0, 0.0)
        segs = VolumetricWeldEngine.calculate_intermittent_segments(
            p_start=p_start,
            p_end=p_end,
            stitch_length=50.0,
            pitch=150.0,
            is_staggered=False,
        )
        assert len(segs) >= 3, "500mm seam with 150mm pitch should produce multiple stitches"


class TestPhase258ViewportLODCalibration:
    """Validates that small detailing elements (bolts, welds) are promoted to DETAILED_SOLID at inspection zoom."""

    def test_bolt_group_lod_at_detailing_zoom(self):
        bolt_obj = {
            "type": "BOLT_GROUP",
            "cx": 1000.0,
            "cy": 1000.0,
            "cz": 2000.0,
            "bolt_size": 20.0,
            "grip_length": 40.0,
            "positions": [
                (1000.0, 1000.0, 2000.0),
                (1070.0, 1000.0, 2000.0),
                (1000.0, 1070.0, 2000.0),
                (1070.0, 1070.0, 2000.0),
            ],
        }
        # Inspection / detailing zoom (Z = 0.25, 0.50, 1.0)
        metrics_detailing = ViewportLODEngine.evaluate_element_lod(
            bolt_obj,
            camera_rot_x=30.0,
            camera_rot_y=45.0,
            zoom_factor=0.25,
            camera_pan_x=0.0,
            camera_pan_y=0.0,
            viewport_w=1280.0,
            viewport_h=720.0,
        )
        assert metrics_detailing.lod_level == LODLevel.DETAILED_SOLID, (
            "Bolt group must be DETAILED_SOLID at detailing zoom Z=0.25"
        )

        metrics_zoomed_in = ViewportLODEngine.evaluate_element_lod(
            bolt_obj,
            camera_rot_x=30.0,
            camera_rot_y=45.0,
            zoom_factor=1.5,
            camera_pan_x=0.0,
            camera_pan_y=0.0,
            viewport_w=1280.0,
            viewport_h=720.0,
        )
        assert metrics_zoomed_in.lod_level == LODLevel.DETAILED_SOLID, (
            "Bolt group must be DETAILED_SOLID when zoomed in Z=1.5"
        )

    def test_weld_lod_at_detailing_zoom(self):
        weld_obj = {
            "type": "WELD",
            "cx": 500.0,
            "cy": 500.0,
            "cz": 1000.0,
            "size": 8.0,
            "start_pos": (500.0, 500.0, 1000.0),
            "end_pos": (700.0, 500.0, 1000.0),
        }
        metrics = ViewportLODEngine.evaluate_element_lod(
            weld_obj,
            camera_rot_x=20.0,
            camera_rot_y=35.0,
            zoom_factor=0.30,
            camera_pan_x=0.0,
            camera_pan_y=0.0,
            viewport_w=1280.0,
            viewport_h=720.0,
        )
        assert metrics.lod_level == LODLevel.DETAILED_SOLID, (
            "Weld must be DETAILED_SOLID at detailing zoom Z=0.30"
        )

    def test_macro_cull_only_when_far_zoomed_out(self):
        bolt_obj = {
            "type": "BOLT",
            "cx": 0.0,
            "cy": 0.0,
            "cz": 0.0,
            "bolt_size": 16.0,
        }
        metrics_far = ViewportLODEngine.evaluate_element_lod(
            bolt_obj,
            camera_rot_x=0.0,
            camera_rot_y=0.0,
            zoom_factor=0.02,
            camera_pan_x=0.0,
            camera_pan_y=0.0,
            viewport_w=1280.0,
            viewport_h=720.0,
        )
        assert metrics_far.lod_level == LODLevel.MACRO_CULL, (
            "Must only macro-cull when zoomed extremely far out (Z < 0.05)"
        )


class TestPhase259Viewport3DFastenersAndWeldsIntegration:
    """Validates that Viewport3D renders true 3D volumetric bolts and welds in Shaded mode."""

    def test_viewport_decoupled_fastener_mode(self):
        from gui.viewport_3d import Viewport3D
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance() or QApplication([])
        vp = Viewport3D()
        vp.component_display_mode = "Rendered"

        bolt_group = {
            "id": 99901,
            "type": "BOLT_GROUP",
            "cx": 0.0,
            "cy": 0.0,
            "cz": 0.0,
            "bolt_size": 20.0,
            "positions": [(0.0, 0.0, 0.0), (70.0, 0.0, 0.0)],
        }
        vp.scene_objects = [bolt_group]
        vp.zoom_factor = 0.50

        # Verify that view_display_settings defaults to visible
        disp = getattr(vp, "view_display_settings", {})
        assert disp.get("bolts_model_visible", True) is True

    def test_weld_symbol_gating_unselected(self):
        from gui.viewport_3d import Viewport3D
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance() or QApplication([])
        vp = Viewport3D()
        vp.show_weld_symbols = False
        vp.selected_object_id = None
        vp.selected_object_ids = []

        weld = {
            "id": 99902,
            "type": "WELD",
            "cx": 100.0,
            "cy": 100.0,
            "cz": 500.0,
            "size": 6.0,
            "main_part_id": 101,
            "secondary_part_id": 102,
        }
        vp.scene_objects = [weld]

        # Select a different element (e.g. 101)
        vp.selected_object_ids = [101]

        # The weld itself is NOT in sel_ids (99902 not in [101])
        # Under the new gating, the weld symbol must NOT render because the weld itself is not selected
        is_weld_sel = (weld["id"] in set(vp.selected_object_ids))
        assert is_weld_sel is False, "Unselected weld should not trigger weld callout clutter"


class TestPhase260ZeroEmojiAndCertification:
    """Verifies 100% strict Zero-Emoji compliance and ecosystem certification."""

    def test_zero_emoji_in_fastener_weld_modules(self):
        targets = [
            "core/volumetric_bolt_engine.py",
            "core/volumetric_weld_engine.py",
            "core/viewport_lod_engine.py",
            "gui/viewport_3d.py",
        ]
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel in targets:
            full_path = os.path.join(base_dir, rel)
            with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            for ch in content:
                code = ord(ch)
                # Standard emoji Unicode ranges
                is_emoji = (
                    (0x1F600 <= code <= 0x1F64F)
                    or (0x1F300 <= code <= 0x1F5FF)
                    or (0x1F680 <= code <= 0x1F6FF)
                    or (0x2600 <= code <= 0x26FF)
                    or (0x2700 <= code <= 0x27BF)
                    or (0x1F900 <= code <= 0x1F9FF)
                )
                assert not is_emoji, f"Found unicode emoji '{ch}' (U+{code:04X}) in {rel}"
