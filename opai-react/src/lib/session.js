import { supabase } from './supabase.js';

/* Browser-side copies of a user's data (the pages cache in localStorage under "opai-*") must never survive
   a logout or an account switch, or the next person on this browser would see them. */
const KEEP = new Set(['opai-theme']);

export function clearUserCache() {
  try {
    Object.keys(localStorage)
      .filter((k) => (k.startsWith('opai-') || k.startsWith('opai_') || k === 'opa_session') && !KEEP.has(k))
      .forEach((k) => localStorage.removeItem(k));
    // Do not clear unrelated OAuth/session state for the whole origin.
    Object.keys(sessionStorage).filter(k => k.startsWith('opai-') || k.startsWith('opai_')).forEach(k => sessionStorage.removeItem(k));
  } catch (e) {
    /* storage blocked */
  }
}

/* Call right after sign-in. If a different account was last used on this browser, wipe the old cache first. */
export function adoptUser(user) {
  try {
    const prev = localStorage.getItem('opai_uid');
    if (prev !== user.id) clearUserCache();
    localStorage.setItem('opai_uid', user.id);
    localStorage.setItem('opai_sc_email', (user.email || '').toLowerCase());
    localStorage.setItem('opai_sc_photo', user.user_metadata?.avatar_url || '');
  } catch (e) {
    /* storage blocked: pages will just fetch the profile themselves */
  }
}

let signingOut = false;
export async function logout() {
  if (signingOut) return;
  signingOut = true;
  try {
    if (supabase) {
      const { error } = await supabase.auth.signOut({ scope: 'local' });
      if (error) throw error;
    }
    clearUserCache();
    window.location.replace('/login');
  } catch {
    signingOut = false;
    window.alert('Could not log out. Check your connection and try again.');
  }
}

// One protected-page redirect owner; API and cloud sync only report failures.
export function watchSession(userId, onInvalid) {
  let leaving = false;
  function leave(clear) {
    if (leaving) return;
    leaving = true;
    if (clear && localStorage.getItem('opai_uid') === userId) clearUserCache();
    onInvalid();
  }
  supabase.auth.onAuthStateChange((event, session) => {
    if (event === 'SIGNED_OUT' || (event === 'INITIAL_SESSION' && !session)) {
      if (!signingOut) leave(true);
    } else if (session?.user?.id && session.user.id !== userId) leave(false);
  });
  window.addEventListener('storage', event => {
    if (event.key === 'opai_uid' && event.newValue !== userId) leave(false);
  });
  return () => leaving;
}
