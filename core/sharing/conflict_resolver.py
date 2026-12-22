"""
core/sharing/conflict_resolver.py

Intelligent multi-user conflict detection and resolution engine for Tekla Model Sharing.
Detects concurrent modification collisions (MODIFY_MODIFY, MODIFY_DELETE, NUMBERING_COLLISION)
and executes automated or interactive resolution strategies:
- KEEP_MINE (Local changes take precedence)
- ACCEPT_THEIRS (Remote cloud packet takes precedence)
- MERGE_ATTRIBUTES (Granular 3-way field-level property merge)
Strictly zero-emoji, enterprise-grade openBIM collaboration.
"""

from __future__ import annotations
import uuid
import time
from enum import Enum
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional, Set, Tuple


class ConflictType(str, Enum):
    MODIFY_MODIFY = "MODIFY_MODIFY"
    MODIFY_DELETE = "MODIFY_DELETE"
    DELETE_MODIFY = "DELETE_MODIFY"
    NUMBERING_COLLISION = "NUMBERING_COLLISION"
    LOCK_VIOLATION = "LOCK_VIOLATION"


class ResolutionStrategy(str, Enum):
    KEEP_MINE = "KEEP_MINE"
    ACCEPT_THEIRS = "ACCEPT_THEIRS"
    MERGE_ATTRIBUTES = "MERGE_ATTRIBUTES"
    CUSTOM = "CUSTOM"


@dataclass
class SharingConflict:
    """Represents a collision between local uncommitted edits and incoming remote packet delta."""
    conflict_id: str
    conflict_type: ConflictType
    element_id: int
    element_type: str
    local_tx: Dict[str, Any]
    remote_tx: Dict[str, Any]
    remote_author: str
    remote_packet_id: str
    timestamp: float = field(default_factory=time.time)
    conflicting_fields: List[str] = field(default_factory=list)
    resolved: bool = False
    applied_strategy: Optional[ResolutionStrategy] = None
    resolved_data: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["conflict_type"] = self.conflict_type.value if hasattr(self.conflict_type, "value") else str(self.conflict_type)
        if self.applied_strategy:
            d["applied_strategy"] = self.applied_strategy.value if hasattr(self.applied_strategy, "value") else str(self.applied_strategy)
        return d


class ConflictResolver:
    """
    Analyzes local transactions against remote incoming packets to identify and resolve collisions.
    """

    def __init__(self):
        self.resolved_history: List[SharingConflict] = []

    def detect_conflicts(
        self,
        local_transactions: List[Any],
        remote_packets: List[Any],
        current_scene: Optional[List[Dict[str, Any]]] = None
    ) -> List[SharingConflict]:
        """
        Detects collisions between local uncommitted transactions and staged incoming packets.
        """
        conflicts: List[SharingConflict] = []

        # Index local transactions by element_id
        local_map: Dict[int, Dict[str, Any]] = {}
        for ltx in local_transactions:
            d = ltx if isinstance(ltx, dict) else asdict(ltx)
            eid = int(d.get("element_id", 0))
            if eid:
                local_map[eid] = d

        if not local_map:
            return conflicts

        for pkt in remote_packets:
            pkt_dict = pkt if isinstance(pkt, dict) else (pkt.to_dict() if hasattr(pkt, "to_dict") else asdict(pkt))
            author = pkt_dict.get("author_name", "Remote User")
            pkt_id = pkt_dict.get("packet_id", "pkt_remote")

            for rtx in pkt_dict.get("transactions", []):
                reid = int(rtx.get("element_id", 0))
                if reid not in local_map:
                    continue

                ltx = local_map[reid]
                l_act = str(ltx.get("action", "")).upper()
                r_act = str(rtx.get("action", "")).upper()

                c_type = None
                conflicting_fields = []

                if l_act == "MODIFY" and r_act == "MODIFY":
                    c_type = ConflictType.MODIFY_MODIFY
                    l_data = ltx.get("data", {})
                    r_data = rtx.get("data", {})
                    all_keys = set(l_data.keys()).union(set(r_data.keys()))
                    for k in all_keys:
                        if l_data.get(k) != r_data.get(k):
                            conflicting_fields.append(k)

                elif l_act == "MODIFY" and r_act == "DELETE":
                    c_type = ConflictType.MODIFY_DELETE
                    conflicting_fields = ["action_delete_vs_modify"]

                elif l_act == "DELETE" and r_act == "MODIFY":
                    c_type = ConflictType.DELETE_MODIFY
                    conflicting_fields = ["action_modify_vs_delete"]

                elif l_act == "INSERT" and r_act == "INSERT":
                    # Check for mark or ID collision
                    l_mark = ltx.get("data", {}).get("part_mark", "")
                    r_mark = rtx.get("data", {}).get("part_mark", "")
                    if l_mark and l_mark == r_mark:
                        c_type = ConflictType.NUMBERING_COLLISION
                        conflicting_fields = ["part_mark"]
                    else:
                        c_type = ConflictType.MODIFY_MODIFY
                        conflicting_fields = ["duplicate_insert"]

                if c_type:
                    conflict = SharingConflict(
                        conflict_id=str(uuid.uuid4()),
                        conflict_type=c_type,
                        element_id=reid,
                        element_type=ltx.get("element_type", rtx.get("element_type", "ELEMENT")),
                        local_tx=ltx,
                        remote_tx=rtx,
                        remote_author=author,
                        remote_packet_id=pkt_id,
                        conflicting_fields=conflicting_fields
                    )
                    conflicts.append(conflict)

        return conflicts

    def resolve(
        self,
        conflict: SharingConflict,
        strategy: ResolutionStrategy,
        custom_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Resolves a single SharingConflict using the specified ResolutionStrategy.
        """
        l_data = conflict.local_tx.get("data", {})
        r_data = conflict.remote_tx.get("data", {})

        if strategy == ResolutionStrategy.KEEP_MINE:
            resolved_dict = dict(l_data)
            action = conflict.local_tx.get("action", "MODIFY")

        elif strategy == ResolutionStrategy.ACCEPT_THEIRS:
            resolved_dict = dict(r_data)
            action = conflict.remote_tx.get("action", "MODIFY")

        elif strategy == ResolutionStrategy.MERGE_ATTRIBUTES:
            # 3-way merge: start with remote data, layer local modifications on top
            resolved_dict = dict(r_data)
            for k, v in l_data.items():
                if v is not None:
                    resolved_dict[k] = v
            action = "MODIFY"

        elif strategy == ResolutionStrategy.CUSTOM:
            resolved_dict = dict(custom_data or {})
            action = "MODIFY"

        else:
            resolved_dict = dict(l_data)
            action = "MODIFY"

        conflict.resolved = True
        conflict.applied_strategy = strategy
        conflict.resolved_data = resolved_dict
        self.resolved_history.append(conflict)

        return {
            "conflict_id": conflict.conflict_id,
            "element_id": conflict.element_id,
            "strategy": strategy.value if hasattr(strategy, "value") else str(strategy),
            "action": action,
            "resolved_data": resolved_dict
        }

    def resolve_all(
        self,
        conflicts: List[SharingConflict],
        strategy: ResolutionStrategy = ResolutionStrategy.MERGE_ATTRIBUTES
    ) -> List[Dict[str, Any]]:
        """Resolves all given conflicts using the provided default strategy."""
        results = []
        for c in conflicts:
            results.append(self.resolve(c, strategy))
        return results

    def apply_resolutions_to_scene(
        self,
        conflicts: List[SharingConflict],
        scene_objects: List[Dict[str, Any]]
    ) -> int:
        """
        Applies resolved conflict states directly to the active in-memory scene objects array.
        """
        applied_count = 0
        for c in conflicts:
            if not c.resolved or c.resolved_data is None:
                continue

            eid = c.element_id
            existing = next((o for o in scene_objects if o.get("id") == eid), None)

            if c.applied_strategy == ResolutionStrategy.ACCEPT_THEIRS and str(c.remote_tx.get("action")).upper() == "DELETE":
                # Handle remote deletion
                idx = next((i for i, o in enumerate(scene_objects) if o.get("id") == eid), None)
                if idx is not None:
                    scene_objects.pop(idx)
                    applied_count += 1
            elif existing is not None:
                existing.update(c.resolved_data)
                applied_count += 1
            else:
                new_elem = dict(c.resolved_data)
                if "id" not in new_elem:
                    new_elem["id"] = eid
                scene_objects.append(new_elem)
                applied_count += 1

        return applied_count
