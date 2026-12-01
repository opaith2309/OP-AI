import json
from datetime import datetime, timedelta, timezone
from .test_isolation import c, A, B, UA
from app.core.config import get_settings
from app.db import SessionLocal
from app.models import Document, KnowledgeSource
from app.modules.membership.models import MembershipGrant
from app.modules.graph.service import professors


def put(c,key,value,headers=A):
    assert c.put('/data/'+key,headers=headers,json={'value':value}).status_code==204


def test_graph_isolation_and_recorded_edges(c):
    put(c,'opai-resume-v1',{'r':{'skills':[{'v':'Python'}],'email':'secret@example.org'},'target':{'role':'Engineer'}})
    put(c,'opai-research-v1',{'topic':'Machine learning','papers':[{'id':'p1','title':'Paper one','excerpt':'secret paper excerpt'}]})
    put(c,'opai-iitmail-v1',{'sel':[next(iter(professors()))],'body':'private mail'})
    put(c,'opai-radar-saved-v1',['program:gsoc'])
    assert c.post('/academics/subjects',headers=A,json={'name':'Algorithms','credits':4}).status_code==201
    put(c,'opai-today-v1',{'exams':[{'subject':'Algorithms','date':'2027-01-01'}]})
    assert c.post('/projects',headers=A,json={'name':'Project one','layers':{'backend':{'on':True,'picks':['python']}}}).status_code==201
    with SessionLocal() as db:
        db.add(Document(user_id=UA,module='personal',object_key='secret-key',filename='notes.pdf',content_type='application/pdf',size_bytes=100,status='ready'))
        db.add(KnowledgeSource(user_id=UA,title='Private library title',digest='a'*64,chunks=[{'text':'secret library content'}]))
        db.commit()
    r=c.get('/knowledge-graph',headers=A); assert r.status_code==200,r.text
    assert r.headers['cache-control']=='private, no-store'
    g=r.json(); labels={n['id']:n['label'] for n in g['nodes']}
    assert {'Python','Project one','Paper one','Algorithms','notes.pdf','Private library title','Google Summer of Code'} <= set(labels.values())
    assert any(labels[e['source']]=='Project one' and labels[e['target']]=='Python' for e in g['edges'])
    assert any(e['relation']=='exam for matching subject' for e in g['edges'])
    assert 'secret' not in r.text and 'private mail' not in r.text
    assert c.get('/knowledge-graph',headers=B).json()['nodes']==[]
    assert c.get('/knowledge-graph',headers=B).json()['edges']==[]


def test_graph_gate_and_preview(c,monkeypatch):
    s=get_settings();monkeypatch.setattr(s,'membership_enabled',True)
    assert c.get('/knowledge-graph',headers=A).status_code==403
    with SessionLocal() as db:
        db.add(MembershipGrant(user_id=UA,plan='pro_plus',granted_by=UA,updated_at=datetime.now(timezone.utc),expires_at=datetime.now(timezone.utc)+timedelta(days=1)))
        db.commit()
    assert c.get('/knowledge-graph/status',headers=A).json()['available'] is True
    put(c,'opai-resume-v1',{'r':{'skills':[{'v':'Python'}]},'target':{'role':'Engineer'}})
    r=c.post('/karna/second-brain/preview',headers=A,json={'categories':['graph']})
    assert r.status_code==200,r.text
    s1=r.json()['sources'][0]; assert s1['source_id']=='second-brain:graph'
    assert 'Python' in s1['excerpt'] and len(s1['excerpt'])<=4500
    assert json.loads(s1['excerpt'])['relationships']
    assert c.post('/karna/second-brain/preview',headers=B,json={'categories':['graph']}).status_code==403
    monkeypatch.setattr(s,'knowledge_graph_enabled',False)
    assert c.get('/knowledge-graph',headers=A).status_code==403
    assert c.post('/karna/second-brain/preview',headers=A,json={'categories':['graph']}).status_code==403


def test_graph_is_opt_in_in_karna(c,monkeypatch):
    from app.core import llm,ratelimit
    ratelimit._hits.clear()
    put(c,'opai-resume-v1',{'r':{'skills':[{'v':'GraphTestSkill'}]}})
    captured=[]
    monkeypatch.setattr(llm,'complete',lambda prompt: captured.append(prompt) or 'Mock answer')
    cid=c.post('/karna/conversations',headers=A).json()['id']
    path=f'/karna/conversations/{cid}/messages'
    assert c.post(path,headers=A,json={'content':'Hello','knowledge':False}).status_code==201
    assert 'GraphTestSkill' not in json.dumps(captured[-1])
    r=c.post(path,headers=A,json={'content':'Connect my records','knowledge':False,'workspace_context':['graph']})
    assert r.status_code==201,r.text
    assert 'GraphTestSkill' in json.dumps(captured[-1]);assert r.json()[1]['sources'][0]['source_id']=='second-brain:graph'
