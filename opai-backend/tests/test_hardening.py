"""Production behaviour: crashes stay readable, headers are safe, big bodies are refused, config mistakes are named,
and the privacy promises (export, delete) work even when optional services are not set up."""
import json
from types import SimpleNamespace

from app.core.startup import config_warnings
from app.db import SessionLocal
from app.integrations.r2 import get_r2_optional
from app.main import app
from app.models import Document, Message, UserData

from .test_isolation import A, B, UA, UB, c  # noqa: F401


def boom():
    raise RuntimeError("secret internal detail")


app.add_api_route("/__boom", boom)


def test_crash_returns_json_with_cors_and_request_id_and_no_internals(c):
    origin = "http://localhost:5173"
    r = c.get("/__boom", headers={"Origin": origin, "X-Request-ID": "abc-123"})
    assert r.status_code == 500 and r.json()["request_id"] == "abc-123"
    assert "secret internal detail" not in r.text
    assert r.headers["access-control-allow-origin"] == origin  # the browser must see this as a normal error, not a CORS failure
    assert r.headers["x-request-id"] == "abc-123"


def test_safe_headers_and_request_id_sanitised(c):
    r = c.get("/health", headers={"X-Request-ID": "bad id\r\n<script>"})
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["x-request-id"] == "badidscript"  # only safe characters survive
    assert "x-request-id" in c.get("/health").headers


def test_oversized_body_refused_before_any_route(c):
    r = c.put("/data/opai-x", content=b"x" * (3 * 1024 * 1024 + 10), headers={**A, "Content-Type": "application/json"})
    assert r.status_code == 413 and r.json()["detail"] == "Request is too large."


def test_ready_checks_database(c):
    assert c.get("/ready").json() == {"ok": True, "db": True}


def test_config_warnings_name_the_real_mistakes():
    base = dict(app_env="production", frontend_url="https://x.vercel.app", supabase_url="https://abc.supabase.co", db_url="postgresql://x",
                groq_api_key="k", google_client_id="", google_client_secret="", token_encryption_key="", r2_account_id="", r2_access_key_id="", r2_secret_access_key="")
    assert config_warnings(SimpleNamespace(**base)) == []
    bad = lambda **kw: " ".join(config_warnings(SimpleNamespace(**{**base, **kw})))  # noqa: E731
    assert "FRONTEND_URL" in bad(frontend_url="https://x.vercel.app/")
    assert "/rest/v1" in bad(supabase_url="https://abc.supabase.co/rest/v1/")
    assert "SQLite" in bad(db_url="sqlite:///x.db")
    assert "GROQ_API_KEY" in bad(groq_api_key="")
    assert "GOOGLE_CLIENT_SECRET" in bad(google_client_id="id") and "TOKEN_ENCRYPTION_KEY" in bad(google_client_id="id")
    assert "valid Fernet" in bad(google_client_id="i", google_client_secret="s", token_encryption_key="nope")
    assert "R2_ACCESS_KEY_ID" in bad(r2_account_id="a")


def test_export_contains_only_my_data_and_no_secrets(c):
    c.put("/data/opai-today-v1", json={"value": {"tasks": ["mine"]}}, headers=A)
    c.put("/data/opai-today-v1", json={"value": {"tasks": ["theirs"]}}, headers=B)
    cid = c.post("/karna/conversations", headers=A).json()["id"]
    with SessionLocal() as db:
        db.add(Message(conversation_id=cid, user_id=UA, role="user", content="my question"))
        db.commit()
    r = c.get("/me/export", headers=A)
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    body = r.json()
    assert body["pages"] == {"opai-today-v1": {"tasks": ["mine"]}}
    assert body["conversations"][0]["messages"][0]["content"] == "my question"
    assert "theirs" not in r.text and "object_key" not in r.text and "refresh" not in r.text.lower()
    assert c.get("/me/export").status_code in (401, 422)


def test_delete_account_works_when_file_storage_is_not_configured(c):
    up = c.post("/storage/upload-url", json={"filename": "cv.pdf", "content_type": "application/pdf", "size": 4, "module": "resumes"}, headers=A)
    assert up.status_code == 201
    c.put("/data/opai-x1", json={"value": {"a": 1}}, headers=A)
    app.dependency_overrides[get_r2_optional] = lambda: None  # R2 not set up
    assert c.delete("/me", headers=A).status_code == 204
    with SessionLocal() as db:
        assert db.query(Document).filter_by(user_id=UA).count() == 0 and db.query(UserData).filter_by(user_id=UA).count() == 0


def test_cors_allows_www_and_bare_domain_and_extra_origins_but_not_strangers():
    from app.core.config import allowed_origins
    S = lambda f, e="": SimpleNamespace(frontend_url=f, cors_origins=e)  # noqa: E731
    assert allowed_origins(S("https://opai.live")) == ["https://opai.live", "https://www.opai.live"]
    assert allowed_origins(S("https://www.opai.live/")) == ["https://www.opai.live", "https://opai.live"]
    assert allowed_origins(S("https://opai-final.vercel.app", " https://opai.live/ ,junk")) == ["https://opai-final.vercel.app", "https://opai.live", "https://www.opai.live"]
    assert allowed_origins(S("http://localhost:5173")) == ["http://localhost:5173"]
    assert "https://evil.com" not in allowed_origins(S("https://opai.live"))


def test_preflight_from_www_site_is_accepted(c, monkeypatch):
    # the real app is built at import time, so check the middleware config the app was built with
    from app.core.config import allowed_origins, get_settings
    assert "https://www.opai.live" in allowed_origins(SimpleNamespace(frontend_url="https://opai.live", cors_origins=""))
    r = c.options("/data", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"})
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert c.options("/data", headers={"Origin": "https://evil.com", "Access-Control-Request-Method": "GET"}).status_code == 400
