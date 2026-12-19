import streamlit as st
from core.database import get_session
from core.ui import df_or_empty, kpi_cards
from database.models import Equipment, MaintenanceTicket, Manual
from services.maintenance_service import overdue, upcoming


def render(user):
    st.title("Dashboard")
    st.caption("Live overview from the equipment database — no sample statistics.")
    with get_session() as s:
        equipment = s.query(Equipment).all()
        manuals = s.query(Manual).filter_by(is_current=True).all()
        tickets = s.query(MaintenanceTicket).order_by(MaintenanceTicket.created_at.desc()).all()
        up, over = upcoming(s), overdue(s)
        open_t = [t for t in tickets if t.status not in ("Completed", "Closed")]
        done_t = [t for t in tickets if t.status in ("Completed", "Closed")]
        kpi_cards([("Registered equipment", len(equipment), False),
                   ("Manufacturer manuals", len(manuals), False),
                   ("Open tickets", len(open_t), bool(open_t)),
                   ("Completed tickets", len(done_t), False),
                   ("PM due (30 days)", len(up), False),
                   ("Overdue PM", len(over), bool(over))])
        if not equipment and not manuals:
            st.info("**Getting started:** 1) Add equipment in Equipment Registry → "
                    "2) Upload its manufacturer manual in Manual Library → "
                    "3) Ask the AI Equipment Assistant. Answers cite manual pages.")
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Recent maintenance activity")
            df_or_empty([{"Ticket": t.id, "Issue": t.issue_description[:60],
                          "Status": t.status, "Priority": t.priority,
                          "Opened": str(t.created_at.date())} for t in tickets[:8]],
                        "No maintenance tickets yet.")
            st.subheader("Recently added equipment")
            df_or_empty([{"Equipment": e.equipment_name, "Model": f"{e.manufacturer} {e.model_number}",
                          "Department": e.department, "Status": e.status}
                         for e in sorted(equipment, key=lambda x: x.id, reverse=True)[:6]],
                        "No equipment registered yet.")
        with c2:
            st.subheader("Upcoming preventive maintenance")
            df_or_empty([{"Task": p.task_name, "Equipment": p.equipment.label,
                          "Due": str(p.next_due_date), "Technician": p.assigned_technician}
                         for p in sorted(up + over, key=lambda x: x.next_due_date or x.scheduled_date)[:8]],
                        "No preventive-maintenance tasks due soon.")
            st.subheader("Recently uploaded manuals")
            df_or_empty([{"Manual": m.title, "Model": f"{m.manufacturer} {m.model_number}",
                          "Rev.": m.revision, "Status": m.processing_status}
                         for m in sorted(manuals, key=lambda x: x.id, reverse=True)[:6]],
                        "No manuals uploaded yet.")
        if tickets:
            import plotly.express as px
            from collections import Counter
            st.subheader("Equipment maintenance status")
            counts = Counter(t.status for t in tickets)
            fig = px.bar(x=list(counts), y=list(counts.values()),
                         labels={"x": "Ticket status", "y": "Tickets"},
                         color_discrete_sequence=["#1769c2"])
            fig.update_layout(height=300, margin=dict(t=10, b=10))
            st.plotly_chart(fig, width="stretch")
    st.subheader("Quick actions")
    cols = st.columns(5)
    for col, label, page in zip(cols,
                                ["➕ Add equipment", "⬆ Upload manual", "🤖 Ask AI assistant",
                                 "🎫 Create ticket", "🗓 Schedule PM"],
                                ["Equipment Registry", "Manual Library", "AI Equipment Assistant",
                                 "Maintenance Tickets", "Preventive Maintenance"]):
        if col.button(label, width="stretch"):
            st.session_state["page"] = page
            st.rerun()
