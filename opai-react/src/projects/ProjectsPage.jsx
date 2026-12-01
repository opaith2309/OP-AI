import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import './projects.css';
import ThemeToggle from '../components/ThemeToggle.jsx';
import Markdown from '../karna/Markdown.jsx';
import { initTheme } from '../lib/theme.js';
import { GOALS, LEVELS, STARTERS, STEPS, TIMES, TOOLS, buildPrompt, newProject } from './prompts.js';
import { createProject, deleteProject, fetchPrompt, generateStep, importGithub, listProjects, saveProject } from './remote.js';

initTheme();

/* Projects now live in the account (backend table `projects`). The old browser-only key is read once to migrate, and is the
   offline copy when the backend cannot be reached. */
const OLD = 'opai-projects-v1';
const readOld = () => { try { const s = JSON.parse(localStorage.getItem(OLD)); return Array.isArray(s?.list) ? s.list : []; } catch { return []; } };

const P = {
  plus: <path d="M12 5v14M5 12h14" />,
  check: <path d="m5 12.5 4.5 4.5L19 7.5" />,
  copy: <><rect x="8" y="8" width="12" height="12" rx="3" /><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" /></>,
  out: <><path d="M14 4h6v6M20 4l-9 9" /><path d="M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4" /></>,
  chev: <path d="m6 9 6 6 6-6" />,
  lock: <><rect x="5" y="11" width="14" height="9" rx="2.5" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></>,
  git: <><circle cx="6" cy="6" r="2.5" /><circle cx="6" cy="18" r="2.5" /><circle cx="18" cy="9" r="2.5" /><path d="M6 8.5v7M18 11.5c0 4-12 1-12 4" /></>,
  bulb: <><path d="M9 18h6M10 21h4" /><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z" /></>,
  spark: <path d="M11 3l1.9 5.1L18 10l-5.1 1.9L11 17l-1.9-5.1L4 10l5.1-1.9zM19 3v4M21 5h-4" />,
  stop: <rect x="6" y="6" width="12" height="12" rx="2.5" />,
  trash: <><path d="M4 7h16M10 11v6M14 11v6" /><path d="M6 7l1 13h10l1-13M9 7V4h6v3" /></>,
};
const I = ({ k }) => <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{P[k]}</svg>;

const STYLE = { claude: 'XML tags for Claude.', chatgpt: 'Markdown headings for ChatGPT.', gemini: 'labelled sections for Gemini.', perplexity: 'plain sentences for Perplexity, which searches the web as it answers.' };
const FEEDS_TO = { plan: 'every later step', db: 'Backend and AI', backend: 'AI, Frontend and Deploy', rag: 'Frontend' };
const OUT_HINT = { plan: 'the feature list and architecture', db: 'the SCHEMA SUMMARY', backend: 'the API CONTRACT', rag: 'the RAG CONTRACT' };

/* ---------- loads the account's projects, then hands over to the studio ---------- */
export default function ProjectsPage() {
  const [boot, setBoot] = useState(null); // { list, offline }
  const [attempt, setAttempt] = useState(0);
  useEffect(() => { document.title = 'Projects · OPAI'; }, []);
  useEffect(() => {
    let dead = false;
    setBoot(null);
    (async () => {
      try {
        let rows = await listProjects();
        if (!rows.length) {
          for (const o of readOld().slice(0, 20)) { try { rows.push(await createProject({ ...newProject(), ...o })); } catch { /* skip a project the server will not take */ } }
          if (rows.length) { try { localStorage.setItem(OLD, JSON.stringify({ list: [] })); } catch { /* storage blocked */ } }
        }
        if (!rows.length) rows = [await createProject(newProject())];
        if (!dead) setBoot({ list: rows, offline: false });
      } catch {
        if (dead) return;
        const old = readOld().map((o) => ({ ...newProject(), ...o, local: true }));
        setBoot({ list: old.length ? old : [{ ...newProject(), local: true }], offline: true });
      }
    })();
    return () => { dead = true; };
  }, [attempt]);
  if (!boot) {
    return (
      <div className="pj-page"><div className="pj-bg" aria-hidden="true"><i /><i /><i /></div>
        <div className="pj-wrap"><div className="pj-loading" role="status"><i /><i /><i /><span>Opening your projects</span></div></div>
      </div>
    );
  }
  return <Studio key={attempt} initial={boot.list} offline={boot.offline} retry={() => setAttempt((n) => n + 1)} />;
}

function Studio({ initial, offline, retry }) {
  const [list, setList] = useState(initial);
  const [cur, setCur] = useState(initial[0].id);
  const [open, setOpen] = useState('plan');
  const [toast, setToast] = useState('');
  const [del, setDel] = useState(false);
  const [sync, setSync] = useState(offline ? 'offline' : 'saved');
  const [gen, setGen] = useState({ step: '', text: '', busy: false, err: '' });
  const [gh, setGh] = useState({ busy: false, err: '', res: null });
  const [srv, setSrv] = useState({ key: '', text: '' });
  const listRef = useRef(list);
  listRef.current = list;
  const timers = useRef({});
  const running = useRef({});
  const pending = useRef(new Set());
  const ctl = useRef(null);

  const p = list.find((x) => x.id === cur) || list[0];

  /* ---------- saving: debounced, one request at a time per project ---------- */
  const flush = useCallback(async (id) => {
    pending.current.delete(id);
    if (offline) return;
    if (running.current[id]) { running.current[id] = 'again'; return; }
    running.current[id] = 'run';
    setSync('saving');
    let swapped = null;
    try {
      const item = listRef.current.find((x) => x.id === id);
      if (item) {
        if (item.local) {
          const made = await createProject(item);
          swapped = made.id;
          setList((l) => l.map((x) => (x.id === id ? { ...x, id: made.id, local: false } : x)));
          setCur((c) => (c === id ? made.id : c));
        } else await saveProject(item);
      }
      setSync('saved');
    } catch { setSync('error'); } finally {
      const again = running.current[id] === 'again';
      delete running.current[id];
      if (swapped) setTimeout(() => flush(swapped), 0);
      else if (again) flush(id);
    }
  }, [offline]);

  const schedule = useCallback((id) => {
    pending.current.add(id);
    clearTimeout(timers.current[id]);
    if (!offline) setSync('saving');
    timers.current[id] = setTimeout(() => flush(id), 900);
  }, [flush, offline]);

  useEffect(() => {
    const out = () => { if (document.visibilityState === 'hidden') [...pending.current].forEach((id) => { clearTimeout(timers.current[id]); flush(id); }); };
    document.addEventListener('visibilitychange', out);
    return () => { document.removeEventListener('visibilitychange', out); [...pending.current].forEach((id) => flush(id)); ctl.current?.abort(); };
  }, [flush]);

  useEffect(() => { if (offline) { try { localStorage.setItem(OLD, JSON.stringify({ list, cur })); } catch { /* storage blocked */ } } }, [list, cur, offline]);
  useEffect(() => { if (!toast) return undefined; const t = setTimeout(() => setToast(''), 2400); return () => clearTimeout(t); }, [toast]);

  const updFor = (id, fn) => {
    setList((l) => l.map((x) => {
      if (x.id !== id) return x;
      const d = JSON.parse(JSON.stringify(x));
      fn(d);
      return d;
    }));
    schedule(id);
  };
  const upd = (fn) => updFor(p.id, fn);
  const set = (k, v) => upd((d) => { d[k] = v; });

  const steps = STEPS.filter((s) => s.always || p.layers[s.id]?.on);
  const doneN = steps.filter((s) => p.done[s.id]).length;
  /* the prompt for the open step is built by the backend (earlier contracts + repo summary inside); the local builder only
     shows something instantly and covers the offline case */
  const sig = useMemo(() => JSON.stringify({ ...p, id: undefined, local: undefined, gen: undefined, done: undefined }), [p]);
  const localPrompt = useMemo(() => (open && steps.some((x) => x.id === open) ? buildPrompt(open, p, p.tool) : ''), [open, sig]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!open || offline || !steps.some((x) => x.id === open)) return undefined;
    const key = `${open}|${sig}`;
    const t = setTimeout(async () => {
      try { setSrv({ key, text: await fetchPrompt(p, open, p.tool) }); } catch { /* keep the local prompt */ }
    }, 450);
    return () => clearTimeout(t);
  }, [open, sig, offline]); // eslint-disable-line react-hooks/exhaustive-deps
  const shownPrompt = srv.key === `${open}|${sig}` ? srv.text : localPrompt;

  const copy = async (text, msg) => {
    try { await navigator.clipboard.writeText(text); setToast(msg); } catch { setToast('Copy blocked by the browser. Select the text and copy it.'); }
  };
  const openTool = async () => {
    const t = TOOLS[p.tool];
    await copy(shownPrompt, `Prompt copied. Opening ${t.name}. Paste it if it does not fill in.`);
    window.open(t.url(shownPrompt.length < 5500 ? shownPrompt : ''), '_blank', 'noopener');
  };
  const addProject = async (o) => {
    const base = newProject(o);
    setDel(false);
    try {
      const made = offline ? { ...base, local: true } : await createProject(base);
      setList((l) => [...l, made]); setCur(made.id); setOpen('plan'); setGen({ step: '', text: '', busy: false, err: '' }); setGh({ busy: false, err: '', res: null });
    } catch (e) { setToast(e.message || 'Could not create the project.'); }
  };
  const removeProject = async () => {
    if (!del) { setDel(true); return; }
    const id = p.id;
    clearTimeout(timers.current[id]); pending.current.delete(id);
    try { if (!offline && !p.local) await deleteProject(id); } catch (e) { setToast(e.message || 'Could not delete.'); setDel(false); return; }
    const rest = list.filter((x) => x.id !== id);
    setDel(false);
    if (rest.length) { setList(rest); setCur(rest[0].id); return; }
    try { // never leave the page without a project
      const base = newProject();
      const made = offline ? { ...base, local: true } : await createProject(base);
      setList([made]); setCur(made.id);
    } catch (e) { setToast(e.message || 'Could not create a new project.'); setList((l) => l.map((x) => (x.id === id ? { ...x, local: true } : x))); }
  };

  /* ---------- generate an answer on the server ---------- */
  const run = async (stepId) => {
    if (gen.busy) return;
    const id = p.id;
    ctl.current = new AbortController();
    let text = '';
    setGen({ step: stepId, text: '', busy: true, err: '' });
    try {
      const msg = await generateStep(p, stepId, (d) => { text += d; setGen((g) => ({ ...g, text })); }, ctl.current.signal);
      updFor(id, (d) => { d.gen[stepId] = text; if (msg.contract) d.out[stepId] = msg.contract; d.done[stepId] = true; });
      setGen({ step: stepId, text: '', busy: false, err: '' });
      setToast('Answer written and saved to this project');
    } catch (e) {
      const stopped = ctl.current?.signal.aborted;
      setGen({ step: stepId, text: '', busy: false, err: stopped ? 'Stopped. Nothing was saved.' : `${e.message || 'Could not generate.'} You can still copy the prompt into Claude, ChatGPT or Gemini.` });
    }
  };
  const stop = () => ctl.current?.abort();

  /* ---------- GitHub import (public repos, read by the server) ---------- */
  const doImport = async () => {
    const url = p.repo.trim();
    if (!url || gh.busy) return;
    setGh({ busy: true, err: '', res: null });
    try {
      const r = await importGithub(url);
      upd((d) => { d.repo = r.url; d.repo_ctx = r.context; if (!d.name) d.name = r.name; if (!d.idea && r.description) d.idea = r.description; });
      setGh({ busy: false, err: '', res: r });
    } catch (e) { setGh({ busy: false, err: e.message || 'Could not import.', res: null }); }
  };
  const applyDetected = () => {
    upd((d) => { Object.entries(gh.res.detected).forEach(([k, arr]) => { if (arr.length && d.layers[k]) { d.layers[k].on = true; d.layers[k].picks = arr; } }); });
    setToast('Detected stack applied. Change anything you like.');
  };
  const dropImport = () => { upd((d) => { d.repo = ''; d.repo_ctx = ''; }); setGh({ busy: false, err: '', res: null }); };

  const useStarter = (s) => {
    upd((d) => {
      d.name = s.name; d.idea = s.idea;
      Object.keys(d.layers).forEach((k) => { d.layers[k].on = k === 'rag' ? !!s.on.rag : true; d.layers[k].picks = s.on[k] || []; });
    });
    setToast('Idea loaded. Change anything you like.');
  };
  const pickOpt = (id, o) => upd((d) => { const a = d.layers[id].picks; const i = a.indexOf(o); if (i >= 0) a.splice(i, 1); else a.push(o); });

  return (
    <div className="pj-page">
      <div className="pj-bg" aria-hidden="true"><i /><i /><i /></div>
      <div className="pj-wrap">
        <div className="pj-top">
          <a className="pj-back" href="/menu">&larr; Menu</a>
          <div className="pj-title">Projects<span>Idea to AI prompts, layer by layer</span></div>
          <ThemeToggle />
        </div>

        <div className="pj-hero">
          <div className="pj-hero-l">
            <p className="pj-kicker">Project Studio</p>
            <h1>Turn an idea into a <em>build plan.</em></h1>
            <p className="pj-lede">Write your idea, pick your stack, and OPAI writes each layer for you: database, backend, AI, frontend and deploy. Every step builds on the one before it. Prefer your own AI tool? Copy the prompt instead.</p>
          </div>
          <div className="pj-art" aria-hidden="true"><img src="/assets/landing/projects.webp" alt="" /></div>
        </div>

        <div className="pj-bar">
          <select aria-label="Choose project" value={p.id} onChange={(e) => { setCur(e.target.value); setDel(false); }}>
            {list.map((x) => <option key={x.id} value={x.id}>{x.name || 'Untitled project'}</option>)}
          </select>
          <button type="button" className="pj-ghost" onClick={() => addProject()}><I k="plus" />New project</button>
          <button type="button" className={`pj-ghost${del ? ' danger' : ''}`} onClick={removeProject}><I k="trash" />{del ? 'Tap again to delete' : 'Delete'}</button>
          {del && <button type="button" className="pj-ghost" onClick={() => setDel(false)}>Cancel</button>}
          <span className={`pj-sync ${sync}`} role="status" aria-live="polite">{sync === 'saving' ? 'Saving' : sync === 'error' ? 'Not saved. Retrying on your next change' : sync === 'offline' ? 'Offline: saved on this device only' : 'Saved to your account'}</span>
        </div>
        {offline && (
          <div className="pj-banner" role="alert"><p>OPAI could not reach the server, so your projects are on this device only and AI generation is off. Copying prompts still works.</p><button type="button" onClick={retry}>Try again</button></div>
        )}

        <div className="pj-two">
          {/* ---------- setup ---------- */}
          <div className="pj-col">
            <section className="pj-card">
              <div className="pj-card-h"><h3>1. Your idea</h3></div>
              <div className="pj-starters">
                <span><I k="bulb" />Not sure what to build? Start from one:</span>
                <div>{STARTERS.map((s) => <button type="button" key={s.name} onClick={() => useStarter(s)}>{s.name}</button>)}</div>
              </div>
              <div className="pj-fg">
                <label className="pj-f wide"><span>Project name</span><input value={p.name} onChange={(e) => set('name', e.target.value)} placeholder="e.g. Campus Lost and Found" /></label>
                <label className="pj-f wide"><span>What does it do, and for whom?</span><textarea rows={4} value={p.idea} onChange={(e) => set('idea', e.target.value)} placeholder="Two or three lines is enough. If you are stuck, leave it empty and the AI will ask you questions." /></label>
                <label className="pj-f"><span>Your level</span><select value={p.level} onChange={(e) => set('level', e.target.value)}>{LEVELS.map((x) => <option key={x}>{x}</option>)}</select></label>
                <label className="pj-f"><span>Goal</span><select value={p.goal} onChange={(e) => set('goal', e.target.value)}>{GOALS.map((x) => <option key={x}>{x}</option>)}</select></label>
                <label className="pj-f wide"><span>Time you have</span><select value={p.time} onChange={(e) => set('time', e.target.value)}>{TIMES.map((x) => <option key={x}>{x}</option>)}</select></label>
                <label className="pj-f wide"><span>Extra notes (optional)</span><textarea rows={2} value={p.extra} onChange={(e) => set('extra', e.target.value)} placeholder="Must be free to host, needs login, must work on phone..." /></label>
              </div>
            </section>

            <section className="pj-card">
              <div className="pj-card-h"><h3>2. Which AI tool?</h3></div>
              <div className="pj-seg wide3" role="group" aria-label="AI tool">
                {Object.entries(TOOLS).map(([k, t]) => <button type="button" key={k} className={p.tool === k ? 'on' : ''} aria-pressed={p.tool === k} onClick={() => set('tool', k)}>{t.name}</button>)}
              </div>
              <p className="pj-note">Prompts are written in the style each tool follows best: {STYLE[p.tool]}</p>
            </section>

            <section className="pj-card">
              <div className="pj-card-h"><h3>3. Tech stack, split by layer</h3></div>
              <p className="pj-note">Tap the tools you want. Leave a layer empty and the AI picks the best fit for you. Switch a layer off if you do not need it.</p>
              {STEPS.filter((s) => !s.always).map((s) => {
                const l = p.layers[s.id];
                return (
                  <div className={`pj-layer${l.on ? '' : ' off'}`} key={s.id}>
                    <div className="pj-layer-h">
                      <div><b>{s.label}</b><small>{s.blurb}</small></div>
                      <label className="pj-switch"><input type="checkbox" checked={l.on} onChange={() => upd((d) => { d.layers[s.id].on = !d.layers[s.id].on; })} aria-label={`Use ${s.label}`} /><i /></label>
                    </div>
                    {l.on && (
                      <>
                        <div className="pj-chips">{s.opts.map((o) => <button type="button" key={o} className={l.picks.includes(o) ? 'on' : ''} aria-pressed={l.picks.includes(o)} onClick={() => pickOpt(s.id, o)}>{o}</button>)}</div>
                        <input value={l.custom} onChange={(e) => upd((d) => { d.layers[s.id].custom = e.target.value; })} placeholder="Something else? Type it, comma separated" aria-label={`Other ${s.label} tools`} />
                      </>
                    )}
                  </div>
                );
              })}
            </section>

            <section className="pj-card pj-gh">
              <div className="pj-card-h"><h3><I k="git" />Import from GitHub</h3>{p.repo_ctx && <em className="pj-soon on">Imported</em>}</div>
              <p className="pj-note">Paste a public repo link. OPAI reads its file tree, README and package files on the server, detects your stack, and writes every prompt around the code you already have. Private repos are not supported yet.</p>
              <div className="pj-ghrow">
                <input value={p.repo} onChange={(e) => set('repo', e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') doImport(); }} placeholder="https://github.com/you/your-repo" aria-label="GitHub repo link" />
                <button type="button" className="pj-ghost" onClick={doImport} disabled={offline || gh.busy || !p.repo.trim()} title={offline ? 'Needs a connection to OPAI' : undefined}><I k="git" />{gh.busy ? 'Reading' : p.repo_ctx ? 'Re-import' : 'Import'}</button>
              </div>
              {gh.err && <p className="pj-note warn" role="alert">{gh.err}</p>}
              {gh.res && (
                <div className="pj-ghres">
                  <b>{gh.res.name}</b>
                  <span>{[gh.res.language, `${gh.res.files} files`, gh.res.stars ? `${gh.res.stars} stars` : ''].filter(Boolean).join(' · ')}</span>
                  {Object.values(gh.res.detected).some((a) => a.length) ? (
                    <>
                      <div className="pj-kw">{Object.entries(gh.res.detected).flatMap(([k, a]) => a.map((x) => <span key={`${k}${x}`}>{x}</span>))}</div>
                      <button type="button" className="pj-solid" onClick={applyDetected}>Use this stack</button>
                    </>
                  ) : <small>No known stack found in its package files. Pick yours above.</small>}
                </div>
              )}
              {p.repo_ctx && !gh.res && <p className="pj-note">The repo summary is part of every prompt. <button type="button" className="pj-link" onClick={dropImport}>Remove it</button></p>}
            </section>
          </div>

          {/* ---------- prompts ---------- */}
          <div className="pj-col pj-side">
            <section className="pj-card">
              <div className="pj-card-h"><h3>4. Build it, step by step</h3><span className="pj-count">{doneN}/{steps.length} done</span></div>
              <div className="pj-prog"><u style={{ width: `${(doneN / steps.length) * 100}%` }} /></div>
              <p className="pj-note">Do them top to bottom. When OPAI writes a step, it keeps the key part (schema, API contract) and adds it to the next prompts so every layer matches.</p>
              <ol className="pj-steps">
                {steps.map((s, i) => {
                  const isOpen = open === s.id;
                  const live = gen.busy && gen.step === s.id;
                  const saved = p.gen?.[s.id] || '';
                  const st = s.always ? [] : [...p.layers[s.id].picks, ...p.layers[s.id].custom.split(',').map((x) => x.trim()).filter(Boolean)];
                  return (
                    <li key={s.id} className={`${isOpen ? 'open' : ''}${p.done[s.id] ? ' done' : ''}`}>
                      <div className="pj-sh">
                        <button type="button" className="pj-tick" role="checkbox" aria-checked={!!p.done[s.id]} aria-label={`Mark ${s.label} done`} onClick={() => upd((d) => { d.done[s.id] = !d.done[s.id]; })}>{p.done[s.id] ? <I k="check" /> : i + 1}</button>
                        <button type="button" className="pj-sbtn" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? '' : s.id)}>
                          <span><b>{s.label}</b><small>{st.length ? st.join(' · ') : s.blurb}</small></span>
                          <I k="chev" />
                        </button>
                      </div>
                      {isOpen && (
                        <div className="pj-sb">
                          <pre className="pj-prompt" tabIndex={0}>{shownPrompt}</pre>
                          <div className="pj-actions">
                            {!offline && (live ? (
                              <button type="button" className="pj-solid" onClick={stop}><I k="stop" />Stop</button>
                            ) : (
                              <button type="button" className="pj-solid" onClick={() => run(s.id)} disabled={gen.busy}><I k="spark" />{p.gen?.[s.id] ? 'Write it again' : 'Write this with OPAI'}</button>
                            ))}
                            <button type="button" className="pj-ghost" onClick={openTool}><I k="out" />Open in {TOOLS[p.tool].name}</button>
                            <button type="button" className="pj-ghost" onClick={() => copy(shownPrompt, 'Prompt copied')}><I k="copy" />Copy prompt</button>
                          </div>
                          {(live || saved) && (
                            <div className="pj-ans">
                              <div className="pj-ans-h"><b>{live ? 'Writing' : 'Answer'}</b>{!live && <button type="button" className="pj-link" onClick={() => copy(saved, 'Answer copied')}>Copy answer</button>}</div>
                              {live && !gen.text ? <p className="pj-dots" aria-label="Writing"><i /><i /><i /></p> : <Markdown t={live ? gen.text : saved} />}
                              {live && gen.text && <span className="pj-cur" aria-hidden="true" />}
                            </div>
                          )}
                          {gen.step === s.id && gen.err && <p className="pj-note warn" role="alert">{gen.err}</p>}
                          {FEEDS_TO[s.id] && (
                            <label className="pj-f">
                              <span>{saved ? `Saved from the answer. Edit it if you like. It goes into the prompts for ${FEEDS_TO[s.id]}.` : `Or paste ${OUT_HINT[s.id]} from your own AI's answer. It goes into the prompts for ${FEEDS_TO[s.id]}.`}</span>
                              <textarea rows={4} value={p.out[s.id] || ''} onChange={(e) => upd((d) => { d.out[s.id] = e.target.value; })} placeholder="The key part of the answer" />
                            </label>
                          )}
                        </div>
                      )}
                    </li>
                  );
                })}
              </ol>
              <p className="pj-note">Write this with OPAI sends only this project's text to OPAI's AI. Open in Claude, ChatGPT or Gemini sends nothing: you paste it yourself. AI-written code can contain mistakes, so test and read it before you ship.</p>
            </section>
          </div>
        </div>
      </div>
      <div className={`pj-toast${toast ? ' show' : ''}`} role="status" aria-live="polite">{toast}</div>
    </div>
  );
}
