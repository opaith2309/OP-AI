import { useEffect, useMemo, useState } from 'react';
import { PHASES, ROUTE, SIDE, WEEK, RULES } from './roadmap-data.js';

const KEY = 'opai-roadmap-v1';
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
const D = (s) => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const NOW = new Date();
const TODAY = new Date(NOW.getFullYear(), NOW.getMonth(), NOW.getDate());

const Tick = () => <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5" /></svg>;

const NAMES = { gsoc: 'GSoC', lfx: 'LFX', sih: 'SIH', imagine: 'Imagine Cup', grid: 'GRiD', mlss: 'ML Summer School', mlh: 'MLH', outreachy: 'Outreachy' };

function Chips({ ids }) {
  return (
    <span className="rm-chips">
      {ids.map((id) => <a key={id} href={`#${id}`} className="rm-chip">{NAMES[id] || id}</a>)}
    </span>
  );
}

export default function Roadmap() {
  const [done, setDone] = useState(load);
  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(done)); } catch { /* storage blocked */ } }, [done]);
  const flip = (id) => setDone((d) => (d.includes(id) ? d.filter((x) => x !== id) : [...d, id]));

  const total = useMemo(() => PHASES.reduce((n, p) => n + p.steps.length, 0), []);
  const count = PHASES.reduce((n, p) => n + p.steps.filter((s) => done.includes(s.id)).length, 0);
  const nowId = (PHASES.find((p) => D(p.s) <= TODAY && TODAY <= D(p.e)) || {}).id;

  return (
    <section className="rm" id="roadmap" aria-labelledby="rm-h">
      <header className="rm-head">
        <h2 id="rm-h">Your route, December 2026 to August 2027</h2>
        <p>Aim to become an open-source contributor first. It makes LFX, GSoC and Outreachy applications strong, and the contests come after.</p>
        <div className="rm-prog" role="group" aria-label="Roadmap progress">
          <div className="rm-bar"><i style={{ width: `${(count / total) * 100}%` }} /></div>
          <span><b>{count}</b> of {total} steps done. Saved in this browser only.</span>
        </div>
      </header>

      <ol className="rm-route">
        {ROUTE.map((r, i) => (
          <li key={r.n}>
            <span className="rm-n">{i + 1}</span>
            <div><b>{r.n}</b><small>{r.when}</small><p>{r.why}</p><Chips ids={r.ids} /></div>
          </li>
        ))}
      </ol>

      <div className="rm-side">
        <h3>Also on the list</h3>
        <ul>
          {SIDE.map((s) => <li key={s.n}><b>{s.n}</b><p>{s.t}</p><Chips ids={s.ids} /></li>)}
        </ul>
      </div>

      <ol className="rm-tl">
        {PHASES.map((p) => {
          const n = p.steps.filter((s) => done.includes(s.id)).length;
          return (
            <li key={p.id} className={`rm-ph${p.id === nowId ? ' now' : ''}${n === p.steps.length ? ' all' : ''}`}>
              <i className="rm-dot" aria-hidden="true" />
              <div className="rm-card">
                <div className="rm-ph-h">
                  <div><span className="rm-when">{p.name}</span><h3>{p.title}</h3></div>
                  <span className="rm-count">{p.id === nowId && <em>Now</em>}{n}/{p.steps.length}</span>
                </div>
                <p className="rm-goal">{p.goal}</p>
                <ul className="rm-steps">
                  {p.steps.map((s) => {
                    const on = done.includes(s.id);
                    return (
                      <li key={s.id}>
                        <button type="button" className={`rm-step${on ? ' on' : ''}`} aria-pressed={on} onClick={() => flip(s.id)}>
                          <span className="rm-box">{on && <Tick />}</span>
                          <span>{s.t}</span>
                        </button>
                      </li>
                    );
                  })}
                </ul>
                <p className="rm-note">{p.daily}</p>
                <p className="rm-done"><b>Done by the end of the month:</b> {p.done}</p>
                <Chips ids={p.ids} />
              </div>
            </li>
          );
        })}
      </ol>

      <div className="rm-two">
        <div className="rm-box2">
          <h3>Weekly routine</h3>
          <dl>{WEEK.map(([d, f, t]) => <div key={d}><dt>{d}</dt><dd>{f}<small>{t}</small></dd></div>)}</dl>
        </div>
        <div className="rm-box2">
          <h3>Rules to keep</h3>
          <ul>{RULES.map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
      </div>
    </section>
  );
}
