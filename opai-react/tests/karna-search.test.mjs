import test from 'node:test';
import assert from 'node:assert/strict';
import { autoQuery, sourceUrl } from '../src/karna/webSearch.js';

test('auto selects current questions and skips ordinary chat', () => {
  for (const q of ['Latest AI news', 'Eeroju ISRO updates enti?', 'aaj weather']) {
    assert.equal(autoQuery(q), q);
  }
  assert.equal(autoQuery('Explain a queue'), '');
  assert.equal(autoQuery('How do I deliver a presentation?'), '');
});
test('auto requests public keywords for sensitive or long questions', () => {
  for (const q of ['latest for a@b.com', 'my current schedule', 'today 12345678', 'today\nnotes', 'news ' + 'x'.repeat(250)]) {
    assert.equal(autoQuery(q), null);
  }
});
test('citations only link to HTTPS web results', () => {
  assert.equal(sourceUrl({kind:'web',url:'https://example.org/news'}), 'https://example.org/news');
  for (const url of ['javascript:alert(1)', 'http://example.org', 'https://u:p@example.org', 'invalid']) {
    assert.equal(sourceUrl({kind:'web',url}), null);
  }
  assert.equal(sourceUrl({kind:'memory',url:'https://example.org'}), null);
});
