"""
license_dialog.py

Dynamic License Management, Commercial Pricing Quote Request & Product Activation Dialog
for NexTructures / OpenBIM.
Features:
- Tab 1: In-App Pricing & License Quote Contact Form (Instant pricing schedule delivered to user email + 30-day evaluation key)
- Tab 2: Product Key Activation, Machine HWID Node-Locking, and Live Server Policy Synchronization
"""

from __future__ import annotations
import time
from typing import Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QFrame, QGroupBox, QApplication,
    QTabWidget, QWidget, QComboBox, QTextEdit
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor

from core.licensing import (
    LicensePolicyManager, LicensePolicyMode, LicenseTier,
    LicenseInfo, get_hardware_id
)
from core.auth_security import UserSession


class LicenseManagerDialog(QDialog):
    """
    Dialog for viewing license status, requesting commercial pricing quotes via email,
    and activating cryptographic product keys.
    """
    license_updated = Signal(object)

    def __init__(
        self,
        license_mgr: LicensePolicyManager,
        session: Optional[UserSession] = None,
        parent: Optional[QDialog] = None
    ):
        super().__init__(parent)
        self.license_mgr = license_mgr
        self.session = session
        self.setWindowTitle("Nextructures 2026 -- Licensing & Commercial Subscriptions")
        self.setMinimumSize(580, 580)
        self._setup_ui()
        self._refresh_status()

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Inter', 'Segoe UI', sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                border-radius: 8px;
                background-color: #1e293b;
                padding: 12px;
            }
            QTabBar::tab {
                background: #0f172a;
                color: #94a3b8;
                padding: 9px 18px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 4px;
                font-weight: 600;
                font-size: 12px;
                border: 1px solid #334155;
                border-bottom: none;
            }
            QTabBar::tab:selected {
                background: #1e293b;
                color: #38bdf8;
                border-top: 2px solid #38bdf8;
            }
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                color: #f1f5f9;
                border: 1px solid #334155;
                border-radius: 8px;
                margin-top: 14px;
                padding-top: 14px;
                background-color: #0f172a;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
                color: #38bdf8;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QLineEdit, QComboBox {
                background-color: #020617;
                color: #f8fafc;
                border: 1px solid #334155;
                padding: 8px 12px;
                border-radius: 6px;
                font-size: 13px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #38bdf8;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #06b6d4);
                color: #ffffff;
                border: none;
                padding: 9px 18px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 12px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0369a1, stop:1 #0891b2);
            }
            QPushButton#btnSecondary {
                background: #334155;
                color: #e2e8f0;
                border: 1px solid #475569;
            }
            QPushButton#btnSecondary:hover {
                background: #475569;
                color: #ffffff;
            }
            QPushButton#btnSuccess {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #16a34a, stop:1 #22c55e);
                color: #ffffff;
            }
            QPushButton#btnSuccess:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #15803d, stop:1 #16a34a);
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # Header Title
        top_row = QHBoxLayout()
        header_vbox = QVBoxLayout()
        title_lbl = QLabel("Nextructures 2026 Licensing Center")
        title_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #38bdf8;")
        sub_lbl = QLabel("Commercial Licensing, Pricing Schedule Dispatch & Hardware Node-Locking")
        sub_lbl.setStyleSheet("color: #94a3b8; font-size: 12px;")
        header_vbox.addWidget(title_lbl)
        header_vbox.addWidget(sub_lbl)
        top_row.addLayout(header_vbox)
        top_row.addStretch()

        self.btn_sync_policy = QPushButton("[REFRESH] Sync Policy")
        self.btn_sync_policy.setObjectName("btnSecondary")
        self.btn_sync_policy.setToolTip("Check optional custom policy URL (NEXTRUCTURES_REMOTE_POLICY_URL)")
        self.btn_sync_policy.clicked.connect(self._do_sync_policy)
        top_row.addWidget(self.btn_sync_policy)
        layout.addLayout(top_row)

        # Tabs container
        self.tabs = QTabWidget()

        # =====================================================================
        # TAB 1: Request Pricing & License Quote Form
        # =====================================================================
        tab_quote = QWidget()
        q_layout = QVBoxLayout(tab_quote)
        q_layout.setSpacing(10)
        q_layout.setContentsMargins(12, 12, 12, 12)

        # Informational Banner
        banner_frame = QFrame()
        banner_frame.setStyleSheet("background-color: #020617; border: 1px solid #1e293b; border-radius: 6px; padding: 8px;")
        bf_layout = QVBoxLayout(banner_frame)
        bf_layout.setSpacing(4)
        b_title = QLabel("[MAIL] Request Pricing Schedule & Evaluation Key")
        b_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        b_desc = QLabel("Enter your contact details below to instantly receive the Nextructures 2026 Commercial Pricing Schedule, corporate seat volume tiers, and a complimentary 30-day evaluation key directly to your email.")
        b_desc.setWordWrap(True)
        b_desc.setStyleSheet("color: #94a3b8; font-size: 11px;")
        bf_layout.addWidget(b_title)
        bf_layout.addWidget(b_desc)
        q_layout.addWidget(banner_frame)

        # Form Fields
        form_box = QGroupBox("Contact & Deployment Requirements")
        fb_layout = QVBoxLayout(form_box)
        fb_layout.setSpacing(8)
        fb_layout.setContentsMargins(14, 14, 14, 14)

        row1 = QHBoxLayout()
        v1 = QVBoxLayout()
        v1.addWidget(QLabel("Full Name *"))
        self.quote_name = QLineEdit()
        self.quote_name.setPlaceholderText("Eng. Alex Mercer")
        if self.session and self.session.display_name:
            self.quote_name.setText(self.session.display_name)
        v1.addWidget(self.quote_name)

        v2 = QVBoxLayout()
        v2.addWidget(QLabel("Company / Organization *"))
        self.quote_org = QLineEdit()
        self.quote_org.setPlaceholderText("Nile Engineering Consultants")
        v2.addWidget(self.quote_org)
        row1.addLayout(v1)
        row1.addLayout(v2)
        fb_layout.addLayout(row1)

        row2 = QHBoxLayout()
        v3 = QVBoxLayout()
        v3.addWidget(QLabel("Business Work Email * (Pricing will be sent here)"))
        self.quote_email = QLineEdit()
        self.quote_email.setPlaceholderText("engineer@nile.email")
        if self.session and self.session.email:
            self.quote_email.setText(self.session.email)
        v3.addWidget(self.quote_email)

        v4 = QVBoxLayout()
        v4.addWidget(QLabel("Seat Quantity / Team Size"))
        self.quote_seats = QComboBox()
        self.quote_seats.addItems([
            "1 Seat (Individual Professional)",
            "2 - 5 Seats (Engineering Practice)",
            "6 - 15 Seats (Consulting Bureau)",
            "16 - 50 Seats (Corporate Detailing Division)",
            "50+ Seats (Enterprise Unlimited)"
        ])
        v4.addWidget(self.quote_seats)
        row2.addLayout(v3)
        row2.addLayout(v4)
        fb_layout.addLayout(row2)

        row3 = QHBoxLayout()
        v5 = QVBoxLayout()
        v5.addWidget(QLabel("Primary Engineering Discipline"))
        self.quote_disc = QComboBox()
        self.quote_disc.addItems([
            "Structural Steel Detailing & Fabrication",
            "Reinforced Concrete & Rebar Scheduling",
            "Precast Concrete & Modular Systems",
            "Industrial Plants & Multi-Disciplinary BIM",
            "Facade & Architectural Metalwork"
        ])
        v5.addWidget(self.quote_disc)

        v6 = QVBoxLayout()
        v6.addWidget(QLabel("Additional Notes / Project Requirements (Optional)"))
        self.quote_notes = QLineEdit()
        self.quote_notes.setPlaceholderText("e.g. DSTV NC1 integration, custom C# plugins...")
        v6.addWidget(self.quote_notes)
        row3.addLayout(v5)
        row3.addLayout(v6)
        fb_layout.addLayout(row3)

        q_layout.addWidget(form_box)

        # Submit Quote Button
        self.btn_send_quote = QPushButton("[MAIL] Send Me Pricing Schedule & Evaluation Key")
        self.btn_send_quote.setFixedHeight(38)
        self.btn_send_quote.clicked.connect(self._do_submit_quote)
        q_layout.addWidget(self.btn_send_quote)

        # Result card (Hidden initially)
        self.quote_result_card = QFrame()
        self.quote_result_card.setStyleSheet("background-color: #064e3b; border: 1px solid #059669; border-radius: 6px; padding: 10px;")
        qrc_layout = QVBoxLayout(self.quote_result_card)
        qrc_layout.setSpacing(6)

        self.quote_result_msg = QLabel("[OK] Request Sent! Check your email inbox for the full pricing schedule.")
        self.quote_result_msg.setStyleSheet("color: #a7f3d0; font-size: 12px; font-weight: bold;")
        self.quote_result_key_lbl = QLabel("")
        self.quote_result_key_lbl.setStyleSheet("color: #f8fafc; font-family: 'Consolas', monospace; font-size: 12px;")

        qrc_btn_row = QHBoxLayout()
        self.btn_auto_activate = QPushButton("[ACCEL] Auto-Activate Evaluation Key on This Workstation")
        self.btn_auto_activate.setObjectName("btnSuccess")
        self.btn_auto_activate.clicked.connect(self._do_auto_activate)
        qrc_btn_row.addWidget(self.btn_auto_activate)
        qrc_btn_row.addStretch()

        qrc_layout.addWidget(self.quote_result_msg)
        qrc_layout.addWidget(self.quote_result_key_lbl)
        qrc_layout.addLayout(qrc_btn_row)

        self.quote_result_card.setVisible(False)
        q_layout.addWidget(self.quote_result_card)
        q_layout.addStretch()

        self.tabs.addTab(tab_quote, "[LIST] Request Pricing & Quote")

        # =====================================================================
        # TAB 2: Product Key & Machine Activation
        # =====================================================================
        tab_key = QWidget()
        k_layout = QVBoxLayout(tab_key)
        k_layout.setSpacing(10)
        k_layout.setContentsMargins(12, 12, 12, 12)

        # Entitlement Status
        status_box = QGroupBox("Active Software Entitlement")
        sb_layout = QVBoxLayout(status_box)
        sb_layout.setSpacing(6)
        sb_layout.setContentsMargins(14, 14, 14, 14)

        self.lbl_policy_mode = QLabel()
        self.lbl_policy_mode.setStyleSheet("font-size: 13px; font-weight: bold;")
        sb_layout.addWidget(self.lbl_policy_mode)

        self.lbl_tier_details = QLabel()
        self.lbl_tier_details.setStyleSheet("color: #94a3b8; font-size: 12px;")
        sb_layout.addWidget(self.lbl_tier_details)
        k_layout.addWidget(status_box)

        # Machine Hardware Fingerprint (HWID)
        hwid_box = QGroupBox("Workstation Hardware Identifier (HWID)")
        hw_layout = QVBoxLayout(hwid_box)
        hw_layout.setSpacing(6)
        hw_layout.setContentsMargins(14, 14, 14, 14)

        hw_desc = QLabel("Your workstation's unique hardware fingerprint for node-locked enterprise seats:")
        hw_desc.setStyleSheet("color: #94a3b8; font-size: 11px;")
        hw_layout.addWidget(hw_desc)

        hw_row = QHBoxLayout()
        self.hwid_val = get_hardware_id()
        self.hwid_edit = QLineEdit(self.hwid_val)
        self.hwid_edit.setReadOnly(True)
        self.hwid_edit.setStyleSheet("font-family: 'Consolas', monospace; font-size: 12px;")
        btn_copy_hwid = QPushButton("[LIST] Copy HWID")
        btn_copy_hwid.setObjectName("btnSecondary")
        btn_copy_hwid.clicked.connect(self._copy_hwid)
        hw_row.addWidget(self.hwid_edit)
        hw_row.addWidget(btn_copy_hwid)
        hw_layout.addLayout(hw_row)
        k_layout.addWidget(hwid_box)

        # Activate License Key
        act_box = QGroupBox("Product Activation Key")
        act_layout = QVBoxLayout(act_box)
        act_layout.setSpacing(8)
        act_layout.setContentsMargins(14, 14, 14, 14)

        act_layout.addWidget(QLabel("Registered License Email:"))
        self.key_email_edit = QLineEdit()
        self.key_email_edit.setPlaceholderText("engineer@company.com")
        if self.session and self.session.email:
            self.key_email_edit.setText(self.session.email)
        act_layout.addWidget(self.key_email_edit)

        act_layout.addWidget(QLabel("License Key (Format: NEXT-XXXX-XXXX-XXXX-XXXX):"))
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("NEXT-PRO-...")
        self.key_input.setStyleSheet("font-family: 'Consolas', monospace; font-size: 12px;")
        act_layout.addWidget(self.key_input)

        btn_row = QHBoxLayout()
        self.btn_activate = QPushButton("[ACCEL] Activate License")
        self.btn_activate.clicked.connect(self._do_activate)

        self.btn_deactivate = QPushButton("Remove / Deactivate")
        self.btn_deactivate.setObjectName("btnSecondary")
        self.btn_deactivate.clicked.connect(self._do_deactivate)

        btn_row.addWidget(self.btn_activate)
        btn_row.addWidget(self.btn_deactivate)
        act_layout.addLayout(btn_row)
        k_layout.addWidget(act_box)
        k_layout.addStretch()

        self.tabs.addTab(tab_key, "\U0001f511 Product Key Activation")
        layout.addWidget(self.tabs)

        # Bottom actions
        bot_row = QHBoxLayout()
        self.lbl_footer_status = QLabel("Nextructures 2026 Core Licensing Engine")
        self.lbl_footer_status.setStyleSheet("color: #64748b; font-size: 11px;")
        bot_row.addWidget(self.lbl_footer_status)
        bot_row.addStretch()
        btn_close = QPushButton("Close")
        btn_close.setObjectName("btnSecondary")
        btn_close.clicked.connect(self.accept)
        bot_row.addWidget(btn_close)
        layout.addLayout(bot_row)

        self._current_eval_key: Optional[str] = None

    def _refresh_status(self) -> None:
        """Updates the dialog widgets to reflect live licensing status."""
        policy = self.license_mgr.get_current_policy()
        lic = self.license_mgr.active_license

        if policy == LicensePolicyMode.COMMUNITY_FREE:
            self.lbl_policy_mode.setText("[OK] Policy: Community Edition (100% Free Unrestricted Access)")
            self.lbl_policy_mode.setStyleSheet("font-size: 13px; font-weight: bold; color: #22c55e;")
            if lic:
                self.lbl_tier_details.setText(f"Active Key: {lic.key}\nTier: {lic.tier.value} | Expires in: {lic.days_remaining()} days")
            else:
                self.lbl_tier_details.setText("No license key required. All 3D modeling, drawing, and CNC fabrication features are fully unlocked.")
        elif policy == LicensePolicyMode.TRIAL_GRACE:
            self.lbl_policy_mode.setText("[WARN] Policy: Evaluation & Trial Grace Period")
            self.lbl_policy_mode.setStyleSheet("font-size: 13px; font-weight: bold; color: #f59e0b;")
            self.lbl_tier_details.setText("14-Day Free Evaluation active. Please request or enter a commercial key for perpetual use.")
        else: # LICENSE_REQUIRED
            if lic and not lic.is_expired():
                self.lbl_policy_mode.setText(f"[OK] Active License: {lic.tier.value}")
                self.lbl_policy_mode.setStyleSheet("font-size: 13px; font-weight: bold; color: #22c55e;")
                self.lbl_tier_details.setText(f"Key: {lic.key}\nRegistered To: {lic.email}\nDays Remaining: {lic.days_remaining()}")
            else:
                self.lbl_policy_mode.setText("[ERROR] Commercial License Required (Enforced)")
                self.lbl_policy_mode.setStyleSheet("font-size: 13px; font-weight: bold; color: #ef4444;")
                self.lbl_tier_details.setText("A valid, active product license is required to launch the 3D workspace and export engineering models.")

    def _copy_hwid(self) -> None:
        clipboard = QApplication.clipboard()
        clipboard.setText(self.hwid_val)
        QMessageBox.information(self, "HWID Copied", f"Workstation HWID [{self.hwid_val}] copied to clipboard.")

    def _do_sync_policy(self) -> None:
        self.btn_sync_policy.setEnabled(False)
        self.btn_sync_policy.setText("Checking...")
        QApplication.processEvents()

        updated = self.license_mgr.sync_remote_policy(timeout=2.5)
        self._refresh_status()
        self.btn_sync_policy.setEnabled(True)
        self.btn_sync_policy.setText("[REFRESH] Sync Policy")

        policy = self.license_mgr.get_current_policy()
        if updated:
            QMessageBox.information(self, "Policy Synchronized", f"Updated policy from server: {policy.value}")
        else:
            QMessageBox.information(self, "Policy Status", f"Current active policy mode: {policy.value} (Local cache maintained)")

    def _do_submit_quote(self) -> None:
        name = self.quote_name.text().strip()
        email = self.quote_email.text().strip()
        company = self.quote_org.text().strip()
        seats = self.quote_seats.currentText()
        discipline = self.quote_disc.currentText()
        notes = self.quote_notes.text().strip()

        if not name:
            QMessageBox.warning(self, "Validation Error", "Please enter your Full Name.")
            return

        if not email or "@" not in email:
            QMessageBox.warning(self, "Validation Error", "Please enter a valid work email address.")
            return

        if not company:
            QMessageBox.warning(self, "Validation Error", "Please enter your Company / Organization name.")
            return

        self.btn_send_quote.setEnabled(False)
        self.btn_send_quote.setText("\u23f3 Submitting Quote Request & Generating Key...")
        QApplication.processEvents()

        ok, msg, eval_key = self.license_mgr.request_pricing_quote(
            name=name,
            email=email,
            company=company,
            seats=seats,
            discipline=discipline,
            notes=notes
        )

        self.btn_send_quote.setEnabled(True)
        self.btn_send_quote.setText("[MAIL] Send Me Pricing Schedule & Evaluation Key")

        if ok and eval_key:
            self._current_eval_key = eval_key
            self.quote_result_msg.setText(f"[OK] Quote Request Received! Pricing details have been sent to {email}.")
            self.quote_result_key_lbl.setText(f"Your 30-Day Evaluation Key: {eval_key}")
            self.quote_result_card.setVisible(True)

            # Auto-populate the activation tab fields for convenience
            self.key_email_edit.setText(email)
            self.key_input.setText(eval_key)

            QMessageBox.information(
                self,
                "Pricing Quote Requested",
                f"Thank you, {name}!\n\n"
                f"We have registered your quote request for {company}.\n"
                f"Full commercial pricing and enterprise volume tiers have been dispatched to: {email}\n\n"
                f"Your 30-Day Professional Evaluation Key has been generated:\n{eval_key}\n\n"
                f"Click 'Auto-Activate' to activate this key on your workstation immediately."
            )
        else:
            QMessageBox.warning(self, "Notice", msg)

    def _do_auto_activate(self) -> None:
        if not self._current_eval_key:
            return
        email = self.quote_email.text().strip()
        ok, msg = self.license_mgr.activate_license_key(self._current_eval_key, email)
        if ok:
            self._refresh_status()
            self.license_updated.emit(self.license_mgr.active_license)
            self.tabs.setCurrentIndex(1) # Switch to activation tab
            QMessageBox.information(self, "Evaluation Activated", f"Your 30-day Professional evaluation key has been activated successfully!\n\n{msg}")
        else:
            QMessageBox.critical(self, "Activation Error", msg)

    def _do_activate(self) -> None:
        key = self.key_input.text().strip()
        email = self.key_email_edit.text().strip()

        if not email:
            QMessageBox.warning(self, "Validation Error", "Please enter the registered license email.")
            return

        if not key:
            QMessageBox.warning(self, "Validation Error", "Please enter a product license key.")
            return

        ok, msg = self.license_mgr.activate_license_key(key, email)
        if ok:
            QMessageBox.information(self, "License Activated", msg)
            self.key_input.clear()
            self._refresh_status()
            self.license_updated.emit(self.license_mgr.active_license)
        else:
            QMessageBox.critical(self, "Activation Failed", msg)

    def _do_deactivate(self) -> None:
        confirm = QMessageBox.question(
            self, "Confirm Deactivation",
            "Are you sure you want to deactivate and remove the active license key from this machine?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if confirm == QMessageBox.StandardButton.Yes:
            self.license_mgr.deactivate_license()
            self._refresh_status()
            self.license_updated.emit(None)
            QMessageBox.information(self, "License Removed", "Active license key removed successfully.")
