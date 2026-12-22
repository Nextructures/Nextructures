"""
OpenBIM/tests/test_sprint28_role_and_emoji_enhancements.py

Automated verification suite for:
1. Workstation PC name centered in HomeScreen entrance.
2. Role-based Dashboard tab segregation (guest: 1 tab, member: 2 tabs, admin: 3 tabs).
3. Compare Tekla Metadata comparator access control (Admin accounts only).
4. Full removal of emojis from user-facing buttons, replaced by 3D CAD vector icons.
"""

import sys
import os
import re
import pytest
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt

from core.auth_security import AuthManager, UserSession
from core.licensing import LicensePolicyManager
from gui.home_screen import HomeScreenWindow
from gui.dashboard.dashboard_window import DashboardWindow
from gui.main_window import MainWindow
from gui.floating_mini_toolbar import FloatingMiniToolbar
from gui.property_panel import PropertyPanel
from gui.clash_inspector_dock import ClashInspectorDock


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_entrance_pc_name_and_centering(qapp):
    """Verifies that workstation PC name is displayed and centered in HomeScreenWindow."""
    import socket
    pc_name = os.environ.get("COMPUTERNAME") or socket.gethostname() or "LocalPC"
    
    win = HomeScreenWindow()
    # Check initial label contains workstation PC name
    assert pc_name in win.lbl_username.text() or pc_name in win.lbl_role_badge.text()
    assert win.lbl_username.alignment() & Qt.AlignmentFlag.AlignHCenter
    assert win.lbl_role_badge.alignment() & Qt.AlignmentFlag.AlignHCenter

    # Test when session logs in
    admin_session = UserSession(
        session_token="token_admin_test",
        user_id=1,
        username="ApexAdmin",
        email="admin@apex.com",
        role="Administrator",
        company="Apex Detailing",
        created_at=0.0,
        expires_at=9999999999.0
    )
    win._update_header_for_session(admin_session)
    assert pc_name in win.lbl_username.text()
    assert "ApexAdmin" in win.lbl_username.text()
    assert win.lbl_username.alignment() & Qt.AlignmentFlag.AlignHCenter
    assert win.lbl_role_badge.alignment() & Qt.AlignmentFlag.AlignHCenter

    # Test when user logs out
    win._do_logout()
    assert pc_name in win.lbl_username.text()
    assert win.lbl_username.alignment() & Qt.AlignmentFlag.AlignHCenter
    assert win.lbl_role_badge.alignment() & Qt.AlignmentFlag.AlignHCenter


def test_dashboard_role_segmentation_guest(qapp):
    """Guest / unsigned-in user must ONLY see 1 tab: Personal Dashboard."""
    auth_mgr = AuthManager()
    lic_mgr = LicensePolicyManager()
    dash = DashboardWindow(auth_mgr, lic_mgr, session=None)
    
    assert dash.tabs.count() == 1
    assert "Personal Dashboard" in dash.tabs.tabText(0)
    assert not dash.tabs.tabIcon(0).isNull()


def test_dashboard_role_segmentation_member(qapp):
    """Signed-in regular member must see 2 tabs: Personal Dashboard & Corporate Organization."""
    auth_mgr = AuthManager()
    lic_mgr = LicensePolicyManager()
    member_session = UserSession(
        session_token="token_mem_test",
        user_id=2,
        username="JohnDetailer",
        email="john@apex.com",
        role="Senior Steel Detailer",
        company="Apex Detailing",
        created_at=0.0,
        expires_at=9999999999.0
    )
    dash = DashboardWindow(auth_mgr, lic_mgr, session=member_session)
    
    assert dash.tabs.count() == 2
    assert "Personal Dashboard" in dash.tabs.tabText(0)
    assert "Corporate Organization" in dash.tabs.tabText(1)
    assert not dash.tabs.tabIcon(0).isNull()
    assert not dash.tabs.tabIcon(1).isNull()


def test_dashboard_role_segmentation_admin(qapp):
    """Signed-in Administrator must see 3 tabs: Personal, Corporate, and Platform Administration."""
    auth_mgr = AuthManager()
    lic_mgr = LicensePolicyManager()
    admin_session = UserSession(
        session_token="token_admin_test",
        user_id=1,
        username="SuperAdmin",
        email="admin@k2.com",
        role="Lead System Administrator",
        company="K2 Engineering",
        created_at=0.0,
        expires_at=9999999999.0
    )
    dash = DashboardWindow(auth_mgr, lic_mgr, session=admin_session)
    
    assert dash.tabs.count() == 3
    assert "Personal Dashboard" in dash.tabs.tabText(0)
    assert "Corporate Organization" in dash.tabs.tabText(1)
    assert "Platform Administration" in dash.tabs.tabText(2)
    assert not dash.tabs.tabIcon(0).isNull()
    assert not dash.tabs.tabIcon(1).isNull()
    assert not dash.tabs.tabIcon(2).isNull()


def test_metadata_comparator_access_guard_home_screen(qapp, monkeypatch):
    """Verify HomeScreen comparator access is blocked for non-admin and allowed for admin."""
    win = HomeScreenWindow()
    
    # 1. Unsigned-in guest attempt -> blocked
    warning_called = []
    def mock_warning(parent, title, msg):
        warning_called.append((title, msg))
    monkeypatch.setattr(QMessageBox, "warning", mock_warning)

    win.current_session = None
    win._open_metadata_comparator()
    assert len(warning_called) == 1
    assert "Administrator Access Required" in warning_called[0][0]

    # 2. Regular member attempt -> blocked
    warning_called.clear()
    win.current_session = UserSession(
        session_token="tok1", user_id=2, username="Sam", email="s@s.com", role="Detailer",
        company="Co", created_at=0.0, expires_at=9999999999.0
    )
    win._open_metadata_comparator()
    assert len(warning_called) == 1
    assert "Administrator Access Required" in warning_called[0][0]

    # 3. Admin user attempt -> allowed (dialog is opened)
    dialog_executed = []
    from gui.dialogs.metadata_comparator_dialog import MetadataComparatorDialog
    monkeypatch.setattr(MetadataComparatorDialog, "exec", lambda self: dialog_executed.append(True))
    
    win.current_session = UserSession(
        session_token="tok2", user_id=1, username="AdminUser", email="a@a.com", role="Administrator",
        company="Co", created_at=0.0, expires_at=9999999999.0
    )
    win._open_metadata_comparator()
    assert len(dialog_executed) == 1


def test_metadata_comparator_access_guard_main_window(qapp, monkeypatch):
    """Verify MainWindow comparator access is blocked for non-admin and allowed for admin."""
    main_win = MainWindow()
    
    warning_called = []
    def mock_warning(parent, title, msg):
        warning_called.append((title, msg))
    monkeypatch.setattr(QMessageBox, "warning", mock_warning)

    # 1. Non-admin
    main_win.current_session = None
    main_win._open_metadata_comparator()
    assert len(warning_called) == 1
    assert "Administrator Access Required" in warning_called[0][0]

    # 2. Admin
    dialog_executed = []
    from gui.dialogs.metadata_comparator_dialog import MetadataComparatorDialog
    monkeypatch.setattr(MetadataComparatorDialog, "exec", lambda self: dialog_executed.append(True))
    
    main_win.current_session = UserSession(
        session_token="tok2", user_id=1, username="AdminBoss", email="b@a.com", role="System Admin",
        company="Co", created_at=0.0, expires_at=9999999999.0
    )
    main_win._open_metadata_comparator()
    assert len(dialog_executed) == 1


def test_buttons_emoji_free_and_iconified(qapp):
    """Ensures buttons in UI components do not contain emojis and have 3D icons."""
    has_emoji = lambda s: bool(re.search(r'[\U00010000-\U0010ffff]|[\u2600-\u27bf]', s))

    # 1. Floating Mini Toolbar
    mini = FloatingMiniToolbar()
    for btn in [mini.btn_gap_10, mini.btn_inquire_gap, mini.btn_rotate, mini.btn_flip, mini.btn_delete]:
        assert not has_emoji(btn.text())
        assert not btn.icon().isNull()

    # 2. Property Panel
    prop = PropertyPanel()
    assert not has_emoji(prop.btn_delete.text())
    assert not prop.btn_delete.icon().isNull()

    # 3. Clash Inspector Dock
    clash = ClashInspectorDock()
    for btn in [clash.btn_run, clash.btn_clear, clash.btn_zoom, clash.btn_approve, clash.btn_export]:
        assert not has_emoji(btn.text())
        assert not btn.icon().isNull()

    # 4. Dashboard Window
    auth_mgr = AuthManager()
    lic_mgr = LicensePolicyManager()
    dash = DashboardWindow(auth_mgr, lic_mgr, session=None)
    for i in range(dash.tabs.count()):
        assert not has_emoji(dash.tabs.tabText(i))
