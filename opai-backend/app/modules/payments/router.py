"""Manual bank reconciliation, not a payment gateway. No automatic proof verification."""
import re
from datetime import timedelta
from typing import Literal
from uuid import uuid4, UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, text, inspect, case
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ...core.auth import current_uid
from ...core.config import get_settings
from ...db import get_db_server
from ...models import Profile
from ..admin.router import require_admin, admin_db
from ..membership.models import MembershipGrant
from ..membership.service import PLANS, now, effective, insert_for
from .models import ManualPayment as P

router = APIRouter(tags=['manual payments'])


def available():
    s = get_settings()
    return bool(s.membership_enabled and s.manual_payments_enabled and 0 < len(s.manual_upi_payee.strip()) <= 150 and re.fullmatch(r'[A-Za-z0-9._+\-]{1,100}@[A-Za-z0-9.\-]{1,40}', s.manual_upi_id.strip()))


def ready(db):
    return inspect(db.connection()).has_table(P.__tablename__)


def require_table(db):
    if not ready(db):
        raise HTTPException(503, 'Payment migration is not deployed.')


def lock(db, uid):
    if db.bind.dialect.name == 'postgresql':
        db.execute(text('select pg_advisory_xact_lock(hashtextextended(:key, 0))'), {'key': 'opai-payment:' + uid})
    else:
        db.execute(text('BEGIN IMMEDIATE'))


def view(p, admin=False):
    data = {k:getattr(p,k) for k in ('id','plan','amount_inr','payee','payee_name','status','reference','created_at','submitted_at','reviewed_at','note','access_until')}
    if admin: data.update(user_id=p.user_id, reviewed_by=p.reviewed_by)
    return data


@router.get('/payments/manual')
def history(uid: str = Depends(current_uid), db: Session = Depends(get_db_server)):
    if not ready(db): return {'available':False,'orders':[]}
    rows = db.scalars(select(P).where(P.user_id==uid).order_by(P.created_at.desc()).limit(100)).all()
    return {'available':available(), 'payee_name':get_settings().manual_upi_payee if available() else None, 'orders':[view(p) for p in rows]}


class Start(BaseModel):
    plan: Literal['pro','pro_plus']


@router.post('/payments/manual', status_code=201)
def start(body: Start, uid: str = Depends(current_uid), db: Session = Depends(get_db_server)):
    if not available(): raise HTTPException(409,'Manual checkout is not enabled.')
    require_table(db); lock(db,uid)
    if not db.get(Profile,uid): raise HTTPException(409,'Open your OPAI profile first.')
    if db.scalar(select(P.id).where(P.user_id==uid,P.status.in_(['created','pending'])).limit(1)):
        raise HTTPException(409,'Resolve your existing payment request first.')
    plan, _ = effective(db,uid,now())
    if plan not in ('free', body.plan): raise HTTPException(409,'Wait until your current plan expires before changing tiers.')
    p=P(id=str(uuid4()),user_id=uid,plan=body.plan,amount_inr=PLANS[body.plan]['price_inr'],payee=get_settings().manual_upi_id.strip(),payee_name=get_settings().manual_upi_payee.strip(),status='created',created_at=now())
    db.add(p); db.commit(); return view(p)


class Reference(BaseModel):
    reference: str = Field(min_length=12,max_length=12,pattern=r'^\d{12}$')


@router.post('/payments/manual/{order_id}/submit')
def submit(order_id: UUID, body: Reference, uid: str = Depends(current_uid), db: Session = Depends(get_db_server)):
    require_table(db); lock(db,uid)
    p=db.scalar(select(P).where(P.id==str(order_id),P.user_id==uid).with_for_update())
    if not p: raise HTTPException(404,'Payment request not found.')
    if p.status!='created': raise HTTPException(409,'Request already submitted or closed.')
    if db.scalar(select(P.id).where(P.verified_reference==body.reference)):
        raise HTTPException(409,'This reference has already been verified. Contact support if needed.')
    p.reference=body.reference; p.status='pending'; p.submitted_at=now(); db.commit(); return view(p)


@router.get('/admin/payments/manual')
def queue(admin: str = Depends(require_admin), db: Session = Depends(admin_db)):
    if not ready(db): return {'available':False,'orders':[]}
    rows=db.scalars(select(P).order_by(case((P.status=='pending',0),(P.status=='created',1),else_=2),P.created_at.desc()).limit(200)).all()
    return {'available':available(),'orders':[view(p,True) for p in rows]}


class Review(BaseModel):
    action: Literal['approve','reject']
    bank_credit_confirmed: bool = False
    note: str = Field(default='',max_length=400)


@router.post('/admin/payments/manual/{order_id}/review')
def review(order_id: UUID, body: Review, admin: str = Depends(require_admin), db: Session = Depends(admin_db)):
    require_table(db)
    # Same lock order as submission; SQLite serializes writers.
    if db.bind.dialect.name == 'sqlite': db.execute(text('BEGIN IMMEDIATE'))
    else:
        owner=db.execute(select(P.user_id).where(P.id==str(order_id))).first()
        if owner and owner[0]: lock(db,owner[0])
    p=db.scalar(select(P).where(P.id==str(order_id)).with_for_update())
    if not p: raise HTTPException(404,'Payment request not found.')
    if p.status not in ('pending','created'): raise HTTPException(409,'Payment already reviewed.')
    if body.action=='approve':
        if not get_settings().membership_enabled: raise HTTPException(409,'Enable membership enforcement first.')
        if p.status!='pending' or not p.reference or not body.bank_credit_confirmed: raise HTTPException(400,'Confirm the actual received bank credit first.')
        if not p.user_id or not db.get(Profile,p.user_id,with_for_update=True): raise HTTPException(409,'Account missing; reconcile with support.')
        db.get(MembershipGrant,p.user_id,with_for_update=True)
        at=now(); active, expiry=effective(db,p.user_id,at)
        if active not in ('free',p.plan): raise HTTPException(409,'Conflicting active membership. Resolve before approving.')
        if p.amount_inr!=PLANS[p.plan]['price_inr']: raise HTTPException(409,'Price mismatch; reconcile manually.')
        p.verified_reference=p.reference
        p.access_until=(expiry or at)+timedelta(days=30)
        values=dict(user_id=p.user_id,plan=p.plan,expires_at=p.access_until,granted_by=admin,updated_at=at)
        stmt=insert_for(db)(MembershipGrant).values(**values)
        db.execute(stmt.on_conflict_do_update(index_elements=['user_id'],set_={k:v for k,v in values.items() if k!='user_id'}))
        p.status='approved'
    else:
        if not body.note.strip(): raise HTTPException(400,'Provide a reason for closing the request.')
        p.status='rejected'
    p.reviewed_by=admin; p.reviewed_at=now(); p.note=body.note.strip() or None
    try: db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409,'Reference already verified. No membership change was saved.')
    return view(p,True)
