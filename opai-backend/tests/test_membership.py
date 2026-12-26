from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi import HTTPException
from app.core.config import get_settings
from app.core import ratelimit, llm
from app.db import SessionLocal
from app.modules.membership import service
from app.modules.membership.models import MembershipGrant
from .test_isolation import A,B,UA,UB,c,_upload
from .test_gmail import g,connect,MAIL

@pytest.fixture
def enabled(monkeypatch):
    monkeypatch.setattr(get_settings(),'membership_enabled',True)
    monkeypatch.setattr(get_settings(),'admin_user_ids',UA)
    ratelimit._hits.clear()
    yield
    ratelimit._hits.clear()

def test_admin_grant_expiry_and_isolation(c,enabled):
    for hdr in (A,B): assert c.get('/me',headers=hdr).status_code==200
    body={'user_id':UB,'plan':'pro_plus','days':30}
    assert c.post('/admin/membership/grant',headers=B,json=body).status_code==403
    assert c.post('/admin/membership/grant',headers=A,json=body).status_code==200
    assert c.get('/me/membership',headers=B).json()['limits']['storage_bytes']==5*1024**3
    assert c.get('/me/membership',headers=A).json()['plan']=='free'
    assert c.get('/admin/membership/overview',headers=A).json()['plans']=={'free':1,'pro':0,'pro_plus':1}
    assert c.get('/admin/membership/overview',headers=B).status_code==403
    with SessionLocal.begin() as db:
        db.get(MembershipGrant,UB).expires_at=datetime.now(timezone.utc)-timedelta(days=1)
    assert c.get('/membership/usage',headers=B).json()['plan']=='free'
    assert c.get('/admin/membership/overview',headers=A).json()['plans']['free']==2
    assert c.post('/admin/membership/grant',headers=A,json={**body,'plan':'free'}).status_code==200

def test_ai_quota_persists_after_chat_delete(c,enabled,monkeypatch):
    monkeypatch.setattr(get_settings(),'ai_per_minute',100)
    monkeypatch.setattr(llm,'complete',lambda *args,**kwargs:'reply')
    cid=c.post('/karna/conversations',headers=A).json()['id']
    for i in range(30):
        assert c.post(f'/karna/conversations/{cid}/messages',headers=A,json={'content':'hi'}).status_code==201
    assert c.post(f'/karna/conversations/{cid}/messages',headers=A,json={'content':'hi'}).status_code==429
    assert c.delete(f'/karna/conversations/{cid}',headers=A).status_code==204
    ratelimit._hits.clear()
    assert c.get('/membership/usage',headers=A).json()['usage']['ai_day']==30
    assert c.get('/membership/usage',headers=B).json()['usage']['ai_day']==0

def test_mail_daily_monthly_and_disconnect(c,enabled,g,monkeypatch):
    fixed=datetime(2026,12,1,12,tzinfo=timezone.utc)
    monkeypatch.setattr(service,'now',lambda:fixed)
    connect(c,A)
    for i in range(5): assert c.post('/gmail/send',headers=A,json=MAIL).status_code==200
    assert c.post('/gmail/send',headers=A,json=MAIL).status_code==429
    assert c.get('/membership/usage',headers=A).json()['usage']['email_month']==5
    assert c.delete('/gmail/disconnect',headers=A).status_code==204
    connect(c,A)
    assert c.post('/gmail/send',headers=A,json=MAIL).status_code==429
    monkeypatch.setattr(service,'now',lambda:fixed+timedelta(days=1))
    for i in range(5): assert c.post('/gmail/send',headers=A,json=MAIL).status_code==200
    monkeypatch.setattr(service,'now',lambda:fixed+timedelta(days=2))
    assert c.post('/gmail/send',headers=A,json=MAIL).status_code==429
    assert c.get('/membership/usage',headers=A).json()['usage']['email_month']==10
    monkeypatch.setattr(service,'now',lambda:fixed+timedelta(days=31))
    assert c.post('/gmail/send',headers=A,json=MAIL).status_code==200

def test_storage_reservation_and_downgrade(c,enabled):
    assert c.get('/me',headers=A).status_code==200
    assert _upload(c,A,size=6*1024**2).status_code==413
    for i in range(20): assert _upload(c,A,size=5*1024**2).status_code==201
    assert _upload(c,A,size=1).status_code==413
    assert _upload(c,B,size=100).status_code==201
    assert c.get('/membership/usage',headers=A).json()['reserved_file_bytes']==100*1024**2
    assert c.post('/admin/membership/grant',headers=A,json={'user_id':UA,'plan':'pro','days':1}).status_code==200
    assert _upload(c,A,size=25*1024**2).status_code==201
    assert c.post('/admin/membership/grant',headers=A,json={'user_id':UA,'plan':'free'}).status_code==200
    assert _upload(c,A,size=1).status_code==413
    assert c.get('/membership/usage',headers=A).json()['reserved_file_bytes']==125*1024**2

def test_atomic_ai_requests(c,enabled):
    def hit(_):
        try: service.consume_ai(UA); return True
        except HTTPException as e: assert e.status_code==429; return False
    with ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(hit,range(40)))
    assert sum(results)==30

def test_pending_cleanup_and_account_export(c,enabled):
    from app.models import Document
    from app.modules.membership.models import UsageCounter
    doc=_upload(c,A,size=100).json()
    assert c.get('/storage/pending',headers=B).json()==[]
    assert c.get('/storage/pending',headers=A).json()[0]['can_delete'] is False
    assert c.delete('/storage/'+doc['document_id'],headers=A).status_code==409
    with SessionLocal.begin() as db:
        db.get(Document,doc['document_id']).created_at=datetime.now(timezone.utc)-timedelta(minutes=10)
    assert c.get('/storage/pending',headers=A).json()[0]['can_delete'] is True
    assert c.delete('/storage/'+doc['document_id'],headers=A).status_code==204
    assert c.get('/membership/usage',headers=A).json()['reserved_file_bytes']==0
    service.consume_ai(UA)
    assert c.get('/me/export',headers=A).json()['membership']['historical_usage'][0]['used']==1
    assert c.delete('/me',headers=A).status_code==204
    assert c.get('/membership/usage',headers=A).json()['usage']['ai_day']==0


@pytest.mark.parametrize('plan,limit', [('free', 30), ('pro', 80), ('pro_plus', 180)])
def test_shared_ai_allowance(c, enabled, monkeypatch, plan, limit):
    monkeypatch.setattr(get_settings(), 'ai_per_day', 300)
    monkeypatch.setattr(service, 'now', lambda: datetime(2026, 12, 26, 12, tzinfo=timezone.utc))
    assert c.get('/me', headers=B).status_code == 200
    if plan != 'free':
        grant = {'user_id': UB, 'plan': plan, 'days': 30}
        assert c.post('/admin/membership/grant', headers=A, json=grant).status_code == 200
    assert c.get('/membership/plans').json()['plans'][plan]['ai_day'] == limit
    for _ in range(limit):
        service.consume_ai(UB)
    with pytest.raises(HTTPException) as denial:
        service.consume_ai(UB)
    assert denial.value.status_code == 429
    snapshot = c.get('/membership/usage', headers=B).json()
    assert snapshot['plan'] == plan
    assert snapshot['usage']['ai_day'] == snapshot['limits']['ai_day'] == limit
