import test from 'node:test';
import assert from 'node:assert/strict';
import { standing, tally, prune, sgpa, cgpa, needed, dayIndex, addDays, clampTarget, DEFAULT_SCALE } from '../src/attendance/calc.js';

test('skip count is exact: after skipping that many classes you are still at the target', () => {
  for (const [att, tot, target] of [[18, 20, 75], [30, 33, 75], [45, 50, 85], [7, 8, 60], [100, 100, 75]]) {
    const s = standing(att, tot, target);
    assert.equal(s.state, 'safe');
    assert.ok(att / (tot + s.skip) * 100 >= target - 1e-9, `${att}/${tot} skip ${s.skip}`);
    assert.ok(att / (tot + s.skip + 1) * 100 < target, `one more skip would drop below ${target}`);
  }
  assert.equal(standing(18, 20, 75).skip, 4);
});

test('recover count is exact and minimal', () => {
  for (const [att, tot, target] of [[10, 20, 75], [0, 5, 75], [14, 20, 75], [60, 100, 75], [1, 10, 90]]) {
    const s = standing(att, tot, target);
    assert.equal(s.state, 'low');
    assert.ok((att + s.need) / (tot + s.need) * 100 >= target - 1e-9, `${att}/${tot}`);
    assert.ok((att + s.need - 1) / (tot + s.need - 1) * 100 < target, 'one fewer would not be enough');
  }
  assert.equal(standing(10, 20, 75).need, 20);
});

test('edges: nothing recorded, exactly on target, target 100 is clamped, junk target', () => {
  assert.equal(standing(0, 0).state, 'none');
  assert.deepEqual([standing(15, 20, 75).state, standing(15, 20, 75).skip], ['safe', 0]);
  assert.equal(clampTarget(100), 99); assert.equal(clampTarget('abc'), 75); assert.equal(clampTarget(0), 75); assert.equal(clampTarget(-5), 1);
  assert.ok(Number.isFinite(standing(19, 20, 100).need) || standing(19, 20, 100).state === 'safe');
});

test('tally counts present/absent, ignores cancelled in the percentage, ignores the future and junk', () => {
  const log = {
    '2026-12-01': { s1: { s: 'os', v: 'p' }, s2: { s: 'os', v: 'a' }, s3: { s: 'db', v: 'c' } },
    '2026-12-02': { s1: { s: 'os', v: 'p' }, bad: { s: 'os', v: 'x' }, none: null },
    '2026-12-09': { s1: { s: 'os', v: 'p' } },
  };
  const t = tally(log, '2026-12-02');
  assert.deepEqual(t.by.os, { p: 2, a: 1, c: 0 }); assert.deepEqual(t.by.db, { p: 0, a: 0, c: 1 });
  assert.deepEqual(t.overall, { p: 2, a: 1, c: 1, total: 3 });
});

test('prune drops old days and empty days only', () => {
  const log = { '2024-01-01': { a: { s: 'x', v: 'p' } }, '2026-11-30': { a: { s: 'x', v: 'p' } }, '2026-12-01': {} };
  assert.deepEqual(Object.keys(prune(log, '2026-12-02')), ['2026-11-30']);
});

test('weekday index: Monday is 0, Sunday is 6, across month ends', () => {
  assert.equal(dayIndex('2026-12-02'), 2); // Wednesday
  assert.equal(dayIndex('2026-12-06'), 6); assert.equal(dayIndex('2026-11-30'), 0);
  assert.equal(addDays('2026-12-01', -1), '2026-11-30'); assert.equal(addDays('2026-12-31', 1), '2027-01-01');
});

test('SGPA weights by credits and skips rows that are incomplete', () => {
  const r = sgpa([{ credits: 4, grade: 'O' }, { credits: 3, grade: 'B' }, { credits: 2, grade: 'A+' }, { credits: 0, grade: 'O' }, { credits: 3, grade: '' }, { credits: 'x', grade: 'A' }]);
  assert.equal(r.credits, 9); assert.equal(r.points, 40 + 18 + 18); assert.ok(Math.abs(r.gpa - 76 / 9) < 1e-12);
  assert.equal(sgpa([]), null);
});

test('CGPA is total points over total credits, NOT the mean of SGPAs', () => {
  const sems = [{ courses: [{ credits: 4, grade: 'O' }] }, { courses: [{ credits: 20, grade: 'C' }] }];
  const c = cgpa(sems);
  assert.ok(Math.abs(c.gpa - (40 + 100) / 24) < 1e-12);
  assert.notEqual(Math.round(c.gpa * 100), Math.round(((10 + 5) / 2) * 100));
});

test('a failed subject counts its credits at 0 points', () => {
  const r = sgpa([{ credits: 3, grade: 'F' }, { credits: 3, grade: 'O' }]);
  assert.equal(r.gpa, 5);
});

test('custom scale is honoured and unknown grades are ignored', () => {
  assert.equal(sgpa([{ credits: 2, grade: 'S' }], { S: 10, A: 9 }).gpa, 10);
  assert.equal(sgpa([{ credits: 2, grade: 'S' }], DEFAULT_SCALE), null);
});

test('planner: required average over remaining credits', () => {
  const cur = { credits: 40, points: 40 * 8 };
  const r = needed(cur, 8.5, 20);
  assert.ok(Math.abs(r.required - (8.5 * 60 - 320) / 20) < 1e-12 && r.reachable && !r.already);
  assert.equal(needed(cur, 9.5, 10).reachable, false);
  assert.equal(needed(cur, 5, 20).already, true); assert.equal(needed(cur, 7, 20).already, false); assert.equal(needed(cur, 7, 20).required, 5);
  assert.equal(needed(cur, 8, 0), null);
  assert.equal(needed(null, 8, 10).required, 8);
});
