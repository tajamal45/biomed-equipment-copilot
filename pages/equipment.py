from datetime import date
import streamlit as st
from ai.retrieval import manuals_for_model
from core.config import CATEGORIES, EQUIPMENT_STATUSES
from core.database import audit, get_session
from core.security import can
from core.ui import df_or_empty
from database.models import Equipment
from services.equipment_service import duplicate_exists, list_equipment


def _form(s, user, existing=None):
    e = existing or Equipment()
    with st.form(f"eq_{e.id or 'new'}"):
        name = st.text_input("Equipment name *", e.equipment_name or "")
        c1, c2, c3 = st.columns(3)
        category = c1.selectbox("Category", CATEGORIES,
                                index=CATEGORIES.index(e.category) if e.category in CATEGORIES else 0)
        manufacturer = c2.text_input("Manufacturer *", e.manufacturer or "")
        model = c3.text_input("Model number * (exact)", e.model_number or "")
        c1, c2, c3 = st.columns(3)
        serial = c1.text_input("Serial number", e.serial_number or "")
        dept = c2.text_input("Department", e.department or "")
        location = c3.text_input("Location", e.location or "")
        c1, c2 = st.columns(2)
        installed = c1.date_input("Installation date", e.installation_date or date.today())
        status = c2.selectbox("Status", EQUIPMENT_STATUSES,
                              index=EQUIPMENT_STATUSES.index(e.status) if e.status in EQUIPMENT_STATUSES else 0)
        if st.form_submit_button("Save equipment"):
            if not (name and manufacturer and model):
                st.error("Name, manufacturer and exact model number are required.")
                return
            if duplicate_exists(s, manufacturer, model, serial, e.id):
                st.error("Duplicate: same manufacturer + model + serial number already exists.")
                return
            e.equipment_name, e.category, e.manufacturer, e.model_number = name, category, manufacturer, model
            e.serial_number, e.department, e.location = serial, dept, location
            e.installation_date, e.status = installed, status
            if not e.id:
                s.add(e)
            s.flush()
            audit(s, user["username"], "save_equipment", "equipment", e.id, user["id"])
            st.success(f"Saved {e.label}. Model identity is exact — manuals must match this model.")
            st.rerun()


def render(user):
    st.title("Equipment Registry")
    with get_session() as s:
        all_eq = s.query(Equipment).all()
        c1, c2, c3, c4 = st.columns(4)
        search = c1.text_input("Search")
        mfr = c2.selectbox("Manufacturer", [""] + sorted({e.manufacturer for e in all_eq}))
        model = c3.text_input("Model (exact)")
        dept = c4.selectbox("Department", [""] + sorted({e.department for e in all_eq if e.department}))
        rows = list_equipment(s, search, mfr, model, dept)
        df_or_empty([{"ID": e.id, "Equipment": e.equipment_name, "Category": e.category,
                      "Manufacturer": e.manufacturer, "Model": e.model_number,
                      "Serial": e.serial_number, "Department": e.department,
                      "Location": e.location, "Installed": str(e.installation_date or ""),
                      "Status": e.status} for e in rows], "No equipment matches.")
        if can(user["role"], "manage_equipment"):
            with st.expander("➕ Add equipment"):
                _form(s, user)
        if rows:
            labels = {e.label: e.id for e in rows}
            pick = st.selectbox("View / edit equipment", list(labels))
            e = s.get(Equipment, labels[pick])
            manuals = manuals_for_model(s, e.manufacturer, e.model_number)
            st.markdown(f"**{e.label}** · {e.department} · {e.location} · Status: {e.status}")
            st.markdown("**Associated manuals (exact model):** " +
                        (", ".join(f"{m.title} (rev. {m.revision or 'n/a'})" for m in manuals)
                         or "none — upload one in Manual Library"))
            st.markdown("**Maintenance history**")
            df_or_empty([{"Ticket": t.id, "Issue": t.issue_description[:70], "Status": t.status,
                          "Opened": str(t.created_at.date()),
                          "Completed": str(t.completed_at.date()) if t.completed_at else ""}
                         for t in e.tickets], "No tickets for this equipment.")
            df_or_empty([{"PM task": p.task_name, "Next due": str(p.next_due_date or ""),
                          "Status": p.status} for p in e.pm_plans], "No PM plans.")
            if can(user["role"], "manage_equipment"):
                with st.expander("✏ Edit this equipment"):
                    _form(s, user, e)
                if st.button("Delete this equipment", type="secondary"):
                    audit(s, user["username"], "delete_equipment", "equipment", e.id, user["id"])
                    s.delete(e)
                    st.success("Deleted.")
                    st.rerun()
