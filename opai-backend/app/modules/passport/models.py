from datetime import datetime
from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from ...db import Base
from ...models import UUID, JSONType, _now


class StudentPassport(Base):
    """Server-only private draft and explicitly published, sanitized snapshot."""
    __tablename__ = 'student_passports'
    user_id: Mapped[str] = mapped_column(UUID, primary_key=True)
    draft: Mapped[dict] = mapped_column(JSONType)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    handle: Mapped[str | None] = mapped_column(String(40), unique=True)
    published: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
