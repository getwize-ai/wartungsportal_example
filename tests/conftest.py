"""Fixtures, and the Grundschutz++ tags for the test report.

A test declares the controls it gives evidence for with ``@pytest.mark.req(...)``.
This writes them into the JUnit report as the ``requirements`` property, which
Spectator reads to link test results to requirements.
"""

import pyotp
import pytest
from fastapi.testclient import TestClient

from wartungsportal import config, db, scanner, security
from wartungsportal.app import app

PASSWORD = "richtig-langes-passwort"


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "req(*ids): Grundschutz++ controls the test gives evidence for")


@pytest.fixture(autouse=True)
def _requirement_property(request: pytest.FixtureRequest, record_property) -> None:
    ids = [i for marker in request.node.iter_markers("req") for i in marker.args]
    if ids:
        record_property("requirements", ",".join(ids))


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "portal.db"))
    monkeypatch.setattr(config, "UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setattr(scanner, "is_clean", lambda data: b"EICAR" not in data)


def add_user(tenant: str, username: str, role: str = "planner", totp_secret: str | None = None) -> None:
    with db.connect() as con:
        con.execute(
            "INSERT OR IGNORE INTO tenants (name, mfa_required) VALUES (?, ?)",
            (tenant, int(config.MFA_REQUIRED_BY_DEFAULT)),
        )
        tenant_id = con.execute("SELECT id FROM tenants WHERE name = ?", (tenant,)).fetchone()["id"]
        con.execute(
            "INSERT INTO users (tenant_id, username, password_hash, role, totp_secret) VALUES (?, ?, ?, ?, ?)",
            (tenant_id, username, security.hash_password(PASSWORD), role, totp_secret),
        )


def add_order(tenant: str, title: str) -> int:
    with db.connect() as con:
        tenant_id = con.execute("SELECT id FROM tenants WHERE name = ?", (tenant,)).fetchone()["id"]
        return con.execute("INSERT INTO orders (tenant_id, title) VALUES (?, ?)", (tenant_id, title)).lastrowid


@pytest.fixture
def client() -> TestClient:
    # https: the session cookie is Secure and is not sent back over http.
    return TestClient(app, base_url="https://testserver")


def login(client: TestClient, tenant: str, username: str, password: str = PASSWORD, **extra):
    return client.post("/login", data={"tenant": tenant, "username": username, "password": password, **extra})


@pytest.fixture
def totp_secret() -> str:
    return pyotp.random_base32()
