"""Read-only aggregate operations console. Never returns private rows or credentials."""
import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...core.auth import get_current_user
from ...core.config import get_settings
from ...db import SessionLocal
from ...models import Profile, Document, Message, Conversation, SentMail, ResumeWorkspace, Project, KnowledgeSource, GmailConnection

router = APIRouter(prefix='/admin', tags=['admin'])
log = logging.getLogger('opai.admin')


def require_admin(user: dict = Depends(get_current_user)) -> str:
    # Only immutable, verified Supabase account IDs from server configuration qualify.
    try:
        allowed = {str(uuid.UUID(value.strip())) for value in get_settings().admin_user_ids.split(',') if value.strip()}
    except ValueError:
        log.error('Invalid admin UUID configuration; admin console disabled')
        allowed = set()
    if user['uid'] not in allowed:
        raise HTTPException(403, 'Administrator access required')
    return user['uid']


def admin_db(uid: str = Depends(require_admin)):
    # Intentionally use server role for aggregate queries only, never for user endpoints.
    with SessionLocal() as db:
        yield db


@router.get('/overview')
def overview(uid: str = Depends(require_admin), db: Session = Depends(admin_db)):
    now = datetime.now(timezone.utc)
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month = day.replace(day=1)
    week = day - timedelta(days=6)

    def count(model, *conditions):
        return int(db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0)

    data = {
        'profiles': count(Profile),
        'new_profiles_7d': count(Profile, Profile.created_at >= week),
        'stored_file_bytes': int(db.scalar(select(func.coalesce(func.sum(Document.size_bytes), 0)).where(Document.status == 'ready')) or 0),
        'stored_files': count(Document, Document.status == 'ready'),
        'pending_files': count(Document, Document.status == 'pending'),
        'conversations': count(Conversation),
        'karna_messages_today': count(Message, Message.role == 'user', Message.created_at >= day),
        'emails_today': count(SentMail, SentMail.sent_at >= day),
        'emails_this_month': count(SentMail, SentMail.sent_at >= month),
        'resume_workspaces': count(ResumeWorkspace),
        'projects': count(Project),
        'knowledge_sources': count(KnowledgeSource),
        'gmail_connections': count(GmailConnection),
    }
    log.info('Admin aggregate overview accessed by %s', uid)
    return {'as_of': now.isoformat(), 'period_timezone': 'UTC', 'metrics': data,
            'billing_available': False, 'revenue': None, 'active_paid_subscriptions': None,
            'api_cost': None, 'error_count': None, 'feedback_count': None}
