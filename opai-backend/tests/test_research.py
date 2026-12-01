import base64, json
from app.core.config import get_settings
from app.core import llm
from .test_isolation import c, A, B

P={'id':'paper-1','title':'Private study','excerpt':'This experiment compares two algorithms on a benchmark dataset.'}

def test_research_private_workspace(c):
    assert c.put('/research/workspace',headers=A,json={'papers':[P]}).status_code==200
    assert c.get('/research/workspace',headers=B).json()['workspace']['papers']==[]
    assert c.get('/research/workspace',headers=A).json()['workspace']['papers'][0]['title']==P['title']
    assert c.put('/research/workspace',headers=A,json={'papers':[P,P]}).status_code==422
    assert c.delete('/research/workspace',headers=B).status_code==204
    assert c.get('/research/workspace',headers=A).json()['workspace']['papers']
    assert c.delete('/research/workspace',headers=A).status_code==204
    assert not c.get('/research/workspace',headers=A).json()['workspace']['papers']


def test_research_import(c):
    text='A research document with enough readable text for import.'
    r=c.post('/research/extract',headers=A,json={'filename':'paper.txt','content':base64.b64encode(text.encode()).decode()})
    assert r.status_code==200 and r.json()['text']==text
    assert c.post('/research/extract',headers=A,json={'filename':'bad.txt','content':'***'}).status_code==422


def test_research_consent_evidence_and_access(c,monkeypatch):
    monkeypatch.setattr(get_settings(),'membership_enabled',False)
    c.put('/research/workspace',headers=A,json={'papers':[P]})
    body={'ids':['paper-1'],'task':'review','consent':True}
    assert c.post('/research/review',headers=A,json={**body,'consent':False}).status_code==422
    assert c.post('/research/review',headers=B,json=body).status_code==422
    output={'overview':'Comparison','evidence':[{'paper_id':'paper-1','quote':'This experiment compares two algorithms','claim':'Comparison'}],'gaps':[],'next_steps':[]}
    monkeypatch.setattr(llm,'complete',lambda *a,**k:json.dumps(output))
    assert c.post('/research/review',headers=A,json=body).status_code==200
    output['evidence'][0]['quote']='Fabricated evidence'
    assert c.post('/research/review',headers=A,json=body).status_code==502
    monkeypatch.setattr(get_settings(),'membership_enabled',True)
    assert c.post('/research/review',headers=A,json=body).status_code==403
    assert c.get('/research/workspace',headers=A).json()['access']['ai'] is False
