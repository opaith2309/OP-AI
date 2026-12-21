/* Pure maths for the CGPA & Attendance page. No React, no network, so it can be tested on its own. */

export const DAY_NAMES = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
export const DAY_LONG = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

const p2 = (n) => String(n).padStart(2, '0');
export const iso = (d = new Date()) => `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}`;
export const addDays = (s, n) => { const d = new Date(`${s}T12:00:00`); d.setDate(d.getDate() + n); return iso(d); };
/* Monday = 0 ... Sunday = 6 */
export const dayIndex = (s) => (new Date(`${s}T12:00:00`).getDay() + 6) % 7;

/* ---------- attendance ---------- */
export const clampTarget = (t) => Math.min(99, Math.max(1, Math.round(Number(t) || 75)));

/* Where you stand against a target %. `skip` = classes you can still miss; `need` = classes to attend in a row to get back. */
export function standing(attended, total, target = 75) {
  const t = clampTarget(target);
  if (!total) return { pct: null, state: 'none', skip: 0, need: 0, target: t };
  const pct = (attended / total) * 100;
  if (pct >= t) return { pct, state: 'safe', skip: Math.max(0, Math.floor((attended * 100) / t - total + 1e-9)), need: 0, target: t };
  return { pct, state: 'low', skip: 0, need: Math.max(1, Math.ceil((t * total - 100 * attended) / (100 - t) - 1e-9)), target: t };
}

/* log[date][slotId] = { s: subjectId, v: 'p' | 'a' | 'c' }.  p present, a absent, c class did not happen (not counted). */
export function tally(log, today = iso()) {
  const by = {};
  let p = 0, a = 0, c = 0;
  for (const [date, day] of Object.entries(log || {})) {
    if (date > today) continue;
    for (const e of Object.values(day || {})) {
      if (!e || !e.s || !['p', 'a', 'c'].includes(e.v)) continue;
      const row = (by[e.s] ||= { p: 0, a: 0, c: 0 });
      row[e.v] += 1;
      if (e.v === 'p') p += 1; else if (e.v === 'a') a += 1; else c += 1;
    }
  }
  return { by, overall: { p, a, c, total: p + a } };
}

/* keep about a year of ticks so the saved page never grows without bound */
export function prune(log, today = iso(), keepDays = 400) {
  const cutoff = addDays(today, -keepDays);
  return Object.fromEntries(Object.entries(log || {}).filter(([d, v]) => d >= cutoff && v && Object.keys(v).length));
}

/* ---------- grades ---------- */
export const DEFAULT_SCALE = { O: 10, 'A+': 9, A: 8, 'B+': 7, B: 6, C: 5, F: 0 };

const usable = (c, scale) => Number(c.credits) > 0 && Object.prototype.hasOwnProperty.call(scale, c.grade) && Number.isFinite(Number(scale[c.grade]));

export function sgpa(courses, scale = DEFAULT_SCALE) {
  let credits = 0, points = 0;
  for (const c of courses || []) {
    if (!usable(c, scale)) continue;
    credits += Number(c.credits);
    points += Number(c.credits) * Number(scale[c.grade]);
  }
  return credits ? { gpa: points / credits, credits, points } : null;
}

/* CGPA = all grade points over all credits (not an average of semester SGPAs, which is wrong when credits differ) */
export function cgpa(semesters, scale = DEFAULT_SCALE) {
  return sgpa((semesters || []).flatMap((s) => s.courses || []), scale);
}

/* Average grade you need over the credits still to come to finish on `target` CGPA. */
export function needed(current, target, remainingCredits, maxPoint = 10) {
  const rem = Number(remainingCredits), t = Number(target);
  if (!(rem > 0) || !(t > 0)) return null;
  const credits = current?.credits || 0, points = current?.points || 0;
  const required = (t * (credits + rem) - points) / rem;
  return { required: Math.max(0, required), reachable: required <= maxPoint + 1e-9, already: required <= 0 };
}

export const fmt = (n, d = 2) => (n == null || Number.isNaN(n) ? '\u2013' : Number(n).toFixed(d));
