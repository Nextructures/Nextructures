"""
Automated Plate Nesting & Cutting Optimization Engine for Structural Steel Fabrication.
Provides 2D Maximal Rectangles Best-Fit Decreasing (MaxRects-BFD) bin packing,
kerf compensation, grain/rotation rules, model extraction, and DXF/SVG CNC export.
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Any, Optional
import math


@dataclass
class PlatePart:
    """A structural steel plate part ready for nesting."""
    id: str
    mark: str
    width: float           # mm (local X dimension)
    length: float          # mm (local Y dimension)
    thickness: float       # mm
    material: str = "S355"
    quantity: int = 1
    allow_rotation: bool = True
    polygon_vertices: Optional[List[Tuple[float, float]]] = None
    phase: int = 1

    @property
    def area_mm2(self) -> float:
        if self.polygon_vertices and len(self.polygon_vertices) >= 3:
            # Shoelace formula for polygonal plates (e.g. gusset plates)
            pts = self.polygon_vertices
            n = len(pts)
            a = 0.0
            for i in range(n):
                j = (i + 1) % n
                a += pts[i][0] * pts[j][1] - pts[j][0] * pts[i][1]
            return abs(a) * 0.5
        return self.width * self.length

    @property
    def weight_kg(self) -> float:
        # Density of structural steel: 7850 kg/m^3
        return (self.area_mm2 * self.thickness * 7850.0) / 1e9

    @property
    def perimeter_mm(self) -> float:
        if self.polygon_vertices and len(self.polygon_vertices) >= 3:
            pts = self.polygon_vertices
            p = 0.0
            for i in range(len(pts)):
                j = (i + 1) % len(pts)
                dx = pts[j][0] - pts[i][0]
                dy = pts[j][1] - pts[i][1]
                p += math.hypot(dx, dy)
            return p
        return 2.0 * (self.width + self.length)


@dataclass
class StockSheet:
    """Raw structural steel stock sheet."""
    sheet_id: str
    length: float          # mm (sheet X dimension, e.g. 6000.0)
    width: float           # mm (sheet Y dimension, e.g. 2000.0)
    thickness: float       # mm
    material: str = "S355"
    kerf_width: float = 3.0       # mm (plasma/laser/oxyfuel cutting beam kerf)
    edge_margin: float = 10.0     # mm (sheet edge safety border)

    @property
    def total_area_mm2(self) -> float:
        return self.length * self.width

    @property
    def total_weight_kg(self) -> float:
        return (self.total_area_mm2 * self.thickness * 7850.0) / 1e9


@dataclass
class NestedPart:
    """A plate part placed at a specific coordinate on a stock sheet."""
    part_id: str
    mark: str
    sheet_id: str
    x: float               # Bottom-left X coordinate on sheet (mm)
    y: float               # Bottom-left Y coordinate on sheet (mm)
    placed_width: float    # Placed dimension along sheet X
    placed_length: float   # Placed dimension along sheet Y
    rotated: bool          # True if rotated 90 degrees
    polygon: List[Tuple[float, float]]
    area_mm2: float
    weight_kg: float
    thickness: float
    material: str


@dataclass
class SheetNestingResult:
    """Nesting results and utilization metrics for a single stock sheet."""
    sheet: StockSheet
    nested_parts: List[NestedPart] = field(default_factory=list)
    utilized_area_mm2: float = 0.0
    total_area_mm2: float = 0.0
    scrap_area_mm2: float = 0.0
    utilization_pct: float = 0.0
    total_cutting_length_mm: float = 0.0
    total_weight_kg: float = 0.0
    scrap_weight_kg: float = 0.0
    pierces_count: int = 0
    est_cut_time_min: float = 0.0


@dataclass
class NestingJobResult:
    """Complete result for an automated nesting job across multiple stock sheets."""
    sheets: List[SheetNestingResult] = field(default_factory=list)
    unplaced_parts: List[PlatePart] = field(default_factory=list)
    total_parts_nested: int = 0
    overall_utilization_pct: float = 0.0
    total_raw_weight_kg: float = 0.0
    total_nested_weight_kg: float = 0.0
    total_scrap_weight_kg: float = 0.0
    total_cut_length_m: float = 0.0
    total_cutting_time_min: float = 0.0


class PlateNestingEngine:
    """
    Maximal Rectangles 2D Bin Packing Engine for Structural Steel Fabrication.
    Packs rectangular and polygonal plates into raw steel stock sheets with kerf allowances.
    """

    STANDARD_STOCK_SIZES = [
        (6000.0, 2000.0, "6000 x 2000 mm (Standard Euro Plate)"),
        (6000.0, 2500.0, "6000 x 2500 mm (Wide Sheet)"),
        (12000.0, 2500.0, "12000 x 2500 mm (Heavy Long Bed)"),
        (3000.0, 1500.0, "3000 x 1500 mm (Medium Format)"),
        (2000.0, 1000.0, "2000 x 1000 mm (Small Format)"),
    ]

    @staticmethod
    def pack_parts_into_sheets(
        parts: List[PlatePart],
        stock_sheets: Optional[List[StockSheet]] = None,
        default_stock_size: Tuple[float, float] = (6000.0, 2000.0),
        kerf_width: float = 3.0,
        edge_margin: float = 10.0,
        allow_rotation: bool = True,
        material: str = "S355",
        thickness: float = 16.0,
        cut_speed_mm_min: float = 1500.0,
        pierce_time_sec: float = 2.5
    ) -> NestingJobResult:
        """
        Executes Maximal Rectangles Best-Fit Decreasing (MaxRects-BFD) nesting.
        """
        # Expand multi-quantity parts into individual items
        items_to_pack: List[Dict[str, Any]] = []
        for p in parts:
            qty = max(1, p.quantity)
            for idx in range(qty):
                part_unit_id = f"{p.id}_{idx + 1}" if qty > 1 else p.id
                items_to_pack.append({
                    "unit_id": part_unit_id,
                    "parent_part": p,
                    "width": p.width,
                    "length": p.length,
                    "area": p.area_mm2,
                    "weight": p.weight_kg,
                    "allow_rotation": p.allow_rotation and allow_rotation
                })

        # Sort items descending by Area, then Max dimension (Best-Fit Decreasing heuristic)
        items_to_pack.sort(key=lambda it: (it["area"], max(it["width"], it["length"])), reverse=True)

        sheet_results: List[SheetNestingResult] = []
        unplaced: List[PlatePart] = []

        sheet_counter = 0

        # Helper to create a new stock sheet
        def create_new_sheet() -> Tuple[StockSheet, List[List[float]]]:
            nonlocal sheet_counter
            sheet_counter += 1
            if stock_sheets and len(stock_sheets) >= sheet_counter:
                sh = stock_sheets[sheet_counter - 1]
            else:
                sh = StockSheet(
                    sheet_id=f"SH-{sheet_counter:02d}",
                    length=default_stock_size[0],
                    width=default_stock_size[1],
                    thickness=thickness,
                    material=material,
                    kerf_width=kerf_width,
                    edge_margin=edge_margin
                )
            # Initial free rectangle [x, y, w, h] inside margins
            free_rects = [[
                sh.edge_margin,
                sh.edge_margin,
                sh.length - 2.0 * sh.edge_margin,
                sh.width - 2.0 * sh.edge_margin
            ]]
            return sh, free_rects

        # Active sheets list: each element is (StockSheet, List[free_rects], List[NestedPart])
        open_sheets: List[Tuple[StockSheet, List[List[float]], List[NestedPart]]] = []

        for item in items_to_pack:
            w = item["width"]
            l = item["length"]
            rot_allowed = item["allow_rotation"]

            placed = False

            # Search existing open sheets first
            for sh, free_rects, nested_list in open_sheets:
                best_fit = PlateNestingEngine._find_best_rect(free_rects, w, l, rot_allowed, kerf_width)
                if best_fit is not None:
                    # Place into this sheet
                    rx, ry, placed_w, placed_l, is_rotated = best_fit
                    PlateNestingEngine._place_rect(free_rects, rx, ry, placed_w, placed_l, kerf_width)
                    nested_obj = PlateNestingEngine._make_nested_part(
                        item, sh.sheet_id, rx, ry, placed_w, placed_l, is_rotated, sh.thickness, sh.material
                    )
                    nested_list.append(nested_obj)
                    placed = True
                    break

            if not placed:
                # Open a new sheet
                new_sh, new_free = create_new_sheet()
                best_fit = PlateNestingEngine._find_best_rect(new_free, w, l, rot_allowed, kerf_width)
                if best_fit is not None:
                    rx, ry, placed_w, placed_l, is_rotated = best_fit
                    PlateNestingEngine._place_rect(new_free, rx, ry, placed_w, placed_l, kerf_width)
                    nested_obj = PlateNestingEngine._make_nested_part(
                        item, new_sh.sheet_id, rx, ry, placed_w, placed_l, is_rotated, new_sh.thickness, new_sh.material
                    )
                    open_sheets.append((new_sh, new_free, [nested_obj]))
                    placed = True
                else:
                    # Part cannot even fit on an empty stock sheet!
                    unplaced.append(item["parent_part"])

        # Compute summary metrics for each sheet
        total_nested_count = 0
        sum_raw_weight = 0.0
        sum_nested_weight = 0.0
        sum_scrap_weight = 0.0
        sum_cut_length_mm = 0.0
        sum_pierces = 0.0
        sum_cut_time_min = 0.0
        sum_utilized_area = 0.0
        sum_total_sheet_area = 0.0

        for sh, free_rects, nested_list in open_sheets:
            total_sheet_area = sh.total_area_mm2
            utilized_area = sum(np.area_mm2 for np in nested_list)
            scrap_area = max(0.0, total_sheet_area - utilized_area)
            util_pct = (utilized_area / total_sheet_area * 100.0) if total_sheet_area > 0 else 0.0

            sheet_weight = sh.total_weight_kg
            nested_weight = sum(np.weight_kg for np in nested_list)
            scrap_weight = max(0.0, sheet_weight - nested_weight)

            # Cutting perimeter & piercing
            cut_len_mm = sum(2.0 * (np.placed_width + np.placed_length) for np in nested_list)
            pierces = len(nested_list)
            cut_time_min = (cut_len_mm / cut_speed_mm_min) + ((pierces * pierce_time_sec) / 60.0)

            res = SheetNestingResult(
                sheet=sh,
                nested_parts=nested_list,
                utilized_area_mm2=utilized_area,
                total_area_mm2=total_sheet_area,
                scrap_area_mm2=scrap_area,
                utilization_pct=round(util_pct, 2),
                total_cutting_length_mm=round(cut_len_mm, 1),
                total_weight_kg=round(nested_weight, 2),
                scrap_weight_kg=round(scrap_weight, 2),
                pierces_count=pierces,
                est_cut_time_min=round(cut_time_min, 2)
            )
            sheet_results.append(res)

            total_nested_count += len(nested_list)
            sum_raw_weight += sheet_weight
            sum_nested_weight += nested_weight
            sum_scrap_weight += scrap_weight
            sum_cut_length_mm += cut_len_mm
            sum_pierces += pierces
            sum_cut_time_min += cut_time_min
            sum_utilized_area += utilized_area
            sum_total_sheet_area += total_sheet_area

        overall_util = (sum_utilized_area / sum_total_sheet_area * 100.0) if sum_total_sheet_area > 0 else 0.0

        return NestingJobResult(
            sheets=sheet_results,
            unplaced_parts=unplaced,
            total_parts_nested=total_nested_count,
            overall_utilization_pct=round(overall_util, 2),
            total_raw_weight_kg=round(sum_raw_weight, 2),
            total_nested_weight_kg=round(sum_nested_weight, 2),
            total_scrap_weight_kg=round(sum_scrap_weight, 2),
            total_cut_length_m=round(sum_cut_length_mm / 1000.0, 2),
            total_cutting_time_min=round(sum_cut_time_min, 2)
        )

    @staticmethod
    def _find_best_rect(
        free_rects: List[List[float]],
        part_w: float,
        part_l: float,
        allow_rot: bool,
        kerf: float
    ) -> Optional[Tuple[float, float, float, float, bool]]:
        """
        Finds the Best Short Side Fit (BSSF) among free rectangles.
        Returns: (x, y, placed_w, placed_l, rotated) or None.
        """
        best_bssf = float('inf')
        best_cand = None

        orientations = [(part_w, part_l, False)]
        if allow_rot and abs(part_w - part_l) > 1e-3:
            orientations.append((part_l, part_w, True))

        for pw, pl, is_rot in orientations:
            eff_w = pw + kerf
            eff_l = pl + kerf
            for fr in free_rects:
                fx, fy, fw, fh = fr
                if fw >= eff_w - 1e-4 and fh >= eff_l - 1e-4:
                    rem_w = fw - eff_w
                    rem_l = fh - eff_l
                    short_side_fit = min(rem_w, rem_l)
                    if short_side_fit < best_bssf:
                        best_bssf = short_side_fit
                        best_cand = (fx, fy, pw, pl, is_rot)

        return best_cand

    @staticmethod
    def _place_rect(
        free_rects: List[List[float]],
        x: float,
        y: float,
        w: float,
        h: float,
        kerf: float
    ) -> None:
        """
        Splits intersecting free rectangles around newly placed part [x, y, w + kerf, h + kerf].
        """
        occupied_w = w + kerf
        occupied_h = h + kerf
        ox2 = x + occupied_w
        oy2 = y + occupied_h

        new_rects: List[List[float]] = []
        for fr in free_rects:
            fx, fy, fw, fh = fr
            fx2 = fx + fw
            fy2 = fy + fh

            # Check if fr overlaps with placed occupied rect
            if not (fx2 <= x or fx >= ox2 or fy2 <= y or fy >= oy2):
                # Split fr into up to 4 sub-rectangles outside the occupied box
                if x > fx and x < fx2:
                    new_rects.append([fx, fy, x - fx, fh])
                if ox2 < fx2 and ox2 > fx:
                    new_rects.append([ox2, fy, fx2 - ox2, fh])
                if y > fy and y < fy2:
                    new_rects.append([fx, fy, fw, y - fy])
                if oy2 < fy2 and oy2 > fy:
                    new_rects.append([fx, oy2, fw, fy2 - oy2])
            else:
                new_rects.append(fr)

        # Filter out invalid, tiny, or fully contained redundant rectangles
        pruned: List[List[float]] = []
        for r in new_rects:
            if r[2] > 5.0 and r[3] > 5.0:  # ignore rectangles narrower than 5mm
                # Check if r is completely contained inside another rectangle in new_rects
                contained = False
                for other in new_rects:
                    if r is not other:
                        if (r[0] >= other[0] - 1e-4 and
                            r[1] >= other[1] - 1e-4 and
                            r[0] + r[2] <= other[0] + other[2] + 1e-4 and
                            r[1] + r[3] <= other[1] + other[3] + 1e-4):
                            contained = True
                            break
                if not contained:
                    pruned.append(r)

        free_rects.clear()
        free_rects.extend(pruned)

    @staticmethod
    def _make_nested_part(
        item: Dict[str, Any],
        sheet_id: str,
        x: float,
        y: float,
        pw: float,
        pl: float,
        is_rot: bool,
        thk: float,
        mat: str
    ) -> NestedPart:
        """Constructs a placed NestedPart with polygon boundary."""
        parent_part: PlatePart = item["parent_part"]
        # Generate placed 2D polygon vertices
        if parent_part.polygon_vertices and len(parent_part.polygon_vertices) >= 3:
            raw_pts = parent_part.polygon_vertices
            transformed_pts = []
            for px, py in raw_pts:
                if is_rot:
                    # 90 deg rotation around local origin: (px, py) -> (-py, px) then shifted
                    tx = x + py
                    ty = y + px
                else:
                    tx = x + px
                    ty = y + py
                transformed_pts.append((tx, ty))
        else:
            transformed_pts = [
                (x, y),
                (x + pw, y),
                (x + pw, y + pl),
                (x, y + pl)
            ]

        return NestedPart(
            part_id=item["unit_id"],
            mark=parent_part.mark,
            sheet_id=sheet_id,
            x=round(x, 2),
            y=round(y, 2),
            placed_width=round(pw, 2),
            placed_length=round(pl, 2),
            rotated=is_rot,
            polygon=transformed_pts,
            area_mm2=item["area"],
            weight_kg=round(item["weight"], 2),
            thickness=thk,
            material=mat
        )

    @staticmethod
    def extract_plates_from_scene(scene_objects: List[Dict[str, Any]]) -> List[PlatePart]:
        """
        Extracts all plate components (base plates, stiffeners, gussets, end plates, fittings)
        from the active 3D model scene.
        """
        extracted: List[PlatePart] = []
        plate_types = {
            "PLATE", "STIFFENER", "GUSSET_PLATE", "BASE_PLATE", "END_PLATE",
            "SHEAR_TAB", "SPLICE_PLATE", "FITTING", "COVER_PLATE", "CLIP_ANGLE"
        }

        for idx, obj in enumerate(scene_objects):
            otype = str(obj.get("type", "")).upper()
            is_plate = otype in plate_types or "PLATE" in otype or "STIFFENER" in otype

            if is_plate:
                pid = str(obj.get("id", f"PL_{idx + 1}"))
                mark = str(obj.get("name", obj.get("mark", f"P{idx + 1}")))
                thk = float(obj.get("thickness", obj.get("tf", obj.get("t", 16.0))))
                mat = str(obj.get("material", "S355"))

                # Determine dimensions
                w = float(obj.get("width", obj.get("b", obj.get("b_p", 250.0))))
                l = float(obj.get("length", obj.get("h", obj.get("h_p", 350.0))))
                if w <= 0:
                    w = 200.0
                if l <= 0:
                    l = 300.0

                poly = obj.get("polygon_vertices") or obj.get("boundary_points")

                part = PlatePart(
                    id=pid,
                    mark=mark,
                    width=w,
                    length=l,
                    thickness=thk,
                    material=mat,
                    quantity=1,
                    allow_rotation=True,
                    polygon_vertices=poly,
                    phase=int(obj.get("phase", 1))
                )
                extracted.append(part)

        return extracted

    @staticmethod
    def export_dxf(result: NestingJobResult) -> str:
        """Generates standard DXF R12 ASCII content for CNC cutting tables."""
        lines = [
            "0", "SECTION",
            "2", "HEADER",
            "0", "ENDSEC",
            "0", "SECTION",
            "2", "TABLES",
            "0", "ENDSEC",
            "0", "SECTION",
            "2", "ENTITIES"
        ]

        sheet_x_offset = 0.0
        for sheet_idx, sres in enumerate(result.sheets):
            sh = sres.sheet
            sx = sheet_x_offset

            # Outer sheet boundary (Layer: SHEET_BORDER, Color: Red 1)
            lines.extend([
                "0", "POLYLINE", "8", "SHEET_BORDER", "62", "1", "66", "1", "70", "1",
                "0", "VERTEX", "8", "SHEET_BORDER", "10", str(sx), "20", "0.0", "30", "0.0",
                "0", "VERTEX", "8", "SHEET_BORDER", "10", str(sx + sh.length), "20", "0.0", "30", "0.0",
                "0", "VERTEX", "8", "SHEET_BORDER", "10", str(sx + sh.length), "20", str(sh.width), "30", "0.0",
                "0", "VERTEX", "8", "SHEET_BORDER", "10", str(sx), "20", str(sh.width), "30", "0.0",
                "0", "SEQEND"
            ])

            # Nested parts contours (Layer: PART_CUT, Color: Cyan 4)
            for np in sres.nested_parts:
                pts = np.polygon
                lines.extend([
                    "0", "POLYLINE", "8", "PART_CUT", "62", "4", "66", "1", "70", "1"
                ])
                for px, py in pts:
                    lines.extend([
                        "0", "VERTEX", "8", "PART_CUT",
                        "10", str(sx + px), "20", str(py), "30", "0.0"
                    ])
                lines.extend(["0", "SEQEND"])

                # Part Mark text label (Layer: PART_TEXT, Color: Yellow 2)
                cx = sx + np.x + np.placed_width * 0.5
                cy = np.y + np.placed_length * 0.5
                lines.extend([
                    "0", "TEXT", "8", "PART_TEXT", "62", "2",
                    "10", str(cx - 20.0), "20", str(cy), "30", "0.0",
                    "40", "25.0",   # Text height
                    "1", np.mark
                ])

            sheet_x_offset += sh.length + 500.0  # Spacing between sheets in CAD

        lines.extend([
            "0", "ENDSEC",
            "0", "EOF"
        ])
        return "\n".join(lines)

    @staticmethod
    def export_svg(result: NestingJobResult, sheet_index: int = 0) -> str:
        """Generates clean SVG vector graphics for web/UI viewing."""
        if not result.sheets or sheet_index >= len(result.sheets):
            return "<svg width='400' height='200'><text x='20' y='50' fill='white'>No sheets nested.</text></svg>"

        sres = result.sheets[sheet_index]
        sh = sres.sheet

        scale = 1000.0 / sh.length
        svg_w = 1050
        svg_h = int(sh.width * scale) + 80

        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" '
            f'viewBox="0 0 {sh.length + 40} {sh.width + 60}" style="background-color: #1e1e1e;">',
            f'<text x="20" y="30" fill="#00bfff" font-family="Segoe UI, sans-serif" font-size="28" font-weight="bold">'
            f'Sheet {sh.sheet_id} [{sh.length:.0f} x {sh.width:.0f} mm] - Util: {sres.utilization_pct}% - Parts: {len(sres.nested_parts)}</text>',
            f'<g transform="translate(20, 50)">',
            # Sheet background & border
            f'<rect x="0" y="0" width="{sh.length}" height="{sh.width}" fill="#252526" stroke="#4ec9b0" stroke-width="4"/>'
        ]

        # Draw nested parts
        colors = ["#388bfd", "#2ea043", "#d29922", "#db61a2", "#a371f7", "#3fb950"]
        for idx, np in enumerate(sres.nested_parts):
            col = colors[idx % len(colors)]
            pts_str = " ".join(f"{x},{sh.width - y}" for x, y in np.polygon)
            svg_parts.append(
                f'<polygon points="{pts_str}" fill="{col}" fill-opacity="0.6" stroke="#ffffff" stroke-width="2"/>'
            )
            # Text mark
            cx = np.x + np.placed_width * 0.5
            cy = sh.width - (np.y + np.placed_length * 0.5)
            svg_parts.append(
                f'<text x="{cx}" y="{cy}" fill="#ffffff" font-family="Segoe UI, sans-serif" '
                f'font-size="22" font-weight="bold" text-anchor="middle" dominant-baseline="middle">{np.mark}</text>'
            )

        svg_parts.append('</g></svg>')
        return "\n".join(svg_parts)

    @staticmethod
    def export_nesting_report(result: NestingJobResult) -> str:
        """Produces a formatted ASCII fabrication report for production management."""
        lines = [
            "=" * 78,
            "               TEKLA STRUCTURES PLATE NESTING OPTIMIZATION REPORT",
            "=" * 78,
            f" Total Sheets Used    : {len(result.sheets)}",
            f" Total Parts Nested   : {result.total_parts_nested}",
            f" Overall Utilization  : {result.overall_utilization_pct:.1f} %",
            f" Total Raw Stock Wt   : {result.total_raw_weight_kg:.1f} kg",
            f" Finished Plates Wt   : {result.total_nested_weight_kg:.1f} kg",
            f" Total Scrap Steel Wt : {result.total_scrap_weight_kg:.1f} kg",
            f" Total Cutting Length : {result.total_cut_length_m:.2f} m",
            f" Est CNC Cutting Time : {result.total_cutting_time_min:.1f} min",
            "-" * 78,
            " SHEET BREAKDOWN:",
            "-" * 78,
            " Sheet ID   Dimensions (mm)    Parts  Util %   Net Wt (kg)  Scrap (kg) Cut Len(m)",
            " " + "-" * 76
        ]

        for sres in result.sheets:
            sh = sres.sheet
            dim_str = f"{sh.length:.0f}x{sh.width:.0f}x{sh.thickness:.0f}"
            lines.append(
                f" {sh.sheet_id:<10} {dim_str:<18} {len(sres.nested_parts):<6} "
                f"{sres.utilization_pct:>6.1f}% {sres.total_weight_kg:>11.1f} "
                f"{sres.scrap_weight_kg:>11.1f} {sres.total_cutting_length_mm/1000.0:>9.2f}"
            )

        if result.unplaced_parts:
            lines.extend([
                "-" * 78,
                f" WARNING: {len(result.unplaced_parts)} PART(S) EXCEED STOCK SHEET DIMENSIONS:",
                "-" * 78
            ])
            for up in result.unplaced_parts:
                lines.append(f"  * Part {up.mark} ({up.width:.0f} x {up.length:.0f} mm)")

        lines.extend(["=" * 78, ""])
        return "\n".join(lines)
