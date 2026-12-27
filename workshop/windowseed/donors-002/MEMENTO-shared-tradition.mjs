import {
  proposeDistinction, supportDistinction, recordGate, admitDistinction,
} from './distinction-runtime.mjs';

export const SHARED_TRADITION_SCHEMA = 'memento.shared-tradition/v0';
const cp = x => JSON.parse(JSON.stringify(x));
const ok = (v, message) => { if (!v) throw Error(message); };
const nonblank = s => typeof s === 'string' && s.trim().length > 0 && s.length <= 240;
const pad = n => String(n).padStart(4, '0');
const moment = s => { const t = typeof s === 'string' ? Date.parse(s) : NaN;
  ok(Number.isFinite(t), 'Valid time required'); return t; };
function one(records,id,what){const v=records.find(x=>x.id===id);
  ok(v,'Unknown '+what);return v;}
function emit(s,kind,detail){const e={id:'shared:event-'+pad(s.events.length+1),
  kind,authority:'none',...detail};s.events.push(e);return e;}
function checkWorld(s,tradition){
  ok(s?.schema===SHARED_TRADITION_SCHEMA,'Invalid shared-tradition ledger');
  ok(tradition?.schema==='memento.tradition-formation/v0' &&
    tradition.worldId===s.worldId,'Expected matching local Tradition Formation ledger');
}
function actor(s,ref){const p=s.participants.find(x=>x.actorRef===ref);
  ok(p,'Unknown participating inhabitant');return p;}
function acceptedFor(s,c){return c.dispositions.filter(x=>x.disposition==='accept')
  .map(x=>x.actorRef);}
function localRfa(rfa,worldId){
  ok(rfa?.schema==='memento.indwelling-relational-fractal-affordance/v0' &&
    rfa.worldId===worldId,'Expected local RFA witness field');
}

export function createSharedTraditionLedger({worldId='understory'}={}){
  return {schema:SHARED_TRADITION_SCHEMA,worldId,authority:'none',
    participants:[],exposures:[],reproductions:[],candidates:[],events:[],
    laws:[
      'REPEATED ACTION != WITNESSED TRANSMISSION',
      'DISTINCT ACTORS != INDEPENDENT EVIDENCE',
      'EXPOSURE != LEARNING',
      'CANDIDATE != SHARED TRADITION',
      'SHARED TRADITION != AUTOMATIC POWER',
      'CULTURAL LINEAGE != ORIGIN AUTHORITY',
    ],
    nonclaims:['not MEMENTO canon','witness identifiers are not authenticated people',
      'two-inhabitant specimen is not a population-wide tradition']};
}

export function registerParticipantUptake(state,tradition,{
  actorRef,uptakeId,basisRefs=[],at,
}={}){
  checkWorld(state,tradition);
  ok(nonblank(actorRef)&&nonblank(uptakeId) &&
    Array.isArray(basisRefs)&&basisRefs.length>0 &&
    basisRefs.every(nonblank),'Participant uptake needs actor and basis');
  const u=one(tradition.uptakes,uptakeId,'local uptake');
  ok(moment(at)>=moment(u.at),'Participant registration predates uptake');
  ok(!state.participants.some(x=>x.actorRef===actorRef),
    'Inhabitant already registered');
  ok(!state.participants.some(x=>x.uptakeId===uptakeId),
    'One uptake cannot impersonate two inhabitants');
  const s=cp(state),id='participant-'+pad(s.participants.length+1);
  const e=emit(s,'participant-uptake',{participantId:id,actorRef,uptakeId,
    seedId:u.seedId,basisRefs:cp(basisRefs),
    nonclaim:'Actor and witness refs are evidence claims, not authenticated identities'});
  s.participants.push({id,actorRef,uptakeId,seedId:u.seedId,
    at,uptakeAt:u.at,eventId:e.id,basisRefs:cp(basisRefs),authority:'none'});
  return s;
}

export function recordIndependentReproduction(state,tradition,rfa,{
  actorRef,reproductionId,
}={}){
  checkWorld(state,tradition);localRfa(rfa,state.worldId);
  const p=actor(state,actorRef),r=one(tradition.reproductions,
    reproductionId,'local reproduction');
  ok(r.uptakeId===p.uptakeId && r.seedId===p.seedId,
    'Reproduction is not attributable to actor uptake');
  const act=one(rfa.acts,r.actId,'RFA witnessed act');
  ok(act.eventId===r.actEventId,'RFA act ancestry mismatch');
  const witness=rfa.events.find(x=>x.id===r.actEventId&&
    x.kind==='witnessed-act'&&x.actId===act.id);
  ok(witness&&Array.isArray(witness.basisEventIds)&&witness.basisEventIds.length,
    'Missing witnessed-effect basis');
  ok(moment(r.at)>=moment(p.at),'Reproduction predates actor registration');
  ok(!state.reproductions.some(x=>x.reproductionId===reproductionId),
    'One reproduction cannot be counted twice');
  ok(!state.reproductions.some(x=>x.actEventId===r.actEventId),
    'One witnessed effect cannot count twice');
  const refs=[...new Set(witness.basisEventIds)];
  ok(refs.every(nonblank),'Malformed witness references');
  const s=cp(state),id='shared-reproduction-'+pad(s.reproductions.length+1);
  const e=emit(s,'inhabitant-reproduction',{recordId:id,actorRef,
    reproductionId,actEventId:r.actEventId,witnessBasisRefs:cp(refs),
    nonclaim:'Distinct basis identifiers do not authenticate observer independence'});
  s.reproductions.push({id,actorRef,uptakeId:p.uptakeId,seedId:p.seedId,
    reproductionId,actEventId:r.actEventId,at:r.at,witnessBasisRefs:cp(refs),
    eventId:e.id,authority:'none'});
  return s;
}

export function recordWitnessedTransmission(state,tradition,{
  seedId,teacherRef,learnerRef,teacherReproductionId,
  exposureRef,witnessBasisRefs=[],at,
}={}){
  checkWorld(state,tradition);
  ok(nonblank(seedId)&&nonblank(teacherRef)&&nonblank(learnerRef)&&
    teacherRef!==learnerRef,'Transmission needs distinct inhabitants');
  ok(nonblank(exposureRef)&&Array.isArray(witnessBasisRefs)&&
    witnessBasisRefs.length>0&&witnessBasisRefs.every(nonblank),
    'Witnessed exposure requires basis');
  const teacher=actor(state,teacherRef),learner=actor(state,learnerRef);
  ok(teacher.seedId===seedId&&learner.seedId===seedId,
    'Participants must share declared seed lineage');
  const r=one(state.reproductions,teacherReproductionId,'teacher reproduction');
  ok(r.actorRef===teacherRef&&r.seedId===seedId,
    'Teacher must have a recorded comparable act');
  ok(moment(r.at)<=moment(at)&&moment(at)<=moment(learner.uptakeAt),
    'Transmission must follow teacher act and precede learner uptake');
  ok(!state.exposures.some(x=>x.exposureRef===exposureRef),
    'Exposure cannot count twice');
  ok(!witnessBasisRefs.includes(r.actEventId) &&
     !witnessBasisRefs.some(ref=>r.witnessBasisRefs.includes(ref)),
     'Exposure and demonstration effect need distinct witness basis');
  const s=cp(state),id='exposure-'+pad(s.exposures.length+1);
  const e=emit(s,'practice-exposure',{exposureId:id,seedId,teacherRef,learnerRef,
    teacherReproductionId,exposureRef,basisRefs:cp(witnessBasisRefs),
    nonclaim:'Observed exposure does not prove understanding or reproduction'});
  s.exposures.push({id,seedId,teacherRef,learnerRef,
    teacherReproductionId,exposureRef,witnessBasisRefs:cp(witnessBasisRefs),
    at,eventId:e.id,authority:'none'});
  return s;
}

export function proposeSharedTradition(state,tradition,{
  seedId,teacherRef,learnerRef,label,contextRef=null,
}={}){
  checkWorld(state,tradition);
  ok(nonblank(seedId)&&nonblank(label),'Seed and local label required');
  const teacher=actor(state,teacherRef),learner=actor(state,learnerRef);
  ok(teacherRef!==learnerRef&&teacher.seedId===seedId&&learner.seedId===seedId,
    'Candidate needs two distinct inhabitants sharing one seed');
  const exposure=state.exposures.find(x=>x.seedId===seedId&&
    x.teacherRef===teacherRef&&x.learnerRef===learnerRef);
  ok(exposure,'No witnessed transmission for these inhabitants');
  const first=one(state.reproductions,exposure.teacherReproductionId,
    'teacher reproduction');
  const second=state.reproductions.find(x=>x.actorRef===learnerRef&&
    x.seedId===seedId&&moment(x.at)>=moment(exposure.at));
  ok(second,'Learner has no later locally witnessed comparable act');
  ok(first.actEventId!==second.actEventId &&
    !first.witnessBasisRefs.some(x=>second.witnessBasisRefs.includes(x)) &&
    !exposure.witnessBasisRefs.some(x=>second.witnessBasisRefs.includes(x)),
    'Distinct reproduction evidence required');
  ok(!state.candidates.some(x=>x.seedId===seedId&&x.teacherRef===teacherRef&&
    x.learnerRef===learnerRef),'Duplicate pair candidate');
  const s=cp(state),id='shared-candidate-'+pad(s.candidates.length+1);
  const evidenceRefs=[first.eventId,exposure.eventId,second.eventId,
    teacher.eventId,learner.eventId];
  const e=emit(s,'shared-tradition-proposed',{candidateId:id,seedId,
    evidenceRefs:cp(evidenceRefs),nonclaim:'Paired witness records are not cultural admission'});
  s.candidates.push({id,seedId,label,teacherRef,learnerRef,
    contextRef:contextRef||s.worldId,firstReproductionId:first.id,
    exposureId:exposure.id,secondReproductionId:second.id,
    evidenceRefs,pressure:[],dispositions:[],status:'proposed',
    admittedDistinctionId:null,proposedEventId:e.id,authority:'none'});
  return s;
}

export function attachSharedPressure(state,candidateId,{
  result,observationRef,basisRefs=[],
}={}){
  ok(state?.schema===SHARED_TRADITION_SCHEMA,'Invalid shared tradition ledger');
  ok(['pass','fail','inconclusive'].includes(result),'Invalid pressure result');
  ok(nonblank(observationRef)&&Array.isArray(basisRefs)&&basisRefs.length>0 &&
     basisRefs.every(nonblank),'Pressure needs attributable basis');
  const s=cp(state),c=one(s.candidates,candidateId,'shared candidate');
  ok(c.status!=='admitted'&&c.status!=='refused','Candidate already closed');
  const e=emit(s,'shared-pressure',{candidateId,result,observationRef,
    basisRefs:cp(basisRefs),nonclaim:'Pressure receipt does not decide cultural status'});
  c.pressure.push({result,observationRef,basisRefs:cp(basisRefs),eventId:e.id});
  return s;
}

export function disposeParticipant(state,candidateId,{
  actorRef,disposition,basisRefs=[],
}={}){
  ok(state?.schema===SHARED_TRADITION_SCHEMA,'Invalid shared tradition ledger');
  ok(['accept','hold','refuse'].includes(disposition),'Invalid disposition');
  ok(nonblank(actorRef)&&Array.isArray(basisRefs)&&basisRefs.length>0 &&
    basisRefs.every(nonblank),'Participant disposition needs basis');
  const s=cp(state),c=one(s.candidates,candidateId,'shared candidate');
  ok(c.status==='proposed','Shared candidate no longer open');
  ok([c.teacherRef,c.learnerRef].includes(actorRef),
    'Only involved inhabitants may recognize this pair');
  ok(!c.dispositions.some(x=>x.actorRef===actorRef),
    'Participant has already disposed this candidate');
  const e=emit(s,'shared-participant-disposition',{candidateId,actorRef,
    disposition,basisRefs:cp(basisRefs),
    nonclaim:'Participant acceptance is not local constitutional admission'});
  c.dispositions.push({actorRef,disposition,basisRefs:cp(basisRefs),eventId:e.id});
  if(disposition==='refuse')c.status='refused';
  return s;
}

export function admitSharedTradition(state,runtime,candidateId,{
  admittedBy,basisRefs=[],
}={}){
  ok(state?.schema===SHARED_TRADITION_SCHEMA,'Invalid shared tradition ledger');
  ok(runtime?.schema==='memento.distinction-runtime/v0'&&
    runtime.worldId===state.worldId,'Expected local Distinction Runtime');
  ok(nonblank(admittedBy)&&Array.isArray(basisRefs)&&basisRefs.length>0 &&
    basisRefs.every(nonblank),'Local admission needs attributable basis');
  const s=cp(state),c=one(s.candidates,candidateId,'shared candidate');
  ok(c.status==='proposed','Candidate not open for admission');
  ok(c.pressure.some(x=>x.result==='pass')&&!c.pressure.some(x=>x.result==='fail'),
    'Unresolved or failed pressure blocks admission');
  ok([c.teacherRef,c.learnerRef].every(ref=>acceptedFor(s,c).includes(ref)),
    'Both participating inhabitants must accept');
  ok(c.contextRef===s.worldId,'Shared practice context must be local');
  const evidence=[...c.evidenceRefs,...c.pressure.filter(x=>x.result==='pass').map(x=>x.eventId),
    ...c.dispositions.filter(x=>x.disposition==='accept').map(x=>x.eventId)];
  let next=proposeDistinction(runtime,{kind:'shared-practice',label:c.label,
    claim:'Locally witnessed shared practice associated with '+c.seedId,
    subjectRefs:[c.teacherRef,c.learnerRef],contextRef:s.worldId,
    proposerRef:'shared-tradition:'+c.id,basisRefs:evidence,
    sourceRef:'shared-tradition:'+c.id,
    constitution:{minimumSupport:1,requiredGates:['co-recognition','local-admission']}});
  const id=next.distinctions.at(-1).id;
  next=supportDistinction(next,id,{supporterRef:'shared-tradition-witness',
    basisRefs:c.evidenceRefs});
  next=recordGate(next,id,{kind:'co-recognition',actorRef:'paired-participants',
    disposition:'accept',basisRefs:c.dispositions.map(x=>x.eventId)});
  next=recordGate(next,id,{kind:'local-admission',actorRef:admittedBy,
    disposition:'accept',basisRefs:cp(basisRefs)});
  next=admitDistinction(next,id,{admittedBy});
  const e=emit(s,'shared-tradition-admitted',{candidateId,
    distinctionId:id,admittedBy,basisRefs:cp(basisRefs),
    nonclaim:'Admitted shared practice grants no powers or population-wide culture'});
  c.status='admitted';c.admittedDistinctionId=id;c.admissionEventId=e.id;
  return {ledger:s,runtime:next,distinctionId:id};
}
