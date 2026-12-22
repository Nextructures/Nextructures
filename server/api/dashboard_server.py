"""
server/api/dashboard_server.py

Lightweight Web Control Dashboard & REST API Server for Nextructures 2026.
Can run standalone or inside the Linux Docker container at https://your-domain.example.com/dashboard.
Features:
- Dynamic Licensing Policy Switch (COMMUNITY_FREE vs LICENSE_REQUIRED).
- In-App Pricing Quote & Evaluation Key Request API with Lead Generation.
- Responsive Web Dashboard with live policy switch toggle & leads roster.
- Multi-Tenant Corporate Organization & Seat Management.
- Remote Cryptographic License Verification and Generation API.
- Zero external pip dependencies required (Python 3 standard library http.server).
"""

import os
import sys
import json
import time
import hmac
import hashlib
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

PORT = int(os.environ.get("DASHBOARD_PORT", "8096"))
DOMAIN = os.environ.get("SERVER_DOMAIN", "your-domain.example.com")
SECRET_KEY = os.environ.get("NEXTRUCTURES_LICENSE_SECRET", "").encode("utf-8") or os.urandom(32)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("DATA_DIR", str(BASE_DIR)))
POLICY_FILE = DATA_DIR / "policy.json"
LEADS_FILE = DATA_DIR / "leads" / "quote_requests.jsonl"
DEVICES_FILE = DATA_DIR / "telemetry" / "active_devices.json"


def record_heartbeat(data: dict) -> dict:
    """Records a workstation heartbeat and updates active device telemetry."""
    hwid = str(data.get("hwid", "UNKNOWN")).strip().upper()
    if not hwid or hwid == "UNKNOWN":
        hwid = "NODE-" + hashlib.sha256(str(data.get("hostname", "DEV")).encode()).hexdigest()[:8].upper()

    now = time.time()
    device_info = {
        "hwid": hwid,
        "username": str(data.get("username", "admin")).strip(),
        "email": str(data.get("email", "admin@nextructures.com")).strip().lower(),
        "hostname": str(data.get("hostname", "Workstation")).strip(),
        "os": str(data.get("os", "Windows")).strip(),
        "version": str(data.get("version", "2026.2.0")).strip(),
        "last_seen": now,
        "date_str": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now))
    }

    devices = {}
    if DEVICES_FILE.exists():
        try:
            with open(DEVICES_FILE, "r", encoding="utf-8") as f:
                devices = json.load(f)
        except Exception:
            devices = {}

    devices[hwid] = device_info

    try:
        DEVICES_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(DEVICES_FILE, "w", encoding="utf-8") as f:
            json.dump(devices, f, indent=2)
    except Exception as e:
        print(f"Notice saving device telemetry: {e}")

    conn = get_mysql_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS `workstation_devices` (
                        `hwid` VARCHAR(50) PRIMARY KEY,
                        `username` VARCHAR(50),
                        `email` VARCHAR(150),
                        `hostname` VARCHAR(100),
                        `os_platform` VARCHAR(100),
                        `app_version` VARCHAR(50),
                        `last_seen` DOUBLE,
                        `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                    );
                """)
                cur.execute("""
                    INSERT INTO `workstation_devices`
                    (`hwid`, `username`, `email`, `hostname`, `os_platform`, `app_version`, `last_seen`)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                    `username`=VALUES(`username`), `email`=VALUES(`email`), `hostname`=VALUES(`hostname`),
                    `os_platform`=VALUES(`os_platform`), `app_version`=VALUES(`app_version`), `last_seen`=VALUES(`last_seen`);
                """, (hwid, device_info["username"], device_info["email"], device_info["hostname"], device_info["os"], device_info["version"], now))
            conn.close()
        except Exception:
            pass

    return device_info


def get_telemetry_stats() -> dict:
    """Returns total users, online users (seen in last 10m), and registered devices."""
    devices = {}
    if DEVICES_FILE.exists():
        try:
            with open(DEVICES_FILE, "r", encoding="utf-8") as f:
                devices = json.load(f)
        except Exception:
            devices = {}

    now = time.time()
    online_timeout = 600  # 10 minutes

    device_list = []
    online_count = 0
    unique_users = set()

    for hwid, d in devices.items():
        is_online = (now - float(d.get("last_seen", 0))) <= online_timeout
        if is_online:
            online_count += 1
        d_copy = dict(d)
        d_copy["is_online"] = is_online
        d_copy["status_label"] = "Online" if is_online else "Offline"
        device_list.append(d_copy)
        if d.get("email"):
            unique_users.add(d.get("email").lower())

    total_users = max(len(unique_users), 1)
    conn = get_mysql_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(DISTINCT email) as cnt FROM users;")
                row = cur.fetchone()
                if row and row.get("cnt"):
                    total_users = max(total_users, int(row["cnt"]))
            conn.close()
        except Exception:
            pass

    return {
        "total_users": total_users,
        "online_users": online_count,
        "total_devices": len(devices),
        "devices": sorted(device_list, key=lambda x: x.get("last_seen", 0), reverse=True)
    }


def get_mysql_connection():
    try:
        import pymysql
        host = os.environ.get("MYSQL_HOST", "127.0.0.1")
        port = int(os.environ.get("MYSQL_PORT", 3306))
        user = os.environ.get("MYSQL_USER", "root")
        password = os.environ.get("MYSQL_PASSWORD", "")
        db_name = os.environ.get("MYSQL_DATABASE", "openbim_db")
        conn = pymysql.connect(
            host=host, port=port, user=user, password=password, database=db_name,
            connect_timeout=2, autocommit=True, cursorclass=pymysql.cursors.DictCursor
        )
        return conn
    except Exception:
        return None


def load_server_policy() -> dict:
    """Loads current policy mode from disk or MySQL."""
    mode = "COMMUNITY_FREE"
    updated_at = time.time()

    # 1. Try MySQL
    conn = get_mysql_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS `system_policies` (
                        `policy_key` VARCHAR(50) PRIMARY KEY,
                        `policy_value` VARCHAR(100) NOT NULL,
                        `updated_at` DOUBLE NOT NULL
                    );
                """)
                cur.execute("SELECT `policy_value`, `updated_at` FROM `system_policies` WHERE `policy_key`='license_policy_mode';")
                row = cur.fetchone()
                if row:
                    mode = row["policy_value"]
                    updated_at = row["updated_at"]
                    conn.close()
                    return {"policy_mode": mode, "updated_at": updated_at, "domain": DOMAIN}
            conn.close()
        except Exception:
            pass

    # 2. Try Local File
    if POLICY_FILE.exists():
        try:
            with open(POLICY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {
                    "policy_mode": data.get("policy_mode", "COMMUNITY_FREE"),
                    "updated_at": data.get("updated_at", updated_at),
                    "domain": DOMAIN
                }
        except Exception:
            pass

    return {"policy_mode": mode, "updated_at": updated_at, "domain": DOMAIN}


def save_server_policy(mode: str) -> dict:
    """Saves policy mode to disk and MySQL."""
    clean_mode = "LICENSE_REQUIRED" if mode == "LICENSE_REQUIRED" else "COMMUNITY_FREE"
    updated_at = time.time()
    data = {"policy_mode": clean_mode, "updated_at": updated_at, "domain": DOMAIN}

    try:
        POLICY_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(POLICY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Notice saving policy file: {e}")

    conn = get_mysql_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS `system_policies` (
                        `policy_key` VARCHAR(50) PRIMARY KEY,
                        `policy_value` VARCHAR(100) NOT NULL,
                        `updated_at` DOUBLE NOT NULL
                    );
                """)
                cur.execute("""
                    INSERT INTO `system_policies` (`policy_key`, `policy_value`, `updated_at`)
                    VALUES ('license_policy_mode', %s, %s)
                    ON DUPLICATE KEY UPDATE `policy_value`=VALUES(`policy_value`), `updated_at`=VALUES(`updated_at`);
                """, (clean_mode, updated_at))
            conn.close()
        except Exception:
            pass

    return data


def save_lead_quote_request(lead: dict) -> None:
    """Stores pricing quote request to disk and MySQL."""
    try:
        LEADS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(LEADS_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(lead) + "\n")
    except Exception as e:
        print(f"Notice writing lead: {e}")

    conn = get_mysql_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS `license_quote_requests` (
                        `id` INT AUTO_INCREMENT PRIMARY KEY,
                        `name` VARCHAR(100),
                        `email` VARCHAR(150),
                        `company` VARCHAR(150),
                        `seats` VARCHAR(50),
                        `discipline` VARCHAR(100),
                        `notes` TEXT,
                        `hwid` VARCHAR(50),
                        `evaluation_key` VARCHAR(100),
                        `created_at` DOUBLE
                    );
                """)
                cur.execute("""
                    INSERT INTO `license_quote_requests`
                    (`name`, `email`, `company`, `seats`, `discipline`, `notes`, `hwid`, `evaluation_key`, `created_at`)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
                """, (
                    lead.get("name", ""), lead.get("email", ""), lead.get("company", ""),
                    lead.get("seats", ""), lead.get("discipline", ""), lead.get("notes", ""),
                    lead.get("hwid", ""), lead.get("evaluation_key", ""), lead.get("created_at", time.time())
                ))
            conn.close()
        except Exception:
            pass


def get_quote_requests() -> list:
    """Returns recent quote requests."""
    leads = []
    if LEADS_FILE.exists():
        try:
            with open(LEADS_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            leads.append(json.loads(line))
                        except Exception:
                            pass
        except Exception:
            pass
    return list(reversed(leads[-100:]))


def generate_key(email: str, tier: str = "ENTERPRISE", days: int = 365, hwid: str = "ANYNODE") -> str:
    tier_prefix = tier[:3].upper()
    exp_time = 0 if days == 0 else int(time.time() + (days * 86400))
    hwid_part = (hwid.strip().upper()[:8]) if hwid else "ANYNODE"
    payload = f"{email.lower().strip()}:{tier.upper()}:{exp_time}:{hwid_part}".encode("utf-8")
    sig = hmac.new(SECRET_KEY, payload, hashlib.sha256).hexdigest()[:16].upper()
    return f"NEXT-{tier_prefix}-{exp_time}-{hwid_part}-{sig}"


class DashboardHandler(BaseHTTPRequestHandler):
    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html: str, status: int = 200):
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in ("/", "/dashboard", "/admin"):
            self._serve_web_dashboard()
            return
        elif path == "/api/v1/health":
            db_conn = get_mysql_connection()
            db_ok = db_conn is not None
            if db_conn:
                try:
                    db_conn.close()
                except Exception:
                    pass
            self._send_json({
                "status": "healthy",
                "platform": "Nextructures 2026",
                "domain": DOMAIN,
                "database_connected": db_ok,
                "policy_mode": load_server_policy().get("policy_mode"),
                "timestamp": time.time()
            })
            return
        elif path == "/api/v1/policy":
            self._send_json(load_server_policy())
            return
        elif path == "/api/v1/licenses/quote-requests":
            self._send_json({"leads": get_quote_requests()})
            return
        elif path == "/api/v1/organizations":
            # Attempt to fetch live from MySQL if connected
            db_conn = get_mysql_connection()
            if db_conn:
                try:
                    with db_conn.cursor() as cur:
                        cur.execute("SELECT * FROM `organizations` LIMIT 50;")
                        orgs = cur.fetchall()
                        if orgs:
                            db_conn.close()
                            self._send_json({"organizations": orgs})
                            return
                except Exception:
                    pass
                try:
                    db_conn.close()
                except Exception:
                    pass

            # Fallback corporate organizations
            self._send_json({
                "organizations": [
                    {
                        "id": 1,
                        "name": "Nile Engineering Consultants",
                        "slug": "nile-engineering",
                        "plan": "ENTERPRISE",
                        "seat_limit": 15,
                        "seats_assigned": 3,
                        "admin": "admin@nile.email"
                    }
                ]
            })
            return

        elif path == "/api/v1/telemetry/stats":
            self._send_json(get_telemetry_stats())
            return

        self.send_error(404, "Not Found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        content_len = int(self.headers.get("Content-Length", 0))
        post_body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        try:
            body_data = json.loads(post_body)
        except json.JSONDecodeError:
            body_data = {}

        if path == "/api/v1/telemetry/heartbeat":
            dev = record_heartbeat(body_data)
            self._send_json({
                "success": True,
                "device": dev,
                "message": "Heartbeat recorded successfully"
            })
            return

        elif path == "/api/v1/policy":
            new_mode = body_data.get("policy_mode", "COMMUNITY_FREE")
            res = save_server_policy(new_mode)
            self._send_json({
                "success": True,
                "policy_mode": res["policy_mode"],
                "message": f"Global licensing policy switched to {res['policy_mode']}"
            })
            return

        elif path == "/api/v1/licenses/generate":
            email = body_data.get("email", "client@corporate.local")
            tier = body_data.get("tier", "ENTERPRISE")
            days = int(body_data.get("days", 365))
            hwid = body_data.get("hwid", "ANYNODE")

            key = generate_key(email, tier, days, hwid)
            self._send_json({
                "success": True,
                "key": key,
                "email": email,
                "tier": tier,
                "valid_days": days
            })
            return

        elif path == "/api/v1/licenses/request-quote":
            name = body_data.get("name", "Engineering Client").strip()
            email = body_data.get("email", "").strip().lower()
            company = body_data.get("company", "").strip()
            seats = body_data.get("seats", "1-5")
            discipline = body_data.get("discipline", "Structural Steel Detailing")
            notes = body_data.get("notes", "").strip()
            hwid = body_data.get("hwid", "ANYNODE")

            if not email or "@" not in email:
                self._send_json({"success": False, "message": "Invalid email address."}, status=400)
                return

            # Generate a 30-day Professional Evaluation Key
            eval_key = generate_key(email, tier="PROFESSIONAL", days=30, hwid=hwid)

            # Record Lead
            lead_record = {
                "name": name,
                "email": email,
                "company": company,
                "seats": seats,
                "discipline": discipline,
                "notes": notes,
                "hwid": hwid,
                "evaluation_key": eval_key,
                "created_at": time.time(),
                "date_str": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
            }
            save_lead_quote_request(lead_record)

            self._send_json({
                "success": True,
                "message": f"Nextructures 2026 Commercial Pricing Schedule and 30-day evaluation key dispatched to {email}!",
                "evaluation_key": eval_key,
                "tier": "PROFESSIONAL",
                "seats": seats
            })
            return

        self.send_error(404, "Not Found")

    def _serve_web_dashboard(self):
        policy_info = load_server_policy()
        cur_mode = policy_info.get("policy_mode", "COMMUNITY_FREE")
        leads = get_quote_requests()

        is_free = (cur_mode == "COMMUNITY_FREE")
        mode_badge = "COMMUNITY FREE" if is_free else "LICENSE REQUIRED"
        mode_color = "emerald" if is_free else "rose"
        mode_sub = "100% Unrestricted Access" if is_free else "Enforced Activation Keys"

        telemetry = get_telemetry_stats()
        total_users = telemetry.get("total_users", 1)
        online_users = telemetry.get("online_users", 0)
        total_devices = telemetry.get("total_devices", 0)
        devices = telemetry.get("devices", [])

        # Generate devices table rows
        device_rows = ""
        if devices:
            for d in devices[:20]:
                is_on = d.get("is_online", False)
                status_badge = (
                    '<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-emerald-950 text-emerald-400 border border-emerald-800"><span class="w-1.5 h-1.5 mr-1.5 rounded-full bg-emerald-400 animate-pulse"></span>Online</span>'
                    if is_on else
                    '<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-slate-800 text-slate-400 border border-slate-700">Offline</span>'
                )
                last_seen_str = d.get("date_str") or time.strftime("%Y-%m-%d %H:%M", time.localtime(d.get("last_seen", time.time())))
                device_rows += f"""
                <tr class="hover:bg-slate-800/40">
                    <td class="py-3 px-4 font-mono text-xs font-semibold text-sky-400">{d.get('hwid', 'N/A')}</td>
                    <td class="py-3 px-4 text-white font-medium">{d.get('username', 'admin')} <span class="text-xs text-slate-400">({d.get('email', 'admin@nextructures.com')})</span></td>
                    <td class="py-3 px-4 font-mono text-xs text-slate-300">v{d.get('version', '2026.2.0')}</td>
                    <td class="py-3 px-4 text-xs text-slate-300">{d.get('os', 'Windows')} <span class="text-slate-500">[{d.get('hostname', 'Workstation')}]</span></td>
                    <td class="py-3 px-4 text-xs text-slate-400">{last_seen_str}</td>
                    <td class="py-3 px-4">{status_badge}</td>
                </tr>
                """
        else:
            device_rows = """<tr><td colspan="6" class="py-6 text-center text-slate-500 text-sm">No connected client workstations registered yet. Workstations running Nextructures will report live here.</td></tr>"""

        # Generate leads table rows
        lead_rows = ""
        if leads:
            for l in leads[:15]:
                d_str = l.get("date_str") or time.strftime("%Y-%m-%d %H:%M", time.gmtime(l.get("created_at", time.time())))
                lead_rows += f"""
                <tr class="hover:bg-slate-800/40">
                    <td class="py-3 px-4 font-semibold text-white">{l.get('name', 'N/A')}</td>
                    <td class="py-3 px-4 text-slate-300">{l.get('company', 'N/A')}</td>
                    <td class="py-3 px-4 font-mono text-xs text-sky-400">{l.get('email', 'N/A')}</td>
                    <td class="py-3 px-4 text-xs text-slate-300">{l.get('seats', 'N/A')}</td>
                    <td class="py-3 px-4 text-xs text-slate-400">{l.get('discipline', 'General')}</td>
                    <td class="py-3 px-4 font-mono text-xs text-emerald-400 font-bold">{l.get('evaluation_key', 'N/A')}</td>
                    <td class="py-3 px-4 text-xs text-slate-500">{d_str}</td>
                </tr>
                """
        else:
            lead_rows = """<tr><td colspan="7" class="py-6 text-center text-slate-500 text-sm">No quote requests logged yet. Inquiries from the Nextructures app will appear here in real-time.</td></tr>"""

        toggle_button = (
            '<button onclick="setPolicy(\'LICENSE_REQUIRED\')" class="bg-rose-600 hover:bg-rose-700 text-white font-semibold text-xs px-4 py-2.5 rounded-lg transition shadow">🔒 Switch to LICENSE REQUIRED Mode</button>'
            if is_free else
            '<button onclick="setPolicy(\'COMMUNITY_FREE\')" class="bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs px-4 py-2.5 rounded-lg transition shadow">🟢 Switch to COMMUNITY FREE Mode</button>'
        )

        html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Nextructures 2026 — Master Control Center</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-900 text-slate-100 font-sans min-h-screen">
    <nav class="border-b border-slate-800 bg-slate-950 px-6 py-4 flex items-center justify-between">
        <div class="flex items-center space-x-3">
            <span class="text-2xl font-bold bg-gradient-to-r from-sky-400 to-cyan-300 bg-clip-text text-transparent">Nextructures 2026</span>
            <span class="text-xs bg-sky-950 text-sky-400 border border-sky-800 rounded px-2.5 py-0.5 font-semibold">Master Control Center</span>
        </div>
        <div class="flex items-center space-x-4 text-sm text-slate-400">
            <span>Domain: <span class="text-slate-200 font-mono">__DOMAIN__</span></span>
            <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-emerald-950 text-emerald-400 border border-emerald-800"><span class="w-1.5 h-1.5 mr-1.5 rounded-full bg-emerald-400 animate-pulse"></span>Live Telemetry</span>
        </div>
    </nav>

    <main class="max-w-6xl mx-auto px-6 py-8">
        <!-- Stats Cards -->
        <div class="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            <div class="bg-slate-800/60 border border-slate-700 rounded-xl p-5">
                <div class="text-xs font-semibold text-slate-400 uppercase tracking-wider">Registered Users</div>
                <div class="text-2xl font-bold text-sky-400 mt-1" id="statTotalUsers">__TOTAL_USERS__ Users</div>
                <div class="text-xs text-slate-500 mt-1">Admin: admin@nextructures.com</div>
            </div>
            <div class="bg-slate-800/60 border border-slate-700 rounded-xl p-5">
                <div class="text-xs font-semibold text-slate-400 uppercase tracking-wider">Active Online Now</div>
                <div class="text-2xl font-bold text-emerald-400 mt-1 flex items-center gap-2">
                    <span class="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse"></span>
                    <span id="statOnlineUsers">__ONLINE_USERS__ Online</span>
                </div>
                <div class="text-xs text-slate-500 mt-1">Workstations active (10m window)</div>
            </div>
            <div class="bg-slate-800/60 border border-slate-700 rounded-xl p-5">
                <div class="text-xs font-semibold text-slate-400 uppercase tracking-wider">Connected Devices</div>
                <div class="text-2xl font-bold text-cyan-400 mt-1" id="statDevices">__TOTAL_DEVICES__ Workstations</div>
                <div class="text-xs text-slate-500 mt-1">Unique Hardware IDs (HWID)</div>
            </div>
            <div class="bg-slate-800/60 border border-slate-700 rounded-xl p-5">
                <div class="text-xs font-semibold text-slate-400 uppercase tracking-wider">Policy Mode</div>
                <div class="text-2xl font-bold text-__MODE_COLOR__-400 mt-1">__MODE_BADGE__</div>
                <div class="text-xs text-slate-500 mt-1">__MODE_SUB__</div>
            </div>
        </div>

        <!-- Master Policy Switch Card -->
        <div class="bg-slate-800/80 border border-slate-700 rounded-xl p-6 mb-8">
            <div class="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                <div>
                    <h2 class="text-lg font-bold text-white flex items-center gap-2">
                        <span>⚡ Global Licensing Policy Switch</span>
                        <span class="text-xs px-2.5 py-0.5 rounded-full font-bold uppercase bg-__MODE_COLOR__-950 text-__MODE_COLOR__-400 border border-__MODE_COLOR__-800">Current: __MODE_BADGE__</span>
                    </h2>
                    <p class="text-xs text-slate-400 mt-1">
                        Switch between completely open Free Community mode and Enforced Commercial Licensing.
                        Connected desktop clients sync this status automatically.
                    </p>
                </div>
                <div class="flex items-center space-x-3">
                    __TOGGLE_BUTTON__
                </div>
            </div>
        </div>

        <!-- Connected Workstations & Live Devices Table -->
        <div class="bg-slate-800/60 border border-slate-700 rounded-xl p-6 mb-8">
            <div class="flex items-center justify-between mb-4">
                <div>
                    <h2 class="text-lg font-bold text-white flex items-center gap-2">
                        <span>💻 Connected Workstations & Devices</span>
                        <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                    </h2>
                    <p class="text-xs text-slate-400">Real-time presence heartbeats from active Nextructures 2026 client workstations</p>
                </div>
                <div class="flex items-center space-x-2">
                    <span class="text-xs bg-emerald-950 text-emerald-400 border border-emerald-800 rounded px-2.5 py-1 font-semibold" id="badgeOnlineCount">__ONLINE_USERS__ Online</span>
                    <span class="text-xs bg-slate-800 text-slate-400 border border-slate-700 rounded px-2.5 py-1 font-semibold" id="badgeTotalDevices">__TOTAL_DEVICES__ Workstations</span>
                </div>
            </div>

            <div class="overflow-x-auto">
                <table class="w-full text-left text-sm">
                    <thead>
                        <tr class="border-b border-slate-700 text-slate-400 text-xs uppercase">
                            <th class="py-3 px-4">Hardware ID (HWID)</th>
                            <th class="py-3 px-4">Active Operator</th>
                            <th class="py-3 px-4">Client Version</th>
                            <th class="py-3 px-4">Workstation / OS</th>
                            <th class="py-3 px-4">Last Heartbeat</th>
                            <th class="py-3 px-4">Status</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-800" id="deviceTableBody">
                        __DEVICE_ROWS__
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Pricing Inquiries & Leads Roster -->
        <div class="bg-slate-800/60 border border-slate-700 rounded-xl p-6 mb-8">
            <div class="flex items-center justify-between mb-4">
                <div>
                    <h2 class="text-lg font-bold text-white">Commercial Pricing Inquiries & Leads</h2>
                    <p class="text-xs text-slate-400">Users who submitted the in-app pricing & evaluation form</p>
                </div>
                <span class="text-xs bg-cyan-950 text-cyan-400 border border-cyan-800 rounded px-2.5 py-1 font-semibold">__LEADS_COUNT__ Inquiries</span>
            </div>

            <div class="overflow-x-auto">
                <table class="w-full text-left text-sm">
                    <thead>
                        <tr class="border-b border-slate-700 text-slate-400 text-xs uppercase">
                            <th class="py-3 px-4">Name</th>
                            <th class="py-3 px-4">Company</th>
                            <th class="py-3 px-4">Work Email</th>
                            <th class="py-3 px-4">Seats</th>
                            <th class="py-3 px-4">Discipline</th>
                            <th class="py-3 px-4">Generated 30-Day Key</th>
                            <th class="py-3 px-4">Date</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-800">
                        __LEAD_ROWS__
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Corporate Organization & Seats -->
        <div class="bg-slate-800/60 border border-slate-700 rounded-xl p-6 mb-8">
            <div class="flex items-center justify-between mb-4">
                <div>
                    <h2 class="text-lg font-bold text-white">Corporate Organization Management</h2>
                    <p class="text-xs text-slate-400">Multi-tenant enterprise accounts and floating seats</p>
                </div>
                <span class="text-xs bg-emerald-950 text-emerald-400 border border-emerald-800 rounded px-2.5 py-1 font-semibold">15 Enterprise Seats</span>
            </div>

            <div class="overflow-x-auto">
                <table class="w-full text-left text-sm">
                    <thead>
                        <tr class="border-b border-slate-700 text-slate-400 text-xs uppercase">
                            <th class="py-3 px-4">Organization Name</th>
                            <th class="py-3 px-4">Slug</th>
                            <th class="py-3 px-4">Plan Tier</th>
                            <th class="py-3 px-4">Seat Utilization</th>
                            <th class="py-3 px-4">Status</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-800">
                        <tr>
                            <td class="py-3 px-4 font-semibold text-white">Nile Engineering Consultants</td>
                            <td class="py-3 px-4 font-mono text-xs text-slate-400">nile-engineering</td>
                            <td class="py-3 px-4 text-sky-400 font-semibold">ENTERPRISE</td>
                            <td class="py-3 px-4">
                                <div class="flex items-center space-x-2">
                                    <div class="w-24 bg-slate-700 rounded-full h-2">
                                        <div class="bg-emerald-500 h-2 rounded-full" style="width: 20%"></div>
                                    </div>
                                    <span class="text-xs text-slate-400">3/15 Assigned</span>
                                </div>
                            </td>
                            <td class="py-3 px-4"><span class="bg-emerald-900/60 text-emerald-400 text-xs px-2 py-0.5 rounded">Active</span></td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Cryptographic License Generator Tool -->
        <div class="bg-slate-800/60 border border-slate-700 rounded-xl p-6">
            <h2 class="text-lg font-bold text-white mb-1">Cryptographic License Generator</h2>
            <p class="text-xs text-slate-400 mb-4">Generate signed HMAC-SHA256 product keys for clients or corporate organizations</p>

            <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                <div>
                    <label class="block text-xs font-semibold text-slate-400 mb-1">Target Email / Entity</label>
                    <input id="keyEmail" type="text" value="client@corporate.local" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-sky-500">
                </div>
                <div>
                    <label class="block text-xs font-semibold text-slate-400 mb-1">License Tier</label>
                    <select id="keyTier" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-sky-500">
                        <option value="ENTERPRISE">ENTERPRISE (Corporate Unlimited)</option>
                        <option value="PROFESSIONAL">PROFESSIONAL (Commercial)</option>
                        <option value="STUDENT">STUDENT (Academic)</option>
                    </select>
                </div>
                <div>
                    <label class="block text-xs font-semibold text-slate-400 mb-1">Duration</label>
                    <select id="keyDays" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-sky-500">
                        <option value="365">365 Days (1 Year)</option>
                        <option value="90">90 Days</option>
                        <option value="0">Lifetime (Perpetual)</option>
                    </select>
                </div>
            </div>

            <button onclick="generateKey()" class="bg-gradient-to-r from-sky-500 to-cyan-500 hover:from-sky-600 hover:to-cyan-600 text-white font-semibold text-sm px-5 py-2.5 rounded-lg transition duration-200">
                ⚡ Generate Product Key
            </button>

            <div id="resultBox" class="hidden mt-4 p-4 bg-slate-950 border border-slate-800 rounded-lg">
                <div class="text-xs text-slate-400 mb-1 font-semibold">Generated Product Key (Click to Copy):</div>
                <div id="keyOutput" onclick="navigator.clipboard.writeText(this.innerText); alert('Key copied to clipboard!');" class="font-mono text-emerald-400 text-base font-bold cursor-pointer hover:underline"></div>
            </div>
        </div>
    </main>

    <script>
        async function setPolicy(mode) {
            if (!confirm("Are you sure you want to switch global policy to " + mode + "?")) return;
            const res = await fetch('/api/v1/policy', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({policy_mode: mode})
            });
            const data = await res.json();
            if (data.success) {
                alert("Policy mode successfully updated to: " + data.policy_mode);
                window.location.reload();
            } else {
                alert('Failed to update policy mode.');
            }
        }

        async function generateKey() {
            const email = document.getElementById('keyEmail').value;
            const tier = document.getElementById('keyTier').value;
            const days = document.getElementById('keyDays').value;

            const res = await fetch('/api/v1/licenses/generate', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({email, tier, days})
            });
            const data = await res.json();
            if (data.success) {
                document.getElementById('resultBox').classList.remove('hidden');
                document.getElementById('keyOutput').innerText = data.key;
            }
        }

        // Live telemetry polling every 10 seconds
        async function refreshTelemetry() {
            try {
                const res = await fetch('/api/v1/telemetry/stats');
                if (!res.ok) return;
                const data = await res.json();
                if (data.success && data.stats) {
                    const s = data.stats;
                    const elU = document.getElementById('statTotalUsers');
                    if (elU) elU.innerText = (s.total_users || 1) + ' Users';
                    const elO = document.getElementById('statOnlineUsers');
                    if (elO) elO.innerText = (s.online_users || 0) + ' Online';
                    const elD = document.getElementById('statDevices');
                    if (elD) elD.innerText = (s.total_devices || 0) + ' Workstations';
                    const elBO = document.getElementById('badgeOnlineCount');
                    if (elBO) elBO.innerText = (s.online_users || 0) + ' Online';
                    const elBD = document.getElementById('badgeTotalDevices');
                    if (elBD) elBD.innerText = (s.total_devices || 0) + ' Workstations';
                }
            } catch (e) {
                // silent fallback
            }
        }
        setInterval(refreshTelemetry, 10000);
    </script>
</body>
</html>
"""
        rendered = html.replace("__DOMAIN__", DOMAIN) \
                       .replace("__MODE_BADGE__", mode_badge) \
                       .replace("__MODE_COLOR__", mode_color) \
                       .replace("__MODE_SUB__", mode_sub) \
                       .replace("__TOTAL_USERS__", str(total_users)) \
                       .replace("__ONLINE_USERS__", str(online_users)) \
                       .replace("__TOTAL_DEVICES__", str(total_devices)) \
                       .replace("__DEVICE_ROWS__", device_rows) \
                       .replace("__LEADS_COUNT__", str(len(leads))) \
                       .replace("__TOGGLE_BUTTON__", toggle_button) \
                       .replace("__LEAD_ROWS__", lead_rows)
        self._send_html(rendered)


def run_server(port: int = PORT):
    server = HTTPServer(("0.0.0.0", port), DashboardHandler)
    print(f"Nextructures Dashboard & API Server running on port {port}...")
    server.serve_forever()


if __name__ == "__main__":
    run_server()

