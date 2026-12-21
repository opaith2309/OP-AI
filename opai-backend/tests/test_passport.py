from .test_isolation import c, A, B, UA
from app.core.config import get_settings


def draft(name='Student', revision=0, **fields):
    return {'revision':revision,'portfolio':{'name':name,**fields}}


def publish(c, headers=A, handle='student-one', **fields):
    return c.post('/passport/publish',headers=headers,json={**draft(**fields),'handle':handle,'consent':True})


def test_private_draft_public_snapshot_and_revision(c):
    r=c.put('/passport/workspace',headers=A,json=draft(bio='Private until approved'))
    assert r.status_code==200
    assert c.get('/passport/workspace',headers=B).json()['portfolio']['name']==''
    assert c.get('/passport/public/student-one').status_code==404
    assert publish(c,revision=1).status_code==200
    r=c.get('/passport/public/student-one')
    assert r.status_code==200 and r.json()['portfolio']['bio']=='' and UA not in r.text
    qr=c.get('/passport/qr',headers=A)
    assert qr.status_code==200 and qr.json()['url'].endswith('/u/student-one')
    assert c.get('/passport/qr',headers=B).status_code==404
    assert r.headers['cache-control']=='no-store' and 'noindex' in r.headers['x-robots-tag']
    assert c.put('/passport/workspace',headers=A,json=draft(revision=2,bio='Unpublished edit')).status_code==200
    assert c.get('/passport/public/student-one').json()['portfolio']['bio']==''
    assert c.put('/passport/workspace',headers=A,json=draft(revision=2)).status_code==409
    assert c.post('/passport/unpublish',headers=B,json={'revision':0}).status_code==200
    assert c.get('/passport/public/student-one').status_code==200
    assert c.post('/passport/unpublish',headers=A,json={'revision':3}).status_code==200
    assert c.get('/passport/public/student-one').status_code==404
    assert c.get('/passport/workspace',headers=A).json()['portfolio']['bio']=='Unpublished edit'


def test_consent_handle_and_urls(c,monkeypatch):
    monkeypatch.setattr(get_settings(),'membership_enabled',True)
    assert c.post('/passport/publish',headers=A,json={**draft(),'handle':'student-one','consent':False}).status_code==422
    assert publish(c,handle='UPPER').status_code==422
    assert publish(c,theme='midnight').status_code==403
    assert publish(c,links=[{'label':'bad','url':'javascript:alert(1)'}]).status_code==422
    assert publish(c,links=[{'label':'bad','url':'https://secret@example.org'}]).status_code==422
    assert publish(c,links=[{'label':'GitHub','url':'https://github.com/example'}]).status_code==200
    assert publish(c,headers=B).status_code==409
    assert c.get('/passport/workspace',headers=B).json()['revision']==0
    assert publish(c,revision=1,handle='new-handle').status_code==200
    assert c.get('/passport/public/student-one').status_code==404
    assert c.get('/passport/public/new-handle').status_code==200
    monkeypatch.setattr(get_settings(),'student_passport_enabled',False)
    assert c.get('/passport/public/new-handle').status_code==404
    assert c.delete('/passport/workspace',headers=A).status_code==204


def test_source_suggestions_and_account_delete(c):
    r=c.put('/data/opai-resume-v1',headers=A,json={'value':{'r':{'title':'Engineer','email':'private@example.org','skills':[{'v':'Python'}],'edu':[{'degree':'BTech','school':'College','score':'private grade'}]}}})
    assert r.status_code==204
    r=c.get('/passport/suggestions',headers=A)
    assert r.status_code==200 and r.json()['skills']==['Python']
    assert 'private' not in r.text
    assert c.get('/passport/suggestions',headers=B).json()['skills']==[]
    assert publish(c).status_code==200
    assert c.get('/me/export',headers=A).json()['student_passport']['handle']=='student-one'
    assert c.get('/me/export',headers=B).json()['student_passport'] is None
    assert c.delete('/me',headers=A).status_code==204
    assert c.get('/passport/public/student-one').status_code==404
