"""core/sharing_conflict_engine.py
Tekla Structures 2022 Object Locking Matrix & Conflict Resolution Engine.
Prevents concurrent edit collisions, manages exclusive object locks, and resolves branch conflicts.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import datetime

@dataclass
class ObjectLock:
    """Reservation lock placed on an object or assembly."""
    object_id: Any
    locked_by: str                     # User email
    lock_time: str
    lock_type: str = "EXCLUSIVE"       # "EXCLUSIVE", "SHARED", "PHASE_LOCK"
    phase_id: Optional[int] = None

@dataclass
class SharingConflict:
    """Detected conflict during model synchronization."""
    conflict_id: int
    object_id: Any
    local_author: str
    remote_author: str
    conflict_type: str                 # "CONCURRENT_MODIFY", "MODIFY_DELETED"
    local_payload: Dict[str, Any]
    remote_payload: Dict[str, Any]
    resolved_resolution: Optional[str] = None # "KEEP_LOCAL", "ACCEPT_REMOTE", "MERGE"

class SharingConflictEngine:
    """Manages object locks and resolves concurrent modification collisions."""

    def __init__(self):
        self.locks: Dict[Any, ObjectLock] = {}
        self.conflicts: List[SharingConflict] = []

    def acquire_lock(self, object_id: Any, user_email: str, lock_type: str = "EXCLUSIVE") -> Tuple[bool, str]:
        """Attempts to acquire a lock on an object."""
        if object_id in self.locks:
            cur = self.locks[object_id]
            if cur.locked_by != user_email:
                return False, f"Object {object_id} is already locked by {cur.locked_by}"
        now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
        self.locks[object_id] = ObjectLock(object_id=object_id, locked_by=user_email, lock_time=now_str, lock_type=lock_type)
        return True, "Lock acquired successfully"

    def release_lock(self, object_id: Any, user_email: str) -> bool:
        """Releases an existing lock if held by user."""
        if object_id in self.locks:
            if self.locks[object_id].locked_by == user_email:
                del self.locks[object_id]
                return True
        return False

    def detect_conflicts(
        self,
        local_mutations: List[Any],
        remote_mutations: List[Any],
        local_author: str,
        remote_author: str
    ) -> List[SharingConflict]:
        """Detects collisions between local pending changes and incoming remote changes."""
        self.conflicts = []
        c_id = 1
        
        local_dict = {m.object_id: m for m in local_mutations}
        for rm in remote_mutations:
            if rm.object_id in local_dict:
                lm = local_dict[rm.object_id]
                c_type = "CONCURRENT_MODIFY"
                if lm.mutation_type == "DELETE" or rm.mutation_type == "DELETE":
                    c_type = "MODIFY_DELETED"
                    
                self.conflicts.append(SharingConflict(
                    conflict_id=c_id,
                    object_id=rm.object_id,
                    local_author=local_author,
                    remote_author=remote_author,
                    conflict_type=c_type,
                    local_payload=lm.payload,
                    remote_payload=rm.payload,
                ))
                c_id += 1
        return self.conflicts

    def resolve_conflict(self, conflict_id: int, resolution: str) -> bool:
        """Applies chosen resolution: KEEP_LOCAL, ACCEPT_REMOTE, MERGE."""
        for c in self.conflicts:
            if c.conflict_id == conflict_id:
                c.resolved_resolution = resolution.upper()
                return True
        return False

sharing_conflict_engine = SharingConflictEngine()
