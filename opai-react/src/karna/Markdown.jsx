import { externalLink, splitLinks } from './smartLinks.js';
import { sourceUrl } from './webSearch.js';
import { createContext, useContext, memo, useMemo, useState } from 'react';
import { LINKS, parseMarkdown } from './markdown.js';
import './markdown.css';

const Sources = createContext([]);

const Streaming = createContext(false);

function External({ link, label }) {
  if (useContext(Streaming)) return <span>{label || link.href}</span>;
  return <a className="md-external" href={link.href} title={link.href}
    target="_blank" rel="noopener noreferrer">
    <span>{label || link.action}</span> <small>{link.host} ↗</small>
  </a>;
}

function Citation({ label }) {
  const source = useContext(Sources).find(item => item.label === label);
  const href = sourceUrl(source);
  return href ? <a href={href} title={source.title} rel="noopener noreferrer" target="_blank">[{label}]</a>
    : <span>[{label}]</span>;
}

/* Inline: `code`, **bold**, *italic*, [text](/internal-page), <br>. Only closed pairs match, so half-streamed
   text shows as plain characters until its closing mark arrives. Anything else is rendered as TEXT by React. */
const TOKEN = /(`[^`\n]+`|\*\*[^*\n]+?\*\*|\[[^\]\n]+\]\((?:[^()\s]|\([^()\s]*\))+\)|\*[^*\s][^*\n]*\*|\[S\d+\]|<br\s*\/?>)/i;

function inline(s, k = '') {
  return s.split(TOKEN).map((p, i) => {
    if (!p) return null;
    const key = `${k}${i}`;
    let m;
    if (/^\[S\d+\]$/.test(p)) return <Citation key={key} label={p.slice(1, -1)} />;
    if (/^<br\s*\/?>$/i.test(p)) return <br key={key} />;
    if (p.length > 2 && p.startsWith('`') && p.endsWith('`')) return <code key={key}>{p.slice(1, -1)}</code>;
    if ((m = p.match(/^\*\*([^*\n]+?)\*\*$/))) return <strong key={key}>{inline(m[1], `${key}.`)}</strong>;
    if ((m = p.match(/^\[([^\]\n]+)\]\((\S+)\)$/))) {
      const link = externalLink(m[2]);
      if (link) return <External key={key} link={link} label={m[1]} />;
      return LINKS.has(m[2]) ? <a key={key} href={m[2]}>{m[1]}</a> : <span key={key}>{m[1]}</span>;
    }
    if ((m = p.match(/^\*([^*\s][^*\n]*)\*$/))) return <em key={key}>{inline(m[1], `${key}.`)}</em>;
    return splitLinks(p).map((part, index) => typeof part === 'string'
      ? part : <External key={key + '-' + index} link={part} />);
  });
}

/* a soft line break inside a paragraph is kept as a real break */
const withBreaks = (text) => text.split('\n').flatMap((l, i) => (i ? [<br key={`b${i}`} />, ...inline(l, `l${i}-`)] : inline(l, 'l0-')));

function CodeBlock({ lang, text }) {
  const [done, setDone] = useState(false);
  const copy = async () => {
    try { await navigator.clipboard.writeText(text); setDone(true); setTimeout(() => setDone(false), 1400); } catch { /* clipboard blocked */ }
  };
  return (
    <figure className="md-code">
      <figcaption><span>{lang || 'code'}</span><button type="button" onClick={copy}>{done ? 'Copied' : 'Copy'}</button></figcaption>
      <pre><code>{text}</code></pre>
    </figure>
  );
}

function List({ items, ordered, start }) {
  const Tag = ordered ? 'ol' : 'ul';
  return (
    <Tag className={`md-list ${ordered ? 'md-ol' : 'md-ul'}`} style={ordered && start > 1 ? { counterReset: `md ${start - 1}` } : undefined}>
      {items.map((it, i) => (
        <li key={i}>
          {inline(it.text.replace(/\n/g, ' '))}
          {it.kids.length > 0 && <List items={it.kids} ordered={it.kids[0].ordered} start={it.kids[0].num || 1} />}
        </li>
      ))}
    </Tag>
  );
}

function Block({ b }) {
  const co = b.callout ? ' md-callout' : '';
  switch (b.t) {
    case 'h': return <div className={`md-h md-h${b.level}`} role="heading" aria-level={b.level + 2}>{inline(b.text)}</div>;
    case 'p': return <p className={`md-p${co}`}>{withBreaks(b.text)}</p>;
    case 'list': return co ? <div className="md-callout"><List {...b} /></div> : <List {...b} />;
    case 'quote': return <blockquote className="md-quote">{withBreaks(b.text)}</blockquote>;
    case 'hr': return <hr className="md-hr" />;
    case 'code': return <CodeBlock lang={b.lang} text={b.text} />;
    case 'table': return (
      <div className="md-tablewrap" tabIndex={0} role="region" aria-label="Table">
        <table className="md-table">
          <thead><tr>{b.head.map((c, i) => <th key={i} style={b.align[i] ? { textAlign: b.align[i] } : undefined}>{inline(c)}</th>)}</tr></thead>
          <tbody>{b.rows.map((r, ri) => <tr key={ri}>{r.map((c, i) => <td key={i} style={b.align[i] ? { textAlign: b.align[i] } : undefined}>{inline(c)}</td>)}</tr>)}</tbody>
        </table>
      </div>
    );
    default: return null;
  }
}

function Markdown({ t, sources = [], streaming = false }) {
  const blocks = useMemo(() => parseMarkdown(t), [t]);
  return <Streaming.Provider value={streaming}><Sources.Provider value={sources}><div className="md">{blocks.map((b, i) => <Block key={i} b={b} />)}</div></Sources.Provider></Streaming.Provider>;
}

export default memo(Markdown);
