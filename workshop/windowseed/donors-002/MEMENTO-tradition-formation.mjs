import { createHash } from 'node:crypto';
import { inspectRoleCandidate, proposeRoleCandidate } from './role-nursery.mjs';
import { exportRoleSeed, receiveRoleSeed, verifyRoleSeed } from './role-transport.mjs';

export const TRADITION_SCHEMA = 'memento.tradition-formation/v0';
const cp = x => JSON.parse(JSON.stringify(x));
const ok = (p,m) => { if (!p) throw Error(m); };
const pad = n => String(n).padStart(4,'0');
const canon = x => Array.isArray(x) ? x.map(canon) : x && typeof x === 'object'
  ? Object.fromEntries(Object.keys(x).sort().map(k=>[k,canon(x[k])])) : x;
const hash = x => 'sha256:' + createHash('sha256').update(JSON.stringify(canon(x))).digest('hex');
const equal = (a,b) => JSON.stringify(canon(a)) === JSON.stringify(canon(b));
function time(x){ const v = typeof x === 'string' ? Date.parse(x) : NaN;
  ok(Number.isFinite(v),'Valid occurrence time required'); return v; }
function event(s,kind,data){const e={id:'tradition:event-'+pad(s.events.length+1),
  kind,authority:'none',...data};s.events.push(e);return e;}
function one(xs,id,name){const x=xs.find(x=>x.id===id);ok(x,'Unknown '+name);return x;}
function localRole(runtime,candidateId,worldId){
  ok(runtime?.schema==='memento.distinction-runtime/v0' && runtime.worldId===worldId,
    'Expected local Distinction Runtime');
  const d=runtime.distinctions.find(x=>x.kind==='role'&&x.status==='admitted'&&
    x.contextRef===worldId&&x.sourceRef==='role-candidate:'+candidateId);
  ok(d,'Fresh local admitted role required');return d;
}
export function createTraditionLedger({worldId='understory'}={}){
  return {schema:TRADITION_SCHEMA,worldId,authority:'none',uptakes:[],reproductions:[],
    variations:[],exports:[],events:[],laws:[
      'RECEPTION != UPTAKE','UPTAKE != REPRODUCTION',
      'REPRODUCTION != UNIVERSAL SUCCESS','VARIATION != DESCENDANT ADMISSION',
      'LINEAGE != INHERITED AUTHORITY','HASH INTEGRITY != SOURCE AUTHENTICITY'],
    nonclaims:['not MEMENTO canon','external witness references not independently verified']};
}
export function recordLocalUptake(s,transport,nursery,runtime,seed,
  {candidateId,occurrenceRef,at}={}){
  ok(s?.schema===TRADITION_SCHEMA,'Invalid tradition ledger');
  ok(nursery?.schema==='memento.role-nursery/v0'&&nursery.worldId===s.worldId,
    'Expected local nursery');
  ok(transport?.schema==='memento.role-transport/v0'&&transport.worldId===s.worldId,
    'Expected local reception ledger');
  verifyRoleSeed(seed);
  const reception=transport.receptions.find(x=>x.seedId===seed.seedId&&
    x.candidateId===candidateId&&x.targetWorldRef===s.worldId);
  ok(reception,'Matching local reception required');
  const c=inspectRoleCandidate(nursery,candidateId);
  const d=localRole(runtime,candidateId,s.worldId);
  ok(c.status==='accepted'&&c.proposal.sourceRefs.includes('role-seed:'+seed.seedId),
    'Received candidate must be locally accepted');
  ok(c.supportReceipts.length>0&&c.pressureReceipts.some(x=>
    x.interpretation==='independently_supported'),'Fresh local support and pressure required');
  ok(typeof occurrenceRef==='string'&&occurrenceRef.trim(),'Occurrence reference required');
  ok(time(at)>=time(c.proposal.availableFrom),'Uptake predates local formation');
  ok(!s.uptakes.some(x=>x.seedId===seed.seedId&&x.candidateId===candidateId),
    'Duplicate local uptake');
  const signature=seed.roleInformation.functionalSignature;
  const sourceVerbs=Array.isArray(signature.verbs) ? signature.verbs :
    typeof signature.verb==='string' ? [signature.verb] : [];
  ok(sourceVerbs.length>0,'Seed needs declared functional verbs for this reproduction slice');
  const n=cp(s),id='uptake-'+pad(n.uptakes.length+1);
  const e=event(n,'local-uptake',{uptakeId:id,seedId:seed.seedId,
    candidateId,distinctionId:d.id,receptionEventId:reception.eventId,
    occurrenceRef,nonclaim:'Local uptake is not reproduction'});
  n.uptakes.push({id,seedId:seed.seedId,candidateId,distinctionId:d.id,
    receptionEventId:reception.eventId,occurrenceRef,at,eventId:e.id,
    sourceVerbs:cp(sourceVerbs),authority:'none'});
  return n;
}
export function recordLocalReproduction(s,rfa,uptakeId,{actId,occurrenceRef,at}={}){
  ok(s?.schema===TRADITION_SCHEMA,'Invalid tradition ledger');
  ok(rfa?.schema==='memento.indwelling-relational-fractal-affordance/v0'&&
    rfa.worldId===s.worldId,'Expected local RFA witness');
  const u=one(s.uptakes,uptakeId,'uptake');
  ok(time(at)>=time(u.at),'Reproduction predates uptake');
  ok(typeof occurrenceRef==='string'&&occurrenceRef.trim(),'Occurrence reference required');
  const a=rfa.acts.find(x=>x.id===actId);
  ok(a,'Locally witnessed act required');
  ok(u.sourceVerbs.includes(a.verb),'Witnessed verb does not match the declared source practice');
  const w=rfa.events.find(x=>x.id===a.eventId&&x.kind==='witnessed-act'&&x.actId===actId);
  ok(w&&Array.isArray(w.basisEventIds)&&w.basisEventIds.length,
    'Act missing witnessed-effect receipt');
  ok(!s.reproductions.some(x=>x.uptakeId===uptakeId&&x.actId===actId),
    'Duplicate witnessed reproduction');
  const n=cp(s),id='reproduction-'+pad(n.reproductions.length+1);
  const e=event(n,'local-reproduction',{reproductionId:id,uptakeId,actId,
    witnessEventId:a.eventId,witnessBasisRefs:cp(w.basisEventIds),
    nonclaim:'Declared-verb match and witnessed effect do not prove full practice reproduction or transmission'});
  n.reproductions.push({id,uptakeId,seedId:u.seedId,actId,actEventId:a.eventId,
    verb:a.verb,deltaShape:cp(a.deltaShape),participantKinds:cp(a.participantKinds),
    occurrenceRef,at,eventId:e.id,authority:'none'});
  return n;
}
export function proposeDescendantVariation(s,nursery,changes,
  {uptakeId,reproductionId,formedAt,availableFrom,proposerRef='local-participant'}={}){
  ok(s?.schema===TRADITION_SCHEMA,'Invalid tradition ledger');
  ok(nursery?.schema==='memento.role-nursery/v0'&&nursery.worldId===s.worldId,
    'Expected local nursery');
  const u=one(s.uptakes,uptakeId,'uptake'),r=one(s.reproductions,reproductionId,'reproduction');
  ok(r.uptakeId===u.id,'Reproduction belongs to another uptake');
  ok(time(formedAt)>=time(r.at)&&time(availableFrom)>=time(formedAt),
    'Descendant formation chronology invalid');
  const ancestor=inspectRoleCandidate(nursery,u.candidateId).proposal;
  const fields=['functionalAddress','functionalSignature','probeProfile',
    'successorDeltaShape','successorActions'];
  const body=Object.fromEntries(fields.map(f=>[f,
    Object.hasOwn(changes||{},f)?cp(changes[f]):cp(ancestor[f])]));
  const delta=fields.filter(f=>!equal(ancestor[f],body[f]));
  ok(delta.length>0,'Unchanged reproduction is not a variation');
  const refs=['role-seed:'+u.seedId,'tradition-uptake:'+u.id,
    'tradition-reproduction:'+r.id,'rfa:'+r.actEventId];
  const nextNursery=proposeRoleCandidate(nursery,{...body,sourceRefs:refs,
    formedAt,availableFrom,authorRef:proposerRef,
    methodRef:'tradition-descendant:'+u.seedId});
  const candidate=nextNursery.candidates.at(-1),n=cp(s);
  const id='variation-'+pad(n.variations.length+1);
  const e=event(n,'variation-proposed',{variationId:id,candidateId:candidate.id,
    parentSeedId:u.seedId,changedFields:cp(delta),
    nonclaim:'Variation is candidate only; not a tradition or power'});
  n.variations.push({id,uptakeId,reproductionId,parentSeedId:u.seedId,
    candidateId:candidate.id,proposalDigest:candidate.proposalDigest,
    changedFields:cp(delta),eventId:e.id,authority:'none'});
  return {ledger:n,nursery:nextNursery,variationId:id,candidateId:candidate.id};
}
export function exportDescendantSeed(s,nursery,runtime,roleReachability,transport,
  variationId,{distinctionId,targetHint=null}={}){
  ok(s?.schema===TRADITION_SCHEMA,'Invalid tradition ledger');
  ok(nursery?.worldId===s.worldId&&runtime?.worldId===s.worldId&&
    roleReachability?.worldId===s.worldId&&transport?.worldId===s.worldId,
    'Export components must share local world');
  const v=one(s.variations,variationId,'variation');
  const c=inspectRoleCandidate(nursery,v.candidateId);
  ok(c.proposalDigest===v.proposalDigest,'Descendant proposal ancestry changed');
  ok(c.status==='accepted'&&c.pressureReceipts.some(x=>
    x.interpretation==='independently_supported'),
    'Fresh descendant pressure and acceptance required');
  ok(localRole(runtime,v.candidateId,s.worldId).id===distinctionId,
    'Descendant local admission mismatch');
  const sent=exportRoleSeed(transport,nursery,runtime,roleReachability,
    v.candidateId,{distinctionId,sourceWorldRef:s.worldId,targetHint});
  ok(sent.seed.roleInformation.sourceRefs.includes('role-seed:'+v.parentSeedId),
    'Parent seed ancestry missing');
  const body={schema:'memento.tradition-descendant/v0',
    parentSeedId:v.parentSeedId,descendantSeed:sent.seed,
    sourceWorldRef:s.worldId,variationId:v.id,reproductionId:v.reproductionId,
    changedFields:cp(v.changedFields),doesNotClaim:[
      'lineage != inherited authority','hash != external witness authentication',
      'descendant seed != destination permission']};
  const envelope={...body,lineageId:hash(body)},n=cp(s);
  const e=event(n,'descendant-exported',{lineageId:envelope.lineageId,
    parentSeedId:v.parentSeedId,descendantSeedId:sent.seed.seedId,
    nonclaim:'Destination must form a fresh local candidate'});
  n.exports.push({lineageId:envelope.lineageId,eventId:e.id,
    parentSeedId:v.parentSeedId,descendantSeedId:sent.seed.seedId,authority:'none'});
  return {ledger:n,transport:sent.ledger,envelope:cp(envelope)};
}
export function verifyDescendantEnvelope(envelope){
  ok(envelope?.schema==='memento.tradition-descendant/v0',
    'Versioned descendant envelope required');
  const {lineageId,...body}=envelope;
  ok(lineageId===hash(body),'DESCENDANT_LINEAGE_MISMATCH');
  verifyRoleSeed(envelope.descendantSeed);
  ok(envelope.descendantSeed.roleInformation.sourceRefs.includes(
    'role-seed:'+envelope.parentSeedId),'Parent seed ancestry missing');
  return true;
}
export function receiveDescendantSeed(transport,nursery,envelope,options){
  verifyDescendantEnvelope(envelope);
  return receiveRoleSeed(transport,nursery,envelope.descendantSeed,options);
}
