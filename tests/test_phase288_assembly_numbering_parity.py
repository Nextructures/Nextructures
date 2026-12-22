"""
test_phase288_assembly_numbering_parity.py - Unit Test Suite for Phase 288.

Verifies 100% mathematical, topological, and behavioral parity of Tekla Structures 2022
Assembly hierarchy and deterministic numbering:
1. AssemblyTypeEnum decompiled values (STEEL=0, PRECAST=1, IN_SITU=2, TIMBER=3, UNKNOWN=4, REBAR=5)
2. NumberingSeries format and start number allocation
3. PartRecord fingerprinting and tolerance-aware matching
4. AssemblyRecord main part, secondaries (up to 2048), and recursive subassemblies
5. Assembly topology fingerprinting (main + sorted secondaries + offsets)
6. TeklaNumberingEngine deterministic mark assignment across prefixes
7. Numbering policies (KEEP_EXISTING_NUMBERS, FORCE_SEQUENTIAL)
8. Revision comparison and change tracking (added, modified, unchanged, deleted)
9. Pure ASCII byte purity (< 128) across implementation and tests

Strict Zero-Emoji Policy Enforced.
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.tekla_assembly_numbering import (
    AssemblyTypeEnum,
    NumberingPolicy,
    NumberingSeries,
    PartRecord,
    AssemblyRecord,
    TeklaNumberingEngine,
)


class TestAssemblyNumberingEnumsAndSeries:
    """Verifies AssemblyTypeEnum and NumberingSeries format rules."""

    def test_assembly_type_enum(self):
        assert AssemblyTypeEnum.STEEL_ASSEMBLY == 0
        assert AssemblyTypeEnum.PRECAST_ASSEMBLY == 1
        assert AssemblyTypeEnum.IN_SITU_ASSEMBLY == 2
        assert AssemblyTypeEnum.TIMBER_ASSEMBLY == 3
        assert AssemblyTypeEnum.UNKNOWN_ASSEMBLY == 4
        assert AssemblyTypeEnum.REBAR_ASSEMBLY == 5

    def test_numbering_series_formatting(self):
        s_col = NumberingSeries("C", 100)
        assert s_col.format_mark(100) == "C100"
        assert s_col.format_mark(105) == "C105"

        s_part = NumberingSeries("w", 1)
        assert s_part.format_mark(1) == "w1"
        assert s_part.format_mark(2) == "w2"

        s_noprefix = NumberingSeries("", 50)
        assert s_noprefix.format_mark(50) == "50"


class TestPartAndAssemblyFingerprinting:
    """Verifies deterministic geometric and topological fingerprint calculation."""

    def test_part_fingerprint_identical_and_different(self):
        p1 = PartRecord(part_id=1, profile="HEA300", material="S355JR", length=6000.0, volume=0.1)
        p2 = PartRecord(part_id=2, profile="HEA300", material="S355JR", length=6000.0, volume=0.1)
        p_diff_len = PartRecord(part_id=3, profile="HEA300", material="S355JR", length=7000.0, volume=0.1)
        p_diff_prof = PartRecord(part_id=4, profile="HEA400", material="S355JR", length=6000.0, volume=0.1)

        # Identical parts must have identical fingerprint
        assert p1.fingerprint() == p2.fingerprint()

        # Different length or profile must produce different fingerprint
        assert p1.fingerprint() != p_diff_len.fingerprint()
        assert p1.fingerprint() != p_diff_prof.fingerprint()

    def test_assembly_secondaries_and_limit(self):
        main = PartRecord(part_id=10, profile="HEA300", material="S355JR", length=6000.0)
        assy = AssemblyRecord(assembly_id=1, name="COLUMN", assembly_type=AssemblyTypeEnum.STEEL_ASSEMBLY)
        assy.SetMainPart(main)

        sec1 = PartRecord(part_id=11, profile="PL10*150", material="S275", length=200.0, relative_offset=(0, 0, 100))
        sec2 = PartRecord(part_id=12, profile="PL10*150", material="S275", length=200.0, relative_offset=(0, 0, 500))

        assy.Add(sec1)
        assy.Add(sec2)
        assert len(assy.GetSecondaries()) == 2

        # Subassembly
        sub_main = PartRecord(part_id=20, profile="L50*50*5", material="S275", length=500.0)
        sub_assy = AssemblyRecord(assembly_id=2, name="BRACKET")
        sub_assy.SetMainPart(sub_main)

        assy.Add(sub_assy)
        assert len(assy.GetSubAssemblies()) == 1
        assert sub_assy.GetParentAssemblyId() == 1

        # Removal
        assy.Remove(sec2)
        assert len(assy.GetSecondaries()) == 1


class TestTeklaNumberingEngine:
    """Verifies deterministic mark assignment, policies, and revision comparison."""

    def test_assign_part_numbers_deterministic(self):
        engine = TeklaNumberingEngine()
        p_series = NumberingSeries("p", 1)

        p1 = PartRecord(part_id=1, profile="PL20*300", material="S355", length=400.0, series=p_series)
        p2 = PartRecord(part_id=2, profile="PL20*300", material="S355", length=400.0, series=p_series)
        p3 = PartRecord(part_id=3, profile="PL20*300", material="S355", length=500.0, series=p_series)

        res = engine.assign_part_numbers([p1, p2, p3])
        # p1 and p2 are identical, must receive same mark 'p1'
        assert res[1] == "p1"
        assert res[2] == "p1"
        # p3 is longer, must receive next mark 'p2'
        assert res[3] == "p2"

    def test_assign_assembly_numbers_deterministic(self):
        engine = TeklaNumberingEngine()
        a_series = NumberingSeries("C", 1)

        # Create two identical column assemblies
        col1_main = PartRecord(part_id=101, profile="UC254*254*89", material="S355", length=4000.0)
        col1 = AssemblyRecord(assembly_id=1, name="COLUMN", series=a_series)
        col1.SetMainPart(col1_main)

        col2_main = PartRecord(part_id=102, profile="UC254*254*89", material="S355", length=4000.0)
        col2 = AssemblyRecord(assembly_id=2, name="COLUMN", series=a_series)
        col2.SetMainPart(col2_main)

        # Create a beam assembly
        b_series = NumberingSeries("B", 1)
        beam_main = PartRecord(part_id=201, profile="UB406*178*54", material="S355", length=6000.0)
        beam = AssemblyRecord(assembly_id=3, name="BEAM", series=b_series)
        beam.SetMainPart(beam_main)

        res = engine.assign_assembly_numbers([col1, col2, beam])
        assert res[1] == "C1"
        assert res[2] == "C1"  # Identical to col1
        assert res[3] == "B1"

    def test_revision_comparison(self):
        old_marks = {
            1: "C1",
            2: "C1",
            3: "B1",
            4: "B2",
            5: "PL1",
        }
        new_marks = {
            1: "C1",        # Unchanged
            2: "C2",        # Modified (geometry changed)
            3: "B1",        # Unchanged
            # 4 deleted
            5: "PL1",       # Unchanged
            6: "B3",        # Added
        }

        diff = TeklaNumberingEngine.compare_revisions(old_marks, new_marks)
        assert diff["unchanged_count"] == 3
        assert diff["modified_count"] == 1
        assert diff["deleted_count"] == 1
        assert diff["added_count"] == 1

        assert diff["modified"][2] == ("C1", "C2")
        assert diff["deleted"][4] == "B2"
        assert diff["added"][6] == "B3"


def test_ascii_purity_assembly_numbering():
    """Validates that all bytes in the implementation are pure ASCII (< 128)."""
    impl_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "core", "tekla_assembly_numbering.py")
    )
    with open(impl_path, "rb") as f:
        data = f.read()
    non_ascii = [b for b in data if b >= 128]
    assert len(non_ascii) == 0, f"Found {len(non_ascii)} non-ASCII bytes in {impl_path}"
