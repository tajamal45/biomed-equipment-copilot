from core.security import normalize_model
from database.models import Equipment


def list_equipment(session, search="", manufacturer="", model="", department=""):
    rows = session.query(Equipment).order_by(Equipment.equipment_name).all()
    def ok(e):
        hay = f"{e.equipment_name} {e.manufacturer} {e.model_number} {e.serial_number} {e.department}".lower()
        return ((not search or search.lower() in hay)
                and (not manufacturer or e.manufacturer == manufacturer)
                and (not model or normalize_model(e.model_number) == normalize_model(model))
                and (not department or e.department == department))
    return [e for e in rows if ok(e)]


def duplicate_exists(session, manufacturer, model, serial, exclude_id=None) -> bool:
    if not serial:
        return False
    for e in session.query(Equipment).all():
        if exclude_id and e.id == exclude_id:
            continue
        if (normalize_model(e.manufacturer) == normalize_model(manufacturer)
                and normalize_model(e.model_number) == normalize_model(model)
                and e.serial_number.strip().lower() == serial.strip().lower()):
            return True
    return False
