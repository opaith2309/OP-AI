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


def test_layout_is_saved_and_validated(c):
    d = data()
    d['tpl'] = {'layout': 'modern', 'font': 'serif', 'accent': '#7C3AED'}
    saved = c.put('/resume/workspace', headers=A, json={'revision': 0, 'data': d, 'checkpoint': ''})
    assert saved.status_code == 200 and saved.json()['data']['tpl'] == {'layout': 'modern', 'font': 'serif', 'accent': '#7C3AED'}
    assert c.get('/resume/workspace', headers=A).json()['data']['tpl']['layout'] == 'modern'
    bad = data()
    bad['tpl'] = {'layout': 'neon'}
    assert c.put('/resume/workspace', headers=A, json={'revision': 1, 'data': bad, 'checkpoint': ''}).status_code == 422
    old = data()  # a draft saved before layouts existed: no layout key at all
    old['tpl'] = {'font': 'sans', 'accent': '#1F2937'}
    assert c.put('/resume/workspace', headers=A, json={'revision': 1, 'data': old, 'checkpoint': ''}).json()['data']['tpl']['layout'] == 'classic'


def test_docx_export_follows_layout_font_and_accent(c):
    for layout in ('classic', 'modern', 'minimal', 'elegant', 'compact'):
        res = c.post('/resume/export', headers=A, json={'resume': data()['r'], 'format': 'docx', 'tpl': {'layout': layout, 'font': 'serif', 'accent': '#2F6FEB'}})
        assert res.status_code == 200, layout
        raw = base64.b64decode(res.json()['content'])
        d = Document(io.BytesIO(raw))
        first = d.paragraphs[0]
        assert first.runs[0].text == 'Private resume'
        assert first.runs[0].font.name == 'Georgia'
        assert abs(d.sections[0].page_width.mm - 210) < 0.5  # A4, like the print layout
        assert (first.alignment == 1) == (layout in ('minimal', 'elegant'))  # 1 = centred
        assert str(first.runs[0].font.color.rgb) == ('2F6FEB' if layout in ('classic', 'elegant', 'compact') else '111111')
        # a Word file made from any layout can be read back by the importer
        back = c.post('/resume/extract', headers=A, json={'filename': 'r.docx', 'content': res.json()['content']})
        assert back.status_code == 200 and 'Private resume' in back.json()['text'] and 'Python' in back.json()['text']


def test_export_template_validation_and_old_clients(c):
    body = {'resume': data()['r'], 'format': 'docx'}
    assert c.post('/resume/export', headers=A, json=body).status_code == 200  # older clients send no template
    assert c.post('/resume/export', headers=A, json={**body, 'tpl': {'layout': 'neon'}}).status_code == 422
    assert c.post('/resume/export', headers=A, json={**body, 'tpl': {'accent': 'red'}}).status_code == 422
    assert c.post('/resume/export', headers=A, json={**body, 'tpl': {'accent': '#12345', 'layout': 'classic'}}).status_code == 422
    assert c.post('/resume/export', headers=A, json={**body, 'format': 'txt', 'tpl': {'layout': 'modern'}}).status_code == 200
