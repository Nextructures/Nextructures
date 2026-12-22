from dataclasses import dataclass
from typing import List, Optional, Any, Dict

@dataclass
class Phase:
    number: int
    name: str
    is_current: bool = False
    comment: str = ""

class PhaseManager:
    def __init__(self):
        self.phases: List[Phase] = [
            Phase(number=1, name="Phase 1 - Structural Steel", is_current=True),
            Phase(number=2, name="Phase 2 - Secondary Steel")
        ]
        
    def get_phases(self) -> List[Phase]:
        return self.phases
        
    def add_phase(self, number: int, name: str, comment: str = "") -> Phase:
        for phase in self.phases:
            if phase.number == number:
                phase.name = name
                phase.comment = comment
                return phase
                
        new_phase = Phase(number=number, name=name, comment=comment)
        self.phases.append(new_phase)
        self.phases.sort(key=lambda p: p.number)
        return new_phase
        
    def set_current_phase(self, number: int):
        for phase in self.phases:
            phase.is_current = (phase.number == number)
            
    def get_current_phase(self) -> Optional[Phase]:
        for phase in self.phases:
            if phase.is_current:
                return phase
        return None
        
    def assign_elements_to_phase(self, scene_objects: list, element_ids: list, phase_number: int):
        for obj in scene_objects:
            obj_id = obj.get("id") if isinstance(obj, dict) else getattr(obj, "id", None)
            if obj_id in element_ids:
                if isinstance(obj, dict):
                    obj["phase"] = phase_number
                else:
                    obj.phase = phase_number
                
    def filter_objects_by_phase(self, scene_objects: list, phase_number: int) -> list:
        results = []
        for obj in scene_objects:
            p = obj.get("phase") if isinstance(obj, dict) else getattr(obj, "phase", None)
            if p == phase_number:
                results.append(obj)
        return results
