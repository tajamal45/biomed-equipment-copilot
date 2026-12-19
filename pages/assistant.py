import streamlit as st
from ai.rag_engine import answer_question
from core.database import audit, get_session
from core.ui import get_provider, provider_status, render_byok_inputs
from database.models import Equipment

EXAMPLES = ["What does the manufacturer document about this fault code?",
            "Which inspection requirements are listed for this model?",
            "Where does the manual mention battery replacement?",
            "What accessories are documented for this equipment?",
            "What does the manufacturer document about preventive maintenance?",
            "Which manual pages discuss the alarm system?"]


def render(user):
    st.title("AI Equipment Assistant")
    st.caption(f"Provider: {provider_status()} · Answers use only manuals for the exact "
               "selected model, with page citations. Change provider in Settings.")
    with st.expander("🔑 Your API key (BYOK)", expanded=not get_provider().configured):
        render_byok_inputs()
    with get_session() as s:
        equipment = s.query(Equipment).order_by(Equipment.equipment_name).all()
        if not equipment:
            st.info("Add equipment first (Equipment Registry), then upload its manual. "
                    "The assistant will not guess a model.")
            return
        labels = {e.label: e.id for e in equipment}
        pick = st.selectbox("Equipment (exact manufacturer + model)", list(labels))
        e = s.get(Equipment, labels[pick])
        st.markdown(f"Searching manuals for **{e.manufacturer} {e.model_number}** only.")
        example = st.selectbox("Example questions", [""] + EXAMPLES)
        question = st.text_area("Your question", value=example, height=90,
                                placeholder="e.g. What does the manual document about fault code E42?")
        consent = st.checkbox(
            "I authorize sending the retrieved manual excerpts for this question to the "
            "selected external AI provider. (No patient or confidential hospital data.)")
        if st.button("Ask", type="primary"):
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
