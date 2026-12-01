import pytest
from app.core.config import get_settings
from app.modules.membership.service import utc
from app.modules.membership.models import MembershipGrant
from app.db import SessionLocal
from .test_isolation import A,B,UA,UB,c

@pytest.fixture
def configured(monkeypatch):
    s=get_settings()
    for k,v in dict(membership_enabled=True,manual_payments_enabled=True,manual_upi_id='test@bank',manual_upi_payee='Test',admin_user_ids=UA).items():
        monkeypatch.setattr(s,k,v)
    return s

def start(c,h,plan='pro'):
    assert c.get('/me',headers=h).status_code==200
    r=c.post('/payments/manual',headers=h,json={'plan':plan,'amount_inr':1}); assert r.status_code==201,r.text
    return r.json()

def submit(c,h,o,ref='123456789012'):
    return c.post(f"/payments/manual/{o['id']}/submit",headers=h,json={'reference':ref})

def review(c,h,o,**kwargs):
    return c.post(f"/admin/payments/manual/{o['id']}/review",headers=h,json={'action':'approve','bank_credit_confirmed':True,**kwargs})

def test_manual_activation(c,configured):
    o=start(c,B); assert o['amount_inr']==29
    assert c.get('/payments/manual',headers=A).json()['orders']==[]
    assert submit(c,A,o).status_code==404
    assert review(c,A,o).status_code==400
    assert submit(c,B,o,'123').status_code==422
    assert submit(c,B,o).status_code==200
    assert c.get('/membership/usage',headers=B).json()['plan']=='free'
    assert c.get('/admin/payments/manual',headers=B).status_code==403
    assert review(c,B,o).status_code==403
    assert review(c,A,o,bank_credit_confirmed=False).status_code==400
    assert review(c,A,o).status_code==200
    assert c.get('/membership/usage',headers=B).json()['plan']=='pro'
    assert review(c,A,o).status_code==409
    assert c.post('/admin/membership/grant',headers=A,json={'user_id':UB,'plan':'free'}).status_code==409
    assert c.get('/me/export',headers=B).json()['manual_payments'][0]['status']=='approved'
    assert c.get('/me/export',headers=A).json()['manual_payments']==[]

def test_duplicate_reference_atomic(c,configured):
    a=start(c,A,'pro_plus'); b=start(c,B)
    assert submit(c,A,a).status_code==200
    assert submit(c,B,b).status_code==200
    assert review(c,A,a).status_code==200
    assert review(c,A,b).status_code==409
    assert c.get('/membership/usage',headers=B).json()['plan']=='free'

def test_renewal_and_disabled(c,configured):
    configured.manual_payments_enabled=False
    assert c.post('/payments/manual',headers=B,json={'plan':'pro'}).status_code==409
    configured.manual_payments_enabled=True
    o=start(c,B); assert c.post('/payments/manual',headers=B,json={'plan':'pro'}).status_code==409
    configured.manual_payments_enabled=False
    assert submit(c,B,o).status_code==200
    assert review(c,A,o).status_code==200
    with SessionLocal() as db: expiry=utc(db.get(MembershipGrant,UB).expires_at)
    configured.manual_payments_enabled=True
    assert c.post('/payments/manual',headers=B,json={'plan':'pro_plus'}).status_code==409
    o=start(c,B); assert submit(c,B,o,'123456789013').status_code==200
    assert review(c,A,o).status_code==200
    with SessionLocal() as db: assert (utc(db.get(MembershipGrant,UB).expires_at)-expiry).days==30

def test_reject(c,configured):
    o=start(c,B)
    assert review(c,A,o,action='reject',note='').status_code==400
    assert review(c,A,o,action='reject',note='No credit received').status_code==200
    assert c.get('/membership/usage',headers=B).json()['plan']=='free'
    assert start(c,B)['id']!=o['id']
