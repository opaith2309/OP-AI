import test from 'node:test';
import assert from 'node:assert/strict';
import { dailyQuota, isDailyLimit } from '../src/karna/quota.js';

const data = { quotas_enforced: true, usage: { ai_day: 10 }, limits: { ai_day: 30 }, day: '2026-12-31' };

test('uses server limits, clamps remaining and supports UTC year rollover', () => {
  assert.deepEqual(dailyQuota(data), { remaining: 20, limit: 30, reset: Date.parse('2027-01-01T00:00Z') });
  assert.equal(dailyQuota({...data, usage:{ai_day:32}}).remaining, 0);
  assert.equal(dailyQuota({...data, ai_resets_at:'2026-12-25T00:00:00+00:00'}).reset, Date.parse('2026-12-25T00:00Z'));
});

test('missing or disabled membership data never blocks chat', () => {
  for (const value of [undefined, {}, {...data, quotas_enforced:false}, {...data, day:null}])
    assert.equal(dailyQuota(value), null);
});

test('distinguishes daily quota from burst and provider errors', () => {
  assert.ok(isDailyLimit('Ai day quota reached. Check your membership.'));
  assert.ok(isDailyLimit('Daily AI limit reached (30 shared requests).'));
  assert.equal(isDailyLimit('Too many AI requests. Try again in a minute.'), false);
  assert.equal(isDailyLimit('Groq unavailable'), false);
});
