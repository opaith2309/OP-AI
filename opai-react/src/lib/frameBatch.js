/* Coalesces rapid updates (streamed AI text) into at most one React update per ~45 ms, always the newest value.
   Without it, every network chunk re-renders the whole page. flush() applies the pending value now; cancel() drops it. */
export function frameBatch(apply, minGap = 45) {
  let pending;
  let has = false;
  let raf = 0;
  let last = 0;
  const take = () => { const v = pending; has = false; pending = undefined; return v; };
  const run = (now) => {
    raf = 0;
    if (!has) return;
    if (now - last < minGap) { raf = requestAnimationFrame(run); return; }
    last = now;
    apply(take());
  };
  const push = (v) => { pending = v; has = true; if (!raf) raf = requestAnimationFrame(run); };
  push.flush = () => { if (raf) cancelAnimationFrame(raf); raf = 0; if (has) apply(take()); };
  push.cancel = () => { if (raf) cancelAnimationFrame(raf); raf = 0; has = false; pending = undefined; };
  return push;
}
