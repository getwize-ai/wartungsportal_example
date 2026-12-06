import pytest

from .conftest import add_order, add_user, login


@pytest.mark.req("KONF.12.10")
def test_session_cookie_is_secure_httponly_samesite_strict(client):
    add_user("Werk Nord", "planer")
    cookie = login(client, "Werk Nord", "planer").headers["set-cookie"].lower()
    assert "secure" in cookie
    assert "httponly" in cookie
    assert "samesite=strict" in cookie


@pytest.mark.req("KONF.12.1.10")
def test_security_headers_on_every_response(client):
    headers = client.post("/login", data={"tenant": "x", "username": "x", "password": "x"}).headers
    assert headers["strict-transport-security"].startswith("max-age=31536000")
    assert "default-src 'self'" in headers["content-security-policy"]
    assert headers["x-frame-options"] == "DENY"
    assert headers["x-content-type-options"] == "nosniff"


@pytest.mark.req("KONF.6.6.1")
def test_a_tenant_sees_only_its_own_orders(client):
    add_user("Werk Nord", "planer")
    add_user("Werk Süd", "planer")
    add_order("Werk Nord", "Pumpe P1 prüfen")
    add_order("Werk Süd", "Kran K2 schmieren")
    login(client, "Werk Süd", "planer")
    assert [o["title"] for o in client.get("/orders").json()] == ["Kran K2 schmieren"]
