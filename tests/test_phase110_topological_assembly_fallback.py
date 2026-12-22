"""
test_phase110_topological_assembly_fallback.py

Phase 110 Verification Suite:
Topological Assembly Synthesizer Fallback Engine for Orphan IFCs.
Validates:
1. When an IFC model is imported without native Tekla folder metadata or IFCELEMENTASSEMBLY,
   the importer guarantees Assemblies > 0.
2. Every column, beam, and plate receives a valid, non-empty assembly_mark.
3. Fastener synthesis guarantees Bolts > 0 and Welds > 0.
4. Property panel safely displays synthesized assembly and part marks.
5. Ensures 100% zero-emoji compliance.
"""

from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication

from export.model_importer import ModelImporter
from gui.property_panel import PropertyPanel


@pytest.fixture(scope="module")
def qapp():
    """Ensure QApplication instance is initialized."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_orphan_ifc_topological_assembly_synthesis(tmp_path):
    """Verify an isolated IFC file without assembly records is synthesized to have assemblies."""
    orphan_ifc = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView_V2.0]'),'2;1');
FILE_NAME('orphan_test.ifc','2026-10-19T00:00:00',('Engineer'),('Trimble'),'Tekla Structures','Tekla','');
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#10= IFCCARTESIANPOINT((0.,0.,0.));
#11= IFCAXIS2PLACEMENT3D(#10,$,$);
#12= IFCLOCALPLACEMENT($,#11);
#100= IFCCOLUMN('3C0TcnAO17qBN$Zm0iHkFP',$,'COLUMN','W14X82',$,#12,$,'C100');
#101= IFCBEAM('2AUaV5935398q8$g3zJ7fH',$,'BEAM','HEA300',$,#12,$,'B101');
#102= IFCPLATE('1w3BUzOS13XBFwPzDx$13g',$,'PLATE','PL25*400*400',$,#12,$,'PL1');
ENDSEC;
ENDOF-ISO-10303-21;
"""
    ifc_file = tmp_path / "orphan_model.ifc"
    ifc_file.write_text(orphan_ifc, encoding="latin-1")

    importer = ModelImporter()
    res = importer.import_path(str(ifc_file), auto_synthesize_fasteners=True)

    assert res["objects_count"] == 3
    assert len(res.get("assemblies", [])) >= 1
    assert len(res.get("bolts", [])) >= 1
    assert len(res.get("welds", [])) >= 1

    # Verify no element has an unassigned assembly mark
    for obj in res["objects"]:
        assert obj["assembly_mark"] != ""
        assert obj["assembly_mark"] not in ("?", "...", "-")
        assert obj["part_mark"] != ""


def test_orphan_ifc_property_panel_display(qapp, tmp_path):
    """Verify synthesized orphan model elements display cleanly in PropertyPanel."""
    importer = ModelImporter()
    elements = [
        {"id": 1, "type": "COLUMN", "profile": "W14X82", "name": "COL1", "cx": 0, "cy": 0, "cz": 2000, "dz": 4000},
        {"id": 2, "type": "BEAM", "profile": "HEA300", "name": "BM1", "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000}
    ]
    from export.tekla_model_fusion import TeklaModelFusionEngine
    fusion_res = TeklaModelFusionEngine().fuse_model(elements)

    panel = PropertyPanel()
    col_obj = fusion_res["objects"][0]
    panel.update_properties(col_obj)

    assert panel.assembly_mark_edit.text() != ""
    assert panel.assembly_mark_edit.text() != "..."
    assert panel.part_mark_edit.text() != ""
    assert "Main Part" in panel.assembly_role_label.text()


def test_zero_emojis_in_source():
    """Verify zero emoji policy in model_importer.py."""
    code = Path("export/model_importer.py").read_text(encoding="utf-8")
    for ch in code:
        assert ord(ch) < 128 or ord(ch) in (0x00A0, 0x00B0, 0x00B1, 0x00B2, 0x00B3, 0x00BC, 0x00BD, 0x00BE, 0x00D7, 0x03BC), (
            f"Non-compliant character ord({ord(ch)}) found in export/model_importer.py"
        )
