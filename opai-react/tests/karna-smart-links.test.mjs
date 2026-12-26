import test from 'node:test';
import assert from 'node:assert/strict';
import { autoQuery } from '../src/karna/webSearch.js';
import { externalLink, splitLinks } from '../src/karna/smartLinks.js';

test('recognizes Tenglish requests when Auto is selected', () => {
  for (const text of ['direct link evvu click chestey you tube ki vellali', 'linear algebra best you tube channel evvu',
    'link ivvu', 'PDF link pampu', 'YouTube playlist', 'GitHub repo']) {
    assert.equal(autoQuery(text), text);
  }
  assert.equal(autoQuery('explain a linked list'), '');
  assert.equal(autoQuery('naa YouTube link evvu'), null);
});

test('preserves playlist identifiers, query parameters and fragments', () => {
  const url = 'https://www.youtube.com/playlist?list=PLid_78&index=1#details';
  const [before, link, after] = splitLinks('Try (' + url + ').');
  assert.equal(before, 'Try (');
  assert.equal(link.href, url);
  assert.equal(link.action, 'Open playlist');
  assert.equal(after, ').');
  assert.equal(externalLink('https://youtu.be/x').action, 'Watch on YouTube');
  assert.equal(externalLink('https://www.youtube.com/results?search_query=test').action, 'Search YouTube');
});

test('shows actual host and distinguishes file, site and repository links', () => {
  const links = splitLinks('www.example.org/a_(b), https://github.com/a/b https://example.org/Note.PDF?t=1').filter(x=>x.href);
  assert.deepEqual(links.map(l => l.action), ['Visit website','Open GitHub','Open PDF']);
  assert.equal(links[0].href, 'https://www.example.org/a_(b)');
  assert.equal(externalLink('https://youtube.com.example.org/watch').action, 'Visit website');
});

test('rejects unsupported, local, credentialed and ambiguous URLs', () => {
  for (const url of ['javascript:alert(1)','data:text/html,test','http://example.org','//example.org',
      'https://localhost','https://127.0.0.1','https://[::1]','https://0x7f000001',
      'https://example.org:8000','https://example.org@evil.com','https://intranet.local',
      'https://example.org\\@evil.com','https://www.youtube.com/redirect?q=test','https://example.org/\u202etest']) {
    assert.equal(externalLink(url), null, url);
  }
});
