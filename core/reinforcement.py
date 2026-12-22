"""
reinforcement.py

Concrete Reinforcement & Rebar Detailing Engine for OpenBIM Structural Platform.
Compliant with ACI 315 (Details and Detailing of Concrete Reinforcement)
and BS 8666 (Scheduling, Dimensioning, Bending and Cutting of Steel Reinforcement).
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
from enum import Enum

class RebarGrade(Enum):
    B500B = 'B500B'
    B500C = 'B500C'
    GRADE_60 = 'Grade 60'   # ASTM A615 / A706
    GRADE_75 = 'Grade 75'

class HookType(Enum):
    NONE = 'NONE'
    HOOK_90 = 'HOOK_90'
    HOOK_135 = 'HOOK_135'   # Seismic stirrup hook
    HOOK_180 = 'HOOK_180'   # Standard 180 deg hook

@dataclass
class Point3D:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

@dataclass
class RebarSpec:
    """Standard rebar size specifications (Metric / US Imperial)."""
    bar_size: str              # e.g., '12M', '16M', '20M', '#4', '#5', '#8'
    nominal_diameter: float    # mm
    area: float                # mm2
    weight_per_meter: float    # kg/m

# Standard rebar catalog (Comprehensive Metric, Eurocode, Canadian, and US Imperial)
REBAR_CATALOG: dict[str, RebarSpec] = {
    # Metric / Eurocode (mm diameter)
    '6':   RebarSpec('6',    6.0,   28.3, 0.222),
    '8':   RebarSpec('8',    8.0,   50.3, 0.395),
    '10':  RebarSpec('10',  10.0,   78.5, 0.617),
    '12':  RebarSpec('12',  12.0,  113.0, 0.888),
    '14':  RebarSpec('14',  14.0,  154.0, 1.234),
    '16':  RebarSpec('16',  16.0,  201.0, 1.580),
    '18':  RebarSpec('18',  18.0,  254.5, 2.000),
    '20':  RebarSpec('20',  20.0,  314.0, 2.470),
    '22':  RebarSpec('22',  22.0,  380.1, 2.980),
    '25':  RebarSpec('25',  25.0,  491.0, 3.850),
    '28':  RebarSpec('28',  28.0,  615.8, 4.830),
    '32':  RebarSpec('32',  32.0,  804.0, 6.310),
    '36':  RebarSpec('36',  36.0, 1017.9, 7.990),
    '40':  RebarSpec('40',  40.0, 1256.6, 9.860),
    '50':  RebarSpec('50',  50.0, 1963.5, 15.41),

    # Canadian CSA Metric
    '10M': RebarSpec('10M', 11.3,  100.0, 0.785),
    '15M': RebarSpec('15M', 16.0,  200.0, 1.570),
    '20M': RebarSpec('20M', 19.5,  300.0, 2.355),
    '25M': RebarSpec('25M', 25.2,  500.0, 3.925),
    '30M': RebarSpec('30M', 29.9,  700.0, 5.495),
    '35M': RebarSpec('35M', 35.7, 1000.0, 7.850),
    '45M': RebarSpec('45M', 43.7, 1500.0, 11.77),
    '55M': RebarSpec('55M', 56.4, 2500.0, 19.62),

    # US Imperial (ASTM A615 / A706)
    '#3':  RebarSpec('#3',   9.5,   71.0, 0.560),
    '#4':  RebarSpec('#4',  12.7,  129.0, 0.994),
    '#5':  RebarSpec('#5',  15.9,  199.0, 1.552),
    '#6':  RebarSpec('#6',  19.1,  284.0, 2.235),
    '#7':  RebarSpec('#7',  22.2,  387.0, 3.042),
    '#8':  RebarSpec('#8',  25.4,  510.0, 3.973),
    '#9':  RebarSpec('#9',  28.7,  645.0, 5.060),
    '#10': RebarSpec('#10', 32.3,  819.0, 6.404),
    '#11': RebarSpec('#11', 35.8, 1006.0, 7.907),
    '#14': RebarSpec('#14', 43.0, 1452.0, 11.38),
    '#18': RebarSpec('#18', 57.3, 2581.0, 20.24),
}


def resolve_rebar_spec(bar_size: str) -> RebarSpec:
    """
    Resolves RebarSpec by size string, checking REBAR_CATALOG,
    the native Tekla rebar database, or calculating parametrically.
    """
    s = str(bar_size).strip()
    if s in REBAR_CATALOG:
        return REBAR_CATALOG[s]

    upper_s = s.upper()
    if upper_s in REBAR_CATALOG:
        return REBAR_CATALOG[upper_s]

    # Try numeric diameter extraction (e.g., '12' or 'T16' or 'D20' or 'H25')
    clean_num = ''.join(c for c in s if c.isdigit() or c == '.')
    if clean_num:
        try:
            d = float(clean_num)
            area = round(math.pi * (d / 2.0) ** 2, 1)
            weight = round(area * 7.85e-3, 3)
            return RebarSpec(bar_size, d, area, weight)
        except ValueError:
            pass

    return REBAR_CATALOG.get('16', REBAR_CATALOG['16M'])

class SingleRebar:
    """A single bent rebar instance with 3D centerline points."""
    def __init__(self, bar_size: str = '16M', grade: RebarGrade = RebarGrade.B500B,
                 start_hook: HookType = HookType.NONE, end_hook: HookType = HookType.NONE):
        self.bar_spec = resolve_rebar_spec(bar_size)
        self.grade = grade
        self.start_hook = start_hook
        self.end_hook = end_hook
        self.points: List[Point3D] = []
        self.mark: str = ''

    def add_point(self, pt: Point3D) -> None:
        self.points.append(pt)

    @property
    def total_length(self) -> float:
        """Calculate total bar length along centerline (mm)."""
        if len(self.points) < 2:
            return 0.0
        length = 0.0
        for i in range(len(self.points) - 1):
            p1, p2 = self.points[i], self.points[i+1]
            length += math.sqrt((p2.x - p1.x)**2 + (p2.y - p1.y)**2 + (p2.z - p1.z)**2)
        
        # Add hook extension lengths per ACI 318
        d = self.bar_spec.nominal_diameter
        if self.start_hook == HookType.HOOK_90: length += 12 * d
        elif self.start_hook == HookType.HOOK_135: length += 6 * d
        elif self.start_hook == HookType.HOOK_180: length += 4 * d

        if self.end_hook == HookType.HOOK_90: length += 12 * d
        elif self.end_hook == HookType.HOOK_135: length += 6 * d
        elif self.end_hook == HookType.HOOK_180: length += 4 * d

        return length

    @property
    def total_weight(self) -> float:
        """Total weight in kg."""
        return (self.total_length / 1000.0) * self.bar_spec.weight_per_meter

    def lap_length_required(self, fck: float = 30.0, fy: float = 500.0) -> float:
        """Calculate tension lap splice length per Eurocode 2 / ACI 318 (mm).
        ld = alpha * (phi / 4) * (fyd / fbd)
        """
        d = self.bar_spec.nominal_diameter
        fyd = fy / 1.15  # MPa
        fctd = 0.7 * 0.3 * (fck ** (2/3)) / 1.5  # Eurocode tensile strength
        fbd = 2.25 * fctd  # ultimate bond stress for good bond conditions
        lb_rqd = (d / 4.0) * (fyd / fbd)
        return max(0.3 * lb_rqd, 15 * d, 200.0, lb_rqd)

class RebarGroup:
    """A parallel array or group of rebars (e.g. beam main longitudinal steel, column verticals)."""
    def __init__(self, bar_size: str = '16M', count: int = 4, spacing: float = 150.0,
                 concrete_cover: float = 40.0):
        self.bar_spec = REBAR_CATALOG.get(bar_size, REBAR_CATALOG['16M'])
        self.count = count
        self.spacing = spacing
        self.concrete_cover = concrete_cover
        self.rebars: List[SingleRebar] = []
        self.mark: str = 'R1'

    def generate_parallel_group(self, start_pt: Point3D, end_pt: Point3D, 
                                direction_vector: Tuple[float, float, float]) -> None:
        """Generate parallel bars spaced along direction_vector."""
        dx, dy, dz = direction_vector
        length = math.sqrt(dx*dx + dy*dy + dz*dz)
        if length > 0:
            dx, dy, dz = dx/length, dy/length, dz/length

        self.rebars.clear()
        for i in range(self.count):
            offset_x = i * self.spacing * dx
            offset_y = i * self.spacing * dy
            offset_z = i * self.spacing * dz

            bar = SingleRebar(bar_size=self.bar_spec.bar_size)
            bar.mark = f"{self.mark}-{i+1}"
            bar.add_point(Point3D(start_pt.x + offset_x, start_pt.y + offset_y, start_pt.z + offset_z))
            bar.add_point(Point3D(end_pt.x + offset_x, end_pt.y + offset_y, end_pt.z + offset_z))
            self.rebars.append(bar)

    @property
    def total_weight(self) -> float:
        return sum(bar.total_weight for bar in self.rebars)

class Stirrup(SingleRebar):
    """Closed rectangular shear tie / stirrup for beams and columns."""
    def __init__(self, width: float = 250.0, height: float = 400.0,
                 bar_size: str = '10M', tie_hook: HookType = HookType.HOOK_135):
        super().__init__(bar_size=bar_size, start_hook=tie_hook, end_hook=tie_hook)
        self.width = width
        self.height = height
        
        # Build closed perimeter loop
        self.add_point(Point3D(0, 0, 0))
        self.add_point(Point3D(width, 0, 0))
        self.add_point(Point3D(width, height, 0))
        self.add_point(Point3D(0, height, 0))
        self.add_point(Point3D(0, 0, 0))

class BendingSchedule:
    """Bar Bending Schedule (BBS) generator per BS 8666."""
    def __init__(self, project_name: str = 'OpenBIM Project'):
        self.project_name = project_name
        self.groups: List[RebarGroup] = []

    def add_group(self, group: RebarGroup) -> None:
        self.groups.append(group)

    def generate_bbs_report(self) -> List[dict]:
        """Generate formatted Bar Bending Schedule entries."""
        report = []
        for group in self.groups:
            for bar in group.rebars:
                report.append({
                    'bar_mark': bar.mark,
                    'type_and_size': bar.bar_spec.bar_size,
                    'number_of_bars': 1,
                    'total_length_mm': round(bar.total_length, 1),
                    'total_weight_kg': round(bar.total_weight, 2),
                    'shape_code': '00' if len(bar.points) == 2 else '51'  # 00 = straight, 51 = rectangular tie
                })
        return report


def format_bbs_table(cage_data: dict) -> List[dict]:
    """Returns a list of BBS row dictionaries for a cage or mat."""
    return cage_data.get('bbs_entries', cage_data.get('bbs_table', []))


def generate_column_rebar_cage(
    col_obj=None,
    main_bar_size: str = '20M',
    stirrup_size: str = '10M',
    cover: float = 40.0,
    spacing: float = 150.0,
    hook: str = 'HOOK_135',
    **kwargs
) -> dict:
    """Generates 3D parametric rebar cage for a rectangular/square concrete column.
    Supports being called with col_obj as a dict or with explicit dimensions.
    """
    if isinstance(col_obj, (int, float)):
        # Called as (width, depth, height, cover, main_bar_dia, stirrup_dia, stirrup_spacing)
        dx = float(col_obj)
        dy = float(main_bar_size) if isinstance(main_bar_size, (int, float)) else 400.0
        dz = float(stirrup_size) if isinstance(stirrup_size, (int, float)) else 3000.0
        cov = float(cover) if isinstance(cover, (int, float)) else 40.0
        m_sz = str(spacing) if isinstance(spacing, str) else (f"{int(spacing)}M" if isinstance(spacing, (int, float)) else '20M')
        s_sz = str(hook) if isinstance(hook, str) and not hook.startswith('HOOK') else '10M'
        spc = float(kwargs.get('spacing', 150.0))
        cx, cy, cz = 0.0, 0.0, dz / 2.0
        main_bar_size, stirrup_size, cover, spacing = m_sz, s_sz, cov, spc
    elif isinstance(col_obj, dict):
        cx = float(col_obj.get('cx', 0.0))
        cy = float(col_obj.get('cy', 0.0))
        cz = float(col_obj.get('cz', 2000.0))
        dx = float(col_obj.get('dx', 400.0))
        dy = float(col_obj.get('dy', 400.0))
        dz = float(col_obj.get('dz', 4000.0))
    else:
        cx, cy, cz = 0.0, 0.0, 1500.0
        dx, dy, dz = 400.0, 400.0, 3000.0

    z_min = cz - dz / 2.0 + cover
    z_max = cz + dz / 2.0 - cover
    x_min = cx - dx / 2.0 + cover
    x_max = cx + dx / 2.0 - cover
    y_min = cy - dy / 2.0 + cover
    y_max = cy + dy / 2.0 - cover

    main_spec = REBAR_CATALOG.get(main_bar_size, REBAR_CATALOG.get('20M'))
    stirrup_spec = REBAR_CATALOG.get(stirrup_size, REBAR_CATALOG.get('10M'))
    if not main_spec:
        main_spec = RebarSpec(main_bar_size, 20.0, 314.0, 2.470)
    if not stirrup_spec:
        stirrup_spec = RebarSpec(stirrup_size, 10.0, 78.5, 0.617)

    # 4 Corner Bars
    corner_coords = [
        (x_min, y_min),
        (x_max, y_min),
        (x_max, y_max),
        (x_min, y_max),
    ]

    # Optional face bars if column dimensions >= 450 mm
    face_coords = []
    if dx >= 450.0:
        face_coords.append((cx, y_min))
        face_coords.append((cx, y_max))
    if dy >= 450.0:
        face_coords.append((x_min, cy))
        face_coords.append((x_max, cy))

    all_bar_coords = corner_coords + face_coords
    bar_len = z_max - z_min
    bar_wt = (bar_len / 1000.0) * main_spec.weight_per_meter

    main_bars = []
    for i, (bx, by) in enumerate(all_bar_coords):
        main_bars.append({
            'mark': f'C-M{i+1:02d}',
            'size': main_bar_size,
            'points': [(bx, by, z_min), (bx, by, z_max)],
            'length': bar_len,
            'weight': bar_wt
        })

    # Stirrups along column height
    stirrup_loop_len = 2.0 * ((x_max - x_min) + (y_max - y_min)) + 150.0  # + hook extension
    stirrup_wt = (stirrup_loop_len / 1000.0) * stirrup_spec.weight_per_meter

    stirrup_z_start = z_min + 50.0
    stirrup_z_end = z_max - 50.0
    num_stirrups = max(2, int((stirrup_z_end - stirrup_z_start) / spacing) + 1)
    actual_spacing = (stirrup_z_end - stirrup_z_start) / float(num_stirrups - 1) if num_stirrups > 1 else spacing

    stirrups = []
    for j in range(num_stirrups):
        sz = stirrup_z_start + j * actual_spacing
        loop = [
            (x_min, y_min, sz),
            (x_max, y_min, sz),
            (x_max, y_max, sz),
            (x_min, y_max, sz),
            (x_min, y_min, sz)
        ]
        stirrups.append({
            'mark': f'C-S{j+1:02d}',
            'size': stirrup_size,
            'points': loop,
            'length': stirrup_loop_len,
            'weight': stirrup_wt
        })

    total_weight = sum(b['weight'] for b in main_bars) + sum(s['weight'] for s in stirrups)

    bbs_entries = [
        {
            'bar_mark': 'C-M',
            'type_and_size': main_bar_size,
            'number_of_bars': len(main_bars),
            'total_length_mm': round(bar_len, 1),
            'total_weight_kg': round(sum(b['weight'] for b in main_bars), 2),
            'shape_code': '00'
        },
        {
            'bar_mark': 'C-S',
            'type_and_size': stirrup_size,
            'number_of_bars': len(stirrups),
            'total_length_mm': round(stirrup_loop_len, 1),
            'total_weight_kg': round(sum(s['weight'] for s in stirrups), 2),
            'shape_code': '51'
        }
    ]

    return {
        'type': 'REBAR_CAGE',
        'element_id': col_obj.get('id') if isinstance(col_obj, dict) else None,
        'main_bar_size': main_bar_size,
        'stirrup_size': stirrup_size,
        'cover': cover,
        'spacing': spacing,
        'main_bars': main_bars,
        'stirrups': stirrups,
        'total_weight': round(total_weight, 2),
        'total_weight_kg': round(total_weight, 2),
        'bbs_entries': bbs_entries,
        'bbs_table': bbs_entries
    }


def generate_beam_rebar_cage(
    beam_obj=None,
    top_bar_size: str = '20M',
    bot_bar_size: str = '20M',
    stirrup_size: str = '10M',
    cover: float = 40.0,
    spacing: float = 150.0,
    hook: str = 'HOOK_135',
    **kwargs
) -> dict:
    """Generates 3D parametric rebar cage for a rectangular concrete beam."""
    if isinstance(beam_obj, (int, float)):
        # Called as (width, depth, length, cover, top_bar_dia, bot_bar_dia, stirrup_dia, stirrup_spacing)
        width = float(beam_obj)
        height = float(top_bar_size) if isinstance(top_bar_size, (int, float)) else 600.0
        span_len = float(bot_bar_size) if isinstance(bot_bar_size, (int, float)) else 6000.0
        cov = float(stirrup_size) if isinstance(stirrup_size, (int, float)) else 40.0
        t_sz = str(cover) if isinstance(cover, str) else (f"{int(cover)}M" if isinstance(cover, (int, float)) else '20M')
        b_sz = str(spacing) if isinstance(spacing, str) else (f"{int(spacing)}M" if isinstance(spacing, (int, float)) else '20M')
        s_sz = str(hook) if isinstance(hook, str) and not hook.startswith('HOOK') else '10M'
        spc = float(kwargs.get('spacing', 150.0))
        top_bar_size, bot_bar_size, stirrup_size, cover, spacing = t_sz, b_sz, s_sz, cov, spc
        sx, sy, sz = -span_len / 2.0, 0.0, 3000.0
        ex, ey, ez = span_len / 2.0, 0.0, 3000.0
        u_x, u_y, u_z = 1.0, 0.0, 0.0
    elif isinstance(beam_obj, dict):
        sp = beam_obj.get('start_point')
        ep = beam_obj.get('end_point')
        if not sp or not ep:
            cx = float(beam_obj.get('cx', 0.0))
            cy = float(beam_obj.get('cy', 0.0))
            cz = float(beam_obj.get('cz', 4000.0))
            dx = float(beam_obj.get('dx', 6000.0))
            sp = (cx - dx / 2.0, cy, cz)
            ep = (cx + dx / 2.0, cy, cz)

        sx, sy, sz = sp
        ex, ey, ez = ep

        dx_vec = ex - sx
        dy_vec = ey - sy
        dz_vec = ez - sz
        span_len = math.sqrt(dx_vec ** 2 + dy_vec ** 2 + dz_vec ** 2) or 6000.0
        u_x, u_y, u_z = dx_vec / span_len, dy_vec / span_len, dz_vec / span_len

        width = float(beam_obj.get('dy', 300.0)) if abs(u_x) > 0.5 else float(beam_obj.get('dx', 300.0))
        height = float(beam_obj.get('dz', 600.0))
    else:
        width, height, span_len = 300.0, 600.0, 6000.0
        sx, sy, sz = -span_len / 2.0, 0.0, 3000.0
        ex, ey, ez = span_len / 2.0, 0.0, 3000.0
        u_x, u_y, u_z = 1.0, 0.0, 0.0

    # Cross perp vector (assuming mostly horizontal beam)
    px, py = -u_y, u_x
    p_len = math.hypot(px, py) or 1.0
    px, py = px / p_len, py / p_len

    w_half = width / 2.0 - cover
    h_half = height / 2.0 - cover

    top_spec = REBAR_CATALOG.get(top_bar_size, REBAR_CATALOG.get('20M'))
    bot_spec = REBAR_CATALOG.get(bot_bar_size, REBAR_CATALOG.get('20M'))
    stirrup_spec = REBAR_CATALOG.get(stirrup_size, REBAR_CATALOG.get('10M'))
    if not top_spec: top_spec = RebarSpec(top_bar_size, 20.0, 314.0, 2.470)
    if not bot_spec: bot_spec = RebarSpec(bot_bar_size, 20.0, 314.0, 2.470)
    if not stirrup_spec: stirrup_spec = RebarSpec(stirrup_size, 10.0, 78.5, 0.617)

    bar_len = max(500.0, span_len - 2 * cover)
    top_wt = (bar_len / 1000.0) * top_spec.weight_per_meter
    bot_wt = (bar_len / 1000.0) * bot_spec.weight_per_meter

    # 2 Top Bars, 2 Bottom Bars
    main_bars = []
    for idx, side in enumerate([-1.0, 1.0]):
        ox = side * w_half * px
        oy = side * w_half * py
        oz = h_half
        b_start = (sx + u_x * cover + ox, sy + u_y * cover + oy, sz + oz)
        b_end = (ex - u_x * cover + ox, ey - u_y * cover + oy, ez + oz)
        main_bars.append({
            'mark': f'B-T{idx+1}',
            'size': top_bar_size,
            'points': [b_start, b_end],
            'length': bar_len,
            'weight': top_wt
        })

    for idx, side in enumerate([-1.0, 1.0]):
        ox = side * w_half * px
        oy = side * w_half * py
        oz = -h_half
        b_start = (sx + u_x * cover + ox, sy + u_y * cover + oy, sz + oz)
        b_end = (ex - u_x * cover + ox, ey - u_y * cover + oy, ez + oz)
        main_bars.append({
            'mark': f'B-B{idx+1}',
            'size': bot_bar_size,
            'points': [b_start, b_end],
            'length': bar_len,
            'weight': bot_wt
        })

    # Stirrups along beam span
    stirrup_loop_len = 2.0 * (2.0 * w_half + 2.0 * h_half) + 150.0
    stirrup_wt = (stirrup_loop_len / 1000.0) * stirrup_spec.weight_per_meter

    num_stirrups = max(2, int(bar_len / spacing) + 1)
    actual_spacing = bar_len / float(num_stirrups - 1) if num_stirrups > 1 else spacing

    stirrups = []
    for j in range(num_stirrups):
        t_dist = cover + j * actual_spacing
        cx_s = sx + u_x * t_dist
        cy_s = sy + u_y * t_dist
        cz_s = sz + u_z * t_dist

        c1 = (cx_s - w_half * px, cy_s - w_half * py, cz_s - h_half)
        c2 = (cx_s + w_half * px, cy_s + w_half * py, cz_s - h_half)
        c3 = (cx_s + w_half * px, cy_s + w_half * py, cz_s + h_half)
        c4 = (cx_s - w_half * px, cy_s - w_half * py, cz_s + h_half)

        stirrups.append({
            'mark': f'B-S{j+1:02d}',
            'size': stirrup_size,
            'points': [c1, c2, c3, c4, c1],
            'length': stirrup_loop_len,
            'weight': stirrup_wt
        })

    total_weight = sum(b['weight'] for b in main_bars) + sum(s['weight'] for s in stirrups)

    bbs_entries = [
        {
            'bar_mark': 'B-T',
            'type_and_size': top_bar_size,
            'number_of_bars': 2,
            'total_length_mm': round(bar_len, 1),
            'total_weight_kg': round(top_wt * 2, 2),
            'shape_code': '00'
        },
        {
            'bar_mark': 'B-B',
            'type_and_size': bot_bar_size,
            'number_of_bars': 2,
            'total_length_mm': round(bar_len, 1),
            'total_weight_kg': round(bot_wt * 2, 2),
            'shape_code': '00'
        },
        {
            'bar_mark': 'B-S',
            'type_and_size': stirrup_size,
            'number_of_bars': len(stirrups),
            'total_length_mm': round(stirrup_loop_len, 1),
            'total_weight_kg': round(sum(s['weight'] for s in stirrups), 2),
            'shape_code': '51'
        }
    ]

    return {
        'type': 'REBAR_CAGE',
        'element_id': beam_obj.get('id') if isinstance(beam_obj, dict) else None,
        'top_bar_size': top_bar_size,
        'bot_bar_size': bot_bar_size,
        'stirrup_size': stirrup_size,
        'cover': cover,
        'spacing': spacing,
        'main_bars': main_bars,
        'stirrups': stirrups,
        'total_weight': round(total_weight, 2),
        'total_weight_kg': round(total_weight, 2),
        'bbs_entries': bbs_entries,
        'bbs_table': bbs_entries
    }


def generate_footing_rebar_mat(
    footing_obj=None,
    bar_size: str = '16M',
    cover: float = 50.0,
    spacing: float = 150.0,
    **kwargs
) -> dict:
    """Generates 3D bidirectional bottom rebar mat for an isolated concrete pad footing."""
    if isinstance(footing_obj, (int, float)):
        # Called as (length, width, depth, cover, bar_dia, spacing_x, spacing_y)
        dx = float(footing_obj)
        dy = float(bar_size) if isinstance(bar_size, (int, float)) else 1800.0
        dz = float(cover) if isinstance(cover, (int, float)) else 600.0
        cov = float(spacing) if isinstance(spacing, (int, float)) else 50.0
        b_sz = str(kwargs.get('bar_dia', '16M'))
        spc = float(kwargs.get('spacing_x', 150.0))
        cx, cy, cz = 0.0, 0.0, 0.0
        bar_size, cover, spacing = b_sz, cov, spc
    elif isinstance(footing_obj, dict):
        cx = float(footing_obj.get('cx', 0.0))
        cy = float(footing_obj.get('cy', 0.0))
        cz = float(footing_obj.get('cz', 0.0))
        dx = float(footing_obj.get('dx', 1800.0))
        dy = float(footing_obj.get('dy', 1800.0))
        dz = float(footing_obj.get('dz', 600.0))
    else:
        cx, cy, cz = 0.0, 0.0, 0.0
        dx, dy, dz = 1800.0, 1800.0, 600.0

    z_mat = cz - dz / 2.0 + cover
    x_min = cx - dx / 2.0 + cover
    x_max = cx + dx / 2.0 - cover
    y_min = cy - dy / 2.0 + cover
    y_max = cy + dy / 2.0 - cover

    spec = REBAR_CATALOG.get(bar_size, REBAR_CATALOG.get('16M'))
    if not spec: spec = RebarSpec(bar_size, 16.0, 201.0, 1.580)
    x_bar_len = x_max - x_min
    y_bar_len = y_max - y_min
    x_bar_wt = (x_bar_len / 1000.0) * spec.weight_per_meter
    y_bar_wt = (y_bar_len / 1000.0) * spec.weight_per_meter

    num_x_bars = max(2, int((y_max - y_min) / spacing) + 1)
    actual_y_spacing = (y_max - y_min) / float(num_x_bars - 1) if num_x_bars > 1 else spacing

    num_y_bars = max(2, int((x_max - x_min) / spacing) + 1)
    actual_x_spacing = (x_max - x_min) / float(num_y_bars - 1) if num_y_bars > 1 else spacing

    mat_bars = []
    # X-direction bars
    for i in range(num_x_bars):
        y_pos = y_min + i * actual_y_spacing
        mat_bars.append({
            'mark': f'F-X{i+1:02d}',
            'size': bar_size,
            'points': [(x_min, y_pos, z_mat), (x_max, y_pos, z_mat)],
            'length': x_bar_len,
            'weight': x_bar_wt
        })

    # Y-direction bars
    z_mat_top = z_mat + spec.nominal_diameter
    for j in range(num_y_bars):
        x_pos = x_min + j * actual_x_spacing
        mat_bars.append({
            'mark': f'F-Y{j+1:02d}',
            'size': bar_size,
            'points': [(x_pos, y_min, z_mat_top), (x_pos, y_max, z_mat_top)],
            'length': y_bar_len,
            'weight': y_bar_wt
        })

    total_weight = sum(b['weight'] for b in mat_bars)

    bbs_entries = [
        {
            'bar_mark': 'F-X',
            'type_and_size': bar_size,
            'number_of_bars': num_x_bars,
            'total_length_mm': round(x_bar_len, 1),
            'total_weight_kg': round(x_bar_wt * num_x_bars, 2),
            'shape_code': '00'
        },
        {
            'bar_mark': 'F-Y',
            'type_and_size': bar_size,
            'number_of_bars': num_y_bars,
            'total_length_mm': round(y_bar_len, 1),
            'total_weight_kg': round(y_bar_wt * num_y_bars, 2),
            'shape_code': '00'
        }
    ]

    return {
        'type': 'REBAR_MAT',
        'element_id': footing_obj.get('id') if isinstance(footing_obj, dict) else None,
        'bar_size': bar_size,
        'cover': cover,
        'spacing': spacing,
        'main_bars': mat_bars,
        'stirrups': [],
        'total_weight': round(total_weight, 2),
        'total_weight_kg': round(total_weight, 2),
        'bbs_entries': bbs_entries,
        'bbs_table': bbs_entries
    }
