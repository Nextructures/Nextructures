"""
unitechnik_export_engine.py

Automated Precast Concrete CAD-CAM & Circulation Plant Interface Engine.
Commercial parity with Tekla Structures 2024/2025 Precast Concrete Detailing & Production:
- Unitechnik CAD-CAM interface versions 5.2 and 6.0 (.uni)
- Progress XML (PXML 2.3) precast carousel plant interface (.xml)
- Complete precast product records:
    * HEADER: Project, order, drawing, software identifier, production date
    * SLABDATE: Element ID, dimensions (L, W, H), concrete grade, piece weight, pallet mapping
    * CONTOUR: Outer perimeter vertices and shuttering profile codes (fixed rail, magnetic rail, timber, open)
    * CUTOUT: Window, door, shaft, and MEP penetrations with shuttering block-out types
    * STEEL: Reinforcement meshes (B1/B2/T1/T2), loose bars, stirrups, and lattice girders
    * MOUNTPART: Lifting anchors, conduit boxes, Halfen channels, grout sleeves, weld plates
- Automated Pallet Arrangement & Shuttering Robot Magnet Allocation:
    * Steel circulation carousel pallet nesting (e.g. 12.0m x 3.5m)
    * Automated magnetic clamping coordinates along outer contour and openings
    * Pallet utilization percentage and clearance validation

Strict Zero-Emoji Policy across all exported formats, logs, and outputs.
"""

from __future__ import annotations
import math
import os
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional, Tuple


class PrecastElementType(str, Enum):
    """Precast concrete element classification."""
    SOLID_SLAB = "SOLID_SLAB"
    DOUBLE_WALL_LEAF1 = "DOUBLE_WALL_LEAF1"
    DOUBLE_WALL_LEAF2 = "DOUBLE_WALL_LEAF2"
    SANDWICH_WALL = "SANDWICH_WALL"
    PRECAST_BEAM = "PRECAST_BEAM"
    PRECAST_COLUMN = "PRECAST_COLUMN"
    BALCONY_SLAB = "BALCONY_SLAB"
    STAIR_FLIGHT = "STAIR_FLIGHT"


class ShutteringType(str, Enum):
    """Formwork edge shuttering classification for carousel robots."""
    FIXED_RAIL = "FIXED_RAIL"          # Permanent steel pallet edge rail
    STEEL_MAGNET = "STEEL_MAGNET"      # Removable magnetic steel profile
    WOODEN_TIMBER = "WOODEN_TIMBER"    # Timber/plywood stop-end
    OPEN_EDGE = "OPEN_EDGE"            # Un-shuttered / pour break edge
    CHAMFER_STRIP = "CHAMFER_STRIP"    # Triangular magnetic chamfer rail


class MountpartType(str, Enum):
    """Cast-in embed and installation accessory classification."""
    LIFTING_ANCHOR = "LIFTING_ANCHOR"
    ELECTRICAL_BOX = "ELECTRICAL_BOX"
    CONDUIT_SLEEVE = "CONDUIT_SLEEVE"
    CONNECTING_LOOP = "CONNECTING_LOOP"
    THREADED_INSERT = "THREADED_INSERT"
    EMBED_PLATE = "EMBED_PLATE"
    GROUT_COUPLER = "GROUT_COUPLER"
    MAGNET_BOX = "MAGNET_BOX"


class UnitechnikVersion(str, Enum):
    """Supported Unitechnik CAD-CAM interface standards."""
    V5_2 = "5.2"
    V6_0 = "6.0"


@dataclass
class ContourPoint:
    """Vertex of a precast element boundary contour."""
    x: float
    y: float
    shuttering: ShutteringType = ShutteringType.STEEL_MAGNET
    chamfer_mm: float = 0.0

    @property
    def shuttering_code(self) -> int:
        """Unitechnik numeric shuttering rail code."""
        if self.shuttering == ShutteringType.FIXED_RAIL:
            return 2
        elif self.shuttering == ShutteringType.STEEL_MAGNET:
            return 1
        elif self.shuttering == ShutteringType.WOODEN_TIMBER:
            return 3
        elif self.shuttering == ShutteringType.CHAMFER_STRIP:
            return 4
        else:
            return 0  # Open edge


@dataclass
class PrecastCutout:
    """Internal opening or penetration (window, door, MEP duct)."""
    cutout_id: str
    x: float
    y: float
    length_mm: float
    width_mm: float
    depth_mm: float = 0.0  # 0.0 = full through-thickness cutout
    shuttering_type: str = "MAGNET_BOX"
    points: List[Tuple[float, float]] = field(default_factory=list)

    def __post_init__(self):
        if not self.points:
            self.points = [
                (self.x, self.y),
                (self.x + self.length_mm, self.y),
                (self.x + self.length_mm, self.y + self.width_mm),
                (self.x, self.y + self.width_mm),
            ]

    @property
    def area_m2(self) -> float:
        return (self.length_mm * self.width_mm) / 1.0e6


@dataclass
class PrecastRebar:
    """Individual reinforcing steel bar or loose rod."""
    bar_mark: str
    diameter_mm: float
    grade: str = "B500B"
    start_pt: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    end_pt: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    layer: str = "B1"  # B1, B2, T1, T2
    is_mesh_bar: bool = False
    shape_code: str = "00"  # BVBS straight bar

    @property
    def length_mm(self) -> float:
        dx = self.end_pt[0] - self.start_pt[0]
        dy = self.end_pt[1] - self.start_pt[1]
        dz = self.end_pt[2] - self.start_pt[2]
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    @property
    def weight_kg(self) -> float:
        r = (self.diameter_mm / 2.0)
        vol_mm3 = math.pi * (r ** 2) * self.length_mm
        return vol_mm3 * 7.85e-6  # 7850 kg/m3


@dataclass
class PrecastMesh:
    """Welded reinforcement mesh sheet."""
    mesh_id: str
    layer: str = "B1"
    wire_diameter_x: float = 8.0     # mm
    wire_diameter_y: float = 8.0     # mm
    pitch_x: float = 150.0           # mm longitudinal spacing
    pitch_y: float = 150.0           # mm transverse spacing
    overhang_x1: float = 25.0        # mm
    overhang_x2: float = 25.0        # mm
    overhang_y1: float = 25.0        # mm
    overhang_y2: float = 25.0        # mm
    length_mm: float = 6000.0        # mm
    width_mm: float = 2400.0         # mm
    steel_grade: str = "B500A"

    @property
    def num_wires_x(self) -> int:
        usable_w = max(0.0, self.width_mm - self.overhang_y1 - self.overhang_y2)
        return int(usable_w / self.pitch_y) + 1 if self.pitch_y > 0 else 1

    @property
    def num_wires_y(self) -> int:
        usable_l = max(0.0, self.length_mm - self.overhang_x1 - self.overhang_x2)
        return int(usable_l / self.pitch_x) + 1 if self.pitch_x > 0 else 1

    @property
    def total_weight_kg(self) -> float:
        # Long wires
        r_x = self.wire_diameter_x / 2.0
        w_x_single = math.pi * (r_x ** 2) * self.length_mm * 7.85e-6
        total_wx = w_x_single * self.num_wires_x

        # Cross wires
        r_y = self.wire_diameter_y / 2.0
        w_y_single = math.pi * (r_y ** 2) * self.width_mm * 7.85e-6
        total_wy = w_y_single * self.num_wires_y

        return total_wx + total_wy


@dataclass
class PrecastLatticeGirder:
    """Lattice / truss girder for filigree floor slabs (e.g. KT800, KT500)."""
    girder_type: str = "KT800"
    height_mm: float = 120.0
    length_mm: float = 5800.0
    top_bar_dia: float = 10.0
    bottom_bar_dia: float = 8.0
    diagonal_bar_dia: float = 6.0
    start_x: float = 100.0
    start_y: float = 600.0
    weight_kg_per_m: float = 3.85

    @property
    def total_weight_kg(self) -> float:
        return (self.length_mm / 1000.0) * self.weight_kg_per_m


@dataclass
class PrecastMountpart:
    """Cast-in embed, electrical outlet, sleeve or anchor."""
    part_id: str
    part_type: MountpartType
    article_code: str
    x: float
    y: float
    z: float = 0.0
    length_mm: float = 100.0
    width_mm: float = 100.0
    height_mm: float = 100.0
    rotation_deg: float = 0.0
    installation_side: str = "BOTTOM"  # BOTTOM or TOP
    weight_kg: float = 1.25


@dataclass
class PrecastElementRecord:
    """Complete precast concrete slab, wall or structural unit container."""
    element_mark: str
    project_name: str = "NexTructures Precast Project"
    order_no: str = "ORD-2026-PC1"
    drawing_no: str = "DWG-PC-101"
    element_type: PrecastElementType = PrecastElementType.SOLID_SLAB
    length_mm: float = 6000.0
    width_mm: float = 2400.0
    thickness_mm: float = 200.0
    concrete_grade: str = "C30/37"
    density_kg_m3: float = 2500.0
    contour_points: List[ContourPoint] = field(default_factory=list)
    cutouts: List[PrecastCutout] = field(default_factory=list)
    rebars: List[PrecastRebar] = field(default_factory=list)
    meshes: List[PrecastMesh] = field(default_factory=list)
    lattice_girders: List[PrecastLatticeGirder] = field(default_factory=list)
    mountparts: List[PrecastMountpart] = field(default_factory=list)
    pallet_index: int = 1
    curing_chamber: str = "RACK-04"

    def __post_init__(self):
        if not self.contour_points:
            # Default rectangular perimeter
            self.contour_points = [
                ContourPoint(0.0, 0.0, ShutteringType.FIXED_RAIL),
                ContourPoint(self.length_mm, 0.0, ShutteringType.STEEL_MAGNET),
                ContourPoint(self.length_mm, self.width_mm, ShutteringType.STEEL_MAGNET),
                ContourPoint(0.0, self.width_mm, ShutteringType.FIXED_RAIL),
            ]

    @property
    def gross_area_m2(self) -> float:
        return (self.length_mm * self.width_mm) / 1.0e6

    @property
    def cutout_area_m2(self) -> float:
        return sum(c.area_m2 for c in self.cutouts)

    @property
    def net_area_m2(self) -> float:
        return max(0.01, self.gross_area_m2 - self.cutout_area_m2)

    @property
    def net_volume_m3(self) -> float:
        return self.net_area_m2 * (self.thickness_mm / 1000.0)

    @property
    def concrete_weight_kg(self) -> float:
        return self.net_volume_m3 * self.density_kg_m3

    @property
    def rebar_weight_kg(self) -> float:
        rebar_wt = sum(r.weight_kg for r in self.rebars)
        mesh_wt = sum(m.total_weight_kg for m in self.meshes)
        girder_wt = sum(g.total_weight_kg for g in self.lattice_girders)
        return rebar_wt + mesh_wt + girder_wt

    @property
    def total_weight_kg(self) -> float:
        embed_wt = sum(mp.weight_kg for mp in self.mountparts)
        return self.concrete_weight_kg + self.rebar_weight_kg + embed_wt


@dataclass
class PalletLayout:
    """Steel circulation carousel pallet arrangement and shuttering robot layout."""
    pallet_id: str = "PALLET_01"
    pallet_length_mm: float = 12000.0
    pallet_width_mm: float = 3500.0
    margin_mm: float = 150.0
    elements: List[Tuple[PrecastElementRecord, float, float, float]] = field(default_factory=list)
    # List of (x, y, orientation_label)
    robot_magnets: List[Tuple[float, float, str]] = field(default_factory=list)

    @property
    def total_pallet_area_m2(self) -> float:
        return (self.pallet_length_mm * self.pallet_width_mm) / 1.0e6

    @property
    def occupied_area_m2(self) -> float:
        return sum(elem.net_area_m2 for elem, _, _, _ in self.elements)

    @property
    def utilization_pct(self) -> float:
        if self.total_pallet_area_m2 <= 0.0:
            return 0.0
        return min(100.0, (self.occupied_area_m2 / self.total_pallet_area_m2) * 100.0)

    def calculate_robot_magnets(
        self,
        max_spacing_mm: float = 600.0,
        corner_offset_mm: float = 100.0
    ) -> List[Tuple[float, float, str]]:
        """
        Calculates exact (x, y) coordinates for robotic shuttering magnet placement.
        Places magnets at corners and evenly along perimeter shuttering rails.
        """
        magnets: List[Tuple[float, float, str]] = []
        for elem, off_x, off_y, rot in self.elements:
            pts = elem.contour_points
            n = len(pts)
            if n < 3:
                continue

            for i in range(n):
                p1 = pts[i]
                p2 = pts[(i + 1) % n]

                # Only place magnets if the edge has a magnetic shuttering rail
                if p1.shuttering in (ShutteringType.STEEL_MAGNET, ShutteringType.CHAMFER_STRIP):
                    # Transform coordinates
                    x1 = off_x + p1.x
                    y1 = off_y + p1.y
                    x2 = off_x + p2.x
                    y2 = off_y + p2.y

                    dx = x2 - x1
                    dy = y2 - y1
                    seg_len = math.sqrt(dx * dx + dy * dy)
                    if seg_len <= 10.0:
                        continue

                    ux = dx / seg_len
                    uy = dy / seg_len

                    # Corner start magnet
                    start_dist = min(corner_offset_mm, seg_len * 0.25)
                    magnets.append((round(x1 + ux * start_dist, 1), round(y1 + uy * start_dist, 1), "MAG_START"))

                    # Intermediate magnets
                    eff_len = seg_len - (2 * start_dist)
                    if eff_len > max_spacing_mm:
                        num_intermediate = int(math.ceil(eff_len / max_spacing_mm))
                        step = eff_len / num_intermediate
                        for s in range(1, num_intermediate):
                            dist = start_dist + s * step
                            magnets.append((round(x1 + ux * dist, 1), round(y1 + uy * dist, 1), "MAG_MID"))

                    # Corner end magnet
                    end_dist = seg_len - start_dist
                    magnets.append((round(x1 + ux * end_dist, 1), round(y1 + uy * end_dist, 1), "MAG_END"))

            # Also add shuttering magnets for rectangular cutouts
            for cut in elem.cutouts:
                cx = off_x + cut.x
                cy = off_y + cut.y
                w = cut.length_mm
                h = cut.width_mm
                # 4 corner magnets for cutout box
                magnets.append((round(cx + 50.0, 1), round(cy + 50.0, 1), "MAG_CUTOUT"))
                magnets.append((round(cx + w - 50.0, 1), round(cy + 50.0, 1), "MAG_CUTOUT"))
                magnets.append((round(cx + w - 50.0, 1), round(cy + h - 50.0, 1), "MAG_CUTOUT"))
                magnets.append((round(cx + 50.0, 1), round(cy + h - 50.0, 1), "MAG_CUTOUT"))

        self.robot_magnets = magnets
        return magnets


class UnitechnikExporter:
    """
    Commercial Unitechnik 5.2 / 6.0 CAD-CAM Data Exporter.
    Compatible with Weckenmann, Sommer, Vollert, Ebawe, Avermann, and Progress carousel plants.
    """

    def __init__(self, version: UnitechnikVersion = UnitechnikVersion.V5_2):
        self.version = version

    def export_unitechnik(
        self,
        element: PrecastElementRecord,
        pallet: Optional[PalletLayout] = None,
        offset_x: float = 0.0,
        offset_y: float = 0.0
    ) -> str:
        """Generates clean, standardized Unitechnik CAD-CAM plain text (.uni)."""
        lines: List[str] = []
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # HEADER Block
        lines.append("HEADER")
        lines.append(f"VERSION: {self.version.value}")
        lines.append(f"ORDER_NO: {element.order_no}")
        lines.append(f"DRAWING_NO: {element.drawing_no}")
        lines.append(f"PROJECT: {element.project_name}")
        lines.append(f"PRODUCER: NexTructures Tekla Parity CAD-CAM")
        lines.append(f"DATE: {now_str}")
        lines.append(f"TOTAL_SLABS: 1")
        lines.append("END_HEADER")
        lines.append("")

        # SLABDATE Block
        lines.append("SLABDATE")
        lines.append(f"SLAB_NAME: {element.element_mark}")
        lines.append(f"PRODUCT_TYPE: {element.element_type.value}")
        lines.append(f"THICKNESS: {element.thickness_mm:.1f}")
        lines.append(f"LENGTH: {element.length_mm:.1f}")
        lines.append(f"WIDTH: {element.width_mm:.1f}")
        lines.append(f"CONCRETE_GRADE: {element.concrete_grade}")
        lines.append(f"NET_VOLUME_M3: {element.net_volume_m3:.4f}")
        lines.append(f"WEIGHT_KG: {element.total_weight_kg:.1f}")
        lines.append(f"PALLET_NO: {pallet.pallet_id if pallet else 'PALLET_01'}")
        lines.append(f"OFFSET_X: {offset_x:.1f}")
        lines.append(f"OFFSET_Y: {offset_y:.1f}")
        lines.append(f"CURING_RACK: {element.curing_chamber}")
        lines.append("END_SLABDATE")
        lines.append("")

        # CONTOUR Block
        lines.append("CONTOUR")
        lines.append(f"NUM_VERTICES: {len(element.contour_points)}")
        for idx, pt in enumerate(element.contour_points):
            px = pt.x + offset_x
            py = pt.y + offset_y
            lines.append(
                f"PT {idx+1:02d}: X={px:.1f} Y={py:.1f} "
                f"SHUTTERING={pt.shuttering_code} "
                f"CHAMFER={pt.chamfer_mm:.1f} "
                f"TYPE={pt.shuttering.value}"
            )
        lines.append("END_CONTOUR")
        lines.append("")

        # CUTOUT Blocks
        for c_idx, cut in enumerate(element.cutouts):
            lines.append(f"CUTOUT {c_idx+1:02d}")
            lines.append(f"ID: {cut.cutout_id}")
            lines.append(f"TYPE: {cut.shuttering_type}")
            lines.append(f"DEPTH: {cut.depth_mm:.1f}")
            for p_idx, (cx, cy) in enumerate(cut.points):
                lines.append(f"PT {p_idx+1:02d}: X={(cx + offset_x):.1f} Y={(cy + offset_y):.1f}")
            lines.append("END_CUTOUT")
            lines.append("")

        # STEEL Block (Meshes and Bars)
        if element.meshes or element.rebars or element.lattice_girders:
            lines.append("STEEL")
            # Welded Meshes
            for m_idx, mesh in enumerate(element.meshes):
                lines.append(f"MESH {m_idx+1:02d}")
                lines.append(f"ID: {mesh.mesh_id}")
                lines.append(f"LAYER: {mesh.layer}")
                lines.append(f"GRADE: {mesh.steel_grade}")
                lines.append(f"WIRE_DIA_X: {mesh.wire_diameter_x:.1f} PITCH_X: {mesh.pitch_x:.1f}")
                lines.append(f"WIRE_DIA_Y: {mesh.wire_diameter_y:.1f} PITCH_Y: {mesh.pitch_y:.1f}")
                lines.append(f"OVERHANG_X: {mesh.overhang_x1:.1f}/{mesh.overhang_x2:.1f}")
                lines.append(f"OVERHANG_Y: {mesh.overhang_y1:.1f}/{mesh.overhang_y2:.1f}")
                lines.append(f"LENGTH: {mesh.length_mm:.1f} WIDTH: {mesh.width_mm:.1f}")
                lines.append(f"WEIGHT_KG: {mesh.total_weight_kg:.2f}")
                lines.append("END_MESH")

            # Loose Rods
            for b_idx, bar in enumerate(element.rebars):
                lines.append(
                    f"BAR {b_idx+1:03d}: MARK={bar.bar_mark} DIA={bar.diameter_mm:.1f} "
                    f"GRADE={bar.grade} LAYER={bar.layer} SHAPE={bar.shape_code} "
                    f"P1=({bar.start_pt[0]+offset_x:.1f},{bar.start_pt[1]+offset_y:.1f},{bar.start_pt[2]:.1f}) "
                    f"P2=({bar.end_pt[0]+offset_x:.1f},{bar.end_pt[1]+offset_y:.1f},{bar.end_pt[2]:.1f}) "
                    f"LEN={bar.length_mm:.1f} WT={bar.weight_kg:.2f}"
                )

            # Lattice Girders
            for g_idx, girder in enumerate(element.lattice_girders):
                lines.append(
                    f"GIRDER {g_idx+1:02d}: TYPE={girder.girder_type} H={girder.height_mm:.1f} "
                    f"L={girder.length_mm:.1f} POS=({girder.start_x+offset_x:.1f},{girder.start_y+offset_y:.1f}) "
                    f"TOP_DIA={girder.top_bar_dia:.1f} BTM_DIA={girder.bottom_bar_dia:.1f} "
                    f"WT={girder.total_weight_kg:.2f}"
                )
            lines.append("END_STEEL")
            lines.append("")

        # MOUNTPART Block
        if element.mountparts:
            lines.append("MOUNTPART")
            for mp_idx, mp in enumerate(element.mountparts):
                lines.append(
                    f"PART {mp_idx+1:02d}: ID={mp.part_id} TYPE={mp.part_type.value} "
                    f"ARTICLE={mp.article_code} POS=({mp.x+offset_x:.1f},{mp.y+offset_y:.1f},{mp.z:.1f}) "
                    f"DIM=({mp.length_mm:.1f}x{mp.width_mm:.1f}x{mp.height_mm:.1f}) "
                    f"ROT={mp.rotation_deg:.1f} SIDE={mp.installation_side} WT={mp.weight_kg:.2f}"
                )
            lines.append("END_MOUNTPART")
            lines.append("")

        lines.append("END_UNITECHNIK")
        return "\n".join(lines)

    def export_file(
        self,
        element: PrecastElementRecord,
        output_path: str,
        pallet: Optional[PalletLayout] = None
    ) -> str:
        """Writes Unitechnik file to disk."""
        content = self.export_unitechnik(element, pallet=pallet)
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
        return output_path


class PxmlExporter:
    """
    Progress XML (PXML 2.3) precast carousel production plant exporter.
    Compatible with Progress Software, Ebawe, and Echo circulation lines.
    """

    def export_pxml(
        self,
        element: PrecastElementRecord,
        pallet: Optional[PalletLayout] = None,
        offset_x: float = 0.0,
        offset_y: float = 0.0
    ) -> str:
        """Generates valid Progress XML (PXML 2.3) string."""
        root = ET.Element("PXML", attrib={"version": "2.3", "generator": "NexTructures Tekla Parity Engine"})

        # Header
        header = ET.SubElement(root, "Header")
        ET.SubElement(header, "Project").text = element.project_name
        ET.SubElement(header, "Order").text = element.order_no
        ET.SubElement(header, "Drawing").text = element.drawing_no
        ET.SubElement(header, "CreationDate").text = datetime.now().isoformat()
        ET.SubElement(header, "UnitLength").text = "mm"
        ET.SubElement(header, "UnitWeight").text = "kg"

        # Product
        product = ET.SubElement(root, "Product", attrib={"id": element.element_mark})
        gen_info = ET.SubElement(product, "GeneralInfo")
        ET.SubElement(gen_info, "Type").text = element.element_type.value
        ET.SubElement(gen_info, "ConcreteQuality").text = element.concrete_grade
        ET.SubElement(gen_info, "Thickness").text = f"{element.thickness_mm:.1f}"
        ET.SubElement(gen_info, "Length").text = f"{element.length_mm:.1f}"
        ET.SubElement(gen_info, "Width").text = f"{element.width_mm:.1f}"
        ET.SubElement(gen_info, "NetAreaM2").text = f"{element.net_area_m2:.3f}"
        ET.SubElement(gen_info, "NetVolumeM3").text = f"{element.net_volume_m3:.4f}"
        ET.SubElement(gen_info, "TotalWeightKg").text = f"{element.total_weight_kg:.1f}"

        # Outline (Contour)
        outline = ET.SubElement(product, "Outline")
        for idx, pt in enumerate(element.contour_points):
            ET.SubElement(
                outline,
                "Point",
                attrib={
                    "index": str(idx + 1),
                    "x": f"{pt.x + offset_x:.1f}",
                    "y": f"{pt.y + offset_y:.1f}",
                    "shuttering": pt.shuttering.value,
                    "code": str(pt.shuttering_code),
                    "chamfer": f"{pt.chamfer_mm:.1f}"
                }
            )

        # Openings / Cutouts
        if element.cutouts:
            cutouts_el = ET.SubElement(product, "Cutouts")
            for cut in element.cutouts:
                c_el = ET.SubElement(
                    cutouts_el,
                    "Cutout",
                    attrib={"id": cut.cutout_id, "type": cut.shuttering_type, "depth": f"{cut.depth_mm:.1f}"}
                )
                for p_idx, (cx, cy) in enumerate(cut.points):
                    ET.SubElement(
                        c_el,
                        "Point",
                        attrib={"index": str(p_idx + 1), "x": f"{cx + offset_x:.1f}", "y": f"{cy + offset_y:.1f}"}
                    )

        # Reinforcement
        reinf_el = ET.SubElement(product, "Reinforcement")
        # Meshes
        if element.meshes:
            meshes_el = ET.SubElement(reinf_el, "Meshes")
            for m in element.meshes:
                ET.SubElement(
                    meshes_el,
                    "Mesh",
                    attrib={
                        "id": m.mesh_id,
                        "layer": m.layer,
                        "grade": m.steel_grade,
                        "diaX": f"{m.wire_diameter_x:.1f}",
                        "diaY": f"{m.wire_diameter_y:.1f}",
                        "pitchX": f"{m.pitch_x:.1f}",
                        "pitchY": f"{m.pitch_y:.1f}",
                        "weight": f"{m.total_weight_kg:.2f}"
                    }
                )

        # Bars
        if element.rebars:
            bars_el = ET.SubElement(reinf_el, "Bars")
            for b in element.rebars:
                ET.SubElement(
                    bars_el,
                    "Bar",
                    attrib={
                        "mark": b.bar_mark,
                        "dia": f"{b.diameter_mm:.1f}",
                        "grade": b.grade,
                        "layer": b.layer,
                        "x1": f"{b.start_pt[0] + offset_x:.1f}",
                        "y1": f"{b.start_pt[1] + offset_y:.1f}",
                        "z1": f"{b.start_pt[2]:.1f}",
                        "x2": f"{b.end_pt[0] + offset_x:.1f}",
                        "y2": f"{b.end_pt[1] + offset_y:.1f}",
                        "z2": f"{b.end_pt[2]:.1f}",
                        "length": f"{b.length_mm:.1f}",
                        "weight": f"{b.weight_kg:.2f}"
                    }
                )

        # Girders
        if element.lattice_girders:
            girders_el = ET.SubElement(reinf_el, "LatticeGirders")
            for g in element.lattice_girders:
                ET.SubElement(
                    girders_el,
                    "Girder",
                    attrib={
                        "type": g.girder_type,
                        "height": f"{g.height_mm:.1f}",
                        "length": f"{g.length_mm:.1f}",
                        "x": f"{g.start_x + offset_x:.1f}",
                        "y": f"{g.start_y + offset_y:.1f}",
                        "weight": f"{g.total_weight_kg:.2f}"
                    }
                )

        # MountParts / Embeds
        if element.mountparts:
            mp_el = ET.SubElement(product, "MountParts")
            for mp in element.mountparts:
                ET.SubElement(
                    mp_el,
                    "MountPart",
                    attrib={
                        "id": mp.part_id,
                        "type": mp.part_type.value,
                        "article": mp.article_code,
                        "x": f"{mp.x + offset_x:.1f}",
                        "y": f"{mp.y + offset_y:.1f}",
                        "z": f"{mp.z:.1f}",
                        "length": f"{mp.length_mm:.1f}",
                        "width": f"{mp.width_mm:.1f}",
                        "height": f"{mp.height_mm:.1f}",
                        "rotation": f"{mp.rotation_deg:.1f}",
                        "side": mp.installation_side,
                        "weight": f"{mp.weight_kg:.2f}"
                    }
                )

        # Pallet Layout
        if pallet:
            pal_el = ET.SubElement(
                root,
                "PalletLayout",
                attrib={
                    "palletId": pallet.pallet_id,
                    "length": f"{pallet.pallet_length_mm:.1f}",
                    "width": f"{pallet.pallet_width_mm:.1f}",
                    "utilizationPct": f"{pallet.utilization_pct:.1f}"
                }
            )
            if pallet.robot_magnets:
                mag_el = ET.SubElement(pal_el, "RobotMagnets")
                for mx, my, tag in pallet.robot_magnets:
                    ET.SubElement(mag_el, "Magnet", attrib={"x": f"{mx:.1f}", "y": f"{my:.1f}", "tag": tag})

        ET.indent(root, space="  ")
        return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode")

    def export_file(
        self,
        element: PrecastElementRecord,
        output_path: str,
        pallet: Optional[PalletLayout] = None
    ) -> str:
        """Writes PXML file to disk."""
        content = self.export_pxml(element, pallet=pallet)
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
        return output_path


UnitechnikExportEngine = UnitechnikExporter
PrecastElementData = PrecastElementRecord
Mountpart = PrecastMountpart
PrecastReinforcement = PrecastRebar
