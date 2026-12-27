import R from './settlement-reclamation.mjs';
import {evaluatePlenty} from './plenty-native.mjs';
import {projectClockworkMap} from './clockwork-native.mjs';
export const DAYS=6,STAGES=R.stages;
export const ASSETS={
 pantry:{title:'Provision station',field:'Provision',effect:'Operational: storage increases from 6 to 10 supply units.'},
 shelter:{title:'Common shelter',field:'Habitation',effect:'Operational: next day begins with one additional time unit.'},
 commons:{title:'Local exchange',field:'Institutions',effect:'Operational: a new independent, consented fictional supply route.'},
 workshop:{title:'Repair workshop',field:'Engineering',effect:'Operational: recover two material units per day.'}
};
export const ROUTES={market:{title:'Market',amount:3,deps:['road','market-stock']},depot:{title:'Shared depot',amount:2,deps:['road','depot-stock']},exchange:{title:'Local exchange',amount:2,deps:['walkable-exchange','local-stock']}};
const exact=(x,keys)=>x&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).sort().join()===[...keys].sort().join();
export const roadOpen=d=>d!==3&&d!==4;
const utc=(day,i)=>'2026-01-'+String(day).padStart(2,'0')+'T00:'+String(Math.floor(i/60)%60).padStart(2,'0')+':'+String(i%60).padStart(2,'0')+'Z';
export function initial(){return {day:1,time:4,energy:4,supply:3,materials:8,used:[],operated:[],unmet:0,closed:false,ledger:R.newState(),events:[]}}
export function stages(s){return Object.fromEntries(Object.entries(R.project(s.ledger,'2026-01-'+String(s.day).padStart(2,'0')).tech).map(([k,v])=>[k,v.stage]))}
export const cap=s=>stages(s).pantry>=4?10:6;
function claim(id,capability,{available=true,deps=[],requires=[],current='current',access='accessible',authority='authorized',prov='system-observation',evidence='observed'}={}){
 return {capabilityRef:'cap:'+id,particularRef:'part:'+id,capability,evidenceClass:evidence,provenanceKind:prov,currentness:current,availability:available===null?'unknown':available?'available':'unavailable',access,authority,dependencyRefs:deps,requiresCapabilityRefs:requires,sourceRefs:['simulation:'+id]};
}
function evaluate(claims,paths,need='provision'){
 return evaluatePlenty({need:{needRef:'need:'+need,capabilityRequirement:need},particulars:claims.map(c=>({particularRef:c.particularRef,kind:'route or dependency',sourceRefs:c.sourceRefs})),capabilities:claims,candidatePaths:paths.map(p=>({pathRef:p.id,needRef:'need:'+need,capabilityRefs:p.refs,dependencyRefs:p.deps||[],satisfiesCapabilityRequirement:true,constraintResults:[]}))})
}
export function supplyRoutes(s){
 const st=stages(s),claims=[claim('road','transport',{available:roadOpen(s.day),deps:['road']})];
 const paths=[];
 for(const [id,r] of Object.entries(ROUTES)){
  const local=id==='exchange',exists=!local||st.commons>=4,provided=exists&&!s.used.includes(id);
  claims.push(claim(id,'provision',{available:provided,deps:r.deps,requires:local?[]:['cap:road'],authority:exists?'authorized':'unknown'}));
  paths.push({id,refs:local?['cap:'+id]:['cap:'+id,'cap:road']})
 }
 return evaluate(claims,paths)
}
function pushUnique(a,x){if(!a.includes(x))a.push(x)}
export function available(s){
 if(s.closed)return [];
 const st=stages(s),a=['end-day'];if(s.time<1)return a;
 if(s.energy<4)a.push('rest');
 if(s.energy<1)return a;
 const evals=supplyRoutes(s);for(const x of evals.pathReceipts)if(x.viabilityState==='viable'&&s.supply<cap(s))a.push('supply:'+x.pathRef);
 for(const [k,v] of Object.entries(st)){
  if(v>=6)continue;const next=v+1;
  if(next===5&&!s.operated.includes(k))continue;
  if(next===6&&(s.supply<4||s.materials<1||s.time<1))continue;
  if((next===3||next===4)&&s.materials<1)continue;
  if(k==='commons'&&next>=3&&st.pantry<2)continue;
  a.push('advance:'+k)
 }
 if(st.workshop>=4&&!s.used.includes('workshop'))a.push('recover:workshop');
 return a
}
export function actionLabel(s,a){
 if(a==='end-day')return 'Finish day · settle daily needs';
 if(a==='rest')return 'Rest · recover energy';
 if(a.startsWith('supply:'))return 'Supply · '+ROUTES[a.split(':')[1]].title;
 if(a==='recover:workshop')return 'Recover materials · repair workshop';
 const k=a.split(':')[1];return 'Grow '+ASSETS[k].title+' → '+STAGES[stages(s)[k]+1];
}
function copy(o){return JSON.parse(JSON.stringify(o))}
export function step(old,a){
 if(!available(old).includes(a))throw Error('That action is blocked by time, energy, readiness or a supply dependency.');
 const s=copy(old),before={day:s.day,time:s.time,energy:s.energy,supply:s.supply,materials:s.materials,stage:stages(s)},message=[],st=before.stage;const index=s.events.length+1;
 if(a==='end-day'){
  const shortage=Math.max(0,2-s.supply);s.unmet+=shortage;s.supply=Math.max(0,s.supply-2);
  if(st.shelter>=4)pushUnique(s.operated,'shelter');
  message.push(shortage?'Unmet fictional need: '+shortage:'Daily provision covered.');
  if(s.day===DAYS)s.closed=true;else{s.day++;s.time=4+(st.shelter>=4?1:0);s.energy=4;s.used=[];if(!roadOpen(s.day))message.push('Road closed in this scenario.')}
 }else if(a==='rest'){s.time--;s.energy=Math.min(4,s.energy+2);message.push('Energy restored; time passed.')}
 else{
  s.time--;s.energy--;
  const [verb,k]=a.split(':');
  if(verb==='supply'){let gain=Math.min(cap(s)-s.supply,ROUTES[k].amount);s.supply+=gain;pushUnique(s.used,k);if(k==='exchange')pushUnique(s.operated,'commons');if(st.pantry>=4)pushUnique(s.operated,'pantry');message.push('Received '+gain+' fictional supply units via '+ROUTES[k].title+'.')}
  else if(verb==='recover'){s.materials+=2;pushUnique(s.used,k);pushUnique(s.operated,k);message.push('Recovered 2 fictional material units.')}
  else if(verb==='advance'){const next=st[k]+1;if(next===3||next===4||next===6)s.materials--;if(next===6)s.supply--;s.ledger=R.append(s.ledger,'advance',{id:k,stage:next,note:'Simulation action '+index+' met stage gate'},'2026-01-'+String(s.day).padStart(2,'0'),utc(s.day,index));message.push(ASSETS[k].title+' is '+STAGES[next]+'.');if(next===6)message.push('One fictional contribution returned to the commons.')}
 }
 const id='settlement:event:'+index;const ref='simulation:action:'+index;
 const event={seq:index,action:a,before,after:{day:s.day,time:s.time,energy:s.energy,supply:s.supply,materials:s.materials,stage:stages(s)},message:message.join(' ')};
 const axis=(axis,label)=>({projectionId:id+':'+axis,occurrenceId:id,axis,methodRef:'settlement:'+axis+':v1',sourceRef:ref,displayLabel:label});
 event.map=projectClockworkMap({occurrenceId:id,sourceRef:ref,occurredUtc:utc(before.day,index)},[axis('time','Day '+before.day+', '+before.time+' time units left'),axis('place',a.startsWith('advance:')?ASSETS[a.split(':')[1]].title:'Settlement'),axis('relation',a),axis('narrative',event.message)]);
 s.events.push(event);return s;
}
export function suggest(s){
 const a=available(s);if(!a.length)return {action:null,why:'The practice season is complete.'};
 const st=stages(s),r=supplyRoutes(s);
 const supply=a.filter(x=>x.startsWith('supply:')).sort((x,y)=>ROUTES[y.split(':')[1]].amount-ROUTES[x.split(':')[1]].amount);
 if(s.supply<2&&supply.length)return {action:supply[0],why:'Cover today’s fictional provision before expanding.'};
 if(s.energy===0&&a.includes('rest'))return {action:'rest',why:'Recover before choosing another action.'};
 if(s.day<=2&&s.supply<4&&supply.length)return {action:supply[0],why:'Build a buffer before the forecast road closure.'};
 if(st.commons<4&&a.includes('advance:commons'))return {action:'advance:commons',why:'The two road routes share a dependency. Grow an independent exchange while time remains.'};
 if(s.supply<4&&supply.length)return {action:supply[0],why:'Keep a buffer; a new capacity is not the same as today’s supplies.'};
 for(const k of ['shelter','pantry','workshop','commons'])if(st[k]<4&&a.includes('advance:'+k))return {action:'advance:'+k,why:'Build durable capacity that can reduce future friction.'};
 if(a.includes('recover:workshop')&&s.materials<4)return {action:'recover:workshop',why:'Recover materials instead of spending the last reserve.'};
 if(s.supply<cap(s)&&supply.length)return {action:supply[0],why:'Build a bounded reserve while a route is open.'};
 for(const k of ['commons','pantry','shelter','workshop'])if(a.includes('advance:'+k)&&s.supply>=4)return {action:'advance:'+k,why:'Return a contribution only after the simulated buffer is covered.'};
 return {action:'end-day',why:'No useful expansion is available within the remaining limits. Close the day.'}
}
export function packet(s){return {schema:'static.settlement-practice/v1',actions:s.events.map(e=>e.action),receipt:{day:s.day,time:s.time,energy:s.energy,supply:s.supply,materials:s.materials,unmet:s.unmet,closed:s.closed,stages:stages(s)}}}
export function replay(p){
 if(!exact(p,['schema','actions','receipt'])||p.schema!=='static.settlement-practice/v1'||!Array.isArray(p.actions)||p.actions.length>100||p.actions.some(x=>typeof x!=='string'||x.length>50))throw Error('Practice save not recognized.');
 let s=initial();for(const a of p.actions)s=step(s,a);
 if(JSON.stringify(packet(s).receipt)!==JSON.stringify(p.receipt))throw Error('Saved outcome and replay disagree.');
 return s
}
// Human-entered paths: no conversion to witnessed evidence or executable authority.
export function realityPaths(need,rows){
 if(typeof need!=='string'||!need.trim()||need.length>100||!Array.isArray(rows)||rows.length>5)throw Error('Use a short need and at most five possible paths.');
 const claims=[],paths=[];for(const [i,r] of rows.entries()){
  if(!exact(r,['name','dependency','availability','access','permission','currentness'])||typeof r.name!=='string'||!r.name.trim()||r.name.length>100||typeof r.dependency!=='string'||r.dependency.length>100)throw Error('Enter a name and optional shared dependency.');
  for(const [key,vals] of Object.entries({availability:['available','unavailable','unknown'],access:['accessible','inaccessible','unknown'],permission:['authorized','unauthorized','unknown'],currentness:['current','stale','unknown']}))if(!vals.includes(r[key]))throw Error('Unknown reality-board status.');
  const id='route-'+i;
  // Unknown dependency is shared conservative uncertainty, not fake independence.
  const deps=[...new Set(r.dependency.toLowerCase().split(',').map(d=>d.trim()).filter(Boolean))];
  const c=claim(id,'requested-need',{available:r.availability==='unknown'?null:r.availability==='available',deps:deps.length?deps:['unmapped-dependency'],requires:[],current:deps.length?r.currentness:'unknown',access:r.access,authority:r.permission,prov:'self-report',evidence:'declared'});
  claims.push(c);paths.push({id,refs:[c.capabilityRef]})
 }
 return {need,inputs:rows,receipt:evaluate(claims,paths,'requested-need'),boundary:'Self-reported planning only. Not proof that supplies, safe shelter or permissions actually exist.'}
}
