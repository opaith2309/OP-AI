import { useEffect, useState } from 'react';
import { api } from '../lib/api.js';
import '../shared/page.css';
import ThemeToggle from '../components/ThemeToggle.jsx';
import { initTheme } from '../lib/theme.js';
import './membership.css';

initTheme();

function Usage({ label, value, limit, note }) {
  return <article className="op-member-stat"><h3>{label}</h3><strong>{value}</strong>
    {limit != null && <progress value={Math.min(Number(value), limit)} max={limit} aria-label={label} />}
    <p>{note}</p></article>;
}

export default function MembershipPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);
  const [pending, setPending] = useState([]);
  const [cleanupError,setCleanupError] = useState('');
  const [deleting,setDeleting] = useState(null);
  useEffect(() => {
    let live = true;
    setLoading(true); setError(''); setData(null); setPending([]); setCleanupError('');
    api('/me/membership').then(async result => { if (live) setData(result); if (result.quotas_enforced) { try { const rows=await api('/storage/pending'); if(live)setPending(rows); } catch(e) {if(live)setCleanupError(e.message);} } })
      .catch(e => { if (live) setError(e.message); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [refresh]);
  async function removePending(id) {
    if(!window.confirm('Remove this unfinished upload and release its reserved space?'))return;
    setDeleting(id);setCleanupError('');
    try {await api(`/storage/${id}`,{method:'DELETE'});setRefresh(n=>n+1);} catch(e){setCleanupError(e.message);} finally{setDeleting(null);}
  }
  const enabled = Boolean(data?.quotas_enforced && data?.limits && data?.usage);
  const planName = ({ free: "Free", pro: "Pro", pro_plus: "Pro+" })[data?.plan] || "Free";
  const resetDay = data?.day ? new Date(`${data.day}T00:00:00Z`).getTime()+86400000 : null;
  return <main className="op-member">
    <nav className="op-member-nav"><a href="/menu">← Workspace</a><ThemeToggle /></nav>
    <header><img src="/assets/opai-logo-96.png" alt="OPAI" width="44" height="44" /><p>OPAI / MEMBERSHIP</p><h1>My membership</h1><p>Manage your plan and view the usage recorded for your account.</p></header>
    <section className="op-member-panel"><h2>{data ? `OPAI ${planName}` : "Membership"}</h2><div className="op-member-price">{data ? `₹${enabled ? data.limits.price_inr : 0}` : "—"} <small>/ month · list price</small></div><p>{enabled ? (data.expires_at ? `Complimentary test access until ${new Date(data.expires_at).toLocaleString()}. No charge or auto-renewal.` : "Free plan active. Subscription allowances are enforced by the server.") : "Plan enforcement is not active. Existing service limits apply."}</p><a className="op-member-link" href="/pricing">Compare Free, Pro and Pro+</a></section>
    <section aria-labelledby="usage-heading"><div className="op-member-nav"><h2 id="usage-heading">Your recorded usage</h2><button type="button" onClick={() => setRefresh(n => n + 1)} disabled={loading}>Refresh</button></div>
      {loading && <p role="status">Loading your usage…</p>}
      {error && <p role="alert">Unable to load usage: {error}</p>}
      {data && enabled && <><div className="op-member-grid">
        <Usage label="Reserved file storage (MB)" value={(data.reserved_file_bytes / 1048576).toFixed(2)} limit={data.limits.storage_bytes / 1048576} note={`Quota ${data.limits.storage_bytes / 1048576} MB · max file ${data.limits.max_file_bytes / 1048576} MB. Includes pending uploads.`}/>
        <Usage label="Monthly email credits used" value={data.usage.email_month} limit={data.limits.emails_month} note={`${Math.max(0,data.limits.emails_month-data.usage.email_month)} remaining this UTC month.`}/>
        <Usage label="Daily email credits used" value={data.usage.email_day} limit={data.limits.emails_day} note="Provider and rolling 24-hour safety limits may be lower."/>
        <Usage label="Daily shared AI requests" value={data.usage.ai_day} limit={data.limits.ai_day} note={`${Math.max(0,data.limits.ai_day-data.usage.ai_day)} remaining across KARNA and other AI-enabled modules.`}/>
        <Usage label="Knowledge sources" value={data.knowledge_sources} note="Private KARNA library; existing library limits apply."/>
        <Usage label="Confirmed file storage (MB)" value={(data.file_bytes/1048576).toFixed(2)} note="Excludes extracted text and database records."/>
      </div><p className="op-member-note">Daily reset: {resetDay && new Date(resetDay).toLocaleString()}. Monthly reset: first of the next UTC month. Counters start at activation and count reserved attempts, including failed AI or email attempts. Deleting chats or disconnecting Gmail does not restore credits.</p></>}
      {data && !enabled && <><div className="op-member-grid">
        <Usage label="Stored files (MB)" value={(data.file_bytes / 1048576).toFixed(2)} limit={data.current_file_quota_bytes / 1048576} note={`Current file quota: ${data.current_file_quota_bytes / 1048576} MB. Excludes extracted knowledge and database text.`}/>
        <Usage label="Emails logged this month" value={data.emails_logged_this_month} note="Recorded sent-mail history, not a billing credit balance."/>
        <Usage label="KARNA messages saved today" value={data.messages_saved_today} note="Saved user messages, not a billable request counter."/>
        <Usage label="Knowledge sources" value={data.knowledge_sources} note="Your current private KARNA knowledge library."/>
      </div><p className="op-member-note">Daily and monthly periods use UTC. Deleted chats or disconnected Gmail history may reduce recorded counts. Subscription quotas are not yet enforced.</p></>}
    </section>
    {enabled && (pending.length>0 || cleanupError) && <section className="op-member-panel"><h2>Unfinished uploads</h2><p>Reserved space can be released after the original upload URL expires. Refresh to update eligibility.</p>{cleanupError && <p role="alert">{cleanupError}</p>}{pending.map(d=><div className="op-member-nav" key={d.id}><p>{d.filename} · {(d.size_bytes/1048576).toFixed(2)} MB</p><button disabled={!d.can_delete || deleting!==null} onClick={()=>removePending(d.id)}>{d.can_delete ? "Remove" : "URL still active"}</button></div>)}</section>}
    <section className="op-member-panel"><h2>Billing & renewal</h2><p>No paid subscription or renewal is active. Checkout, billing history, invoices and cancellation controls will be available when verified billing is implemented.</p></section>
  </main>;
}
