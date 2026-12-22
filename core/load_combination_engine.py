"""core/load_combination_engine.py
Tekla Structures 2022 Structural Load Combinations Engine (AnalysisLoadCombination Parity).
Implements Eurocode EN 1990 and ASCE 7 combination formulas with ULS and SLS limit states.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple

from core.load_engine import LoadGroup

@dataclass
class LoadCombination:
    """Individual load combination with group factors."""
    combo_id: int
    name: str
    combo_type: str                    # "ULS", "SLS_CHARACTERISTIC", "SLS_FREQUENT", "SLS_QUASI_PERMANENT", "ACCIDENTAL"
    factors: Dict[str, float] = field(default_factory=dict) # {group_name: factor}
    standard: str = "EN1990"           # "EN1990", "ASCE7_LRFD", "ASCE7_ASD"

    def get_formula_string(self) -> str:
        terms = []
        for grp, f in self.factors.items():
            if abs(f) > 1e-4:
                terms.append(f"{f:.2f}*{grp}")
        return " + ".join(terms) if terms else "0.0"

class LoadCombinationEngine:
    """Tekla Structures 2022 Automated Load Combinations Generator."""

    def __init__(self):
        self.combinations: List[LoadCombination] = []

    def generate_eurocode_combinations(self, groups: Dict[str, LoadGroup]) -> List[LoadCombination]:
        """Generates Eurocode EN 1990 ULS (Eq 6.10) and SLS combinations."""
        self.combinations = []
        combo_id = 1
        
        dead_groups = [g for g in groups.values() if g.group_type == "DEAD"]
        live_groups = [g for g in groups.values() if g.group_type == "LIVE"]
        wind_groups = [g for g in groups.values() if g.group_type == "WIND"]
        snow_groups = [g for g in groups.values() if g.group_type == "SNOW"]
        
        variable_groups = live_groups + wind_groups + snow_groups
        
        # 1. ULS Fundamental Combination (Dead + each dominant variable)
        # 1.35 G
        base_factors = {g.name: g.gamma_sup for g in dead_groups}
        
        if not variable_groups:
            self.combinations.append(LoadCombination(
                combo_id=combo_id,
                name="ULS_DeadOnly",
                combo_type="ULS",
                factors=base_factors,
                standard="EN1990"
            ))
            combo_id += 1
        else:
            for lead in variable_groups:
                factors = dict(base_factors)
                factors[lead.name] = lead.gamma_sup
                # Other accompanying variables with psi_0
                for acc in variable_groups:
                    if acc.name != lead.name:
                        factors[acc.name] = round(acc.gamma_sup * acc.psi_0, 3)
                        
                name = f"ULS_Lead_{lead.name}"
                self.combinations.append(LoadCombination(
                    combo_id=combo_id,
                    name=name,
                    combo_type="ULS",
                    factors=factors,
                    standard="EN1990"
                ))
                combo_id += 1

        # 2. SLS Characteristic (1.0 G + 1.0 Q_lead + psi_0 * Q_acc)
        sls_dead = {g.name: 1.0 for g in dead_groups}
        if not variable_groups:
            self.combinations.append(LoadCombination(
                combo_id=combo_id,
                name="SLS_Char_DeadOnly",
                combo_type="SLS_CHARACTERISTIC",
                factors=sls_dead,
                standard="EN1990"
            ))
            combo_id += 1
        else:
            for lead in variable_groups:
                factors = dict(sls_dead)
                factors[lead.name] = 1.0
                for acc in variable_groups:
                    if acc.name != lead.name:
                        factors[acc.name] = round(1.0 * acc.psi_0, 3)
                name = f"SLS_Char_{lead.name}"
                self.combinations.append(LoadCombination(
                    combo_id=combo_id,
                    name=name,
                    combo_type="SLS_CHARACTERISTIC",
                    factors=factors,
                    standard="EN1990"
                ))
                combo_id += 1

        # 3. SLS Quasi-Permanent (1.0 G + psi_2 * Q)
        qp_factors = dict(sls_dead)
        for var in variable_groups:
            qp_factors[var.name] = round(1.0 * var.psi_2, 3)
        self.combinations.append(LoadCombination(
            combo_id=combo_id,
            name="SLS_QuasiPermanent",
            combo_type="SLS_QUASI_PERMANENT",
            factors=qp_factors,
            standard="EN1990"
        ))

        return self.combinations

    def generate_asce_lrfd_combinations(self, groups: Dict[str, LoadGroup]) -> List[LoadCombination]:
        """Generates ASCE 7-16 LRFD combinations."""
        self.combinations = []
        combo_id = 1
        
        # Combo 1: 1.4 D
        c1 = {g: 1.4 for g, v in groups.items() if v.group_type == "DEAD"}
        self.combinations.append(LoadCombination(combo_id=combo_id, name="ASCE_1.4D", combo_type="ULS", factors=c1, standard="ASCE7_LRFD"))
        combo_id += 1
        
        # Combo 2: 1.2 D + 1.6 L + 0.5 S
        c2 = {}
        for g, v in groups.items():
            if v.group_type == "DEAD": c2[g] = 1.2
            elif v.group_type == "LIVE": c2[g] = 1.6
            elif v.group_type == "SNOW": c2[g] = 0.5
        self.combinations.append(LoadCombination(combo_id=combo_id, name="ASCE_1.2D+1.6L+0.5S", combo_type="ULS", factors=c2, standard="ASCE7_LRFD"))
        combo_id += 1

        # Combo 3: 1.2 D + 1.0 W + 1.0 L + 0.5 S
        c3 = {}
        for g, v in groups.items():
            if v.group_type == "DEAD": c3[g] = 1.2
            elif v.group_type == "WIND": c3[g] = 1.0
            elif v.group_type == "LIVE": c3[g] = 1.0
            elif v.group_type == "SNOW": c3[g] = 0.5
        self.combinations.append(LoadCombination(combo_id=combo_id, name="ASCE_1.2D+1.0W+1.0L+0.5S", combo_type="ULS", factors=c3, standard="ASCE7_LRFD"))
        
        return self.combinations

load_combination_engine = LoadCombinationEngine()
