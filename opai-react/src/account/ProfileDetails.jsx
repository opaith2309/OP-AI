import { useEffect, useRef, useState } from 'react';
import { api } from '../lib/api.js';
import { PROFILE_KEY, GROUPS, normalizeDetails, validateDetails } from './profileDetails.js';

export default function ProfileDetails({ userId }) {
  const [saved, setSaved] = useState(null);
  const [draft, setDraft] = useState(() => normalizeDetails(null));
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const saving = useRef(false);
  useEffect(() => {
    let active = true;
    setLoading(true); setLoadError(''); setNotice(null); setSaved(null);
    api('/data').then(data => {
      if (!active || localStorage.getItem('opai_uid') !== userId) return;
      const value = normalizeDetails(data?.[PROFILE_KEY]);
      setSaved(value); setDraft(value);
    }).catch(e => { if (active) setLoadError(e.message || 'Could not load details.'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [userId, attempt]);
  const changed = saved && JSON.stringify(normalizeDetails(draft)) !== JSON.stringify(saved);
  async function save(e) {
    e.preventDefault();
    if (!saved || !changed || saving.current || localStorage.getItem('opai_uid') !== userId) return;
    saving.current = true; setBusy(true); setNotice(null);
    try {
      const value = validateDetails(draft);
      await api(`/data/${PROFILE_KEY}`, { method: 'PUT', body: { value } });
      if (localStorage.getItem('opai_uid') !== userId) return;
      setSaved(value); setDraft(value);
      setNotice({ ok: true, text: 'Your details have been saved to your private OPAI account.' });
    } catch (e) { setNotice({ ok: false, text: e.message || 'Could not save. Try again.' }); }
    finally { saving.current = false; setBusy(false); }
  }
  if (loading || loadError || !saved) return <section className="ac-panel"><h2>User details</h2>
    {loading ? <p role="status">Loading your details…</p> : <><p className="ac-error" role="alert">{loadError || 'Details unavailable. Retry to load your account.'}</p><button type="button" className="ac-button" onClick={() => setAttempt(n => n + 1)}>Retry</button></>}
  </section>;
  return <form className="ac-details-form" onSubmit={save}>
    {GROUPS.map(group => <section className="ac-panel" key={group.title}><h2>{group.title}</h2><p>{group.description}</p>
      <div className="ac-form ac-detail-grid">{group.fields.map(f => {
        const props = { value: draft[f.key], disabled: busy, onChange: e => { setDraft(old => ({ ...old, [f.key]: e.target.value })); setNotice(null); } };
        return <label className={f.wide ? 'ac-wide' : undefined} key={f.key}>{f.label}
          {f.options ? <select {...props}><option value="">Select (optional)</option>{f.options.map(o => <option key={o}>{o}</option>)}</select> : f.type === 'textarea' ? <textarea {...props} rows={3} maxLength={f.max}/> : <input {...props} type={f.type || 'text'} maxLength={f.max} inputMode={f.inputMode} autoComplete={f.autoComplete || 'off'}/>}
        </label>;
      })}</div>
    </section>)}
    <section className="ac-panel ac-save-panel"><div><strong>Save user details</strong><p>These details are private to your account. You can edit or clear them at any time.</p></div><div className="ac-choice"><button type="button" className="ac-button" disabled={busy || !changed} onClick={() => { setDraft(saved); setNotice(null); }}>Discard changes</button><button type="submit" className="ac-button ac-primary" disabled={busy || !changed}>{busy ? 'Saving…' : 'Save details'}</button></div>
      {notice && <p className={notice.ok ? 'ac-success' : 'ac-error'} role={notice.ok ? 'status' : 'alert'}>{notice.text}</p>}
    </section>
  </form>;
}
