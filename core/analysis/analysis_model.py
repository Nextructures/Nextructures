"""
core/analysis/analysis_model.py

Structural Analysis Model (Wireframe, Nodes, Releases, Boundary Conditions & Rigid Links)
for NexTructures. Converts physical BIM model elements (beams, columns, braces, slabs) into
an idealized FEA analytical wireframe with node merging, 6-DOF support boundary conditions,
member end releases (fixed, pinned, spring), and 3D rigid offset links.
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Dict, Tuple, Optional, Any, Union

from core.profile_parser import parse_profile_dimensions


class DOF(str, Enum):
    DX = "DX"
    DY = "DY"
    DZ = "DZ"
    RX = "RX"
    RY = "RY"
    RZ = "RZ"


@dataclass
class BoundaryCondition:
    """
    6-DOF Support Boundary Condition at an Analytical Node.
    True = restrained/fixed, False = free.
    Spring stiffness in kN/m (translations) or kNm/rad (rotations).
    """
    dx: bool = True
    dy: bool = True
    dz: bool = True
    rx: bool = False
    ry: bool = False
    rz: bool = False
    k_dx: float = 0.0
    k_dy: float = 0.0
    k_dz: float = 0.0
    k_rx: float = 0.0
    k_ry: float = 0.0
    k_rz: float = 0.0

    @classmethod
    def fixed(cls) -> BoundaryCondition:
        """Full moment-resisting fixed base (encastr\u00e9)."""
        return cls(dx=True, dy=True, dz=True, rx=True, ry=True, rz=True)

    @classmethod
    def pinned(cls) -> BoundaryCondition:
        """Pinned support (restrains translations, free rotations)."""
        return cls(dx=True, dy=True, dz=True, rx=False, ry=False, rz=False)

    @classmethod
    def roller(cls, free_axis: str = "X") -> BoundaryCondition:
        """Roller expansion bearing free in one axis."""
        free_axis = free_axis.upper()
        return cls(
            dx=(free_axis != "X"),
            dy=(free_axis != "Y"),
            dz=(free_axis != "Z"),
            rx=False,
            ry=False,
            rz=False,
        )

    @classmethod
    def spring(
        cls,
        k_dx: float = 0.0,
        k_dy: float = 0.0,
        k_dz: float = 0.0,
        k_rx: float = 0.0,
        k_ry: float = 0.0,
        k_rz: float = 0.0,
    ) -> BoundaryCondition:
        """Elastic spring foundation support."""
        return cls(
            dx=(k_dx > 0),
            dy=(k_dy > 0),
            dz=(k_dz > 0),
            rx=(k_rx > 0),
            ry=(k_ry > 0),
            rz=(k_rz > 0),
            k_dx=k_dx,
            k_dy=k_dy,
            k_dz=k_dz,
            k_rx=k_rx,
            k_ry=k_ry,
            k_rz=k_rz,
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> BoundaryCondition:
        return cls(**data)


@dataclass
class MemberRelease:
    """
    Member End Releases at Start (I) and End (J) nodes.
    True = released (zero force/moment transmission), False = continuous/rigid.
    """
    start_dx: bool = False
    start_dy: bool = False
    start_dz: bool = False
    start_rx: bool = False
    start_ry: bool = False  # Bending moment My released at start
    start_rz: bool = False  # Bending moment Mz released at start

    end_dx: bool = False
    end_dy: bool = False
    end_dz: bool = False
    end_rx: bool = False
    end_ry: bool = False    # Bending moment My released at end
    end_rz: bool = False    # Bending moment Mz released at end

    @classmethod
    def fixed(cls) -> MemberRelease:
        """Continuous rigid frame member with moment transfer at both ends."""
        return cls()

    @classmethod
    def pinned(cls) -> MemberRelease:
        """Simply-supported shear beam: bending moments My, Mz released both ends."""
        return cls(start_ry=True, start_rz=True, end_ry=True, end_rz=True)

    @classmethod
    def pinned_start(cls) -> MemberRelease:
        """Cantilever or prop with pinned start and fixed end."""
        return cls(start_ry=True, start_rz=True)

    @classmethod
    def pinned_end(cls) -> MemberRelease:
        """Pinned end only."""
        return cls(end_ry=True, end_rz=True)

    @classmethod
    def truss_axial_only(cls) -> MemberRelease:
        """Pure axial tension/compression truss member."""
        return cls(
            start_rx=True, start_ry=True, start_rz=True,
            end_rx=True, end_ry=True, end_rz=True,
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> MemberRelease:
        return cls(**data)


@dataclass
class AnalyticalNode:
    """Idealized 3D Analytical Node (Work Point). Coordinates in mm."""
    node_id: int
    x: float
    y: float
    z: float
    boundary_condition: Optional[BoundaryCondition] = None
    connected_member_ids: List[int] = field(default_factory=list)

    @property
    def coords_m(self) -> Tuple[float, float, float]:
        """Coordinates in meters."""
        return (self.x / 1000.0, self.y / 1000.0, self.z / 1000.0)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "x": self.x,
            "y": self.y,
            "z": self.z,
            "boundary_condition": self.boundary_condition.to_dict() if self.boundary_condition else None,
            "connected_member_ids": list(self.connected_member_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> AnalyticalNode:
        bc = BoundaryCondition.from_dict(data["boundary_condition"]) if data.get("boundary_condition") else None
        return cls(
            node_id=int(data["node_id"]),
            x=float(data["x"]),
            y=float(data["y"]),
            z=float(data["z"]),
            boundary_condition=bc,
            connected_member_ids=list(data.get("connected_member_ids", [])),
        )


@dataclass
class SectionProperties:
    """Cross-sectional structural and material properties."""
    area_mm2: float = 5000.0
    iy_mm4: float = 8.0e7    # Major axis moment of inertia
    iz_mm4: float = 2.0e7    # Minor axis moment of inertia
    j_mm4: float = 1.0e6     # Torsional constant
    sy_mm3: float = 5.0e5    # Elastic section modulus
    sz_mm3: float = 2.0e5
    zy_mm3: float = 6.0e5    # Plastic section modulus
    zz_mm3: float = 3.0e5
    e_mpa: float = 210000.0  # Young's modulus E (MPa)
    g_mpa: float = 81000.0   # Shear modulus G (MPa)
    poisson: float = 0.30
    density_kg_m3: float = 7850.0
    fy_mpa: float = 355.0    # Yield strength Fy (MPa)
    fu_mpa: float = 510.0    # Ultimate tensile strength Fu (MPa)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SectionProperties:
        return cls(**data)


def compute_section_properties(profile_name: str, material_name: str = "S355JR") -> SectionProperties:
    """Compute cross-sectional area, moments of inertia, and moduli from profile designation."""
    dims = parse_profile_dimensions(profile_name)
    ptype = dims.get("type", "UNKNOWN")

    # Base material defaults
    mat = material_name.upper()
    if "S275" in mat or "A36" in mat:
        fy, fu = 275.0, 430.0
    elif "S355" in mat or "A992" in mat or "50" in mat:
        fy, fu = 355.0, 490.0
    elif "S460" in mat:
        fy, fu = 460.0, 540.0
    else:
        fy, fu = 355.0, 490.0

    e_mod = 210000.0
    g_mod = 81000.0
    density = 7850.0
    poisson = 0.30

    if ptype == "I":
        bf = float(dims.get("bf", 200.0))
        d = float(dims.get("d", 300.0))
        tw = float(dims.get("tw", 8.0))
        tf = float(dims.get("tf", 12.0))
        area = 2.0 * bf * tf + (d - 2.0 * tf) * tw
        iy = (bf * (d ** 3) - (bf - tw) * ((d - 2.0 * tf) ** 3)) / 12.0
        iz = (2.0 * tf * (bf ** 3) + (d - 2.0 * tf) * (tw ** 3)) / 12.0
        j = (2.0 * bf * (tf ** 3) + (d - 2.0 * tf) * (tw ** 3)) / 3.0
        sy = (2.0 * iy) / d if d > 0 else 0.0
        sz = (2.0 * iz) / bf if bf > 0 else 0.0
        zy = bf * tf * (d - tf) + (tw * ((d - 2.0 * tf) ** 2)) / 4.0
        zz = 2.0 * tf * (bf ** 2) / 4.0 + (d - 2.0 * tf) * (tw ** 2) / 4.0
    elif ptype in ("SHS", "RHS"):
        h = float(dims.get("h", dims.get("side", 150.0)))
        b = float(dims.get("b", dims.get("side", 150.0)))
        t = float(dims.get("t", 8.0))
        area = b * h - (b - 2.0 * t) * (h - 2.0 * t)
        iy = (b * (h ** 3) - (b - 2.0 * t) * ((h - 2.0 * t) ** 3)) / 12.0
        iz = (h * (b ** 3) - (h - 2.0 * t) * ((b - 2.0 * t) ** 3)) / 12.0
        j = 2.0 * (t ** 2) * ((b - t) ** 2) * ((h - t) ** 2) / (b + h - 2.0 * t) if (b + h - 2.0 * t) > 0 else iy
        sy = (2.0 * iy) / h if h > 0 else 0.0
        sz = (2.0 * iz) / b if b > 0 else 0.0
        zy = b * h * h / 4.0 - (b - 2.0 * t) * ((h - 2.0 * t) ** 2) / 4.0
        zz = h * b * b / 4.0 - (h - 2.0 * t) * ((b - 2.0 * t) ** 2) / 4.0
    elif ptype == "CHS":
        od = float(dims.get("od", 219.1))
        t = float(dims.get("t", 8.0))
        id_inner = max(1.0, od - 2.0 * t)
        area = math.pi * (od ** 2 - id_inner ** 2) / 4.0
        iy = math.pi * (od ** 4 - id_inner ** 4) / 64.0
        iz = iy
        j = 2.0 * iy
        sy = (2.0 * iy) / od if od > 0 else 0.0
        sz = sy
        zy = (od ** 3 - id_inner ** 3) / 6.0
        zz = zy
    elif ptype == "PL":
        t = float(dims.get("t", 20.0))
        w = float(dims.get("w", 200.0))
        area = t * w
        iy = w * (t ** 3) / 12.0
        iz = t * (w ** 3) / 12.0
        j = (w * (t ** 3)) / 3.0
        sy = 2.0 * iy / t if t > 0 else 0.0
        sz = 2.0 * iz / w if w > 0 else 0.0
        zy = w * t * t / 4.0
        zz = t * w * w / 4.0
    else:
        # Default HEA300 approximation
        area = 11250.0
        iy = 1.826e8
        iz = 6.31e7
        j = 8.5e5
        sy = 1.26e6
        sz = 4.21e5
        zy = 1.38e6
        zz = 6.4e5

    return SectionProperties(
        area_mm2=round(area, 1),
        iy_mm4=round(iy, 1),
        iz_mm4=round(iz, 1),
        j_mm4=round(j, 1),
        sy_mm3=round(sy, 1),
        sz_mm3=round(sz, 1),
        zy_mm3=round(zy, 1),
        zz_mm3=round(zz, 1),
        e_mpa=e_mod,
        g_mpa=g_mod,
        poisson=poisson,
        density_kg_m3=density,
        fy_mpa=fy,
        fu_mpa=fu,
    )


@dataclass
class AnalyticalMember:
    """
    1D Analytical Frame Element connecting two analytical nodes.
    Supports 3D rigid offsets, member end releases, and orientation beta angle.
    """
    member_id: int
    start_node_id: int
    end_node_id: int
    physical_element_id: str
    name: str = ""
    profile: str = "HEA300"
    material: str = "S355JR"
    member_type: str = "BEAM"  # "BEAM", "COLUMN", "BRACE"
    length_mm: float = 6000.0
    release: MemberRelease = field(default_factory=MemberRelease.fixed)
    rigid_offset_start: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    rigid_offset_end: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    beta_angle: float = 0.0  # Rotation about member longitudinal axis (degrees)
    properties: SectionProperties = field(default_factory=SectionProperties)

    @property
    def length_m(self) -> float:
        return self.length_mm / 1000.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "member_id": self.member_id,
            "start_node_id": self.start_node_id,
            "end_node_id": self.end_node_id,
            "physical_element_id": self.physical_element_id,
            "name": self.name,
            "profile": self.profile,
            "material": self.material,
            "member_type": self.member_type,
            "length_mm": self.length_mm,
            "release": self.release.to_dict(),
            "rigid_offset_start": list(self.rigid_offset_start),
            "rigid_offset_end": list(self.rigid_offset_end),
            "beta_angle": self.beta_angle,
            "properties": self.properties.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> AnalyticalMember:
        rel = MemberRelease.from_dict(data["release"]) if "release" in data else MemberRelease.fixed()
        props = SectionProperties.from_dict(data["properties"]) if "properties" in data else SectionProperties()
        return cls(
            member_id=int(data["member_id"]),
            start_node_id=int(data["start_node_id"]),
            end_node_id=int(data["end_node_id"]),
            physical_element_id=data.get("physical_element_id", ""),
            name=data.get("name", ""),
            profile=data.get("profile", "HEA300"),
            material=data.get("material", "S355JR"),
            member_type=data.get("member_type", "BEAM"),
            length_mm=float(data.get("length_mm", 6000.0)),
            release=rel,
            rigid_offset_start=tuple(data.get("rigid_offset_start", (0.0, 0.0, 0.0))),
            rigid_offset_end=tuple(data.get("rigid_offset_end", (0.0, 0.0, 0.0))),
            beta_angle=float(data.get("beta_angle", 0.0)),
            properties=props,
        )


@dataclass
class RigidLink:
    """Rigid kinematic constraint or offset link between two analytical nodes."""
    link_id: int
    master_node_id: int
    slave_node_id: int
    link_type: str = "RIGID_BODY"  # RIGID_BODY, RIGID_DIAPHRAGM, ECCENTRICITY

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> RigidLink:
        return cls(**data)


class AnalyticalModel:
    """
    Central Container and Generator for Structural Analytical Models.
    Performs physical-to-analytical translation, node merging within spatial tolerance,
    automatic base support identification, member releases, and section property computation.
    """

    def __init__(self, name: str = "Structural Analysis Model"):
        self.name = name
        self.nodes: Dict[int, AnalyticalNode] = {}
        self.members: Dict[int, AnalyticalMember] = {}
        self.rigid_links: Dict[int, RigidLink] = {}
        self._next_node_id: int = 1
        self._next_member_id: int = 1
        self._next_link_id: int = 1

    def clear(self) -> None:
        self.nodes.clear()
        self.members.clear()
        self.rigid_links.clear()
        self._next_node_id = 1
        self._next_member_id = 1
        self._next_link_id = 1

    def get_or_create_node(
        self,
        x: float,
        y: float,
        z: float,
        tolerance_mm: float = 10.0,
    ) -> AnalyticalNode:
        """Find existing node within 3D Euclidean tolerance or create a new analytical node."""
        for n in self.nodes.values():
            dist = math.sqrt((n.x - x) ** 2 + (n.y - y) ** 2 + (n.z - z) ** 2)
            if dist <= tolerance_mm:
                return n

        nid = self._next_node_id
        self._next_node_id += 1
        node = AnalyticalNode(nid, round(x, 2), round(y, 2), round(z, 2))
        self.nodes[nid] = node
        return node

    def add_member(
        self,
        start_node_id: int,
        end_node_id: int,
        physical_element_id: str,
        name: str = "",
        profile: str = "HEA300",
        material: str = "S355JR",
        member_type: str = "BEAM",
        release: Optional[MemberRelease] = None,
        rigid_offset_start: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        rigid_offset_end: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        beta_angle: float = 0.0,
    ) -> AnalyticalMember:
        """Create and register an analytical member connecting two existing nodes."""
        mid = self._next_member_id
        self._next_member_id += 1

        sn = self.nodes[start_node_id]
        en = self.nodes[end_node_id]
        length = math.sqrt((en.x - sn.x) ** 2 + (en.y - sn.y) ** 2 + (en.z - sn.z) ** 2)

        props = compute_section_properties(profile, material)
        m_release = release if release is not None else (
            MemberRelease.pinned() if member_type == "BEAM" else MemberRelease.fixed()
        )

        member = AnalyticalMember(
            member_id=mid,
            start_node_id=start_node_id,
            end_node_id=end_node_id,
            physical_element_id=physical_element_id,
            name=name or f"Member_{mid}",
            profile=profile,
            material=material,
            member_type=member_type,
            length_mm=round(length, 2),
            release=m_release,
            rigid_offset_start=rigid_offset_start,
            rigid_offset_end=rigid_offset_end,
            beta_angle=beta_angle,
            properties=props,
        )
        self.members[mid] = member

        # Register connectivity
        if mid not in sn.connected_member_ids:
            sn.connected_member_ids.append(mid)
        if mid not in en.connected_member_ids:
            en.connected_member_ids.append(mid)

        return member

    def add_rigid_link(
        self, master_node_id: int, slave_node_id: int, link_type: str = "RIGID_BODY"
    ) -> RigidLink:
        lid = self._next_link_id
        self._next_link_id += 1
        link = RigidLink(lid, master_node_id, slave_node_id, link_type)
        self.rigid_links[lid] = link
        return link

    def extract_from_physical_elements(
        self,
        elements: List[Dict[str, Any]],
        snap_tolerance_mm: float = 15.0,
        auto_supports: bool = True,
        support_type: str = "FIXED",  # "FIXED" or "PINNED"
    ) -> None:
        """
        Extract complete analytical wireframe model from physical BIM elements list.
        Identifies columns, beams, braces, assigns boundary conditions at lowest elevation,
        and computes section engineering properties.
        """
        self.clear()
        if not elements:
            return

        # 1. First pass: detect lowest Z elevation for foundation support detection
        all_zs = []
        for e in elements:
            sp = e.get("start_point", (0.0, 0.0, 0.0))
            ep = e.get("end_point", (0.0, 0.0, 0.0))
            all_zs.extend([sp[2], ep[2]])
        min_z = min(all_zs) if all_zs else 0.0

        # 2. Second pass: create analytical members and merged nodes
        for elem in elements:
            sp = elem.get("start_point", (0.0, 0.0, 0.0))
            ep = elem.get("end_point", (0.0, 0.0, 4000.0))
            eid = str(elem.get("id", elem.get("guid", uuid.uuid4())))
            ename = elem.get("name", "")
            prof = elem.get("profile", "HEA300")
            mat = elem.get("material", "S355JR")
            etype_str = str(elem.get("type", "BEAM")).upper()

            # Classify member type based on geometry orientation
            dz = abs(ep[2] - sp[2])
            d_horiz = math.sqrt((ep[0] - sp[0]) ** 2 + (ep[1] - sp[1]) ** 2)

            if "COLUMN" in etype_str or (dz > 1.5 * d_horiz and dz > 500.0):
                m_type = "COLUMN"
                # Orient columns consistently upwards (start at bottom)
                if sp[2] > ep[2]:
                    sp, ep = ep, sp
            elif "BRACE" in etype_str:
                m_type = "BRACE"
            else:
                m_type = "BEAM"

            sn = self.get_or_create_node(sp[0], sp[1], sp[2], snap_tolerance_mm)
            en = self.get_or_create_node(ep[0], ep[1], ep[2], snap_tolerance_mm)

            if sn.node_id == en.node_id:
                continue  # Skip zero-length elements

            # Default end release: beams are pinned (shear tabs), columns are fixed
            rel = MemberRelease.pinned() if m_type == "BEAM" else (
                MemberRelease.truss_axial_only() if m_type == "BRACE" else MemberRelease.fixed()
            )

            # Rigid offsets: e.g. top of steel or eccentricity
            offset_start = tuple(elem.get("rigid_offset_start", (0.0, 0.0, 0.0)))
            offset_end = tuple(elem.get("rigid_offset_end", (0.0, 0.0, 0.0)))

            self.add_member(
                start_node_id=sn.node_id,
                end_node_id=en.node_id,
                physical_element_id=eid,
                name=ename or f"{m_type}_{len(self.members)+1}",
                profile=prof,
                material=mat,
                member_type=m_type,
                release=rel,
                rigid_offset_start=offset_start,
                rigid_offset_end=offset_end,
                beta_angle=float(elem.get("beta_angle", 0.0)),
            )

        # 3. Third pass: assign base supports
        if auto_supports:
            for node in self.nodes.values():
                if abs(node.z - min_z) <= snap_tolerance_mm:
                    # Lowest level nodes receive base support
                    if support_type.upper() == "PINNED":
                        node.boundary_condition = BoundaryCondition.pinned()
                    else:
                        node.boundary_condition = BoundaryCondition.fixed()

    def get_summary(self) -> Dict[str, Any]:
        """Summary metrics of analytical model."""
        num_nodes = len(self.nodes)
        num_mems = len(self.members)
        num_supports = sum(1 for n in self.nodes.values() if n.boundary_condition is not None)
        columns = sum(1 for m in self.members.values() if m.member_type == "COLUMN")
        beams = sum(1 for m in self.members.values() if m.member_type == "BEAM")
        braces = sum(1 for m in self.members.values() if m.member_type == "BRACE")
        total_len = sum(m.length_m for m in self.members.values())

        return {
            "name": self.name,
            "total_nodes": num_nodes,
            "total_members": num_mems,
            "total_supports": num_supports,
            "columns": columns,
            "beams": beams,
            "braces": braces,
            "total_frame_length_m": round(total_len, 2),
            "rigid_links": len(self.rigid_links),
        }

    # --- Serialization ---
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "nodes": [n.to_dict() for n in self.nodes.values()],
            "members": [m.to_dict() for m in self.members.values()],
            "rigid_links": [l.to_dict() for l in self.rigid_links.values()],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> AnalyticalModel:
        model = cls(name=data.get("name", "Analytical Model"))
        for nd in data.get("nodes", []):
            node = AnalyticalNode.from_dict(nd)
            model.nodes[node.node_id] = node
            if node.node_id >= model._next_node_id:
                model._next_node_id = node.node_id + 1
        for md in data.get("members", []):
            mem = AnalyticalMember.from_dict(md)
            model.members[mem.member_id] = mem
            if mem.member_id >= model._next_member_id:
                model._next_member_id = mem.member_id + 1
        for ld in data.get("rigid_links", []):
            link = RigidLink.from_dict(ld)
            model.rigid_links[link.link_id] = link
            if link.link_id >= model._next_link_id:
                model._next_link_id = link.link_id + 1
        return model
