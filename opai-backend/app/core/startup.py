"""Checks the environment once at start and says, in plain words, what is wrong. Misconfiguration was the cause of most
of the early deployment failures (SUPABASE_URL with /rest/v1/, missing tables, half-set Gmail keys), so we name it in the logs."""
import logging
from urllib.parse import urlparse

from cryptography.fernet import Fernet

log = logging.getLogger("opai")


def config_warnings(s) -> list[str]:
    w: list[str] = []
    u = urlparse(s.frontend_url)
    if u.path not in ("", "/") or s.frontend_url.endswith("/"):
        w.append("FRONTEND_URL must be the bare site address with no trailing slash or path, e.g. https://example.vercel.app (CORS and the Gmail redirect depend on it).")
    if s.app_env == "production" and u.scheme != "https":
        w.append("FRONTEND_URL should start with https:// in production.")
    if s.supabase_url and ("/rest/v1" in s.supabase_url or "/auth/v1" in s.supabase_url or s.supabase_url.endswith("/")):
        w.append("SUPABASE_URL must be just https://<project>.supabase.co (no /rest/v1/, no trailing slash); login verification is built from it.")
    if not s.supabase_url:
        w.append("SUPABASE_URL is not set: every signed-in request will be rejected.")
    if s.app_env == "production" and s.db_url.startswith("sqlite"):
        w.append("DATABASE_URL is not set, so the app is using a throwaway SQLite file. Use the Supabase pooler string.")
    if not s.groq_api_key:
        w.append("GROQ_API_KEY is not set: KARNA, Resume Lab AI, Academics AI and IIT Mail lines are switched off.")
    gm = {"GOOGLE_CLIENT_ID": s.google_client_id, "GOOGLE_CLIENT_SECRET": s.google_client_secret, "TOKEN_ENCRYPTION_KEY": s.token_encryption_key}
    if any(gm.values()) and not all(gm.values()):
        w.append("Gmail sending is half configured; missing: " + ", ".join(k for k, v in gm.items() if not v) + ".")
    if s.token_encryption_key:
        try:
            Fernet(s.token_encryption_key.encode())
        except Exception:
            w.append("TOKEN_ENCRYPTION_KEY is not a valid Fernet key (generate one with Fernet.generate_key()).")
    r2 = {"R2_ACCOUNT_ID": s.r2_account_id, "R2_ACCESS_KEY_ID": s.r2_access_key_id, "R2_SECRET_ACCESS_KEY": s.r2_secret_access_key}
    if any(r2.values()) and not all(r2.values()):
        w.append("File storage is half configured; missing: " + ", ".join(k for k, v in r2.items() if not v) + ".")
    return w


def report(s) -> None:
    for line in config_warnings(s):
        log.warning("CONFIG: %s", line)
    log.info("features: ai=%s gmail=%s files=%s db=%s", bool(s.groq_api_key),
             bool(s.google_client_id and s.google_client_secret and s.token_encryption_key),
             bool(s.r2_account_id and s.r2_access_key_id and s.r2_secret_access_key), s.db_url.split(":")[0])
