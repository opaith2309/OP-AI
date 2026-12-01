import { PLANS, FEATURE_GROUPS, SIGNATURE_FEATURES } from './plans.js';
import './pricing.css';

export default function Pricing({ standalone = false }) {
  return (
    <section id="pricing" className="op-pricing" aria-labelledby="op-price-heading">
      <div className="op-price-wrap">
        {standalone && <nav className="op-price-nav" aria-label="Pricing navigation"><a href="/">OPAI home</a><a href="/menu">Workspace</a></nav>}
        <header className="op-price-head">
          <p className="op-price-kicker">OPAI / MEMBERSHIP</p>
          <h2 id="op-price-heading">One platform. Every ambition.</h2>
          <p>Your academics. Your intelligence. Your opportunities. Your future.</p>
          <p className="op-price-notice">Membership roadmap · Plan enforcement is being rolled out. Advanced features are planned; manual UPI checkout is subject to availability in your membership dashboard.</p>
        </header>
        <div className="op-price-grid">
          {PLANS.map(plan => (
            <article key={plan.id} className={`op-price-card${plan.id === 'pro' ? ' op-price-featured' : ''}`}>
              <div className="op-price-name"><h3>{plan.name}</h3>{plan.id === 'pro' && <span>Recommended</span>}</div>
              <p className="op-price-desc">{plan.description}</p>
              <p className="op-price-amount">₹{plan.price}<small>{plan.price === 0 ? " · free forever" : " / month"}</small></p>
              <div className="op-price-quota"><strong>{plan.storage}</strong><span>Private file storage</span><strong>{plan.emails}</strong><span>Emails / month</span><strong>{plan.ai}</strong><span>Shared AI requests / day</span></div>
              <ul>{plan.features.map(feature => <li key={feature}>{feature}</li>)}</ul>
              {plan.id === 'free' ? <a className="op-price-action" href="/signup">Get started free</a> : <a className="op-price-action" href="/membership">View upgrade options</a>}
            </article>
          ))}
        </div>
        {standalone && <>
          <section className="op-price-compare" aria-labelledby="op-compare-heading">
            <h2 id="op-compare-heading">Compare memberships</h2>
            <p>Feature roadmap. A Yes indicates intended access, not necessarily a feature that is live today. Check your membership dashboard for enforced allowances.</p>
            {FEATURE_GROUPS.map(group => <details key={group.title} className="op-price-detail" open>
              <summary>{group.title}</summary>
              <div className="op-price-table-scroll" tabIndex={0} role="region" aria-label={group.title}>
                <table><thead><tr><th scope="col">Feature</th><th scope="col">Free</th><th scope="col">Pro</th><th scope="col">Pro+</th></tr></thead><tbody>
                  {group.rows.map(([feature, ...levels]) => <tr key={feature}><th scope="row">{feature}</th>{levels.map((level, i) => <td key={i}>{level}</td>)}</tr>)}
                </tbody></table>
              </div>
            </details>)}
          </section>
          <section className="op-price-compare"><h2>Built for your growth</h2><div className="op-price-signatures">{SIGNATURE_FEATURES.map(([name, tier, description]) => <article key={name}><small>{tier} · Planned</small><h3>{name}</h3><p>{description}</p></article>)}</div></section>
          <section className="op-price-compare"><h2>Your data stays yours</h2><p>Account security, privacy, data export, account deletion, basic opportunities and essential academic management stay available on every plan.</p><a href="/membership">View your membership &amp; usage</a></section>
        </>}
        <p className="op-price-foot">Proposed allowances, subject to activation. Email sending requires a connected Gmail account and is subject to provider limits and anti-abuse rules. AI usage is subject to fair-use limits.</p>
      </div>
    </section>
  );
}
