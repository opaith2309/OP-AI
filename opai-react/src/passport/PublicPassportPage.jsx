import {useEffect,useState} from 'react';
import '../shared/page.css';
import './passport.css';
import {BASE} from '../lib/api.js';
import Portfolio from './Portfolio.jsx';
export default function PublicPassportPage(){
 const [data,setData]=useState(null),[error,setError]=useState('');
 useEffect(()=>{const ctrl=new AbortController();const handle=window.location.pathname.replace(/\/+$/,'').split('/').pop();
  fetch(`${BASE}/passport/public/${encodeURIComponent(handle)}`,{signal:ctrl.signal,cache:'no-store',credentials:'omit'}).then(r=>{if(!r.ok)throw new Error(r.status===404?'This portfolio is not published or no longer available.':'Could not load the portfolio.');return r.json();}).then(setData).catch(e=>{if(!ctrl.signal.aborted)setError(e.message);});return()=>ctrl.abort();},[]);
 return <main className="sp-public"><div className="sp-public-nav"><a href="/">OPAI ↗</a><button onClick={()=>window.print()}>Print / Save PDF</button></div>{data?<Portfolio p={data.portfolio}/>:<p role="status">{error||'Loading portfolio…'}</p>}<p className="sp-public-foot">Create your own Student Passport with <a href="/signup">OPAI</a>.</p></main>;
}
