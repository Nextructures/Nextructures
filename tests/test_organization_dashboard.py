"""
tests/test_organization_dashboard.py

Unit and Integration Tests for Nextructures 2026 Corporate Organizations,
Multi-Tenancy, Team Seat Management, and Dashboard Hub.
"""

import os
import sys
import time
import tempfile
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from core.organization import OrganizationManager, OrgRole, Organization
from core.auth_security import AuthManager, UserSession
from core.licensing import LicensePolicyManager, LicenseTier


@pytest.fixture
def temp_org_mgr():
    """Provides an isolated in-memory OrganizationManager instance."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "test_auth.db"
        mgr = OrganizationManager(sqlite_path=db_path)
        yield mgr
        mgr.close()


@pytest.fixture
def temp_auth_mgr():
    """Provides an isolated in-memory AuthManager with OrganizationManager."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "test_auth_vault.db"
        auth = AuthManager(sqlite_path=db_path)
        yield auth
        auth.close()


def test_organization_creation_and_query(temp_org_mgr):
    """Validates organization creation, slug generation, and query methods."""
    org = temp_org_mgr.create_organization(
        name="Acme Structural Engineers",
        admin_user_id=101,
        seat_limit=8,
        plan_tier="ENTERPRISE",
    )
    assert org.org_id > 0
    assert org.name == "Acme Structural Engineers"
    assert "acme" in org.slug
    assert org.seat_limit == 8
    assert org.plan_tier == "ENTERPRISE"

    fetched = temp_org_mgr.get_organization(org.org_id)
    assert fetched is not None
    assert fetched.name == org.name
    assert fetched.admin_user_id == 101


def test_seat_pooling_and_allocation_limit(temp_org_mgr):
    """Validates that seats are tracked and over-allocation is strictly prevented."""
    org = temp_org_mgr.create_organization(
        name="Small Studio",
        admin_user_id=1,
        seat_limit=2,  # Admin uses 1 seat, only 1 seat remaining
    )

    util = temp_org_mgr.get_seat_utilization(org.org_id)
    assert util["total"] == 2
    assert util["assigned"] == 1  # Admin was auto-enrolled with seat
    assert util["available"] == 1

    # Add second member with seat -> should succeed
    ok, msg = temp_org_mgr.add_member(
        org_id=org.org_id,
        username="Engineer_Bob",
        email="bob@studio.com",
        user_id=2,
        role=OrgRole.LEAD_ENGINEER,
        assign_seat=True,
    )
    assert ok is True

    util2 = temp_org_mgr.get_seat_utilization(org.org_id)
    assert util2["assigned"] == 2
    assert util2["available"] == 0

    # Add third member with seat -> must be REJECTED due to seat quota limit
    ok3, msg3 = temp_org_mgr.add_member(
        org_id=org.org_id,
        username="Detailer_Charlie",
        email="charlie@studio.com",
        user_id=3,
        role=OrgRole.DETAILER,
        assign_seat=True,
    )
    assert ok3 is False
    assert "seats are currently allocated" in msg3

    # But adding without a seat (viewer/pending) succeeds!
    ok4, msg4 = temp_org_mgr.add_member(
        org_id=org.org_id,
        username="Viewer_Dave",
        email="dave@studio.com",
        user_id=4,
        role=OrgRole.VIEWER,
        assign_seat=False,
    )
    assert ok4 is True


def test_toggle_seat_and_member_removal(temp_org_mgr):
    """Validates revoking a seat, freeing capacity, and member removal."""
    org = temp_org_mgr.create_organization(
        name="Apex Detailing",
        admin_user_id=10,
        seat_limit=5,
    )
    temp_org_mgr.add_member(org.org_id, "User_20", "user20@apex.com", 20, OrgRole.DETAILER, assign_seat=True)

    members = temp_org_mgr.get_organization_members(org.org_id)
    m20 = next(m for m in members if m.user_id == 20)
    assert m20.seat_assigned is True

    # Revoke seat
    ok, _ = temp_org_mgr.toggle_seat_allocation(org.org_id, 20, assign=False)
    assert ok is True

    util = temp_org_mgr.get_seat_utilization(org.org_id)
    assert util["assigned"] == 1  # Only admin now has seat

    # Remove member
    ok_rem = temp_org_mgr.remove_member(org.org_id, 20)
    assert ok_rem is True
    members_after = temp_org_mgr.get_organization_members(org.org_id)
    assert not any(m.user_id == 20 for m in members_after)

    # Protection check: cannot remove org admin
    ok_admin_rem = temp_org_mgr.remove_member(org.org_id, 10)
    assert ok_admin_rem is False


def test_workspace_switching(temp_auth_mgr):
    """Validates seamless toggling between Personal and Corporate workspaces."""
    # 1. Register a test user
    ok, _ = temp_auth_mgr.register_user(
        username="JohnDoe",
        email="john@example.com",
        password="Password123!",
        role="Lead Structural Engineer",
        company="Independent Consultant"
    )
    assert ok is True

    session, _ = temp_auth_mgr.login("john@example.com", "Password123!")
    assert session is not None
    assert session.active_org_id is None  # Starts in Personal Workspace

    # 2. Create a corporate organization for this user
    org = temp_auth_mgr.org_mgr.create_organization(
        name="Global Steel Works",
        admin_user_id=session.user_id,
        seat_limit=10,
        corporate_license_key="NEXT-ENT-20271231-ANYNODE-11223344",
        plan_tier="ENTERPRISE",
    )

    # 3. Switch to Corporate Workspace
    ok_sw, updated_session, msg = temp_auth_mgr.switch_user_workspace(session.session_token, org.org_id)
    assert ok_sw is True
    assert updated_session.active_org_id == org.org_id
    assert updated_session.active_org_name == "Global Steel Works"
    assert updated_session.license_tier == "ENTERPRISE"
    assert updated_session.org_role == OrgRole.ORG_ADMIN.value

    # 4. Switch back to Personal Workspace
    ok_p, personal_session, msg_p = temp_auth_mgr.switch_user_workspace(session.session_token, None)
    assert ok_p is True
    assert personal_session.active_org_id is None
    assert personal_session.active_org_name is None


def test_audit_logging(temp_org_mgr):
    """Validates that corporate actions generate structured audit records."""
    org = temp_org_mgr.create_organization("Audit Test Org", 1, seat_limit=5)
    temp_org_mgr.add_member(org.org_id, "Member_A", "a@test.com", 2, OrgRole.DETAILER, assign_seat=True)
    temp_org_mgr.update_member_role(org.org_id, 2, OrgRole.BIM_MANAGER)

    logs = temp_org_mgr.get_audit_logs(org.org_id)
    assert len(logs) >= 3
    actions = [l["action"] for l in logs]
    assert "ORG_CREATED" in actions
    assert "MEMBER_ADDED" in actions
    assert "ROLE_UPDATED" in actions


def test_dashboard_window_instantiation_headless(temp_auth_mgr):
    """Validates that the PySide6 DashboardWindow instantiates cleanly without exceptions."""
    app = QApplication.instance() or QApplication(sys.argv)

    session, _ = temp_auth_mgr.login("admin@openbim.com", "Admin123!")
    license_mgr = LicensePolicyManager()

    from gui.dashboard.dashboard_window import DashboardWindow
    win = DashboardWindow(temp_auth_mgr, license_mgr, session)
    assert win.tabs.count() == 3
    assert win.tabs.tabText(0) == "Personal Dashboard"
    assert win.tabs.tabText(1) == "Corporate Organization"
    assert win.tabs.tabText(2) == "Platform Administration"

    # Verify metrics initialized
    assert win.card_users.lbl_val.text() != ""
    win.close()
