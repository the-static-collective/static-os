// Independent replay of the resource conservation and check boundary.
// Does not call engine.replay or engine.frontier.
import {recipes,kinds} from './hotstreak-engine.mjs';
const fail=s=>{throw Error('Witness: '+s)};
function sums(xs,pool){const o={};for(const x of xs){const a=pool.get(x.asset);if(!a||!Number.isSafeInteger(x.qty)||x.qty<1)fail('unidentified allocation');o[a.kind]=(o[a.kind]||0)+x.qty}return o}
function equal(a,b){return Object.keys(a).sort().join()===Object.keys(b).sort().join()&&Object.keys(a).every(k=>a[k]===b[k])}
export function witness(s){
 const pool=new Map(),builds=new Map(),events=new Set(),refs=new Set(),history=[],table=new Map(recipes(s).map(r=>[r.id,r])),valid=kinds(s);
 function insert(a,parent=[],depth=0){if(pool.has(a.id)||events.has(a.id)||!Object.hasOwn(valid,a.kind)||a.qty<=0||!Number.isSafeInteger(a.qty))fail('duplicate or malformed asset');pool.set(a.id,{kind:a.kind,qty:a.qty,left:a.qty,parents:parent,depth})}
 for(const a of s.base)insert(a);
 for(const e of s.events){if(events.has(e.id)||pool.has(e.id))fail('duplicate event');events.add(e.id);
 if(e.kind==='stock')insert(e.asset);
 else if(e.kind==='report'){
 const r=table.get(e.recipe);if(!r)fail('unknown recipe');if(!equal(sums(e.consumed,pool),r.consumes)||!equal(sums(e.used,pool),r.uses))fail('wrong recipe quantities');
 const reserved=new Map();for(const x of [...e.consumed,...e.used])reserved.set(x.asset,(reserved.get(x.asset)||0)+x.qty);
 for(const [id,n] of reserved)if(pool.get(id).left<n)fail('double allocation or unavailable catalyst');
 for(const x of e.consumed)pool.get(x.asset).left-=x.qty;
 const parents=[...reserved.keys()];builds.set(e.id,{r,state:'awaiting check',parents,depth:1+Math.max(0,...parents.map(x=>pool.get(x).depth))});
 }else if(e.kind==='check'){
 const b=builds.get(e.report);if(!b||!['awaiting check','held'].includes(b.state))fail('invalid check transition');if((s.mode==='practice')!==(e.role==='practice-fixture'))fail('mode crossed');
 if(e.result==='met'){
 if(b.r.checkRole==='recipient'&&e.role==='self-check')fail('missing recipient report');if(typeof e.ref!=='string'||!e.ref.trim()||refs.has(e.ref.trim().toLowerCase()))fail('duplicate check reference');refs.add(e.ref.trim().toLowerCase());
 insert({id:'made-'+e.id,kind:b.r.output,qty:1},b.parents,b.depth);b.state='check reported met';
 }else if(e.result==='hold')b.state='held';else if(e.result==='not-met')b.state='check reported failed';else fail('invalid outcome');
 }else if(e.kind==='retire'){const a=pool.get(e.asset);if(!a||!Number.isSafeInteger(e.qty)||e.qty<1||a.left<e.qty)fail('impossible retire');a.left-=e.qty}
 else fail('unknown event');
 history.push({id:e.id,kind:e.kind,stock:[...pool.entries()].map(([id,a])=>[id,a.left]),reports:[...builds.entries()].map(([id,b])=>[id,b.state])});
 }
 return {history,stock:[...pool.entries()].map(([id,a])=>({id,kind:a.kind,remaining:a.left,depth:a.depth,parents:a.parents})),checks:history.length,authority:'NONE'};
}
