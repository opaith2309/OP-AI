export const SECTIONS = [['education','Education'],['projects','Projects'],['experience','Experience'],['achievements','Achievements'],['certifications','Certifications'],['research','Research & publications']];
export default function Portfolio({p}) {
  return <article className={`sp-portfolio sp-${p.theme}`}>
    <div className="sp-brand"><img src="/assets/opai-logo-96.png" width="28" height="28" alt=""/> OPAI / STUDENT PASSPORT</div>
    <div className="sp-identity"><div className="sp-avatar" aria-hidden="true">{(p.name.trim()[0]||'S').toUpperCase()}</div><div><h1>{p.name||'Your name'}</h1><p>{p.headline}</p><p className="sp-muted">{[p.institution,p.graduation&&`Class of ${p.graduation}`].filter(Boolean).join(' · ')}</p></div></div>
    {p.bio&&<p className="sp-bio">{p.bio}</p>}
    {p.skills.length>0&&<section><h2>Skills</h2><div className="sp-skills">{p.skills.filter(Boolean).map((s,i)=><span key={i}>{s}</span>)}</div></section>}
    {SECTIONS.map(([key,label])=>p[key].some(e=>e.title||e.detail)&&<section key={key}><h2>{label}</h2>{p[key].filter(e=>e.title||e.detail).map((e,i)=><div className="sp-entry" key={i}><strong>{e.title}</strong><p>{e.detail}</p></div>)}</section>)}
    {p.links.length>0&&<section><h2>Professional links</h2><div className="sp-links">{p.links.filter(l=>/^https:\/\//i.test(l.url)).map((l,i)=><a key={i} href={l.url} target="_blank" rel="noopener noreferrer nofollow">{l.label||l.url} ↗</a>)}</div></section>}
    <footer>Student-provided information · Not independently verified or an official identity document.</footer>
  </article>;
}
