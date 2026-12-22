"""
pytekla.livelink

High-performance computational design bridge for Rhino/Grasshopper, Dynamo, and live-link streams.
Maintains persistent external object tracking to prevent duplicate generation during parametric re-solves.
Strict zero-emoji compliance.
"""

from __future__ import annotations
from typing import Dict, List, Any, Optional, Set, Sequence
from .geometry import Point, Vector
from .model import Model
from .model_objects import Beam, Column, ContourPlate


class TeklaLiveLink:
    """
    Parametric synchronization bridge for Grasshopper and live data streams.
    Tracks external tags/GUIDs against Tekla model IDs to perform delta updates (insert, modify, delete)
    without recreating objects on parametric slider changes.
    """

    def __init__(self, model: Optional[Model] = None) -> None:
        self.model = model or Model.GetActiveModel()
        # Maps user tag -> Tekla object id
        self._tag_to_id: Dict[str, int] = {}
        # Tracks tags active in current solve cycle
        self._current_cycle_tags: Set[str] = set()

    def BeginCycle(self) -> None:
        """Starts a new parametric solve cycle."""
        self._current_cycle_tags.clear()

    def SyncBeam(
        self,
        tag: str,
        start_point: Sequence[float],
        end_point: Sequence[float],
        profile: str = "HEA300",
        material: str = "S355JR",
        class_num: str = "1",
        name: str = "BEAM"
    ) -> int:
        """
        Synchronizes a linear beam from Grasshopper.
        Modifies existing beam if tag already registered, else inserts new beam.
        """
        self._current_cycle_tags.add(tag)
        p1 = list(start_point)
        p2 = list(end_point)

        existing_id = self._tag_to_id.get(tag)
        if existing_id:
            # Modify existing beam
            mod_data = {
                "id": existing_id,
                "type": "BEAM",
                "name": name,
                "profile": profile,
                "material": material,
                "class": str(class_num),
                "start_point": p1,
                "end_point": p2,
            }
            self.model.client.modify_object(mod_data)
            return existing_id
        else:
            # Insert new beam
            ins_data = {
                "type": "BEAM",
                "name": name,
                "profile": profile,
                "material": material,
                "class": str(class_num),
                "start_point": p1,
                "end_point": p2,
            }
            res = self.model.client.insert_object(ins_data)
            new_id = res.get("id", 0)
            if new_id:
                self._tag_to_id[tag] = new_id
            return new_id

    def SyncColumn(
        self,
        tag: str,
        start_point: Sequence[float],
        end_point: Sequence[float],
        profile: str = "HEB300",
        material: str = "S355JR",
        class_num: str = "2",
        name: str = "COLUMN"
    ) -> int:
        """Synchronizes a vertical column from Grasshopper."""
        self._current_cycle_tags.add(tag)
        p1 = list(start_point)
        p2 = list(end_point)

        existing_id = self._tag_to_id.get(tag)
        if existing_id:
            mod_data = {
                "id": existing_id,
                "type": "COLUMN",
                "name": name,
                "profile": profile,
                "material": material,
                "class": str(class_num),
                "start_point": p1,
                "end_point": p2,
            }
            self.model.client.modify_object(mod_data)
            return existing_id
        else:
            ins_data = {
                "type": "COLUMN",
                "name": name,
                "profile": profile,
                "material": material,
                "class": str(class_num),
                "start_point": p1,
                "end_point": p2,
            }
            res = self.model.client.insert_object(ins_data)
            new_id = res.get("id", 0)
            if new_id:
                self._tag_to_id[tag] = new_id
            return new_id

    def SyncPlate(
        self,
        tag: str,
        points: Sequence[Sequence[float]],
        profile: str = "PL20",
        material: str = "S275JR",
        class_num: str = "3",
        name: str = "PLATE"
    ) -> int:
        """Synchronizes a contour plate polygon from Grasshopper."""
        self._current_cycle_tags.add(tag)
        pts = [list(pt) for pt in points]

        existing_id = self._tag_to_id.get(tag)
        if existing_id:
            mod_data = {
                "id": existing_id,
                "type": "CONTOURPLATE",
                "name": name,
                "profile": profile,
                "material": material,
                "class": str(class_num),
                "points": pts,
            }
            self.model.client.modify_object(mod_data)
            return existing_id
        else:
            ins_data = {
                "type": "CONTOURPLATE",
                "name": name,
                "profile": profile,
                "material": material,
                "class": str(class_num),
                "points": pts,
            }
            res = self.model.client.insert_object(ins_data)
            new_id = res.get("id", 0)
            if new_id:
                self._tag_to_id[tag] = new_id
            return new_id

    def PurgeUntracked(self) -> int:
        """
        Deletes any objects from the model that were registered previously
        but are not part of the current solve cycle.
        """
        removed_tags = [t for t in self._tag_to_id if t not in self._current_cycle_tags]
        purged_count = 0
        for tag in removed_tags:
            oid = self._tag_to_id.pop(tag)
            if self.model.client.delete_object(oid):
                purged_count += 1
        return purged_count

    def BatchCommit(self, comment: str = "Grasshopper Live Link Solve") -> bool:
        """Commits all delta changes in the current cycle."""
        return self.model.CommitChanges(comment)

    def GetTrackedCount(self) -> int:
        return len(self._tag_to_id)

    def Reset(self) -> None:
        """Clears local tracking state."""
        self._tag_to_id.clear()
        self._current_cycle_tags.clear()
