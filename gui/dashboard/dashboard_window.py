"""
gui/dashboard/dashboard_window.py

Unified Control Dashboard Hub for Nextructures 2026.
Provides:
1. Personal User Dashboard: Profile editing, license status, workspace switcher.
2. Corporate Organization Dashboard: Multi-tenant seat allocation, team roles, member invites, audit trail.
3. Platform Super-Admin Dashboard: Global metrics, cryptographic license generator, system policy switch.
"""

from __future__ import annotations
import time
from typing import Optional, List, Dict, Any

from PySide6.QtWidgets import (
    QDialog, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTabWidget, QTableWidget, QTableWidgetItem,
    QHeaderView, QComboBox, QGroupBox, QFormLayout, QMessageBox,
    QProgressBar, QFrame, QScrollArea, QApplication, QSplitter
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QColor, QIcon, QPainter, QBrush

from core.version import DISPLAY_VERSION, __version__
from core.auth_security import AuthManager, UserSession, UserAccount
from core.licensing import (
    LicensePolicyManager, LicensePolicyMode, LicenseTier,
    LicenseInfo, get_hardware_id
)
from core.organization import OrganizationManager, OrgRole, Organization, OrganizationMember


class CircularAvatar(QWidget):
    """Circular colored avatar badge."""
    def __init__(self, letter: str, color_hex: str, size: int = 42, parent=None):
        super().__init__(parent)
        self.letter = letter.upper()[:1] if letter else "?"
        self.color_hex = color_hex or "#0284c7"
        self.setFixedSize(size, size)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QBrush(QColor(self.color_hex)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(0, 0, self.width(), self.height())
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", int(self.width() * 0.45), QFont.Weight.Bold))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.letter)


class DashboardWindow(QDialog):
    """
    Nextructures 2026 Unified Control Dashboard Hub.
    """
    workspace_changed = Signal(object) # Emits updated UserSession
    license_changed = Signal(object)   # Emits updated LicenseInfo

    def __init__(
        self,
        auth_mgr: AuthManager,
        license_mgr: LicensePolicyManager,
        session: Optional[UserSession] = None,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.auth_mgr = auth_mgr
        self.license_mgr = license_mgr
        self.session = session
        self.org_mgr = getattr(auth_mgr, "org_mgr", OrganizationManager())

        self.setWindowTitle(f"{DISPLAY_VERSION} -- Control Dashboard Hub")
        self.resize(1080, 720)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._setup_ui()
        self._apply_styling()
        self._refresh_all_data()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # Header Bar: Logo & Active Workspace Badge
        header = QHBoxLayout()
        header.setSpacing(14)

        lbl_title = QLabel(f"<b>{DISPLAY_VERSION}</b> Control Dashboard")
        lbl_title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #0284c7;")
        header.addWidget(lbl_title)

        header.addStretch()

        self.lbl_workspace_badge = QLabel("Workspace: [Personal]")
        self.lbl_workspace_badge.setStyleSheet("""
            background-color: rgba(2, 132, 199, 0.12);
            color: #0284c7;
            font-weight: bold;
            font-size: 11px;
            padding: 6px 14px;
            border-radius: 12px;
            border: 1px solid rgba(2, 132, 199, 0.3);
        """)
        header.addWidget(self.lbl_workspace_badge)

        btn_close = QPushButton("Close")
        btn_close.setFixedHeight(30)
        btn_close.clicked.connect(self.accept)
        header.addWidget(btn_close)

        main_layout.addLayout(header)

        # Tab Widget
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)

        # Build all tab views
        self.tab_user = QWidget()
        self._setup_user_tab(self.tab_user)

        self.tab_corporate = QWidget()
        self._setup_corporate_tab(self.tab_corporate)

        self.tab_admin = QWidget()
        self._setup_admin_tab(self.tab_admin)

        self._configure_tabs()
        main_layout.addWidget(self.tabs)

    def _configure_tabs(self) -> None:
        """
        Role-based tab segregation:
        1. Personal Dashboard: Always visible (guest & signed-in users).
        2. Corporate Organization: Visible to signed-in members.
        3. Platform Administration: Visible ONLY to signed-in Administrators.
        """
        self.tabs.clear()
        from gui.ribbon_icons import RibbonIconPainter
        self.tabs.setIconSize(QSize(18, 18))

        # Tab 1: Personal User Dashboard (Visible to all users)
        self.tabs.addTab(self.tab_user, RibbonIconPainter.get_icon("Properties"), "Personal Dashboard")

        is_signed_in = self.session is not None
        is_admin = False
        if is_signed_in:
            role = (self.session.role or "").lower()
            if "admin" in role or getattr(self.session, "is_admin", False):
                is_admin = True

        # Tab 2: Corporate Organization Dashboard (Signed-in users)
        if is_signed_in:
            self.tabs.addTab(self.tab_corporate, RibbonIconPainter.get_icon("ref model"), "Corporate Organization")

        # Tab 3: Platform Super-Admin (Signed-in Admin users only)
        if is_signed_in and is_admin:
            self.tabs.addTab(self.tab_admin, RibbonIconPainter.get_icon("clash"), "Platform Administration")

    def _apply_styling(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #f8fafc;
                color: #0f172a;
                font-family: 'Segoe UI', sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #cbd5e1;
                background-color: #ffffff;
                border-radius: 8px;
                top: -1px;
            }
            QTabBar::tab {
                background-color: #e2e8f0;
                color: #475569;
                padding: 10px 22px;
                font-weight: 600;
                font-size: 12px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 4px;
                border: 1px solid #cbd5e1;
                border-bottom: none;
            }
            QTabBar::tab:selected {
                background-color: #ffffff;
                color: #0284c7;
                border-top: 3px solid #0284c7;
            }
            QGroupBox {
                font-weight: bold;
                font-size: 12px;
                color: #1e293b;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 14px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: #0284c7;
            }
            QLineEdit, QComboBox {
                background-color: #ffffff;
                color: #0f172a;
                border: 1px solid #cbd5e1;
                padding: 8px 12px;
                border-radius: 6px;
                font-size: 12px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #0284c7;
            }
            QPushButton {
                background-color: #f1f5f9;
                color: #0f172a;
                border: 1px solid #cbd5e1;
                padding: 8px 18px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #e2e8f0;
                border-color: #0284c7;
            }
            QPushButton#primaryBtn {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #0057a8);
                color: #ffffff;
                border: none;
            }
            QPushButton#primaryBtn:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0369a1, stop:1 #004588);
            }
            QTableWidget {
                background-color: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                gridline-color: #f1f5f9;
            }
            QTableWidget::item {
                padding: 6px 10px;
                border-bottom: 1px solid #f1f5f9;
                color: #1e293b;
            }
            QHeaderView::section {
                background-color: #f8fafc;
                color: #475569;
                padding: 8px 10px;
                font-weight: bold;
                border: 1px solid #e2e8f0;
            }
            QProgressBar {
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                text-align: center;
                background-color: #e2e8f0;
                font-size: 10px;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10b981, stop:1 #059669);
                border-radius: 5px;
            }
        """)

    # ==========================================================================
    # TAB 1: Personal User Dashboard
    # ==========================================================================
    def _setup_user_tab(self, parent: QWidget) -> None:
        layout = QVBoxLayout(parent)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        splitter = QSplitter(Qt.Horizontal)

        # Left Column: Profile Card & Editor
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)

        grp_profile = QGroupBox("My Engineer Profile")
        form_profile = QFormLayout(grp_profile)
        form_profile.setSpacing(10)

        # Avatar Row
        avatar_row = QHBoxLayout()
        self.lbl_avatar = CircularAvatar("?", "#0284c7", 44)
        avatar_row.addWidget(self.lbl_avatar)
        
        bio_v = QVBoxLayout()
        self.lbl_profile_name = QLabel("Guest Engineer")
        self.lbl_profile_name.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        self.lbl_profile_role = QLabel("Not Signed In")
        self.lbl_profile_role.setStyleSheet("color: #64748b; font-size: 11px;")
        bio_v.addWidget(self.lbl_profile_name)
        bio_v.addWidget(self.lbl_profile_role)
        avatar_row.addLayout(bio_v)
        avatar_row.addStretch()
        form_profile.addRow(avatar_row)

        self.txt_username = QLineEdit()
        form_profile.addRow("Display Name:", self.txt_username)

        self.txt_email = QLineEdit()
        self.txt_email.setReadOnly(True)
        form_profile.addRow("Email Address:", self.txt_email)

        self.txt_company = QLineEdit()
        form_profile.addRow("Company / Firm:", self.txt_company)

        self.cmb_color = QComboBox()
        self.cmb_color.addItems(["#0284c7 (Ocean Blue)", "#10b981 (Emerald)", "#f97316 (Orange)", "#8b5cf6 (Purple)", "#f43f5e (Rose)"])
        form_profile.addRow("Avatar Color:", self.cmb_color)

        self.txt_new_password = QLineEdit()
        self.txt_new_password.setEchoMode(QLineEdit.Password)
        self.txt_new_password.setPlaceholderText("Leave blank to keep unchanged")
        form_profile.addRow("New Password:", self.txt_new_password)

        from gui.ribbon_icons import RibbonIconPainter

        btn_save_profile = QPushButton("Save Profile Changes")
        btn_save_profile.setIcon(RibbonIconPainter.get_icon("save"))
        btn_save_profile.setIconSize(QSize(16, 16))
        btn_save_profile.setObjectName("primaryBtn")
        btn_save_profile.clicked.connect(self._save_profile)
        form_profile.addRow("", btn_save_profile)

        left_layout.addWidget(grp_profile)
        left_layout.addStretch()
        splitter.addWidget(left_widget)

        # Right Column: Workspace Switcher & License Status
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)

        # 1. Workspace Switcher Box
        grp_workspace = QGroupBox("Active Workspace Selector")
        w_layout = QVBoxLayout(grp_workspace)
        w_layout.setSpacing(10)

        w_layout.addWidget(QLabel("Select whether to work in your Personal Sandbox or an enrolled Corporate Organization:"))
        
        self.cmb_workspaces = QComboBox()
        w_layout.addWidget(self.cmb_workspaces)

        btn_switch_workspace = QPushButton("Switch Active Workspace")
        btn_switch_workspace.setIcon(RibbonIconPainter.get_icon("work plane"))
        btn_switch_workspace.setIconSize(QSize(16, 16))
        btn_switch_workspace.setObjectName("primaryBtn")
        btn_switch_workspace.clicked.connect(self._switch_workspace)
        w_layout.addWidget(btn_switch_workspace)

        right_layout.addWidget(grp_workspace)

        # 2. License Status Box
        grp_license = QGroupBox("Software Entitlement & License")
        lic_form = QFormLayout(grp_license)
        lic_form.setSpacing(10)

        self.lbl_lic_tier = QLabel("COMMUNITY FREE (100% Free Open-Source)")
        self.lbl_lic_tier.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.lbl_lic_tier.setStyleSheet("color: #10b981;")
        lic_form.addRow("License Tier:", self.lbl_lic_tier)

        self.lbl_lic_hwid = QLabel(get_hardware_id())
        self.lbl_lic_hwid.setFont(QFont("Consolas", 10))
        lic_form.addRow("Machine HWID:", self.lbl_lic_hwid)

        self.txt_license_key_input = QLineEdit()
        self.txt_license_key_input.setPlaceholderText("NEXT-PRO-20271231-ANYNODE-XXXXXXXX")
        lic_form.addRow("Product Key:", self.txt_license_key_input)

        btn_activate = QPushButton("Activate License Key")
        btn_activate.setIcon(RibbonIconPainter.get_icon("Properties"))
        btn_activate.setIconSize(QSize(16, 16))
        btn_activate.clicked.connect(self._activate_license_key)
        lic_form.addRow("", btn_activate)

        right_layout.addWidget(grp_license)
        right_layout.addStretch()
        splitter.addWidget(right_widget)

        splitter.setSizes([500, 500])
        layout.addWidget(splitter)

    # ==========================================================================
    # TAB 2: Corporate Organization Dashboard
    # ==========================================================================
    def _setup_corporate_tab(self, parent: QWidget) -> None:
        layout = QVBoxLayout(parent)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        # Organization Banner & Seat Utilization Gauge
        banner_box = QGroupBox("Corporate Organization Overview")
        banner_layout = QVBoxLayout(banner_box)
        banner_layout.setSpacing(8)

        top_h = QHBoxLayout()
        self.lbl_org_title = QLabel("No Corporate Organization Selected")
        self.lbl_org_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self.lbl_org_title.setStyleSheet("color: #0284c7;")
        top_h.addWidget(self.lbl_org_title)

        top_h.addStretch()

        self.lbl_seat_stats = QLabel("Seats: 0 / 0 Assigned")
        self.lbl_seat_stats.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        top_h.addWidget(self.lbl_seat_stats)
        banner_layout.addLayout(top_h)

        self.seat_progress = QProgressBar()
        self.seat_progress.setRange(0, 100)
        self.seat_progress.setValue(0)
        self.seat_progress.setFixedHeight(18)
        banner_layout.addWidget(self.seat_progress)

        layout.addWidget(banner_box)

        # Team Members Action Row
        action_row = QHBoxLayout()
        action_row.setSpacing(10)

        lbl_team_hdr = QLabel("Company Team Members & Seat Allocations:")
        lbl_team_hdr.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        action_row.addWidget(lbl_team_hdr)

        action_row.addStretch()

        from gui.ribbon_icons import RibbonIconPainter

        btn_invite_member = QPushButton("Invite Team Member")
        btn_invite_member.setIcon(RibbonIconPainter.get_icon("custom component"))
        btn_invite_member.setIconSize(QSize(16, 16))
        btn_invite_member.setObjectName("primaryBtn")
        btn_invite_member.clicked.connect(self._open_invite_member_dialog)
        action_row.addWidget(btn_invite_member)

        btn_create_org = QPushButton("New Organization")
        btn_create_org.setIcon(RibbonIconPainter.get_icon("Assembly"))
        btn_create_org.setIconSize(QSize(16, 16))
        btn_create_org.clicked.connect(self._open_create_org_dialog)
        action_row.addWidget(btn_create_org)

        layout.addLayout(action_row)

        # Team Members Table
        self.tbl_members = QTableWidget(0, 6)
        self.tbl_members.setHorizontalHeaderLabels(["ID", "Name", "Email", "Corporate Role", "Seat Status", "Actions"])
        self.tbl_members.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_members.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tbl_members.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        layout.addWidget(self.tbl_members)

        # Corporate Audit Log Expander
        self.tbl_audit = QTableWidget(0, 4)
        self.tbl_audit.setHorizontalHeaderLabels(["Time", "User", "Action", "Details"])
        self.tbl_audit.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_audit.setFixedHeight(140)
        
        audit_lbl = QLabel("Corporate Security & Model Lock Audit Trail:")
        audit_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        audit_lbl.setStyleSheet("color: #64748b;")
        layout.addWidget(audit_lbl)
        layout.addWidget(self.tbl_audit)

    # ==========================================================================
    # TAB 3: Platform Super-Admin Dashboard
    # ==========================================================================
    def _setup_admin_tab(self, parent: QWidget) -> None:
        layout = QVBoxLayout(parent)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        # Metrics Row
        metrics_h = QHBoxLayout()
        metrics_h.setSpacing(12)

        self.card_users = self._create_metric_card("Total Users", "0", "#0284c7")
        self.card_orgs = self._create_metric_card("Organizations", "0", "#10b981")
        self.card_policy = self._create_metric_card("Policy Mode", "COMMUNITY_FREE", "#8b5cf6")
        self.card_db = self._create_metric_card("Database State", "Online (SQLite/MySQL)", "#f59e0b")

        metrics_h.addWidget(self.card_users)
        metrics_h.addWidget(self.card_orgs)
        metrics_h.addWidget(self.card_policy)
        metrics_h.addWidget(self.card_db)
        layout.addLayout(metrics_h)

        splitter = QSplitter(Qt.Horizontal)

        # Left: Cryptographic License Key Generator Tool
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)

        grp_keygen = QGroupBox("Cryptographic License Key Generator")
        f_keygen = QFormLayout(grp_keygen)
        f_keygen.setSpacing(8)

        self.txt_kg_target = QLineEdit()
        self.txt_kg_target.setPlaceholderText("engineer@company.com or Org Name")
        f_keygen.addRow("Target Email/Entity:", self.txt_kg_target)

        self.cmb_kg_tier = QComboBox()
        self.cmb_kg_tier.addItems([
            LicenseTier.PROFESSIONAL.value,
            LicenseTier.ENTERPRISE.value,
            LicenseTier.STUDENT.value,
            LicenseTier.COMMUNITY.value,
        ])
        f_keygen.addRow("Tier:", self.cmb_kg_tier)

        self.cmb_kg_duration = QComboBox()
        self.cmb_kg_duration.addItems(["365 Days (1 Year)", "90 Days (Quarterly)", "30 Days (Monthly)", "Lifetime (Perpetual)"])
        f_keygen.addRow("Duration:", self.cmb_kg_duration)

        self.txt_kg_hwid = QLineEdit()
        self.txt_kg_hwid.setPlaceholderText("Leave blank for any machine / float seat")
        f_keygen.addRow("HWID Lock:", self.txt_kg_hwid)

        from gui.ribbon_icons import RibbonIconPainter

        btn_generate_key = QPushButton("Generate Signed Product Key")
        btn_generate_key.setIcon(RibbonIconPainter.get_icon("run"))
        btn_generate_key.setIconSize(QSize(16, 16))
        btn_generate_key.setObjectName("primaryBtn")
        btn_generate_key.clicked.connect(self._generate_license_key_tool)
        f_keygen.addRow("", btn_generate_key)

        self.txt_kg_result = QLineEdit()
        self.txt_kg_result.setReadOnly(True)
        self.txt_kg_result.setFont(QFont("Consolas", 10))
        f_keygen.addRow("Generated Key:", self.txt_kg_result)

        left_layout.addWidget(grp_keygen)

        # Global Policy Switcher
        grp_policy = QGroupBox("Platform Enforcement Policy Switch")
        p_layout = QVBoxLayout(grp_policy)
        p_layout.setSpacing(8)

        self.cmb_global_policy = QComboBox()
        self.cmb_global_policy.addItems([
            LicensePolicyMode.COMMUNITY_FREE.value,
            LicensePolicyMode.TRIAL_GRACE.value,
            LicensePolicyMode.LICENSE_REQUIRED.value,
        ])
        p_layout.addWidget(self.cmb_global_policy)

        btn_apply_policy = QPushButton("Apply Platform Policy")
        btn_apply_policy.setIcon(RibbonIconPainter.get_icon("Properties"))
        btn_apply_policy.setIconSize(QSize(16, 16))
        btn_apply_policy.clicked.connect(self._apply_global_policy)
        p_layout.addWidget(btn_apply_policy)

        left_layout.addWidget(grp_policy)
        left_layout.addStretch()
        splitter.addWidget(left_widget)

        # Right: Platform Directory Table (All Organizations & Users)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)

        right_layout.addWidget(QLabel("Registered Corporate Organizations Registry:"))
        self.tbl_admin_orgs = QTableWidget(0, 5)
        self.tbl_admin_orgs.setHorizontalHeaderLabels(["ID", "Company Name", "Slug", "Seat Quota", "Plan"])
        self.tbl_admin_orgs.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        right_layout.addWidget(self.tbl_admin_orgs)

        right_layout.addWidget(QLabel("All Platform Registered User Accounts:"))
        self.tbl_admin_users = QTableWidget(0, 5)
        self.tbl_admin_users.setHorizontalHeaderLabels(["ID", "Username", "Email", "Platform Role", "Company"])
        self.tbl_admin_users.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        right_layout.addWidget(self.tbl_admin_users)

        splitter.addWidget(right_widget)
        splitter.setSizes([450, 550])
        layout.addWidget(splitter)

    def _create_metric_card(self, title: str, val: str, color: str) -> QWidget:
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: #ffffff;
                border: 1px solid #cbd5e1;
                border-left: 4px solid {color};
                border-radius: 6px;
                padding: 10px;
            }}
        """)
        v = QVBoxLayout(card)
        v.setContentsMargins(4, 4, 4, 4)
        v.setSpacing(2)

        lbl_t = QLabel(title)
        lbl_t.setStyleSheet("font-size: 11px; color: #64748b; font-weight: bold;")
        lbl_v = QLabel(val)
        lbl_v.setStyleSheet(f"font-size: 18px; color: {color}; font-weight: bold;")
        v.addWidget(lbl_t)
        v.addWidget(lbl_v)
        card.lbl_val = lbl_v
        return card

    # ==========================================================================
    # Data Refresh & Handlers
    # ==========================================================================
    def _refresh_all_data(self) -> None:
        self._refresh_user_tab()
        self._refresh_corporate_tab()
        self._refresh_admin_tab()

    def _refresh_user_tab(self) -> None:
        if self.session:
            self.lbl_avatar = CircularAvatar(self.session.username[0], self.session.avatar_color, 44)
            self.lbl_profile_name.setText(self.session.username)
            self.lbl_profile_role.setText(f"{self.session.role} -- {self.session.company}")
            self.txt_username.setText(self.session.username)
            self.txt_email.setText(self.session.email)
            self.txt_company.setText(self.session.company)

            # Workspace Selector
            self.cmb_workspaces.clear()
            self.cmb_workspaces.addItem("Personal Workspace (Default)", None)
            user_orgs = self.org_mgr.get_user_organizations(self.session.user_id)
            for org in user_orgs:
                self.cmb_workspaces.addItem(f"{org.name} ({org.plan_tier})", org.org_id)

            if self.session.active_org_id:
                idx = self.cmb_workspaces.findData(self.session.active_org_id)
                if idx >= 0:
                    self.cmb_workspaces.setCurrentIndex(idx)
                self.lbl_workspace_badge.setText(f"Workspace: [{self.session.active_org_name}]")
            else:
                self.lbl_workspace_badge.setText("Workspace: [Personal]")

            # License Tier
            tier = getattr(self.session, "license_tier", "COMMUNITY")
            self.lbl_lic_tier.setText(f"{tier.upper()} EDITION")
            if tier == "ENTERPRISE":
                self.lbl_lic_tier.setStyleSheet("color: #0284c7; font-weight: bold;")
            elif tier == "PROFESSIONAL":
                self.lbl_lic_tier.setStyleSheet("color: #10b981; font-weight: bold;")
            else:
                self.lbl_lic_tier.setStyleSheet("color: #64748b; font-weight: bold;")
        else:
            self.lbl_profile_name.setText("Guest Engineer")
            self.lbl_profile_role.setText("Not Signed In")
            self.txt_username.clear()
            self.txt_email.clear()
            self.txt_company.clear()
            self.cmb_workspaces.clear()
            self.cmb_workspaces.addItem("Personal Workspace", None)

    def _refresh_corporate_tab(self) -> None:
        active_org = None
        if self.session and self.session.active_org_id:
            active_org = self.org_mgr.get_organization(self.session.active_org_id)

        if not active_org and self.session:
            user_orgs = self.org_mgr.get_user_organizations(self.session.user_id)
            if user_orgs:
                active_org = user_orgs[0]

        if active_org:
            self.lbl_org_title.setText(f"{active_org.name}")
            util = self.org_mgr.get_seat_utilization(active_org.org_id)
            tot = util["total"]
            used = util["assigned"]
            pct = int((used / tot) * 100) if tot > 0 else 0
            self.lbl_seat_stats.setText(f"Seats: {used} / {tot} Assigned ({util['available']} Available)")
            self.seat_progress.setValue(min(pct, 100))

            # Populate Members Table
            members = self.org_mgr.get_organization_members(active_org.org_id)
            self.tbl_members.setRowCount(len(members))
            for row, m in enumerate(members):
                self.tbl_members.setItem(row, 0, QTableWidgetItem(str(m.user_id)))
                self.tbl_members.setItem(row, 1, QTableWidgetItem(m.username))
                self.tbl_members.setItem(row, 2, QTableWidgetItem(m.email))
                self.tbl_members.setItem(row, 3, QTableWidgetItem(m.role.value))
                
                seat_item = QTableWidgetItem("Assigned Seat" if m.seat_assigned else "No Seat")
                seat_item.setForeground(QColor("#10b981" if m.seat_assigned else "#94a3b8"))
                self.tbl_members.setItem(row, 4, seat_item)

                # Actions Widget
                act_widget = QWidget()
                act_layout = QHBoxLayout(act_widget)
                act_layout.setContentsMargins(2, 2, 2, 2)
                act_layout.setSpacing(4)

                btn_toggle_seat = QPushButton("Revoke" if m.seat_assigned else "Assign Seat")
                btn_toggle_seat.setFixedHeight(24)
                btn_toggle_seat.clicked.connect(lambda _, uid=m.user_id, cur=m.seat_assigned, oid=active_org.org_id: self._toggle_seat(oid, uid, not cur))
                act_layout.addWidget(btn_toggle_seat)

                if m.user_id != active_org.admin_user_id:
                    btn_rem = QPushButton("Remove")
                    btn_rem.setFixedHeight(24)
                    btn_rem.clicked.connect(lambda _, uid=m.user_id, oid=active_org.org_id: self._remove_member(oid, uid))
                    act_layout.addWidget(btn_rem)

                self.tbl_members.setCellWidget(row, 5, act_widget)

            # Audit Logs
            logs = self.org_mgr.get_audit_logs(active_org.org_id, limit=20)
            self.tbl_audit.setRowCount(len(logs))
            for r, log in enumerate(logs):
                t_str = time.strftime("%Y-%m-%d %H:%M", time.localtime(log["timestamp"]))
                self.tbl_audit.setItem(r, 0, QTableWidgetItem(t_str))
                self.tbl_audit.setItem(r, 1, QTableWidgetItem(log["username"]))
                self.tbl_audit.setItem(r, 2, QTableWidgetItem(log["action"]))
                self.tbl_audit.setItem(r, 3, QTableWidgetItem(log["details"]))
        else:
            self.lbl_org_title.setText("No Corporate Organization Found")
            self.lbl_seat_stats.setText("Seats: 0 / 0")
            self.seat_progress.setValue(0)
            self.tbl_members.setRowCount(0)
            self.tbl_audit.setRowCount(0)

    def _refresh_admin_tab(self) -> None:
        all_users = self.auth_mgr.get_all_users()
        all_orgs = self.org_mgr.get_all_organizations()

        self.card_users.lbl_val.setText(str(len(all_users)))
        self.card_orgs.lbl_val.setText(str(len(all_orgs)))
        self.card_policy.lbl_val.setText(self.license_mgr.get_current_policy().value)

        # Organization table
        self.tbl_admin_orgs.setRowCount(len(all_orgs))
        for r, o in enumerate(all_orgs):
            self.tbl_admin_orgs.setItem(r, 0, QTableWidgetItem(str(o.org_id)))
            self.tbl_admin_orgs.setItem(r, 1, QTableWidgetItem(o.name))
            self.tbl_admin_orgs.setItem(r, 2, QTableWidgetItem(o.slug))
            self.tbl_admin_orgs.setItem(r, 3, QTableWidgetItem(f"{o.seat_limit} Seats"))
            self.tbl_admin_orgs.setItem(r, 4, QTableWidgetItem(o.plan_tier))

        # Users table
        self.tbl_admin_users.setRowCount(len(all_users))
        for r, u in enumerate(all_users):
            self.tbl_admin_users.setItem(r, 0, QTableWidgetItem(str(u.user_id)))
            self.tbl_admin_users.setItem(r, 1, QTableWidgetItem(u.username))
            self.tbl_admin_users.setItem(r, 2, QTableWidgetItem(u.email))
            self.tbl_admin_users.setItem(r, 3, QTableWidgetItem(u.role))
            self.tbl_admin_users.setItem(r, 4, QTableWidgetItem(u.company))

        # Policy combo
        cur_pol = self.license_mgr.get_current_policy().value
        idx = self.cmb_global_policy.findText(cur_pol)
        if idx >= 0:
            self.cmb_global_policy.setCurrentIndex(idx)

    # ==========================================================================
    # Action Handlers
    # ==========================================================================
    def _save_profile(self) -> None:
        if not self.session:
            QMessageBox.warning(self, "Warning", "Please sign in to update profile settings.")
            return

        name = self.txt_username.text().strip()
        comp = self.txt_company.text().strip()
        col = self.cmb_color.currentText().split(" ")[0]
        pwd = self.txt_new_password.text().strip() or None

        ok, msg = self.auth_mgr.update_user_profile(
            user_id=self.session.user_id,
            username=name,
            company=comp,
            avatar_color=col,
            new_password=pwd,
        )
        if ok:
            QMessageBox.information(self, "Success", msg)
            self._refresh_user_tab()
            self.workspace_changed.emit(self.session)
        else:
            QMessageBox.critical(self, "Error", msg)

    def _switch_workspace(self) -> None:
        if not self.session:
            return
        org_id = self.cmb_workspaces.currentData()
        ok, new_session, msg = self.auth_mgr.switch_user_workspace(self.session.session_token, org_id)
        if ok and new_session:
            self.session = new_session
            QMessageBox.information(self, "Workspace Switched", msg)
            self._refresh_all_data()
            self.workspace_changed.emit(self.session)
        else:
            QMessageBox.warning(self, "Error", msg)

    def _activate_license_key(self) -> None:
        key = self.txt_license_key_input.text().strip()
        if not key:
            QMessageBox.warning(self, "Notice", "Please enter a product license key.")
            return

        email = self.session.email if self.session else "guest@local"
        hwid = get_hardware_id()
        valid, msg, lic_info = self.license_mgr.validate_license_key(key, email, hwid)
        if valid and lic_info:
            self.license_mgr.activate_license(lic_info)
            if self.session:
                self.auth_mgr.attach_license_to_user(self.session.email, key, lic_info.tier.value)
            QMessageBox.information(self, "Activation Successful", f"License activated successfully!\nTier: {lic_info.tier.value}")
            self._refresh_user_tab()
            self.license_changed.emit(lic_info)
        else:
            QMessageBox.critical(self, "Activation Failed", msg)

    def _toggle_seat(self, org_id: int, user_id: int, assign: bool) -> None:
        ok, msg = self.org_mgr.toggle_seat_allocation(org_id, user_id, assign)
        if ok:
            self._refresh_corporate_tab()
        else:
            QMessageBox.warning(self, "Seat Error", msg)

    def _remove_member(self, org_id: int, user_id: int) -> None:
        reply = QMessageBox.question(
            self,
            "Confirm Removal",
            "Are you sure you want to remove this member and revoke their company seat?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.org_mgr.remove_member(org_id, user_id)
            self._refresh_corporate_tab()

    def _open_invite_member_dialog(self) -> None:
        org_id = self.session.active_org_id if (self.session and self.session.active_org_id) else 1
        org = self.org_mgr.get_organization(org_id)
        if not org:
            QMessageBox.warning(self, "Notice", "Please select or create an organization first.")
            return

        dlg = QDialog(self)
        dlg.setWindowTitle("Enroll Corporate Team Member")
        dlg.resize(400, 240)
        f_lay = QFormLayout(dlg)
        f_lay.setSpacing(10)

        in_name = QLineEdit()
        in_email = QLineEdit()
        in_role = QComboBox()
        for r in OrgRole:
            in_role.addItem(r.value)

        f_lay.addRow("Member Name:", in_name)
        f_lay.addRow("Email Address:", in_email)
        f_lay.addRow("Company Role:", in_role)

        btn_invite = QPushButton("Add to Team")
        btn_invite.setObjectName("primaryBtn")
        f_lay.addRow("", btn_invite)

        def _do_invite():
            name = in_name.text().strip()
            email = in_email.text().strip().lower()
            role = OrgRole(in_role.currentText())
            if not name or not email:
                QMessageBox.warning(dlg, "Error", "Name and Email are required.")
                return

            # Find or generate user_id
            existing = self.auth_mgr.local_users.get(email)
            uid = existing.user_id if existing else int(time.time() % 10000)

            ok, msg = self.org_mgr.add_member(org_id, name, email, uid, role, assign_seat=True)
            if ok:
                QMessageBox.information(dlg, "Success", msg)
                dlg.accept()
                self._refresh_corporate_tab()
            else:
                QMessageBox.warning(dlg, "Notice", msg)

        btn_invite.clicked.connect(_do_invite)
        dlg.exec()

    def _open_create_org_dialog(self) -> None:
        if not self.session:
            QMessageBox.warning(self, "Notice", "Please sign in to register an organization.")
            return

        dlg = QDialog(self)
        dlg.setWindowTitle("Create New Corporate Organization")
        dlg.resize(420, 260)
        f_lay = QFormLayout(dlg)
        f_lay.setSpacing(10)

        in_org_name = QLineEdit()
        in_seats = QLineEdit("10")
        in_plan = QComboBox()
        in_plan.addItems(["ENTERPRISE", "PROFESSIONAL"])

        f_lay.addRow("Organization Name:", in_org_name)
        f_lay.addRow("Initial Seats:", in_seats)
        f_lay.addRow("Plan Tier:", in_plan)

        btn_create = QPushButton("Create Corporate Organization")
        btn_create.setObjectName("primaryBtn")
        f_lay.addRow("", btn_create)

        def _do_create():
            name = in_org_name.text().strip()
            try:
                seats = int(in_seats.text().strip())
            except ValueError:
                seats = 10

            if not name:
                QMessageBox.warning(dlg, "Error", "Organization name is required.")
                return

            org = self.org_mgr.create_organization(
                name=name,
                admin_user_id=self.session.user_id,
                seat_limit=seats,
                plan_tier=in_plan.currentText(),
            )
            QMessageBox.information(dlg, "Success", f"Organization '{org.name}' created with {org.seat_limit} seats!")
            dlg.accept()
            # Switch to this new org
            self.auth_mgr.switch_user_workspace(self.session.session_token, org.org_id)
            self._refresh_all_data()
            self.workspace_changed.emit(self.session)

        btn_create.clicked.connect(_do_create)
        dlg.exec()

    def _generate_license_key_tool(self) -> None:
        target = self.txt_kg_target.text().strip() or "client@corporate.local"
        tier_enum = LicenseTier(self.cmb_kg_tier.currentText())
        
        dur_text = self.cmb_kg_duration.currentText()
        if "Lifetime" in dur_text:
            days = 0
        elif "30 Days" in dur_text:
            days = 30
        elif "90 Days" in dur_text:
            days = 90
        else:
            days = 365

        hwid = self.txt_kg_hwid.text().strip() or None
        key = self.license_mgr.generate_license_key(target, tier=tier_enum, valid_days=days, bind_hwid=hwid)
        self.txt_kg_result.setText(key)
        QApplication.clipboard().setText(key)
        QMessageBox.information(self, "Key Generated", f"Signed license key copied to clipboard:\n\n{key}")

    def _apply_global_policy(self) -> None:
        pol_str = self.cmb_global_policy.currentText()
        pol_enum = LicensePolicyMode(pol_str)
        self.license_mgr.set_policy_mode(pol_enum)
        QMessageBox.information(self, "Policy Updated", f"Global licensing policy updated to: {pol_enum.value}")
        self._refresh_admin_tab()
