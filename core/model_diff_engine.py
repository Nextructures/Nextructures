"""core/model_diff_engine.py
Tekla Structures 2022 Model Compare & Visual Revision Diff Engine.
Computes 3D model revision differences (Added, Modified, Deleted) with dual-color visualization.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple

@dataclass
class PropertyDiff:
    """Individual property change on an object."""
    property_name: str
    old_value: Any
    new_value: Any

@dataclass
class ObjectDiffRecord:
    """Diff summary for a model object."""
    object_id: Any
    change_type: str                   # "ADDED", "MODIFIED", "DELETED", "UNCHANGED"
    diff_color: str                    # Green for added, Orange for modified, Red for deleted
    property_diffs: List[PropertyDiff] = field(default_factory=list)

class ModelDiffEngine:
    """Compares two model snapshots or sharing packets."""

    DIFF_COLORS = {
        "ADDED": "#22c55e",            # Green
        "MODIFIED": "#f97316",         # Orange
        "DELETED": "#ef4444",          # Red
        "UNCHANGED": "#64748b",        # Muted gray
    }

    def compare_models(
        self,
        baseline_model: Dict[Any, Dict[str, Any]],
        current_model: Dict[Any, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Performs full comparison between baseline snapshot and current snapshot."""
        added = []
        deleted = []
        modified = []
        unchanged = []
        
        all_ids = set(baseline_model.keys()).union(set(current_model.keys()))
        
        for oid in all_ids:
            in_base = oid in baseline_model
            in_curr = oid in current_model
            
            if in_curr and not in_base:
                added.append(ObjectDiffRecord(
                    object_id=oid,
                    change_type="ADDED",
                    diff_color=self.DIFF_COLORS["ADDED"],
                ))
            elif in_base and not in_curr:
                deleted.append(ObjectDiffRecord(
                    object_id=oid,
                    change_type="DELETED",
                    diff_color=self.DIFF_COLORS["DELETED"],
                ))
            else:
                # Present in both: check for modified properties
                base_obj = baseline_model[oid]
                curr_obj = current_model[oid]
                p_diffs = []
                
                check_props = set(base_obj.keys()).union(set(curr_obj.keys()))
                for p in check_props:
                    v_old = base_obj.get(p)
                    v_new = curr_obj.get(p)
                    if v_old != v_new:
                        p_diffs.append(PropertyDiff(property_name=p, old_value=v_old, new_value=v_new))
                        
                if p_diffs:
                    modified.append(ObjectDiffRecord(
                        object_id=oid,
                        change_type="MODIFIED",
                        diff_color=self.DIFF_COLORS["MODIFIED"],
                        property_diffs=p_diffs,
                    ))
                else:
                    unchanged.append(ObjectDiffRecord(
                        object_id=oid,
                        change_type="UNCHANGED",
                        diff_color=self.DIFF_COLORS["UNCHANGED"],
                    ))

        return {
            "total_objects": len(all_ids),
            "added_count": len(added),
            "modified_count": len(modified),
            "deleted_count": len(deleted),
            "unchanged_count": len(unchanged),
            "added": added,
            "modified": modified,
            "deleted": deleted,
            "unchanged": unchanged,
        }

model_diff_engine = ModelDiffEngine()
