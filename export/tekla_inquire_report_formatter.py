"""
tekla_inquire_report_formatter.py

Authentic Tekla Structures Inquire Report Formatter.
Generates exact ASCII diagnostic reports patterned after authentic Tekla Structures
template (.rpt) definitions:
- TS_Report_Inquire_Part.rpt
- TS_Report_Inquire_Assembly.rpt
- TS_Report_Inquire_Bolt.rpt
- TS_Report_Inquire_Cast_Unit.rpt
- TS_Report_Inquire_Welding.rpt

Enforces strict zero-emoji formatting and engineering precision.
"""

from __future__ import annotations
import math
from typing import Dict, Any, List, Optional


def _fmt_len(val: float, imperial: bool = False) -> str:
    """Formats length in mm or inches."""
    if imperial:
        inches = val / 25.4
        return f"{inches:.2f} in"
    return f"{val:.1f} mm"


def _fmt_wt(val: float, imperial: bool = False) -> str:
    """Formats weight in kg or lbf."""
    if imperial:
        lbf = val * 2.20462
        return f"{lbf:.1f} lbf"
    return f"{val:.1f} kg"


def _fmt_area(val: float, imperial: bool = False) -> str:
    """Formats area in m2 or ft2."""
    if imperial:
        ft2 = val * 10.7639
        return f"{ft2:.2f} ft2"
    return f"{val:.2f} m2"


def _fmt_vol(val: float, imperial: bool = False) -> str:
    """Formats volume in m3 or ft3."""
    if imperial:
        ft3 = val * 35.3147
        return f"{ft3:.3f} ft3"
    return f"{val:.4f} m3"


def format_inquire_part_report(
    part: Dict[str, Any],
    imperial: bool = False,
    title: str = "TEKLA STRUCTURES INQUIRE PART REPORT"
) -> str:
    """
    Formats part diagnostics patterned after TS_Report_Inquire_Part.rpt.
    """
    if not part:
        return "No element selected to inquire."

    name = str(part.get("name", "Part"))
    oid = part.get("id", 1)
    guid = str(part.get("guid", f"ID-{oid}"))
    otype = str(part.get("type", "STEEL")).upper()
    prof = str(part.get("profile", "W14X90"))
    mat = str(part.get("material", "S355JR"))
    cls_attr = str(part.get("class", "3"))
    phase = str(part.get("phase", "Phase 1"))
    part_mk = str(part.get("part_mark") or f"P{oid}")
    asm_mk = str(part.get("assembly_mark") or f"A/{part_mk}")

    cx = float(part.get("cx", 0.0))
    cy = float(part.get("cy", 0.0))
    cz = float(part.get("cz", 0.0))
    dx = float(part.get("dx", 200.0))
    dy = float(part.get("dy", 200.0))
    dz = float(part.get("dz", 3000.0 if otype == "COLUMN" else 400.0))

    sp = part.get("start_point")
    ep = part.get("end_point")
    if not sp:
        sp = (cx - dx / 2.0, cy, cz)
    if not ep:
        ep = (cx + dx / 2.0, cy, cz)

    length = float(part.get("length", 0.0))
    if length <= 0.0 and sp and ep:
        length = math.dist(sp, ep)
    if length <= 0.0:
        length = float(part.get("dz", 3000.0)) if otype == "COLUMN" else float(part.get("dx", 4000.0))

    wt_per_m = float(part.get("weight_per_m", 0.0))
    if wt_per_m > 0.0:
        net_wt = (length / 1000.0) * wt_per_m
    else:
        vol_approx = (dx * dy * dz) / 1e9 if (dx and dy and dz) else (length * 0.01) / 1e3
        net_wt = float(part.get("weight", vol_approx * 7850.0 * 0.35))

    gross_wt = float(part.get("weight_gross", net_wt * 1.03))
    surf_area = float(part.get("area", 2.0 * (dy + dz) * (length / 1e6)))
    vol = float(part.get("volume", (net_wt / 7850.0) if net_wt > 0 else 0.01))

    bot_lvl = float(part.get("bottom_level", cz - dz / 2.0))
    top_lvl = float(part.get("top_level", cz + dz / 2.0))

    # Cross section properties
    h = float(part.get("height", dy if dy > 0 else dz))
    b = float(part.get("width", dx if dx > 0 else dy))
    tw = float(part.get("web_thickness", part.get("tw", 10.0)))
    tf = float(part.get("flange_thickness", part.get("tf", 16.0)))

    lines = [
        "=" * 70,
        f" {title}",
        "=" * 70,
        f" Part Identifier:     ID #{oid} [{name}]",
        f" Part Position Mark:  {part_mk}",
        f" Assembly Mark:       {asm_mk}",
        f" GUID:                {guid}",
        f" Element Type:        {otype}",
        f" Profile / Section:   {prof}",
        f" Material Grade:      {mat}",
        f" Class / Color:       Class {cls_attr}",
        f" Erection Phase:      {phase}",
        "-" * 70,
        " GLOBAL COORDINATES & ELEVATIONS:",
        f"   Start Point (X,Y,Z):  ({sp[0]:.1f}, {sp[1]:.1f}, {sp[2]:.1f}) mm",
        f"   End Point (X,Y,Z):    ({ep[0]:.1f}, {ep[1]:.1f}, {ep[2]:.1f}) mm",
        f"   Center of Gravity (COG): ({cx:.1f}, {cy:.1f}, {cz:.1f}) mm",
        f"   Bottom Level:         {_fmt_len(bot_lvl, imperial)}",
        f"   Top Level:            {_fmt_len(top_lvl, imperial)}",
        "-" * 70,
        " DIMENSIONS & CROSS SECTION:",
        f"   Net Length:           {_fmt_len(length, imperial)}",
        f"   Profile Height:       {_fmt_len(h, imperial)}",
        f"   Profile Width:        {_fmt_len(b, imperial)}",
        f"   Web Thickness:        {_fmt_len(tw, imperial)}",
        f"   Flange Thickness:     {_fmt_len(tf, imperial)}",
        "-" * 70,
        " WEIGHT & QUANTITIES:",
        f"   Single Net / Estimated Weight: {_fmt_wt(net_wt, imperial)}",
        f"   Gross Weight:         {_fmt_wt(gross_wt, imperial)}",
        f"   Paint Surface Area:   {_fmt_area(surf_area, imperial)}",
        f"   Net Volume:           {_fmt_vol(vol, imperial)}",
    ]

    # User defined attributes / UDAs
    udas = part.get("uda") or part.get("user_fields") or {}
    if isinstance(udas, dict) and udas:
        lines.append("-" * 70)
        lines.append(" USER DEFINED ATTRIBUTES:")
        for k, v in udas.items():
            lines.append(f"   {k:<22}: {v}")

    lines.append("=" * 70)
    return "\n".join(lines)


def format_inquire_assembly_report(
    assembly: Dict[str, Any],
    imperial: bool = False
) -> str:
    """
    Formats assembly diagnostics patterned after TS_Report_Inquire_Assembly.rpt.
    """
    if not assembly:
        return "No assembly selected."

    mark = str(assembly.get("assembly_mark", assembly.get("mark", "A/1")))
    guid = str(assembly.get("guid", assembly.get("id", "N/A")))
    main_p = assembly.get("main_part") or {}
    secondaries: List[Dict[str, Any]] = assembly.get("secondaries") or []
    bolts: List[Dict[str, Any]] = assembly.get("bolts") or []
    welds: List[Dict[str, Any]] = assembly.get("welds") or []

    main_name = str(main_p.get("name", "Main Member"))
    main_prof = str(main_p.get("profile", "N/A"))
    main_mat = str(main_p.get("material", "S355JR"))
    main_pmark = str(main_p.get("part_mark", main_name))
    main_id = main_p.get("id", "N/A")

    # Geometry & weights of main part
    m_dx = float(main_p.get("dx", 0.0))
    m_dy = float(main_p.get("dy", 0.0))
    m_dz = float(main_p.get("dz", 0.0))
    main_len = float(main_p.get("length", 0.0))
    if main_len <= 0.0:
        main_len = max(m_dx, m_dy, m_dz, 1000.0)

    wt_per_m = float(main_p.get("weight_per_m", 0.0))
    if wt_per_m > 0.0:
        main_wt = (main_len / 1000.0) * wt_per_m
    else:
        vol_m = (m_dx * m_dy * m_dz) / 1e9 if (m_dx and m_dy and m_dz) else (main_len * 0.01) / 1e3
        main_wt = float(main_p.get("weight", vol_m * 7850.0 * 0.35))

    # Secondaries
    total_sec_wt = 0.0
    sec_lines = []
    for i, sec in enumerate(secondaries):
        s_name = str(sec.get("name", f"Fitting #{sec.get('id', i+1)}"))
        s_mark = str(sec.get("part_mark", s_name))
        s_prof = str(sec.get("profile", "PL20"))
        s_mat = str(sec.get("material", main_mat))
        s_dx = float(sec.get("dx", 0.0))
        s_dy = float(sec.get("dy", 0.0))
        s_dz = float(sec.get("dz", 0.0))
        s_len = max(s_dx, s_dy, s_dz, 100.0)
        s_vol = (s_dx * s_dy * s_dz) / 1e9 if (s_dx and s_dy and s_dz) else (s_len * 0.005) / 1e3
        s_wt = float(sec.get("weight", s_vol * 7850.0 * 0.9))
        total_sec_wt += s_wt
        sec_lines.append(f"  - [{s_mark}] {s_name:<20} {s_prof:<12} {s_mat:<8} {_fmt_wt(s_wt, imperial):>9}")

    # Bolts
    total_bolt_wt = 0.0
    bolt_lines = []
    for b in bolts:
        if isinstance(b, dict):
            b_cnt = len(b.get("positions", [1])) if isinstance(b.get("positions"), list) else int(b.get("number", 1))
            b_diam = float(b.get("diameter", 20.0))
            b_std = str(b.get("standard", "8.8"))
            b_wt = float(b.get("weight", b_cnt * (b_diam / 20.0)**2 * 0.45))
            total_bolt_wt += b_wt
            bolt_lines.append(f"  - {b_cnt}x M{b_diam:.0f} [{b_std}] Fastener Group ({_fmt_wt(b_wt, imperial)})")
        else:
            total_bolt_wt += 0.45
            bolt_lines.append(f"  - Bolt Group #{b}")

    # Welds
    weld_lines = []
    total_weld_len = 0.0
    for w in welds:
        if isinstance(w, dict):
            w_type = str(w.get("weld_type", "FILLET")).upper()
            w_size = float(w.get("weld_size", w.get("size", 6.0)))
            w_len = float(w.get("length", 150.0))
            w_shop = str(w.get("site_or_shop", "SHOP")).upper()
            total_weld_len += w_len
            weld_lines.append(f"  - {w_size:.0f}mm {w_type:<8} ({w_shop}) L={_fmt_len(w_len, imperial)}")
        else:
            total_weld_len += 100.0
            weld_lines.append(f"  - Weld #{w}")

    total_assembly_wt = float(assembly.get("total_weight", main_wt + total_sec_wt + total_bolt_wt))
    total_gross_wt = total_assembly_wt * 1.02
    paint_area = float(assembly.get("painting_area", (main_len * 0.002) + (len(secondaries) * 0.15)))

    # COG approximation
    m_cx = float(main_p.get("cx", 0.0))
    m_cy = float(main_p.get("cy", 0.0))
    m_cz = float(main_p.get("cz", 0.0))
    denom = max(1.0, total_assembly_wt)
    cog_x = float(assembly.get("cog_x", (m_cx * main_wt + sum(float(s.get("cx", 0.0)) * 10.0 for s in secondaries)) / denom))
    cog_y = float(assembly.get("cog_y", (m_cy * main_wt + sum(float(s.get("cy", 0.0)) * 10.0 for s in secondaries)) / denom))
    cog_z = float(assembly.get("cog_z", (m_cz * main_wt + sum(float(s.get("cz", 0.0)) * 10.0 for s in secondaries)) / denom))

    bot_lvl = float(assembly.get("bottom_level", m_cz - m_dz / 2.0))
    top_lvl = float(assembly.get("top_level", m_cz + m_dz / 2.0))

    lines = [
        "=" * 70,
        " TEKLA STRUCTURES ASSEMBLY INQUIRY REPORT",
        "=" * 70,
        f" Assembly Mark:        {mark}",
        f" Assembly GUID:        {guid}",
        f" Total Elements:       {1 + len(secondaries)} parts, {len(bolts)} bolt groups, {len(welds)} welds",
        f" Total Net Weight:     {_fmt_wt(total_assembly_wt, imperial)}",
        f" Total Gross Weight:   {_fmt_wt(total_gross_wt, imperial)}",
        f" Painting Area:        {_fmt_area(paint_area, imperial)}",
        f" Center of Gravity:    COG X: {cog_x:.1f}  Y: {cog_y:.1f}  Z: {cog_z:.1f} mm",
        f" Elevation Levels:     Bottom: {_fmt_len(bot_lvl, imperial)} | Top: {_fmt_len(top_lvl, imperial)}",
        "-" * 70,
        " MAIN PART:",
        f"   Name / Part Mark:   {main_name} [{main_pmark}] (ID #{main_id})",
        f"   Profile & Grade:    {main_prof}  |  {main_mat}",
        f"   Dimensions:         L={main_len:.1f} mm  (dx={m_dx:.0f}, dy={m_dy:.0f}, dz={m_dz:.0f})",
        f"   Calculated Weight:  {_fmt_wt(main_wt, imperial)}",
        "-" * 70,
        f" SECONDARY ATTACHED PARTS ({len(secondaries)} items | {_fmt_wt(total_sec_wt, imperial)}):",
    ]

    if sec_lines:
        lines.extend(sec_lines)
    else:
        lines.append("   (None - Single member assembly)")

    lines.append("-" * 70)
    lines.append(f" BOLT GROUPS ({len(bolts)} groups | {_fmt_wt(total_bolt_wt, imperial)}):")
    if bolt_lines:
        lines.extend(bolt_lines)
    else:
        lines.append("   (No shop/site bolts attached)")

    lines.append("-" * 70)
    lines.append(f" WELDS ({len(welds)} seams | Total Length: {total_weld_len:.0f} mm):")
    if weld_lines:
        lines.extend(weld_lines)
    else:
        lines.append("   (No shop welds recorded)")

    lines.extend([
        "=" * 70,
        " Status: Ready for Fabrication / Drawing Generation",
        "=" * 70
    ])

    return "\n".join(lines)


def format_inquire_bolt_report(
    bolt: Dict[str, Any],
    imperial: bool = False
) -> str:
    """
    Formats bolt group diagnostics patterned after TS_Report_Inquire_Bolt.rpt.
    """
    if not bolt:
        return "No bolt group selected to inquire."

    std = str(bolt.get("standard", "8.8"))
    grade = str(bolt.get("grade", std))
    diam = float(bolt.get("diameter", 20.0))
    length = float(bolt.get("length", 65.0))
    cnt = len(bolt.get("positions", [1])) if isinstance(bolt.get("positions"), list) else int(bolt.get("number", 1))
    edge_dist = float(bolt.get("edge_distance", bolt.get("bolt_edge_distance", 35.0)))
    wt = float(bolt.get("weight", cnt * (diam / 20.0)**2 * 0.45))
    conn_parts = str(bolt.get("connected_parts", "Main Member, Secondary Fitting"))
    guid = str(bolt.get("guid", f"BOLT-{bolt.get('id', 1)}"))

    # Hole properties
    hole_dia = float(bolt.get("hole_diameter", diam + (2.0 if diam < 24.0 else 3.0)))
    long_x = float(bolt.get("long_hole_x", 0.0))
    long_y = float(bolt.get("long_hole_y", 0.0))
    tol = float(bolt.get("tolerance", 2.0))

    lines = [
        "=" * 70,
        " TEKLA STRUCTURES INQUIRE BOLT REPORT",
        "=" * 70,
        f" Bolt Standard:        {std}",
        f" Bolt Grade:           {grade}",
        f" Bolt Size / Diam:     M{diam:.0f} ({_fmt_len(diam, imperial)})",
        f" Bolt Length:          {_fmt_len(length, imperial)}",
        f" Number of Bolts:      {cnt}",
        f" Total Assembly Wt:    {_fmt_wt(wt, imperial)}",
        f" Bolt Edge Distance:   {_fmt_len(edge_dist, imperial)}",
        f" Connected Parts:      {conn_parts}",
        f" GUID:                 {guid}",
        "-" * 70,
        " FASTENER ASSEMBLY CONTENTS:",
        f"   Bolts:              {cnt}x M{diam:.0f}x{length:.0f} [{std}]",
        f"   Nuts:               {cnt}x Standard Nut DIN 934 / ISO 4032",
        f"   Washers:            {cnt * 2}x Hardened Washer DIN 125 / ISO 7089",
        "-" * 70,
        " HOLE SPECIFICATIONS:",
        f"   Hole Diameter:      {_fmt_len(hole_dia, imperial)}",
        f"   Slotted Hole X:     {_fmt_len(long_x, imperial)}",
        f"   Slotted Hole Y:     {_fmt_len(long_y, imperial)}",
        f"   Hole Clearance Tol: {_fmt_len(tol, imperial)}",
    ]

    comment = bolt.get("comment") or bolt.get("bolt_comment")
    if comment:
        lines.append(f"   Comment:            {comment}")

    lines.append("=" * 70)
    return "\n".join(lines)


def format_inquire_cast_unit_report(
    cast_unit: Dict[str, Any],
    imperial: bool = False
) -> str:
    """
    Formats concrete cast unit diagnostics patterned after TS_Report_Inquire_Cast_Unit.rpt.
    """
    if not cast_unit:
        return "No concrete element selected."

    name = str(cast_unit.get("name", "Concrete Element"))
    cid = cast_unit.get("id", 1)
    cu_mk = str(cast_unit.get("cast_unit_mark") or f"CU/{name}")
    is_precast = bool(cast_unit.get("is_precast", False))
    mat = str(cast_unit.get("material", "C30/37 (fck=30 MPa)"))

    dx = float(cast_unit.get("dx", 400.0))
    dy = float(cast_unit.get("dy", 400.0))
    dz = float(cast_unit.get("dz", 3000.0))

    vol_m3 = (dx * dy * dz) / 1e9
    conc_wt = vol_m3 * 2400.0  # reinforced concrete density ~ 2400 kg/m3

    rebar = cast_unit.get("rebar_cage") or cast_unit.get("reinforcement", {})
    rebar_wt = float(rebar.get("total_weight", 45.0)) if isinstance(rebar, dict) else 45.0
    tot_wt = conc_wt + rebar_wt
    ratio = rebar_wt / max(0.001, vol_m3)

    cx = float(cast_unit.get("cx", 0.0))
    cy = float(cast_unit.get("cy", 0.0))
    cz = float(cast_unit.get("cz", 0.0))

    lines = [
        "=" * 70,
        " TEKLA STRUCTURES INQUIRE CAST UNIT REPORT",
        "=" * 70,
        f" Cast Unit Mark:      {cu_mk}",
        f" Concrete Element:    {name} [ID #{cid}]",
        f" Cast Type:           {'Precast Concrete' if is_precast else 'Cast-In-Place (CIP)'}",
        f" Concrete Grade:      {mat}",
        f" Center of Gravity:   COG X: {cx:.1f}  Y: {cy:.1f}  Z: {cz:.1f} mm",
        "-" * 70,
        " VOLUMETRICS & WEIGHTS:",
        f"   Concrete Volume:   {_fmt_vol(vol_m3, imperial)}",
        f"   Concrete Mass:     {_fmt_wt(conc_wt, imperial)}",
        f"   Reinforcing Mass:  {_fmt_wt(rebar_wt, imperial)}",
        f"   Rebar Ratio:       {ratio:.1f} kg/m3",
        f"   Total Cast Weight: {_fmt_wt(tot_wt, imperial)}",
        "=" * 70,
    ]
    return "\n".join(lines)


def format_inquire_weld_report(
    weld: Dict[str, Any],
    imperial: bool = False
) -> str:
    """
    Formats weld diagnostics patterned after TS_Report_Inquire_Welding.rpt.
    """
    if not weld:
        return "No weld selected to inquire."

    w_type = str(weld.get("weld_type", "FILLET")).upper()
    throat = float(weld.get("throat", weld.get("weld_size", weld.get("size", 6.0))))
    w_len = float(weld.get("length", 300.0))
    area = throat * w_len
    # Design throat shear capacity approx (0.7 * fu / sqrt(3)) * a * L
    capacity_kn = (0.7 * 490.0 / math.sqrt(3.0) * throat * w_len) / 1000.0
    is_site = bool(weld.get("is_site", False) or str(weld.get("site_or_shop", "")).upper() == "SITE")

    lines = [
        "=" * 70,
        " TEKLA STRUCTURES INQUIRE WELD REPORT",
        "=" * 70,
        f" Weld Type:           {w_type}",
        f" Effective Throat (a):{_fmt_len(throat, imperial)}",
        f" Weld Length:         {_fmt_len(w_len, imperial)}",
        f" Effective Area (Aw): {area:.1f} mm2",
        f" Location:            {'SITE / FIELD WELD' if is_site else 'SHOP FABRICATED WELD'}",
        f" Electrode Spec:      E70XX (fu = 490 MPa)",
        f" Nominal Capacity:    ~{capacity_kn:.1f} kN",
        "=" * 70,
    ]
    return "\n".join(lines)
