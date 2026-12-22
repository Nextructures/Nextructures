"""
test_quote_request_and_policy_sync.py

Tests for:
- In-App Pricing Quote Request & Lead Logging
- Server Endpoints: /api/v1/policy, /api/v1/licenses/request-quote, /api/v1/licenses/quote-requests
- Server Policy Mode Dynamic Switching
"""

import os
import json
import time
import pytest
from core.licensing import LicensePolicyManager, LicensePolicyMode, LicenseTier
_srv_mod = pytest.importorskip("server.api.dashboard_server", reason="Optional server package excluded from OSS desktop repo")
save_server_policy = _srv_mod.save_server_policy
load_server_policy = _srv_mod.load_server_policy
save_lead_quote_request = _srv_mod.save_lead_quote_request
get_quote_requests = _srv_mod.get_quote_requests
generate_key = _srv_mod.generate_key


def test_quote_request_local_fallback():
    mgr = LicensePolicyManager()
    ok, msg, eval_key = mgr.request_pricing_quote(
        name="Alex Mercer",
        email="alex@gridmotion-dfc.com",
        company="Nile Engineering",
        seats="2 - 5 Seats",
        discipline="Structural Steel Detailing",
        notes="Testing local fallback generation"
    )
    assert ok is True
    assert eval_key is not None
    assert eval_key.startswith("NEXT-PRO-")
    # Verify the generated key is cryptographically valid
    valid, v_msg, info = mgr.validate_license_key(eval_key, "alex@gridmotion-dfc.com")
    assert valid is True
    assert info.tier == LicenseTier.PROFESSIONAL
    assert info.days_remaining() > 0


def test_server_policy_toggle_and_persistence(tmp_path, monkeypatch):
    import server.api.dashboard_server as srv
    monkeypatch.setattr(srv, "POLICY_FILE", tmp_path / "policy.json")

    # Set to LICENSE_REQUIRED
    res = save_server_policy("LICENSE_REQUIRED")
    assert res["policy_mode"] == "LICENSE_REQUIRED"

    loaded = load_server_policy()
    assert loaded["policy_mode"] == "LICENSE_REQUIRED"

    # Switch back to COMMUNITY_FREE
    res2 = save_server_policy("COMMUNITY_FREE")
    assert res2["policy_mode"] == "COMMUNITY_FREE"

    loaded2 = load_server_policy()
    assert loaded2["policy_mode"] == "COMMUNITY_FREE"


def test_server_lead_quote_logging(tmp_path, monkeypatch):
    import server.api.dashboard_server as srv
    monkeypatch.setattr(srv, "LEADS_FILE", tmp_path / "quote_requests.jsonl")

    lead = {
        "name": "Sarah Connor",
        "email": "sarah@cyberdyne.com",
        "company": "Cyberdyne Systems",
        "seats": "6 - 15 Seats",
        "discipline": "Industrial Plants",
        "notes": "Interested in multi-user avatars and C# API",
        "hwid": "TESTHWID123",
        "evaluation_key": generate_key("sarah@cyberdyne.com", "PROFESSIONAL", 30, "TESTHWID123"),
        "created_at": time.time(),
        "date_str": "2026-09-16 12:00:00"
    }

    save_lead_quote_request(lead)

    leads = get_quote_requests()
    assert len(leads) == 1
    assert leads[0]["name"] == "Sarah Connor"
    assert leads[0]["company"] == "Cyberdyne Systems"
    assert leads[0]["evaluation_key"].startswith("NEXT-PRO-")
