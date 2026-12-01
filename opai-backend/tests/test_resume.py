import base64
import io
import json
from docx import Document
from app.core import llm, ratelimit
from .test_isolation import A, B, c


def data(name='Private resume'):
    return {'r': {'name': name, 'email': 'student@example.com', 'skills': [{'l': 'Languages', 'v': 'Python, Java'}], 'projects': [{'name': 'App', 'tech': 'Python', 'bullets': 'Built 3 features'}]}}


def save(c, headers=A, rev=0, name='Private resume', checkpoint=''):
    return c.put('/resume/workspace', headers=headers, json={'revision': rev, 'data': data(name), 'checkpoint': checkpoint})


def test_workspace_isolation_versions_conflicts_and_export(c):
    assert c.get('/resume/workspace', headers=A).json()['data'] is None
    first = save(c, checkpoint='Original').json()
    assert first['revision'] == 1 and first['data']['r']['name'] == 'Private resume'
    vid = first['versions'][0]['id']
    assert c.get('/resume/workspace', headers=B).json()['data'] is None
    assert c.post(f'/resume/workspace/versions/{vid}/restore', headers=B, json={'revision': 1}).status_code == 404
    assert save(c, rev=0).status_code == 409
    assert save(c, rev=1, name='Updated').status_code == 200
    restored = c.post(f'/resume/workspace/versions/{vid}/restore', headers=A, json={'revision': 2}).json()
    assert restored['revision'] == 3 and restored['data']['r']['name'] == 'Private resume'
    assert c.get('/me/export', headers=A).json()['resume_lab']['versions'][0]['data']['r']['name'] == 'Private resume'
    assert c.get('/me/export', headers=B).json()['resume_lab'] is None
    assert c.post(f'/resume/workspace/versions/{vid}/delete', headers=A, json={'revision': 3}).json()['versions'] == []
    assert save(c, B, name='Other account').status_code == 200
    assert c.delete('/me', headers=A).status_code == 204
    assert c.get('/resume/workspace', headers=A).json()['data'] is None
    assert c.get('/resume/workspace', headers=B).json()['data']['r']['name'] == 'Other account'


def test_migration_validation_and_delete(c):
    assert c.put('/data/opai-resume-v1', headers=A, json={'value': data()}).status_code == 204
    assert c.get('/resume/workspace', headers=A).json()['legacy'] is True
    assert save(c).status_code == 200
    assert 'opai-resume-v1' not in c.get('/data', headers=A).json()
    assert c.put('/resume/workspace', headers=A, json={'revision': 1, 'data': {'r': {'name': 'x'*301}}}).status_code == 422
    assert c.put('/resume/workspace', headers=A, json={'revision': 1, 'data': {'r': {'name': 'x'}, 'user_id': 'other'}}).status_code == 422
    assert c.delete('/resume/workspace', headers=A).status_code == 204
    assert c.get('/resume/workspace', headers=A).json()['data'] is None


def test_analysis_and_file_roundtrip(c):
    text = 'Student\nstudent@example.com\nEDUCATION\nUniversity\nSKILLS\nPython, Java\nPROJECTS\n- Built 3 Python features'
    res = c.post('/resume/analyse', headers=A, json={'text': text, 'keywords': ['python','docker','java']}).json()
    assert 0 <= res['score'] <= 100 and res['matched'] == ['python','java'] and res['missing'] == ['docker']
    out = c.post('/resume/export', headers=A, json={'resume': data()['r'], 'format': 'docx'}).json()
    d = Document(io.BytesIO(base64.b64decode(out['content'])))
    assert any('Private resume' in p.text for p in d.paragraphs)
    imported = c.post('/resume/extract', headers=A, json={'filename': out['filename'], 'content': out['content']})
    assert imported.status_code == 200 and 'Python' in imported.json()['text']
    assert c.post('/resume/extract', headers=A, json={'filename':'bad.pdf','content':base64.b64encode(b'not a pdf').decode()}).status_code == 422
    assert c.post('/resume/extract', headers=A, json={'filename':'bad.exe','content':base64.b64encode(b'not a file').decode()}).status_code == 415
    assert c.post('/resume/extract', headers=A, json={'filename':'x.txt','content':'!!!!'}).status_code == 422
    out = c.post('/resume/export', headers=A, json={'resume':data()['r'], 'format':'txt'}).json()
    assert 'Built 3 features' in base64.b64decode(out['content']).decode()


def test_ai_provider_and_invalid_outputs(c, monkeypatch):
    ratelimit._hits.clear()
    seen = []
    def fake(messages, **kwargs):
        seen.append(messages)
        return json.dumps({'feedback':'More concise.', 'suggestion':'Built 3 features', 'cover_letter':''})
    monkeypatch.setattr(llm, 'complete', fake)
    body = {'task':'rewrite','text':'Worked on 3 features'}
    assert c.post('/resume/ai', headers=A, json=body).json()['suggestion'] == 'Built 3 features'
    assert 'Never invent' in seen[0][0]['content']
    monkeypatch.setattr(llm, 'complete', lambda *args, **kw: 'not json')
    assert c.post('/resume/ai', headers=A, json=body).status_code == 502
    def fail(*args, **kwargs): raise llm.AIUnavailable()
    monkeypatch.setattr(llm, 'complete', fail)
    assert c.post('/resume/ai', headers=A, json=body).status_code == 503


def test_checkpoint_limit_and_membership_usage(c):
    for rev in range(10):
        out = save(c, rev=rev, checkpoint=f"Version {rev}")
        assert out.status_code == 200
    assert save(c, rev=10, checkpoint="Extra").status_code == 409
    assert len(c.get('/resume/workspace', headers=A).json()['versions']) == 10
    assert c.get('/resume/workspace', headers=B).json()['versions'] == []
    own = c.get('/me/membership', headers=A).json()
    other = c.get('/me/membership', headers=B).json()
    assert own['plan'] == other['plan'] == 'free'
    assert own['paid_upgrades_available'] is False
    assert own['quotas_enforced'] is False
