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


def _key_fingerprint(key: str | None) -> str:
    import hashlib
    return hashlib.sha256((key or "").encode()).hexdigest()[:12] if key else ""


def render_model_picker():
    """Easy model choice: load the models available to the user's own key,
    then pick from a dropdown. Falls back to typing a model name."""
    from ai.model_catalog import list_models
    from ai.provider_interface import ProviderError

    provider = st.session_state.get("provider", "Groq")
    key_field = "gemini_api_key" if provider == "Gemini" else "groq_api_key"
    model_field = "gemini_model" if provider == "Gemini" else "groq_model"
    default = DEFAULT_GEMINI_MODEL if provider == "Gemini" else DEFAULT_GROQ_MODEL
    list_field, fp_field = f"{provider.lower()}_models", f"{provider.lower()}_models_fp"
    api_key = st.session_state.get(key_field, "")

    c1, c2 = st.columns([1, 2])
    if c1.button(f"🔄 Load {provider} models from my key", width="stretch",
                 disabled=not api_key):
        try:
            with st.spinner(f"Asking {provider} which models your key can use…"):
                models = list_models(provider, api_key)
            if models:
                st.session_state[list_field] = models
                st.session_state[fp_field] = _key_fingerprint(api_key)
                st.success(f"Found {len(models)} models for your key. Pick one below.")
            else:
                st.warning(f"{provider} returned no chat models for this key.")
        except ProviderError as e:
            st.error(str(e))
    if not api_key:
        c2.caption("Paste your key above first, then load its models.")

    models = st.session_state.get(list_field) or []
    if models and st.session_state.get(fp_field) != _key_fingerprint(api_key):
        models = []  # key changed since loading — list is stale
        st.caption("Key changed — load models again to refresh the list.")
    current = st.session_state.get(model_field, default)
    if models:
        options = models if current in models else [current] + models
        st.session_state[model_field] = st.selectbox(
            f"{provider} model", options, index=options.index(current),
            help="Only models your API key can access are listed.")
    else:
        st.session_state[model_field] = st.text_input(
            f"{provider} model", current,
            help="Or load models from your key above and pick from a list.")
