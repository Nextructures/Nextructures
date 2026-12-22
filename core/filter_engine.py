"""core/filter_engine.py
Tekla Structures 2022 Advanced Filtering AST Parser and Engine (Tekla.Structures.Filtering Parity).
Parses and evaluates complex boolean expressions, rule trees, AND/OR/NOT logic, and .SFT filter files.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Union, Tuple
import re

@dataclass
class FilterRule:
    """Atomic rule expression in Tekla filtering system."""
    category: str = "Part"       # "Object", "Part", "Profile", "Material", "Phase", "UDA", "Assembly"
    property_name: str = "Name"  # "Profile", "Material", "Class", "Phase", "Length", etc.
    operator: str = "Equals"     # "Equals", "DoesNotEqual", "Contains", "DoesNotContain", "StartsWith", "EndsWith", "GreaterThan", "LessThan", "GreaterThanOrEqual", "LessThanOrEqual"
    value: Any = ""
    logic: str = "AND"           # "AND", "OR" (connective with next rule)

    def evaluate(self, obj: Dict[str, Any]) -> bool:
        """Evaluates this single rule against an object dictionary."""
        # Find property value in object
        prop_val = None
        key = self.property_name.lower()
        
        # Direct lookup or UDA lookup
        for k, v in obj.items():
            if k.lower() == key:
                prop_val = v
                break
        if prop_val is None and "udas" in obj and isinstance(obj["udas"], dict):
            for k, v in obj["udas"].items():
                if k.lower() == key:
                    prop_val = v
                    break
                    
        if prop_val is None:
            return False

        # Evaluate by operator
        op = self.operator.lower()
        str_val = str(prop_val)
        target_str = str(self.value)
        
        # Numeric conversions if applicable
        num_val = None
        target_num = None
        try:
            num_val = float(prop_val)
            target_num = float(self.value)
        except (ValueError, TypeError):
            pass

        if op in ("equals", "=="):
            if num_val is not None and target_num is not None:
                return abs(num_val - target_num) < 1e-5
            return str_val.lower() == target_str.lower()
        elif op in ("doesnotequal", "!="):
            if num_val is not None and target_num is not None:
                return abs(num_val - target_num) >= 1e-5
            return str_val.lower() != target_str.lower()
        elif op in ("contains", "in"):
            return target_str.lower() in str_val.lower()
        elif op in ("doesnotcontain", "notin"):
            return target_str.lower() not in str_val.lower()
        elif op in ("startswith",):
            return str_val.lower().startswith(target_str.lower())
        elif op in ("endswith",):
            return str_val.lower().endswith(target_str.lower())
        elif op in ("greaterthan", ">"):
            if num_val is not None and target_num is not None:
                return num_val > target_num
            return str_val > target_str
        elif op in ("lessthan", "<"):
            if num_val is not None and target_num is not None:
                return num_val < target_num
            return str_val < target_str
        elif op in ("greaterthanorequal", ">="):
            if num_val is not None and target_num is not None:
                return num_val >= target_num
            return str_val >= target_str
        elif op in ("lessthanorequal", "<="):
            if num_val is not None and target_num is not None:
                return num_val <= target_num
            return str_val <= target_str
        return False

class FilterASTNode:
    """Abstract syntax tree node for boolean filter combinations."""
    def evaluate(self, obj: Dict[str, Any]) -> bool:
        raise NotImplementedError

class RuleNode(FilterASTNode):
    def __init__(self, rule: FilterRule):
        self.rule = rule
    def evaluate(self, obj: Dict[str, Any]) -> bool:
        return self.rule.evaluate(obj)

class NotNode(FilterASTNode):
    def __init__(self, child: FilterASTNode):
        self.child = child
    def evaluate(self, obj: Dict[str, Any]) -> bool:
        return not self.child.evaluate(obj)

class BinaryOpNode(FilterASTNode):
    def __init__(self, op: str, left: FilterASTNode, right: FilterASTNode):
        self.op = op.upper()  # "AND" or "OR"
        self.left = left
        self.right = right
    def evaluate(self, obj: Dict[str, Any]) -> bool:
        if self.op == "AND":
            return self.left.evaluate(obj) and self.right.evaluate(obj)
        elif self.op == "OR":
            return self.left.evaluate(obj) or self.right.evaluate(obj)
        return False

class FilterEngine:
    """Tekla Structures 2022 Selection & View Filter Parser and Evaluator."""

    def __init__(self):
        self._presets: Dict[str, List[FilterRule]] = {}

    def evaluate_rules(self, rules: List[FilterRule], obj: Dict[str, Any]) -> bool:
        """Evaluates a sequential list of rules with AND/OR logic."""
        if not rules:
            return True
            
        result = rules[0].evaluate(obj)
        for i in range(len(rules) - 1):
            op = rules[i].logic.upper()
            next_res = rules[i + 1].evaluate(obj)
            if op == "AND":
                result = result and next_res
            elif op == "OR":
                result = result or next_res
        return result

    def filter_objects(self, rules_or_ast: Union[List[FilterRule], FilterASTNode], objects: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filters a collection of model objects according to the rules."""
        if isinstance(rules_or_ast, FilterASTNode):
            return [o for o in objects if rules_or_ast.evaluate(o)]
        else:
            return [o for o in objects if self.evaluate_rules(rules_or_ast, o)]

    def parse_expression_string(self, expr: str) -> FilterASTNode:
        """Simple recursive descent parser for expressions like:
        (Profile == "HEA300" OR Profile == "HEA400") AND Material == "S355JR"
        """
        expr = expr.strip()
        # Handle outer parentheses
        if expr.startswith("(") and expr.endswith(")"):
            # Check if outer parens match across whole string
            depth = 0
            matching = True
            for i, c in enumerate(expr):
                if c == "(": depth += 1
                elif c == ")": depth -= 1
                if depth == 0 and i < len(expr) - 1:
                    matching = False
                    break
            if matching:
                return self.parse_expression_string(expr[1:-1])

        # Find top-level OR, then top-level AND
        for split_op in [" OR ", " AND "]:
            depth = 0
            for i in range(len(expr) - len(split_op) + 1):
                c = expr[i]
                if c == "(": depth += 1
                elif c == ")": depth -= 1
                elif depth == 0 and expr[i:i+len(split_op)] == split_op:
                    left_str = expr[:i]
                    right_str = expr[i+len(split_op):]
                    left_node = self.parse_expression_string(left_str)
                    right_node = self.parse_expression_string(right_str)
                    return BinaryOpNode(split_op.strip(), left_node, right_node)

        # Check NOT prefix
        if expr.upper().startswith("NOT "):
            child = self.parse_expression_string(expr[4:])
            return NotNode(child)

        # Atomic rule expression: Property == Value or Property > Value
        patterns = [
            (r'^(.*?)\s*==\s*["\']?(.*?)["\']?$', "Equals"),
            (r'^(.*?)\s*!=\s*["\']?(.*?)["\']?$', "DoesNotEqual"),
            (r'^(.*?)\s*>=\s*["\']?(.*?)["\']?$', "GreaterThanOrEqual"),
            (r'^(.*?)\s*<=\s*["\']?(.*?)["\']?$', "LessThanOrEqual"),
            (r'^(.*?)\s*>\s*["\']?(.*?)["\']?$', "GreaterThan"),
            (r'^(.*?)\s*<\s*["\']?(.*?)["\']?$', "LessThan"),
            (r'^(.*?)\s+CONTAINS\s+["\']?(.*?)["\']?$', "Contains"),
        ]
        for pat, op_name in patterns:
            m = re.match(pat, expr, re.IGNORECASE)
            if m:
                prop = m.group(1).strip()
                val = m.group(2).strip()
                return RuleNode(FilterRule(property_name=prop, operator=op_name, value=val))

        # Default fallback: equals True
        return RuleNode(FilterRule(property_name=expr, operator="Equals", value="True"))

    def export_sft(self, rules: List[FilterRule], title: str = "Standard Filter") -> str:
        """Serializes rules into standard Tekla .SFT format string."""
        lines = [f"TEKLA_FILTER_FILE_VERSION 1.0", f"FILTER_NAME {title}"]
        for r in rules:
            lines.append(f"RULE\t{r.category}\t{r.property_name}\t{r.operator}\t{r.value}\t{r.logic}")
        return "\n".join(lines)

    def import_sft(self, content: str) -> List[FilterRule]:
        """Parses standard Tekla .SFT format string into rules."""
        rules = []
        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("TEKLA_") or line.startswith("FILTER_NAME"):
                continue
            parts = line.split("\t")
            if len(parts) >= 6:
                rules.append(FilterRule(
                    category=parts[1],
                    property_name=parts[2],
                    operator=parts[3],
                    value=parts[4],
                    logic=parts[5],
                ))
            elif len(parts) >= 5:
                rules.append(FilterRule(
                    category=parts[1],
                    property_name=parts[2],
                    operator=parts[3],
                    value=parts[4],
                    logic="AND",
                ))
        return rules

filter_engine = FilterEngine()
