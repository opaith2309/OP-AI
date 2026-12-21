from datetime import datetime
from sqlalchemy import DateTime, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column
from ...db import Base

class ManualPayment(Base):
    __tablename__ = 'manual_payments'
    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), index=True)
    plan: Mapped[str] = mapped_column(String(16))
    amount_inr: Mapped[int] = mapped_column(Integer)
    payee: Mapped[str] = mapped_column(String(150))
    payee_name: Mapped[str] = mapped_column(String(150))
    status: Mapped[str] = mapped_column(String(16), index=True)
    reference: Mapped[str | None] = mapped_column(String(32))
    verified_reference: Mapped[str | None] = mapped_column(String(32), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[str | None] = mapped_column(Uuid(as_uuid=False))
    note: Mapped[str | None] = mapped_column(String(400))
    access_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
