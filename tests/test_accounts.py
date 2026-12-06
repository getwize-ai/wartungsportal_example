import pyotp
import pytest

from wartungsportal import config, db
from wartungsportal.install import install

from .conftest import add_user, login


@pytest.mark.req("DEV.4.8")
def test_initial_password_is_random_and_must_be_changed(client):
    first = install("Werk Nord")
    assert first != install("Werk Süd")
    assert login(client, "Werk Nord", "admin", first).json() == {"must_change_password": True}
    assert client.get("/orders").status_code == 403
    assert client.post("/password", data={"new_password": "kurz"}).status_code == 422
    assert client.post("/password", data={"new_password": "ein-neues-langes-passwort"}).status_code == 200
    assert client.get("/orders").status_code == 200


@pytest.mark.req("DEV.3.4")
def test_passwords_are_stored_as_argon2id_hashes():
    install("Werk Nord")
    with db.connect() as con:
        stored = con.execute("SELECT password_hash FROM users").fetchone()["password_hash"]
    assert stored.startswith("$argon2id$")


def test_account_locked_after_five_failed_logins(client):
    add_user("Werk Nord", "planer")
    for _ in range(config.MAX_FAILED_LOGINS):
        assert login(client, "Werk Nord", "planer", "falsch").status_code == 401
    assert login(client, "Werk Nord", "planer").status_code == 423


@pytest.mark.req("DEV.4.9")
def test_second_factor_off_by_default_and_enforced_once_on(client, totp_secret):
    add_user("Werk Nord", "admin", role="admin", totp_secret=totp_secret)
    assert login(client, "Werk Nord", "admin").status_code == 200
    assert client.put("/tenant/security", data={"mfa_required": "true"}).status_code == 200
    assert login(client, "Werk Nord", "admin").status_code == 401
    code = pyotp.TOTP(totp_secret).now()
    assert login(client, "Werk Nord", "admin", totp=code).status_code == 200
