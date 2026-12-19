import unittest
from core.security import can, hash_password, validate_pdf, verify_password


class TestSecurity(unittest.TestCase):
    def test_password_hashing(self):
        h = hash_password("correct horse battery")
        self.assertNotIn("correct horse", h)
        self.assertTrue(verify_password("correct horse battery", h))
        self.assertFalse(verify_password("wrong", h))

    def test_pdf_validation(self):
        self.assertIsNone(validate_pdf("manual.pdf", b"%PDF-1.7 content"))
        self.assertIsNotNone(validate_pdf("manual.exe", b"%PDF-1.7"))
        self.assertIsNotNone(validate_pdf("manual.pdf", b"not a pdf"))
        self.assertIsNotNone(validate_pdf("manual.pdf", b""))

    def test_roles(self):
        self.assertTrue(can("Administrator", "manage_users"))
        self.assertFalse(can("Technician", "manage_users"))
        self.assertFalse(can("Technician", "manage_manuals"))
        self.assertTrue(can("Technician", "use_assistant"))


if __name__ == "__main__":
    unittest.main()
