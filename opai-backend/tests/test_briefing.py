from app.core.config import get_settings
from app.db import SessionLocal
from app.models import Project, ResumeWorkspace
from .test_isolation import c, A, B, UA, UB
from .test_second_brain import put


def test_priorities_and_owner_isolation(c):
    put(c,A,'opai-today-v1',{'exams':[{'subject':'Tomorrow','date':'2026-12-03'},{'subject':'Today exam','date':'2026-12-02','time':'10:00'},{'subject':'Old exam','date':'2026-11-30'}], 'events':[{'title':'Meeting','date':'2026-12-02'}], 'lc':{'2026-12-02:am4':True}})
    put(c,B,'opai-today-v1',{'exams':[{'subject':'Other secret','date':'2026-12-02'}]})
    put(c,A,'opai-academics-v1',{'subject':'Java','units':[{'title':'Threads'}],'msgs':[{'text':'Private transcript'}]})
    put(c,A,'opai-programs-v1',['p1','p2'])
    with SessionLocal.begin() as db:
        db.add(Project(user_id=UA,name='My project',data={'layers':{'backend':{'on':True}},'done':{'plan':True},'repo_ctx':'Secret repository'}))
        db.add(Project(user_id=UB,name='Other project',data={}))
        db.add(ResumeWorkspace(user_id=UA,data={'r':{'email':'secret@example.com','skills':[{'v':'Python'}]},'target':{'role':'Engineer'}},versions=[]))
    r=c.get('/briefing/today?local_date=2026-12-02',headers=A)
    assert r.status_code==200 and r.headers['cache-control']=='private, no-store'
    d=r.json()
    assert d['priorities'][0]['title']=='Prepare for Today exam'
    assert d['priorities'][1]['title']=='Meeting'
    assert d['exams'][1]['days_until']==1 and d['coding']['completed']==1
    assert d['projects'][0]['next_step']=='Backend' and d['projects'][0]['completed']==1
    assert d['career']['target_role']=='Engineer' and d['opportunities']['saved_programs']==2
    assert 'Other secret' not in r.text and 'Other project' not in r.text and 'secret@example.com' not in r.text and 'Private transcript' not in r.text and 'Secret repository' not in r.text and 'Old exam' not in r.text
    assert 'Today exam' not in c.get('/briefing/today?local_date=2026-12-02',headers=B).text


def test_empty_invalid_and_auth(c):
    d=c.get('/briefing/today?local_date=2026-12-02',headers=A).json()
    assert not d['has_saved_data'] and d['priorities']==[] and d['coding']['completed'] is None
    assert c.get('/briefing/today?local_date=invalid',headers=A).status_code==422
    assert c.get('/briefing/today').status_code>=400
    put(c,A,'opai-today-v1',{'exams':[None,{'date':{},'subject':'invalid'}],'events':'bad','lc':[]})
    assert c.get('/briefing/today',headers=A).status_code==200


def test_rollout_and_membership(c,monkeypatch):
    s=get_settings(); monkeypatch.setattr(s,'membership_enabled',True); monkeypatch.setattr(s,'admin_user_ids',UA)
    assert not c.get('/briefing/status',headers=B).json()['available']
    assert c.get('/briefing/today',headers=B).status_code==403
    c.get('/me',headers=B)
    assert c.post('/admin/membership/grant',headers=A,json={'user_id':UB,'plan':'pro','days':30}).status_code==200
    assert c.get('/briefing/today',headers=B).status_code==200
    monkeypatch.setattr(s,'daily_briefing_enabled',False)
    assert not c.get('/briefing/status',headers=B).json()['available']
    assert c.get('/briefing/today',headers=B).status_code==403
    assert c.get('/karna/second-brain',headers=B).json()['available']
