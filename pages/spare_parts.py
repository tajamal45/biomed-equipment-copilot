import streamlit as st
from core.database import audit, get_session
from core.security import can
from core.ui import df_or_empty
from database.models import Manual, SparePart
from services.spare_parts_service import search_parts


def render(user):
    st.title("Spare Parts Reference")
    st.caption("Documentation-based only. Part numbers are never generated or guessed, "
               "and no substitutions are recommended. Every entry needs a manual + page.")
    with get_session() as s:
        c1, c2, c3 = st.columns(3)
        q = c1.text_input("Search part number / name")
        model = c2.text_input("Compatible model (exact)")
        mfrs = sorted({p.manufacturer for p in s.query(SparePart).all()})
        mfr = c3.selectbox("Manufacturer", [""] + mfrs)
        parts = search_parts(s, q, model, mfr)
        df_or_empty([{"Part number": p.part_number, "Part": p.part_name,
                      "Manufacturer": p.manufacturer, "Model": p.compatible_model,
                      "Manual": p.manual.title if p.manual else "", "Page": p.page_number,
                      "Rev.": p.document_revision, "Availability": p.availability_status,
                      "Description": p.description} for p in parts],
                    "No documented spare parts match. Add entries from the parts catalogue below.")
        if can(user["role"], "manage_parts"):
            manuals = s.query(Manual).filter_by(is_current=True).all()
            with st.expander("➕ Add documented spare part"):
                if not manuals:
                    st.info("Upload a manual / parts catalogue first — a source is required.")
                else:
                    with st.form("part_form"):
                        mlabels = {f"{m.title} — {m.manufacturer} {m.model_number}": m.id for m in manuals}
                        mpick = st.selectbox("Source manual *", list(mlabels))
                        c1, c2 = st.columns(2)
                        part_number = c1.text_input("Part number * (as printed in manual)")
                        part_name = c2.text_input("Part name *")
                        page = c1.number_input("Manual page *", 1, 100000, 1)
                        avail = c2.text_input("Availability status", "Unknown — verify with supplier")
                        desc = st.text_area("Description")
                        if st.form_submit_button("Save spare part"):
                            if not (part_number and part_name):
                                st.error("Part number and name are required.")
                            else:
                                m = s.get(Manual, mlabels[mpick])
                                p = SparePart(part_number=part_number, part_name=part_name,
                                              manufacturer=m.manufacturer,
                                              compatible_model=m.model_number, manual_id=m.id,
                                              page_number=int(page), document_revision=m.revision,
                                              description=desc, availability_status=avail)
                                s.add(p); s.flush()
                                audit(s, user["username"], "add_spare_part", "spare_part", p.id, user["id"])
                                st.success("Saved with its manual reference.")
                                st.rerun()
