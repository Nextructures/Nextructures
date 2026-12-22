"""
nesting_optimization_engine.py

Advanced Plate Nesting Waste Optimization, Remnant Inventory & Guillotine Cut Analysis.
Commercial parity with Tekla Structures 2024/2025:
- Reusable remnant plate identification (drops >= 500mm x 1000mm)
- Guillotine cutting line sequence & kerf compensation
- Shop remnant inventory management & plate matching
- Comprehensive material cost, utilization efficiency, and scrap salvage analytics
Strict Zero-Emoji Policy across all calculations, tables, and outputs.
"""

from __future__ import annotations
import csv
import json
import math
import os
import uuid
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional, Tuple

from core.plate_nesting import (
    PlatePart, StockSheet, NestedPart, SheetNestingResult, NestingJobResult
)


class RemnantClassification(str, Enum):
    REUSABLE_REMNANT = "REUSABLE_REMNANT"
    SCRAP_SKELETON = "SCRAP_SKELETON"


@dataclass
class PlateRemnant:
    """A dropped rectangular plate fragment cut from a stock sheet."""
    remnant_id: str
    parent_sheet_id: str
    width_mm: float
    length_mm: float
    thickness_mm: float
    material: str = "A992"
    origin_x: float = 0.0
    origin_y: float = 0.0
    classification: RemnantClassification = RemnantClassification.REUSABLE_REMNANT
    is_claimed: bool = False
    created_at: str = ""

    def __post_init__(self):
        if not self.remnant_id:
            self.remnant_id = f"REM-{uuid.uuid4().hex[:6].upper()}"
        if not self.created_at:
            self.created_at = datetime.now().strftime("%Y-%m-%d")

    @property
    def area_m2(self) -> float:
        return (self.width_mm * self.length_mm) / 1e6

    @property
    def weight_kg(self) -> float:
        # Steel density 7850 kg/m^3
        return self.area_m2 * self.thickness_mm * 7.850


@dataclass
class GuillotineCut:
    """A straight-line guillotine / saw cut across the sheet."""
    cut_id: str
    orientation: str                     # "VERTICAL" or "HORIZONTAL"
    coord_mm: float                      # X if vertical, Y if horizontal
    start_mm: float
    end_mm: float
    kerf_mm: float = 3.0


@dataclass
class NestingWasteAnalysis:
    """Financial & material waste metrics for nested steel plates."""
    sheet_id: str
    material: str
    thickness_mm: float
    gross_sheet_weight_kg: float
    nested_parts_weight_kg: float
    reusable_remnant_weight_kg: float
    scrap_weight_kg: float
    gross_utilization_pct: float
    effective_utilization_with_remnant_pct: float
    scrap_loss_pct: float
    raw_plate_cost: float                # USD ($1.20 / kg default)
    net_parts_value: float
    remnant_inventory_credit: float
    scrap_salvage_credit: float          # USD ($0.35 / kg scrap default)
    net_material_loss_cost: float


class RemnantInventoryManager:
    """
    Central shop inventory repository tracking available plate remnants.
    """
    def __init__(self):
        self._remnants: Dict[str, PlateRemnant] = {}

    def add_remnant(self, remnant: PlateRemnant) -> None:
        self._remnants[remnant.remnant_id] = remnant

    def get_all_remnants(self) -> List[PlateRemnant]:
        return list(self._remnants.values())

    def get_available_remnants(self) -> List[PlateRemnant]:
        return [r for r in self._remnants.values() if not r.is_claimed and r.classification == RemnantClassification.REUSABLE_REMNANT]

    def find_best_remnant(
        self,
        required_width: float,
        required_length: float,
        thickness: float,
        material: str = "A992"
    ) -> Optional[PlateRemnant]:
        """Find smallest compatible reusable remnant to maximize raw stock conservation."""
        candidates = []
        for r in self.get_available_remnants():
            if abs(r.thickness_mm - thickness) < 0.1 and r.material.upper() == material.upper():
                # Direct fit
                if r.width_mm >= required_width and r.length_mm >= required_length:
                    candidates.append((r.area_m2, r))
                # Rotated fit
                elif r.width_mm >= required_length and r.length_mm >= required_width:
                    candidates.append((r.area_m2, r))

        if not candidates:
            return None

        # Sort by minimum area (Best Fit)
        candidates.sort(key=lambda x: x[0])
        return candidates[0][1]

    def claim_remnant(self, remnant_id: str) -> bool:
        if remnant_id in self._remnants:
            self._remnants[remnant_id].is_claimed = True
            return True
        return False

    def export_csv(self, filepath: str) -> str:
        """Export remnant inventory to CSV."""
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Remnant_ID", "Parent_Sheet", "Width_mm", "Length_mm",
                "Thickness_mm", "Material", "Weight_kg", "Classification", "Claimed"
            ])
            for r in self.get_all_remnants():
                writer.writerow([
                    r.remnant_id, r.parent_sheet_id, f"{r.width_mm:.1f}",
                    f"{r.length_mm:.1f}", f"{r.thickness_mm:.1f}", r.material,
                    f"{r.weight_kg:.2f}", r.classification.value, r.is_claimed
                ])
        return filepath


class NestingOptimizationEngine:
    """
    Evaluates nesting layout geometry, extracts reusable remnants,
    and computes material cost/waste metrics.
    """

    # Minimum thresholds for reusable remnants
    MIN_REMNANT_WIDTH_MM = 500.0
    MIN_REMNANT_LENGTH_MM = 1000.0

    RAW_STEEL_COST_PER_KG = 1.20   # $1.20 / kg ($1200 / tonne)
    SCRAP_STEEL_VALUE_PER_KG = 0.35 # $0.35 / kg ($350 / tonne)

    @classmethod
    def analyze_sheet_waste(
        cls,
        sheet_result: SheetNestingResult,
        cost_per_kg: float = RAW_STEEL_COST_PER_KG,
        scrap_per_kg: float = SCRAP_STEEL_VALUE_PER_KG
    ) -> Tuple[List[PlateRemnant], List[GuillotineCut], NestingWasteAnalysis]:
        """
        Analyze a nested sheet, identify potential guillotine cuts,
        classify reusable remnants vs scrap, and compute financial metrics.
        """
        sheet = sheet_result.sheet
        nested_parts = sheet_result.nested_parts

        remnants: List[PlateRemnant] = []
        cuts: List[GuillotineCut] = []

        if not nested_parts:
            # Entire sheet is a single pristine remnant
            rem = PlateRemnant(
                remnant_id=f"REM-{sheet.sheet_id}-FULL",
                parent_sheet_id=sheet.sheet_id,
                width_mm=sheet.width,
                length_mm=sheet.length,
                thickness_mm=sheet.thickness,
                material=sheet.material,
                classification=RemnantClassification.REUSABLE_REMNANT
            )
            remnants.append(rem)
            gross_w = sheet.total_weight_kg
            analysis = NestingWasteAnalysis(
                sheet_id=sheet.sheet_id,
                material=sheet.material,
                thickness_mm=sheet.thickness,
                gross_sheet_weight_kg=gross_w,
                nested_parts_weight_kg=0.0,
                reusable_remnant_weight_kg=gross_w,
                scrap_weight_kg=0.0,
                gross_utilization_pct=0.0,
                effective_utilization_with_remnant_pct=100.0,
                scrap_loss_pct=0.0,
                raw_plate_cost=gross_w * cost_per_kg,
                net_parts_value=0.0,
                remnant_inventory_credit=gross_w * cost_per_kg,
                scrap_salvage_credit=0.0,
                net_material_loss_cost=0.0
            )
            return remnants, cuts, analysis

        # Find maximum bounding box of nested parts
        max_x = max(p.x + p.placed_width for p in nested_parts)
        max_y = max(p.y + p.placed_length for p in nested_parts)

        # 1. Primary Vertical Guillotine Cut (Right-hand drop)
        rem_right_len = sheet.length - max_x - sheet.kerf_width - sheet.edge_margin
        if rem_right_len >= cls.MIN_REMNANT_LENGTH_MM and sheet.width >= cls.MIN_REMNANT_WIDTH_MM:
            cut_v = GuillotineCut(
                cut_id=f"CUT-V-{sheet.sheet_id}-01",
                orientation="VERTICAL",
                coord_mm=max_x + sheet.kerf_width,
                start_mm=0.0,
                end_mm=sheet.width,
                kerf_mm=sheet.kerf_width
            )
            cuts.append(cut_v)

            rem_right = PlateRemnant(
                remnant_id=f"REM-{sheet.sheet_id}-R01",
                parent_sheet_id=sheet.sheet_id,
                width_mm=sheet.width,
                length_mm=rem_right_len,
                thickness_mm=sheet.thickness,
                material=sheet.material,
                origin_x=max_x + sheet.kerf_width,
                origin_y=0.0,
                classification=RemnantClassification.REUSABLE_REMNANT
            )
            remnants.append(rem_right)

        # 2. Top-edge Remnant (Above nested parts if large enough)
        rem_top_w = sheet.width - max_y - sheet.kerf_width - sheet.edge_margin
        if rem_top_w >= cls.MIN_REMNANT_WIDTH_MM and max_x >= cls.MIN_REMNANT_LENGTH_MM:
            cut_h = GuillotineCut(
                cut_id=f"CUT-H-{sheet.sheet_id}-01",
                orientation="HORIZONTAL",
                coord_mm=max_y + sheet.kerf_width,
                start_mm=0.0,
                end_mm=max_x,
                kerf_mm=sheet.kerf_width
            )
            cuts.append(cut_h)

            rem_top = PlateRemnant(
                remnant_id=f"REM-{sheet.sheet_id}-T01",
                parent_sheet_id=sheet.sheet_id,
                width_mm=rem_top_w,
                length_mm=max_x,
                thickness_mm=sheet.thickness,
                material=sheet.material,
                origin_x=0.0,
                origin_y=max_y + sheet.kerf_width,
                classification=RemnantClassification.REUSABLE_REMNANT
            )
            remnants.append(rem_top)

        # Compute Weights
        gross_w = sheet.total_weight_kg
        parts_w = sum(p.weight_kg for p in nested_parts)
        rem_w = sum(r.weight_kg for r in remnants if r.classification == RemnantClassification.REUSABLE_REMNANT)
        scrap_w = max(0.0, gross_w - parts_w - rem_w)

        gross_util_pct = (parts_w / gross_w * 100.0) if gross_w > 0 else 0.0
        eff_util_pct = ((parts_w + rem_w) / gross_w * 100.0) if gross_w > 0 else 0.0
        scrap_loss_pct = (scrap_w / gross_w * 100.0) if gross_w > 0 else 0.0

        # Financials
        raw_cost = gross_w * cost_per_kg
        parts_val = parts_w * cost_per_kg
        rem_val = rem_w * cost_per_kg
        scrap_cred = scrap_w * scrap_per_kg
        net_loss = raw_cost - parts_val - rem_val - scrap_cred

        analysis = NestingWasteAnalysis(
            sheet_id=sheet.sheet_id,
            material=sheet.material,
            thickness_mm=sheet.thickness,
            gross_sheet_weight_kg=round(gross_w, 2),
            nested_parts_weight_kg=round(parts_w, 2),
            reusable_remnant_weight_kg=round(rem_w, 2),
            scrap_weight_kg=round(scrap_w, 2),
            gross_utilization_pct=round(gross_util_pct, 1),
            effective_utilization_with_remnant_pct=round(eff_util_pct, 1),
            scrap_loss_pct=round(scrap_loss_pct, 1),
            raw_plate_cost=round(raw_cost, 2),
            net_parts_value=round(parts_val, 2),
            remnant_inventory_credit=round(rem_val, 2),
            scrap_salvage_credit=round(scrap_cred, 2),
            net_material_loss_cost=round(net_loss, 2)
        )

        return remnants, cuts, analysis
