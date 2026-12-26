// Parse locally. Never fetch or preview a model-supplied destination.
export function externalLink(raw) {
  if (typeof raw !== 'string' || raw.length > 2048 || !/^https:\/\/[a-z0-9]/i.test(raw)) return null;
  if (/[\s\\<>"\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u.test(raw)) return null;
  const authority = raw.slice(8).split(/[/?#]/, 1)[0];
  if (!/^[a-z0-9.-]+(?::443)?$/i.test(authority)) return null;
  let url;
  try { url = new URL(raw); } catch { return null; }
  const host = url.hostname;
  if (host.length > 253 || !/\.[a-z]{2,}$/i.test(host) ||
      /\.(localhost|local|internal|lan|home|invalid|onion)$/i.test(host) ||
      host.split('.').some(part => part.startsWith('xn--') || !/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(part))) return null;
  let action = 'Visit website';
  if (['youtube.com','www.youtube.com','m.youtube.com','music.youtube.com','youtu.be'].includes(host)) {
    if (url.pathname === '/redirect') return null;
    action = url.pathname === '/results' ? 'Search YouTube' :
      url.pathname === '/playlist' ? 'Open playlist' :
      host === 'youtu.be' || /^\/(watch|shorts|live|embed)(\/|$)/.test(url.pathname) ? 'Watch on YouTube' : 'Open YouTube';
  } else if (/\.pdf$/i.test(url.pathname)) action = 'Open PDF';
  else if (host === 'github.com' || host === 'www.github.com') action = 'Open GitHub';
  return { href: url.href, host, action };
}

export function splitLinks(text) {
  const parts = [];
  let cursor = 0;
  for (const match of text.matchAll(/(?:^|[\s(<\[{])((?:https:\/\/|www\.)[^\s<>"`]+)/gi)) {
    const raw = match[1];
    const start = match.index + match[0].length - raw.length;
    let end = raw.replace(/[.,;:!?\]}’”]+$/u, '').length;
    let balance = 0;
    for (const c of raw.slice(0, end)) balance += (c === '(') - (c === ')');
    while (balance < 0 && raw[end - 1] === ')') { end--; balance++; }
    const value = raw.slice(0, end);
    const link = externalLink(/^www\./i.test(value) ? 'https://' + value : value);
    if (!link) continue;
    if (start > cursor) parts.push(text.slice(cursor, start));
    parts.push(link);
    cursor = start + end;
  }
  if (cursor < text.length) parts.push(text.slice(cursor));
  return parts;
}
