from datetime import datetime, timezone

import requests
from fastapi import APIRouter, Depends, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select, inspect, update
from sqlalchemy.orm import Session

from ...core.auth import current_uid, get_current_user
from ...core.config import get_settings
from ...db import get_db, get_db_server
from ..gmail.router import revoke_and_forget
from ...integrations.r2 import get_r2_optional
from ...models import Conversation, Document, GmailConnection, KnowledgeSource, Message, Profile, SentMail, Subject, UserData, ResumeWorkspace

from ..membership.models import MembershipGrant, UsageCounter
from ..membership.service import snapshot
from ..payments.models import ManualPayment
from ..passport.models import StudentPassport

router = APIRouter(prefix="/me", tags=["account"])


class ProfileOut(BaseModel):
    user_id: str
    email: str | None
    display_name: str | None
    model_config = {"from_attributes": True}


class ProfileIn(BaseModel):
    display_name: str = Field(min_length=1, max_length=120)


@router.get("", response_model=ProfileOut)
def me(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.get(Profile, user["uid"])
    if not p:  # first login creates the account row
        p = Profile(user_id=user["uid"], email=user["email"], display_name=user["name"])
        db.add(p)
        db.commit()
    return p


@router.patch("", response_model=ProfileOut)
def update_me(body: ProfileIn, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    p = me(user, db)
    p.display_name = body.display_name
    db.commit()
    return p


@router.get("/membership")
def membership(uid: str = Depends(current_uid), db: Session = Depends(get_db), dbs: Session = Depends(get_db_server)):
    """Read-only usage for the authenticated owner. No billing or entitlement changes."""
    now = datetime.now(timezone.utc)
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month = day.replace(day=1)
    stored = db.scalar(select(func.coalesce(func.sum(Document.size_bytes), 0)).where(Document.user_id == uid, Document.status == "ready")) or 0
    emails = dbs.scalar(select(func.count()).select_from(SentMail).where(SentMail.user_id == uid, SentMail.sent_at >= month)) or 0
    messages = db.scalar(select(func.count()).select_from(Message).where(Message.user_id == uid, Message.role == "user", Message.created_at >= day)) or 0
    sources = db.scalar(select(func.count()).select_from(KnowledgeSource).where(KnowledgeSource.user_id == uid)) or 0
    result = snapshot(dbs, uid) if get_settings().membership_enabled else {"plan": "free", "paid_upgrades_available": False, "quotas_enforced": False}
    reserved = db.scalar(select(func.coalesce(func.sum(Document.size_bytes), 0)).where(Document.user_id == uid)) or 0
    return {**result, "reserved_file_bytes": int(reserved),
            "file_bytes": int(stored), "emails_logged_this_month": int(emails),
            "messages_saved_today": int(messages), "knowledge_sources": int(sources),
            "period_timezone": "UTC", "current_file_quota_bytes": result.get("limits", {}).get("storage_bytes", get_settings().storage_quota_mb * 1024 * 1024)}


@router.delete("", status_code=204)
def delete_account(uid: str = Depends(current_uid), db: Session = Depends(get_db), dbs: Session = Depends(get_db_server),
                   r2=Depends(get_r2_optional)):
    """Erases the user's files (R2), rows (Postgres) and, if configured, their Supabase login."""
    s = get_settings()
    for key in db.scalars(select(Document.object_key).where(Document.user_id == uid)).all():
        if r2 is None:
            break  # file storage is not set up, so there are no stored files to remove; the rows below still go
        try:
            r2.delete_object(Bucket=s.r2_bucket, Key=key)
        except Exception:
            pass  # best effort; orphaned objects live under users/<uid>/ and can be purged by prefix
    for model in (Message, Conversation, Subject, Document, UserData, Profile, KnowledgeSource, ResumeWorkspace):
        db.execute(delete(model).where(model.user_id == uid))
    db.commit()
    revoke_and_forget(dbs, uid)  # Gmail token + send log
    # Erase membership data even if the rollout flag has been turned off.
    for model in (MembershipGrant, UsageCounter):
        if inspect(dbs.connection()).has_table(model.__tablename__):
            dbs.execute(delete(model).where(model.user_id == uid))
    if inspect(dbs.connection()).has_table(ManualPayment.__tablename__):
        # Preserve minimal reconciliation records, but detach the deleted account.
        dbs.execute(update(ManualPayment).where(ManualPayment.user_id==uid).values(user_id=None))
    if inspect(dbs.connection()).has_table(StudentPassport.__tablename__):
        dbs.execute(delete(StudentPassport).where(StudentPassport.user_id == uid))
    dbs.commit()
    if s.supabase_service_role_key and s.supabase_url:  # the ONLY use of the service-role key
        requests.delete(f"{s.supabase_url.rstrip('/')}/auth/v1/admin/users/{uid}", timeout=10,
                        headers={"apikey": s.supabase_service_role_key,
                                 "Authorization": f"Bearer {s.supabase_service_role_key}"})
    return Response(status_code=204)


@router.get("/export")
def export_my_data(uid: str = Depends(current_uid), db: Session = Depends(get_db), dbs: Session = Depends(get_db_server)):
    """Everything OPAI holds about the signed-in user, as one JSON file (the privacy policy promises this).
    Never includes tokens, storage keys or anyone else's rows."""
    p = db.get(Profile, uid)
    convs = db.scalars(select(Conversation).where(Conversation.user_id == uid).order_by(Conversation.created_at)).all()
    msgs = db.scalars(select(Message).where(Message.user_id == uid).order_by(Message.created_at)).all()
    by_conv: dict[str, list] = {}
    for m in msgs:
        by_conv.setdefault(m.conversation_id, []).append({"role": m.role, "content": m.content, "at": m.created_at.isoformat() if m.created_at else None})
    gm = dbs.get(GmailConnection, uid)
    sent = dbs.scalars(select(SentMail).where(SentMail.user_id == uid).order_by(SentMail.sent_at)).all()
    resume = db.get(ResumeWorkspace, uid)
    body = {
        "resume_lab": {"data": resume.data, "versions": resume.versions} if resume else None,
        "profile": {"email": p.email, "display_name": p.display_name} if p else None,
        "pages": {r.key: r.value for r in db.scalars(select(UserData).where(UserData.user_id == uid)).all()},
        "conversations": [{"title": c.title, "created_at": c.created_at.isoformat() if c.created_at else None, "messages": by_conv.get(c.id, [])} for c in convs],
        "subjects": [{"name": x.name, "credits": x.credits, "grade": x.grade, "attendance_pct": x.attendance_pct} for x in db.scalars(select(Subject).where(Subject.user_id == uid)).all()],
        "files": [{"filename": d.filename, "module": d.module, "size_bytes": d.size_bytes, "type": d.content_type} for d in db.scalars(select(Document).where(Document.user_id == uid, Document.status == "ready")).all()],
        "gmail": {"connected_as": gm.google_email} if gm else None,
        "sent_mail": [{"to": x.to_addr, "subject": x.subject, "at": x.sent_at.isoformat() if x.sent_at else None} for x in sent],
    }
    if all(inspect(dbs.connection()).has_table(m.__tablename__) for m in (MembershipGrant, UsageCounter)):
        body["membership"] = snapshot(dbs, uid)
        body["membership"]["historical_usage"] = [{"metric":r.metric,"period":r.period,"used":r.used} for r in dbs.scalars(select(UsageCounter).where(UsageCounter.user_id==uid)).all()]
        grant = dbs.get(MembershipGrant, uid)
        body["membership"]["grant"] = {"plan":grant.plan,"expires_at":grant.expires_at.isoformat(),"updated_at":grant.updated_at.isoformat()} if grant else None
    if inspect(dbs.connection()).has_table(ManualPayment.__tablename__):
        from ..payments.router import view
        from fastapi.encoders import jsonable_encoder
        body['manual_payments'] = jsonable_encoder([view(p) for p in dbs.scalars(select(ManualPayment).where(ManualPayment.user_id==uid)).all()])
    if inspect(dbs.connection()).has_table(StudentPassport.__tablename__):
        passport = dbs.get(StudentPassport, uid)
        body["student_passport"] = {"draft": passport.draft, "handle": passport.handle, "published": passport.published} if passport else None
    return JSONResponse(body, headers={"Content-Disposition": 'attachment; filename="opai-my-data.json"'})
