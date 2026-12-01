import { useEffect, useState } from 'react';
import { api } from '../lib/api.js';

export default function MembershipControls() {
  const [overview,setOverview] = useState(null);
  const [uid,setUid] = useState('');
  const [plan,setPlan] = useState('pro');
  const [days,setDays] = useState(30);
  const [busy,setBusy] = useState(false);
  const [message,setMessage] = useState('');
  const [error,setError] = useState('');
  useEffect(() => {
    let live=true;
    api('/admin/membership/overview').then(d=>{if(live)setOverview(d);}).catch(e=>{if(live)setError(e.message);});
    return ()=>{live=false;};
  },[]);
  async function grant(e) {
    e.preventDefault();
    if(!window.confirm(`Set ${plan} for ${uid.trim()}? This changes complimentary access, not billing.`))return;
    setBusy(true);setError('');setMessage('');
    try {
      const result=await api('/admin/membership/grant',{method:'POST',body:{user_id:uid.trim(),plan,days:Number(days)}});
      setMessage(`Access updated: ${result.plan}${result.expires_at ? ` until ${new Date(result.expires_at).toLocaleString()}` : ''}. No payment recorded.`);
      setOverview(await api('/admin/membership/overview'));
    } catch(e) {setError(e.message);} finally {setBusy(false);}
  }
  return <section className="pg-card op-admin-next"><h2>Membership management</h2>
    {error && <p role="alert">{error}</p>}{message && <p role="status">{message}</p>}
    {!overview && !error && <p>Loading membership metrics…</p>}
    {overview && !overview.enabled && <p>Membership enforcement is disabled. Apply migration 0006 and enable the backend flag before testing.</p>}
    {overview?.enabled && <><div className="op-admin-grid" aria-label="Membership metrics">
      {Object.entries(overview.plans).map(([id,n])=><article className="op-admin-stat" key={id}><h3>{({free:'Free',pro:'Pro test grants',pro_plus:'Pro+ test grants'})[id]}</h3><strong>{n}</strong></article>)}
      <article className="op-admin-stat"><h3>AI requests today</h3><strong>{overview.ai_today}</strong></article><article className="op-admin-stat"><h3>Email attempts this month</h3><strong>{overview.email_attempts_month}</strong></article></div>
      <h3>Grant or revoke test access</h3><p>Enter the verified Supabase account UUID. Access expires automatically; no invoices, renewals or payments are created. Setting Free revokes the grant but does not delete user content.</p>
      <form className="op-admin-grant" onSubmit={grant}><label>Account UUID<input required value={uid} onChange={e=>setUid(e.target.value)} placeholder="Supabase user UUID" maxLength={36}/></label><label>Plan<select value={plan} onChange={e=>setPlan(e.target.value)}><option value="free">Free (revoke)</option><option value="pro">Pro</option><option value="pro_plus">Pro+</option></select></label><label>Duration (days)<input type="number" required min="1" max="366" value={days} onChange={e=>setDays(e.target.value)}/></label><button type="submit" className="pg-btn" disabled={busy}>{busy?'Saving…':'Apply test access'}</button></form></>}
  </section>;
}
