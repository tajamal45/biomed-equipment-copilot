from datetime import date
import streamlit as st
from core.config import DOC_TYPES, MAX_UPLOAD_MB
from core.database import audit, get_session
from core.security import can
from core.ui import df_or_empty
from database.models import Manual, ManualChunk
from services.manual_service import add_manual, delete_manual


def render(user):
    st.title("Manual Library")
    st.caption("Manufacturer PDFs only. Every chunk stays linked to its manual and page; "
               "manuals are never merged across models.")
    with get_session() as s:
        if can(user["role"], "manage_manuals"):
            with st.expander("⬆ Upload manufacturer manual(s)", expanded=True):
                c1, c2, c3 = st.columns(3)
                manufacturer = c1.text_input("Manufacturer *")
                model = c2.text_input("Model number * (exact)")
                doc_type = c3.selectbox("Document type", DOC_TYPES)
                c1, c2, c3 = st.columns(3)
                revision = c1.text_input("Document revision")
                pub = c2.date_input("Publication date", date.today())
                replace = c3.checkbox("Replace current revision for this model/type")
                files = st.file_uploader(f"PDF files (max {MAX_UPLOAD_MB} MB each)",
                                         type=["pdf"], accept_multiple_files=True)
                if st.button("Upload & index"):
                    if not (manufacturer and model and files):
                        st.error("Manufacturer, exact model and at least one PDF are required.")
                    else:
                        for f in files:
                            with st.spinner(f"Extracting & indexing {f.name}…"):
                                manual, msg = add_manual(
                                    s, title=f.name.rsplit(".", 1)[0], manufacturer=manufacturer,
                                    model_number=model, revision=revision, publication_date=pub,
                                    document_type=doc_type, filename=f.name, data=f.getvalue(),
                                    uploaded_by=user["username"], replace_current=replace)
                            (st.success if manual else st.error)(f"{f.name}: {msg}")
                            if manual:
                                audit(s, user["username"], "upload_manual", "manual", manual.id, user["id"])
                        st.rerun()
        else:
            st.info("Your role can search manuals but not upload them.")
        search = st.text_input("Search manuals (title / manufacturer / model)")
        manuals = s.query(Manual).order_by(Manual.uploaded_at.desc()).all()
        if search:
            q = search.lower()
            manuals = [m for m in manuals if q in f"{m.title} {m.manufacturer} {m.model_number}".lower()]
        counts = {m.id: s.query(ManualChunk).filter_by(manual_id=m.id).count() for m in manuals}
        df_or_empty([{"ID": m.id, "Title": m.title, "Manufacturer": m.manufacturer,
                      "Model": m.model_number, "Type": m.document_type, "Rev.": m.revision,
                      "Pages": m.page_count, "Chunks": counts[m.id],
                      "Status": m.processing_status, "Current": m.is_current,
                      "Uploaded": str(m.uploaded_at.date())} for m in manuals],
                    "No manuals yet. Upload a manufacturer PDF above.")
        if manuals:
            labels = {f"#{m.id} {m.title} — {m.manufacturer} {m.model_number} (rev. {m.revision or 'n/a'})": m.id
                      for m in manuals}
            pick = st.selectbox("Manual details", list(labels))
            m = s.get(Manual, labels[pick])
            st.markdown(f"**{m.title}** · {m.document_type} · Published {m.publication_date or 'n/a'} · "
                        f"Status **{m.processing_status}** · {counts[m.id]} indexed chunks")
            if m.processing_error:
                st.warning(m.processing_error)
            page = st.number_input("Preview extracted text — page", 1, max(m.page_count, 1), 1)
            chunks = (s.query(ManualChunk).filter_by(manual_id=m.id, page_number=int(page)).all())
            for c in chunks:
                st.markdown(f"**p. {c.page_number} · {c.section_heading or '—'}**")
                st.write(c.chunk_text)
            if not chunks:
                st.info("No extracted text on this page.")
            if can(user["role"], "manage_manuals") and st.button("Delete this manual"):
                audit(s, user["username"], "delete_manual", "manual", m.id, user["id"])
                delete_manual(s, m)
                st.success("Manual and its indexed chunks deleted.")
                st.rerun()
