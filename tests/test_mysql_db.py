import pytest
from core.mysql_db import MySQLDatabaseManager, PYMYSQL_AVAILABLE


def test_mysql_db_initialization():
    assert PYMYSQL_AVAILABLE is True
    # Initialize offline without attempting any remote connection
    db = MySQLDatabaseManager(
        host="127.0.0.1",
        port=3306,
        user="test_user",
        password="test_password_placeholder",
        db_name="openbim_db",
        auto_connect=False,
    )
    assert db.user == "test_user"
    assert db.db_name == "openbim_db"
    db.close()


def test_mysql_schema_methods():
    db = MySQLDatabaseManager(
        host="127.0.0.1",
        port=3306,
        user="test_user",
        password="test_password_placeholder",
        db_name="openbim_db",
        auto_connect=False,
    )
    if db.is_connected:
        elem = {
            "id": 99,
            "name": "TEST_COLUMN",
            "type": "COLUMN",
            "profile": "W14X82",
            "material": "A992",
            "class": "1",
            "cx": 0, "cy": 0, "cz": 0,
            "dx": 260, "dy": 260, "dz": 4000,
            "fill": "#0284c7",
            "border": "#0369a1",
        }
        assert db.save_element(elem) is True
        assert len(db.load_all_elements()) > 0
    db.close()


def test_mysql_url_parsing():
    from core.mysql_db import parse_mysql_url

    res = parse_mysql_url("mysql://appuser:examplepass")
    assert res["user"] == "appuser"
    assert res["password"] == "examplepass"

    res2 = parse_mysql_url("mysql://appuser:examplepass@db.example.local:3306/openbim_db")
    assert res2["user"] == "appuser"
    assert res2["password"] == "examplepass"
    assert res2["host"] == "db.example.local"
    assert res2["port"] == 3306
    assert res2["db_name"] == "openbim_db"

    db = MySQLDatabaseManager(
        connection_url="mysql://appuser:examplepass@db.example.local",
        auto_connect=False,
    )
    assert db.user == "appuser"
    assert db.password == "examplepass"
    assert db.host == "db.example.local"
    db.close()
