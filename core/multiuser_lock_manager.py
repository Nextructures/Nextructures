"""
core/multiuser_lock_manager.py

Multi-User Model Domains & Lock Manager for NexTructures.
Tekla Structures Multi-User Server (XS_SERVER) & Model Domain checkout parity.

Features:
1. Multi-domain model locking: allows detailers to check out structural domains
   by Erection Phase, Grid Zone, Assembly Mark range, or explicit Object ID list.
2. Mutation validation: prevents accidental overwrites or collisions between concurrent detailers.
3. Transaction conflict auditing: detects overlapping checkouts and outputs detailed conflict alerts.
4. Team synchronization dashboard: reports active checkouts, detailer ownership, and lock health.
"""

from __future__ import annotations
import uuid
import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Tuple, Any, Optional


class LockDomainType(Enum):
    PHASE = "PHASE"                     # Locked by Phase number (e.g. Phase 1, Phase 2)
    GRID_ZONE = "GRID_ZONE"             # Locked by Grid bounding box (e.g. "Grid A-C / 1-4")
    ASSEMBLY_RANGE = "ASSEMBLY_RANGE"   # Locked by Assembly mark prefix (e.g. "B1*", "C1*")
    OBJECT_LIST = "OBJECT_LIST"         # Locked by explicit object IDs


@dataclass
class DomainLockRecord:
    """A record of a model domain checked out to a specific detailer."""
    lock_id: str
    user_id: str
    user_name: str
    domain_type: LockDomainType
    target_keys: List[str]  # Phase numbers, prefix marks, or object IDs
    comment: str = ""
    timestamp: str = field(default_factory=lambda: datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    is_active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "lock_id": self.lock_id,
            "user_id": self.user_id,
            "user_name": self.user_name,
            "domain_type": self.domain_type.value,
            "target_keys": self.target_keys,
            "comment": self.comment,
            "timestamp": self.timestamp,
            "is_active": self.is_active,
        }


@dataclass
class ConflictAlert:
    """Alert issued when a user attempts to lock or edit an already-reserved domain."""
    object_id: str
    attempting_user: str
    locked_by_user: str
    lock_id: str
    domain_type: LockDomainType
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "object_id": self.object_id,
            "attempting_user": self.attempting_user,
            "locked_by_user": self.locked_by_user,
            "lock_id": self.lock_id,
            "domain_type": self.domain_type.value,
            "reason": self.reason,
        }


class MultiUserLockManager:
    """
    Manages concurrent multi-detailer checkouts and domain access control.
    """

    def __init__(self):
        self.active_locks: Dict[str, DomainLockRecord] = {}

    def clear_all_locks(self) -> None:
        self.active_locks.clear()

    # --------------------------------------------------------------------------
    # Lock Acquisition & Release
    # --------------------------------------------------------------------------

    def acquire_lock(
        self,
        user_id: str,
        domain_type: LockDomainType,
        target_keys: List[str],
        user_name: str = "Detailer",
        comment: str = ""
    ) -> Tuple[bool, Optional[DomainLockRecord], Optional[ConflictAlert]]:
        """
        Attempts to acquire a model domain lock for user_id.
        Returns (success, lock_record, conflict_alert).
        """
        target_keys_clean = [str(k).strip() for k in target_keys]

        # Check for conflicts with existing locks owned by other users
        for existing in self.active_locks.values():
            if not existing.is_active or existing.user_id == user_id:
                continue

            # Check overlap in the same domain type
            if existing.domain_type == domain_type:
                intersection = set(target_keys_clean) & set(existing.target_keys)
                if intersection:
                    alert = ConflictAlert(
                        object_id=list(intersection)[0],
                        attempting_user=user_id,
                        locked_by_user=existing.user_id,
                        lock_id=existing.lock_id,
                        domain_type=domain_type,
                        reason=f"Domain keys {list(intersection)} are already locked by {existing.user_name} ({existing.user_id})"
                    )
                    return False, None, alert

        # No conflict -> Grant lock
        lock_id = f"LOCK-{uuid.uuid4().hex[:8].upper()}"
        record = DomainLockRecord(
            lock_id=lock_id,
            user_id=user_id,
            user_name=user_name,
            domain_type=domain_type,
            target_keys=target_keys_clean,
            comment=comment
        )
        self.active_locks[lock_id] = record
        return True, record, None

    def release_lock(self, lock_id: str, user_id: str) -> bool:
        """Releases a specific lock owned by user_id."""
        lock = self.active_locks.get(lock_id)
        if lock and (lock.user_id == user_id or user_id == "ADMIN"):
            lock.is_active = False
            del self.active_locks[lock_id]
            return True
        return False

    def release_all_user_locks(self, user_id: str) -> int:
        """Releases all active locks held by a user."""
        to_remove = [lid for lid, l in self.active_locks.items() if l.user_id == user_id]
        for lid in to_remove:
            del self.active_locks[lid]
        return len(to_remove)

    def get_user_locks(self, user_id: str) -> List[DomainLockRecord]:
        return [l for l in self.active_locks.values() if l.user_id == user_id and l.is_active]

    def get_all_active_locks(self) -> List[DomainLockRecord]:
        return [l for l in self.active_locks.values() if l.is_active]

    # --------------------------------------------------------------------------
    # Mutation Permission Verification
    # --------------------------------------------------------------------------

    def validate_edit_permission(
        self,
        user_id: str,
        obj: Dict[str, Any]
    ) -> Tuple[bool, Optional[ConflictAlert]]:
        """
        Verifies if user_id has permission to modify the given scene object.
        Returns (allowed, conflict_alert).
        """
        obj_id = str(obj.get("id", obj.get("name", "UNKNOWN")))
        obj_phase = str(obj.get("phase", 1))
        obj_mark = str(obj.get("assembly_mark", obj.get("name", "")))

        for lock in self.active_locks.values():
            if not lock.is_active or lock.user_id == user_id:
                continue

            # 1. Direct Object ID Lock
            if lock.domain_type == LockDomainType.OBJECT_LIST:
                if obj_id in lock.target_keys:
                    return False, ConflictAlert(
                        object_id=obj_id,
                        attempting_user=user_id,
                        locked_by_user=lock.user_id,
                        lock_id=lock.lock_id,
                        domain_type=lock.domain_type,
                        reason=f"Member {obj_id} is explicitly locked by {lock.user_name}"
                    )

            # 2. Phase Lock
            elif lock.domain_type == LockDomainType.PHASE:
                if obj_phase in lock.target_keys:
                    return False, ConflictAlert(
                        object_id=obj_id,
                        attempting_user=user_id,
                        locked_by_user=lock.user_id,
                        lock_id=lock.lock_id,
                        domain_type=lock.domain_type,
                        reason=f"Phase {obj_phase} is checked out to {lock.user_name}"
                    )

            # 3. Assembly Mark Range Lock
            elif lock.domain_type == LockDomainType.ASSEMBLY_RANGE:
                for prefix in lock.target_keys:
                    clean_p = prefix.rstrip("*")
                    if obj_mark.startswith(clean_p):
                        return False, ConflictAlert(
                            object_id=obj_id,
                            attempting_user=user_id,
                            locked_by_user=lock.user_id,
                            lock_id=lock.lock_id,
                            domain_type=lock.domain_type,
                            reason=f"Assembly prefix '{prefix}' is reserved by {lock.user_name}"
                        )

        return True, None

    def batch_validate_mutations(
        self,
        user_id: str,
        scene_objects: List[Dict[str, Any]]
    ) -> List[ConflictAlert]:
        """Validates all members in a proposed transaction, collecting any collision alerts."""
        conflicts = []
        for obj in scene_objects:
            allowed, alert = self.validate_edit_permission(user_id, obj)
            if not allowed and alert:
                conflicts.append(alert)
        return conflicts

    # --------------------------------------------------------------------------
    # Team Coordination Dashboard Summary
    # --------------------------------------------------------------------------

    def get_team_dashboard(self) -> Dict[str, Any]:
        """Generates a summary of all active team checkouts for project management."""
        active = self.get_all_active_locks()
        users: Dict[str, Dict[str, Any]] = {}

        for l in active:
            if l.user_id not in users:
                users[l.user_id] = {
                    "user_name": l.user_name,
                    "total_locks": 0,
                    "locked_phases": [],
                    "locked_assemblies": [],
                    "locked_objects": [],
                }
            u_info = users[l.user_id]
            u_info["total_locks"] += 1
            if l.domain_type == LockDomainType.PHASE:
                u_info["locked_phases"].extend(l.target_keys)
            elif l.domain_type == LockDomainType.ASSEMBLY_RANGE:
                u_info["locked_assemblies"].extend(l.target_keys)
            elif l.domain_type == LockDomainType.OBJECT_LIST:
                u_info["locked_objects"].extend(l.target_keys)

        return {
            "total_active_locks": len(active),
            "active_detailers_count": len(users),
            "detailers": users,
            "locks": [l.to_dict() for l in active]
        }
