import streamlit as st
from core.config import (DEFAULT_GEMINI_MODEL, DEFAULT_GROQ_MODEL, ROLES, get_secret)
from core.database import audit, get_session
from core.security import can, hash_password, verify_password
from core.ui import df_or_empty, provider_status
from database.models import AuditLog, User


def render(user):
    st.title("Settings")
    st.subheader("AI provider")
    st.caption("Keys are read from Streamlit secrets / environment variables only — "
               "never stored in source code or shown here.")
    st.session_state["provider"] = st.radio(
        "Provider", ["Groq", "Gemini"],
        index=["Groq", "Gemini"].index(st.session_state.get("provider", "Groq")),
        horizontal=True)
    c1, c2 = st.columns(2)
    st.session_state["groq_model"] = c1.text_input(
        "Groq model", st.session_state.get("groq_model", DEFAULT_GROQ_MODEL))
    st.session_state["gemini_model"] = c2.text_input(
        "Gemini model", st.session_state.get("gemini_model", DEFAULT_GEMINI_MODEL))
    st.info(f"Active: {provider_status()} · GROQ_API_KEY "
            f"{'set' if get_secret('GROQ_API_KEY') else 'not set'} · GEMINI_API_KEY "
            f"{'set' if get_secret('GEMINI_API_KEY') else 'not set'}. "
            "The app never switches providers silently; failures are shown to you.")
    st.subheader("Change my password")
    with get_session() as s:
        with st.form("pw_form"):
            current = st.text_input("Current password", type="password")
            new = st.text_input("New password (min 8 characters)", type="password")
            if st.form_submit_button("Change password"):
                me = s.get(User, user["id"])
                if not verify_password(current, me.password_hash):
                    st.error("Current password is incorrect.")
                elif len(new) < 8:
                    st.error("New password must be at least 8 characters.")
                else:
                    me.password_hash = hash_password(new)
                    audit(s, user["username"], "change_password", "user", me.id, me.id)
                    st.success("Password changed.")
        if can(user["role"], "manage_users"):
            st.subheader("Users (Administrator)")
            users = s.query(User).all()
            df_or_empty([{"ID": u.id, "Username": u.username, "Role": u.role,
                          "Active": u.is_active} for u in users], "No users.")
            with st.form("user_form"):
                username = st.text_input("New username")
                password = st.text_input("Initial password", type="password")
                role = st.selectbox("Role", ROLES, index=1)
                if st.form_submit_button("Create user"):
                    if s.query(User).filter_by(username=username).first():
                        st.error("Username already exists.")
                    elif len(password) < 8:
                        st.error("Password must be at least 8 characters.")
                    else:
                        u = User(username=username, password_hash=hash_password(password), role=role)
                        s.add(u); s.flush()
                        audit(s, user["username"], "create_user", "user", u.id, user["id"])
                        st.success(f"User {username} created as {role}.")
                        st.rerun()
            st.subheader("Recent audit log")
            logs = s.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(30).all()
            df_or_empty([{"When": str(l.timestamp), "User": l.username, "Action": l.action,
                          "Entity": f"{l.entity_type}#{l.entity_id or ''}"} for l in logs],
                        "No audit entries yet.")
