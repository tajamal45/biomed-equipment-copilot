import os
from core.config import UPLOAD_DIR
from core.security import normalize_model, safe_filename, validate_pdf
from database.models import Manual
from document_processing.indexing import file_hash, index_manual


def add_manual(session, *, title, manufacturer, model_number, revision, publication_date,
               document_type, filename, data: bytes, uploaded_by, replace_current=False):
    """Validate, dedupe by hash, save file, index. Returns (manual, message)."""
    err = validate_pdf(filename, data)
    if err:
        return None, err
    h = file_hash(data)
    existing = session.query(Manual).filter_by(file_hash=h).first()
    if existing:
        return existing, f"Duplicate: identical file already indexed as '{existing.title}'."
    manual = Manual(title=title, manufacturer=manufacturer, model_number=model_number,
                    revision=revision, publication_date=publication_date,
                    document_type=document_type, file_hash=h, uploaded_by=uploaded_by,
                    processing_status="Processing")
    session.add(manual)
    session.flush()
    path = UPLOAD_DIR / f"{manual.id}_{safe_filename(filename)}"
    path.write_bytes(data)
    manual.file_path = str(path)
    if replace_current:
        for m in session.query(Manual).all():
            if (m.id != manual.id and normalize_model(m.manufacturer) == normalize_model(manufacturer)
                    and normalize_model(m.model_number) == normalize_model(model_number)
                    and m.document_type == document_type):
                m.is_current = False
    try:
        n = index_manual(session, manual, data)
        msg = f"Indexed {n} chunks from {manual.page_count} pages." if n else manual.processing_error
    except Exception as e:
        manual.processing_status = "Failed"
        manual.processing_error = f"Processing failed: {type(e).__name__}"
        msg = manual.processing_error
    return manual, msg


def delete_manual(session, manual: Manual):
    if manual.file_path and os.path.exists(manual.file_path):
        try:
            os.remove(manual.file_path)
        except OSError:
            pass
    session.delete(manual)  # chunks cascade
