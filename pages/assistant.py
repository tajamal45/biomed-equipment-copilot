import streamlit as st
from ai.rag_engine import answer_question
from core.database import audit, get_session
from core.ui import (get_provider, provider_status, render_byok_inputs,
                     render_model_picker)
from database.models import Equipment

EXAMPLES = ["What does the manufacturer document about this fault code?",
            "Which inspection requirements are listed for this model?",
            "Where does the manual mention battery replacement?",
            "What accessories are documented for this equipment?",
            "What does the manufacturer document about preventive maintenance?",
            "Which manual pages discuss the alarm system?"]


def render(user):
    st.title("🤖 Ask AI")
    st.caption("Answers come only from the manual for the exact model you pick, "
               "with page numbers. " + provider_status())
    st.markdown("#### Step 1 · Your API key and model")
    with st.expander("🔑 Paste your key, then pick a model (BYOK)",
                     expanded=not get_provider().configured):
        st.session_state["provider"] = st.radio(
            "Provider", ["Groq", "Gemini"],
            index=["Groq", "Gemini"].index(st.session_state.get("provider", "Groq")),
            horizontal=True)
        render_byok_inputs()
        render_model_picker()
    with get_session() as s:
        equipment = s.query(Equipment).order_by(Equipment.equipment_name).all()
        if not equipment:
            st.info("First add your equipment (Equipment page), then upload its manual (Manuals page).")
            return
        labels = {e.label: e.id for e in equipment}
        st.markdown("#### Step 2 · Choose the equipment")
        pick = st.selectbox("Equipment", list(labels), label_visibility="collapsed")
        e = s.get(Equipment, labels[pick])
        st.caption(f"Searching manuals for **{e.manufacturer} {e.model_number}** only.")
        st.markdown("#### Step 3 · Ask your question")
        st.caption("Tap an example, or type your own:")
        cols = st.columns(3)
        for i, ex in enumerate(EXAMPLES[:3]):
            if cols[i].button(ex, key=f"ex_{i}", width="stretch"):
                st.session_state["question"] = ex
        question = st.text_area("Your question", key="question", height=90,
                                label_visibility="collapsed",
                                placeholder="e.g. What does fault code E42 mean?")
        consent = st.checkbox(
            "Send the matching manual pages to the AI to write the answer "
            "(no patient or confidential hospital data)")
        if st.button("Ask AI", type="primary", width="stretch"):
            if not question.strip():
                st.error("Enter a question.")
                return
            with st.spinner("Retrieving exact-model documentation…"):
                ans = answer_question(s, question, e.manufacturer, e.model_number,
                                      get_provider(), consent_to_send=consent)
            audit(s, user["username"], "assistant_query", "equipment", e.id, user["id"])
            st.session_state.setdefault("chat_history", []).append(
                {"q": question, "equipment": e.label, "ans": ans})
        for item in reversed(st.session_state.get("chat_history", [])):
            ans = item["ans"]
            st.markdown(f"---\n**Q ({item['equipment']}):** {item['q']}")
            if ans.safety_warning:
                st.warning(ans.safety_warning)
            if ans.error:
                st.error(ans.error + " Retrieved sources are shown below; no answer was generated.")
            elif ans.text:
                st.markdown(ans.text)
            st.caption(f"Confidence: {ans.confidence} · Provider: {ans.provider_used} · "
                       "Verify every citation in the current manual before acting.")
            if ans.sources:
                with st.expander(f"Sources ({len(ans.sources)}) — document, page, section"):
                    for r in ans.sources:
                        st.markdown(f"**{r.citation}** · match score {r.score:.2f}")
                        st.write(r.chunk.chunk_text[:1200])
