import { useEffect, useState } from 'react';
import { api } from '../lib/api.js';
import { dailyQuota } from './quota.js';

export default function DailyQuota({ generating, exhausted, onAvailable }) {
  const [quota, setQuota] = useState(null);
  useEffect(() => {
    if (generating) return;
    let timer, seq = 0;
    async function refresh() {
      clearTimeout(timer);
      const request = ++seq;
      try {
        const data = await api('/membership/usage');
        if (request !== seq) return;
        const next = dailyQuota(data);
        setQuota(next);
        if (!next) return;
        if (next.remaining > 0 && exhausted) onAvailable('');
        // Recheck with the server at midnight UTC. Avoid tight loops on clock skew.
        timer = setTimeout(refresh, Math.min(86400000, Math.max(30000, next.reset - Date.now() + 1000)));
      } catch {
        if (request === seq) setQuota(null);
      }
    }
    refresh();
    window.addEventListener('focus', refresh);
    return () => {
      seq++;
      clearTimeout(timer);
      window.removeEventListener('focus', refresh);
    };
  }, [generating, exhausted, onAvailable]);

  if (!quota || generating) return null;
  const local = new Date(quota.reset).toLocaleString(undefined, {
    day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', timeZoneName: 'short',
  });
  return <p className="kr-fine" role="status">
    {quota.remaining} of {quota.limit} shared AI requests left · Resets {local}
    {' · '}<a href="/membership" style={{color:'inherit'}}>Membership</a>
  </p>;
}
