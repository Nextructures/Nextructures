"""core/boundary_condition_engine.py
Tekla Structures 2022 Node Boundary Conditions & 6-DOF Spring Supports Engine.
Implements Fixed, Pinned, Roller, and elastic 6-DOF spring boundary restraints.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple

@dataclass
class BoundarySupport:
    """6-DOF boundary support condition on an analytical node."""
    node_id: int
    support_type: str = "FIXED"        # "FIXED", "PINNED", "ROLLER_X", "ROLLER_Y", "SPRING", "FREE"
    # Boolean flags: True = restrained, False = free
    ux: bool = True
    uy: bool = True
    uz: bool = True
    rx: bool = True
    ry: bool = True
    rz: bool = True
    # Spring stiffness (kN/m for translation, kNm/rad for rotation)
    k_ux: float = 0.0
    k_uy: float = 0.0
    k_uz: float = 0.0
    k_rx: float = 0.0
    k_ry: float = 0.0
    k_rz: float = 0.0

class BoundaryConditionEngine:
    """Manages node supports and stiffness matrices."""

    def __init__(self):
        self.supports: Dict[int, BoundarySupport] = {}

    def clear(self):
        self.supports.clear()

    def set_fixed_support(self, node_id: int) -> BoundarySupport:
        """Fully encastre fixed support."""
        sup = BoundarySupport(
            node_id=node_id,
            support_type="FIXED",
            ux=True, uy=True, uz=True,
            rx=True, ry=True, rz=True
        )
        self.supports[node_id] = sup
        return sup

    def set_pinned_support(self, node_id: int) -> BoundarySupport:
        """Standard pinned ball-and-socket support."""
        sup = BoundarySupport(
            node_id=node_id,
            support_type="PINNED",
            ux=True, uy=True, uz=True,
            rx=False, ry=False, rz=False
        )
        self.supports[node_id] = sup
        return sup

    def set_roller_support(self, node_id: int, free_axis: str = "X") -> BoundarySupport:
        """Sliding roller support along specified axis."""
        free_axis = free_axis.upper()
        ux = (free_axis != "X")
        uy = (free_axis != "Y")
        uz = (free_axis != "Z")
        sup = BoundarySupport(
            node_id=node_id,
            support_type=f"ROLLER_{free_axis}",
            ux=ux, uy=uy, uz=uz,
            rx=False, ry=False, rz=False
        )
        self.supports[node_id] = sup
        return sup

    def set_spring_support(
        self,
        node_id: int,
        k_ux: float = 0.0,
        k_uy: float = 0.0,
        k_uz: float = 0.0,
        k_rx: float = 0.0,
        k_ry: float = 0.0,
        k_rz: float = 0.0,
    ) -> BoundarySupport:
        """Elastic foundation / spring boundary support."""
        sup = BoundarySupport(
            node_id=node_id,
            support_type="SPRING",
            ux=(k_ux > 0), uy=(k_uy > 0), uz=(k_uz > 0),
            rx=(k_rx > 0), ry=(k_ry > 0), rz=(k_rz > 0),
            k_ux=k_ux, k_uy=k_uy, k_uz=k_uz,
            k_rx=k_rx, k_ry=k_ry, k_rz=k_rz,
        )
        self.supports[node_id] = sup
        return sup

boundary_condition_engine = BoundaryConditionEngine()
