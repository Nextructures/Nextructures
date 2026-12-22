"""
core/selection_filter.py

Tekla Structures Object Group Selection Filter Engine.
Enables filtering selectable entities by Category, Property, Condition, and Value (with wildcards).
"""

from typing import List, Dict, Any, Optional
import fnmatch


class SelectionFilterRule:
    """
    A single filter rule condition matching Tekla Structures 'Object group - Selection filter'.
    Category: 'Part', 'Bolt', 'Weld', 'Assembly', 'Component'
    Property: 'Profile', 'Material', 'Class', 'Phase', 'Name', 'Type'
    Condition: 'Equals', 'Does Not Equal', 'Contains', 'Starts With'
    Value: Filter string, supports wildcards (e.g. 'HEA*', 'W*', 'A992', '1')
    """

    def __init__(
        self,
        category: str = "Part",
        prop: str = "Profile",
        condition: str = "Equals",
        value: str = "*",
        enabled: bool = True,
    ) -> None:
        self.category = category
        self.prop = prop
        self.condition = condition
        self.value = value
        self.enabled = enabled

    def matches(self, obj: Dict[str, Any]) -> bool:
        if not self.enabled:
            return True

        # 1. Category evaluation
        obj_type = str(obj.get("type", "PART")).upper()
        cat = self.category.upper()
        if cat in ("PART", "MAIN_PARTS", "SECONDARY_PARTS"):
            if obj_type not in ("COLUMN", "BEAM", "PLATE", "PART", "MEMBER"):
                return False
        elif cat in ("BOLT", "BOLTS"):
            if obj_type != "BOLT":
                return False
        elif cat in ("WELD", "WELDS"):
            if obj_type != "WELD":
                return False

        # 2. Property evaluation
        prop_key = self.prop.lower()
        # Map common property names
        prop_map = {
            "profile": "profile",
            "material": "material",
            "class": "class",
            "phase": "phase",
            "name": "name",
            "type": "type",
        }
        actual_key = prop_map.get(prop_key, prop_key)
        actual_val = str(obj.get(actual_key, "")).strip().upper()
        target_val = self.value.strip().upper()

        if target_val == "*" or target_val == "":
            return True

        cond = self.condition
        if cond == "Equals":
            if "*" in target_val or "?" in target_val:
                return fnmatch.fnmatch(actual_val, target_val)
            return actual_val == target_val
        elif cond == "Does Not Equal":
            if "*" in target_val or "?" in target_val:
                return not fnmatch.fnmatch(actual_val, target_val)
            return actual_val != target_val
        elif cond == "Contains":
            clean_target = target_val.replace("*", "").replace("?", "")
            return clean_target in actual_val
        elif cond == "Starts With":
            clean_target = target_val.replace("*", "").replace("?", "")
            return actual_val.startswith(clean_target)

        return True


class SelectionFilter:
    """
    Named collection of SelectionFilterRules.
    All enabled rules must match (logical AND).
    """

    def __init__(self, name: str = "Standard", rules: Optional[List[SelectionFilterRule]] = None) -> None:
        self.name = name
        self.rules: List[SelectionFilterRule] = rules or []

    def passes(self, obj: Dict[str, Any]) -> bool:
        if not self.rules:
            return True
        return all(r.matches(obj) for r in self.rules if r.enabled)

    @classmethod
    def standard_filter(cls) -> "SelectionFilter":
        """Default filter allowing all elements."""
        return cls("Standard", [SelectionFilterRule("Part", "Profile", "Equals", "*", enabled=False)])

    @classmethod
    def columns_only(cls) -> "SelectionFilter":
        return cls("Columns Only", [SelectionFilterRule("Part", "Type", "Equals", "COLUMN", enabled=True)])

    @classmethod
    def beams_only(cls) -> "SelectionFilter":
        return cls("Beams Only", [SelectionFilterRule("Part", "Type", "Equals", "BEAM", enabled=True)])

    @classmethod
    def plates_only(cls) -> "SelectionFilter":
        return cls("Plates Only", [SelectionFilterRule("Part", "Type", "Equals", "PLATE", enabled=True)])
