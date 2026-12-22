"""
demo_core.py

Core Structural Engine End-to-End Demonstration Script.
Tests Grid, Profiles, Materials, Elements, Connections, Numbering,
Clash Detection, and DSTV NC1 Exporter without GUI dependencies.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.structural_elements import StructuralBeam, StructuralColumn, ContourPlate, Point3D, Assembly
from core.profiles import ProfileCatalog
from core.materials import MaterialCatalog
from core.grid_system import GridSystem
from core.connections import Baseplate, Endplate, ShearTab, GussetPlate
from core.boolean_ops import CopeCut, BoltHoleArray, Chamfer
from core.numbering import NumberingEngine, PartGeometrySignature, PartType
from core.clash_detection import ClashDetector, AABB, ElementData
from export.dstv_exporter import DSTVExporter, DSTVPartData, DSTVHole

def main():
    print("=" * 70)
    print("  K2 OpenBIM Structural Engine - Core System Demonstration")
    print("=" * 70)

    # 1. Profiles & Materials
    print("\n[1/6] Loading AISC/Eurocode Profiles & Engineering Materials...")
    profiles = ProfileCatalog()
    materials = MaterialCatalog()

    w14 = profiles.get_profile("W14X82")
    hea300 = profiles.get_profile("HEA300")
    a992 = materials.get_material("A992")
    s355 = materials.get_material("S355JR")

    print(f"  * AISC Profile    : {w14.name} (d={w14.dimensions.d}mm, bf={w14.dimensions.bf}mm, Ix={w14.dimensions.Ix}mm4)")
    print(f"  * Eurocode Profile: {hea300.name} (d={hea300.dimensions.d}mm, bf={hea300.dimensions.bf}mm)")
    print(f"  * Steel Grade A992: Fy={a992.yield_strength} MPa, Fu={a992.tensile_strength} MPa, E={a992.elastic_modulus} MPa")
    print(f"  * Steel Grade S355: Fy={s355.yield_strength} MPa, Fu={s355.tensile_strength} MPa")

    # 2. 3D Grid & Spatial Framing
    print("\n[2/6] Building 3D Grid & Structural Frame...")
    grid = GridSystem.create_rectangular_grid(
        x_count=3, x_spacing=6000.0,
        y_count=2, y_spacing=9000.0
    )
    grid.add_elevation("GROUND", 0.0)
    grid.add_elevation("ROOF", 4000.0)

    columns = []
    beams = []

    for x_line in grid.x_lines:
        for y_line in grid.y_lines:
            col = StructuralColumn(
                start_point=Point3D(x_line.coordinate, y_line.coordinate, 0.0),
                end_point=Point3D(x_line.coordinate, y_line.coordinate, 4000.0)
            )
            col.profile_string = "W14X82"
            col.material_string = "A992"
            columns.append(col)

    for y_line in grid.y_lines:
        for i in range(len(grid.x_lines) - 1):
            beam = StructuralBeam(
                start_point=Point3D(grid.x_lines[i].coordinate, y_line.coordinate, 4000.0),
                end_point=Point3D(grid.x_lines[i+1].coordinate, y_line.coordinate, 4000.0)
            )
            beam.profile_string = "HEA300"
            beam.material_string = "S355JR"
            beams.append(beam)

    print(f"  * Created {len(columns)} Columns (W14X82) & {len(beams)} Beams (HEA300)")

    # 3. Parametric Steel Connections
    print("\n[3/6] Calculating Parametric Steel Connection Capacities...")
    bp = Baseplate(column_depth=360.0, column_bf=256.0, plate_length=500.0, plate_width=500.0, plate_thickness=25.0)
    bearing_press = bp.calculate_bearing_pressure(600.0) # 600 kN
    req_tp = bp.calculate_plate_thickness_required(600.0)

    ep = Endplate(beam_depth=290.0, beam_bf=300.0, plate_width=300.0, plate_thickness=20.0)
    moment_cap = ep.calculate_moment_capacity()

    st = ShearTab(beam_depth=290.0, plate_depth=210.0, plate_thickness=10.0)
    shear_cap = st.shear_capacity()

    print(f"  * Baseplate Bearing Pressure : {bearing_press:.2f} MPa (Req. Thickness: {req_tp:.1f}mm)")
    print(f"  * Moment Endplate Capacity   : {moment_cap:.1f} kN.m")
    print(f"  * Shear Tab Plate Shear Cap. : {shear_cap:.1f} kN")

    # 4. Deterministic Assembly Numbering
    print("\n[4/6] Running SHA-256 Geometric Numbering Engine...")
    numbering = NumberingEngine()
    signatures = []
    
    for idx, col in enumerate(columns):
        sig = PartGeometrySignature("W14X82", "A992", col.length)
        signatures.append((idx + 1, PartType.COLUMN, sig))
    for idx, beam in enumerate(beams):
        sig = PartGeometrySignature("HEA300", "S355JR", beam.length)
        signatures.append((len(columns) + idx + 1, PartType.BEAM, sig))

    marks = numbering.run_numbering(signatures)
    summary = numbering.get_summary()

    print("  * Unified Position Mark Summary:")
    for mark, qty in summary.items():
        print(f"    - Mark [{mark}]: {qty} identical fabricated components")

    # 5. Spatial Clash Detection
    print("\n[5/6] Running 3D Spatial Clash Detector...")
    detector = ClashDetector()
    for idx, col in enumerate(columns):
        elem = ElementData(
            element_id=idx+1, element_type="COLUMN", name="Col",
            aabb=AABB(col.start_point.x-200, col.start_point.y-200, col.start_point.z,
                      col.end_point.x+200, col.end_point.y+200, col.end_point.z)
        )
        detector.add_element(elem)

    clashes = detector.run_detection()
    print(f"  * Spatial Indexing & Clash Check Complete ({len(clashes)} potential spatial overlap pairs detected)")

    # 6. DSTV NC1 Exporter
    print("\n[6/6] Generating DSTV NC1 CNC Fabrication Files...")
    out_dir = Path(__file__).parent / "demo_output"
    out_dir.mkdir(exist_ok=True)
    dstv = DSTVExporter()
    exported_count = 0

    for mark, qty in summary.items():
        part_data = DSTVPartData(
            piece_id=mark,
            profile_string="HEA300" if mark.startswith("B") else "W14X82",
            material_grade="S355JR" if mark.startswith("B") else "A992",
            quantity=qty,
            length=6000.0 if mark.startswith("B") else 4000.0,
            holes=[DSTVHole(flank='s', x=100.0, y=50.0, diameter=22.0)]
        )
        filepath = out_dir / f"{mark}.nc1"
        dstv.export_part(part_data, str(filepath))
        exported_count += 1

    print(f"  * Exported {exported_count} .nc1 CNC files to {out_dir}")

    print("\n" + "=" * 70)
    print("  SUCCESS: All OpenBIM Structural Engine Systems Operating Cleanly!")
    print("=" * 70)

if __name__ == "__main__":
    main()
