from datetime import date, timedelta
from database.models import PreventiveMaintenance


def upcoming(session, days=30):
    today = date.today()
    return [p for p in session.query(PreventiveMaintenance).all()
            if p.status != "Completed" and p.next_due_date
            and today <= p.next_due_date <= today + timedelta(days=days)]


def overdue(session):
    today = date.today()
    return [p for p in session.query(PreventiveMaintenance).all()
            if p.status != "Completed" and p.next_due_date and p.next_due_date < today]


def mark_completed(session, plan: PreventiveMaintenance, completed_on: date,
                   next_due: date | None):
    """Next due date is entered by authorized staff — never prescribed by the AI."""
    plan.last_completed_date = completed_on
    plan.next_due_date = next_due
    plan.status = "Scheduled" if next_due else "Completed"
