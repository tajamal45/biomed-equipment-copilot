import streamlit as st
from core.config import PRIORITIES, TICKET_STATUSES
from core.database import audit, get_session
from core.ui import df_or_empty
from database.models import Equipment, MaintenanceTicket
from services.ticket_service import create_ticket, draft_ticket, set_status


def render(user):
    st.title("Maintenance Tickets")
    with get_session() as s:
        equipment = s.query(Equipment).all()
        if not equipment:
            st.info("Add equipment first.")
            return
        labels = {e.label: e.id for e in equipment}
        tab_new, tab_list = st.tabs(["Create ticket", "All tickets"])
        with tab_new:
            pick = st.selectbox("Equipment", list(labels), key="tk_eq")
            e = s.get(Equipment, labels[pick])
            issue = st.text_area("Reported issue / fault description *")
            if st.button("✨ Prepare AI ticket draft (documentation references)"):
                if not issue.strip():
                    st.error("Describe the issue first.")
                else:
                    st.session_state["ticket_draft"] = draft_ticket(s, e, issue)
                    st.info("Draft prepared below. It does not diagnose the fault — "
                            "review and approve before saving.")
            draft = st.session_state.get("ticket_draft", {})
            with st.form("ticket_form"):
                c1, c2, c3 = st.columns(3)
                fault = c1.text_input("Error / fault code")
                priority = c2.selectbox("Priority", PRIORITIES, index=1)
                tech = c3.text_input("Assigned technician")
                refs = st.text_area("Document references", draft.get("document_references", ""))
                notes = st.text_area("Investigation notes", draft.get("investigation_notes", ""))
                approved = st.checkbox("Technician reviewed and approved this ticket")
                if st.form_submit_button("Save ticket"):
                    if not issue.strip():
                        st.error("Issue description is required.")
                    elif draft and not approved:
                        st.error("Review and approve the AI draft before saving.")
                    else:
                        t = create_ticket(s, equipment_id=e.id, department=e.department,
                                          issue_description=issue, fault_code=fault,
                                          priority=priority, assigned_technician=tech,
                                          reported_by=user["username"],
                                          document_references=refs, investigation_notes=notes)
                        audit(s, user["username"], "create_ticket", "ticket", t.id, user["id"])
                        st.session_state.pop("ticket_draft", None)
                        st.success(f"Ticket #{t.id} created (Open).")
                        st.rerun()
        with tab_list:
            status_f = st.selectbox("Filter status", [""] + TICKET_STATUSES)
            tickets = s.query(MaintenanceTicket).order_by(MaintenanceTicket.created_at.desc()).all()
            if status_f:
                tickets = [t for t in tickets if t.status == status_f]
            df_or_empty([{"ID": t.id, "Equipment": t.equipment.label, "Dept": t.department,
                          "Issue": t.issue_description[:60], "Code": t.fault_code,
                          "Priority": t.priority, "Technician": t.assigned_technician,
                          "Status": t.status, "Opened": str(t.created_at.date())}
                         for t in tickets], "No tickets.")
            if tickets:
                tlabels = {f"#{t.id} {t.issue_description[:50]}": t.id for t in tickets}
                t = s.get(MaintenanceTicket, tlabels[st.selectbox("Update ticket", list(tlabels))])
                with st.form("ticket_update"):
                    new_status = st.selectbox("Status", TICKET_STATUSES,
                                              index=TICKET_STATUSES.index(t.status))
                    tech = st.text_input("Assigned technician", t.assigned_technician)
                    inv = st.text_area("Investigation notes", t.investigation_notes)
                    res = st.text_area("Resolution notes", t.resolution_notes)
                    if st.form_submit_button("Update ticket"):
                        set_status(s, t, new_status)
                        t.assigned_technician, t.investigation_notes, t.resolution_notes = tech, inv, res
                        audit(s, user["username"], "update_ticket", "ticket", t.id, user["id"])
                        st.success("Ticket updated.")
                        st.rerun()
                if t.document_references:
                    st.markdown("**Document references**\n\n" + t.document_references)
