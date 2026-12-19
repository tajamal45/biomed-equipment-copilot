"""Central configuration. Secrets come from env vars or Streamlit secrets only."""
from __future__ import annotations
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
UPLOAD_DIR = DATA_DIR / "manuals"
DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

APP_NAME = "BioMed Equipment Copilot"
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "25"))
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'biomed.db'}")
DEFAULT_GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
DEFAULT_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

DISCLAIMER = (
    "Information-retrieval and workflow-support prototype for trained biomedical "
    "engineering personnel. Not a medical device, clinical decision-support system, "
    "or repair authorization system. Always verify against the current manufacturer "
    "manual and hospital procedures before acting."
)
INSUFFICIENT = ("The available manufacturer documentation does not provide sufficient "
                "information to verify this answer.")

CATEGORIES = ["Patient monitors", "Ventilators", "Infusion pumps", "Defibrillators",
              "ECG machines", "Ultrasound systems", "X-ray systems",
              "Laboratory equipment", "Anesthesia machines", "Other"]
EQUIPMENT_STATUSES = ["In service", "Out of service", "Under maintenance", "Quarantined", "Retired"]
TICKET_STATUSES = ["Open", "Under Review", "In Progress", "Awaiting Parts", "Completed", "Closed"]
PRIORITIES = ["Low", "Medium", "High", "Critical"]
ROLES = ["Administrator", "Biomedical Engineer", "Technician"]
DOC_TYPES = ["Service manual", "User manual", "Maintenance manual", "Parts catalogue",
             "Inspection guide", "Other"]


def get_secret(name: str) -> str | None:
    """Env first, then Streamlit secrets. Never hardcode keys in source."""
    if os.getenv(name):
        return os.getenv(name)
    try:
        import streamlit as st
        val = st.secrets.get(name)  # type: ignore[attr-defined]
        return str(val) if val else None
    except Exception:
        return None


def resolve_api_key(user_key: str | None, secret_name: str) -> tuple[str | None, str]:
    """BYOK first: the signed-in user's own session key wins. A server secret is
    only an optional fallback for private deployments. Returns (key, source)
    where source is 'your key (BYOK)', 'server key', or 'no key'."""
    if user_key and user_key.strip():
        return user_key.strip(), "your key (BYOK)"
    server = get_secret(secret_name)
    if server:
        return server, "server key"
    return None, "no key"
