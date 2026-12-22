"""
engineer_avatar.py

Multi-User Engineer Avatar & Live Spot Edit History Engine for OpenBIM.
Manages 3D engineer avatars positioned at real-time 3D edit locations, tracks granular edit histories per engineer,
and manages voice/chat user states for multi-user model sharing.
"""

from __future__ import annotations
import time
from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple, Optional

@dataclass
class EngineerProfile:
    engineer_id: str
    name: str
    role: str               # "Lead Structural Engineer", "Steel Detailer", "BIM Coordinator"
    company: str
    color_hex: str          # Avatar accent color
    is_online: bool = True
    mic_muted: bool = False
    voice_volume: int = 80   # 0-100%
    active_channel: str = "General"

@dataclass
class EngineerSpotEdit:
    edit_id: str
    engineer_id: str
    engineer_name: str
    location: Tuple[float, float, float]  # 3D World (X, Y, Z) spot
    element_id: int
    element_name: str
    action_type: str                      # "INSERT", "MODIFY_PROFILE", "APPLY_CONNECTION"
    description: str
    timestamp: float = field(default_factory=time.time)

class EngineerAvatarManager:
    """
    Manages active collaborative engineer avatars, 3D spot positions, and edit history logs.
    """
    def __init__(self):
        self.engineers: Dict[str, EngineerProfile] = {}
        self.spot_edits: List[EngineerSpotEdit] = []
        self._init_sample_team()

    def _init_sample_team(self) -> None:
        """Initializes default collaborative detailer team profiles and latest 3D spot edits."""
        e1 = EngineerProfile(
            engineer_id="eng_01",
            name="Alex Mercer",
            role="Lead Structural Engineer",
            company="K2 Engineering Services",
            color_hex="#0284c7"  # Cyan Blue
        )
        e2 = EngineerProfile(
            engineer_id="eng_02",
            name="Elena Rostova",
            role="Senior Steel Detailer",
            company="Apex Detailing Ltd",
            color_hex="#f97316"  # Orange
        )
        e3 = EngineerProfile(
            engineer_id="eng_03",
            name="Marcus Vance",
            role="BIM Coordinator",
            company="Structural Dynamics Inc",
            color_hex="#a855f7"  # Purple
        )

        self.engineers[e1.engineer_id] = e1
        self.engineers[e2.engineer_id] = e2
        self.engineers[e3.engineer_id] = e3

        # Sample spot edits positioned at active 3D portal frame locations
        self.record_spot_edit("eng_01", (3000, 0, 4000), 10, "BEAM B2", "APPLY_CONNECTION", "Applied AISC DG4 Moment Endplate Connection")
        self.record_spot_edit("eng_02", (-3000, 6000, 2000), 4, "COLUMN C4", "MODIFY_PROFILE", "Upgraded column profile from W12X65 to W14X82")
        self.record_spot_edit("eng_03", (0, 0, 0), 1, "BASEPLATE PL25-2", "INSERT", "Inserted Baseplate PL25 with 4x M24 Anchor Bolts")

    def record_spot_edit(self, engineer_id: str, location: Tuple[float, float, float],
                         element_id: int, element_name: str, action_type: str, description: str) -> EngineerSpotEdit:
        """Records an edit at a specific 3D location and updates the engineer's active 3D avatar spot."""
        eng = self.engineers.get(engineer_id)
        eng_name = eng.name if eng else "Unknown Engineer"

        edit_id = f"edit_{len(self.spot_edits)+1:04d}"
        spot_edit = EngineerSpotEdit(
            edit_id=edit_id,
            engineer_id=engineer_id,
            engineer_name=eng_name,
            location=location,
            element_id=element_id,
            element_name=element_name,
            action_type=action_type,
            description=description
        )
        self.spot_edits.append(spot_edit)
        return spot_edit

    def get_engineer_latest_spot(self, engineer_id: str) -> Optional[EngineerSpotEdit]:
        """Gets the most recent 3D spot edit for a specific engineer."""
        for edit in reversed(self.spot_edits):
            if edit.engineer_id == engineer_id:
                return edit
        return None

    def get_engineer_edit_history(self, engineer_id: str) -> List[EngineerSpotEdit]:
        """Retrieves full historical edit log for a given engineer."""
        return [edit for edit in self.spot_edits if edit.engineer_id == engineer_id]

    def get_all_profiles(self) -> List[EngineerProfile]:
        """Returns all registered engineer profiles."""
        return list(self.engineers.values())

    def get_active_avatars_3d(self) -> List[Dict[str, Any]]:
        """Returns active 3D avatar position datasets for rendering in 3D Viewport."""
        avatars = []
        for eng_id, eng in self.engineers.items():
            if not eng.is_online:
                continue
            spot = self.get_engineer_latest_spot(eng_id)
            if spot:
                avatars.append({
                    "engineer_id": eng.engineer_id,
                    "name": eng.name,
                    "role": eng.role,
                    "color_hex": eng.color_hex,
                    "spot_x": spot.location[0],
                    "spot_y": spot.location[1],
                    "spot_z": spot.location[2],
                    "latest_edit": spot
                })
        return avatars
