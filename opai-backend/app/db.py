"""Database session. On Postgres every transaction is switched to the `authenticated` role with the user's id,
so Supabase Row-Level Security applies as a second wall behind the app-level `user_id` filters."""
import json

from fastapi import Depends
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .core.auth import get_current_user
from .core.config import get_settings

_url = get_settings().db_url
_pg = {} if _url.startswith("sqlite") else {"pool_size": 5, "max_overflow": 5, "pool_recycle": 300, "pool_timeout": 20}
engine = create_engine(_url, pool_pre_ping=True, **_pg,
                       connect_args={"check_same_thread": False} if _url.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


@event.listens_for(Session, "after_begin")
def _apply_rls_context(session, transaction, connection):
    uid = session.info.get("uid")
    if uid and connection.dialect.name == "postgresql":
        claims = json.dumps({"sub": uid, "role": "authenticated"})
        connection.exec_driver_sql(
            "select set_config('request.jwt.claims', %s, true), set_config('role', 'authenticated', true)", (claims,)
        )


def get_db(user: dict = Depends(get_current_user)):
    db = SessionLocal()
    db.info["uid"] = user["uid"]
    try:
        yield db
    finally:
        db.close()


def get_db_server(user: dict = Depends(get_current_user)):
    """Session WITHOUT the per-user RLS role. Only for server-only tables (Gmail tokens) that no client may ever read;
    those tables have RLS on and no policies. Callers MUST filter by the verified uid themselves."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
