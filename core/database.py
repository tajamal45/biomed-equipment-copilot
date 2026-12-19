"""Engine/session management, DB init, audit logging, first-admin seeding."""
from __future__ import annotations
import os
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.config import DATABASE_URL, get_secret
from core.logging_config import get_logger
from database.models import AuditLog, Base, User

log = get_logger(__name__)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@contextmanager
def get_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def audit(session, username: str, action: str, entity_type: str = "", entity_id=None, user_id=None):
    session.add(AuditLog(username=username or "", action=action, entity_type=entity_type,
                         entity_id=entity_id, user_id=user_id))


def init_db() -> None:
    Base.metadata.create_all(engine)
    with get_session() as s:
        if s.query(User).count() == 0:
            from core.security import hash_password
            pw = get_secret("ADMIN_PASSWORD") or "admin123"
            s.add(User(username=get_secret("ADMIN_USERNAME") or "admin",
                       password_hash=hash_password(pw), role="Administrator"))
            log.warning("Seeded first administrator account. Change the password immediately.")
