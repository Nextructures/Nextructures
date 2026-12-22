from enum import Enum, auto
from typing import Dict, List, Optional

class LoadCaseType(Enum):
    DEAD = auto()
    LIVE = auto()
    WIND = auto()
    SEISMIC = auto()

class LoadCombination:
    def __init__(self, name: str, factors: Dict[LoadCaseType, float]):
        self.name = name
        self.factors = factors

class LoadCombinationManager:
    def __init__(self):
        self.combinations: List[LoadCombination] = [
            LoadCombination("AISC_LRFD_1", {LoadCaseType.DEAD: 1.4}),
            LoadCombination("AISC_LRFD_2", {LoadCaseType.DEAD: 1.2, LoadCaseType.LIVE: 1.6}),
            LoadCombination("AISC_LRFD_3", {LoadCaseType.DEAD: 1.2, LoadCaseType.LIVE: 1.0, LoadCaseType.WIND: 1.0}),
            LoadCombination("EUROCODE_1", {LoadCaseType.DEAD: 1.35, LoadCaseType.LIVE: 1.5})
        ]

    def get_combinations(self) -> List[LoadCombination]:
        return self.combinations

    def get_combination(self, name: str) -> Optional[LoadCombination]:
        for combo in self.combinations:
            if combo.name == name:
                return combo
        return None
