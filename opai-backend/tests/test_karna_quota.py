from datetime import datetime, timedelta, timezone

import pytest
from app.core import llm
from app.core.config import get_settings
from app.modules.membership import service
from app.modules.projects import github
from .test_isolation import c, A, B


@pytest.fixture(autouse=True)
def enforce(monkeypatch):
    monkeypatch.setattr(get_settings(), 'membership_enabled', True)
    monkeypatch.setattr(get_settings(), 'ai_per_minute', 100)


def usage(c, headers=A):
    return c.get('/membership/usage', headers=headers).json()['usage']['ai_day']


def test_rejected_and_failed_requests_leave_chat_quota(c, monkeypatch):
    def unavailable(*args, **kwargs):
        raise llm.AIUnavailable('offline')
    monkeypatch.setattr(llm, 'complete', unavailable)
    monkeypatch.setattr(llm, 'stream', unavailable)
    assert c.post('/academics/ai/parse', headers=A, json={}).status_code == 422
    assert usage(c) == 0
    payload = {'text':'Unit 1: CPU scheduling, processes and threads.'}
    assert c.post('/academics/ai/parse', headers=A, json=payload).status_code == 503
    assert usage(c) == 0
    body = {'subject':'OS', 'unit':{'title':'CPU','topics':['Scheduling']},
            'style':'mixed','question':'Explain Round Robin.', 'marks':10}
    response = c.post('/academics/ai/answer/stream', headers=A, json=body)
    assert '"type": "error"' in response.text
    assert usage(c) == 0
    monkeypatch.setattr(llm, 'stream', lambda *args, **kwargs: iter(['ok']))
    assert '"type": "done"' in c.post('/academics/ai/answer/stream', headers=A, json=body).text
    assert usage(c) == 1


def test_import_does_not_charge_ai(c, monkeypatch):
    monkeypatch.setattr(get_settings(), 'ai_per_minute', 1)
    monkeypatch.setattr(github, 'import_repo', lambda *args: {'ok':True})
    assert c.post('/projects/import/github', headers=A, json={'url':'me/app'}).status_code == 200
    assert c.post('/projects/import/github', headers=A, json={'url':'me/app'}).status_code == 429
    assert usage(c) == 0
    monkeypatch.setattr(llm, 'stream', lambda prompt: iter(['ok']))
    assert c.post('/karna/conversations/stream', headers=A, json={'content':'hi'}).status_code == 200
    assert usage(c) == 1


def test_daily_limit_and_utc_rollover(c, monkeypatch):
    start = datetime(2026, 12, 24, 23, 59, 59, tzinfo=timezone.utc)
    monkeypatch.setattr(service, 'now', lambda: start)
    monkeypatch.setattr(llm, 'stream', lambda prompt: iter(['ok']))
    def ask():
        return c.post('/karna/conversations/stream', headers=A, json={'content':'hello'})
    for _ in range(30):
        assert ask().status_code == 200
    denied = ask()
    assert denied.status_code == 429 and denied.headers['retry-after'] == '1'
    assert 'Daily AI limit' in denied.json()['detail']
    assert usage(c) == 30 and usage(c, B) == 0
    assert c.get('/membership/usage', headers=A).json()['ai_resets_at'] == '2026-12-25T00:00:00+00:00'
    monkeypatch.setattr(service, 'now', lambda: start + timedelta(seconds=1))
    assert usage(c) == 0
    assert ask().status_code == 200 and usage(c) == 1


def test_web_and_quota_together(c, monkeypatch):
    from app.modules.karna import intelligence
    calls = []
    def search(query, offset):
        calls.append(query)
        return [{'kind':'web', 'label':'S1', 'title':'News', 'excerpt':'Report', 'url':'https://example.org/'}]
    monkeypatch.setattr(intelligence, 'search', search)
    monkeypatch.setattr(llm, 'stream', lambda prompt: iter(['Report [S1]']))
    monkeypatch.setitem(service.PLANS['free'], 'ai_day', 1)
    body = {'content':'question', 'web_query':'public'}
    assert c.post('/karna/conversations/stream', headers=A, json=body).status_code == 200
    assert c.post('/karna/conversations/stream', headers=A, json=body).status_code == 429
    assert calls == ['public'] and usage(c) == 1
    cid = c.get('/karna/conversations', headers=A).json()[0]['id']
    rows = c.get(f'/karna/conversations/{cid}/messages', headers=A).json()
    assert rows[-1]['sources'][0]['url'] == 'https://example.org/'


def test_timeout_refunds_credit_and_normal_chat_recovers(c, monkeypatch):
    from app.modules.karna import intelligence
    monkeypatch.setattr(get_settings(), 'brave_search_api_key', 'test')
    def timeout(*args, **kwargs):
        raise intelligence.httpx.ReadTimeout('timeout')
    monkeypatch.setattr(intelligence.httpx, 'get', timeout)
    path = '/karna/conversations/stream'
    assert c.post(path, headers=A, json={'content':'hi','web_query':'news'}).status_code == 503
    assert usage(c) == 0
    monkeypatch.setattr(llm, 'stream', lambda prompt: iter(['ok']))
    assert c.post(path, headers=A, json={'content':'hi'}).status_code == 200
    assert usage(c) == 1
