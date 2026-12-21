from datetime import datetime
from sqlalchemy import DateTime, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column
from ...db import Base

class MembershipGrant(Base):
    __tablename__ = 'membership_grants'
    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True)
    plan: Mapped[str] = mapped_column(String(16))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    granted_by: Mapped[str] = mapped_column(Uuid(as_uuid=False))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class UsageCounter(Base):
    __tablename__ = 'membership_usage'
    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True)
    metric: Mapped[str] = mapped_column(String(24), primary_key=True)
    period: Mapped[str] = mapped_column(String(10), primary_key=True)
    used: Mapped[int] = mapped_column(Integer, default=0)
