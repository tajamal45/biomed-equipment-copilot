"""Shared UI: theme CSS, KPI cards, provider factory, dataframe helper."""
from __future__ import annotations
import streamlit as st
from ai.gemini_provider import GeminiProvider
from ai.groq_provider import GroqProvider
from core.config import (DEFAULT_GEMINI_MODEL, DEFAULT_GROQ_MODEL, DISCLAIMER,
                         resolve_api_key)

CSS = """
<style>
:root{--navy:#0f2a44;--blue:#1769c2;--grey:#f4f6f8;--border:#dbe3ea;--muted:#5b6b7a}
.stApp{background:#fbfcfd;color:var(--navy)}
[data-testid="stSidebarNav"]{display:none}
section[data-testid="stSidebar"]{background:#0f2a44}
section[data-testid="stSidebar"] *{color:#e8eff5 !important}
section[data-testid="stSidebar"] .stRadio label{padding:.35rem .5rem;border-radius:8px}
h1,h2,h3{color:var(--navy);letter-spacing:-.01em}
.kpi-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:.5rem 0 1rem}
.kpi{background:#fff;border:1px solid var(--border);border-radius:12px;padding:14px 16px}
.kpi .v{font-size:1.7rem;font-weight:700;color:var(--navy);line-height:1.1}
.kpi .l{font-size:.78rem;color:var(--muted);text-transform:uppercase;letter-spacing:.05em}
.kpi.alert .v{color:#b3261e}
.topbar{display:flex;justify-content:space-between;align-items:center;background:#fff;
 border:1px solid var(--border);border-radius:12px;padding:10px 16px;margin-bottom:14px}
.topbar b{color:var(--navy)} .topbar span{color:var(--muted);font-size:.85rem}
.disclaimer{font-size:.78rem;color:var(--muted);border-top:1px solid var(--border);
 padding-top:10px;margin-top:24px}
.stButton button{border-radius:10px;min-height:44px;font-size:1rem}
section[data-testid="stSidebar"] .stButton button{text-align:left;justify-content:flex-start;
 background:rgba(255,255,255,.08);color:#e8eff5;border:1px solid rgba(255,255,255,.18)}
section[data-testid="stSidebar"] .stButton button[kind="primary"]{background:#1769c2;color:#fff;border-color:#1769c2}
section[data-testid="stSidebar"] .stButton button:hover{background:rgba(255,255,255,.16);color:#fff}
header[data-testid="stHeader"]{display:none}
.block-container{padding-top:1.2rem;max-width:1200px}
input,textarea{font-size:1rem !important}
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def kpi_cards(cards: list[tuple[str, object, bool]]):
    html = '<div class="kpi-row">' + "".join(
        f'<div class="kpi{" alert" if alert else ""}"><div class="v">{v}</div>'
        f'<div class="l">{label}</div></div>' for label, v, alert in cards) + "</div>"
    st.markdown(html, unsafe_allow_html=True)


def disclaimer():
    st.markdown(f'<div class="disclaimer">⚕ {DISCLAIMER}</div>', unsafe_allow_html=True)


def _provider_and_source():
    """Selected provider from session state. Never silently switches.
    BYOK: the user's own session key takes precedence over any server key."""
    name = st.session_state.get("provider", "Groq")
    if name == "Gemini":
        model = st.session_state.get("gemini_model", DEFAULT_GEMINI_MODEL)
        key, source = resolve_api_key(st.session_state.get("gemini_api_key"), "GEMINI_API_KEY")
        return GeminiProvider(key, model), source
    model = st.session_state.get("groq_model", DEFAULT_GROQ_MODEL)
    key, source = resolve_api_key(st.session_state.get("groq_api_key"), "GROQ_API_KEY")
    return GroqProvider(key, model), source


def get_provider():
    return _provider_and_source()[0]


def provider_status() -> str:
    p, source = _provider_and_source()
    state = source if p.configured else "no key — add yours in Settings (retrieval-only mode)"
    return f"{p.name} · {p.model} · {state}"


def _clear_byok_keys():
    st.session_state["groq_api_key"] = ""
    st.session_state["gemini_api_key"] = ""


def render_byok_inputs():
    """Bring-your-own-key inputs. Keys live only in this browser session:
    never written to the database, disk, logs, or GitHub, and cleared on sign-out."""
    st.markdown("**Your API keys (BYOK)** — paste your own key; it stays in this "
                "browser session only and is never stored. Your usage counts "
                "against your own provider quota.")
    c1, c2 = st.columns(2)
    c1.text_input("Groq API key", type="password", key="groq_api_key",
                  placeholder="gsk_…", help="Free key from console.groq.com")
    c2.text_input("Gemini API key", type="password", key="gemini_api_key",
                  placeholder="AIza… / AQ.…", help="Free key from aistudio.google.com")
    if st.session_state.get("groq_api_key") or st.session_state.get("gemini_api_key"):
        st.button("Remove my keys from this session", on_click=_clear_byok_keys)


def df_or_empty(rows: list[dict], empty_msg: str):
    import pandas as pd
    if not rows:
        st.info(empty_msg)
        return None
    df = pd.DataFrame(rows)
    st.dataframe(df, width="stretch", hide_index=True)
    return df
