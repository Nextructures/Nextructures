"""
truck_packing.py

Assembly Automatic Shipping Container & Flatbed Truck Packing Optimizer for OpenBIM.
Simulates 3D packing of structural steel assemblies (columns, rafters, trusses, bracings)
into standard transport containers (20ft, 40ft, 40ft HC) and articulated flatbed trailers (13.6m).
Calculates 3D Center of Gravity (CoG), axle weight split (Kingpin vs Bogie), volumetric utilization,
and exports itemized transport manifests (Bill of Lading).
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Tuple


@dataclass
class VehicleSpecification:
    """Dimensions, capacities, and axle geometry of road transport vehicles/containers."""
    vehicle_type: str = "FLATBED_13_6M"
    name: str = "Standard 13.6m Articulated Flatbed Trailer"
    internal_length_mm: float = 13600.0
    internal_width_mm: float = 2450.0
    internal_height_mm: float = 2700.0
    max_payload_kg: float = 24000.0
    wheelbase_mm: float = 8200.0         # Distance from Kingpin to Center of Rear Bogie (mm)
    max_kingpin_load_kg: float = 11500.0 # Legal fifth-wheel axle load limit
    max_bogie_load_kg: float = 24000.0   # Legal tri-axle bogie limit
    tare_weight_kg: float = 7200.0       # Empty trailer unladen weight


STANDARD_VEHICLES: Dict[str, VehicleSpecification] = {
    "ISO_20FT": VehicleSpecification(
        vehicle_type="ISO_20FT",
        name="20ft Dry ISO Shipping Container",
        internal_length_mm=5898.0,
        internal_width_mm=2352.0,
        internal_height_mm=2393.0,
        max_payload_kg=28200.0,
        wheelbase_mm=4500.0,
        max_kingpin_load_kg=10000.0,
        max_bogie_load_kg=20000.0,
        tare_weight_kg=2300.0
    ),
    "ISO_40FT": VehicleSpecification(
        vehicle_type="ISO_40FT",
        name="40ft Dry ISO Shipping Container",
        internal_length_mm=12032.0,
        internal_width_mm=2352.0,
        internal_height_mm=2393.0,
        max_payload_kg=26700.0,
        wheelbase_mm=7500.0,
        max_kingpin_load_kg=11500.0,
        max_bogie_load_kg=24000.0,
        tare_weight_kg=3750.0
    ),
    "ISO_40HC": VehicleSpecification(
        vehicle_type="ISO_40HC",
        name="40ft High Cube (HC) Container",
        internal_length_mm=12032.0,
        internal_width_mm=2352.0,
        internal_height_mm=2698.0,
        max_payload_kg=26500.0,
        wheelbase_mm=7500.0,
        max_kingpin_load_kg=11500.0,
        max_bogie_load_kg=24000.0,
        tare_weight_kg=3900.0
    ),
    "FLATBED_13_6M": VehicleSpecification(
        vehicle_type="FLATBED_13_6M",
        name="Standard 13.6m Mega Flatbed Articulated Trailer",
        internal_length_mm=13600.0,
        internal_width_mm=2450.0,
        internal_height_mm=2700.0,
        max_payload_kg=24000.0,
        wheelbase_mm=8200.0,
        max_kingpin_load_kg=11500.0,
        max_bogie_load_kg=24000.0,
        tare_weight_kg=7200.0
    ),
    "LOW_LOADER": VehicleSpecification(
        vehicle_type="LOW_LOADER",
        name="Extendable Low Loader / Stepframe Trailer",
        internal_length_mm=18000.0,
        internal_width_mm=2550.0,
        internal_height_mm=3200.0,
        max_payload_kg=45000.0,
        wheelbase_mm=11000.0,
        max_kingpin_load_kg=18000.0,
        max_bogie_load_kg=36000.0,
        tare_weight_kg=11500.0
    )
}


@dataclass
class CargoPackage:
    """An assembly or bundle of structural parts ready for loading."""
    package_id: str
    assembly_mark: str
    length_mm: float
    width_mm: float
    height_mm: float
    weight_kg: float
    quantity: int = 1
    phase: int = 1
    allow_flat_rotation: bool = True
    color_hex: str = "#38bdf8"


@dataclass
class PackedCargoItem:
    """Position and orientation of a package placed inside the vehicle envelope."""
    package_id: str
    assembly_mark: str
    x: float             # Longitudinal distance from front headboard (mm)
    y: float             # Lateral distance from trailer left edge (mm)
    z: float             # Height from deck floor (mm)
    placed_l: float      # Actual placed length
    placed_w: float      # Actual placed width
    placed_h: float      # Actual placed height
    weight_kg: float
    tier: int            # Layer stacking level (0 = bottom deck)
    color_hex: str


@dataclass
class TruckLoadResult:
    """Comprehensive transport manifest and axle load balance analysis."""
    vehicle: VehicleSpecification
    packed_items: List[PackedCargoItem]
    unpacked_items: List[CargoPackage]
    total_cargo_weight_kg: float
    payload_utilization_pct: float
    volume_utilization_pct: float
    cog_x_mm: float                     # CoG from front headboard (mm)
    cog_y_mm: float                     # CoG from trailer centerline (mm)
    cog_z_mm: float                     # CoG above deck floor (mm)
    kingpin_load_kg: float              # Load transferred to fifth wheel / tractor
    bogie_load_kg: float                # Load on trailer rear tri-axle group
    axle_balance_status: str            # "BALANCED", "OVERLOAD_KINGPIN", "OVERLOAD_BOGIE", "OVERWEIGHT"
    manifest_csv: str
    summary_text: str


class TruckPackingOptimizer:
    """Heuristic 3D layer packing engine for structural steel logistics."""

    @staticmethod
    def pack_transport(
        packages: List[CargoPackage],
        vehicle: Optional[VehicleSpecification] = None,
        pack_by_phase: bool = False
    ) -> TruckLoadResult:
        if vehicle is None:
            vehicle = STANDARD_VEHICLES["FLATBED_13_6M"]

        # Flatten package instances by quantity
        item_pool: List[CargoPackage] = []
        for p in packages:
            for q in range(max(1, p.quantity)):
                item_pool.append(CargoPackage(
                    package_id=f"{p.package_id}_{q+1}" if p.quantity > 1 else p.package_id,
                    assembly_mark=p.assembly_mark,
                    length_mm=p.length_mm,
                    width_mm=p.width_mm,
                    height_mm=p.height_mm,
                    weight_kg=p.weight_kg,
                    quantity=1,
                    phase=p.phase,
                    allow_flat_rotation=p.allow_flat_rotation,
                    color_hex=p.color_hex
                ))

        # Sort criteria: Phase (if enabled) then descending Volume / Weight
        if pack_by_phase:
            item_pool.sort(key=lambda it: (it.phase, -(it.length_mm * it.width_mm * it.height_mm)), reverse=False)
        else:
            item_pool.sort(key=lambda it: -(it.length_mm * it.width_mm * it.height_mm))

        v_len = vehicle.internal_length_mm
        v_wid = vehicle.internal_width_mm
        v_hgt = vehicle.internal_height_mm
        max_wt = vehicle.max_payload_kg

        packed_items: List[PackedCargoItem] = []
        unpacked_items: List[CargoPackage] = []
        curr_weight = 0.0

        # Simple 3D Level-First-Fit packing
        cur_x = 0.0
        cur_y = 0.0
        cur_z = 0.0
        row_max_w = 0.0
        layer_max_h = 0.0
        tier = 0

        for item in item_pool:
            if curr_weight + item.weight_kg > max_wt:
                unpacked_items.append(item)
                continue

            # Candidate orientations
            orientations = [(item.length_mm, item.width_mm, item.height_mm)]
            if item.allow_flat_rotation:
                orientations.append((item.width_mm, item.length_mm, item.height_mm))

            placed = False
            for cand_l, cand_w, cand_h in orientations:
                if cand_l > v_len or cand_w > v_wid or cand_h > v_hgt:
                    continue

                # Check if fits in current row along X
                if cur_x + cand_l <= v_len and cur_y + cand_w <= v_wid and cur_z + cand_h <= v_hgt:
                    # Place here
                    packed_items.append(PackedCargoItem(
                        package_id=item.package_id,
                        assembly_mark=item.assembly_mark,
                        x=round(cur_x, 1),
                        y=round(cur_y, 1),
                        z=round(cur_z, 1),
                        placed_l=round(cand_l, 1),
                        placed_w=round(cand_w, 1),
                        placed_h=round(cand_h, 1),
                        weight_kg=item.weight_kg,
                        tier=tier,
                        color_hex=item.color_hex
                    ))
                    cur_x += cand_l + 50.0  # 50 mm strapping clearance
                    row_max_w = max(row_max_w, cand_w)
                    layer_max_h = max(layer_max_h, cand_h)
                    curr_weight += item.weight_kg
                    placed = True
                    break

                # Try wrapping to next lateral lane (along Y)
                elif cur_y + row_max_w + cand_w <= v_wid and cur_z + cand_h <= v_hgt:
                    cur_y += row_max_w + 50.0
                    cur_x = 0.0
                    row_max_w = cand_w
                    packed_items.append(PackedCargoItem(
                        package_id=item.package_id,
                        assembly_mark=item.assembly_mark,
                        x=round(cur_x, 1),
                        y=round(cur_y, 1),
                        z=round(cur_z, 1),
                        placed_l=round(cand_l, 1),
                        placed_w=round(cand_w, 1),
                        placed_h=round(cand_h, 1),
                        weight_kg=item.weight_kg,
                        tier=tier,
                        color_hex=item.color_hex
                    ))
                    cur_x += cand_l + 50.0
                    layer_max_h = max(layer_max_h, cand_h)
                    curr_weight += item.weight_kg
                    placed = True
                    break

                # Try wrapping to next vertical layer (along Z)
                elif cur_z + layer_max_h + cand_h <= v_hgt:
                    cur_z += layer_max_h + 30.0  # 30 mm timber dunnage
                    cur_x = 0.0
                    cur_y = 0.0
                    row_max_w = cand_w
                    layer_max_h = cand_h
                    tier += 1
                    packed_items.append(PackedCargoItem(
                        package_id=item.package_id,
                        assembly_mark=item.assembly_mark,
                        x=round(cur_x, 1),
                        y=round(cur_y, 1),
                        z=round(cur_z, 1),
                        placed_l=round(cand_l, 1),
                        placed_w=round(cand_w, 1),
                        placed_h=round(cand_h, 1),
                        weight_kg=item.weight_kg,
                        tier=tier,
                        color_hex=item.color_hex
                    ))
                    cur_x += cand_l + 50.0
                    curr_weight += item.weight_kg
                    placed = True
                    break

            if not placed:
                unpacked_items.append(item)

        # 3D Center of Gravity (CoG)
        cog_x = 0.0
        cog_y = 0.0
        cog_z = 0.0
        total_vol_m3 = 0.0

        if curr_weight > 0.0:
            sum_mx = sum(it.weight_kg * (it.x + it.placed_l / 2.0) for it in packed_items)
            sum_my = sum(it.weight_kg * (it.y + it.placed_w / 2.0 - v_wid / 2.0) for it in packed_items)
            sum_mz = sum(it.weight_kg * (it.z + it.placed_h / 2.0) for it in packed_items)
            cog_x = sum_mx / curr_weight
            cog_y = sum_my / curr_weight
            cog_z = sum_mz / curr_weight

            total_vol_m3 = sum(it.placed_l * it.placed_w * it.placed_h for it in packed_items) * 1e-9

        # Trailer volume
        trailer_vol_m3 = (v_len * v_wid * v_hgt) * 1e-9
        vol_util_pct = (total_vol_m3 / trailer_vol_m3 * 100.0) if trailer_vol_m3 > 0 else 0.0
        pay_util_pct = (curr_weight / max_wt * 100.0) if max_wt > 0 else 0.0

        # Axle Load Split Calculation
        # Kingpin (fifth wheel) is at X = 1.0 m from front headboard
        # Rear bogie center is at X = 1.0 + wheelbase
        x_kingpin = 1000.0
        wb = max(1000.0, vehicle.wheelbase_mm)
        dist_from_kingpin = max(0.0, cog_x - x_kingpin)
        bogie_fraction = min(1.0, max(0.0, dist_from_kingpin / wb))
        kingpin_fraction = 1.0 - bogie_fraction

        kingpin_load = round(curr_weight * kingpin_fraction + 0.3 * vehicle.tare_weight_kg, 1)
        bogie_load = round(curr_weight * bogie_fraction + 0.7 * vehicle.tare_weight_kg, 1)

        # Status check
        if curr_weight > max_wt:
            balance_status = "PAYLOAD_EXCEEDED"
        elif kingpin_load > vehicle.max_kingpin_load_kg:
            balance_status = "OVERLOAD_KINGPIN"
        elif bogie_load > vehicle.max_bogie_load_kg:
            balance_status = "OVERLOAD_BOGIE"
        else:
            balance_status = "BALANCED"

        # Generate Manifest CSV & Summary
        csv_lines = ["Index,PackageID,Mark,X_mm,Y_mm,Z_mm,Length_mm,Width_mm,Height_mm,Weight_kg,Tier"]
        for idx, it in enumerate(packed_items, start=1):
            csv_lines.append(
                f"{idx},{it.package_id},{it.assembly_mark},{it.x:.0f},{it.y:.0f},{it.z:.0f},"
                f"{it.placed_l:.0f},{it.placed_w:.0f},{it.placed_h:.0f},{it.weight_kg:.1f},{it.tier}"
            )
        manifest_csv = "\n".join(csv_lines)

        summary_text = (
            f"TEKLA STRUCTURES SHIPPING & TRUCK PACKING MANIFEST\n"
            f"Vehicle: {vehicle.name} ({vehicle.vehicle_type})\n"
            f"Envelope: {v_len:.0f} x {v_wid:.0f} x {v_hgt:.0f} mm\n"
            f"Max Legal Payload: {max_wt:,.0f} kg\n"
            f"Loaded Cargo Weight: {curr_weight:,.1f} kg ({pay_util_pct:.1f}%)\n"
            f"Loaded Cargo Volume: {total_vol_m3:.2f} m\u00b3 ({vol_util_pct:.1f}%)\n"
            f"Center of Gravity (X, Y, Z): ({cog_x:.0f}, {cog_y:.0f}, {cog_z:.0f}) mm\n"
            f"Kingpin Axle Load: {kingpin_load:,.1f} kg (Max: {vehicle.max_kingpin_load_kg:,.0f} kg)\n"
            f"Rear Bogie Axle Load: {bogie_load:,.1f} kg (Max: {vehicle.max_bogie_load_kg:,.0f} kg)\n"
            f"Axle Distribution Status: {balance_status}\n"
            f"Packages Loaded: {len(packed_items)} | Unpacked: {len(unpacked_items)}\n"
        )

        return TruckLoadResult(
            vehicle=vehicle,
            packed_items=packed_items,
            unpacked_items=unpacked_items,
            total_cargo_weight_kg=round(curr_weight, 1),
            payload_utilization_pct=round(pay_util_pct, 1),
            volume_utilization_pct=round(vol_util_pct, 1),
            cog_x_mm=round(cog_x, 1),
            cog_y_mm=round(cog_y, 1),
            cog_z_mm=round(cog_z, 1),
            kingpin_load_kg=kingpin_load,
            bogie_load_kg=bogie_load,
            axle_balance_status=balance_status,
            manifest_csv=manifest_csv,
            summary_text=summary_text
        )

    @staticmethod
    def extract_assemblies_for_transport(scene_objects: List[Dict[str, Any]]) -> List[CargoPackage]:
        """Gathers assemblies and structural parts from the 3D model for shipping optimization."""
        packages: List[CargoPackage] = []
        for idx, obj in enumerate(scene_objects):
            obj_type = str(obj.get("type", "")).upper()
            if obj_type in ("BEAM", "COLUMN", "CONTOUR_PLATE", "MEMBER", "POLYBEAM"):
                dx = float(obj.get("dx", 6000.0))
                dy = float(obj.get("dy", 200.0))
                dz = float(obj.get("dz", 300.0))
                l = max(dx, dy, dz)
                w = sorted([dx, dy, dz])[1]
                h = min(dx, dy, dz)
                # Density approx 7850 kg/m3 for structural steel
                wt = max(15.0, (l * w * h * 1e-9 * 7850.0 * 0.25))  # Profile hollow fill factor ~25%
                mark = str(obj.get("name", obj.get("id", f"ASS_{idx+1}")))
                phase = int(obj.get("phase", 1))

                packages.append(CargoPackage(
                    package_id=f"PKG_{obj.get('id', idx+1)}",
                    assembly_mark=mark,
                    length_mm=round(l, 1),
                    width_mm=round(w, 1),
                    height_mm=round(h, 1),
                    weight_kg=round(wt, 1),
                    quantity=1,
                    phase=phase,
                    allow_flat_rotation=True,
                    color_hex="#38bdf8" if "COL" in mark.upper() else "#fbbf24"
                ))
        return packages
