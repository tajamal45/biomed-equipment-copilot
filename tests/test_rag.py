import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from ai.groq_provider import GroqProvider
from ai.provider_interface import ProviderError
from ai.rag_engine import answer_question
from ai.retrieval import retrieve
from core.config import INSUFFICIENT
from database.models import Base, Equipment, Manual, ManualChunk
from services.ticket_service import draft_ticket


def make_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def seed(s, model="X100", text="Fault code E42 indicates the battery pack requires inspection."):
    m = Manual(title=f"Monitor {model} Service Manual", manufacturer="Acme",
               model_number=model, revision="2.1", processing_status="Indexed", page_count=10)
    s.add(m); s.flush()
    s.add(ManualChunk(manual_id=m.id, page_number=7, section_heading="4.2 Fault codes",
                      chunk_text=text))
    s.commit()
    return m


class TestRAG(unittest.TestCase):
    def test_answer_cites_page_and_model(self):
        s = make_session(); seed(s)
        ans = answer_question(s, "What does fault code E42 mean?", "Acme", "X100", None)
        self.assertIn("p. 7", ans.text)
        self.assertTrue(ans.sources)

    def test_missing_answer_not_fabricated(self):
        s = make_session(); seed(s)
        ans = answer_question(s, "What is the quantum flux calibration value?", "Acme", "X100", None)
        self.assertIn(INSUFFICIENT, ans.text)

    def test_similar_model_never_mixed(self):
        s = make_session(); seed(s, model="X1000")
        self.assertEqual(retrieve(s, "fault code E42 battery", "Acme", "X100"), [])
        ans = answer_question(s, "fault code E42?", "Acme", "X100", None)
        self.assertIn(INSUFFICIENT, ans.text)

    def test_conflicting_manuals_stay_model_scoped(self):
        s = make_session()
        seed(s, "X100", "Battery replacement interval is documented as annual inspection.")
        seed(s, "X1000", "Battery replacement is never required.")
        results = retrieve(s, "battery replacement", "Acme", "X100")
        self.assertTrue(all(r.manual.model_number == "X100" for r in results))

    def test_provider_failure_is_clear_not_silent(self):
        with self.assertRaises(ProviderError):
            GroqProvider(None, "m").generate("s", "u")

    def test_ticket_draft_has_refs_no_diagnosis(self):
        s = make_session(); seed(s)
        e = Equipment(equipment_name="Monitor", manufacturer="Acme", model_number="X100",
                      department="ICU")
        s.add(e); s.commit()
        d = draft_ticket(s, e, "Shows fault code E42 battery warning")
        self.assertIn("p. 7", d["document_references"])
        self.assertIn("does not diagnose", d["investigation_notes"])


if __name__ == "__main__":
    unittest.main()
