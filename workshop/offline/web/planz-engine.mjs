import {solve} from './planz-native.mjs';
import {checkBoard,localSelection,sha256Text} from './planz-phase.mjs';
const fail=m=>{throw Error(m)};
const id=x=>typeof x==='string'&&/^[A-Z]+(?:_[A-Z]+)*$/.test(x);
const str=(v,n)=>typeof v==='string'&&v.trim().length>0&&v.length<=n;
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
export const ROUTES={desk:'Clarify / Human Terminal',research:'Atlas + Compost',school:'Coding school',site:'Site Forge',ground:'Living Ground options',habit:'Kairos habit draft'};
const forbidden=new Set(['AUTHORITY_GRANTED','REAL_HUMAN_CONSENT','DEPLOYED_PRODUCTION','AUTOMATED_EXTERNAL_CONTACT','EVIDENCE_ADMITTED','REAL_SOURCE_INDEPENDENCE_ESTABLISHED','PRIVATE_CONTENT_PUBLISHED']);
const fact=x=>id(x)&&!forbidden.has(x);
const unique=x=>new Set(x).size===x.length;
const keys=(o,k)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===k.split(' ').sort().join('|');
export function validate(s){
 if(!keys(s,'schema id title purpose authority goals tasks')||s.schema!=='planz.workshop-seed/v1'||s.authority!=='NONE'||!str(s.id,80)||!str(s.title,120)||!str(s.purpose,500)||!Array.isArray(s.tasks)||s.tasks.length<1||s.tasks.length>20||!Array.isArray(s.goals)||!s.goals.length||s.goals.length>5)fail('Invalid bounded plan seed.');
 const ids=s.tasks.map(t=>t.id);if(!unique(ids)||ids.some(x=>!id(x)))fail('Invalid or duplicate step ID.');
 const facts=new Set(s.tasks.flatMap(t=>Array.isArray(t.add)?t.add:[]));if(facts.size>20)fail('Use at most twenty plan facts.');
 for(const t of s.tasks){if(!keys(t,'id title pre add route done query region cost due source')||!str(t.title,160)||!str(t.done,500)||!str(t.query,320)||!str(t.region,80)||!Object.hasOwn(ROUTES,t.route)||!Array.isArray(t.pre)||!Array.isArray(t.add)||!t.add.length||!unique(t.add)||!unique(t.pre)||![...t.pre,...t.add].every(fact)||!t.pre.every(x=>facts.has(x))||!Number.isInteger(t.cost)||t.cost<1||t.cost>20||typeof t.due!=='string'||(t.due!==''&&!/^\d{4}-\d{2}-\d{2}$/.test(t.due))||typeof t.source!=='string'||t.source.length>500||(t.source!==''&&!/^https:\/\//.test(t.source)))fail('Invalid step: '+t.id);}
 for(const g of s.goals){if(!keys(g,'id title facts')||!id(g.id)||!str(g.title,120)||!Array.isArray(g.facts)||!g.facts.length||!unique(g.facts)||!g.facts.every(f=>facts.has(f)))fail('Invalid goal.');}
 if(!unique(s.goals.map(g=>g.id)))fail('Duplicate goal.');return s;
}
export function state(seed,events=[]){
 validate(seed);if(!Array.isArray(events)||events.length>200)fail('Too many plan observations.');
 const statuses={},notes={},facts=new Set();const map=new Map(seed.tasks.map(t=>[t.id,t]));
 for(const e of events){if(!keys(e,'step decision note at')||!map.has(e.step)||!['report','hold','reopen'].includes(e.decision)||!str(e.note,1200)||!str(e.at,40)||Number.isNaN(Date.parse(e.at)))fail('Invalid local observation.');
 const t=map.get(e.step);if(e.decision==='report'&&(!t.pre.every(f=>facts.has(f))||statuses[t.id]==='held'||statuses[t.id]==='reported'))fail('Step is not ready to report.');
 statuses[t.id]=e.decision==='report'?'reported':e.decision==='hold'?'held':'pending';notes[t.id]=e.note;
 // Recompute only supported reports. A reopened prerequisite invalidates dependent readiness.
 facts.clear();let change=true;while(change){change=false;for(const x of seed.tasks)if(statuses[x.id]==='reported'&&x.pre.every(f=>facts.has(f)))for(const f of x.add)if(!facts.has(f)){facts.add(f);change=true}}
 // Invalidate any downstream report whose basis disappeared; retain observation history.
 for(const x of seed.tasks)if(statuses[x.id]==='reported'&&!x.pre.every(f=>facts.has(f)))statuses[x.id]='needs-review';
 }
 return {statuses,notes,facts:[...facts].sort()};
}
export function plan(seed,events,goalId){
 const s=state(seed,events),goal=seed.goals.find(g=>g.id===goalId);if(!goal)fail('Choose a goal.');
 const tasks=seed.tasks.filter(t=>!['reported','held'].includes(s.statuses[t.id])),actions=tasks.map(t=>({name:t.id,pre:t.pre,add:t.add,del:[],cost:t.cost}));
 const result=goal.facts.every(f=>s.facts.includes(f))?{status:'REVIEW_READY_SELF_REPORTED',steps:[],cost:0,expanded:0}:actions.length?solve(actions,s.facts,goal.facts):{status:'HOLD_UNREACHABLE_GOAL',steps:[],cost:null,expanded:0};
 // Independent forward verification does not use solver's replay/default goal.
 const verify=new Set(s.facts);let cost=0;for(const k of result.steps){const t=tasks.find(t=>t.id===k);if(!t||!t.pre.every(f=>verify.has(f)))fail('Independent plan replay failed.');t.add.forEach(f=>verify.add(f));cost+=t.cost}
 if(result.status==='PLAN_FOUND'&&(cost!==result.cost||!goal.facts.every(f=>verify.has(f))))fail('Independent plan replay did not reach goal.');
 return {...result,...s,goal:goalId,authority:'NONE',fieldVerified:false,externalActions:0};
}
export async function select(seed,step,decision,at){
 validate(seed);const t=seed.tasks.find(t=>t.id===step);if(!t)fail('Unknown step.');
 const card={id:t.id,source:t.source||'local:'+seed.id,next:t.title,phase:'DISCERN',lane:'NEXT'};
 checkBoard({authority:'none',records:[card]});return localSelection(card,decision,await sha256Text(JSON.stringify(seed)),at);
}
export async function pack(seed,events,goal){
 const receipt=plan(seed,events,goal),body={schema:'planz.workshop-save/v1',seed,events,goal,receipt};return {...body,sha256:await sha256Text(JSON.stringify(body))}
}
export async function unpack(p){
 if(!keys(p,'schema seed events goal receipt sha256')||p.schema!=='planz.workshop-save/v1')fail('Invalid plan backup.');
 const {sha256,...body}=p;if(sha256!==await sha256Text(JSON.stringify(body)))fail('Plan backup changed.');
 if(!eq(p.receipt,plan(p.seed,p.events,p.goal)))fail('Plan replay disagrees.');return p;
}
export function custom(title,purpose,rows){
 const words='ABCDEFGHIJKLMNOPQRSTUVWXYZ';
 const tasks=rows.map((r,i)=>({id:'STEP_'+words[i],title:r.title,pre:i?['DONE_'+words[i-1]]:[],add:['DONE_'+words[i]],route:r.route,done:r.done,query:r.title,region:'My plan',cost:1,due:'',source:''}));
 return validate({schema:'planz.workshop-seed/v1',id:'LOCAL-PLAN',title,purpose,authority:'NONE',tasks,goals:[{id:'DONE',title:'Review my result',facts:tasks.length?tasks.at(-1).add:[]}]});
}
