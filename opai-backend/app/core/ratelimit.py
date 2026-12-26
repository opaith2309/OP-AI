"""Process-local per-account limits. Use shared storage for multi-worker deployments."""
from collections import deque
from contextlib import contextmanager
from threading import Lock
from time import monotonic
from fastapi import Depends, HTTPException
from .auth import current_uid
from .config import get_settings

_hits = {}
_lock = Lock()


def _reserve_window(key, label):
    now = monotonic()
    s = get_settings()
    with _lock:
        for k in list(_hits):
            if not _hits[k] or now - _hits[k][-1] >= 86400:
                del _hits[k]
        q = _hits.setdefault(key, deque())
        while q and now - q[0] >= 86400:
            q.popleft()
        if len(q) >= s.ai_per_day:
            raise HTTPException(429, f'Rolling 24-hour {label} safety limit reached. Try again later.')
        if sum(now - t < 60 for t in q) >= s.ai_per_minute:
            raise HTTPException(429, f'Too many {label} requests. Try again in a minute.')
        q.append(now)
    return now


def reserve_ai(uid):
    now = _reserve_window(uid, 'AI')
    from ..modules.membership.service import consume_ai
    try:
        return now, consume_ai(uid)
    except Exception:
        refund_ai(uid, (now, None))
        raise


def refund_ai(uid, reservation):
    timestamp, day = reservation
    with _lock:
        hits = _hits.get(uid)
        if hits and timestamp in hits:
            hits.remove(timestamp)
    from ..modules.membership.service import refund_ai as refund_plan
    refund_plan(uid, day)


@contextmanager
def ai_request(uid):
    """Refund failed shared AI calls, including validation failures and explicit SSE errors."""
    _attempt(uid, 'ai')
    reservation = reserve_ai(uid)

    def refund_once():
        nonlocal reservation
        if reservation is not None:
            token, reservation = reservation, None
            refund_ai(uid, token)

    try:
        yield refund_once
    except BaseException:
        refund_once()
        raise


def github_guard(uid: str = Depends(current_uid)):
    # Metadata imports never call the model. Keep a separate request limit.
    _reserve_window(('github', uid), 'GitHub import')
    return uid


# Separate burst protection for failed chat attempts and local document parsing.
_attempts = {}


def _attempt(uid, operation):
    now = monotonic()
    limit = max(12, 2 * get_settings().ai_per_minute)
    with _lock:
        for key in list(_attempts):
            if now - _attempts[key][-1] >= 60:
                del _attempts[key]
        q = _attempts.setdefault((uid, operation), deque())
        while q and now - q[0] >= 60:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, 'Too many attempts. Try again in a minute.')
        q.append(now)
    return uid


def upload_guard(uid: str = Depends(current_uid)):
    return _attempt(uid, 'upload')


def chat_guard(uid: str = Depends(current_uid)):
    return _attempt(uid, 'chat')
