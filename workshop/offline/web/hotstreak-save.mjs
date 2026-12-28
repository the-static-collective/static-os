import {replay,frontier} from './hotstreak-engine.mjs';import {witness} from './hotstreak-witness.mjs';
const str=x=>JSON.stringify(x);
const fail=x=>{throw Error(x)};
export function checked(s){const p=replay(s),w=witness(s);const stock=p.stock.map(a=>({id:a.id,kind:a.kind,remaining:a.remaining,depth:a.depth,parents:a.parents}));if(str(p.history)!==str(w.history)||str(stock)!==str(w.stock))fail('Independent conservation replay disagrees.');return {p,w}}
const sha=async x=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(str(x)))),b=>b.toString(16).padStart(2,'0')).join('');
export async function pack(s){const {p,w}=checked(s);const body={schema:'static.hot-streak-save/v1',state:s,receipt:{stock:w.stock,reportStates:p.reports.map(b=>[b.id,b.state]),ready:frontier(s).filter(x=>x.ready).map(x=>x.recipe.id),witnessChecks:w.checks,fieldVerified:false,authority:'NONE'}};return {...body,sha256:await sha(body)}}
export async function unpack(v){if(!v||v.schema!=='static.hot-streak-save/v1')fail('Unknown Hot Streak backup.');const p=await pack(v.state);if(str(p)!==str(v))fail('Changed backup or replay receipt.');return v.state}
