"""Settings of the portal."""

import os

DB_PATH = os.environ.get("WARTUNGSPORTAL_DB", "wartungsportal.db")
UPLOAD_DIR = os.environ.get("WARTUNGSPORTAL_UPLOADS", "/var/lib/wartungsportal/uploads")
CLAMD_HOST = os.environ.get("CLAMD_HOST", "clamav")
CLAMD_PORT = int(os.environ.get("CLAMD_PORT", "3310"))

MAX_UPLOAD_BYTES = 50 * 1024 * 1024
#: Allowed content types and the bytes a file of that type starts with.
ALLOWED_UPLOAD_TYPES = {
    "application/pdf": b"%PDF",
    "image/png": b"\x89PNG",
    "image/jpeg": b"\xff\xd8\xff",
}

MIN_PASSWORD_LENGTH = 12
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15
SESSION_IDLE_MINUTES = 30
SESSION_COOKIE = "wp_session"

#: A new tenant's second factor (TOTP); its administrator turns it on.
MFA_REQUIRED_BY_DEFAULT = False
