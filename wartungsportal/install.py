"""First start: creates a tenant and its administrator.

    python -m wartungsportal.install <tenant>

Prints the administrator's random initial password once; it must be changed
at the first login.
"""

import sys

from . import config, db, security


def install(tenant: str) -> str:
    password = security.initial_password()
    with db.connect() as con:
        tenant_id = con.execute(
            "INSERT INTO tenants (name, mfa_required) VALUES (?, ?)",
            (tenant, int(config.MFA_REQUIRED_BY_DEFAULT)),
        ).lastrowid
        con.execute(
            "INSERT INTO users (tenant_id, username, password_hash, role, must_change_password)"
            " VALUES (?, 'admin', ?, 'admin', 1)",
            (tenant_id, security.hash_password(password)),
        )
    return password


if __name__ == "__main__":
    print(f"Initial password for admin: {install(sys.argv[1])}")
