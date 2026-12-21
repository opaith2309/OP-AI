from datetime import date
from app.core.config import get_settings
from app.db import SessionLocal
from app.models import ResumeWorkspace
from app.modules.radar.service import catalog, window_status
from .test_isolation import c, A, B, UA, UB
from .test_second_brain import put


def test_snapshot_and_dates(c,monkeypatch):
    monkeypatch.setattr('app.modules.radar.router.current_day',lambda:date(2026,12,2))
    r=c.post('/radar/search',headers=A,json={})
    assert r.status_code==200 and r.headers['cache-control']=='private, no-store'
    d=r.json(); assert not d['live_verified'] and d['catalog_size']==len(catalog()['entries'])
    assert len({x['id'] for x in catalog()['entries']})==d['catalog_size']
    assert not any(x['status']=='past' for x in d['results'])
    assert any(x['status']=='estimated' for x in d['results'])
    rows=c.post('/radar/search',headers=A,json={'include_past':True,'kind':'hackathon'}).json()['results']
    assert all(x['kind']=='hackathon' for x in rows) and any(x['status']=='past' for x in rows)
    assert window_status({'windows':[{'s':'2027-01-01','e':'2027-01-03','sure':True}]},date(2026,12,2))['status']=='upcoming_listed'


def test_privacy_and_matching(c,monkeypatch):
    monkeypatch.setattr('app.modules.radar.router.current_day',lambda:date(2026,12,2))
    with SessionLocal.begin() as db:
        db.add(ResumeWorkspace(user_id=UA,data={'r':{'skills':[{'v':'machine learning'}],'email':'private@example.com'},'target':{'role':'AI Engineer'}},versions=[]))
        db.add(ResumeWorkspace(user_id=UB,data={'r':{'skills':[{'v':'OtherSecret'}]}},versions=[]))
    r=c.post('/radar/search',headers=A,json={'use_resume':True}); assert r.status_code==200
    d=r.json(); assert d['profile']['skills']==['machine learning'] and d['profile']['target_role']=='AI Engineer'
    assert 'private@example.com' not in r.text and 'OtherSecret' not in r.text
    assert len(d['results'][0]['match_terms'])>0
    no=c.post('/radar/search',headers=A,json={}).json(); assert no['profile']=={'skills':[],'target_role':''}
    assert not any(x['match_terms'] for x in no['results'])
    assert 'AI Engineer' not in c.post('/radar/search',headers=B,json={'use_resume':True}).text


def test_shortlist_and_access(c,monkeypatch):
    put(c,A,'opai-radar-saved-v1',['program:gsoc']);put(c,A,'opai-hk-saved',['lc-weekly']);put(c,B,'opai-radar-saved-v1',['program:sih'])
    r=c.post('/radar/search',headers=A,json={'saved_only':True}).json()
    assert {x['id'] for x in r['results']}=={'program:gsoc','event:lc-weekly'} and r['saved_count']==1
    assert c.post('/radar/search',json={}).status_code>=400
    s=get_settings();monkeypatch.setattr(s,'membership_enabled',True);monkeypatch.setattr(s,'admin_user_ids',UA)
    assert c.post('/radar/search',headers=B,json={}).status_code==200
    assert c.post('/radar/search',headers=B,json={'use_resume':True}).status_code==403
    c.get('/me',headers=B)
    assert c.post('/admin/membership/grant',headers=A,json={'user_id':UB,'plan':'pro','days':30}).status_code==200
    assert c.post('/radar/search',headers=B,json={'use_resume':True}).status_code==200
    monkeypatch.setattr(s,'opportunity_radar_enabled',False)
    assert not c.get('/radar/status',headers=B).json()['available']
    assert c.post('/radar/search',headers=B,json={}).status_code==403
