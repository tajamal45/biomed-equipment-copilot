from collections import Counter
import pandas as pd
import streamlit as st
from core.database import get_session
from core.ui import df_or_empty
from database.models import Equipment, MaintenanceTicket, PreventiveMaintenance
from services.maintenance_service import overdue


def _download(df, name):
    if df is not None and len(df):
        st.download_button(f"⬇ {name}.csv", df.to_csv(index=False).encode(),
                           f"{name}.csv", "text/csv")


def render(user):
    st.title("Reports & Analytics")
    st.caption("All figures come from database records.")
    with get_session() as s:
        equipment = s.query(Equipment).all()
        tickets = s.query(MaintenanceTicket).all()
        plans = s.query(PreventiveMaintenance).all()
        st.subheader("Maintenance activity by department")
        by_dept = Counter(t.department or "(unspecified)" for t in tickets)
        if by_dept:
            import plotly.express as px
            fig = px.bar(x=list(by_dept), y=list(by_dept.values()),
                         labels={"x": "Department", "y": "Tickets"},
                         color_discrete_sequence=["#1769c2"])
            fig.update_layout(height=300, margin=dict(t=10, b=10))
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("No tickets yet.")
        st.subheader("Open tickets")
        df = df_or_empty([{"ID": t.id, "Equipment": t.equipment.label, "Issue": t.issue_description,
                           "Priority": t.priority, "Status": t.status,
                           "Technician": t.assigned_technician,
                           "Opened": str(t.created_at.date())}
                          for t in tickets if t.status not in ("Completed", "Closed")],
                         "No open tickets.")
        _download(df, "open_tickets")
        st.subheader("Completed tickets")
        df = df_or_empty([{"ID": t.id, "Equipment": t.equipment.label, "Issue": t.issue_description,
                           "Resolution": t.resolution_notes,
                           "Completed": str(t.completed_at.date()) if t.completed_at else ""}
                          for t in tickets if t.status in ("Completed", "Closed")],
                         "No completed tickets.")
        _download(df, "completed_tickets")
        st.subheader("Overdue preventive maintenance")
        df = df_or_empty([{"Task": p.task_name, "Equipment": p.equipment.label,
                           "Due": str(p.next_due_date), "Technician": p.assigned_technician}
                          for p in overdue(s)], "Nothing overdue. 🎉")
        _download(df, "overdue_pm")
        st.subheader("Equipment maintenance records")
        df = df_or_empty([{"ID": e.id, "Equipment": e.equipment_name,
                           "Model": f"{e.manufacturer} {e.model_number}",
                           "Department": e.department, "Status": e.status,
                           "Tickets": len(e.tickets), "PM plans": len(e.pm_plans)}
                          for e in equipment], "No equipment registered.")
        _download(df, "equipment_records")
        st.subheader("Printable maintenance summary")
        summary = (f"# BioMed maintenance summary\n\nEquipment: {len(equipment)} · "
                   f"Tickets: {len(tickets)} ({sum(1 for t in tickets if t.status not in ('Completed','Closed'))} open) · "
                   f"PM plans: {len(plans)} ({len(overdue(s))} overdue)\n\n"
                   "Verify all work against current manufacturer manuals and hospital procedures.\n")
        st.markdown(summary)
        st.download_button("⬇ maintenance_summary.md", summary.encode(),
                           "maintenance_summary.md", "text/markdown")
