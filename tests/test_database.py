import unittest
from datetime import date, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base, Equipment, PreventiveMaintenance, SparePart
from services.maintenance_service import mark_completed, overdue
from services.spare_parts_service import search_parts
from services.ticket_service import create_ticket, set_status


class TestDatabase(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        self.s = sessionmaker(bind=engine)()
        self.e = Equipment(equipment_name="Pump", manufacturer="Acme", model_number="P9",
                           serial_number="SN1", department="ICU")
        self.s.add(self.e); self.s.commit()

    def test_ticket_lifecycle(self):
        t = create_ticket(self.s, equipment_id=self.e.id, issue_description="Alarm",
                          priority="High")
        self.assertEqual(t.status, "Open")
        set_status(self.s, t, "Completed")
        self.assertIsNotNone(t.completed_at)

    def test_pm_overdue_and_completion(self):
        p = PreventiveMaintenance(equipment_id=self.e.id, task_name="Inspection",
                                  next_due_date=date.today() - timedelta(days=1))
        self.s.add(p); self.s.commit()
        self.assertEqual(len(overdue(self.s)), 1)
        mark_completed(self.s, p, date.today(), date.today() + timedelta(days=180))
        self.assertEqual(len(overdue(self.s)), 0)
        self.assertEqual(p.last_completed_date, date.today())

    def test_spare_part_search_exact_model(self):
        self.s.add(SparePart(part_number="AB-123", part_name="Battery", manufacturer="Acme",
                             compatible_model="P9", page_number=12))
        self.s.commit()
        self.assertEqual(len(search_parts(self.s, "AB-123", model="P9")), 1)
        self.assertEqual(len(search_parts(self.s, "AB-123", model="P90")), 0)


if __name__ == "__main__":
    unittest.main()
