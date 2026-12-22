"""
core/rebar_assembly_engine.py

Tekla Structures 2022 Rebar Assembly (DfMA Cage) Engine.
Treats reinforcement cages as first-class fabrication assemblies:
- Main longitudinal bars + secondary stirrups/ties + couplers + lifting embeds.
- Dedicated Cage Marks (RC1, CA1, etc.).
- Automated calculation of Total Weight, 3D Center of Gravity (COG), and Transport Bounding Box.
- Rebar cage fabrication schedules for offsite prefabrication and crane rigging.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple, Optional, Union

from core.reinforcement import Point3D, SingleRebar


@dataclass
class RebarCoupler:
    """Mechanical reinforcement coupler connecting rebar segments."""
    coupler_id: str
    coupler_type: str = "THREADED"  # THREADED, GROUT_FILLED, BOLTED_SLEEVE
    bar_size: str = "16M"
    position: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    weight_kg: float = 0.85
    manufacturer: str = "STANDARD"


@dataclass
class LiftingEmbed:
    """Rigging or lifting insert attached to rebar cage for crane hoisting."""
    embed_id: str
    embed_type: str = "LIFTING_LOOP"  # LIFTING_LOOP, CAST_IN_ANCHOR, SPREAD_ANCHOR
    capacity_tonnes: float = 2.5
    position: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    weight_kg: float = 1.20


@dataclass
class RebarAssembly:
    """
    Tekla Structures 2022-equivalent Rebar Assembly (Reinforcement Cage).
    Represents an independent pre-tied manufacturing and transport unit.
    """
    assembly_id: Union[str, int]
    cage_mark: str = "RC1"
    name: str = "REBAR_CAGE"
    main_rebars: List[SingleRebar] = field(default_factory=list)
    secondary_rebars: List[SingleRebar] = field(default_factory=list)
    couplers: List[RebarCoupler] = field(default_factory=list)
    lifting_embeds: List[LiftingEmbed] = field(default_factory=list)
    grade: str = "B500B"
    color_class: str = "9"  # Class 9 (Green) per Tekla rebar assembly defaults
    cast_unit_id: Optional[Union[str, int]] = None
    is_frozen: bool = False

    def get_all_bars(self) -> List[SingleRebar]:
        """Returns flat list of all reinforcing bars in this assembly."""
        return self.main_rebars + self.secondary_rebars

    def compute_total_weight(self) -> float:
        """
        Calculates total weight of rebar cage in kg, including bars,
        mechanical couplers, and lifting embeds.
        """
        bar_wt = sum(getattr(bar, 'total_weight', getattr(bar, 'weight', 0.0)) for bar in self.get_all_bars())
        coupler_wt = sum(c.weight_kg for c in self.couplers)
        embed_wt = sum(e.weight_kg for e in self.lifting_embeds)
        return round(bar_wt + coupler_wt + embed_wt, 2)

    def compute_bounding_box(self) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]:
        """
        Computes 3D axis-aligned bounding box and dimensions for transport clearance.
        Returns: ((min_x, min_y, min_z), (max_x, max_y, max_z), (length_dx, width_dy, height_dz))
        """
        all_bars = self.get_all_bars()
        if not all_bars:
            return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))

        min_x = min_y = min_z = float("inf")
        max_x = max_y = max_z = float("-inf")

        for bar in all_bars:
            for pt in bar.points:
                min_x = min(min_x, pt.x)
                min_y = min(min_y, pt.y)
                min_z = min(min_z, pt.z)
                max_x = max(max_x, pt.x)
                max_y = max(max_y, pt.y)
                max_z = max(max_z, pt.z)

        # Include couplers
        for c in self.couplers:
            min_x = min(min_x, c.position[0])
            min_y = min(min_y, c.position[1])
            min_z = min(min_z, c.position[2])
            max_x = max(max_x, c.position[0])
            max_y = max(max_y, c.position[1])
            max_z = max(max_z, c.position[2])

        # Include lifting embeds
        for e in self.lifting_embeds:
            min_x = min(min_x, e.position[0])
            min_y = min(min_y, e.position[1])
            min_z = min(min_z, e.position[2])
            max_x = max(max_x, e.position[0])
            max_y = max(max_y, e.position[1])
            max_z = max(max_z, e.position[2])

        dx = max(0.0, max_x - min_x)
        dy = max(0.0, max_y - min_y)
        dz = max(0.0, max_z - min_z)

        return (
            (round(min_x, 1), round(min_y, 1), round(min_z, 1)),
            (round(max_x, 1), round(max_y, 1), round(max_z, 1)),
            (round(dx, 1), round(dy, 1), round(dz, 1)),
        )

    def compute_center_of_gravity(self) -> Tuple[float, float, float]:
        """
        Calculates 3D Center of Gravity (COG) in mm for crane rigging balance.
        Weighted by element masses.
        """
        total_mass = 0.0
        sum_mx = sum_my = sum_mz = 0.0

        for bar in self.get_all_bars():
            w = max(0.01, getattr(bar, 'total_weight', getattr(bar, 'weight', 1.0)))
            if bar.points:
                # Average bar centerline coordinate
                avg_x = sum(p.x for p in bar.points) / len(bar.points)
                avg_y = sum(p.y for p in bar.points) / len(bar.points)
                avg_z = sum(p.z for p in bar.points) / len(bar.points)
                sum_mx += w * avg_x
                sum_my += w * avg_y
                sum_mz += w * avg_z
                total_mass += w

        for c in self.couplers:
            w = c.weight_kg
            sum_mx += w * c.position[0]
            sum_my += w * c.position[1]
            sum_mz += w * c.position[2]
            total_mass += w

        for e in self.lifting_embeds:
            w = e.weight_kg
            sum_mx += w * e.position[0]
            sum_my += w * e.position[1]
            sum_mz += w * e.position[2]
            total_mass += w

        if total_mass <= 0:
            return (0.0, 0.0, 0.0)

        return (
            round(sum_mx / total_mass, 1),
            round(sum_my / total_mass, 1),
            round(sum_mz / total_mass, 1),
        )

    def generate_cage_schedule(self) -> Dict[str, Any]:
        """Generates detailed fabrication summary report for this rebar cage."""
        min_pt, max_pt, dims = self.compute_bounding_box()
        cog = self.compute_center_of_gravity()
        tot_wt = self.compute_total_weight()

        main_count = len(self.main_rebars)
        sec_count = len(self.secondary_rebars)
        coupler_count = len(self.couplers)
        embed_count = len(self.lifting_embeds)

        return {
            "cage_mark": self.cage_mark,
            "name": self.name,
            "grade": self.grade,
            "main_bar_count": main_count,
            "secondary_bar_count": sec_count,
            "total_bar_count": main_count + sec_count,
            "coupler_count": coupler_count,
            "lifting_embed_count": embed_count,
            "total_weight_kg": tot_wt,
            "dimensions_mm": {"dx": dims[0], "dy": dims[1], "dz": dims[2]},
            "cog_mm": {"x": cog[0], "y": cog[1], "z": cog[2]},
            "bounding_box_min": min_pt,
            "bounding_box_max": max_pt,
        }


class RebarAssemblyEngine:
    """
    Manager and factory engine for Tekla Structures 2022 Rebar Assemblies.
    """

    def __init__(self, prefix: str = "RC") -> None:
        self.default_prefix = prefix
        self._assemblies: Dict[str, RebarAssembly] = {}
        self._counter: int = 1

    def create_rebar_assembly(
        self,
        main_bars: List[SingleRebar],
        secondary_bars: Optional[List[SingleRebar]] = None,
        couplers: Optional[List[RebarCoupler]] = None,
        lifting_embeds: Optional[List[LiftingEmbed]] = None,
        cage_mark: Optional[str] = None,
        name: str = "REBAR_CAGE",
        grade: str = "B500B",
        cast_unit_id: Optional[Union[str, int]] = None
    ) -> RebarAssembly:
        """
        Creates, registers, and numbers a new Rebar Assembly instance.
        """
        if cage_mark is None:
            cage_mark = f"{self.default_prefix}{self._counter}"
            self._counter += 1

        assembly_id = f"RA_{cage_mark}"
        assembly = RebarAssembly(
            assembly_id=assembly_id,
            cage_mark=cage_mark,
            name=name,
            main_rebars=main_bars or [],
            secondary_rebars=secondary_bars or [],
            couplers=couplers or [],
            lifting_embeds=lifting_embeds or [],
            grade=grade,
            cast_unit_id=cast_unit_id
        )

        self._assemblies[assembly_id] = assembly
        return assembly

    def get_assembly(self, assembly_id: str) -> Optional[RebarAssembly]:
        """Retrieves a registered Rebar Assembly by its ID."""
        return self._assemblies.get(assembly_id)

    def list_assemblies(self) -> List[RebarAssembly]:
        """Returns all registered Rebar Assemblies."""
        return list(self._assemblies.values())

    def create_column_cage(
        self,
        column_dx: float = 400.0,
        column_dy: float = 400.0,
        column_dz: float = 3000.0,
        cover: float = 40.0,
        main_bar_size: str = "20M",
        main_bar_dia: float = 20.0,
        stirrup_bar_size: str = "10M",
        stirrup_bar_dia: float = 10.0,
        stirrup_spacing: float = 200.0,
        grade: str = "B500B",
        add_couplers: bool = True
    ) -> RebarAssembly:
        """
        Parametric macro creating a complete 4-bar pre-tied column rebar cage
        with perimeter stirrups/ties and top mechanical couplers.
        """
        x_min = -column_dx / 2.0 + cover + stirrup_bar_dia + main_bar_dia / 2.0
        x_max = column_dx / 2.0 - cover - stirrup_bar_dia - main_bar_dia / 2.0
        y_min = -column_dy / 2.0 + cover + stirrup_bar_dia + main_bar_dia / 2.0
        y_max = column_dy / 2.0 - cover - stirrup_bar_dia - main_bar_dia / 2.0
        z_start = cover
        z_end = column_dz - cover

        bar_len = z_end - z_start
        weight_per_m_main = (math.pi * (main_bar_dia / 2000.0) ** 2) * 7850.0
        main_bar_wt = (bar_len / 1000.0) * weight_per_m_main

        # 4 Main Longitudinal Corner Bars
        corner_coords = [
            (x_min, y_min),
            (x_max, y_min),
            (x_max, y_max),
            (x_min, y_max)
        ]
        main_bars = []
        for i, (cx, cy) in enumerate(corner_coords, 1):
            bar = SingleRebar(bar_size=main_bar_size)
            bar.mark = f"MB_{i}"
            bar.points = [
                Point3D(cx, cy, z_start),
                Point3D(cx, cy, z_end)
            ]
            main_bars.append(bar)

        # Perimeter Closed Stirrups
        stirrup_x_min = -column_dx / 2.0 + cover + stirrup_bar_dia / 2.0
        stirrup_x_max = column_dx / 2.0 - cover - stirrup_bar_dia / 2.0
        stirrup_y_min = -column_dy / 2.0 + cover + stirrup_bar_dia / 2.0
        stirrup_y_max = column_dy / 2.0 - cover - stirrup_bar_dia / 2.0

        num_stirrups = max(2, int((z_end - z_start) // stirrup_spacing))
        stirrup_bars = []

        for j in range(num_stirrups + 1):
            curr_z = z_start + j * stirrup_spacing
            if curr_z > z_end:
                break
            st_pts = [
                Point3D(stirrup_x_min, stirrup_y_min, curr_z),
                Point3D(stirrup_x_max, stirrup_y_min, curr_z),
                Point3D(stirrup_x_max, stirrup_y_max, curr_z),
                Point3D(stirrup_x_min, stirrup_y_max, curr_z),
                Point3D(stirrup_x_min, stirrup_y_min, curr_z),
            ]
            st_bar = SingleRebar(bar_size=stirrup_bar_size)
            st_bar.mark = f"ST_{j+1}"
            st_bar.points = st_pts
            stirrup_bars.append(st_bar)

        # Optional Top Couplers on Main Bars
        couplers = []
        if add_couplers:
            for k, (cx, cy) in enumerate(corner_coords, 1):
                coupler = RebarCoupler(
                    coupler_id=f"CP_{k}",
                    coupler_type="THREADED",
                    bar_size=main_bar_size,
                    position=(cx, cy, z_end),
                    weight_kg=1.10
                )
                couplers.append(coupler)

        # 2 Crane Lifting Hooks at top 1/3 height
        lifting_embeds = [
            LiftingEmbed(
                embed_id="LH_1",
                embed_type="LIFTING_LOOP",
                capacity_tonnes=3.0,
                position=(x_min, 0.0, z_end - 200.0),
                weight_kg=1.5
            ),
            LiftingEmbed(
                embed_id="LH_2",
                embed_type="LIFTING_LOOP",
                capacity_tonnes=3.0,
                position=(x_max, 0.0, z_end - 200.0),
                weight_kg=1.5
            )
        ]

        return self.create_rebar_assembly(
            main_bars=main_bars,
            secondary_bars=stirrup_bars,
            couplers=couplers,
            lifting_embeds=lifting_embeds,
            name="COLUMN_CAGE",
            grade=grade
        )
