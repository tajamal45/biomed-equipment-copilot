"""BioMed Equipment Copilot — entry point.

Run:  streamlit run app.py
First login (only if no users exist): admin / admin123 — change it immediately
in Settings, or set ADMIN_USERNAME / ADMIN_PASSWORD before first run.
"""
import streamlit as st

from core.config import APP_NAME
from core.database import get_session, init_db
from core.security import verify_password
from core.ui import apply_theme, disclaimer, provider_status
from database.models import User
from pages import (assistant, dashboard, equipment, manuals, preventive_maintenance,
                   reports, settings, spare_parts, tickets)

st.set_page_config(page_title=APP_NAME, page_icon="⚕", layout="wide")
apply_theme()
init_db()

PAGES = {
    "Dashboard": dashboard.render,
    "Equipment Registry": equipment.render,
    "Manual Library": manuals.render,
    "AI Equipment Assistant": assistant.render,
    "Maintenance Tickets": tickets.render,
    "Spare Parts Reference": spare_parts.render,
    "Preventive Maintenance": preventive_maintenance.render,
    "Reports": reports.render,
    "Settings": settings.render,
}
ICONS = {"Dashboard": "🏠", "Equipment Registry": "🩺", "Manual Library": "📚",
         "AI Equipment Assistant": "🤖", "Maintenance Tickets": "🎫",
         "Spare Parts Reference": "🔩", "Preventive Maintenance": "🗓",
         "Reports": "📊", "Settings": "⚙"}
# Short, plain menu labels (internal page names stay the same)
LABELS = {"Dashboard": "Home", "Equipment Registry": "Equipment",
          "Manual Library": "Manuals", "AI Equipment Assistant": "Ask AI",
          "Maintenance Tickets": "Tickets", "Spare Parts Reference": "Spare Parts",
          "Preventive Maintenance": "Maintenance", "Reports": "Reports",
          "Settings": "Settings"}


def login_gate() -> dict | None:
    user = st.session_state.get("user")
    if user:
        return user
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.title(f"⚕ {APP_NAME}")
        st.caption("For trained hospital biomedical engineering personnel.")
        _login_form()
    disclaimer()
    return None


def _login_form():
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in", type="primary", width="stretch"):
            with get_session() as s:
                u = s.query(User).filter_by(username=username, is_active=True).first()
                if u and verify_password(password, u.password_hash):
                    st.session_state["user"] = {"id": u.id, "username": u.username, "role": u.role}
                    st.rerun()
                else:
                    st.error("Wrong username or password. Try again.")


def main():
    user = login_gate()
    if not user:
        return
    page = st.session_state.get("page", "Dashboard")
    if page not in PAGES:
        page = "Dashboard"
    with st.sidebar:
        st.markdown(f"## ⚕ BioMed Copilot")
        st.caption(f"👤 {user['username']} · {user['role']}")
        for name in PAGES:
            if st.button(f"{ICONS[name]}  {LABELS[name]}", key=f"nav_{name}",
                         width="stretch",
                         type="primary" if name == page else "secondary"):
                st.session_state["page"] = name
                st.rerun()
        st.divider()
        st.caption(f"AI: {provider_status()}")
        if st.button("Sign out", width="stretch"):
            st.session_state.clear()
            st.rerun()
    st.markdown(
        f'<div class="topbar"><b>{ICONS[page]} {LABELS[page]}</b>'
        f'<span>{user["username"]} ({user["role"]}) · {provider_status()}</span></div>',
        unsafe_allow_html=True)
    try:
        PAGES[page](user)
    except Exception as e:  # graceful, no internals/secrets leaked
        st.error(f"Something went wrong loading this page ({type(e).__name__}). "
                 "Your data is unchanged; try again or check the server log.")
    disclaimer()


if __name__ == "__main__":
    main()
