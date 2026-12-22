"""
test_phase79_bcf_trimble_connect.py

Automated Test Suite for Phase 79:
Trimble Connect Cloud Coordination, BCF 2.1/3.0 & Issue Management.
Full commercial parity with Tekla Structures 2024/2025.
Strict Zero-Emoji Policy.
"""
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]

import os
import sys
import tempfile
import pytest
from pathlib import Path

# Ensure OpenBIM is in PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.collaboration.bcf_engine import (
    BcfTopicType, BcfPriority, BcfStatus, BcfComment,
    BcfClippingPlane, BcfCamera, BcfViewpoint, BcfTopic,
    BcfProject, BcfArchiveHandler
)
from core.collaboration.trimble_connect_engine import (
    TrimbleFileStatus, TrimbleFileItem, TrimbleFolder,
    TrimbleProject, TrimbleConnectClient
)


@pytest.fixture
def qapp():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_bcf_topic_enums_and_creation():
    """Verify BCF standard topic types, priorities, and statuses."""
    types = [t.value for t in BcfTopicType]
    for req in ["Clash", "RFI", "DesignChange", "InspectionDefect", "ErectionIssue", "General"]:
        assert req in types

    priorities = [p.value for p in BcfPriority]
    for req in ["Low", "Normal", "High", "Critical"]:
        assert req in priorities

    statuses = [s.value for s in BcfStatus]
    for req in ["Open", "InProgress", "Resolved", "Closed", "Reopened"]:
        assert req in statuses

    topic = BcfTopic(
        guid="TOPIC-001",
        title="Clash at Beam B501",
        topic_type=BcfTopicType.CLASH,
        priority=BcfPriority.HIGH
    )
    assert topic.guid == "TOPIC-001"
    assert topic.title == "Clash at Beam B501"
    assert topic.topic_status == BcfStatus.OPEN


def test_bcf_topic_comments_and_viewpoints():
    """Verify adding comments and viewpoints to a BCF topic."""
    topic = BcfTopic(guid="TOPIC-002", title="RFI on Girder Web")
    c1 = topic.add_comment("Checking with engineer.", author="Jane Doe")
    assert len(topic.comments) == 1
    assert c1.author == "Jane Doe"
    assert "Checking with engineer" in c1.comment

    vp = BcfViewpoint(
        guid="VP-001",
        camera=BcfCamera(camera_view_point=(1000.0, 2000.0, 3000.0)),
        selected_guids=["BEAM-01", "COL-01"]
    )
    topic.add_viewpoint(vp)
    assert len(topic.viewpoints) == 1
    assert topic.viewpoints[0].guid == "VP-001"
    assert "BEAM-01" in topic.viewpoints[0].selected_guids


def test_bcf_camera_and_clipping_planes():
    """Verify camera parameter specifications and clipping planes."""
    cam = BcfCamera(
        camera_view_point=(12000.0, 8000.0, 4500.0),
        camera_direction=(-0.707, -0.707, 0.0),
        camera_up_vector=(0.0, 0.0, 1.0),
        field_of_view=45.0,
        is_perspective=True
    )
    assert cam.camera_view_point == (12000.0, 8000.0, 4500.0)
    assert cam.field_of_view == 45.0

    cp = BcfClippingPlane(
        location=(0.0, 0.0, 5000.0),
        direction=(0.0, 0.0, -1.0)
    )
    assert cp.location == (0.0, 0.0, 5000.0)
    assert cp.direction == (0.0, 0.0, -1.0)


def test_bcf_archive_export_and_import_roundtrip():
    """Verify full .bcfzip export and import roundtrip according to BCF 2.1 schema."""
    project = BcfProject(project_id="PROJ-TEST", project_name="Harbor Tower")

    t1 = BcfTopic(
        guid="11111111-2222-3333-4444-555555555555",
        title="Duct Clash with Beam B10",
        description="HVAC duct crosses flange",
        topic_type=BcfTopicType.CLASH,
        topic_status=BcfStatus.OPEN,
        priority=BcfPriority.CRITICAL,
        assigned_to="HVAC Modeler",
        labels=["MEP", "Steel"]
    )
    t1.add_comment("Move duct 200mm to the east.", author="Structural Lead")

    vp1 = BcfViewpoint(
        guid="aaaa-bbbb-cccc-dddd",
        camera=BcfCamera(
            camera_view_point=(15000.0, 12000.0, 8000.0),
            camera_direction=(-0.577, -0.577, -0.577)
        ),
        selected_guids=["IFC-GUID-BEAM-01"]
    )
    t1.add_viewpoint(vp1)
    project.add_topic(t1)

    with tempfile.TemporaryDirectory() as tmpdir:
        bcf_path = os.path.join(tmpdir, "test_coordination.bcfzip")

        # Export
        BcfArchiveHandler.export_bcfzip(project, bcf_path)
        assert os.path.exists(bcf_path)
        assert os.path.getsize(bcf_path) > 100

        # Import
        imported_proj = BcfArchiveHandler.import_bcfzip(bcf_path)
        topics = imported_proj.get_all_topics()
        assert len(topics) == 1

        imp_t = topics[0]
        assert imp_t.guid == "11111111-2222-3333-4444-555555555555"
        assert imp_t.title == "Duct Clash with Beam B10"
        assert imp_t.topic_type == BcfTopicType.CLASH
        assert imp_t.topic_status == BcfStatus.OPEN
        assert imp_t.priority == BcfPriority.CRITICAL
        assert len(imp_t.comments) == 1
        assert "Move duct" in imp_t.comments[0].comment
        assert len(imp_t.viewpoints) == 1
        assert imp_t.viewpoints[0].camera.camera_view_point[0] == pytest.approx(15000.0, 0.1)
        assert "IFC-GUID-BEAM-01" in imp_t.viewpoints[0].selected_guids


def test_bcf_archive_import_invalid_or_missing():
    """Verify exception handling when importing non-existent BCF package."""
    with pytest.raises(FileNotFoundError):
        BcfArchiveHandler.import_bcfzip("non_existent_package.bcfzip")


def test_trimble_file_status_and_items():
    """Verify Trimble file items, statuses, and properties."""
    f = TrimbleFileItem(
        file_id="F-01",
        name="Main_Steel.ifc",
        size_bytes=1048576,
        version=3,
        status=TrimbleFileStatus.SYNCHRONIZED
    )
    assert f.file_id == "F-01"
    assert f.size_bytes == 1048576
    assert f.version == 3
    assert f.status == TrimbleFileStatus.SYNCHRONIZED


def test_trimble_folder_hierarchy():
    """Verify folder directory tree construction."""
    root = TrimbleFolder("root", "Project Root")
    models = TrimbleFolder("f-models", "Models")
    root.add_subfolder(models)

    file1 = TrimbleFileItem("f-01", "Model.ifc", 500000)
    models.add_file(file1)

    assert len(root.subfolders) == 1
    assert root.subfolders[0].parent_id == "root"
    assert len(root.subfolders[0].files) == 1
    assert root.subfolders[0].files[0].name == "Model.ifc"


def test_trimble_connect_client_init():
    """Verify TrimbleConnectClient initializes with standard folders and sample models."""
    client = TrimbleConnectClient(project_name="Metro Station")
    assert client.active_project.name == "Metro Station"
    assert client.is_connected is True

    root = client.active_project.root_folder
    folder_names = [sub.name for sub in root.subfolders]
    assert any("3D Models" in name for name in folder_names)
    assert any("Drawings" in name for name in folder_names)


def test_trimble_connect_add_issue():
    """Verify creating issues through TrimbleConnectClient."""
    client = TrimbleConnectClient()
    issue = client.add_issue(
        title="Column C1 Anchor Bolt Spacing",
        topic_type=BcfTopicType.RFI,
        priority=BcfPriority.HIGH,
        description="Verify edge clearance on foundation pedestal",
        assigned_to="Concrete Subcontractor"
    )
    assert issue.title == "Column C1 Anchor Bolt Spacing"
    assert issue.topic_type == BcfTopicType.RFI
    assert issue.assigned_to == "Concrete Subcontractor"

    retrieved = client.active_project.bcf_project.get_topic(issue.guid)
    assert retrieved is not None
    assert retrieved.guid == issue.guid


def test_trimble_connect_update_issue_status():
    """Verify updating issue status with automated audit log comment."""
    client = TrimbleConnectClient()
    issue = client.add_issue("Clearance clash", BcfTopicType.CLASH)
    assert issue.topic_status == BcfStatus.OPEN

    # Transition to RESOLVED
    res = client.update_issue_status(
        topic_guid=issue.guid,
        new_status=BcfStatus.RESOLVED,
        comment_text="Resolved by shifting brace by 50mm",
        author="Engineer Smith"
    )
    assert res is True
    assert issue.topic_status == BcfStatus.RESOLVED
    assert len(issue.comments) == 1
    assert "Status changed from Open to Resolved" in issue.comments[0].comment
    assert issue.comments[0].author == "Engineer Smith"


def test_trimble_connect_coordination_metrics():
    """Verify rollup metrics calculation for cloud coordination dashboard."""
    client = TrimbleConnectClient()
    t1 = client.add_issue("Clash 1", BcfTopicType.CLASH, BcfPriority.CRITICAL, assigned_to="Alice")
    t2 = client.add_issue("RFI 1", BcfTopicType.RFI, BcfPriority.HIGH, assigned_to="Bob")
    t3 = client.add_issue("General 1", BcfTopicType.GENERAL, BcfPriority.NORMAL, assigned_to="Alice")

    client.update_issue_status(t3.guid, BcfStatus.RESOLVED)

    metrics = client.compute_coordination_metrics()
    assert metrics["total_issues"] == 3
    assert metrics["open_count"] == 2
    assert metrics["resolved_count"] == 1
    assert metrics["clashes_count"] == 1
    assert metrics["rfis_count"] == 1
    assert metrics["critical_count"] == 1
    assert metrics["resolution_rate_pct"] == pytest.approx(33.3, 0.1)
    assert metrics["assignee_distribution"]["Alice"] == 2
    assert metrics["assignee_distribution"]["Bob"] == 1


def test_trimble_connect_export_csv_register():
    """Verify CSV issue register export."""
    client = TrimbleConnectClient()
    client.add_issue("Beam penetration", BcfTopicType.CLASH, BcfPriority.CRITICAL)

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "issue_register.csv")
        client.export_csv_issue_register(csv_path)

        assert os.path.exists(csv_path)
        with open(csv_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "Topic_Guid" in content
            assert "Beam penetration" in content
            assert "Critical" in content


def test_trimble_connect_export_html_report():
    """Verify HTML coordination report export."""
    client = TrimbleConnectClient()
    client.add_issue("Flange cutback", BcfTopicType.DESIGN_CHANGE, BcfPriority.NORMAL)

    with tempfile.TemporaryDirectory() as tmpdir:
        html_path = os.path.join(tmpdir, "coordination.html")
        client.export_html_coordination_report(html_path)

        assert os.path.exists(html_path)
        with open(html_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "<!DOCTYPE html>" in content
            assert "Flange cutback" in content
            assert "DesignChange" in content
            assert "Total Issues" in content


def test_trimble_connect_export_json():
    """Verify complete JSON ledger export."""
    client = TrimbleConnectClient("Skyline Bridge")
    client.add_issue("Girder splice", BcfTopicType.STRUCTURAL)

    with tempfile.TemporaryDirectory() as tmpdir:
        json_path = os.path.join(tmpdir, "coordination.json")
        client.export_json(json_path)

        assert os.path.exists(json_path)
        with open(json_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "Skyline Bridge" in content
            assert "Girder splice" in content


def test_trimble_connect_dialog_init_and_tabs(qapp):
    """Verify PySide6 dialog initialization, 3 tabs, and table population."""
    from gui.dialogs.trimble_connect_dialog import TrimbleConnectDialog
    dlg = TrimbleConnectDialog()
    assert dlg.windowTitle().startswith("Trimble Connect Cloud Coordination")
    assert dlg.tab_widget.count() == 3

    # Check files and issues tables populated
    assert dlg.table_files.rowCount() >= 2
    assert dlg.table_issues.rowCount() >= 3

    # Switch tabs
    dlg.tab_widget.setCurrentIndex(1)
    assert dlg.tab_widget.currentIndex() == 1
    dlg.tab_widget.setCurrentIndex(2)
    assert dlg.tab_widget.currentIndex() == 2

    dlg.close()


def test_bcf_viewpoint_preview_widget_rendering(qapp):
    """Verify 2D CAD camera frustum canvas renders cleanly offscreen."""
    from gui.dialogs.trimble_connect_dialog import BcfViewpointPreviewWidget
    from PySide6.QtGui import QPixmap

    widget = BcfViewpointPreviewWidget()
    vp = BcfViewpoint(
        guid="VP-TEST",
        camera=BcfCamera(
            camera_view_point=(18000.0, 15000.0, 9000.0),
            camera_direction=(-0.707, -0.707, -0.4),
            field_of_view=55.0
        ),
        selected_guids=["BEAM-B501", "COLUMN-C101"],
        clipping_planes=[BcfClippingPlane((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))]
    )
    widget.update_viewpoint(vp)

    pixmap = QPixmap(500, 300)
    widget.render(pixmap)
    assert not pixmap.isNull()
    assert pixmap.width() == 500
    assert pixmap.height() == 300


def test_zero_emoji_compliance_phase79():
    """Verify strict Zero-Emoji Policy across all Phase 79 files."""
    phase79_files = [
        Path(str(_OPENBIM_ROOT / "core/collaboration/bcf_engine.py")),
        Path(str(_OPENBIM_ROOT / "core/collaboration/trimble_connect_engine.py")),
        Path(str(_OPENBIM_ROOT / "core/collaboration/__init__.py")),
        Path(str(_OPENBIM_ROOT / "gui/dialogs/trimble_connect_dialog.py")),
    ]

    for p in phase79_files:
        full_path = Path(__file__).parent.parent / p.relative_to(str(_OPENBIM_ROOT))
        assert full_path.exists(), f"File {full_path} missing"
        content = full_path.read_text(encoding="utf-8")
        for char in content:
            code_point = ord(char)
            is_emoji = (
                0x1F600 <= code_point <= 0x1F64F or  # Emoticons
                0x1F300 <= code_point <= 0x1F5FF or  # Misc Symbols and Pictographs
                0x1F680 <= code_point <= 0x1F6FF or  # Transport and Map
                0x1F700 <= code_point <= 0x1F77F or  # Alchemical Symbols
                0x1F780 <= code_point <= 0x1F7FF or  # Geometric Shapes Extended
                0x1F800 <= code_point <= 0x1F8FF or  # Supplemental Arrows-C
                0x1F900 <= code_point <= 0x1F9FF or  # Supplemental Symbols and Pictographs
                0x1FA00 <= code_point <= 0x1FA6F or  # Chess Symbols
                0x1FA70 <= code_point <= 0x1FAFF or  # Symbols and Pictographs Extended-A
                0x2600 <= code_point <= 0x26FF or    # Misc symbols
                0x2700 <= code_point <= 0x27BF       # Dingbats
            )
            assert not is_emoji, f"Emoji character U+{code_point:04X} detected in {p}"
