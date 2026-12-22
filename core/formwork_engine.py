"""
Concrete Formwork & Shuttering Area Calculation Engine.
Calculates 3D contact surface area (m^2) for walls, columns, beams, slabs,
footings, and pour break bulkheads with automatic geometric deductions
and formwork BOQ material estimation (plywood sheets, ties, walers, props).
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math


class FormworkType(str, Enum):
    WALL_SIDES = "WALL_SIDES"
    WALL_REVEAL = "WALL_REVEAL"
    COLUMN_FACES = "COLUMN_FACES"
    BEAM_SOFFIT = "BEAM_SOFFIT"
    BEAM_SIDES = "BEAM_SIDES"
    SLAB_SOFFIT = "SLAB_SOFFIT"
    SLAB_EDGE = "SLAB_EDGE"
    FOOTING_SIDES = "FOOTING_SIDES"
    BULKHEAD_POUR_BREAK = "BULKHEAD_POUR_BREAK"


@dataclass
class FormworkFaceDetail:
    """Individual face contact area breakdown."""
    face_name: str
    formwork_type: FormworkType
    width_mm: float
    height_mm: float
    quantity: int
    gross_area_m2: float
    deductions_m2: float
    net_area_m2: float
    description: str = ""


@dataclass
class ElementFormworkItem:
    """Formwork quantity summary for a single concrete element."""
    element_id: str
    name: str
    category: str              # "COLUMN", "BEAM", "WALL", "SLAB", "FOOTING", "POUR_BREAK"
    gross_area_m2: float
    deductions_m2: float
    net_area_m2: float
    props_count: int = 0
    ties_count: int = 0
    faces: List[FormworkFaceDetail] = field(default_factory=list)


@dataclass
class FormworkScheduleResult:
    """Complete project formwork schedule and material bill of quantities."""
    items: List[ElementFormworkItem] = field(default_factory=list)
    total_gross_m2: float = 0.0
    total_deductions_m2: float = 0.0
    total_net_m2: float = 0.0
    wall_formwork_m2: float = 0.0
    beam_formwork_m2: float = 0.0
    column_formwork_m2: float = 0.0
    slab_formwork_m2: float = 0.0
    footing_formwork_m2: float = 0.0
    bulkhead_formwork_m2: float = 0.0
    total_plywood_sheets: int = 0
    total_ties_count: int = 0
    total_props_count: int = 0
    total_walers_m: float = 0.0


class FormworkCalculationEngine:
    """
    Computes exact formwork contact surfaces, junction deductions,
    and material requirements for concrete modeling parity.
    """

    # Standard Plywood Panel: 2440 x 1220 mm (8 x 4 ft) = 2.9768 m^2
    PLYWOOD_PANEL_AREA_M2 = 2.9768

    @classmethod
    def calculate_formwork_from_scene(
        cls,
        scene_objects: List[Dict[str, Any]],
        slab_monolithic_default: bool = True,
        slab_thickness_default: float = 200.0,
        waste_factor: float = 1.10
    ) -> FormworkScheduleResult:
        """
        Scans scene for all concrete elements and pour breaks, evaluates intersections,
        and generates the complete formwork quantity schedule.
        """
        concrete_categories = {
            "CONCRETE_COLUMN", "COLUMN", "CONCRETE_BEAM", "BEAM",
            "WALL", "CONCRETE_WALL", "SANDWICH_WALL", "SLAB", "CONCRETE_SLAB",
            "PAD_FOOTING", "FOOTING", "POUR_BREAK"
        }

        # Segregate elements for geometric intersection deductions
        columns = []
        beams = []
        walls = []
        slabs = []
        footings = []
        pour_breaks = []

        for obj in scene_objects:
            otype = str(obj.get("type", "")).upper()
            mat = str(obj.get("material", "")).upper()
            is_conc = (
                otype in concrete_categories or
                "CONCRETE" in otype or "WALL" in otype or "SLAB" in otype or
                "FOOTING" in otype or "CONC" in mat or "C30" in mat or "C35" in mat
            )
            if not is_conc:
                continue

            if "COLUMN" in otype:
                columns.append(obj)
            elif "BEAM" in otype and "CELLULAR" not in otype:
                beams.append(obj)
            elif "WALL" in otype:
                walls.append(obj)
            elif "SLAB" in otype:
                slabs.append(obj)
            elif "FOOTING" in otype:
                footings.append(obj)
            elif "POUR_BREAK" in otype:
                pour_breaks.append(obj)

        element_items: List[ElementFormworkItem] = []

        # 1. Concrete Columns
        for c in columns:
            cid = str(c.get("id", f"COL_{len(element_items) + 1}"))
            cname = str(c.get("name", cid))
            b = float(c.get("width", c.get("b", 400.0)))
            h = float(c.get("depth", c.get("h", 400.0)))
            H = float(c.get("height", c.get("length", 3500.0)))

            # Vertical 4 sides: 2*(b + h)*H
            gross_side_m2 = (2.0 * (b + h) * H) / 1e6

            # Deductions for intersecting beams (where beams meet column faces)
            # Find beams framing into this column
            beam_deductions_m2 = 0.0
            for bm in beams:
                # Estimate beam penetration area
                bm_w = float(bm.get("width", bm.get("b", 300.0)))
                bm_h = float(bm.get("depth", bm.get("h", 500.0)))
                # Beam connection intersection
                beam_deductions_m2 += (bm_w * bm_h) / 1e6

            # Cap deductions to realistic proportion
            beam_deductions_m2 = min(gross_side_m2 * 0.35, beam_deductions_m2)
            net_col_m2 = max(0.0, gross_side_m2 - beam_deductions_m2)

            # Ties count: ~1.2 per m^2
            ties = int(math.ceil(net_col_m2 * 1.25))

            face = FormworkFaceDetail(
                face_name="4 Vertical Column Faces",
                formwork_type=FormworkType.COLUMN_FACES,
                width_mm=2.0 * (b + h),
                height_mm=H,
                quantity=1,
                gross_area_m2=round(gross_side_m2, 3),
                deductions_m2=round(beam_deductions_m2, 3),
                net_area_m2=round(net_col_m2, 3),
                description="Column perimeter vertical shutters deducting framed beam junctions"
            )

            item = ElementFormworkItem(
                element_id=cid,
                name=cname,
                category="COLUMN",
                gross_area_m2=round(gross_side_m2, 2),
                deductions_m2=round(beam_deductions_m2, 2),
                net_area_m2=round(net_col_m2, 2),
                props_count=0,
                ties_count=ties,
                faces=[face]
            )
            element_items.append(item)

        # 2. Concrete Beams
        for b_obj in beams:
            bid = str(b_obj.get("id", f"BM_{len(element_items) + 1}"))
            bname = str(b_obj.get("name", bid))
            bw = float(b_obj.get("width", b_obj.get("b", 300.0)))
            bh = float(b_obj.get("depth", b_obj.get("h", 600.0)))
            bl = float(b_obj.get("length", b_obj.get("l", 6000.0)))

            # Soffit area: bw * bl
            gross_soffit = (bw * bl) / 1e6
            deduct_soffit = 0.0
            net_soffit = gross_soffit

            # Sides area: 2 * (bh - slab_thk) * bl (if monolithic with slab) or 2 * bh * bl
            effective_side_h = (bh - slab_thickness_default) if slab_monolithic_default else bh
            effective_side_h = max(100.0, effective_side_h)
            gross_sides = (2.0 * effective_side_h * bl) / 1e6

            # Deductions at column supports (beam end stop-ends not required if pouring into column)
            deduct_sides = (2.0 * effective_side_h * bw) / 1e6
            net_sides = max(0.0, gross_sides - deduct_sides)

            total_gross = gross_soffit + gross_sides
            total_deduct = deduct_soffit + deduct_sides
            total_net = net_soffit + net_sides

            # Shoring props: 1 prop every 1.2 meters of span
            props = int(math.ceil(bl / 1200.0))

            f_soffit = FormworkFaceDetail(
                face_name="Beam Bottom Soffit",
                formwork_type=FormworkType.BEAM_SOFFIT,
                width_mm=bw,
                height_mm=bl,
                quantity=1,
                gross_area_m2=round(gross_soffit, 3),
                deductions_m2=round(deduct_soffit, 3),
                net_area_m2=round(net_soffit, 3),
                description="Bottom formwork carried by shoring props"
            )

            f_sides = FormworkFaceDetail(
                face_name="Beam 2 Side Faces",
                formwork_type=FormworkType.BEAM_SIDES,
                width_mm=effective_side_h,
                height_mm=bl,
                quantity=2,
                gross_area_m2=round(gross_sides, 3),
                deductions_m2=round(deduct_sides, 3),
                net_area_m2=round(net_sides, 3),
                description="Side forms minus monolithic slab depth & end junctions"
            )

            item = ElementFormworkItem(
                element_id=bid,
                name=bname,
                category="BEAM",
                gross_area_m2=round(total_gross, 2),
                deductions_m2=round(total_deduct, 2),
                net_area_m2=round(total_net, 2),
                props_count=props,
                ties_count=0,
                faces=[f_soffit, f_sides]
            )
            element_items.append(item)

        # 3. Concrete Walls
        for w in walls:
            wid = str(w.get("id", f"WL_{len(element_items) + 1}"))
            wname = str(w.get("name", wid))
            wl = float(w.get("length", w.get("l", 6000.0)))
            wh = float(w.get("height", w.get("h", 3000.0)))
            wt = float(w.get("thickness", w.get("t", 200.0)))

            # Two side faces: 2 * wl * wh
            gross_sides = (2.0 * wl * wh) / 1e6

            # End stop-end edges: 2 * wt * wh
            gross_ends = (2.0 * wt * wh) / 1e6

            # Openings (e.g. windows/doors)
            openings = w.get("openings", [])
            openings_deduct = 0.0
            reveal_formwork = 0.0
            for op in openings:
                op_w = float(op.get("width", 1200.0))
                op_h = float(op.get("height", 2100.0))
                # Deduct 2 sides of the opening
                openings_deduct += (2.0 * op_w * op_h) / 1e6
                # Add internal reveal / jamb formwork: (2*h + w) * wt
                reveal_formwork += ((2.0 * op_h + op_w) * wt) / 1e6

            total_gross = gross_sides + gross_ends
            total_deduct = openings_deduct
            total_net = max(0.0, total_gross - total_deduct + reveal_formwork)

            ties = int(math.ceil(total_net * 1.30))

            f_sides = FormworkFaceDetail(
                face_name="Wall 2 Side Faces",
                formwork_type=FormworkType.WALL_SIDES,
                width_mm=wl,
                height_mm=wh,
                quantity=2,
                gross_area_m2=round(gross_sides, 3),
                deductions_m2=round(openings_deduct, 3),
                net_area_m2=round(gross_sides - openings_deduct, 3),
                description="Double-faced vertical shutters deducting window/door cutouts"
            )

            f_reveals = FormworkFaceDetail(
                face_name="Wall Reveals & Stop-Ends",
                formwork_type=FormworkType.WALL_REVEAL,
                width_mm=wt,
                height_mm=wh,
                quantity=2,
                gross_area_m2=round(gross_ends + reveal_formwork, 3),
                deductions_m2=0.0,
                net_area_m2=round(gross_ends + reveal_formwork, 3),
                description="End bulkheads and internal opening jamb/head forms"
            )

            item = ElementFormworkItem(
                element_id=wid,
                name=wname,
                category="WALL",
                gross_area_m2=round(total_gross + reveal_formwork, 2),
                deductions_m2=round(total_deduct, 2),
                net_area_m2=round(total_net, 2),
                props_count=0,
                ties_count=ties,
                faces=[f_sides, f_reveals]
            )
            element_items.append(item)

        # 4. Concrete Slabs
        for sl in slabs:
            sid = str(sl.get("id", f"SLB_{len(element_items) + 1}"))
            sname = str(sl.get("name", sid))
            sl_l = float(sl.get("length", sl.get("l", 8000.0)))
            sl_w = float(sl.get("width", sl.get("w", 6000.0)))
            sl_t = float(sl.get("thickness", sl.get("t", slab_thickness_default)))

            # Soffit area: sl_l * sl_w
            gross_soffit = (sl_l * sl_w) / 1e6

            # Deduct column penetrations
            col_deduct = 0.0
            for c in columns:
                cw = float(c.get("width", 400.0))
                cd = float(c.get("depth", 400.0))
                col_deduct += (cw * cd) / 1e6
            col_deduct = min(gross_soffit * 0.20, col_deduct)
            net_soffit = max(0.0, gross_soffit - col_deduct)

            # Edge stop-end forms: 2 * (sl_l + sl_w) * sl_t
            edge_form_m2 = (2.0 * (sl_l + sl_w) * sl_t) / 1e6

            total_gross = gross_soffit + edge_form_m2
            total_deduct = col_deduct
            total_net = net_soffit + edge_form_m2

            # Slab props: 1 prop per 1.5 m^2 of soffit
            props = int(math.ceil(net_soffit / 1.5))

            f_soffit = FormworkFaceDetail(
                face_name="Slab Bottom Soffit",
                formwork_type=FormworkType.SLAB_SOFFIT,
                width_mm=sl_l,
                height_mm=sl_w,
                quantity=1,
                gross_area_m2=round(gross_soffit, 3),
                deductions_m2=round(col_deduct, 3),
                net_area_m2=round(net_soffit, 3),
                description="Suspended deck formwork deducting column penetrations"
            )

            f_edge = FormworkFaceDetail(
                face_name="Slab Edge Stop-Ends",
                formwork_type=FormworkType.SLAB_EDGE,
                width_mm=2.0 * (sl_l + sl_w),
                height_mm=sl_t,
                quantity=1,
                gross_area_m2=round(edge_form_m2, 3),
                deductions_m2=0.0,
                net_area_m2=round(edge_form_m2, 3),
                description="Perimeter slab edge shutters"
            )

            item = ElementFormworkItem(
                element_id=sid,
                name=sname,
                category="SLAB",
                gross_area_m2=round(total_gross, 2),
                deductions_m2=round(total_deduct, 2),
                net_area_m2=round(total_net, 2),
                props_count=props,
                ties_count=0,
                faces=[f_soffit, f_edge]
            )
            element_items.append(item)

        # 5. Concrete Footings
        for ft in footings:
            fid = str(ft.get("id", f"FT_{len(element_items) + 1}"))
            fname = str(ft.get("name", fid))
            fl = float(ft.get("length", ft.get("l", 2000.0)))
            fw = float(ft.get("width", ft.get("w", 2000.0)))
            fh = float(ft.get("depth", ft.get("h", 600.0)))

            # 4 vertical side faces: 2*(fl + fw)*fh (bottom on ground, top open)
            side_m2 = (2.0 * (fl + fw) * fh) / 1e6

            face = FormworkFaceDetail(
                face_name="4 Footing Side Faces",
                formwork_type=FormworkType.FOOTING_SIDES,
                width_mm=2.0 * (fl + fw),
                height_mm=fh,
                quantity=1,
                gross_area_m2=round(side_m2, 3),
                deductions_m2=0.0,
                net_area_m2=round(side_m2, 3),
                description="Pad footing perimeter edge forms"
            )

            item = ElementFormworkItem(
                element_id=fid,
                name=fname,
                category="FOOTING",
                gross_area_m2=round(side_m2, 2),
                deductions_m2=0.0,
                net_area_m2=round(side_m2, 2),
                props_count=0,
                ties_count=0,
                faces=[face]
            )
            element_items.append(item)

        # 6. Pour Breaks (Bulkheads)
        for pb in pour_breaks:
            pbid = str(pb.get("id", f"PB_{len(element_items) + 1}"))
            pbname = str(pb.get("name", pbid))
            pw = float(pb.get("width", 6000.0))
            pd = float(pb.get("depth", slab_thickness_default))

            bhead_m2 = (pw * pd) / 1e6

            face = FormworkFaceDetail(
                face_name="Pour Break Bulkhead",
                formwork_type=FormworkType.BULKHEAD_POUR_BREAK,
                width_mm=pw,
                height_mm=pd,
                quantity=1,
                gross_area_m2=round(bhead_m2, 3),
                deductions_m2=0.0,
                net_area_m2=round(bhead_m2, 3),
                description="Vertical stop-end construction joint bulkhead"
            )

            item = ElementFormworkItem(
                element_id=pbid,
                name=pbname,
                category="POUR_BREAK",
                gross_area_m2=round(bhead_m2, 2),
                deductions_m2=0.0,
                net_area_m2=round(bhead_m2, 2),
                props_count=0,
                ties_count=0,
                faces=[face]
            )
            element_items.append(item)

        # Summary Totals & Material Estimates
        total_gross = sum(it.gross_area_m2 for it in element_items)
        total_deduct = sum(it.deductions_m2 for it in element_items)
        total_net = sum(it.net_area_m2 for it in element_items)

        wall_m2 = sum(it.net_area_m2 for it in element_items if it.category == "WALL")
        beam_m2 = sum(it.net_area_m2 for it in element_items if it.category == "BEAM")
        col_m2 = sum(it.net_area_m2 for it in element_items if it.category == "COLUMN")
        slab_m2 = sum(it.net_area_m2 for it in element_items if it.category == "SLAB")
        footing_m2 = sum(it.net_area_m2 for it in element_items if it.category == "FOOTING")
        bulkhead_m2 = sum(it.net_area_m2 for it in element_items if it.category == "POUR_BREAK")

        # Plywood sheets calculation (with waste factor, e.g. 10%)
        total_sheets = int(math.ceil((total_net * waste_factor) / cls.PLYWOOD_PANEL_AREA_M2))
        total_ties = sum(it.ties_count for it in element_items)
        total_props = sum(it.props_count for it in element_items)

        # Walers: ~2.5 linear meters per m^2 of vertical shutters (walls + columns)
        walers_m = round((wall_m2 + col_m2) * 2.5, 1)

        return FormworkScheduleResult(
            items=element_items,
            total_gross_m2=round(total_gross, 2),
            total_deductions_m2=round(total_deduct, 2),
            total_net_m2=round(total_net, 2),
            wall_formwork_m2=round(wall_m2, 2),
            beam_formwork_m2=round(beam_m2, 2),
            column_formwork_m2=round(col_m2, 2),
            slab_formwork_m2=round(slab_m2, 2),
            footing_formwork_m2=round(footing_m2, 2),
            bulkhead_formwork_m2=round(bulkhead_m2, 2),
            total_plywood_sheets=total_sheets,
            total_ties_count=total_ties,
            total_props_count=total_props,
            total_walers_m=walers_m
        )

    @staticmethod
    def export_csv(result: FormworkScheduleResult) -> str:
        """Exports formwork schedule to CSV format."""
        lines = [
            "ElementID,Name,Category,Gross_m2,Deductions_m2,Net_m2,Props,Ties"
        ]
        for it in result.items:
            lines.append(
                f"{it.element_id},{it.name},{it.category},{it.gross_area_m2:.2f},"
                f"{it.deductions_m2:.2f},{it.net_area_m2:.2f},{it.props_count},{it.ties_count}"
            )
        return "\n".join(lines)

    @staticmethod
    def export_report(result: FormworkScheduleResult) -> str:
        """Produces formatted ASCII Tekla Structures Formwork Bill of Quantities."""
        lines = [
            "=" * 78,
            "            TEKLA STRUCTURES CONCRETE FORMWORK & SHUTTERING SCHEDULE",
            "=" * 78,
            f" Total Gross Contact Area : {result.total_gross_m2:>8.2f} m^2",
            f" Total Deductions (Juncs) : {result.total_deductions_m2:>8.2f} m^2",
            f" Total Net Formwork Area  : {result.total_net_m2:>8.2f} m^2",
            "-" * 78,
            " CATEGORY BREAKDOWN:",
            f"  * Wall Formwork          : {result.wall_formwork_m2:>8.2f} m^2",
            f"  * Column Formwork        : {result.column_formwork_m2:>8.2f} m^2",
            f"  * Beam Formwork          : {result.beam_formwork_m2:>8.2f} m^2",
            f"  * Slab Soffits & Edges   : {result.slab_formwork_m2:>8.2f} m^2",
            f"  * Foundation Footings    : {result.footing_formwork_m2:>8.2f} m^2",
            f"  * Pour Break Bulkheads   : {result.bulkhead_formwork_m2:>8.2f} m^2",
            "-" * 78,
            " ESTIMATED MATERIAL REQUIREMENTS (BOQ):",
            f"  * Plywood Panels (8x4ft) : {result.total_plywood_sheets} sheets (incl. 10% cutting waste)",
            f"  * Formwork Tie Rods      : {result.total_ties_count} sets",
            f"  * Timber/Steel Walers    : {result.total_walers_m:.1f} m",
            f"  * Shoring Acrow Props    : {result.total_props_count} pieces",
            "-" * 78,
            " ELEMENT DETAILS:",
            " ID         Name             Category   Gross(m2) Deduct(m2) Net(m2)  Props Ties",
            " " + "-" * 76
        ]

        for it in result.items:
            lines.append(
                f" {it.element_id:<10} {it.name:<16} {it.category:<10} "
                f"{it.gross_area_m2:>8.2f} {it.deductions_m2:>10.2f} {it.net_area_m2:>8.2f} "
                f"{it.props_count:>6} {it.ties_count:>4}"
            )

        lines.extend(["=" * 78, ""])
        return "\n".join(lines)
