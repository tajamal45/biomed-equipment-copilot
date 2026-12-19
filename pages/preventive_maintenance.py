from datetime import date
import streamlit as st
from core.database import audit, get_session
from core.security import can
from core.ui import df_or_empty
from database.models import Equipment, PreventiveMaintenance
from services.maintenance_service import mark_completed, overdue, upcoming


def _rows(plans):
    return [{"ID": p.id, "Task": p.task_name, "Equipment": p.equipment.label,
             "Dept": p.equipment.department, "Frequency (staff-set)": p.frequency,
             "Last completed": str(p.last_completed_date or ""),
             "Next due": str(p.next_due_date or ""), "Technician": p.assigned_technician,
             "Status": p.status, "Manual reference": p.manual_reference} for p in plans]


def render(user):
    st.title("Preventive Maintenance")
    st.caption("Authorized staff set every schedule and due date from manufacturer "
               "documentation and hospital policy. The AI does not prescribe intervals.")
    with get_session() as s:
        equipment = s.query(Equipment).all()
        plans = s.query(PreventiveMaintenance).all()
        c1, c2 = st.columns(2)
        c1.metric("Overdue", len(overdue(s)))
        c2.metric("Due in next 30 days", len(upcoming(s)))
        dept = st.selectbox("Filter department",
                            [""] + sorted({e.department for e in equipment if e.department}))
        tech = st.selectbox("Filter technician",
                            [""] + sorted({p.assigned_technician for p in plans if p.assigned_technician}))
        view = [p for p in plans if (not dept or p.equipment.department == dept)
                and (not tech or p.assigned_technician == tech)]
        st.subheader("All plans (calendar order)")
        df_or_empty(_rows(sorted(view, key=lambda p: p.next_due_date or date.max)),
                    "No PM plans yet.")
        if view:
            import plotly.express as px
            dated = [p for p in view if p.next_due_date]
            if dated:
                fig = px.scatter(x=[p.next_due_date for p in dated],
                                 y=[p.task_name for p in dated],
                                 labels={"x": "Next due", "y": "Task"},
                                 color_discrete_sequence=["#1769c2"])
                fig.update_layout(height=320, margin=dict(t=10, b=10))
                st.plotly_chart(fig, width="stretch")
        if equipment and can(user["role"], "manage_pm"):
            with st.expander("➕ Add maintenance plan"):
                labels = {e.label: e.id for e in equipment}
                with st.form("pm_form"):
                    pick = st.selectbox("Equipment", list(labels))
                    task = st.text_input("Maintenance task name *")
                    c1, c2, c3 = st.columns(3)
                    freq = c1.text_input("Frequency (staff-set, e.g. '6 months per manual §4')")
                    tech_name = c2.text_input("Assigned technician")
                    due = c3.date_input("Next due date *", date.today())
                    ref = st.text_input("Manufacturer manual reference (title, page/section)")
                    notes = st.text_area("Technician notes")
                    if st.form_submit_button("Save plan"):
                        if not task:
                            st.error("Task name is required.")
                        else:
                            p = PreventiveMaintenance(
                                equipment_id=labels[pick], task_name=task, frequency=freq,
                                scheduled_date=due, next_due_date=due,
                                assigned_technician=tech_name, manual_reference=ref,
                                technician_notes=notes)
                            s.add(p); s.flush()
                            audit(s, user["username"], "create_pm", "pm", p.id, user["id"])
                            st.success("PM plan saved.")
                            st.rerun()
        if plans and can(user["role"], "complete_pm"):
            with st.expander("✓ Mark maintenance completed / edit"):
                labels = {f"#{p.id} {p.task_name} — {p.equipment.label}": p.id for p in plans}
                p = s.get(PreventiveMaintenance, labels[st.selectbox("Plan", list(labels))])
                with st.form("pm_complete"):
                    done_on = st.date_input("Completed on", date.today())
                    set_next = st.checkbox("Set next due date (staff-determined)", value=True)
                    next_due = st.date_input("Next due date", date.today())
                    notes = st.text_area("Technician notes", p.technician_notes)
                    if st.form_submit_button("Record completion"):
                        mark_completed(s, p, done_on, next_due if set_next else None)
                        p.technician_notes = notes
                        audit(s, user["username"], "complete_pm", "pm", p.id, user["id"])
                        st.success("Completion recorded.")
                        st.rerun()
