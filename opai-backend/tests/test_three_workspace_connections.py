"""Regression tests for the three workspace connections, including a simulated
Supabase role boundary. SQLite does not implement Postgres RLS; this guard catches
accidental reads of server-only membership tables from scoped sessions.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import base64
import json
import uuid

import pytest
from sqlalchemy import event
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core import llm, ratelimit
from app.db import SessionLocal
from app.modules.membership.models import MembershipGrant
from .test_auth import token
from .test_isolation import _client

@pytest.fixture
def live_like(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, 'membership_enabled', True)
    monkeypatch.setattr(settings, 'frontend_url', 'https://opai.live')
    client = _client()
    ratelimit._hits.clear()
    users = [str(uuid.uuid4()) for _ in range(3)]
    headers = [{'Authorization': 'Bearer '+token(sub=uid)} for uid in users]
    with SessionLocal.begin() as db:
        for uid, plan in zip(users[1:], ['pro','pro_plus']):
            now = datetime.now(timezone.utc)
            db.add(MembershipGrant(user_id=uid,plan=plan,granted_by=uid,updated_at=now,expires_at=now+timedelta(days=30)))
    def deny_scoped_membership(state):
        if state.session.info.get('uid') and 'membership_grants' in str(state.statement).lower():
            raise AssertionError('Authenticated session attempted to read server-only membership_grants')
    event.listen(Session, 'do_orm_execute', deny_scoped_membership)
    try:
        yield client, headers
    finally:
        event.remove(Session, 'do_orm_execute', deny_scoped_membership)
        client.close()


def test_real_token_and_role_boundary(live_like):
    c, (free, pro, plus) = live_like
    for path in ('/radar/status','/research/status','/research/workspace','/knowledge-graph/status','/research/professors'):
        assert c.get(path).status_code == 401
        assert c.get(path,headers={'Authorization':'Bearer junk'}).status_code == 401
    for h, paid, high in [(free,False,False),(pro,True,False),(plus,True,True)]:
        r=c.get('/radar/status',headers=h); assert r.status_code==200,r.text
        assert r.json()['personalization'] is paid
        r=c.get('/research/workspace',headers=h); assert r.status_code==200,r.text
        assert r.json()['access']['ai'] is high
        r=c.get('/knowledge-graph/status',headers=h); assert r.status_code==200,r.text
        assert r.json()['available'] is high
        r=c.get('/knowledge-graph',headers=h); assert r.status_code==(200 if high else 403),r.text
        assert c.post('/radar/search',headers=h,json={}).status_code==200
        assert c.post('/radar/search',headers=h,json={'use_resume':True}).status_code==(200 if paid else 403)


def test_shortlist_durable_and_isolated(live_like):
    c,(free,pro,plus)=live_like
    def save(id):
        return c.put('/radar/shortlist',headers=free,json={'id':id,'saved':True})
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(save,['program:gsoc','event:lc-weekly']))
    assert all(r.status_code==200 for r in results),[r.text for r in results]
    r=c.post('/radar/search',headers=free,json={'saved_only':True}); assert r.status_code==200,r.text
    assert set(r.json()['saved_ids'])=={'program:gsoc','event:lc-weekly'}
    assert c.post('/radar/search',headers=pro,json={'saved_only':True}).json()['saved_ids']==[]
    assert save('program:gsoc').json()['saved_count']==2
    assert save('not-a-catalog-id').status_code==404
    assert c.put('/radar/shortlist',headers=free,json={'id':'program:gsoc','saved':False}).json()['saved_ids']==['event:lc-weekly']
    assert c.put('/radar/shortlist',json={'id':'program:gsoc','saved':True}).status_code==401


def test_research_import_persist_review_graph(live_like,monkeypatch):
    c,(free,pro,plus)=live_like
    excerpt='The benchmark compares two algorithms using the same dataset.'
    file={'filename':'paper.txt','content':base64.b64encode(excerpt.encode()).decode()}
    extracted=c.post('/research/extract',headers=plus,json=file)
    assert extracted.status_code==200,extracted.text
    paper={'id':'p1','title':'Private research integration paper','excerpt':extracted.json()['text']}
    r=c.put('/research/workspace',headers=plus,json={'topic':'Algorithms','papers':[paper]});assert r.status_code==200,r.text
    assert c.get('/research/workspace',headers=plus).json()['workspace']['papers'][0]['excerpt']==excerpt
    assert c.get('/research/workspace',headers=free).json()['workspace']['papers']==[]
    graph=c.get('/knowledge-graph',headers=plus).json()
    assert any(n['label']==paper['title'] for n in graph['nodes'])
    assert any(e['relation']=='saved in research workspace' for e in graph['edges'])
    assert excerpt not in json.dumps(graph)
    assert c.put('/radar/shortlist',headers=plus,json={'id':'program:gsoc','saved':True}).status_code==200
    assert any(n['label']=='Google Summer of Code' for n in c.get('/knowledge-graph',headers=plus).json()['nodes'])
    output={'overview':'Example review','evidence':[{'paper_id':'p1','quote':'The benchmark compares two algorithms','claim':'Comparison'}],'gaps':[],'next_steps':[]}
    monkeypatch.setattr(llm,'complete',lambda *a,**k:json.dumps(output))
    body={'ids':['p1'],'task':'review','consent':True}
    assert c.post('/research/review',headers=free,json=body).status_code==403
    assert c.post('/research/review',headers=plus,json={**body,'consent':False}).status_code==422
    r=c.post('/research/review',headers=plus,json=body); assert r.status_code==200,r.text
    assert r.json()['evidence'][0]['quote'] in excerpt
    assert c.delete('/research/workspace',headers=plus).status_code==204
    assert not any(n['label']==paper['title'] for n in c.get('/knowledge-graph',headers=plus).json()['nodes'])


def test_professor_backend_and_feature_flags(live_like,monkeypatch):
    c,(free,pro,plus)=live_like
    r=c.get('/research/professors?area=ml',headers=free);assert r.status_code==200,r.text
    assert r.json()['results'] and all(p['area']=='ml' for p in r.json()['results'])
    assert not r.json()['live_verified'] and 'email' not in r.text
    assert c.get('/research/professors?area=unknown',headers=free).status_code==422
    assert c.get('/research/professors?q=zzzzzzzzzzzzzzzz',headers=free).json()['total']==0
    s=get_settings()
    monkeypatch.setattr(s,'knowledge_graph_enabled',False)
    monkeypatch.setattr(s,'opportunity_radar_enabled',False)
    monkeypatch.setattr(s,'research_studio_enabled',False)
    assert c.get('/knowledge-graph/status',headers=plus).json()['reason']=='disabled'
    assert c.post('/radar/search',headers=plus,json={}).status_code==403
    assert c.put('/radar/shortlist',headers=plus,json={'id':'program:gsoc','saved':True}).status_code==403
    assert c.get('/research/workspace',headers=plus).json()['access']['available'] is False
    assert c.get('/research/professors',headers=plus).status_code==403
    assert c.put('/research/workspace',headers=plus,json={}).status_code==403


def test_http_cors_and_no_cache(live_like):
    from app.main import app
    from app.core.config import allowed_origins
    c, (_, _, plus) = live_like
    # CORS settings are captured at app construction, before the fixture mutates settings.
    origin = next(m.kwargs['allow_origins'][0] for m in app.user_middleware if 'allow_origins' in m.kwargs)
    for method,path,body in [('GET','/knowledge-graph',None),('GET','/research/workspace',None),('POST','/radar/search',{})]:
        preflight=c.options(path,headers={'Origin':origin,'Access-Control-Request-Method':method,'Access-Control-Request-Headers':'authorization,content-type'})
        assert preflight.status_code==200,preflight.text
        assert preflight.headers['access-control-allow-origin']==origin
        r=c.request(method,path,headers={**plus,'Origin':origin},json=body)
        assert r.status_code==200,r.text
        assert r.headers['access-control-allow-origin']==origin
        assert 'no-store' in r.headers['cache-control']
        assert r.headers['x-request-id']
