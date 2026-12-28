import {evaluatePlenty} from './plenty-native.mjs';
import {validate as validateResource,TYPES as RESOURCE_TYPES} from './resource-engine.mjs';
import {custom as planSeed} from './planz-engine.mjs';
const fail=x=>{throw Error(x)};
const exact=(x,ks)=>x&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).sort().join('|')===ks.split(' ').sort().join('|');
const id=x=>typeof x==='string'&&/^[a-z][a-z0-9-]{0,62}$/.test(x);
const text=(x,n=500)=>typeof x==='string'&&x.trim().length>0&&x.length<=n;
const amount=x=>Number.isSafeInteger(x)&&x>=1&&x<=10000;
const copy=x=>JSON.parse(JSON.stringify(x));
const now=()=>new Date().toISOString();
const uid=()=>crypto.randomUUID().replaceAll('-','').slice(0,22);
const type=(kind,label)=>[kind,label];
export const KINDS={...RESOURCE_TYPES,'card-template':'Digital card template','printer':'Usable printer / access','card-kit':'Four invitation cards (one kit)','invitation-box':'Jubilee invitation box','host':'Willing host / permission','need-note':'One returned need or offer note','offer-brief':'Bounded service brief','repeat-kit':'Repeatable invitation method','supply-tags':'Set of removable supply tags','return-tray':'Tool return tray','portable-pack':'Portable invitation packet','stock-map':'Checked supply location list','seed-kit':'Labeled seed exchange starter','seed-return':'Seed exchange learning note'};
const r=(id,title,consumes,uses,output,action,check,checkRole,why)=>({id,title,consumes,uses,output,action,check,checkRole,why});
export const RECIPES=[
 r('write-cards','Make one invitation card kit',{paper:4},{pen:1},'card-kit','Write one OFFER, NEED, BUILD and QUESTION card; leave room for a response.','All four cards are readable, distinct and ready to offer with no private information.','self','Makes a physical invitation set from ordinary paper.'),
 r('print-cards','Print one invitation card kit',{paper:1},{'card-template':1,printer:1},'card-kit','Print the supplied card sheet, choose one set of four and cut them apart if safe.','Four separate readable cards exist; the remaining paper was not counted again.','self','A digital pattern becomes a usable physical kit only after printing.'),
 r('make-box','Make the Jubilee invitation box',{holder:1,'card-kit':1},{},'invitation-box','Put the four cards in a clean, appropriate container. Offer the box only where a host permits it.','Container holds all four cards securely and remains accessible. No venue or host is assumed.','self','The cards and container become one reusable station.'),
 r('portable-pack','Make a portable invitation packet',{'card-kit':1},{},'portable-pack','Bundle the four cards for a willing person to review, using existing suitable packaging if needed.','All four cards stay together and can be used separately.','self','Alternative use of the same card kit; it cannot also be in the box.'),
 r('field-return','Receive one useful answer',{}, {'invitation-box':1,host:1},'need-note','With the willing host, offer the box and listen. A person can write a need, offer, or question, or decline. Preserve only a non-identifying, freely shared answer.','Record an actual voluntarily shared useful answer, acknowledged by the person or host. A decline can be recorded as a finding, but does not create a need-note.','recipient','A real response becomes new information to work with.'),
 r('portable-return','Receive one answer from a portable kit',{}, {'portable-pack':1,host:1},'need-note','Offer an existing portable kit only through a willing host and listen for a freely shared useful answer.','A person or host actually acknowledges the useful answer, with no identifying details required.','recipient','Another route to the same information; no duplicate claims.'),
 r('draft-brief','Make a one-page useful offer',{paper:1},{'need-note':1,pen:1},'offer-brief','Use the actual note to write one bounded, nonbinding offer or referral; name what it would take, an acceptance check and how a person can decline.','A willing steward or intended person says the brief reflects the need. This is not an agreement to perform work.','recipient','A need becomes a precise question or offer rather than a vague wish.'),
 r('return-method','Preserve the repeatable invitation method',{}, {'offer-brief':1,'need-note':1,'invitation-box':1},'repeat-kit','Write down the useful changes, the exact steps and one limitation. Preserve a blank template for the next willing host.','A separate walkthrough can reconstruct the blank method from the recorded steps; no personal details.','self','The outcome becomes a portable method, not extra inventory of physical boxes.'),
 r('copy-kit','Grow a second card kit from the returned method',{paper:4},{pen:1,'repeat-kit':1},'card-kit','Follow the checked method to make another set of four readable voluntary invitation cards.','A human checks that the four cards faithfully implement the returned method without inheriting private answers.','self','The method can reproduce a useful physical kit while consuming fresh material.'),
 r('make-tags','Make removable supply tags',{cord:1,paper:3},{pen:1},'supply-tags','Create three removable labels for approved clean nonhazardous supplies.','Tags are legible and removable; no assumed permission to label other people’s property.','self','Unclear supplies become easier to find.'),
 r('make-tray','Make a shared tool return tray',{holder:1,paper:1},{pen:1},'return-tray','Give a clean container a readable return label and review with its steward.','The tray has a readable label and is appropriate for its intended items.','self','A container becomes a durable return location.'),
 r('stock-map','Make a checked supply location list',{}, {'supply-tags':1,'return-tray':1,host:1},'stock-map','Ask the willing steward to walk the tagged items and return location. Record only non-sensitive locations and actual availability.','Steward confirms at least one checked, accurate location; unknown items remain unknown.','recipient','Two independent artifacts can combine into an information resource.'),
 r('make-seed-kit','Make a seed exchange starter',{holder:1,envelope:3,seed:3},{pen:1},'seed-kit','Place three properly labeled, locally appropriate dry seed packets in a clean container, after knowledgeable local review.','Seed source, species/date, suitability, condition and labeling are checked. No distribution implied.','self','A small locally appropriate seed resource.'),
 r('seed-return','Record a seed-exchange learning note',{}, {'seed-kit':1,host:1},'seed-return','At an authorized exchange, listen to a voluntary locally appropriate seed question and record a non-identifying answer.','A grower or willing host acknowledges the actual useful result or question.','recipient','The next garden can learn without presuming another seed packet exists.')
];
function validRecipe(v,kinds){
 if(!exact(v,'id title consumes uses output action check checkRole why')||!id(v.id)||!text(v.title,150)||!text(v.action)||!text(v.check)||!text(v.why,300)||!['self','recipient'].includes(v.checkRole)||!Object.hasOwn(kinds,v.output))fail('Invalid typed recipe.');
 for(const m of [v.consumes,v.uses]){if(!m||typeof m!=='object'||Array.isArray(m)||!Object.entries(m).every(([k,n])=>k!=='other'&&Object.hasOwn(kinds,k)&&amount(n)))fail('Invalid resource requirements.')}
 if(!Object.keys(v.consumes).length&&!Object.keys(v.uses).length)fail('No free output: name a source input.');
 if(Object.hasOwn(v.consumes,v.output)||Object.hasOwn(v.uses,v.output))fail('Recipe cannot manufacture its own input.');
 return v;
}
export function draft(mode='real',source='Manual inventory'){
 if(!['real','practice'].includes(mode))fail('Choose real or practice.');
 return {schema:'static.hot-streak/v1',mode,source,types:{},recipes:[],base:[],events:[],authority:'NONE'};
}
function asset(a,kinds){
 if(!exact(a,'id kind qty label origin')||!id(a.id)||!Object.hasOwn(kinds,a.kind)||a.kind==='other'||!amount(a.qty)||!text(a.label,160)||!text(a.origin,250))fail('Invalid asset.');return a;
}
export function kinds(s){return {...KINDS,...s.types}}
export function recipes(s){return [...RECIPES,...s.recipes]}
function validate(s){
 if(!exact(s,'schema mode source types recipes base events authority')||s.schema!=='static.hot-streak/v1'||!['real','practice'].includes(s.mode)||!text(s.source,250)||s.authority!=='NONE'||!s.types||Array.isArray(s.types)||typeof s.types!=='object'||Object.keys(s.types).length>30||!Array.isArray(s.recipes)||s.recipes.length>30||!Array.isArray(s.base)||s.base.length>60||!Array.isArray(s.events)||s.events.length>300)fail('Invalid hot-streak save.');
 for(const [k,v] of Object.entries(s.types))if(!id(k)||!k.startsWith('custom-')||Object.hasOwn(KINDS,k)||!text(v,120))fail('Invalid user-defined type.');
 const ks=kinds(s);let seen=new Set();for(const a of s.base){asset(a,ks);if(seen.has(a.id))fail('Duplicate starting asset');seen.add(a.id)}
 seen=new Set(RECIPES.map(x=>x.id));for(const r of s.recipes){validRecipe(r,ks);if(seen.has(r.id))fail('Duplicate recipe');seen.add(r.id)}
 return s
}
const allocations=(stock,requirements)=>{
 let want={...requirements},out=[];for(const a of stock){const n=Math.min(a.remaining,want[a.kind]||0);if(n){out.push({asset:a.id,qty:n});want[a.kind]-=n}}
 if(Object.values(want).some(n=>n>0))return null;return out;
}
function available(stock,r){
 const consumed=allocations(stock,r.consumes);if(!consumed)return null;
 const remainder=stock.map(a=>({...a,remaining:a.remaining-(consumed.find(x=>x.asset===a.id)?.qty||0)}));
 const used=allocations(remainder,r.uses);return used?{consumed,used}:null;
}
export function replay(s){
 validate(s);const stock=s.base.map(a=>({...a,remaining:a.qty,depth:0,parents:[]})),reports=new Map(),history=[],refs=new Set(),ids=new Set(stock.map(x=>x.id)),rs=new Map(recipes(s).map(x=>[x.id,x]));
 for(const e of s.events){
 if(!id(e?.id)||ids.has(e.id)||!text(e.note,1000)||Number.isNaN(Date.parse(e.at)))fail('Invalid or duplicate event.');
 ids.add(e.id);
 if(e.kind==='stock'){
 if(!exact(e,'kind id at note asset'))fail('Bad stock event');asset(e.asset,kinds(s));if(ids.has(e.asset.id))fail('Duplicate stock ID.');ids.add(e.asset.id);stock.push({...e.asset,remaining:e.asset.qty,depth:0,parents:[]});
 }else if(e.kind==='report'){
 if(!exact(e,'kind id at note recipe consumed used')||!rs.has(e.recipe))fail('Bad build report.');
 const r=rs.get(e.recipe),a=available(stock,r);if(!a||JSON.stringify(a.consumed)!==JSON.stringify(e.consumed)||JSON.stringify(a.used)!==JSON.stringify(e.used))fail('Inputs unavailable or receipt changed.');
 const parents=[...new Set([...a.consumed,...a.used].map(x=>x.asset))];
 const depth=1+Math.max(0,...parents.map(id=>stock.find(a=>a.id===id).depth));
 for(const c of a.consumed)stock.find(x=>x.id===c.asset).remaining-=c.qty;
 reports.set(e.id,{id:e.id,recipe:r.id,title:r.title,output:r.output,state:'awaiting check',depth,parents,note:e.note});
 }else if(e.kind==='check'){
 if(!exact(e,'kind id at note report result role lesson ref')||!['met','not-met','hold'].includes(e.result)||!['self-check','recipient-reported','practice-fixture'].includes(e.role)||typeof e.lesson!=='string'||e.lesson.length>500||!text(e.ref,160))fail('Bad check.');
 const b=reports.get(e.report);if(!b||!['awaiting check','held'].includes(b.state))fail('No unchecked build report.');
 if(s.mode==='practice'&&e.role!=='practice-fixture'||s.mode==='real'&&e.role==='practice-fixture')fail('Practice and real checks must stay separate.');
 const r=rs.get(b.recipe);
 if(e.result==='met'&&r.checkRole==='recipient'&&e.role==='self-check')fail('Recipient/host response required for this output.');
 b.state=e.result==='hold'?'held':e.result==='met'?'check reported met':'check reported failed';b.check=e.id;b.checkNote=e.note;b.checkRole=e.role;b.lesson=e.lesson;b.checkRef=e.ref;
 if(e.result==='met'){
 const ref=e.ref.trim().toLowerCase();if(refs.has(ref))fail('That check reference has already yielded an output.');refs.add(ref);
 const a={id:'made-'+e.id,kind:r.output,qty:1,remaining:1,label:kinds(s)[r.output],origin:'reported check:'+e.id,depth:b.depth,parents:b.parents,report:b.id};
 if(ids.has(a.id))fail('Duplicate output identity.');ids.add(a.id);stock.push(a);
 }
 }else if(e.kind==='retire'){
 if(!exact(e,'kind id at note asset qty')||!amount(e.qty))fail('Invalid retirement.');const a=stock.find(x=>x.id===e.asset);if(!a||a.remaining<e.qty)fail('Cannot remove nonexistent capacity.');a.remaining-=e.qty;
 }else fail('Unknown event kind.');
 history.push({id:e.id,kind:e.kind,stock:stock.map(x=>[x.id,x.remaining]),reports:[...reports.values()].map(x=>[x.id,x.state])});
 }
 return {stock,reports:[...reports.values()],history};
}
function rowAmounts(stock,r){
 const req={...r.consumes};for(const [k,n] of Object.entries(r.uses))req[k]=(req[k]||0)+n;
 return Object.entries(req).map(([kind,needed])=>({kind,needed,available:stock.filter(a=>a.kind===kind).reduce((n,a)=>n+a.remaining,0),sources:stock.filter(a=>a.kind===kind&&a.remaining>0).map(a=>a.id)}));
}
export function frontier(s){
 const p=replay(s);return recipes(s).map(r=>{
 const rows=rowAmounts(p.stock,r),claims=rows.map(x=>({capabilityRef:'cap:'+x.kind,particularRef:'part:'+x.kind,capability:'material:'+x.kind,evidenceClass:'declared',provenanceKind:'self-report',currentness:x.available>=x.needed?'current':'unknown',availability:x.available>=x.needed?'available':'unknown',access:x.available>=x.needed?'accessible':'unknown',authority:x.available>=x.needed?'authorized':'unknown',dependencyRefs:x.sources.length?x.sources.map(id=>'asset:'+id):['missing:'+x.kind],requiresCapabilityRefs:[],sourceRefs:['hotstreak:'+s.mode+':'+x.kind]}));
 claims.push({capabilityRef:'cap:proposal',particularRef:'part:proposal',capability:'prototype',evidenceClass:'declared',provenanceKind:'self-report',currentness:'current',availability:'available',access:'accessible',authority:'authorized',dependencyRefs:[],requiresCapabilityRefs:claims.map(x=>x.capabilityRef),sourceRefs:['recipe:'+r.id]});
 const receipt=evaluatePlenty({need:{needRef:'need:prototype',capabilityRequirement:'prototype'},particulars:claims.map(c=>({particularRef:c.particularRef,kind:'local stock or proposal',sourceRefs:c.sourceRefs})),capabilities:claims,candidatePaths:[{pathRef:'recipe:'+r.id,needRef:'need:prototype',capabilityRefs:claims.map(c=>c.capabilityRef),dependencyRefs:[],satisfiesCapabilityRequirement:true,constraintResults:[]}]});
 const ready=available(p.stock,r)!==null;if(ready!==(receipt.viablePathCount===1))fail('Independent PLENTY and allocation checks disagree.');
 return {recipe:r,ready,requirements:rows,missing:rows.filter(x=>x.available<x.needed),receipt,authority:'NONE'};
 });
}
function append(s,e){let n=copy(s);n.events.push(e);replay(n);return n}
export function addStock(s,kind,qty,label,note,at=now()){
 return append(s,{kind:'stock',id:'ev-'+uid(),at,note,asset:{id:'stock-'+uid(),kind,qty,label,origin:'explicit '+s.mode+' report'}})
}
export function buildReport(s,rid,note,at=now()){
 const r=recipes(s).find(x=>x.id===rid);if(!r)fail('Unknown recipe.');const inputs=available(replay(s).stock,r);if(!inputs)fail('Insufficient usable inputs. No output added.');
 return append(s,{kind:'report',id:'build-'+uid(),at,note,recipe:r.id,...inputs})
}
export function check(s,report,result,role,note,lesson='',ref='',at=now()){if(s.mode==='practice'&&!ref)ref='fixture-check:'+report;return append(s,{kind:'check',id:'check-'+uid(),at,note,report,result,role,lesson,ref})}
export function retire(s,aid,qty,note,at=now()){return append(s,{kind:'retire',id:'retire-'+uid(),at,note,asset:aid,qty})}
export function delta(before,after){
 const a=frontier(before),b=frontier(after),prior=new Set(a.filter(x=>x.ready).map(x=>x.recipe.id)),next=new Set(b.filter(x=>x.ready).map(x=>x.recipe.id));
 const old=replay(before).stock,stock=replay(after).stock,added=stock.filter(x=>!old.some(y=>y.id===x.id)),newOutputs=added.filter(x=>x.report);
 return {newlyReady:b.filter(x=>x.ready&&!prior.has(x.recipe.id)).map(x=>x.recipe.id),noLongerReady:a.filter(x=>x.ready&&!next.has(x.recipe.id)).map(x=>x.recipe.id),newOutputs,related:b.filter(x=>newOutputs.some(a=>Object.hasOwn(x.recipe.consumes,a.kind)||Object.hasOwn(x.recipe.uses,a.kind))).map(x=>({id:x.recipe.id,ready:x.ready,missing:x.missing})),authority:'NONE',fieldVerified:false}
}
export function addRecipe(s,values){
 const n=copy(s),k='custom-'+uid();n.types[k]=values.outputLabel;
 const r={id:'custom-'+uid(),title:values.title,consumes:values.consumes,uses:values.uses,output:k,action:values.action,check:values.check,checkRole:values.checkRole,why:values.why};
 n.recipes.push(r);validate(n);return n
}
export function fromResource(s){
 validateResource(s);const n=draft('real','Resource photo inventory: '+s.photo.sha256);
 for(const x of s.rows)if(x.status==='available'&&x.type!=='other')n.base.push({id:'source-'+x.id.slice(0,48),kind:x.type,qty:x.qty,label:x.label,origin:'Resource Alchemy self-report '+s.photo.sha256});
 return validate(n)
}
export function practice(){
 const s=draft('practice','Synthetic Jubilee seed table');s.base=[['paper',9,'Scrap paper'],['pen',1,'Pencil'],['holder',1,'Little wooden box'],['cord',1,'Twine'],['host',1,'Fictional consenting host']].map(([kind,qty,label],i)=>({id:'fixture-'+(i+1),kind,qty,label,origin:'practice fixture only'}));return s
}
export function preparePlan(s,rid){const x=frontier(s).find(r=>r.recipe.id===rid);if(!x)fail('Unknown recipe');const r=x.recipe;return planSeed(r.title,r.why,[{title:'Check inputs and permission',done:x.requirements.map(m=>kinds(s)[m.kind]+': '+m.available+' of '+m.needed+' available.').join(' ').slice(0,475),route:'ground'},{title:'Make one candidate',done:r.action,route:'habit'},{title:'Return the check',done:r.check,route:'desk'}])}
