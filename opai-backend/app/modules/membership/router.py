from datetime import timedelta
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, func, inspect, text
from sqlalchemy.orm import Session
from ...core.auth import current_uid
from ...core.config import get_settings
from ...db import get_db_server
from ...models import Profile, Document
from ..admin.router import require_admin, admin_db
from .models import MembershipGrant, UsageCounter
from .service import PLANS, now, snapshot, insert_for, periods

router = APIRouter(tags=['membership'])

@router.get('/membership/plans')
def plans():
    return {'plans':PLANS, 'checkout_available':False, 'quotas_enforced':get_settings().membership_enabled}

@router.get('/membership/usage')
def usage(uid: str = Depends(current_uid), db: Session = Depends(get_db_server)):
    if not get_settings().membership_enabled:
        return {'quotas_enforced':False,'paid_upgrades_available':False}
    result = snapshot(db,uid)
    result['reserved_file_bytes'] = int(db.scalar(select(func.coalesce(func.sum(Document.size_bytes),0)).where(Document.user_id==uid)) or 0)
    return result

class GrantIn(BaseModel):
    user_id: UUID
    plan: Literal['free','pro','pro_plus']
    days: int = Field(default=30, ge=1, le=366)

@router.post('/admin/membership/grant')
def grant(body: GrantIn, admin: str = Depends(require_admin), db: Session = Depends(admin_db)):
    if not get_settings().membership_enabled:
        raise HTTPException(409,'Membership enforcement is not enabled.')
    uid = str(body.user_id)
    if not db.get(Profile,uid):
        raise HTTPException(404,'User must have an existing OPAI profile.')
    at = now()
    # Do not let the complimentary-grant tool overwrite a verified paid period.
    from ..payments.models import ManualPayment
    if inspect(db.connection()).has_table(ManualPayment.__tablename__):
        if db.bind.dialect.name == 'postgresql':
            db.execute(text('select pg_advisory_xact_lock(hashtextextended(:key, 0))'), {'key':'opai-payment:'+uid})
        else:
            db.execute(text('BEGIN IMMEDIATE'))
        if db.scalar(select(ManualPayment.id).where(ManualPayment.user_id==uid, ManualPayment.status=='approved', ManualPayment.access_until>at).limit(1)):
            raise HTTPException(409,'Verified paid access cannot be overwritten by the complimentary grant tool.')
    if body.plan == 'free':
        row = db.get(MembershipGrant,uid)
        if row: db.delete(row)
    else:
        values = dict(user_id=uid,plan=body.plan,expires_at=at+timedelta(days=body.days),granted_by=admin,updated_at=at)
        stmt = insert_for(db)(MembershipGrant).values(**values)
        db.execute(stmt.on_conflict_do_update(index_elements=['user_id'],set_={k:v for k,v in values.items() if k!='user_id'}))
    db.commit()
    return {'user_id':uid, **snapshot(db,uid), 'billing':'manual_test_grant_no_payment'}


@router.get('/admin/membership/overview')
def overview(admin: str = Depends(require_admin), db: Session = Depends(admin_db)):
    if not get_settings().membership_enabled:
        return {'enabled':False}
    at = now(); day, month = periods(at)
    totals = dict(db.execute(select(MembershipGrant.plan,func.count()).where(MembershipGrant.expires_at>at).group_by(MembershipGrant.plan)).all())
    profiles = int(db.scalar(select(func.count()).select_from(Profile)) or 0)
    pro, plus = int(totals.get('pro',0)), int(totals.get('pro_plus',0))
    def sum_usage(metric, period):
        return int(db.scalar(select(func.coalesce(func.sum(UsageCounter.used),0)).where(UsageCounter.metric==metric,UsageCounter.period==period)) or 0)
    return {'enabled':True,'profiles':profiles,'plans':{'free':max(0,profiles-pro-plus),'pro':pro,'pro_plus':plus},
            'ai_today':sum_usage('ai_day',day),'email_attempts_month':sum_usage('email_month',month),'revenue':None,'billing_available':False}
