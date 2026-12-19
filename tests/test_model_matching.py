import unittest
from core.security import normalize_model
from document_processing.chunking import chunk_pages
from document_processing.pdf_extractor import PageText


class TestModelMatching(unittest.TestCase):
    def test_exact_not_fuzzy(self):
        self.assertEqual(normalize_model("X-100"), normalize_model("x100"))
        self.assertNotEqual(normalize_model("X100"), normalize_model("X1000"))
        self.assertNotEqual(normalize_model("Monitor A"), normalize_model("Monitor B"))

    def test_chunking_preserves_pages(self):
        pages = [PageText(1, "1 Introduction\n\nGeneral safety information for staff."),
                 PageText(2, "2 Battery\n\nBattery replacement is documented here.")]
        chunks = chunk_pages(pages)
        self.assertEqual({c.page_number for c in chunks}, {1, 2})
        self.assertTrue(any(c.page_number == 2 and "Battery" in c.text for c in chunks))


if __name__ == "__main__":
    unittest.main()
