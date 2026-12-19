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
ICONS = {"Dashboard": "▦", "Equipment Registry": "🩺", "Manual Library": "📚",
         "AI Equipment Assistant": "🤖", "Maintenance Tickets": "🎫",
         "Spare Parts Reference": "🔩", "Preventive Maintenance": "🗓",
         "Reports": "📊", "Settings": "⚙"}


def login_gate() -> dict | None:
    user = st.session_state.get("user")
    if user:
        return user
    st.title(f"⚕ {APP_NAME}")
    st.caption("For trained hospital biomedical engineering personnel.")
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in", type="primary"):
            with get_session() as s:
                u = s.query(User).filter_by(username=username, is_active=True).first()
                if u and verify_password(password, u.password_hash):
                    st.session_state["user"] = {"id": u.id, "username": u.username, "role": u.role}
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
    disclaimer()
    return None


def main():
    user = login_gate()
    if not user:
        return
    with st.sidebar:
        st.markdown(f"## ⚕ {APP_NAME}")
        st.caption(f"{user['username']} · {user['role']}")
        names = list(PAGES)
        current = st.session_state.get("page", "Dashboard")
        page = st.radio("Navigation", names, index=names.index(current),
                        format_func=lambda n: f"{ICONS[n]}  {n}", label_visibility="collapsed")
        st.session_state["page"] = page
        st.divider()
        st.caption(f"AI: {provider_status()}")
        st.caption("● System status: database connected")
        if st.button("Sign out"):
            st.session_state.clear()
            st.rerun()
    st.markdown(
        f'<div class="topbar"><b>{ICONS[page]} {page}</b>'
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
