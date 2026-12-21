import { useEffect, useRef, useState } from 'react';
import { logout } from '../lib/session.js';
import { supabase } from '../lib/supabase.js';
import './accountMenu.css';

export default function AccountMenu() {
  const [open, setOpen] = useState(false);
  const [email, setEmail] = useState('');
  const root = useRef(null), trigger = useRef(null);
  useEffect(() => {
    let active = true;
    supabase?.auth.getSession().then(({ data }) => { if (active) setEmail(data?.session?.user?.email || ''); }).catch(() => {});
    return () => { active = false; };
  }, []);
  useEffect(() => {
    if (!open) return;
    const outside = e => { if (!root.current?.contains(e.target)) setOpen(false); };
    const escape = e => { if (e.key === 'Escape') { setOpen(false); trigger.current?.focus(); } };
    document.addEventListener('pointerdown', outside);
    document.addEventListener('keydown', escape);
    return () => { document.removeEventListener('pointerdown', outside); document.removeEventListener('keydown', escape); };
  }, [open]);
  return <div className="account-menu" ref={root}>
    <button ref={trigger} className="account-trigger" type="button" aria-label="Account options" aria-expanded={open} aria-controls="account-links" onClick={() => setOpen(v => !v)}>
      {email ? email[0].toUpperCase() : <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7"><circle cx="12" cy="8" r="3.5"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/></svg>}
    </button>
    {open && <div className="account-popover" id="account-links">
      <div className="account-popover-label"><strong>Your account</strong><small>{email || 'Signed-in workspace'}</small></div>
      <a href="/profile">My profile <span aria-hidden="true">↗</span></a>
      <a href="/settings">Account settings <span aria-hidden="true">↗</span></a>
      <button type="button" className="account-signout" onClick={() => { setOpen(false); void logout(); }}>Sign out <span aria-hidden="true">↗</span></button>
    </div>}
  </div>;
}
