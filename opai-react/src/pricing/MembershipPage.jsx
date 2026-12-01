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
  useEffect(() => {
    let live = true;
    setLoading(true); setError(''); setData(null);
    api('/me/membership').then(result => { if (live) setData(result); })
      .catch(e => { if (live) setError(e.message); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [refresh]);
  return <main className="op-member">
    <nav className="op-member-nav"><a href="/menu">← Workspace</a><ThemeToggle /></nav>
    <header><img src="/assets/opai-logo-96.png" alt="OPAI" width="44" height="44" /><p>OPAI / MEMBERSHIP</p><h1>My membership</h1><p>Manage your plan and view the usage recorded for your account.</p></header>
    <section className="op-member-panel"><h2>OPAI Free</h2><div className="op-member-price">₹0 <small>/ month</small></div><p>Paid memberships are planned and are not currently available to purchase.</p><a className="op-member-link" href="/pricing">Compare Free, Pro and Pro+</a></section>
    <section aria-labelledby="usage-heading"><div className="op-member-nav"><h2 id="usage-heading">Your recorded usage</h2><button type="button" onClick={() => setRefresh(n => n + 1)} disabled={loading}>Refresh</button></div>
      {loading && <p role="status">Loading your usage…</p>}
      {error && <p role="alert">Unable to load usage: {error}</p>}
      {data && <><div className="op-member-grid">
        <Usage label="Stored files (MB)" value={(data.file_bytes / 1048576).toFixed(2)} limit={data.current_file_quota_bytes / 1048576} note={`Current file quota: ${data.current_file_quota_bytes / 1048576} MB. Excludes extracted knowledge and database text.`}/>
        <Usage label="Emails logged this month" value={data.emails_logged_this_month} note="Recorded sent-mail history, not a billing credit balance."/>
        <Usage label="KARNA messages saved today" value={data.messages_saved_today} note="Saved user messages, not a billable request counter."/>
        <Usage label="Knowledge sources" value={data.knowledge_sources} note="Your current private KARNA knowledge library."/>
      </div><p className="op-member-note">Daily and monthly periods use UTC. Deleted chats or disconnected Gmail history may reduce recorded counts. Subscription quotas are not yet enforced.</p></>}
    </section>
    <section className="op-member-panel"><h2>Billing & renewal</h2><p>No paid subscription or renewal is active. Checkout, billing history, invoices and cancellation controls will be available when verified billing is implemented.</p></section>
  </main>;
}
