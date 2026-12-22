"""
test_licensing_and_dynamic_auth.py

Comprehensive Unit & Integration Test Suite for:
1. Dynamic User Registration, Login & Hybrid Persistence
2. "Remember Me" Session Recovery
3. Cryptographic License Key Generation & Verification
4. Remote / Background Policy Switching (COMMUNITY_FREE vs LICENSE_REQUIRED)
5. Feature Access Gatekeeping
"""

import time
import pytest
from core.auth_security import AuthManager, UserSession
from core.licensing import (
    LicensePolicyManager,
    LicensePolicyMode,
    LicenseTier,
    get_hardware_id
)

def test_dynamic_registration_and_validation():
    auth = AuthManager(sqlite_path=":memory:")

    # 1. Successful dynamic registration with role and company
    ok, msg = auth.register_user(
        username="sarah_connor",
        email="sarah@cyberdyne.com",
        password="SecurePass2026!",
        role="BIM Coordinator",
        company="Cyberdyne Engineering",
        avatar_color="#8b5cf6"
    )
    assert ok is True
    assert "successfully" in msg.lower()

    # 2. Duplicate email rejection
    ok_dup, msg_dup = auth.register_user(
        username="sarah2",
        email="sarah@cyberdyne.com",
        password="AnotherPassword123!"
    )
    assert ok_dup is False
    assert "already registered" in msg_dup.lower()

    # 3. Weak password rejection (< 6 chars)
    ok_weak, msg_weak = auth.register_user(
        username="weak_user",
        email="weak@test.com",
        password="123"
    )
    assert ok_weak is False
    assert "at least 6 characters" in msg_weak

    # 4. Invalid email format rejection
    ok_bad_email, msg_bad_email = auth.register_user(
        username="bad_email_user",
        email="notanemail",
        password="ValidPassword123!"
    )
    assert ok_bad_email is False


def test_dynamic_login_and_session():
    auth = AuthManager(sqlite_path=":memory:")
    auth.register_user(
        username="john_doe",
        email="john@doe.com",
        password="MySecretPassword123!",
        role="Lead Structural Engineer",
        company="Doe Structural Group"
    )

    # Correct login
    session, msg = auth.login("john@doe.com", "MySecretPassword123!", remember_me=True)
    assert session is not None
    assert session.username == "john_doe"
    assert session.email == "john@doe.com"
    assert session.role == "Lead Structural Engineer"
    assert session.company == "Doe Structural Group"

    # Token validation
    validated = auth.validate_session(session.session_token)
    assert validated is not None
    assert validated.user_id == session.user_id

    # Wrong password rejection
    bad_sess, bad_msg = auth.login("john@doe.com", "WrongPassword!")
    assert bad_sess is None
    assert "Invalid password" in bad_msg


def test_license_key_cryptography():
    email = "engineer@firm.com"
    hwid = get_hardware_id()

    # 1. Generate valid Professional key
    key_pro = LicensePolicyManager.generate_license_key(
        email=email,
        tier=LicenseTier.PROFESSIONAL,
        valid_days=365,
        bind_hwid=hwid
    )
    assert key_pro.startswith("NEXT-PRO-")

    mgr = LicensePolicyManager()
    ok, msg, info = mgr.validate_license_key(key_pro, email, current_hwid=hwid)
    assert ok is True
    assert info is not None
    assert info.tier == LicenseTier.PROFESSIONAL
    assert info.is_expired() is False

    # 2. Tampered key detection (wrong signature)
    tampered_key = key_pro[:-4] + "AAAA"
    ok_tamp, msg_tamp, _ = mgr.validate_license_key(tampered_key, email)
    assert ok_tamp is False
    assert "signature" in msg_tamp.lower()

    # 3. Wrong email mismatch
    ok_wrong_email, _, _ = mgr.validate_license_key(key_pro, "other@firm.com")
    assert ok_wrong_email is False

    # 4. Expired license key validation
    expired_key = LicensePolicyManager.generate_license_key(
        email=email,
        tier=LicenseTier.ENTERPRISE,
        valid_days=-1  # Expired yesterday
    )
    ok_exp, msg_exp, _ = mgr.validate_license_key(expired_key, email)
    assert ok_exp is False
    assert "expired" in msg_exp.lower()


def test_background_license_switch_policy():
    mgr = LicensePolicyManager()
    email = "david@openbim.com"

    # 1. CURRENT DEFAULT MODE: COMMUNITY_FREE
    mgr.set_policy_mode(LicensePolicyMode.COMMUNITY_FREE)
    assert mgr.is_license_required() is False

    # Under COMMUNITY_FREE, access is ALWAYS granted without any license!
    allowed_free, msg_free = mgr.check_feature_access("3D_WORKSPACE", user_session=None)
    assert allowed_free is True
    assert "Community Free Mode" in msg_free

    # 2. THE BACKGROUND SWITCH: Activate LICENSE_REQUIRED
    mgr.set_policy_mode(LicensePolicyMode.LICENSE_REQUIRED)
    assert mgr.is_license_required() is True

    # Without active license or session key, access is gated/blocked!
    mgr.deactivate_license()
    allowed_blocked, msg_blocked = mgr.check_feature_access("3D_WORKSPACE", user_session=None)
    assert allowed_blocked is False
    assert "License Required" in msg_blocked

    # 3. User activates valid license -> access granted!
    valid_key = LicensePolicyManager.generate_license_key(email=email, tier=LicenseTier.ENTERPRISE, valid_days=30)
    act_ok, act_msg = mgr.activate_license_key(valid_key, email)
    assert act_ok is True

    allowed_now, msg_now = mgr.check_feature_access("3D_WORKSPACE")
    assert allowed_now is True
    assert "ENTERPRISE" in msg_now

    # 4. Switch back to COMMUNITY_FREE (Restores free mode)
    mgr.set_policy_mode(LicensePolicyMode.COMMUNITY_FREE)
    assert mgr.is_license_required() is False
    allowed_restored, _ = mgr.check_feature_access("3D_WORKSPACE")
    assert allowed_restored is True
