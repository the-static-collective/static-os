import {inspectUsefulDelta} from './jarvis-useful-delta.mjs';
export const SKILLS=[
 {id:'meeting',title:'Turn a meeting into something people can act on',route:'/first-fruit',input:'Approved notes and confirmation of what may be public',output:'Public update draft + private action list + opportunity status',check:'Organizer checks accuracy and can use the update and action list.',words:/meeting|newsletter|minutes|volunteer|committee|update/i},
 {id:'site',title:'Make a small business website people can use',route:'/site-forge',input:'Owner-approved name, services, contact details and intended action',output:'Offline one-page site + editable project + optional reusable template',check:'Owner tries the contact path and can identify what to edit.',words:/website|web site|landing page|business page|shop site|wordpress/i},
 {id:'files',title:'Check files or find exact duplicates without deleting anything',route:'/',input:'Permission to read the selected folders and agreed comparison goal',output:'Local exact-file check or collection comparison and review notes',check:'Recipient reviews missing, changed or extra files; no deletion or restoration inferred.',words:/duplicate|backup|folders?|missing files|copied|copy|photos/i},
 {id:'research',title:'Find prior research, documents and promising tools',route:'/advanced',input:'Specific question and authorized local archive or Atlas sources',output:'Source-linked findings, unresolved gaps and candidate tool pointers',check:'Recipient opens relevant citations and confirms which answer helps.',words:/research|archive|find|reference|sources?|history|search/i},
 {id:'teach',title:'Make a small repeatable text-processing tool',route:'/school',input:'Two before/after examples and a separate held-out check',output:'Checked bounded lesson/tool; optional safe skill cartridge',check:'Recipient supplies a new example and checks the output.',words:/rename|filename|sort|spreadsheet|list|text|automate|tool/i},
 {id:'plan',title:'Turn a stuck idea into a small, checkable plan',route:'/planz',input:'Goal, permission, resources and one observable definition of done',output:'Held action plan with missing prerequisites exposed',check:'Recipient chooses and can take a next step, or says what is blocked.',words:/plan|garden|organize|stuck|project|schedule/i}
];
const fail=m=>{throw Error(m)},str=(v,n=1000)=>typeof v==='string'&&v.trim().length>0&&v.length<=n, id=v=>typeof v==='string'&&/^[a-z0-9-]{1,80}$/.test(v),hash=v=>typeof v==='string'&&/^[a-f0-9]{64}$/.test(v),exact=(v,k)=>v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).length===k.length&&k.every(x=>Object.hasOwn(v,x)),iso=v=>typeof v==='string'&&Number.isFinite(Date.parse(v)),clone=v=>JSON.parse(JSON.stringify(v));
const modes=['practice','real'],results=['helpful','partial','not-helpful','declined','unresolved'];
export const skill=id=>SKILLS.find(s=>s.id===id);
export function match(need){return SKILLS.filter(s=>s.words.test(need));}
export function blank(mode='real'){if(!modes.includes(mode))fail('Invalid mode');return {schema:'static.first-fruit/v1',mode,events:[],authority:'NONE'}}
export function append(s,type,data){const out=clone(s);out.events.push({type,at:new Date().toISOString(),...clone(data)});replay(out);return out}
export function replay(s){
 if(!exact(s,['schema','mode','events','authority'])||s.schema!=='static.first-fruit/v1'||!modes.includes(s.mode)||s.authority!=='NONE'||!Array.isArray(s.events)||s.events.length>500)fail('Invalid First Fruit notebook');
 const cases=new Map(),refs=new Set(),cs=e=>{const c=cases.get(e.case);if(!c)fail('Unknown case');return c},uniqueRef=r=>{if(!str(r,160)||refs.has(r))fail('Use a distinct evidence reference.');refs.add(r)};
 for(const e of s.events){
  if(!iso(e.at)||!id(e.case))fail('Invalid event address');
  switch(e.type){
   case 'open':{
    if(!exact(e,['type','at','case','recipient','need','skill','parent'])||cases.has(e.case)||!id(e.recipient)||!str(e.need)||!skill(e.skill)||!(e.parent===null||id(e.parent)))fail('Invalid need');
    if(e.parent!==null){const p=cases.get(e.parent);if(!p?.feedback||p.recipient!==e.recipient)fail('Follow-on must refer to this recipient\'s recorded feedback.')}
    cases.set(e.case,{id:e.case,recipient:e.recipient,need:e.need,skill:e.skill,parent:e.parent,scope:null,artifacts:[],delivery:null,feedback:null,payment:null,method:null});break;
   }
   case 'scope':{const c=cs(e);if(!exact(e,['type','at','case','agreed','deliverable','check','terms','basis','ref'])||c.scope||e.agreed!==true||!str(e.deliverable)||!str(e.check)||!['gift','paid','not-decided'].includes(e.terms)||!str(e.basis))fail('Record the actual scope agreement first.');uniqueRef(e.ref);c.scope=e;break;}
   case 'artifact':{const c=cs(e);if(!exact(e,['type','at','case','name','sha256','bytes','kind'])||!c.scope||c.delivery||!str(e.name,180)||!hash(e.sha256)||!Number.isSafeInteger(e.bytes)||e.bytes<1||e.bytes>16*1024*1024||!['selected-file','meeting-draft'].includes(e.kind)||c.artifacts.some(a=>a.sha256===e.sha256))fail('Need agreed scope and a new actual file before delivery.');if(e.kind==='meeting-draft'&&c.skill!=='meeting')fail('Meeting draft outside meeting scope');c.artifacts.push(e);break;}
   case 'deliver':{const c=cs(e);if(!exact(e,['type','at','case','note','ref'])||!c.scope||!c.artifacts.length||c.delivery||!str(e.note))fail('Record an actual handoff after assembling the promised artifact(s).');uniqueRef(e.ref);c.delivery=e;break;}
   case 'feedback':{const c=cs(e);if(!exact(e,['type','at','case','result','note','nextNeed','ref','source'])||!c.delivery||c.feedback||!results.includes(e.result)||!str(e.note)||typeof e.nextNeed!=='string'||e.nextNeed.length>1000||e.source!==(s.mode==='practice'?'fixture':'recipient-reported'))fail('Recipient response must follow delivery, not your own artifact check.');uniqueRef(e.ref);c.feedback=e;break;}
   case 'method':{const c=cs(e);if(!exact(e,['type','at','case','wording'])||c.feedback?.result!=='helpful'||c.method||!str(e.wording,800))fail('A useful response and one generalized method required.');c.method=e.wording;break;}
   case 'payment':{const c=cs(e);if(!exact(e,['type','at','case','cents','ref'])||!c.delivery||c.scope.terms!=='paid'||c.payment||!Number.isSafeInteger(e.cents)||e.cents<=0||e.cents>100000000)fail('Only actual received payment for an agreed paid, delivered case.');uniqueRef(e.ref);c.payment=e;break;}
   default:fail('Unknown event');
  }
 }
 const list=[...cases.values()],positive=list.filter(c=>c.feedback?.result==='helpful'),people=new Set(positive.map(c=>c.recipient)),repeat=[...people].filter(p=>positive.filter(c=>c.recipient===p).length>=2&&positive.some(c=>c.recipient===p&&c.parent&&positive.some(a=>a.id===c.parent)));
 return {cases:list,counts:{opened:list.length,agreed:list.filter(c=>c.scope).length,prepared:list.filter(c=>c.artifacts.length).length,delivered:list.filter(c=>c.delivery).length,helpfulCases:positive.length,peopleHelped:people.size,repeatPeople:repeat.length,paidPeople:new Set(list.filter(c=>c.payment).map(c=>c.recipient)).size,receivedCents:list.reduce((a,c)=>a+(c.payment?.cents||0),0)},fieldVerified:false};
}
export async function bytesHash(b){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('')}
const encode=x=>new TextEncoder().encode(x);
export async function pack(s){const p=replay(s),body={schema:'static.first-fruit-save/v1',state:s,receipt:{counts:p.counts,fieldVerified:false,authority:'NONE'}};return {...body,sha256:await bytesHash(encode(JSON.stringify(body)))}}
export async function unpack(p){if(!p||p.schema!=='static.first-fruit-save/v1'||JSON.stringify(await pack(p.state))!==JSON.stringify(p))fail('Notebook or replay receipt changed.');return p.state}
export function packet(x){
 if(!exact(x,['title','publicFacts','publicNext','actions','opportunities'])||!str(x.title,160)||!str(x.publicFacts,2500)||!str(x.publicNext,1500)||!str(x.actions,2500)||typeof x.opportunities!=='string'||x.opportunities.length>1000)fail('Enter confirmed public facts, next action, and a separate private work list. Leave opportunity blank if none.');
 const update=x.title+'\n\nWhat happened\n'+x.publicFacts.trim()+'\n\nWhat happens next\n'+x.publicNext.trim()+'\n\nDRAFT — organizer review required.\n';
 const privateWork='PRIVATE — organizer review only\n'+x.title+'\n\nWork list (use "unassigned" or "date unknown" rather than guessing)\n'+x.actions.trim()+'\n\nPotential opportunities — review status before sharing\n'+(x.opportunities.trim()||'None entered.')+'\n';
 const a=inspectUsefulDelta({requestedOutcome:'Prepare a usable meeting update and work list for organizer review',claim:'local-work',delivered:[{kind:'draft',content:update},{kind:'draft',content:privateWork}]});
 if(a.decision!=='LOCAL_WORK_PREPARED')fail('JAR;VIS found no usable local artifact.');
 return {update,privateWork,localCheck:a.decision};
}
export function next(c){if(!c.scope)return 'Ask whether this would actually help and agree a small result.';if(!c.artifacts.length)return 'Make the agreed artifact with the existing Workshop tool.';if(!c.delivery)return 'Review the artifact with the recipient and hand it over only with permission.';if(!c.feedback)return 'Ask whether they could actually use it, and what remained difficult.';if(c.feedback.nextNeed)return 'A new need was reported. Start a child case, rather than silently extending this one.';if(c.feedback.result==='helpful')return 'Keep a generalized service method; ask whether they want another round.';return 'Preserve the finding and repair the friction before seeking more users.'}
export function serviceMethod(c,wording){if(c.feedback?.result!=='helpful'||!str(wording,800))fail('A positive recipient report and generalized wording are required.');const t=skill(c.skill);return {schema:'static.service-method/v1',title:t.title,input:t.input,output:t.output,check:t.check,method:wording,authority:'NONE',publication:'HOLD',notice:'Generalized method only; review for private details; not a client testimonial or execution authorization.'}}
