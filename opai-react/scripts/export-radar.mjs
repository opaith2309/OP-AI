// Run from any directory. The backend uses the checked-in snapshot, never the network.
import { PROGRAMS } from '../src/programs/data.js';
import { EVENTS } from '../src/hackathons/data.js';
import { writeFileSync } from 'node:fs';
const entries = [
  ...PROGRAMS.map(p => ({id:`program:${p.id}`, kind:p.kind, title:p.n, organizer:p.o, summary:p.blurb, eligibility:p.who || '', url:p.u, source:p.ul, windows:p.windows || [], note:p.note || '', path:'/programs'})),
  ...EVENTS.map(e => ({id:`event:${e.id}`,kind:e.t, title:e.n, organizer:e.o, summary:e.i || '', eligibility:'Check organizer requirements.', url:e.u, source:e.v, windows:e.d ? [{e:e.d, sure:null, ns:true, l:'Listed registration deadline'}] : [], recurring:!!e.rec, mode:e.m || '', fee:e.f || '', path:'/hackathons'}))
];
writeFileSync(new URL('../../opai-backend/app/modules/radar/catalog.json',import.meta.url),JSON.stringify({snapshot_label:'Existing OPAI catalog (source notes dated 30 Nov 2026; not live-verified)',entries},null,2)+'\n');
console.log(`Exported ${entries.length} entries`);
