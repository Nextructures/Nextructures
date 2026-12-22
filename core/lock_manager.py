import time
from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class ElementLock:
    element_id: str
    element_name: str
    locked_by_id: str
    locked_by_name: str
    lock_color: str
    timestamp: float = field(default_factory=time.time)

class ElementLockManager:
    def __init__(self):
        self._locks: Dict[str, ElementLock] = {}

    def lock_element(self, element_id: str, element_name: str, engineer_id: str, engineer_name: str, color_hex: str) -> bool:
        if element_id in self._locks:
            if self._locks[element_id].locked_by_id != engineer_id:
                return False
        
        self._locks[element_id] = ElementLock(
            element_id=element_id,
            element_name=element_name,
            locked_by_id=engineer_id,
            locked_by_name=engineer_name,
            lock_color=color_hex
        )
        return True

    def release_element(self, element_id: str, engineer_id: Optional[str] = None) -> bool:
        if element_id in self._locks:
            if engineer_id is None or self._locks[element_id].locked_by_id == engineer_id:
                del self._locks[element_id]
                return True
        return False

    def is_locked(self, element_id: str) -> bool:
        return element_id in self._locks

    def get_lock_info(self, element_id: str) -> Optional[ElementLock]:
        return self._locks.get(element_id)

    def get_all_locks(self) -> List[ElementLock]:
        return list(self._locks.values())
