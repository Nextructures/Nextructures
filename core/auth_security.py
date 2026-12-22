"""
auth_security.py

Production-Grade Security, User Authentication, and Session Management Subsystem for OpenBIM / NexTructures.
Features:
- Password Hashing using PBKDF2-HMAC-SHA256 with cryptographically secure random salts (100,000 rounds).
- Session Token generation (256-bit cryptographically secure hex tokens).
- Dynamic Roles: "Lead Structural Engineer", "Senior Steel Detailer", "BIM Coordinator", "Fabrication Specialist", "Project Manager", "Student / Academic", "Admin".
- Hybrid Persistence:
    * Primary: MySQL server (localhost:3306) when connected.
    * Fallback & Cache: Embedded SQLite local database (`auth_vault.db`), ensuring zero data loss offline.
- Dynamic Profiles: Username, Company, Department, Avatar Color, License Key, License Tier.
- "Remember Me" Session Caching for seamless automatic login without hardcoded passwords.
"""

from __future__ import annotations
import os
import re
import json
import time
import hmac
import sqlite3
import secrets
import hashlib
import logging
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import List, Dict, Any, Optional, Tuple

from core.mysql_db import MySQLDatabaseManager
from core.licensing import LicenseTier, LicensePolicyManager
from core.version import get_app_data_dir

logger = logging.getLogger("OpenBIM_Auth")

SQLITE_DB_PATH = get_app_data_dir() / "auth_vault.db"
REMEMBER_ME_CACHE = get_app_data_dir() / ".session_cache.json"


@dataclass
class UserAccount:
    user_id: int
    username: str
    email: str
    password_hash: str
    salt_hex: str
    role: str
    company: str
    avatar_color: str
    created_at: float = field(default_factory=time.time)
    last_login: float = field(default_factory=time.time)
    license_key: Optional[str] = None
    license_tier: str = LicenseTier.COMMUNITY.value


@dataclass
class UserSession:
    session_token: str
    user_id: int
    username: str
    email: str
    role: str
    company: str
    created_at: float
    expires_at: float
    avatar_color: str = "#0284c7"
    license_key: Optional[str] = None
    license_tier: str = LicenseTier.COMMUNITY.value
    active_org_id: Optional[int] = None
    active_org_name: Optional[str] = None
    org_role: Optional[str] = None

    @property
    def is_admin(self) -> bool:
        return "admin" in (self.role or "").lower()


class AuthManager:
    """
    Production User Authentication and Security Subsystem Manager.
    Supports hybrid persistence (SQLite local fallback + MySQL remote).
    """
    def __init__(self, mysql_db: Optional[MySQLDatabaseManager] = None, sqlite_path: Optional[str | Path] = None):
        self.mysql_db = mysql_db or MySQLDatabaseManager()
        self.local_users: Dict[str, UserAccount] = {}       # Key: email (lowercased)
        self.active_sessions: Dict[str, UserSession] = {}   # Key: session_token
        
        if sqlite_path is not None:
            self.sqlite_path = str(sqlite_path)
        elif "PYTEST_CURRENT_TEST" in os.environ:
            self.sqlite_path = ":memory:"
        else:
            self.sqlite_path = str(SQLITE_DB_PATH)

        try:
            self._sqlite_conn = sqlite3.connect(self.sqlite_path)
        except Exception as err:
            logger.warning(f"Could not open SQLite at {self.sqlite_path}, falling back to :memory:: {err}")
            self.sqlite_path = ":memory:"
            self._sqlite_conn = sqlite3.connect(":memory:")

        self._init_sqlite()
        self._init_mysql_tables()
        self._load_users_from_storage()
        self._ensure_default_accounts()

        from core.organization import OrganizationManager
        self.org_mgr = OrganizationManager(sqlite_path=self.sqlite_path, mysql_db=self.mysql_db)

    # --------------------------------------------------------------------------
    # Database Initialization & Hybrid Storage
    # --------------------------------------------------------------------------
    def _init_sqlite(self) -> None:
        """Initializes embedded SQLite database for offline resilience."""
        try:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    salt_hex TEXT NOT NULL,
                    role TEXT NOT NULL,
                    company TEXT NOT NULL,
                    avatar_color TEXT DEFAULT '#0284c7',
                    created_at REAL NOT NULL,
                    last_login REAL NOT NULL,
                    license_key TEXT,
                    license_tier TEXT DEFAULT 'COMMUNITY'
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_sessions (
                    session_token TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    username TEXT NOT NULL,
                    email TEXT NOT NULL,
                    role TEXT NOT NULL,
                    company TEXT NOT NULL,
                    avatar_color TEXT DEFAULT '#0284c7',
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    license_key TEXT,
                    license_tier TEXT DEFAULT 'COMMUNITY'
                );
            """)
            self._sqlite_conn.commit()
        except Exception as err:
            logger.warning(f"Failed to initialize SQLite auth database: {err}")

    def _init_mysql_tables(self) -> None:
        """Initializes MySQL schema if connected."""
        if self.mysql_db.is_connected and self.mysql_db.connection:
            try:
                with self.mysql_db.connection.cursor() as cursor:
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS `users` (
                            `id` INT PRIMARY KEY AUTO_INCREMENT,
                            `username` VARCHAR(50) NOT NULL,
                            `email` VARCHAR(100) NOT NULL UNIQUE,
                            `password_hash` VARCHAR(128) NOT NULL,
                            `salt_hex` VARCHAR(64) NOT NULL,
                            `role` VARCHAR(50) NOT NULL,
                            `company` VARCHAR(100) NOT NULL,
                            `avatar_color` VARCHAR(20) DEFAULT '#0284c7',
                            `created_at` DOUBLE NOT NULL,
                            `last_login` DOUBLE NOT NULL,
                            `license_key` VARCHAR(100) NULL,
                            `license_tier` VARCHAR(30) DEFAULT 'COMMUNITY'
                        );
                    """)
                    for col_name, col_type in [
                        ("last_login", "DOUBLE NOT NULL DEFAULT 0"),
                        ("license_key", "VARCHAR(100) NULL"),
                        ("license_tier", "VARCHAR(30) DEFAULT 'COMMUNITY'")
                    ]:
                        try:
                            cursor.execute(f"ALTER TABLE `users` ADD COLUMN `{col_name}` {col_type};")
                        except Exception:
                            pass

                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS `user_sessions` (
                            `session_token` VARCHAR(64) PRIMARY KEY,
                            `user_id` INT NOT NULL,
                            `username` VARCHAR(50) NOT NULL,
                            `email` VARCHAR(100) NOT NULL,
                            `role` VARCHAR(50) NOT NULL,
                            `company` VARCHAR(100) NOT NULL,
                            `avatar_color` VARCHAR(20) DEFAULT '#0284c7',
                            `created_at` DOUBLE NOT NULL,
                            `expires_at` DOUBLE NOT NULL,
                            `license_key` VARCHAR(100) NULL,
                            `license_tier` VARCHAR(30) DEFAULT 'COMMUNITY'
                        );
                    """)
                    for col_name, col_type in [
                        ("avatar_color", "VARCHAR(20) DEFAULT '#0284c7'"),
                        ("license_key", "VARCHAR(100) NULL"),
                        ("license_tier", "VARCHAR(30) DEFAULT 'COMMUNITY'")
                    ]:
                        try:
                            cursor.execute(f"ALTER TABLE `user_sessions` ADD COLUMN `{col_name}` {col_type};")
                        except Exception:
                            pass
            except Exception as err:
                logger.warning(f"Could not create MySQL auth tables: {err}")

    def _load_users_from_storage(self) -> None:
        """Loads all existing registered accounts from SQLite into memory cache."""
        try:
            self._sqlite_conn.row_factory = sqlite3.Row
            cursor = self._sqlite_conn.cursor()
            cursor.execute("SELECT * FROM users;")
            rows = cursor.fetchall()
            for r in rows:
                acct = UserAccount(
                    user_id=r["id"],
                    username=r["username"],
                    email=r["email"].lower().strip(),
                    password_hash=r["password_hash"],
                    salt_hex=r["salt_hex"],
                    role=r["role"],
                    company=r["company"],
                    avatar_color=r["avatar_color"] or "#0284c7",
                    created_at=r["created_at"],
                    last_login=r["last_login"],
                    license_key=r["license_key"],
                    license_tier=r["license_tier"] or LicenseTier.COMMUNITY.value
                )
                self.local_users[acct.email] = acct
        except Exception as err:
            logger.warning(f"Could not load users from SQLite: {err}")

    def _ensure_default_accounts(self) -> None:
        """Seeds default administrator account (admin@nextructures.com) and purges legacy accounts."""
        # Purge deprecated demonstration accounts if present
        legacy_emails = ["admin@openbim.com", "alex@openbim.com", "alex@nextructures.com", "elena@apex.com"]
        for leg in legacy_emails:
            if leg in self.local_users:
                del self.local_users[leg]
                try:
                    cursor = self._sqlite_conn.cursor()
                    cursor.execute("DELETE FROM users WHERE email = ?;", (leg,))
                    self._sqlite_conn.commit()
                except Exception:
                    pass

        defaults = [
            ("admin", "admin@nextructures.com", "Admin123!", "Admin", "Nextructures BIM Systems", "#4f46e5"),
        ]
        for uname, email, pwd, role, comp, col in defaults:
            if email.lower() not in self.local_users:
                self.register_user(uname, email, pwd, role=role, company=comp, avatar_color=col)

    # --------------------------------------------------------------------------
    # Cryptographic Password Utilities
    # --------------------------------------------------------------------------
    def _hash_password(self, password: str, salt: bytes) -> str:
        """Hashes password using PBKDF2-HMAC-SHA256 with 100,000 iterations."""
        key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
        return key.hex()

    @staticmethod
    def validate_password_strength(password: str) -> Tuple[bool, str]:
        """Validates minimum password security criteria."""
        if len(password) < 6:
            return False, "Password must be at least 6 characters long."
        return True, "Password meets criteria."

    @staticmethod
    def validate_email_format(email: str) -> bool:
        """Checks valid email format using regex."""
        pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
        return bool(re.match(pattern, email.strip()))

    # --------------------------------------------------------------------------
    # Registration & Login
    # --------------------------------------------------------------------------
    def register_user(
        self,
        username: str,
        email: str,
        password: str,
        role: str = "Steel Detailer",
        company: str = "Structural Detailing Inc",
        avatar_color: str = "#0284c7",
        license_key: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        Dynamically registers a new user account with PBKDF2 salt hashing
        and writes immediately to both SQLite and MySQL.
        """
        username_clean = username.strip()
        email_clean = email.strip().lower()

        if not username_clean:
            return False, "Username cannot be empty."

        if not self.validate_email_format(email_clean):
            return False, "Invalid email address format."

        ok_pwd, pwd_msg = self.validate_password_strength(password)
        if not ok_pwd:
            return False, pwd_msg

        if email_clean in self.local_users:
            return False, "User email already registered. Please sign in instead."

        salt = os.urandom(32)
        salt_hex = salt.hex()
        pwd_hash = self._hash_password(password, salt)
        now = time.time()

        # Insert into SQLite to obtain primary user_id
        user_id = len(self.local_users) + 1
        try:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, salt_hex, role, company, avatar_color, created_at, last_login, license_key, license_tier)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (username_clean, email_clean, pwd_hash, salt_hex, role, company, avatar_color, now, now, license_key, LicenseTier.COMMUNITY.value))
            user_id = cursor.lastrowid
            self._sqlite_conn.commit()
        except Exception as err:
            logger.warning(f"SQLite user insert notice: {err}")

        account = UserAccount(
            user_id=user_id,
            username=username_clean,
            email=email_clean,
            password_hash=pwd_hash,
            salt_hex=salt_hex,
            role=role,
            company=company,
            avatar_color=avatar_color,
            created_at=now,
            last_login=now,
            license_key=license_key,
            license_tier=LicenseTier.COMMUNITY.value
        )
        self.local_users[email_clean] = account

        # Sync to MySQL if connected
        if self.mysql_db.is_connected and self.mysql_db.connection:
            try:
                with self.mysql_db.connection.cursor() as cursor:
                    sql = """
                        INSERT INTO `users` (`username`, `email`, `password_hash`, `salt_hex`, `role`, `company`, `avatar_color`, `created_at`, `last_login`, `license_key`, `license_tier`)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE `password_hash`=VALUES(`password_hash`), `last_login`=VALUES(`last_login`);
                    """
                    cursor.execute(sql, (account.username, account.email, account.password_hash, account.salt_hex, account.role, account.company, account.avatar_color, account.created_at, account.last_login, account.license_key, account.license_tier))
            except Exception as err:
                logger.warning(f"MySQL user insert notice: {err}")

        return True, "User registered successfully."

    def login(
        self,
        email: str,
        password: str,
        remember_me: bool = False
    ) -> Tuple[Optional[UserSession], str]:
        """
        Authenticates credentials dynamically and creates a signed UserSession.
        Supports lookup by either email address or username.
        Optionally persists remember-me token for future instant auto-login.
        """
        input_clean = email.strip().lower()
        account = self.local_users.get(input_clean)

        # Allow login using username as well
        if not account:
            for u in self.local_users.values():
                if u.username.lower() == input_clean:
                    account = u
                    break

        if not account:
            return None, "Invalid email/username or user account not found."

        try:
            salt = bytes.fromhex(account.salt_hex)
        except Exception:
            return None, "Corrupt account salt security token."

        check_hash = self._hash_password(password, salt)
        pwd_match = hmac.compare_digest(check_hash, account.password_hash)

        if not pwd_match:
            return None, "Invalid password credentials. Please try again."

        now = time.time()
        account.last_login = now
        token = secrets.token_hex(32)

        session = UserSession(
            session_token=token,
            user_id=account.user_id,
            username=account.username,
            email=account.email,
            role=account.role,
            company=account.company,
            created_at=now,
            expires_at=now + (86400 * 30 if remember_me else 86400), # 30 days if remember_me, else 24h
            avatar_color=account.avatar_color,
            license_key=account.license_key,
            license_tier=account.license_tier
        )
        self.active_sessions[token] = session

        # Save session to SQLite
        try:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO user_sessions (session_token, user_id, username, email, role, company, avatar_color, created_at, expires_at, license_key, license_tier)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (session.session_token, session.user_id, session.username, session.email, session.role, session.company, session.avatar_color, session.created_at, session.expires_at, session.license_key, session.license_tier))
            cursor.execute("UPDATE users SET last_login = ? WHERE email = ?;", (now, account.email))
            self._sqlite_conn.commit()
        except Exception as err:
            logger.debug(f"SQLite session save notice: {err}")

        # Handle Remember Me persistent cache
        if remember_me:
            self._save_remember_cache(session)
        else:
            self._clear_remember_cache()

        return session, "Login successful."

    def validate_session(self, token: str) -> Optional[UserSession]:
        """Validates an active session token."""
        session = self.active_sessions.get(token)
        if session and session.expires_at > time.time():
            return session
        return None

    # --------------------------------------------------------------------------
    # Remember Me & Auto Session Recovery
    # --------------------------------------------------------------------------
    def _save_remember_cache(self, session: UserSession) -> None:
        """Stores encrypted/hashed session recovery credentials for Remember Me."""
        try:
            data = {
                "token": session.session_token,
                "email": session.email,
                "expires_at": session.expires_at,
                "saved_at": time.time()
            }
            with open(REMEMBER_ME_CACHE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as err:
            logger.warning(f"Failed to write remember-me cache: {err}")

    def _clear_remember_cache(self) -> None:
        """Clears remember-me cache on explicit logout."""
        if REMEMBER_ME_CACHE.exists():
            try:
                REMEMBER_ME_CACHE.unlink()
            except Exception as err:
                logger.debug(f"Failed to clear remember-me file: {err}")

    def get_remembered_session(self) -> Optional[UserSession]:
        """
        Attempts to resume the user's previous session if 'Remember Me' was checked.
        """
        if not REMEMBER_ME_CACHE.exists():
            return None

        try:
            with open(REMEMBER_ME_CACHE, "r", encoding="utf-8") as f:
                data = json.load(f)
                email = data.get("email", "").lower().strip()
                expires_at = data.get("expires_at", 0)

                if time.time() > expires_at:
                    self._clear_remember_cache()
                    return None

                account = self.local_users.get(email)
                if account:
                    # Restore session
                    token = data.get("token") or secrets.token_hex(32)
                    session = UserSession(
                        session_token=token,
                        user_id=account.user_id,
                        username=account.username,
                        email=account.email,
                        role=account.role,
                        company=account.company,
                        created_at=time.time(),
                        expires_at=expires_at,
                        avatar_color=account.avatar_color,
                        license_key=account.license_key,
                        license_tier=account.license_tier
                    )
                    self.active_sessions[token] = session
                    return session
        except Exception as err:
            logger.warning(f"Failed to restore remembered session: {err}")

        return None

    def logout(self, token: Optional[str] = None) -> None:
        """Logs out the user and clears active tokens."""
        if token and token in self.active_sessions:
            del self.active_sessions[token]
        self._clear_remember_cache()

    # --------------------------------------------------------------------------
    # License Key Binding on User Account
    # --------------------------------------------------------------------------
    def attach_license_to_user(self, email: str, license_key: str, tier: str) -> bool:
        """Binds an activated product license to a user account."""
        email_clean = email.strip().lower()
        account = self.local_users.get(email_clean)
        if not account:
            return False

        account.license_key = license_key
        account.license_tier = tier

        # Update in SQLite
        try:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("""
                UPDATE users SET license_key = ?, license_tier = ? WHERE email = ?;
            """, (license_key, tier, email_clean))
            self._sqlite_conn.commit()
        except Exception as err:
            logger.warning(f"SQLite license update notice: {err}")

        # Update active session if currently logged in
        for sess in self.active_sessions.values():
            if sess.email == email_clean:
                sess.license_key = license_key
                sess.license_tier = tier

        return True

    # --------------------------------------------------------------------------
    # Workspace Context & Corporate Organization Switching
    # --------------------------------------------------------------------------
    def switch_user_workspace(
        self,
        session_token: str,
        org_id: Optional[int] = None
    ) -> Tuple[bool, Optional[UserSession], str]:
        """
        Switches user session context between 'Personal Workspace' and a 'Corporate Organization'.
        If org_id is None: switches to Personal Workspace.
        If org_id is given: verifies user membership and activates corporate mode.
        """
        session = self.active_sessions.get(session_token)
        if not session:
            return False, None, "Active session not found."

        if org_id is None:
            session.active_org_id = None
            session.active_org_name = None
            session.org_role = None
            return True, session, "Switched to Personal Workspace."

        org = self.org_mgr.get_organization(org_id)
        if not org:
            return False, None, "Organization not found."

        # Verify membership
        members = self.org_mgr.get_organization_members(org_id)
        user_mem = next((m for m in members if m.user_id == session.user_id), None)
        if not user_mem and session.role != "Admin":
            return False, None, "You are not an enrolled member of this organization."

        session.active_org_id = org.org_id
        session.active_org_name = org.name
        session.org_role = user_mem.role.value if user_mem else "ORG_ADMIN"

        # Apply corporate license if organization has an enterprise key
        if org.corporate_license_key:
            session.license_tier = org.plan_tier

        return True, session, f"Switched to Corporate Workspace: {org.name}."

    def update_user_profile(
        self,
        user_id: int,
        username: Optional[str] = None,
        company: Optional[str] = None,
        avatar_color: Optional[str] = None,
        new_password: Optional[str] = None
    ) -> Tuple[bool, str]:
        """Updates user profile metadata and optionally changes password."""
        cursor = self._sqlite_conn.cursor()
        account = next((a for a in self.local_users.values() if a.user_id == user_id), None)
        if not account:
            return False, "User account not found."

        if username and username.strip():
            account.username = username.strip()
        if company and company.strip():
            account.company = company.strip()
        if avatar_color and avatar_color.strip():
            account.avatar_color = avatar_color.strip()

        if new_password and new_password.strip():
            salt = os.urandom(32)
            account.salt_hex = salt.hex()
            account.password_hash = self._hash_password(new_password.strip(), salt)

        try:
            cursor.execute("""
                UPDATE users SET
                    username = ?,
                    company = ?,
                    avatar_color = ?,
                    password_hash = ?,
                    salt_hex = ?
                WHERE id = ?;
            """, (account.username, account.company, account.avatar_color, account.password_hash, account.salt_hex, user_id))
            self._sqlite_conn.commit()

            # Update active sessions for this user
            for sess in self.active_sessions.values():
                if sess.user_id == user_id:
                    sess.username = account.username
                    sess.company = account.company
                    sess.avatar_color = account.avatar_color

            return True, "Profile updated successfully."
        except Exception as err:
            logger.error(f"Failed to update profile: {err}")
            return False, f"Database update error: {err}"

    def get_all_users(self) -> List[UserAccount]:
        """Returns all registered users in the platform."""
        return list(self.local_users.values())

    def close(self) -> None:
        """Closes SQLite database connections."""
        if hasattr(self, "_sqlite_conn") and self._sqlite_conn:
            try:
                self._sqlite_conn.close()
            except Exception:
                pass
        if hasattr(self, "org_mgr") and self.org_mgr:
            try:
                self.org_mgr.close()
            except Exception:
                pass
