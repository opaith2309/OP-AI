import { useEffect, useState } from 'react';
import { api } from '../lib/api.js';
import './manual-payments.css';
const names={pro:'Pro',pro_plus:'Pro+'};
export default function ManualPayments({onChange}) {
  const [data,setData]=useState(null), [err,setErr]=useState(''), [busy,setBusy]=useState(false), [ref,setRef]=useState(''), [plan,setPlan]=useState('pro');
  async function load(){setData(await api('/payments/manual'));}
  useEffect(()=>{let live=true;api('/payments/manual').then(d=>{if(live)setData(d)}).catch(e=>{if(live)setErr(e.message)});return()=>{live=false}},[]);
  async function act(path,body){setBusy(true);setErr('');try{await api(path,{method:'POST',body});setRef('');await load();onChange?.();}catch(e){setErr(e.message)}finally{setBusy(false)}}
  const active=data?.orders.find(x=>['created','pending'].includes(x.status));
  return <section className="op-member-panel op-manual"><h2>Manual UPI payments</h2>
    <p>30 days of access after manual verification. No automatic debit. Payment is not verified by OPAI until the receiving bank credit is matched by an administrator.</p>
    {err&&<p role="alert">{err}</p>}{!data&&!err&&<p>Loading payment options…</p>}
    {data&&!data.available&&<p>New payment requests are disabled. Do not send a payment without an active request.</p>}
    {data?.available&&!active&&<form onSubmit={e=>{e.preventDefault();act('/payments/manual',{plan})}}><label>Membership<select value={plan} onChange={e=>setPlan(e.target.value)}><option value="pro">Pro — ₹29 / 30 days</option><option value="pro_plus">Pro+ — ₹99 / 30 days</option></select></label><p>Same-plan renewal extends current access; changing tiers requires expiry of the current plan. Review the terms before paying.</p><a href="/terms">Terms &amp; payment policy</a><button disabled={busy}>Create payment request</button></form>}
    {active?.status==='created'&&<div className="op-manual-order"><h3>OPAI {names[active.plan]} · ₹{active.amount_inr}</h3><p>Order: {active.id}</p>{data.available?<><p>Open your UPI app and pay exactly ₹{active.amount_inr} to the following UPI ID. Check the recipient name against the expected name: {active.payee_name}. If it differs, stop and contact support.</p><code>{active.payee}</code><button type="button" onClick={()=>navigator.clipboard.writeText(active.payee).catch(()=>setErr('Could not copy. Copy the UPI ID manually.'))}>Copy UPI ID</button></>:<p>Checkout is paused. Do not send new money. If you already paid, submit your reference below.</p>}
      <form onSubmit={e=>{e.preventDefault();act(`/payments/manual/${active.id}/submit`,{reference:ref.trim()})}}><label>12-digit UPI transaction reference / RRN<input inputMode="numeric" required pattern="[0-9]{12}" maxLength={12} value={ref} onChange={e=>setRef(e.target.value)}/></label><p>Only submit after a successful payment. Never share your UPI PIN, OTP or bank password. If the reference is not 12 digits, contact support.</p><button disabled={busy}>Submit for verification</button></form><p>Created the wrong request? Contact OPAI support before paying or starting another request.</p></div>}
    {active?.status==='pending'&&<p role="status">Payment request submitted for manual verification. Do not pay again. Your current plan remains active until review.</p>}
    {data?.orders.length>0&&<><h3>Payment history</h3>{data.orders.map(o=><article className="op-manual-order" key={o.id}><strong>OPAI {names[o.plan]} · ₹{o.amount_inr} · {o.status}</strong><p>{new Date(o.created_at).toLocaleString()} · {o.reference?`Reference ${o.reference}`:'No reference submitted'}</p>{o.access_until&&<p>Access granted through {new Date(o.access_until).toLocaleString()}</p>}{o.note&&<p>{o.note}</p>}</article>)}</>}
    <button type="button" disabled={busy} onClick={()=>load().then(()=>onChange?.()).catch(e=>setErr(e.message))}>Refresh payments</button>
  </section>;
}
