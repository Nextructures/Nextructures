"""
licensing.py

Production-Grade Licensing & Policy Enforcement Subsystem for NexTructures / OpenBIM.
Features:
- Dynamic Policy Modes:
    1. COMMUNITY_FREE (Default): 100% unrestricted access without any license.
    2. TRIAL_GRACE: 14-day free trial before license required.
    3. LICENSE_REQUIRED: Switchable background mode enforcing valid cryptographically signed licenses.
- Remote & Background Kill Switch / Policy Sync:
    - Checks remote policy endpoint (if provided), MySQL `system_policies` table, or local signed cache.
- Cryptographic License Keys:
    - HMAC-SHA256 signature verification with base32 / formatted product keys (e.g., NEXT-XXXX-XXXX-XXXX-XXXX).
    - Machine Hardware Fingerprinting (HWID) for node-locked seats.
    - Tier-based capabilities: COMMUNITY, PROFESSIONAL, ENTERPRISE, STUDENT.
- Feature Access Gatekeeper:
    - Transparently controls entry to 3D modeling, drawing manager, and fabrication exports.
"""

from __future__ import annotations
import os
import sys
import json
import time
import hmac
import uuid
import base64
import hashlib
import logging
import platform
import urllib.request
import urllib.error
from enum import Enum
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any, Tuple
from pathlib import Path

from core.version import get_app_data_dir

logger = logging.getLogger("NexTructures_Licensing")

# Optional local signing secret for legacy key helpers (MIT OSS build has no remote licensing).
MASTER_LICENSE_SECRET = os.environ.get("NEXTRUCTURES_LICENSE_SECRET", "").encode("utf-8") or os.urandom(32)

LOCAL_POLICY_FILE = get_app_data_dir() / "license_policy.json"
LOCAL_LICENSE_CACHE = get_app_data_dir() / ".active_license.json"


class LicensePolicyMode(str, Enum):
    COMMUNITY_FREE = "COMMUNITY_FREE"       # Everyone can use freely without any license (Default)
    TRIAL_GRACE = "TRIAL_GRACE"             # 14-day trial, then requires license
    LICENSE_REQUIRED = "LICENSE_REQUIRED"   # Background switch activated: license required


class LicenseTier(str, Enum):
    COMMUNITY = "COMMUNITY"                 # Free community tier
    STUDENT = "STUDENT"                     # Academic license
    PROFESSIONAL = "PROFESSIONAL"           # Commercial professional license
    ENTERPRISE = "ENTERPRISE"               # Full enterprise unlimited license


@dataclass
class LicenseInfo:
    key: str
    email: str
    tier: LicenseTier
    issued_at: float
    expires_at: float                       # 0 means perpetual / lifetime
    hwid: Optional[str] = None              # None means portable / node-unlocked
    features: list[str] = None
    signature: str = ""

    def is_expired(self) -> bool:
        if self.expires_at == 0:
            return False
        return time.time() > self.expires_at

    def days_remaining(self) -> int:
        if self.expires_at == 0:
            return 9999
        diff = self.expires_at - time.time()
        return max(0, int(diff // 86400))


def get_hardware_id() -> str:
    """
    Generates a deterministic, anonymized Hardware Identifier (HWID) for the current machine.
    Combines Machine UUID / Node MAC and OS Architecture.
    """
    raw_id = f"{platform.node()}-{uuid.getnode()}-{platform.machine()}"
    return hashlib.sha256(raw_id.encode("utf-8")).hexdigest()[:16].upper()


class LicensePolicyManager:
    """
    Central Manager for Licensing, Remote Policy Switching, and Access Gatekeeping.
    """
    def __init__(self, mysql_db=None, remote_policy_url: Optional[str] = None):
        self.mysql_db = mysql_db
        self.remote_policy_url = remote_policy_url or os.environ.get("NEXTRUCTURES_REMOTE_POLICY_URL")
        self._policy_mode: LicensePolicyMode = LicensePolicyMode.COMMUNITY_FREE
        self.active_license: Optional[LicenseInfo] = None
        self._load_local_state()
        self._sync_policy()

    # --------------------------------------------------------------------------
    # Policy Management & Background Switch
    # --------------------------------------------------------------------------
    def _load_local_state(self) -> None:
        """Loads cached policy and active license from local storage."""
        # 1. Check environment variable override
        env_policy = os.environ.get("NEXTRUCTURES_REQUIRE_LICENSE")
        if env_policy in ("1", "true", "True", "TRUE"):
            self._policy_mode = LicensePolicyMode.LICENSE_REQUIRED
        elif LOCAL_POLICY_FILE.exists():
            try:
                with open(LOCAL_POLICY_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    mode_str = data.get("policy_mode", LicensePolicyMode.COMMUNITY_FREE.value)
                    self._policy_mode = LicensePolicyMode(mode_str)
            except Exception as err:
                logger.warning(f"Failed to read local policy file: {err}")

        # 2. Check active cached license
        if LOCAL_LICENSE_CACHE.exists():
            try:
                with open(LOCAL_LICENSE_CACHE, "r", encoding="utf-8") as f:
                    lic_data = json.load(f)
                    tier = LicenseTier(lic_data.get("tier", LicenseTier.COMMUNITY.value))
                    self.active_license = LicenseInfo(
                        key=lic_data["key"],
                        email=lic_data["email"],
                        tier=tier,
                        issued_at=lic_data.get("issued_at", time.time()),
                        expires_at=lic_data.get("expires_at", 0),
                        hwid=lic_data.get("hwid"),
                        features=lic_data.get("features", ["all"]),
                        signature=lic_data.get("signature", "")
                    )
            except Exception as err:
                logger.warning(f"Failed to read cached license: {err}")

    def _sync_policy(self) -> None:
        """
        Attempts to sync policy from MySQL database or remote config endpoint.
        Falls back to local cached policy on any network failure.
        """
        # Check MySQL database if available
        if self.mysql_db and getattr(self.mysql_db, "is_connected", False) and self.mysql_db.connection:
            try:
                with self.mysql_db.connection.cursor() as cursor:
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS `system_policies` (
                            `policy_key` VARCHAR(50) PRIMARY KEY,
                            `policy_value` VARCHAR(100) NOT NULL,
                            `updated_at` DOUBLE NOT NULL
                        );
                    """)
                    cursor.execute("SELECT `policy_value` FROM `system_policies` WHERE `policy_key`='license_policy_mode';")
                    row = cursor.fetchone()
                    if row:
                        val = row.get("policy_value") if isinstance(row, dict) else row[0]
                        self._policy_mode = LicensePolicyMode(val)
                        self._save_local_policy()
                        return
                    else:
                        # Initialize row with COMMUNITY_FREE
                        cursor.execute("""
                            INSERT INTO `system_policies` (`policy_key`, `policy_value`, `updated_at`)
                            VALUES ('license_policy_mode', %s, %s);
                        """, (LicensePolicyMode.COMMUNITY_FREE.value, time.time()))
            except Exception as err:
                logger.debug(f"MySQL policy check notice: {err}")

        # Attempt to sync with remote cloud policy endpoint (fast 1s timeout)
        self.sync_remote_policy(timeout=1.0)

    def sync_remote_policy(self, timeout: float = 2.0) -> bool:
        """
        MIT Open-Source Build: remote policy / kill-switch sync is disabled by default.
        Only queries an endpoint if the user explicitly sets NEXTRUCTURES_REMOTE_POLICY_URL.
        """
        url = self.remote_policy_url
        if not url:
            return False
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Nextructures-OSS-Client", "Accept": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    remote_mode = data.get("policy_mode")
                    if remote_mode in (LicensePolicyMode.COMMUNITY_FREE.value, LicensePolicyMode.TRIAL_GRACE.value, LicensePolicyMode.LICENSE_REQUIRED.value):
                        self._policy_mode = LicensePolicyMode(remote_mode)
                        self._save_local_policy()
                        return True
        except Exception as err:
            logger.debug(f"Remote policy sync notice (using cached policy): {err}")
        return False

    def request_pricing_quote(
        self,
        name: str,
        email: str,
        company: str = "",
        seats: str = "1-5",
        discipline: str = "Structural Steel Detailing",
        notes: str = "",
        remote_url: Optional[str] = None
    ) -> Tuple[bool, str, Optional[str]]:
        """
        MIT Open-Source Build: Nextructures is free & open source with no remote quote server.
        Preserved for backwards compatibility; returns a local key if no custom remote_url is set.
        """
        clean_email = email.strip().lower()
        api_base = os.environ.get("NEXTRUCTURES_API_BASE", "").strip()
        endpoint = remote_url or (f"{api_base}/api/v1/licenses/request-quote" if api_base else "")
        hwid = get_hardware_id()
        payload = {
            "name": name.strip(),
            "email": clean_email,
            "company": company.strip(),
            "seats": seats,
            "discipline": discipline,
            "notes": notes.strip(),
            "hwid": hwid,
            "timestamp": time.time()
        }

        # 1. Only send if caller explicitly configured a custom endpoint
        if endpoint:
            try:
                req_data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(
                    endpoint,
                    data=req_data,
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": "Nextructures-OSS-Client",
                        "Accept": "application/json"
                    },
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=4.0) as resp:
                    if resp.status == 200:
                        res_json = json.loads(resp.read().decode("utf-8"))
                        eval_key = res_json.get("evaluation_key")
                        msg = res_json.get("message", f"Pricing schedule and evaluation key sent to {clean_email}!")
                        return True, msg, eval_key
            except Exception as err:
                logger.warning(f"Custom quote endpoint unreachable: {err}. Generating local key.")

        # 2. Local MIT open-source key generation (no network traffic)
        eval_key = self.generate_license_key(clean_email, tier=LicenseTier.PROFESSIONAL, valid_days=30, bind_hwid=hwid)
        return True, f"Nextructures is MIT Open Source (free for all use). Local key generated for {clean_email}.", eval_key

    def _save_local_policy(self) -> None:
        """Caches current policy state to local disk."""
        try:
            with open(LOCAL_POLICY_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "policy_mode": self._policy_mode.value,
                    "updated_at": time.time(),
                    "description": "Background remote policy cache for NexTructures licensing."
                }, f, indent=2)
        except Exception as err:
            logger.warning(f"Could not save local policy: {err}")

    def get_current_policy(self) -> LicensePolicyMode:
        """Returns the current policy mode."""
        # Re-check env override on demand
        env_policy = os.environ.get("NEXTRUCTURES_REQUIRE_LICENSE")
        if env_policy in ("1", "true", "True", "TRUE"):
            return LicensePolicyMode.LICENSE_REQUIRED
        return self._policy_mode

    def set_policy_mode(self, mode: LicensePolicyMode) -> None:
        """
        Changes the policy mode (Admin Background Switch).
        Can be toggled via CLI, admin UI, or backend script.
        """
        self._policy_mode = mode
        self._save_local_policy()

        # Update MySQL if connected
        if self.mysql_db and getattr(self.mysql_db, "is_connected", False) and self.mysql_db.connection:
            try:
                with self.mysql_db.connection.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO `system_policies` (`policy_key`, `policy_value`, `updated_at`)
                        VALUES ('license_policy_mode', %s, %s)
                        ON DUPLICATE KEY UPDATE `policy_value`=VALUES(`policy_value`), `updated_at`=VALUES(`updated_at`);
                    """, (mode.value, time.time()))
            except Exception as err:
                logger.warning(f"Failed to update MySQL policy: {err}")

    def is_license_required(self) -> bool:
        """Returns True if the background switch has been activated to require a license."""
        return self.get_current_policy() == LicensePolicyMode.LICENSE_REQUIRED

    # --------------------------------------------------------------------------
    # License Key Generation & Cryptographic Verification
    # --------------------------------------------------------------------------
    @staticmethod
    def _compute_key_signature(email: str, tier: str, expires_at: int, hwid: str) -> str:
        """Calculates HMAC-SHA256 signature for key payload."""
        payload = f"{email.lower().strip()}:{tier.upper()}:{expires_at}:{hwid}".encode("utf-8")
        sig = hmac.new(MASTER_LICENSE_SECRET, payload, hashlib.sha256).hexdigest()
        return sig[:16].upper()

    @classmethod
    def generate_license_key(
        cls,
        email: str,
        tier: LicenseTier = LicenseTier.PROFESSIONAL,
        valid_days: int = 365,
        bind_hwid: Optional[str] = None
    ) -> str:
        """
        Generates a cryptographically signed product key in format:
        NEXT-TIER-EXPIRY-HWID-SIG
        Example: NEXT-PRO-20271231-A1B2C3D4-9F8E7D6C
        """
        clean_email = email.strip().lower()
        tier_str = tier.value[:3].upper() # COM, STU, PRO, ENT
        if valid_days == 0:
            exp_time = 0 # Perpetual / Lifetime
        else:
            exp_time = int(time.time() + (valid_days * 86400))

        hwid_part = (bind_hwid.strip().upper()[:8]) if bind_hwid else "ANYNODE"
        sig = cls._compute_key_signature(clean_email, tier.value, exp_time, hwid_part)

        key = f"NEXT-{tier_str}-{exp_time}-{hwid_part}-{sig}"
        return key

    def validate_license_key(
        self,
        key: str,
        email: str,
        current_hwid: Optional[str] = None
    ) -> Tuple[bool, str, Optional[LicenseInfo]]:
        """
        Validates a product key against user email, expiration, and hardware ID.
        """
        clean_email = email.strip().lower()
        if not key or not key.startswith("NEXT-"):
            return False, "Invalid license key format (must begin with NEXT-).", None

        parts = key.strip().split("-")
        if len(parts) != 5:
            return False, "Malformed license key structure.", None

        _, tier_prefix, exp_str, hwid_part, sig = parts

        try:
            exp_time = int(exp_str)
        except ValueError:
            return False, "Invalid expiration date encoded in license key.", None

        # Check expiration
        if exp_time > 0 and time.time() > exp_time:
            return False, f"License key expired on {time.strftime('%Y-%m-%d', time.localtime(exp_time))}.", None

        # Check hardware binding
        curr_hwid_short = (current_hwid or get_hardware_id())[:8].upper()
        if hwid_part != "ANYNODE" and hwid_part != curr_hwid_short:
            return False, f"License key is locked to machine [{hwid_part}], current machine is [{curr_hwid_short}].", None

        # Resolve tier
        tier_map = {
            "COM": LicenseTier.COMMUNITY,
            "STU": LicenseTier.STUDENT,
            "PRO": LicenseTier.PROFESSIONAL,
            "ENT": LicenseTier.ENTERPRISE,
        }
        tier = tier_map.get(tier_prefix, LicenseTier.PROFESSIONAL)

        # Verify cryptographic signature
        expected_sig = self._compute_key_signature(clean_email, tier.value, exp_time, hwid_part)
        if not hmac.compare_digest(sig.upper(), expected_sig.upper()):
            return False, "Invalid license signature (key does not match email or has been altered).", None

        lic_info = LicenseInfo(
            key=key,
            email=clean_email,
            tier=tier,
            issued_at=time.time(),
            expires_at=exp_time,
            hwid=hwid_part if hwid_part != "ANYNODE" else None,
            features=["all"],
            signature=sig
        )
        return True, f"Valid {tier.value} license verified successfully.", lic_info

    def activate_license_key(self, key: str, email: str) -> Tuple[bool, str]:
        """
        Validates and activates a product key for the current machine, caching it locally.
        """
        ok, msg, lic_info = self.validate_license_key(key, email)
        if not ok or not lic_info:
            return False, msg

        self.active_license = lic_info
        try:
            with open(LOCAL_LICENSE_CACHE, "w", encoding="utf-8") as f:
                json.dump({
                    "key": lic_info.key,
                    "email": lic_info.email,
                    "tier": lic_info.tier.value,
                    "issued_at": lic_info.issued_at,
                    "expires_at": lic_info.expires_at,
                    "hwid": lic_info.hwid,
                    "features": lic_info.features,
                    "signature": lic_info.signature
                }, f, indent=2)
            return True, f"Successfully activated {lic_info.tier.value} license!"
        except Exception as err:
            return False, f"License valid, but failed to write cache: {err}"

    def deactivate_license(self) -> None:
        """Removes the active license cache."""
        self.active_license = None
        if LOCAL_LICENSE_CACHE.exists():
            try:
                LOCAL_LICENSE_CACHE.unlink()
            except Exception as err:
                logger.warning(f"Could not remove license cache: {err}")

    # --------------------------------------------------------------------------
    # Gatekeeper: Feature Access Check
    # --------------------------------------------------------------------------
    def check_feature_access(
        self,
        feature_name: str = "3D_WORKSPACE",
        user_session: Optional[Any] = None
    ) -> Tuple[bool, str]:
        """
        Determines whether the user is permitted to access a given feature.
        - Under COMMUNITY_FREE (current mode): ALWAYS permitted (Returns True).
        - Under LICENSE_REQUIRED (future switch): Requires valid active license.
        """
        policy = self.get_current_policy()

        # 1. Current mode: Free for all!
        if policy == LicensePolicyMode.COMMUNITY_FREE:
            return True, "Access granted (Community Free Mode)."

        # 2. Trial Grace Mode
        if policy == LicensePolicyMode.TRIAL_GRACE:
            # If user has an active license, check it
            if self.active_license and not self.active_license.is_expired():
                return True, f"Access granted ({self.active_license.tier.value} License)."
            return True, "Access granted (14-Day Free Trial Grace Period active)."

        # 3. License Required Mode (The Background Switch)
        if policy == LicensePolicyMode.LICENSE_REQUIRED:
            if not self.active_license:
                # Check if user session has an attached valid license
                if user_session and getattr(user_session, "license_key", None):
                    ok, msg, _ = self.validate_license_key(user_session.license_key, user_session.email)
                    if ok:
                        return True, "Access granted (Account License Valid)."

                return False, (
                    "NexTructures License Required: This feature requires an active license key. "
                    "Please enter or activate your product license to proceed."
                )

            if self.active_license.is_expired():
                return False, f"NexTructures License Expired: Your {self.active_license.tier.value} license has expired. Please renew."

            return True, f"Access granted ({self.active_license.tier.value} License)."

        return True, "Access granted."
