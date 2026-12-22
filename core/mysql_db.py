"""
mysql_db.py

Production-Grade MySQL Database Manager for OpenBIM Engine.
Connects to an optional user-configured MySQL server (via environment variables
or DATABASE_URL / MYSQL_URL), creates `openbim_db` schema, and persists
structural BIM objects, assemblies, materials, connections, and transaction logs.
The desktop application runs fully offline/local-first on SQLite by default.
"""

from __future__ import annotations
import os
import json
import logging
from typing import List, Dict, Any, Optional

try:
    import pymysql
    PYMYSQL_AVAILABLE = True
except ImportError:
    PYMYSQL_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("OpenBIM_MySQL")

DEFAULT_SERVER_IP = "127.0.0.1"
DEFAULT_DB_USER = "root"
DEFAULT_DB_PASS = ""
DEFAULT_DB_NAME = "openbim_db"
DEFAULT_DB_PORT = 3306


def parse_mysql_url(url: str) -> Dict[str, Any]:
    """Parses a MySQL connection URL (e.g. mysql://user:password@localhost:3306/openbim_db)."""
    if not url or not url.startswith("mysql://"):
        return {}
    raw = url[len("mysql://"):]
    if "@" in raw:
        user_pass, host_db = raw.split("@", 1)
    else:
        user_pass, host_db = raw, ""

    user, password = None, None
    if ":" in user_pass:
        user, password = user_pass.split(":", 1)
    elif user_pass:
        user = user_pass

    host, port, db = None, None, None
    if host_db:
        if "/" in host_db:
            host_port, db = host_db.split("/", 1)
        else:
            host_port = host_db
        if ":" in host_port:
            host, port_str = host_port.split(":", 1)
            try:
                port = int(port_str)
            except ValueError:
                port = DEFAULT_DB_PORT
        else:
            host = host_port

    result = {}
    if user:
        result["user"] = user
    if password:
        result["password"] = password
    if host:
        result["host"] = host
    if port:
        result["port"] = port
    if db:
        result["db_name"] = db
    return result


class MySQLDatabaseManager:
    """
    Optional MySQL Database Manager for OpenBIM Structural Engine.
    Configure via environment variables (MYSQL_HOST, MYSQL_PORT, MYSQL_USER,
    MYSQL_PASSWORD, MYSQL_DATABASE) or DATABASE_URL.
    """
    def __init__(self, host: Optional[str] = None, port: Optional[int] = None,
                 user: Optional[str] = None, password: Optional[str] = None,
                 db_name: Optional[str] = None, connection_url: Optional[str] = None,
                 auto_connect: bool = True):
        # 1. Parse connection URL if provided or from environment
        url = connection_url or os.environ.get("DATABASE_URL") or os.environ.get("MYSQL_URL")
        url_cfg = parse_mysql_url(url) if url else {}

        # 2. Resolve credentials with priority: explicit args > URL > env vars > defaults
        self.user = user or url_cfg.get("user") or os.environ.get("NEXTRUCTURES_DB_USER") or os.environ.get("MYSQL_USER") or DEFAULT_DB_USER
        self.password = password or url_cfg.get("password") or os.environ.get("NEXTRUCTURES_DB_PASS") or os.environ.get("MYSQL_PASSWORD") or DEFAULT_DB_PASS
        self.port = port or url_cfg.get("port") or int(os.environ.get("NEXTRUCTURES_DB_PORT") or os.environ.get("MYSQL_PORT") or DEFAULT_DB_PORT)
        self.db_name = db_name or url_cfg.get("db_name") or os.environ.get("NEXTRUCTURES_DB_NAME") or os.environ.get("MYSQL_DATABASE") or DEFAULT_DB_NAME

        # If host is not explicitly specified, prioritize env var, then URL, else default to server IP
        self.host = host or url_cfg.get("host") or os.environ.get("NEXTRUCTURES_DB_HOST") or os.environ.get("MYSQL_HOST") or DEFAULT_SERVER_IP
        self._explicit_host = host is not None

        self.is_connected: bool = False
        self.connection = None

        if auto_connect:
            self.initialize_database()

    def initialize_database(self) -> bool:
        """Connects to MySQL server and initializes database schema."""
        if not PYMYSQL_AVAILABLE:
            logger.warning("PyMySQL library not available.")
            return False

        # Attempt primary connection
        if self._attempt_connect(self.host):
            return True

        # Only try localhost fallback if explicitly running in local dev mode or explicitly set
        if os.environ.get("NEXTRUCTURES_DEV_MODE") == "1" and not self._explicit_host and self.host not in ("localhost", "127.0.0.1"):
            if self._attempt_connect("localhost"):
                self.host = "localhost"
                return True

        self.is_connected = False
        return False

    def _attempt_connect(self, target_host: str) -> bool:
        try:
            # 1. Connect without DB to create database schema if missing
            conn = pymysql.connect(
                host=target_host,
                port=self.port,
                user=self.user,
                password=self.password,
                connect_timeout=1,
                autocommit=True
            )
            with conn.cursor() as cursor:
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{self.db_name}` CHARACTER SET utf8mb4;")
            conn.close()

            # 2. Connect to database
            self.connection = pymysql.connect(
                host=target_host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.db_name,
                connect_timeout=1,
                autocommit=True,
                cursorclass=pymysql.cursors.DictCursor
            )
            self.is_connected = True
            logger.info(f"Connected to MySQL database [{self.db_name}] at {target_host}:{self.port}")
            self.create_tables()
            return True
        except Exception as err:
            logger.debug(f"MySQL direct connection inactive ({target_host}:{self.port}): {err}")
            return False

    def close(self) -> None:
        """Closes the MySQL connection cleanly."""
        if self.connection:
            try:
                self.connection.close()
            except Exception:
                pass
            self.connection = None
        self.is_connected = False

    def create_tables(self) -> None:
        """Creates openbim_db table schema."""
        if not self.is_connected or not self.connection:
            return

        with self.connection.cursor() as cursor:
            # Elements Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS `elements` (
                    `id` INT PRIMARY KEY AUTO_INCREMENT,
                    `element_id` INT NOT NULL UNIQUE,
                    `name` VARCHAR(100) NOT NULL,
                    `type` VARCHAR(50) NOT NULL,
                    `profile` VARCHAR(100) NOT NULL,
                    `material` VARCHAR(50) NOT NULL,
                    `class` VARCHAR(20) DEFAULT '1',
                    `cx` DOUBLE NOT NULL,
                    `cy` DOUBLE NOT NULL,
                    `cz` DOUBLE NOT NULL,
                    `dx` DOUBLE NOT NULL,
                    `dy` DOUBLE NOT NULL,
                    `dz` DOUBLE NOT NULL,
                    `fill_color` VARCHAR(20),
                    `border_color` VARCHAR(20),
                    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                );
            """)

            # Multi-User Transactions Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS `transactions` (
                    `id` INT PRIMARY KEY AUTO_INCREMENT,
                    `tx_id` VARCHAR(50) NOT NULL UNIQUE,
                    `action` VARCHAR(20) NOT NULL,
                    `element_id` INT NOT NULL,
                    `element_type` VARCHAR(50) NOT NULL,
                    `author` VARCHAR(100) NOT NULL,
                    `data_json` TEXT NOT NULL,
                    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

    def save_element(self, element: Dict[str, Any]) -> bool:
        """Inserts or updates a structural element in MySQL."""
        if not self.is_connected or not self.connection:
            return False

        try:
            with self.connection.cursor() as cursor:
                sql = """
                    INSERT INTO `elements` 
                    (`element_id`, `name`, `type`, `profile`, `material`, `class`, `cx`, `cy`, `cz`, `dx`, `dy`, `dz`, `fill_color`, `border_color`)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                    `name`=VALUES(`name`), `type`=VALUES(`type`), `profile`=VALUES(`profile`),
                    `material`=VALUES(`material`), `class`=VALUES(`class`),
                    `cx`=VALUES(`cx`), `cy`=VALUES(`cy`), `cz`=VALUES(`cz`),
                    `dx`=VALUES(`dx`), `dy`=VALUES(`dy`), `dz`=VALUES(`dz`);
                """
                fill_str = element["fill"].name() if hasattr(element.get("fill"), "name") else str(element.get("fill"))
                border_str = element["border"].name() if hasattr(element.get("border"), "name") else str(element.get("border"))

                cursor.execute(sql, (
                    element["id"], element["name"], element["type"], element["profile"], element["material"],
                    element.get("class", "1"), element["cx"], element["cy"], element["cz"],
                    element["dx"], element["dy"], element["dz"], fill_str, border_str
                ))
            return True
        except Exception as err:
            logger.error(f"Failed to save element to MySQL: {err}")
            return False

    def load_all_elements(self) -> List[Dict[str, Any]]:
        """Loads all stored elements from MySQL database."""
        if not self.is_connected or not self.connection:
            return []

        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT * FROM `elements`;")
                return cursor.fetchall()
        except Exception as err:
            logger.error(f"Failed to load elements from MySQL: {err}")
            return []

    def record_transaction(self, tx_id: str, action: str, element_id: int, element_type: str,
                           author: str, data: Dict[str, Any]) -> bool:
        """Records a multi-user WAL transaction to MySQL."""
        if not self.is_connected or not self.connection:
            return False

        try:
            with self.connection.cursor() as cursor:
                sql = """
                    INSERT INTO `transactions` (`tx_id`, `action`, `element_id`, `element_type`, `author`, `data_json`)
                    VALUES (%s, %s, %s, %s, %s, %s);
                """
                cursor.execute(sql, (tx_id, action, element_id, element_type, author, json.dumps(data)))
            return True
        except Exception as err:
            logger.error(f"Failed to record transaction in MySQL: {err}")
            return False
