import json
from app.core import llm, ratelimit
from app.core.config import get_settings
from app.db import SessionLocal
from app.models import Project, ResumeWorkspace
from .test_isolation import c, A, B, UA, UB


def put(c, h, key, value):
    assert c.put('/data/'+key, headers=h, json={'value':value}).status_code==204


def test_notes_isolation_export_delete(c):
    assert c.put('/karna/second-brain/notes', headers=A, json={'notes':'My Java goal'}).status_code==200
    assert c.get('/karna/second-brain',headers=A).json()['notes']=='My Java goal'
    assert c.get('/karna/second-brain',headers=B).json()['notes']==''
    assert c.put('/karna/second-brain/notes',headers=A,json={'notes':'x'*4001}).status_code==422
    assert c.get('/me/export',headers=A).json()['pages']['opai-second-brain-v1']['notes']=='My Java goal'
    assert c.delete('/karna/second-brain/notes',headers=A).status_code==204
    assert c.get('/karna/second-brain',headers=A).json()['notes']==''
    c.put('/karna/second-brain/notes',headers=A,json={'notes':'another note'})
    assert c.delete('/me',headers=A).status_code==204
    assert c.get('/karna/second-brain',headers=A).json()['notes']==''


def test_preview_owner_minimization_and_dates(c):
    put(c,A,'opai-today-v1',{'exams':[{'subject':'Algorithms','date':'2026-12-05','time':'10:00'},{'subject':'Old exam','date':'2026-11-01'}]})
    put(c,B,'opai-today-v1',{'exams':[{'subject':'Other secret exam','date':'2026-12-05'}]})
    put(c,A,'opai-academics-v1',{'subject':'Operating systems','units':[{'title':'Scheduling'}],'msgs':[{'t':'secret transcript'}]})
    put(c,A,'opai-programs-v1',['p1','p2'])
    with SessionLocal.begin() as db:
        db.add(Project(user_id=UA,name='My project',data={'idea':'Build a study app','repo_ctx':'private repo text','done':{'plan':True}}))
        db.add(Project(user_id=UB,name='Other project',data={}))
        db.add(ResumeWorkspace(user_id=UA,data={'r':{'title':'Student','email':'private@example.com','phone':'555123','skills':[{'v':'Java'}]},'target':{'role':'Engineer'}},versions=[]))
    r=c.post('/karna/second-brain/preview',headers=A,json={'categories':['today','academics','projects','resume','tracking'],'local_date':'2026-12-02'})
    assert r.status_code==200
    text=r.text
    for term in ['Algorithms','Operating systems','Scheduling','My project','Java','tracked_programs_count']:
        assert term in text
    for term in ['Other secret exam','Old exam','secret transcript','Other project','private repo text','private@example.com','555123']:
        assert term not in text
    assert c.post('/karna/second-brain/preview',headers=A,json={'categories':['gmail']}).status_code==422


def test_opt_in_both_reply_modes(c,monkeypatch):
    ratelimit._hits.clear(); prompts=[]
    monkeypatch.setattr(llm,'complete',lambda prompt: prompts.append(str(prompt)) or 'Answer [S1]')
    def fake(prompt):
        prompts.append(str(prompt)); yield 'Answer [S1]'
    monkeypatch.setattr(llm,'stream',fake)
    put(c,A,'opai-today-v1',{'exams':[{'subject':'Unique exam name','date':'2026-12-05'}]})
    c.put('/karna/second-brain/notes',headers=A,json={'notes':'Different unique note'})
    cid=c.post('/karna/conversations',headers=A).json()['id']
    path=f'/karna/conversations/{cid}'
    assert c.post(path+'/messages',headers=A,json={'content':'plan my day','knowledge':False}).status_code==201
    assert 'Unique exam name' not in prompts[-1]
    body={'content':'plan my day','knowledge':False,'workspace_context':['today'],'local_date':'2026-12-02'}
    r=c.post(path+'/messages',headers=A,json=body)
    assert r.status_code==201 and r.json()[1]['sources'][0]['kind']=='workspace'
    assert 'Unique exam name' in prompts[-1] and 'Different unique note' not in prompts[-1]
    r=c.post(path+'/stream',headers=A,json=body)
    events=[json.loads(x[6:]) for x in r.text.splitlines() if x.startswith('data: ')]
    assert events[-1]['type']=='done' and events[-1]['messages'][1]['sources'][0]['label']=='S1'
    ratelimit._hits.clear()


def test_membership_and_rollout_gate(c,monkeypatch):
    ratelimit._hits.clear()
    s=get_settings(); monkeypatch.setattr(s,'membership_enabled',True);monkeypatch.setattr(s,'admin_user_ids',UA)
    assert c.get('/karna/second-brain',headers=B).json()['available'] is False
    body={'categories':['today']}
    assert c.post('/karna/second-brain/preview',headers=B,json=body).status_code==403
    cid=c.post('/karna/conversations',headers=B).json()['id']
    assert c.post(f'/karna/conversations/{cid}/messages',headers=B,json={'content':'hello','workspace_context':['today']}).status_code==403
    c.get('/me',headers=B)
    assert c.post('/admin/membership/grant',headers=A,json={'user_id':UB,'plan':'pro','days':30}).status_code==200
    assert c.post('/karna/second-brain/preview',headers=B,json=body).status_code==200
    monkeypatch.setattr(s,'second_brain_enabled',False)
    assert c.post('/karna/second-brain/preview',headers=B,json=body).status_code==403
    assert c.delete('/karna/second-brain/notes',headers=B).status_code==204
    ratelimit._hits.clear()
