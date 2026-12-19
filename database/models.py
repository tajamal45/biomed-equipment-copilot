"""SQLAlchemy models. Normalized, with relationships, constraints and indexes."""
from __future__ import annotations
from datetime import date, datetime, timezone
from sqlalchemy import (Boolean, Date, DateTime, ForeignKey, Index, Integer,
                        String, Text, UniqueConstraint)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[str] = mapped_column(String(40), default="Biomedical Engineer")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Equipment(Base):
    __tablename__ = "equipment"
    __table_args__ = (UniqueConstraint("manufacturer", "model_number", "serial_number",
                                       name="uq_equipment_identity"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    equipment_name: Mapped[str] = mapped_column(String(200), index=True)
    category: Mapped[str] = mapped_column(String(80), default="Other")
    manufacturer: Mapped[str] = mapped_column(String(120), index=True)
    model_number: Mapped[str] = mapped_column(String(120), index=True)
    serial_number: Mapped[str] = mapped_column(String(120), default="", index=True)
    department: Mapped[str] = mapped_column(String(120), default="", index=True)
    location: Mapped[str] = mapped_column(String(200), default="")
    installation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="In service", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    tickets = relationship("MaintenanceTicket", back_populates="equipment", cascade="all, delete-orphan")
    pm_plans = relationship("PreventiveMaintenance", back_populates="equipment", cascade="all, delete-orphan")

    @property
    def label(self) -> str:
        return f"#{self.id} · {self.equipment_name} — {self.manufacturer} {self.model_number}"


class Manual(Base):
    __tablename__ = "manuals"
    __table_args__ = (Index("ix_manual_model", "manufacturer", "model_number"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300), index=True)
    manufacturer: Mapped[str] = mapped_column(String(120), index=True)
    model_number: Mapped[str] = mapped_column(String(120), index=True)
    revision: Mapped[str] = mapped_column(String(60), default="")
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    document_type: Mapped[str] = mapped_column(String(60), default="Service manual")
    file_path: Mapped[str] = mapped_column(String(500), default="")
    file_hash: Mapped[str] = mapped_column(String(64), default="", index=True)
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    processing_status: Mapped[str] = mapped_column(String(40), default="Pending", index=True)
    processing_error: Mapped[str] = mapped_column(Text, default="")
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)
    uploaded_by: Mapped[str] = mapped_column(String(80), default="")
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    chunks = relationship("ManualChunk", back_populates="manual", cascade="all, delete-orphan")


class ManualChunk(Base):
    __tablename__ = "manual_chunks"
    __table_args__ = (Index("ix_chunk_manual_page", "manual_id", "page_number"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    manual_id: Mapped[int] = mapped_column(ForeignKey("manuals.id", ondelete="CASCADE"), index=True)
    page_number: Mapped[int] = mapped_column(Integer)
    section_heading: Mapped[str] = mapped_column(String(300), default="")
    chunk_text: Mapped[str] = mapped_column(Text)
    embedding_reference: Mapped[str] = mapped_column(String(120), default="")
    manual = relationship("Manual", back_populates="chunks")


class MaintenanceTicket(Base):
    __tablename__ = "maintenance_tickets"
    id: Mapped[int] = mapped_column(primary_key=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id", ondelete="CASCADE"), index=True)
    department: Mapped[str] = mapped_column(String(120), default="")
    issue_description: Mapped[str] = mapped_column(Text)
    fault_code: Mapped[str] = mapped_column(String(80), default="")
    priority: Mapped[str] = mapped_column(String(20), default="Medium", index=True)
    assigned_technician: Mapped[str] = mapped_column(String(120), default="", index=True)
    reported_by: Mapped[str] = mapped_column(String(80), default="")
    status: Mapped[str] = mapped_column(String(30), default="Open", index=True)
    investigation_notes: Mapped[str] = mapped_column(Text, default="")
    document_references: Mapped[str] = mapped_column(Text, default="")
    resolution_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    equipment = relationship("Equipment", back_populates="tickets")


class SparePart(Base):
    __tablename__ = "spare_parts"
    __table_args__ = (Index("ix_part_model", "manufacturer", "compatible_model"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    part_number: Mapped[str] = mapped_column(String(120), index=True)
    part_name: Mapped[str] = mapped_column(String(200))
    manufacturer: Mapped[str] = mapped_column(String(120), index=True)
    compatible_model: Mapped[str] = mapped_column(String(120), index=True)
    manual_id: Mapped[int | None] = mapped_column(ForeignKey("manuals.id", ondelete="SET NULL"), nullable=True)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    document_revision: Mapped[str] = mapped_column(String(60), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    availability_status: Mapped[str] = mapped_column(String(60), default="Unknown — verify with supplier")
    manual = relationship("Manual")


class PreventiveMaintenance(Base):
    __tablename__ = "preventive_maintenance"
    id: Mapped[int] = mapped_column(primary_key=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id", ondelete="CASCADE"), index=True)
    task_name: Mapped[str] = mapped_column(String(250))
    frequency: Mapped[str] = mapped_column(String(80), default="")  # set by authorized staff only
    scheduled_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_completed_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    next_due_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    assigned_technician: Mapped[str] = mapped_column(String(120), default="", index=True)
    status: Mapped[str] = mapped_column(String(30), default="Scheduled", index=True)
    manual_reference: Mapped[str] = mapped_column(String(300), default="")
    technician_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    equipment = relationship("Equipment", back_populates="pm_plans")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    username: Mapped[str] = mapped_column(String(80), default="")
    action: Mapped[str] = mapped_column(String(120), index=True)
    entity_type: Mapped[str] = mapped_column(String(60), default="")
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
