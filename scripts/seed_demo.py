"""OPTIONAL demo data: a clearly fictional device + manual so you can test the
assistant immediately. Never mix this with real hospital records.

Run from project root:  python scripts/seed_demo.py
Then ask the assistant (Acme VitaMonitor X100): "What does fault code E42 mean?"
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.database import get_session, init_db
from database.models import Equipment, SparePart
from services.manual_service import add_manual

PAGES = [
    "ACME VitaMonitor X100 Service Manual\nRevision 2.1\n\n"
    "1 Introduction\n\nThis fictional manual exists only to demonstrate BioMed "
    "Equipment Copilot retrieval and citations.",
    "4 Fault Codes\n\nFault code E42 indicates the battery pack requires "
    "inspection by authorized biomedical engineering personnel. Record the "
    "event in the maintenance ticket and consult section 5 before any action.",
    "5 Battery\n\nBattery replacement is documented for trained personnel only, "
    "using part number AB-123 as listed in the parts catalogue on page 4. "
    "Inspection requirements: check battery condition at each preventive "
    "maintenance visit scheduled by the hospital.",
    "6 Parts Catalogue\n\nAB-123 Battery pack, VitaMonitor X100. "
    "CD-456 ECG lead set, VitaMonitor X100.",
    "7 Alarm System\n\nThe alarm system pages describe alarm limits and the "
    "alarm log. Alarm settings are clinical parameters and must only be "
    "changed under hospital policy by authorized staff.",
]


def make_pdf() -> bytes:
    import pymupdf as fitz
    doc = fitz.open()
    for text in PAGES:
        page = doc.new_page()
        page.insert_textbox(fitz.Rect(56, 56, 540, 760), text, fontsize=11)
    return doc.tobytes()


def main():
    init_db()
    with get_session() as s:
        if not s.query(Equipment).filter_by(serial_number="DEMO-001").first():
            s.add(Equipment(equipment_name="VitaMonitor (DEMO)", category="Patient monitors",
                            manufacturer="Acme", model_number="X100", serial_number="DEMO-001",
                            department="ICU", location="Demo bay",
                            installation_date=date.today(), status="In service"))
        manual, msg = add_manual(
            s, title="Acme VitaMonitor X100 Service Manual (DEMO)", manufacturer="Acme",
            model_number="X100", revision="2.1", publication_date=date.today(),
            document_type="Service manual", filename="acme-x100-demo-manual.pdf",
            data=make_pdf(), uploaded_by="seed_demo")
        print(msg)
        if manual and not s.query(SparePart).filter_by(part_number="AB-123").first():
            s.add(SparePart(part_number="AB-123", part_name="Battery pack",
                            manufacturer="Acme", compatible_model="X100",
                            manual_id=manual.id, page_number=4,
                            document_revision="2.1",
                            description="Documented in demo parts catalogue."))
    print("Demo data ready. Sign in and open AI Equipment Assistant.")


if __name__ == "__main__":
    main()
