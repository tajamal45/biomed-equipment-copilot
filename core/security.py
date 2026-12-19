"""Password hashing (PBKDF2 stdlib), upload validation, role checks."""
from __future__ import annotations
import hashlib, hmac, os, re
from core.config import MAX_UPLOAD_MB

# action -> roles allowed
PERMISSIONS = {
    "manage_users": {"Administrator"},
    "manage_settings": {"Administrator"},
    "manage_equipment": {"Administrator", "Biomedical Engineer"},
    "manage_manuals": {"Administrator", "Biomedical Engineer"},
    "use_assistant": {"Administrator", "Biomedical Engineer", "Technician"},
    "create_ticket": {"Administrator", "Biomedical Engineer", "Technician"},
    "update_ticket": {"Administrator", "Biomedical Engineer", "Technician"},
    "manage_pm": {"Administrator", "Biomedical Engineer"},
    "complete_pm": {"Administrator", "Biomedical Engineer", "Technician"},
    "manage_parts": {"Administrator", "Biomedical Engineer"},
    "view_reports": {"Administrator", "Biomedical Engineer", "Technician"},
}


def can(role: str, action: str) -> bool:
    return role in PERMISSIONS.get(action, set())


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240_000)
    return f"pbkdf2_sha256$240000${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt_hex, hash_hex = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iters))
        return hmac.compare_digest(dk.hex(), hash_hex)
    except Exception:
        return False


def validate_pdf(filename: str, data: bytes) -> str | None:
    """Return an error string, or None if valid. Checks ext, magic bytes and size."""
    if not filename.lower().endswith(".pdf"):
        return "Only PDF files are accepted."
    if len(data) == 0:
        return "File is empty."
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        return f"File exceeds the {MAX_UPLOAD_MB} MB limit."
    if not data[:5].startswith(b"%PDF"):
        return "File content is not a valid PDF (magic bytes missing)."
    return None


def safe_filename(name: str) -> str:
    name = os.path.basename(name)
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)[:120] or "manual.pdf"


def normalize_model(value: str) -> str:
    """Exact-model matching key: case/space/punctuation-insensitive, never fuzzy.
    'X-100' == 'x100', but 'X100' != 'X1000'."""
    return re.sub(r"[^a-z0-9]", "", (value or "").lower())
