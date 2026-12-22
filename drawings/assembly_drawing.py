"""
drawings/assembly_drawing.py

Tekla Structures-equivalent Assembly Shop Drawing (A-Drawing) Engine for NexTructures.
Generates fully automated fabrication assembly drawings for multi-part welded and bolted assemblies
(columns with baseplates/stiffeners/caps, beams with endplates/cleats/shear tabs, trusses, frames).

Features:
1. Multi-part assembly structure:
   - Primary main member (shaft, chord, or girder).
   - Secondary attached parts (baseplates, cap plates, endplates, web stiffeners, shear tabs, cleats).
   - Shop welded joints & bolt groups.
2. Orthographic multi-part view creation:
   - FRONT VIEW (Elevation): main shaft with attached plates/stiffeners drawn at exact relative locations,
     weld seam lines, web holes, and centerlines.
   - TOP VIEW (Plan): top flange with top attached plates, stiffener tab projections, and flange holes.
   - END VIEW (Cross-Section & Profile): main profile cross-section with baseplate/endplate perimeter
     enclosing the profile, stiffener tabs, and section callout.
3. Strict orthogonal view coordinate alignment across all views.
4. Assembly hierarchical 2-tier auto-dimensioning:
   - Secondary part longitudinal location chain (0 -> Stiffener 1 -> Stiffener 2 -> Endplate).
   - Overall assembly bounding dimensions (Total Length, Total Height with baseplates, Total Width).
   - Attached fitting dimensions (baseplate overhang, bolt gauge & pitch).
5. Comprehensive assembly auto-annotation:
   - Assembly title badge: 'FABRICATION ASSEMBLY DRAWING [A-C1]'.
   - Main part mark callout: 'm1 [Profile] Material'.
   - Secondary part mark callouts for all attached fittings: 'p1 [Baseplate]', 'st1 [Stiffener] (x4)', etc.
   - AWS D1.1 / ISO 2553 weld callouts pointing to shop weld joints (fillet, butt, bevel) with zero emojis.
   - Erection orientation compass mark: '<-- REF END / BOTTOM (ERECTION MARK)'.
6. Full Bill of Materials (BOM) multi-part schedule with itemized weights and total assembly weight.
7. Optimal scale (1:10 to 1:50) and sheet size (A3 to A0) selection with margin fitting.
"""

from __future__ import annotations
import math
import re
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Tuple, Union
from PySide6.QtCore import QPointF

from .drawing_engine import (
    DrawingEngine, ViewProjection, ViewType, DrawingSheet, PaperSize, PAPER_DIMENSIONS
)
from .dimensions import DimensionEngine, DimensionStyle
from .annotations import AnnotationEngine
from .single_part_drawing import SinglePartDrawingEngine, SinglePartData
from core.profiles import catalog, ProfileDimensions, IBeamProfile, HollowRectProfile, TubeProfile, AngleProfile, ChannelProfile, PlateProfile


@dataclass
class SecondaryPartData:
    """Represents an attached secondary fabrication component (plate, stiffener, cleat)."""
    id: Union[int, str] = 1
    mark: str = "p1"
    name: str = "BASEPLATE"
    profile: str = "PL25*500*500"
    material: str = "A36"
    x_pos: float = 0.0          # Relative distance along main member length (mm)
    y_pos: float = 0.0          # Vertical offset from bottom (mm)
    z_pos: float = 0.0          # Transverse offset from center (mm)
    length: float = 25.0        # Dimension along member length (e.g. plate thickness)
    width: float = 500.0        # Dimension across transverse width
    height: float = 500.0       # Dimension across depth/vertical
    thickness: float = 25.0     # Plate thickness
    quantity: int = 1
    weight_kg: float = 49.1
    weld_type: str = "Full Pen Butt"
    weld_size: float = 8.0
    weld_length: float = 0.0    # 0 = continuous
    is_field: bool = False
    holes: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class AssemblyData:
    """Normalized multi-part assembly data model for fabrication drawing generation."""
    assembly_mark: str = "A-C1"
    title: str = "FABRICATION ASSEMBLY DRAWING"
    project_name: str = "OpenBIM Structural Project"
    drawing_number: str = "A-C1"
    main_part: SinglePartData = field(default_factory=SinglePartData)
    secondary_parts: List[SecondaryPartData] = field(default_factory=list)
    total_weight_kg: float = 0.0
    total_surface_area_m2: float = 0.0
    cog: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    quantity: int = 1
    phase: str = "1"
    designer: str = "Lead Structural Detailing Engineer"
    date: str = "2026-08-10"
    revision: str = "0"
    is_frozen: bool = False


class AssemblyDrawingEngine:
    """
    Automated Multi-Part Assembly Drawing (A-Drawing) Generator.
    Produces comprehensive fabrication shop drawings for structural assemblies.
    """

    AVAILABLE_SCALES: List[float] = [
        1.0 / 10.0, 1.0 / 15.0, 1.0 / 20.0, 1.0 / 25.0, 1.0 / 30.0, 1.0 / 40.0, 1.0 / 50.0
    ]

    SHEET_SIZES_ORDER: List[PaperSize] = [
        PaperSize.A3, PaperSize.A2, PaperSize.A1, PaperSize.A0
    ]

    def __init__(self, output_path: str = ""):
        self.output_path = output_path
        self.single_part_engine = SinglePartDrawingEngine()
        self.dimension_engine = DimensionEngine()
        self.annotation_engine = AnnotationEngine()

    def extract_from_model_assembly(
        self,
        main_obj: Dict[str, Any],
        secondaries: Optional[List[Dict[str, Any]]] = None,
        assembly_mark: Optional[str] = None
    ) -> AssemblyData:
        """
        Extracts multi-part assembly structure: main chord + secondary attached fittings.
        """
        main_data = self.single_part_engine.extract_from_model_object(main_obj)
        name = str(main_obj.get("name", "MEMBER"))
        obj_type = str(main_obj.get("type", "BEAM")).upper()

        if assembly_mark:
            amark = assembly_mark if assembly_mark.startswith("A-") else f"A-{assembly_mark}"
        else:
            raw_mark = main_obj.get("assembly_mark") or main_data.mark or name.split()[0]
            amark = f"A-{raw_mark}" if not str(raw_mark).startswith("A-") else str(raw_mark)

        main_data.mark = f"{amark.replace('A-', '')}-1"

        sec_parts: List[SecondaryPartData] = []
        if secondaries:
            for idx, s in enumerate(secondaries):
                s_name = str(s.get("name", f"PART_{idx+1}")).upper()
                s_prof = str(s.get("profile", "PL12*200*300"))
                s_mat = str(s.get("material", "S275"))
                s_mark = str(s.get("mark", f"p{idx+1}"))
                s_x = float(s.get("x", 0.0))
                s_y = float(s.get("y", 0.0))
                s_z = float(s.get("z", 0.0))
                s_len = float(s.get("length", s.get("dx", 20.0)))
                s_wid = float(s.get("width", s.get("dz", 300.0)))
                s_ht = float(s.get("height", s.get("dy", 300.0)))
                s_thick = float(s.get("thickness", s_len))
                s_weld_t = str(s.get("weld_type", "Fillet"))
                s_weld_sz = float(s.get("weld_size", 6.0))
                s_qty = int(s.get("quantity", 1))

                weight = (s_wid * s_ht * s_thick * 7.85e-6) * s_qty
                sec_parts.append(SecondaryPartData(
                    id=s.get("id", idx + 2),
                    mark=s_mark,
                    name=s_name,
                    profile=s_prof,
                    material=s_mat,
                    x_pos=s_x,
                    y_pos=s_y,
                    z_pos=s_z,
                    length=s_len,
                    width=s_wid,
                    height=s_ht,
                    thickness=s_thick,
                    quantity=s_qty,
                    weight_kg=round(weight, 1),
                    weld_type=s_weld_t,
                    weld_size=s_weld_sz,
                    holes=s.get("holes", [])
                ))
        else:
            # Default standard Tekla connection parts based on structural element type
            sec_parts = self._generate_default_secondaries(main_data, obj_type)

        # Compute combined assembly weights and surface area
        total_wt = main_data.weight_kg + sum(sp.weight_kg for sp in sec_parts)
        total_area = main_data.surface_area_m2 + sum(((2 * sp.width * sp.height) / 1e6) * sp.quantity for sp in sec_parts)

        # Compute Center of Gravity (CoG) along X axis
        moment_x = main_data.weight_kg * (main_data.length / 2.0)
        for sp in sec_parts:
            moment_x += sp.weight_kg * sp.x_pos
        cog_x = moment_x / max(1.0, total_wt)

        return AssemblyData(
            assembly_mark=amark,
            title=f"FABRICATION ASSEMBLY DRAWING [{amark}]",
            project_name=main_data.project_name,
            drawing_number=amark,
            main_part=main_data,
            secondary_parts=sec_parts,
            total_weight_kg=round(total_wt, 1),
            total_surface_area_m2=round(total_area, 2),
            cog=(round(cog_x, 1), round(main_data.depth / 2.0, 1), 0.0),
            quantity=int(main_obj.get("quantity", 1)),
            phase=main_data.phase,
            designer=main_data.designer,
            date=main_data.date,
            revision=main_data.revision,
            is_frozen=bool(main_obj.get("frozen", False))
        )

    def _generate_default_secondaries(self, main_data: SinglePartData, obj_type: str) -> List[SecondaryPartData]:
        """Generates standard Tekla secondary fabrication parts for column/beam assemblies."""
        secondaries: List[SecondaryPartData] = []
        l = main_data.length
        d = main_data.depth
        bf = main_data.flange_width

        if obj_type in ("COLUMN", "BASEPLATE"):
            # 1. Baseplate at column foot (x = 0)
            bp_w = max(400.0, bf + 150.0)
            bp_h = max(400.0, d + 150.0)
            bp_t = 25.0
            secondaries.append(SecondaryPartData(
                id=2,
                mark="p1",
                name="BASEPLATE",
                profile=f"PL{round(bp_t)}*{round(bp_w)}*{round(bp_h)}",
                material="A36",
                x_pos=0.0,
                y_pos=0.0,
                z_pos=0.0,
                length=bp_t,
                width=bp_w,
                height=bp_h,
                thickness=bp_t,
                quantity=1,
                weight_kg=round(bp_w * bp_h * bp_t * 7.85e-6, 1),
                weld_type="Full Pen Butt",
                weld_size=8.0
            ))

            # 2. Cap plate at column top (x = L)
            cp_w = bf + 20.0
            cp_h = d + 20.0
            cp_t = 15.0
            secondaries.append(SecondaryPartData(
                id=3,
                mark="p2",
                name="CAP PLATE",
                profile=f"PL{round(cp_t)}*{round(cp_w)}*{round(cp_h)}",
                material="S275",
                x_pos=l,
                y_pos=0.0,
                z_pos=0.0,
                length=cp_t,
                width=cp_w,
                height=cp_h,
                thickness=cp_t,
                quantity=1,
                weight_kg=round(cp_w * cp_h * cp_t * 7.85e-6, 1),
                weld_type="Continuous Fillet",
                weld_size=6.0
            ))

            # 3. Web stiffeners at beam landing level (x = L - 500)
            st_w = max(80.0, (bf - main_data.web_thickness) / 2.0 - 5.0)
            st_h = max(100.0, d - 2 * main_data.flange_thickness - 10.0)
            st_t = 10.0
            secondaries.append(SecondaryPartData(
                id=4,
                mark="st1",
                name="WEB STIFFENER",
                profile=f"PL{round(st_t)}*{round(st_w)}*{round(st_h)}",
                material="S275",
                x_pos=max(100.0, l - 500.0),
                y_pos=main_data.flange_thickness + 5.0,
                z_pos=0.0,
                length=st_t,
                width=st_w,
                height=st_h,
                thickness=st_t,
                quantity=4,
                weight_kg=round(st_w * st_h * st_t * 7.85e-6 * 4, 1),
                weld_type="Fillet Both Sides",
                weld_size=6.0
            ))
        else:
            # Beam assembly: Endplates at End A (x = 0) and End B (x = L)
            ep_w = bf + 10.0
            ep_h = d + 50.0
            ep_t = 12.0
            secondaries.append(SecondaryPartData(
                id=2,
                mark="p1",
                name="ENDPLATE",
                profile=f"PL{round(ep_t)}*{round(ep_w)}*{round(ep_h)}",
                material="S355",
                x_pos=0.0,
                y_pos=0.0,
                z_pos=0.0,
                length=ep_t,
                width=ep_w,
                height=ep_h,
                thickness=ep_t,
                quantity=1,
                weight_kg=round(ep_w * ep_h * ep_t * 7.85e-6, 1),
                weld_type="Continuous Fillet",
                weld_size=6.0
            ))
            secondaries.append(SecondaryPartData(
                id=3,
                mark="p2",
                name="ENDPLATE",
                profile=f"PL{round(ep_t)}*{round(ep_w)}*{round(ep_h)}",
                material="S355",
                x_pos=l,
                y_pos=0.0,
                z_pos=0.0,
                length=ep_t,
                width=ep_w,
                height=ep_h,
                thickness=ep_t,
                quantity=1,
                weight_kg=round(ep_w * ep_h * ep_t * 7.85e-6, 1),
                weld_type="Continuous Fillet",
                weld_size=6.0
            ))

        return secondaries

    def calculate_optimal_layout(
        self,
        assembly: AssemblyData,
        forced_paper: Optional[str] = None
    ) -> Tuple[PaperSize, float, Dict[str, Tuple[float, float]]]:
        """
        Calculates optimal scale (1:10 to 1:50) and sheet size (A2 or A1) for the assembly.
        """
        candidate_papers = [PaperSize(forced_paper)] if forced_paper and forced_paper in PaperSize.__members__ else self.SHEET_SIZES_ORDER

        max_ext_h = assembly.main_part.depth
        max_ext_w = assembly.main_part.flange_width
        for sp in assembly.secondary_parts:
            max_ext_h = max(max_ext_h, sp.height)
            max_ext_w = max(max_ext_w, sp.width)

        for scale in self.AVAILABLE_SCALES:
            view_l = assembly.main_part.length * scale
            view_d = max_ext_h * scale
            view_w = max_ext_w * scale

            gap_y = 50.0
            gap_x = 65.0

            total_w = view_l + gap_x + view_w
            total_h = view_w + gap_y + view_d

            for paper in candidate_papers:
                dims = PAPER_DIMENSIONS.get(paper, (841.0, 594.0))
                sw, sh = dims[0], dims[1]

                avail_w = max(100.0, sw - 40.0 - 240.0)  # Room for title block & BOM table (240mm)
                avail_h = max(100.0, sh - 60.0)

                if total_w <= avail_w and total_h <= avail_h:
                    x_front = 30.0 + view_l / 2.0
                    y_front = sh - 50.0 - view_d / 2.0

                    x_top = x_front
                    y_top = y_front - view_d / 2.0 - gap_y - view_w / 2.0

                    x_end = x_front + view_l / 2.0 + gap_x + view_w / 2.0
                    y_end = y_front

                    best_origins = {
                        "front": (x_front, y_front),
                        "top": (x_top, y_top),
                        "end": (x_end, y_end),
                    }
                    return paper, scale, best_origins

        # Fallback to A1
        best_paper = candidate_papers[-1]
        best_scale = self.AVAILABLE_SCALES[-1]
        dims = PAPER_DIMENSIONS.get(best_paper, (841.0, 594.0))
        best_origins = {
            "front": (280.0, 340.0),
            "top": (280.0, 160.0),
            "end": (580.0, 340.0),
        }
        return best_paper, best_scale, best_origins

    def generate_views(
        self,
        assembly: AssemblyData,
        scale: float,
        origins: Dict[str, Tuple[float, float]]
    ) -> Dict[str, Any]:
        """
        Builds orthographic Front, Top, and End view structures with attached secondaries.
        """
        l = assembly.main_part.length
        d = assembly.main_part.depth
        bf = assembly.main_part.flange_width

        fx, fy = origins.get("front", (280.0, 320.0))
        tx, ty = origins.get("top", (280.0, 150.0))
        ex, ey = origins.get("end", (550.0, 320.0))

        # Secondary parts visual representations
        sec_render_list = []
        for sp in assembly.secondary_parts:
            sec_render_list.append({
                "mark": sp.mark,
                "name": sp.name,
                "x": sp.x_pos * scale,
                "length": sp.length * scale,
                "width": sp.width * scale,
                "height": sp.height * scale,
                "thickness": sp.thickness * scale,
                "weld_type": sp.weld_type,
                "weld_size": sp.weld_size,
            })

        return {
            "front": {
                "cx": fx,
                "cy": fy,
                "length": l * scale,
                "height": d * scale,
                "scale": scale,
                "real_length": l,
                "real_height": d,
                "secondaries": sec_render_list,
                "profile_type": assembly.main_part.profile_type,
            },
            "top": {
                "cx": tx,
                "cy": ty,
                "length": l * scale,
                "width": bf * scale,
                "scale": scale,
                "real_length": l,
                "real_width": bf,
                "secondaries": sec_render_list,
                "profile_type": assembly.main_part.profile_type,
            },
            "end": {
                "cx": ex,
                "cy": ey,
                "width": bf * scale,
                "height": d * scale,
                "scale": scale,
                "real_width": bf,
                "real_height": d,
                "flange_t": assembly.main_part.flange_thickness * scale,
                "web_t": assembly.main_part.web_thickness * scale,
                "secondaries": sec_render_list,
                "profile_type": assembly.main_part.profile_type,
            }
        }

    def generate_dimensions(
        self,
        assembly: AssemblyData,
        views_info: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Creates multi-tier assembly dimension chains:
        - Tier 1: secondary part location dimensions (0 -> stiffener 1 -> stiffener 2 -> end).
        - Tier 2: overall assembly bounding dimensions (Total Length with baseplates).
        - Tier 3: transverse flange width and baseplate footprint dimensions.
        """
        dims: List[Dict[str, Any]] = []

        fv = views_info.get("front", {})
        fx, fy = fv.get("cx", 280.0), fv.get("cy", 320.0)
        flen, fht = fv.get("length", 380.0), fv.get("height", 50.0)
        scale = fv.get("scale", 1.0 / 15.0)

        x_start = fx - flen / 2.0
        x_end = fx + flen / 2.0
        y_bottom = fy + fht / 2.0
        y_top = fy - fht / 2.0

        # 1. Tier 1: Running chain locating attached secondary parts along X axis
        loc_points_real = [0.0]
        for sp in assembly.secondary_parts:
            loc_points_real.append(sp.x_pos)
        loc_points_real.append(assembly.main_part.length)
        unique_locs = sorted(list(set(loc_points_real)))

        if len(unique_locs) > 2:
            screen_pts = [(x_start + px * scale, y_bottom) for px in unique_locs]
            for i in range(len(screen_pts) - 1):
                p1 = screen_pts[i]
                p2 = screen_pts[i + 1]
                delta = unique_locs[i + 1] - unique_locs[i]
                if delta > 1.0:
                    dims.append({
                        "start": (p1[0], p1[1]),
                        "end": (p2[0], p2[1]),
                        "text": f"{round(delta):.0f}",
                        "offset": 25.0,  # Below member
                    })

        # 2. Tier 2: Overall total assembly length
        dims.append({
            "start": (x_start, y_bottom),
            "end": (x_end, y_bottom),
            "text": f"{round(assembly.main_part.length):.0f} mm (Assembly Total Length)",
            "offset": 45.0,  # Below running chain
        })

        # 3. Overall member depth
        dims.append({
            "start": (x_start, y_top),
            "end": (x_start, y_bottom),
            "text": f"{round(assembly.main_part.depth):.0f} mm",
            "offset": -35.0,
        })

        # 4. Top view dimensions (Flange width and attached plate width)
        tv = views_info.get("top", {})
        tx, ty = tv.get("cx", 280.0), tv.get("cy", 150.0)
        tlen, twid = tv.get("length", 380.0), tv.get("width", 35.0)
        dims.append({
            "start": (tx - tlen / 2.0, ty - twid / 2.0),
            "end": (tx - tlen / 2.0, ty + twid / 2.0),
            "text": f"bf={round(assembly.main_part.flange_width):.0f} mm",
            "offset": -25.0,
        })

        # 5. End view: Baseplate / overall cross section dimensions
        ev = views_info.get("end", {})
        ex, ey = ev.get("cx", 550.0), ev.get("cy", 320.0)
        ewid, eht = ev.get("width", 45.0), ev.get("height", 50.0)

        # Look for largest baseplate / endplate to dimension
        max_plate_w = max([sp.width for sp in assembly.secondary_parts] + [assembly.main_part.flange_width])
        max_plate_h = max([sp.height for sp in assembly.secondary_parts] + [assembly.main_part.depth])

        dims.append({
            "start": (ex - (max_plate_w * scale) / 2.0, ey + (max_plate_h * scale) / 2.0),
            "end": (ex + (max_plate_w * scale) / 2.0, ey + (max_plate_h * scale) / 2.0),
            "text": f"{round(max_plate_w):.0f} mm",
            "offset": 25.0,
        })
        dims.append({
            "start": (ex + (max_plate_w * scale) / 2.0, ey - (max_plate_h * scale) / 2.0),
            "end": (ex + (max_plate_w * scale) / 2.0, ey + (max_plate_h * scale) / 2.0),
            "text": f"{round(max_plate_h):.0f} mm",
            "offset": 25.0,
        })

        return dims

    def generate_annotations(
        self,
        assembly: AssemblyData,
        views_info: Dict[str, Any]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Creates Part Mark badges for main & secondaries, shop weld symbols, and orientation marks.
        """
        part_marks: List[Dict[str, Any]] = []
        weld_callouts: List[Dict[str, Any]] = []
        extra_texts: List[Dict[str, Any]] = []

        fv = views_info.get("front", {})
        fx, fy = fv.get("cx", 280.0), fv.get("cy", 320.0)
        flen, fht = fv.get("length", 380.0), fv.get("height", 50.0)
        scale = fv.get("scale", 1.0 / 15.0)

        # 1. Main Member Part Mark callout
        m_target = (fx - flen / 4.0, fy)
        part_marks.append({
            "pos": m_target,
            "text_pos": (m_target[0] + 35.0, m_target[1] - 35.0),
            "text": f"m1 [{assembly.main_part.profile}] {assembly.main_part.material}",
        })

        # 2. Secondary Attached Parts Callouts & Weld Symbols
        for idx, sp in enumerate(assembly.secondary_parts):
            sp_screen_x = (fx - flen / 2.0) + sp.x_pos * scale
            sp_target = (sp_screen_x, fy + (fht / 2.0 if idx % 2 == 0 else -fht / 2.0))
            offset_y = 35.0 if idx % 2 == 0 else -35.0

            qty_str = f" (x{sp.quantity})" if sp.quantity > 1 else ""
            part_marks.append({
                "pos": sp_target,
                "text_pos": (sp_target[0] + 30.0, sp_target[1] + offset_y),
                "text": f"{sp.mark} [{sp.name} {sp.profile}]{qty_str}",
            })

            # Shop Weld Callout at connection joint
            weld_callouts.append({
                "pos": sp_target,
                "text": f"a={round(sp.weld_size):.0f}mm ({sp.weld_type})",
            })

        # 3. Orientation & Assembly Title Mark
        extra_texts.append({
            "pos": (fx - flen / 2.0 - 5.0, fy - fht / 2.0 - 18.0),
            "text": f"<-- REF END / BOTTOM (ERECTION MARK: {assembly.assembly_mark})",
            "font_size": 8.5,
            "color": "#0284c7",
        })

        return part_marks, weld_callouts, extra_texts

    def generate_bom_table(self, assembly: AssemblyData) -> List[Dict[str, Any]]:
        """
        Creates full assembly Bill of Materials (BOM) parts list table.
        """
        bom: List[Dict[str, Any]] = []

        # 1. Main Part (Pos 1)
        bom.append({
            "pos": "1",
            "mark": assembly.main_part.mark,
            "profile": assembly.main_part.profile,
            "length": round(assembly.main_part.length),
            "qty": assembly.main_part.quantity,
            "material": assembly.main_part.material,
            "weight_kg": assembly.main_part.weight_kg,
        })

        # 2. Secondary Parts (Pos 2..N)
        for idx, sp in enumerate(assembly.secondary_parts):
            bom.append({
                "pos": str(idx + 2),
                "mark": sp.mark,
                "profile": sp.profile,
                "length": round(sp.length if sp.length > 50.0 else sp.width),
                "qty": sp.quantity,
                "material": sp.material,
                "weight_kg": sp.weight_kg,
            })

        return bom

    def generate_drawing(
        self,
        main_obj: Optional[Dict[str, Any]] = None,
        secondaries: Optional[List[Dict[str, Any]]] = None,
        assembly_mark: Optional[str] = None,
        paper_size: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Complete end-to-end Assembly Drawing generator.
        Produces full drawing sheet dictionary with multi-part views, dimensions, BOM, and annotations.
        """
        if main_obj is not None:
            assembly = self.extract_from_model_assembly(main_obj, secondaries, assembly_mark)
        else:
            assembly = AssemblyData()

        # Optimal layout & scale
        best_paper, scale, origins = self.calculate_optimal_layout(assembly, forced_paper=paper_size)

        # Multi-part views
        views_info = self.generate_views(assembly, scale, origins)

        # Hierarchical dimensions
        dims = self.generate_dimensions(assembly, views_info)

        # Annotations (part marks, weld callouts, orientation)
        part_marks, weld_callouts, extra_texts = self.generate_annotations(assembly, views_info)

        # BOM parts list
        bom = self.generate_bom_table(assembly)

        scale_denom = round(1.0 / scale) if scale > 0 else 15

        return {
            "assembly_mark": assembly.assembly_mark,
            "drawing_number": assembly.drawing_number,
            "title": assembly.title,
            "type": "Assembly (A)",
            "project_name": assembly.project_name,
            "size": best_paper.value,
            "scale": f"1:{scale_denom}",
            "date": assembly.date,
            "revision": assembly.revision,
            "designer": assembly.designer,
            "total_weight_kg": assembly.total_weight_kg,
            "cog_x_mm": assembly.cog[0],
            "assembly_data": {
                "mark": assembly.assembly_mark,
                "main_profile": assembly.main_part.profile,
                "total_weight_kg": assembly.total_weight_kg,
                "total_surface_area_m2": assembly.total_surface_area_m2,
                "cog": assembly.cog,
                "parts_count": 1 + len(assembly.secondary_parts),
            },
            "bom_table": bom,
            "views": views_info,
            "dimensions": dims,
            "part_marks": part_marks,
            "weld_callouts": weld_callouts,
            "extra_texts": extra_texts,
            "is_frozen": assembly.is_frozen,
        }

    def to_drawing_engine(
        self,
        main_obj: Optional[Dict[str, Any]] = None,
        secondaries: Optional[List[Dict[str, Any]]] = None,
        assembly_mark: Optional[str] = None
    ) -> DrawingEngine:
        """
        Converts the assembly drawing into a populated DrawingEngine instance.
        """
        dwg = self.generate_drawing(main_obj, secondaries, assembly_mark)
        engine = DrawingEngine(self.output_path)
        paper_enum = PaperSize(dwg.get("size", "A1"))
        engine.sheet = DrawingSheet(paper_enum, landscape=True)

        views = dwg.get("views", {})
        scale = float(eval(dwg.get("scale", "1/15").replace(":", "/")))

        # FRONT View
        fv_info = views.get("front", {})
        engine.add_view(ViewProjection(
            view_type=ViewType.FRONT,
            scale=scale,
            origin=QPointF(fv_info.get("cx", 280.0), fv_info.get("cy", 320.0)),
            name=f"FRONT VIEW (ELEVATION) — {dwg['scale']}"
        ))

        # TOP View
        tv_info = views.get("top", {})
        engine.add_view(ViewProjection(
            view_type=ViewType.TOP,
            scale=scale,
            origin=QPointF(tv_info.get("cx", 280.0), tv_info.get("cy", 150.0)),
            name=f"TOP VIEW (PLAN) — {dwg['scale']}"
        ))

        # END View
        ev_info = views.get("end", {})
        engine.add_view(ViewProjection(
            view_type=ViewType.END,
            scale=scale,
            origin=QPointF(ev_info.get("cx", 550.0), ev_info.get("cy", 320.0)),
            name=f"END VIEW (SECTION A-A) — {dwg['scale']}"
        ))

        # 3D ISOMETRIC View (Standard 4th view in Tekla fabrication shop drawings)
        engine.add_view(ViewProjection(
            view_type=ViewType.ISOMETRIC,
            scale=scale * 0.7,
            origin=QPointF(650.0, 140.0),
            name="3D ISOMETRIC VIEW"
        ))

        return engine


class AssemblyShopDrawing:
    """
    Backward-compatible wrapper for assembly shop drawings.
    Delegates to the modern AssemblyDrawingEngine.
    """
    def __init__(
        self,
        output_path_or_mark: str = "",
        assembly_data_or_name: Optional[Any] = None,
        profile: str = "HEA300",
        length: float = 6000.0,
        **kwargs
    ):
        if isinstance(assembly_data_or_name, dict):
            self.output_path = output_path_or_mark
            self.assembly_data = assembly_data_or_name
            self.assembly_mark = str(self.assembly_data.get("assembly_mark", self.assembly_data.get("mark", "A-1")))
            self.length = float(self.assembly_data.get("length", length))
        elif isinstance(assembly_data_or_name, str):
            self.assembly_mark = output_path_or_mark
            self.output_path = kwargs.get("output_path", "")
            self.length = length
            self.assembly_data = {
                "assembly_mark": output_path_or_mark,
                "name": assembly_data_or_name,
                "profile": profile,
                "length": length,
                "type": kwargs.get("type", "COLUMN" if "col" in assembly_data_or_name.lower() else "BEAM")
            }
        else:
            self.output_path = output_path_or_mark
            self.assembly_data = kwargs.get("assembly_data", {})
            self.assembly_mark = str(self.assembly_data.get("assembly_mark", output_path_or_mark or "A-1"))
            self.length = float(self.assembly_data.get("length", length))

        self._engine = AssemblyDrawingEngine(self.output_path)
        self.engine = self._engine.to_drawing_engine(
            self.assembly_data.get("main_part", self.assembly_data),
            self.assembly_data.get("secondaries", []),
            self.assembly_mark
        )
        self.views = {v.view_type.value.lower(): v for v in self.engine.views}

    def auto_project(self):
        """Projects assembly views."""
        return self._engine.generate_drawing(
            self.assembly_data.get("main_part", self.assembly_data),
            self.assembly_data.get("secondaries", []),
            self.assembly_mark
        )

    def generate_bom_table(self):
        """Generates the BOM schedule."""
        dwg = self.auto_project()
        return dwg.get("bom_table", [])

    def render(self) -> Dict[str, Any]:
        return self.auto_project()
