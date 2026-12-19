from datetime import datetime, timezone
from ai.retrieval import retrieve
from database.models import Equipment, MaintenanceTicket


def create_ticket(session, **fields) -> MaintenanceTicket:
    t = MaintenanceTicket(**fields)
    session.add(t)
    session.flush()
    return t


def set_status(session, ticket: MaintenanceTicket, status: str):
    ticket.status = status
    ticket.completed_at = (datetime.now(timezone.utc)
                           if status in ("Completed", "Closed") else None)


def draft_ticket(session, equipment: Equipment, issue: str) -> dict:
    """Structured draft from the report + documented references. No diagnosis claimed."""
    refs = retrieve(session, issue, equipment.manufacturer, equipment.model_number, top_k=4)
    ref_text = "\n".join(f"- {r.citation}" for r in refs) or \
        "- No matching manufacturer documentation found for this exact model."
    return {
        "equipment_id": equipment.id,
        "department": equipment.department,
        "issue_description": issue.strip(),
        "document_references": ref_text,
        "investigation_notes": ("Technician review required: confirm symptoms, error code, "
                                "and the cited manual pages before any work. "
                                "This draft does not diagnose the fault."),
        "sources": refs,
    }
