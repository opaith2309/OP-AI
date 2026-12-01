from contextlib import asynccontextmanager

import logging

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (registers tables)
from .core import startup
from .core.config import allowed_origins, get_settings
from .core.hardening import Harden
from .db import Base, SessionLocal, engine
from sqlalchemy import inspect, text
from .modules.admin.router import router as admin
from .modules.membership.router import router as membership
from .modules.payments.router import router as payments
from .modules.second_brain.router import router as second_brain
from .modules.briefing.router import router as briefing
from .modules.radar.router import router as radar
from .modules.research.router import router as research
from .modules.graph.router import router as personal_graph
from .modules.passport.router import router as passport
from .modules.academics.ai import router as academics_ai
from .modules.academics.router import router as academics
from .modules.account.router import router as account
from .modules.gmail.router import router as gmail
from .modules.iitmail.router import router as iitmail
from .modules.karna.router import router as karna
from .modules.projects.router import router as projects
from .modules.karna.rag import router as knowledge
from .modules.resume.router import router as resume
from .modules.storage.router import router as storage
from .modules.userdata.router import router as userdata


@asynccontextmanager
async def lifespan(_: FastAPI):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    startup.report(get_settings())
    if engine.dialect.name == "sqlite":  # local dev only. Postgres schema comes from supabase/migrations/*.sql
        Base.metadata.create_all(engine)
        if "sources" not in {c["name"] for c in inspect(engine).get_columns("messages")}:
            with engine.begin() as conn:
                conn.exec_driver_sql("ALTER TABLE messages ADD COLUMN sources JSON NOT NULL DEFAULT '[]'")
    yield


s = get_settings()
app = FastAPI(title="OPAI API", lifespan=lifespan,
              docs_url="/docs" if s.app_env != "production" else None, redoc_url=None, openapi_url=None if s.app_env == "production" else "/openapi.json")
app.add_middleware(Harden)  # added BEFORE CORS so it sits inside it: crash responses still get CORS headers
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins(s), allow_credentials=True,
                   allow_methods=["*"], allow_headers=["Authorization", "Content-Type"], expose_headers=["X-Request-ID"])
for r in (account, userdata, gmail, iitmail, karna, knowledge, academics, academics_ai, projects, storage, resume, admin, membership, payments, second_brain, briefing, radar, research, passport, personal_graph):
    app.include_router(r)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/ready")
def ready(response: Response):
    """Health says the process is up; ready says it can actually reach the database (for Render and uptime monitors)."""
    try:
        with SessionLocal() as db:
            db.execute(text("select 1"))
        return {"ok": True, "db": True}
    except Exception:
        logging.getLogger("opai").exception("readiness check failed")
        response.status_code = 503
        return {"ok": False, "db": False}
