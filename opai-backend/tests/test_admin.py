import uuid
from app.core.config import get_settings
from .test_isolation import A, B, UA, c
from .test_auth import client, token


def test_admin_real_jwt_denied_by_default(monkeypatch):
    monkeypatch.setattr(get_settings(), 'admin_user_ids', '')
    assert client.get('/admin/overview').status_code == 401
    assert client.get('/admin/overview', headers={'Authorization': 'Bearer junk'}).status_code == 401
    assert client.get('/admin/overview', headers={'Authorization': 'Bearer '+token()}).status_code == 403


def test_admin_verified_identity_not_metadata(monkeypatch):
    uid = str(uuid.uuid4())
    monkeypatch.setattr(get_settings(), 'admin_user_ids', uid)
    forged_role = token(user_metadata={'role':'admin', 'uid':uid})
    assert client.get('/admin/overview', headers={'Authorization':'Bearer '+forged_role}).status_code == 403
    res = client.get('/admin/overview', headers={'Authorization':'Bearer '+token(sub=uid)})
    assert res.status_code == 200
    assert res.headers['cache-control'] == 'no-store'


def test_admin_aggregates_and_no_private_rows(c, monkeypatch):
    monkeypatch.setattr(get_settings(), 'admin_user_ids', UA)
    for headers in (A,B):
        assert c.get('/me', headers=headers).status_code == 200
        assert c.post('/karna/conversations', headers=headers, json={'title':'Private chat'}).status_code == 201
    assert c.get('/admin/overview', headers=B).status_code == 403
    res = c.get('/admin/overview', headers=A)
    assert res.status_code == 200
    d = res.json()
    assert d['metrics']['profiles'] == 2
    assert d['metrics']['conversations'] == 2
    assert d['revenue'] is None and d['billing_available'] is False
    assert 'Private chat' not in res.text and 't@x.com' not in res.text
    assert c.post('/admin/overview', headers=A).status_code == 405
    monkeypatch.setattr(get_settings(), 'admin_user_ids', UA+',invalid')
    assert c.get('/admin/overview', headers=A).status_code == 403
