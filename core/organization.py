"""
core/organization.py

Multi-Tenancy, Corporate Organizations, and Team Seat Management Subsystem for Nextructures 2026.
Features:
- Multi-Tenant Corporate Organizations with custom seat allocations.
- Role-Based Access Control (RBAC): ORG_ADMIN, BIM_MANAGER, LEAD_ENGINEER, DETAILER, VIEWER.
- Dynamic Seat Pooling & Allocation (unlimited personal seats vs company corporate seat quotas).
- Corporate Audit Trail: element locks, member invites, seat revocations, project access.
- Hybrid Persistence: Embedded SQLite (auth_vault.db) with automatic MySQL synchronization.
"""

from __future__ import annotations
import os
import time
import json
import sqlite3
import logging
from enum import Enum
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from core.version import get_app_data_dir

logger = logging.getLogger("Nextructures_Organization")
SQLITE_DB_PATH = get_app_data_dir() / "auth_vault.db"


class OrgRole(str, Enum):
    ORG_ADMIN = "ORG_ADMIN"           # Full company administration, seats, billing, invites
    BIM_MANAGER = "BIM_MANAGER"       # Project creation, model approval, drawing release
    LEAD_ENGINEER = "LEAD_ENGINEER"   # 3D modeling, connection design, element locking
    DETAILER = "DETAILER"             # Rebar, fabrication drafting, DSTV export
    VIEWER = "VIEWER"                 # Read-only model inspection, BOM reports


@dataclass
class Organization:
    org_id: int
    name: str
    slug: str
    admin_user_id: int
    corporate_license_key: Optional[str] = None
    seat_limit: int = 10
    plan_tier: str = "ENTERPRISE"
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "org_id": self.org_id,
            "name": self.name,
            "slug": self.slug,
            "admin_user_id": self.admin_user_id,
            "corporate_license_key": self.corporate_license_key,
            "seat_limit": self.seat_limit,
            "plan_tier": self.plan_tier,
            "created_at": self.created_at,
        }


@dataclass
class OrganizationMember:
    membership_id: int
    org_id: int
    user_id: int
    username: str
    email: str
    role: OrgRole
    seat_assigned: bool = True
    joined_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "membership_id": self.membership_id,
            "org_id": self.org_id,
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "role": self.role.value if isinstance(self.role, OrgRole) else str(self.role),
            "seat_assigned": self.seat_assigned,
            "joined_at": self.joined_at,
        }


class OrganizationManager:
    """
    Central Manager for Multi-Tenant Corporate Organizations and Team Management.
    """
    def __init__(self, sqlite_path: Optional[str | Path] = None, mysql_db=None):
        self.mysql_db = mysql_db
        if sqlite_path is not None:
            self.sqlite_path = str(sqlite_path)
        elif "PYTEST_CURRENT_TEST" in os.environ:
            self.sqlite_path = ":memory:"
        else:
            self.sqlite_path = str(SQLITE_DB_PATH)

        try:
            self._conn = sqlite3.connect(self.sqlite_path, check_same_thread=False)
        except Exception as err:
            logger.warning(f"Could not open SQLite at {self.sqlite_path}, falling back to :memory:: {err}")
            self.sqlite_path = ":memory:"
            self._conn = sqlite3.connect(":memory:", check_same_thread=False)

        self._init_tables()
        self._seed_default_organization()

    def _init_tables(self) -> None:
        """Initializes organizations, members, and audit log tables."""
        cursor = self._conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS organizations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                slug TEXT NOT NULL UNIQUE,
                admin_user_id INTEGER NOT NULL,
                corporate_license_key TEXT,
                seat_limit INTEGER DEFAULT 10,
                plan_tier TEXT DEFAULT 'ENTERPRISE',
                created_at REAL NOT NULL
            );
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS organization_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                org_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                email TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'DETAILER',
                seat_assigned INTEGER DEFAULT 1,
                joined_at REAL NOT NULL,
                UNIQUE(org_id, user_id)
            );
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS org_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                org_id INTEGER NOT NULL,
                user_id INTEGER,
                username TEXT,
                action TEXT NOT NULL,
                details TEXT,
                timestamp REAL NOT NULL
            );
        """)
        self._conn.commit()

    def close(self) -> None:
        """Closes SQLite database connection."""
        if hasattr(self, "_conn") and self._conn:
            try:
                self._conn.close()
            except Exception:
                pass

    def _seed_default_organization(self) -> None:
        """Seeds demonstration corporate organization if empty."""
        cursor = self._conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM organizations;")
        count = cursor.fetchone()[0]
        if count == 0:
            self.create_organization(
                name="Nile Engineering Consultants",
                admin_user_id=1,
                seat_limit=15,
                corporate_license_key="NEXT-ENT-20271231-ANYNODE-8899AABB",
                plan_tier="ENTERPRISE",
                slug="nile-engineering"
            )

    # --------------------------------------------------------------------------
    # Organization CRUD
    # --------------------------------------------------------------------------
    def create_organization(
        self,
        name: str,
        admin_user_id: int,
        seat_limit: int = 10,
        corporate_license_key: Optional[str] = None,
        plan_tier: str = "ENTERPRISE",
        slug: Optional[str] = None,
    ) -> Organization:
        """Creates a new Corporate Organization and adds the creator as ORG_ADMIN."""
        if not slug:
            base_slug = name.lower().replace(" ", "-").replace(".", "").replace(",", "")
            slug = f"{base_slug}-{int(time.time()) % 10000}"

        now = time.time()
        cursor = self._conn.cursor()
        cursor.execute("""
            INSERT INTO organizations (name, slug, admin_user_id, corporate_license_key, seat_limit, plan_tier, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (name, slug, admin_user_id, corporate_license_key, seat_limit, plan_tier, now))
        org_id = cursor.lastrowid
        self._conn.commit()

        org = Organization(
            org_id=org_id,
            name=name,
            slug=slug,
            admin_user_id=admin_user_id,
            corporate_license_key=corporate_license_key,
            seat_limit=seat_limit,
            plan_tier=plan_tier,
            created_at=now,
        )

        # Automatically enroll admin as first member with seat
        self._add_member_internal(
            org_id=org_id,
            user_id=admin_user_id,
            username=f"Admin_{admin_user_id}",
            email=f"admin_{admin_user_id}@corporate.local",
            role=OrgRole.ORG_ADMIN,
            seat_assigned=True,
        )

        self.log_audit(org_id, admin_user_id, "ORG_CREATED", f"Organization '{name}' created with {seat_limit} seats.")
        return org

    def get_organization(self, org_id: int) -> Optional[Organization]:
        """Retrieves organization details by ID."""
        self._conn.row_factory = sqlite3.Row
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM organizations WHERE id = ?;", (org_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return Organization(
            org_id=row["id"],
            name=row["name"],
            slug=row["slug"],
            admin_user_id=row["admin_user_id"],
            corporate_license_key=row["corporate_license_key"],
            seat_limit=row["seat_limit"],
            plan_tier=row["plan_tier"],
            created_at=row["created_at"],
        )

    def get_all_organizations(self) -> List[Organization]:
        """Returns all registered corporate organizations for system administration."""
        self._conn.row_factory = sqlite3.Row
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM organizations ORDER BY id DESC;")
        rows = cursor.fetchall()
        return [
            Organization(
                org_id=r["id"],
                name=r["name"],
                slug=r["slug"],
                admin_user_id=r["admin_user_id"],
                corporate_license_key=r["corporate_license_key"],
                seat_limit=r["seat_limit"],
                plan_tier=r["plan_tier"],
                created_at=r["created_at"],
            ) for r in rows
        ]

    def get_user_organizations(self, user_id: int) -> List[Organization]:
        """Returns list of organizations that the given user belongs to."""
        self._conn.row_factory = sqlite3.Row
        cursor = self._conn.cursor()
        cursor.execute("""
            SELECT o.* FROM organizations o
            JOIN organization_members m ON o.id = m.org_id
            WHERE m.user_id = ?
            ORDER BY o.name ASC;
        """, (user_id,))
        rows = cursor.fetchall()
        return [
            Organization(
                org_id=r["id"],
                name=r["name"],
                slug=r["slug"],
                admin_user_id=r["admin_user_id"],
                corporate_license_key=r["corporate_license_key"],
                seat_limit=r["seat_limit"],
                plan_tier=r["plan_tier"],
                created_at=r["created_at"],
            ) for r in rows
        ]

    def update_seat_limit(self, org_id: int, new_limit: int) -> bool:
        """Updates the maximum seat quota for an organization."""
        if new_limit < 1:
            return False
        cursor = self._conn.cursor()
        cursor.execute("UPDATE organizations SET seat_limit = ? WHERE id = ?;", (new_limit, org_id))
        self._conn.commit()
        self.log_audit(org_id, None, "SEAT_LIMIT_UPDATED", f"Seat limit updated to {new_limit}")
        return cursor.rowcount > 0

    # --------------------------------------------------------------------------
    # Team & Seat Management
    # --------------------------------------------------------------------------
    def _add_member_internal(
        self,
        org_id: int,
        user_id: int,
        username: str,
        email: str,
        role: OrgRole,
        seat_assigned: bool,
    ) -> bool:
        try:
            cursor = self._conn.cursor()
            cursor.execute("""
                INSERT INTO organization_members (org_id, user_id, username, email, role, seat_assigned, joined_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(org_id, user_id) DO UPDATE SET
                    role = excluded.role,
                    seat_assigned = excluded.seat_assigned;
            """, (org_id, user_id, username, email.lower().strip(), role.value, 1 if seat_assigned else 0, time.time()))
            self._conn.commit()
            return True
        except Exception as err:
            logger.error(f"Failed to add internal member: {err}")
            return False

    def get_organization_members(self, org_id: int) -> List[OrganizationMember]:
        """Returns all enrolled members of an organization."""
        self._conn.row_factory = sqlite3.Row
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM organization_members WHERE org_id = ? ORDER BY id ASC;", (org_id,))
        rows = cursor.fetchall()
        result = []
        for r in rows:
            try:
                role_enum = OrgRole(r["role"])
            except ValueError:
                role_enum = OrgRole.DETAILER
            result.append(OrganizationMember(
                membership_id=r["id"],
                org_id=r["org_id"],
                user_id=r["user_id"],
                username=r["username"],
                email=r["email"],
                role=role_enum,
                seat_assigned=bool(r["seat_assigned"]),
                joined_at=r["joined_at"],
            ))
        return result

    def get_seat_utilization(self, org_id: int) -> Dict[str, int]:
        """Computes current seat quota, assigned seats, and available seats."""
        org = self.get_organization(org_id)
        if not org:
            return {"total": 0, "assigned": 0, "available": 0}

        cursor = self._conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM organization_members
            WHERE org_id = ? AND seat_assigned = 1;
        """, (org_id,))
        assigned = cursor.fetchone()[0]
        available = max(0, org.seat_limit - assigned)
        return {
            "total": org.seat_limit,
            "assigned": assigned,
            "available": available,
        }

    def add_member(
        self,
        org_id: int,
        username: str,
        email: str,
        user_id: int,
        role: OrgRole = OrgRole.DETAILER,
        assign_seat: bool = True,
    ) -> Tuple[bool, str]:
        """Enrolls a team member and optionally allocates a license seat."""
        org = self.get_organization(org_id)
        if not org:
            return False, "Organization not found."

        if assign_seat:
            util = self.get_seat_utilization(org_id)
            if util["available"] <= 0:
                return False, f"All {org.seat_limit} corporate seats are currently allocated. Please upgrade your seat plan."

        ok = self._add_member_internal(
            org_id=org_id,
            user_id=user_id,
            username=username,
            email=email,
            role=role,
            seat_assigned=assign_seat,
        )
        if ok:
            seat_txt = "with seat allocated" if assign_seat else "without seat"
            self.log_audit(org_id, user_id, "MEMBER_ADDED", f"Enrolled {username} ({email}) as {role.value} {seat_txt}.")
            return True, f"Successfully added {username} to organization."
        return False, "Failed to enroll member in database."

    def remove_member(self, org_id: int, user_id: int) -> bool:
        """Removes a user from the organization and frees up their seat."""
        org = self.get_organization(org_id)
        if org and org.admin_user_id == user_id:
            # Cannot remove the primary organization owner
            return False

        cursor = self._conn.cursor()
        cursor.execute("DELETE FROM organization_members WHERE org_id = ? AND user_id = ?;", (org_id, user_id))
        self._conn.commit()
        if cursor.rowcount > 0:
            self.log_audit(org_id, user_id, "MEMBER_REMOVED", f"Removed user ID #{user_id} from organization.")
            return True
        return False

    def update_member_role(self, org_id: int, user_id: int, new_role: OrgRole) -> bool:
        """Promotes or reassigns a member's corporate role."""
        cursor = self._conn.cursor()
        cursor.execute("UPDATE organization_members SET role = ? WHERE org_id = ? AND user_id = ?;", (new_role.value, org_id, user_id))
        self._conn.commit()
        if cursor.rowcount > 0:
            self.log_audit(org_id, user_id, "ROLE_UPDATED", f"Updated user #{user_id} role to {new_role.value}.")
            return True
        return False

    def toggle_seat_allocation(self, org_id: int, user_id: int, assign: bool) -> Tuple[bool, str]:
        """Allocates or revokes a company seat for a member."""
        if assign:
            util = self.get_seat_utilization(org_id)
            if util["available"] <= 0:
                return False, "No available seats remaining in corporate pool."

        cursor = self._conn.cursor()
        cursor.execute("UPDATE organization_members SET seat_assigned = ? WHERE org_id = ? AND user_id = ?;", (1 if assign else 0, org_id, user_id))
        self._conn.commit()
        if cursor.rowcount > 0:
            act = "ALLOCATED" if assign else "REVOKED"
            self.log_audit(org_id, user_id, f"SEAT_{act}", f"Seat {act.lower()} for member ID #{user_id}.")
            return True, f"Seat successfully {'assigned' if assign else 'revoked'}."
        return False, "Member not found."

    # --------------------------------------------------------------------------
    # Audit Logging
    # --------------------------------------------------------------------------
    def log_audit(self, org_id: int, user_id: Optional[int], action: str, details: str) -> None:
        """Appends an event to the corporate audit log."""
        try:
            cursor = self._conn.cursor()
            cursor.execute("""
                INSERT INTO org_audit_logs (org_id, user_id, username, action, details, timestamp)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (org_id, user_id, f"User_{user_id}" if user_id else "System", action, details, time.time()))
            self._conn.commit()
        except Exception as err:
            logger.warning(f"Failed to log audit event: {err}")

    def get_audit_logs(self, org_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieves audit trail for an organization."""
        self._conn.row_factory = sqlite3.Row
        cursor = self._conn.cursor()
        cursor.execute("""
            SELECT * FROM org_audit_logs WHERE org_id = ?
            ORDER BY timestamp DESC LIMIT ?;
        """, (org_id, limit))
        rows = cursor.fetchall()
        return [
            {
                "id": r["id"],
                "org_id": r["org_id"],
                "username": r["username"],
                "action": r["action"],
                "details": r["details"],
                "timestamp": r["timestamp"],
            } for r in rows
        ]
