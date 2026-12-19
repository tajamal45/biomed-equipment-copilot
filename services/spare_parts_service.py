from core.security import normalize_model
from database.models import SparePart


def search_parts(session, query="", model="", manufacturer=""):
    rows = session.query(SparePart).order_by(SparePart.part_number).all()
    def ok(p):
        hay = f"{p.part_number} {p.part_name} {p.manufacturer} {p.compatible_model}".lower()
        return ((not query or query.lower() in hay)
                and (not model or normalize_model(p.compatible_model) == normalize_model(model))
                and (not manufacturer or p.manufacturer == manufacturer))
    return [p for p in rows if ok(p)]
